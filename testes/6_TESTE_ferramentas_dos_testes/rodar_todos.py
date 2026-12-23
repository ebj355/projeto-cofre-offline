"""Executa TODOS os testes do cofre e mostra um resumo.

Uso (na pasta do projeto):
    python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py              # tudo (núcleo + interface)
    python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py --rapido     # só o núcleo (sem janelas)
    python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py --so gui     # só a interface   (ou: --so nucleo)
    python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py --filtro fido

No Linux sem tela, a interface roda dentro do `xvfb-run` (precisa estar instalado).
No Windows, as janelas dos testes de interface são não ativáveis e ficam atrás do aplicativo em uso.
Sai com código 0 só se tudo passou. Um teste conta como FALHA se imprimir "[FALHOU]" ou "FALHOU", "FALHAS: [...]" com
conteúdo, "FAIL" ou "[X]", se terminar com código diferente de 0 ou se passar do tempo limite."""
import argparse
import datetime
import glob
import os
import re
import shutil
import subprocess
import tempfile
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))        # testes/6_TESTE_ferramentas_dos_testes
RAIZ_TESTES = os.path.dirname(AQUI)                       # testes/ (onde ficam nucleo/ e gui/)
RAIZ_PROJETO = os.path.dirname(RAIZ_TESTES)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _resultado  # log de depuração (testes/resultados/log_depuracao.txt)
from _cache_testes import preparar_cache_temporario

for fluxo in (sys.stdout, sys.stderr):
    if hasattr(fluxo, "reconfigure"):
        fluxo.reconfigure(errors="replace")

PARADO_PADRAO_S = 600                 # sem escrever NADA por tanto tempo = travado (falha, em vez de esperar o limite total)
PARADO_S = {}                         # exceções por teste, ex.: {"nucleo/teste_x.py": 1200} para quem fica quieto de verdade

ruim = re.compile(r"\[FALHOU\]|\bFALHOU\b|\[X\]|\bFAIL\b|FALHAS( v\d+)?: \[[^\]]|\bKeyboardInterrupt\b")
bom = re.compile(r"TODOS( OS TESTES)? (PASSARAM|OK)|FALHAS( v\d+)?: \[\]|\[OK\]|FIM-OK")



# Testes de 5 a 20 min no Windows do CI (juntos, quase metade da bateria). Sem flag, rodam normalmente.
TESTES_LENTOS = frozenset({
    "nucleo/1_teste_nucleo_soak_longa_duracao.py",
    "nucleo/1_teste_fuzz_corpo_cifrado.py",
    "gui/2_teste_gui_temas_trocas_e_funcoes.py",
    "gui/2_teste_gui_soak_longa_duracao.py",
})


def _avisar_teste_atual(nome):
    """Grava o nome do teste que está rodando em <COFRE_STATUS_ARQ>.teste: o mostrar_que_esta_vivo.ps1 lê e mostra na
    janela a cada 30 s ("agora: ..."), porque a saída deste script vai para um arquivo e a janela ficava muda."""
    arq = os.environ.get("COFRE_STATUS_ARQ")
    if not arq:
        return
    try:
        with open(arq + ".teste", "w", encoding="utf-8") as f:
            f.write(str(nome) + "\n")
    except OSError:
        pass

def python_da_interface():
    """Python que tem o tkinter (no Linux o python3.12 do sistema costuma ter; senão usa o atual)."""
    if os.name == "nt":
        return sys.executable
    for c in ("/usr/bin/python3.12", "/usr/bin/python3"):
        if os.path.exists(c) and subprocess.run([c, "-c", "import tkinter"], capture_output=True).returncode == 0:
            return c
    return sys.executable


def roda(nome, cmd, cwd, limite):
    t0 = time.time()
    try:
        # UTF-8 nos filhos e na leitura: o console do Windows usa cp850/cp1252 e quebraria os acentos e símbolos
        amb = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        caminhos_python = [RAIZ_PROJETO, amb.get("PYTHONPATH", "")]
        if nome.startswith("gui/"):
            # sitecustomize.py da pasta de telas entra em TODO teste de tela (também em primeiro plano e no Linux):
            # ele fixa o Caps Lock como desligado, para o teclado de quem roda não mudar o resultado
            caminhos_python.insert(0, os.path.join(RAIZ_TESTES, "2_TESTE_telas_e_botoes"))
            if os.name == "nt" and os.environ.get("COFRE_GUI_TESTS_FOREGROUND") != "1":
                amb["COFRE_GUI_TESTS_BACKGROUND"] = "1"
        amb["PYTHONPATH"] = os.pathsep.join(p for p in caminhos_python if p)
        if nome.startswith("gui/") and os.environ.get("COFRE_CAPTURAS") == "1":
            # --capturas: o cofre esconde a janela de prints; em teste ele a deixa visivel e grava PNGs numerados a cada
            # mudanca de tela em testes/resultados/capturas/<teste>/ (ver _iniciar_capturas_de_teste no cofre_senhas.py)
            amb["COFRE_TESTE_CAPTURAS"] = os.path.join(RAIZ_TESTES, "resultados", "capturas",
                                                       re.sub(r"[^A-Za-z0-9_.-]", "_", nome))
        if nome.startswith("gui/"):
            # Preferências (tema, "aparência discreta") ficam em %LOCALAPPDATA%. Sem isto, quem escolheu outra aparência
            # no cofre de verdade fazia os testes de tela falharem (o título da janela vira "Bloco de Notas", etc.).
            # No código-fonte o cofre respeita esta variável: cada teste de tela trabalha numa pasta vazia e temporária.
            amb["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="cofre_gui_prefs_")
            amb["XDG_CONFIG_HOME"] = os.path.join(amb["LOCALAPPDATA"], "cfg")
        _resultado.esperar_memoria(1000, 180)           # não começa nada pesado com o PC sem RAM livre
        if os.name == "nt":
            prioridade = 0x00000080 if amb.get("COFRE_TEST_HIGH_PRIORITY") == "1" else 0x00004000
            extra = {"creationflags": prioridade}
        else:
            extra = {"preexec_fn": lambda: os.nice(10)}
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                errors="replace", env=amb, **extra)
        # A saida e lida por uma thread: assim da para ver se o teste ficou PARADO (sem escrever nada por PARADO_S
        # segundos) e encerra-lo com erro, em vez de esperar o limite total (ate 25 min) de um teste travado.
        partes, ultimo = [], [time.time()]

        def ler():
            for linha in proc.stdout:
                partes.append(linha)
                ultimo[0] = time.time()
        leitor = threading.Thread(target=ler, daemon=True)
        leitor.start()
        parado_s = PARADO_S.get(nome, PARADO_PADRAO_S)
        parado = False
        while leitor.is_alive():
            leitor.join(timeout=30)                      # sinal de vida a cada 30 s: um teste longo não parece travado
            if not leitor.is_alive():
                break
            dec = time.time() - t0
            if dec > limite:
                proc.kill()
                leitor.join(10)
                raise subprocess.TimeoutExpired(cmd, limite, output="".join(partes))
            if time.time() - ultimo[0] > parado_s:
                parado = True
                proc.kill()
                leitor.join(10)
                break
            print("          ... %s continua rodando (%d s)" % (nome, dec), flush=True)
        proc.wait()
        out = "".join(partes)
        if parado:
            out += "\nFALHOU: teste PARADO: nenhuma saida por %d s (travado?); encerrado pelo executor.\n" % parado_s
        proc.returncode = -998 if parado else proc.returncode
        r = subprocess.CompletedProcess(cmd, proc.returncode, out, "")
        time.sleep(0.5)                                  # respiro entre testes: o Windows devolve memória/janelas
        saida, codigo = (r.stdout or "") + (r.stderr or ""), r.returncode
    except subprocess.TimeoutExpired as e:
        saida, codigo = ((e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")), -999
    linhas = saida.splitlines()
    ruins = [l.strip() for l in linhas if ruim.search(l)]
    bons = any(bom.search(l) for l in linhas)
    tracebacks = sum(1 for l in linhas if l.startswith("Traceback"))
    if codigo == -998:
        estado = "FALHOU (parado sem resposta)"
    elif codigo == -999:
        estado = "FALHOU (tempo esgotado)"
    elif ruins:
        estado = "FALHOU"
    elif codigo == 9 and any(l.strip().casefold().startswith("pulado:") for l in linhas):
        _mot = next((l.strip()[len("pulado:"):].strip() for l in linhas if l.strip().casefold().startswith("pulado:")), "")
        estado = "PULADO (%s)" % (_mot or "indisponível")
    elif codigo != 0:
        estado = "FALHOU (código %s)" % codigo
    elif bons or not linhas:
        estado = "ok"
    else:
        estado = "ok (sem marcador de sucesso)"
    return estado, ruins, tracebacks, time.time() - t0, saida


def main():
    preparar_cache_temporario("bateria")
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapido", action="store_true", help="só o núcleo, sem janelas")
    ap.add_argument("--so", choices=("nucleo", "gui"))
    ap.add_argument("--filtro", default="")
    ap.add_argument("--sem-lentos", action="store_true", help="pula os testes muito lentos (soak, fuzz do corpo, temas); o CI de cada envio usa isto")
    ap.add_argument("--so-lentos", action="store_true", help="roda SO os testes muito lentos (job noturno do CI)")
    ap.add_argument("--capturas", action="store_true",
                    help="nos testes de tela, grava PNGs do que aparece (a protecao contra print fica desligada so em teste)")
    ap.add_argument("--limpar", action="store_true", help="apaga os resultados da bateria anterior antes de começar")
    ap.add_argument("--sem-dev", action="store_true", help="sem -X dev/-W error (para Pythons em que o modo dev trava no Windows)")
    ap.add_argument("-v", action="store_true", help="mostra a saída dos que falharam")
    a = ap.parse_args()
    if a.capturas:
        os.environ["COFRE_CAPTURAS"] = "1"
    if a.limpar:
        _resultado.limpar_resultados_antigos()
    py = sys.executable
    tarefas = []
    if a.so != "gui":
        for f in sorted(glob.glob(os.path.join(RAIZ_TESTES, "1_TESTE_motor_do_cofre", "1_teste_*.py"))):
            n = os.path.basename(f)
            if n == "1_teste_memoria.py" and not sys.platform.startswith("linux"):
                continue                                  # lê /proc/<pid>/mem: só existe no Linux
            # o soak (1.000 ciclos) fica fora do modo dev: ele deixa o teste 50x mais lento (de ~13 s para ~11 min)
            flags = [] if (a.sem_dev or os.name == "nt" or n in ("1_teste_severo.py", "1_teste_backup.py", "1_teste_nucleo_soak_longa_duracao.py")) else ["-X", "dev", "-W", "error"]
            tarefas.append(("nucleo/" + n, [py] + flags + [f], os.path.dirname(f), 1500))
    if a.so != "nucleo" and not a.rapido:
        pg = python_da_interface()
        xv = [] if (os.name == "nt" or os.environ.get("DISPLAY")) else (["xvfb-run", "-a", "-s", "-screen 0 1600x1000x24"] if shutil.which("xvfb-run") else None)
        if xv is None:
            print("AVISO: sem tela e sem xvfb-run: testes de interface pulados.")
        else:
            # 8_teste_gui_integridade_ao_entrar.py mora de proposito em 8_TESTE_extras_atalho_proprio/ (TC24) e ja
            # roda por la, sozinho, direto pelo "8 - RODAR ESTA PASTA - testes extras.bat" (o "2 - TESTAR TUDO" chama
            # as duas pastas na mesma rodada). Uma copia dele tambem ficou solta aqui na pasta 2: sem esta exclusao,
            # o "Testar Tudo" rodava o MESMO teste duas vezes (uma por pasta), podendo divergir se as duas copias
            # nao estiverem identicas. Apague a copia desta pasta quando puder; esta linha evita o problema mesmo
            # enquanto ela ainda existir aqui.
            PULAR_DA_BATERIA_GUI = {"8_teste_gui_integridade_ao_entrar.py"}
            for f in sorted(glob.glob(os.path.join(RAIZ_TESTES, "2_TESTE_telas_e_botoes", "2_teste_*.py"))):
                if os.path.basename(f) in PULAR_DA_BATERIA_GUI:
                    continue
                tarefas.append(("gui/" + os.path.basename(f), xv + [pg] + ([] if (a.sem_dev or os.name == "nt" or "soak" in os.path.basename(f)) else ["-X", "dev"]) + [f], os.path.dirname(f), 900 if ("soak" in os.path.basename(f) or "vazamento_ao_bloquear" in os.path.basename(f)) else (1500 if "temas_trocas" in os.path.basename(f) else 400)))   # Windows/dev e soak: sem modo dev (lento/incompatível) e com mais tempo; temas_trocas faz centenas de trocas de tema (mais de 7 min no Windows): 1500 s; vazamento_ao_bloquear repete o desbloqueio varias vezes: 900 s
    tarefas = [t for t in tarefas if a.filtro in t[0]]
    if a.sem_lentos:
        tarefas = [t for t in tarefas if t[0] not in TESTES_LENTOS]
    if a.so_lentos:
        tarefas = [t for t in tarefas if t[0] in TESTES_LENTOS]
    falhas = pulados = 0
    for nome, cmd, cwd, lim in tarefas:
        # mostra qual teste está rodando ANTES de começar (alguns, como o de desempenho/força bruta, usam Argon2id
        # no nível alto/máximo de propósito devagar — sem isto a tela ficava muda por minutos nesses e parecia
        # travada, já que só imprimíamos o resumo depois que o teste terminava)
        print("[rodando] %s..." % nome, flush=True)
        _avisar_teste_atual(nome)
        inicio = datetime.datetime.now()
        estado, ruins, tb, seg, saida = roda(nome, cmd, cwd, lim)
        _resultado.log_depuracao('geral', nome, cmd, estado, seg, saida, inicio)   # saída COMPLETA vai para o log de depuração
        _resultado.gravar_resultado_executor(nome, estado, seg, saida)
        if estado.startswith("FALHOU"):
            marca, detalhe = "FALHOU", estado
        elif estado.startswith("PULADO"):
            marca, detalhe = "PULADO", estado
            pulados += 1
        else:
            marca, detalhe = "  ok  ", ""
        extra = "  (%d aviso(s) de Traceback, ruído de -W error)" % tb if tb and marca == "  ok  " else ""
        print("[%s] %-38s %5.1fs  %s%s" % (marca, nome, seg, detalhe, extra))
        if marca == "FALHOU":
            falhas += 1
            for l in ruins[:5]:
                print("          >", l[:150])
            if a.v:
                print("\n".join("          | " + l for l in saida.splitlines()[-25:]))
    print("\n%d teste(s), %d falha(s), %d pulado(s)." % (len(tarefas), falhas, pulados))
    _limpar_pycache()
    return 1 if falhas else 0


def _limpar_pycache():
    """Remove as pastas __pycache__ do projeto (menos as de ambientes/pacotes NAO MEXER), para nao sujar a pasta
    do usuario. Roda no fim de cada bateria. O runner ja evita gravar bytecode, mas rodadas diretas (python x.py)
    gravam -- esta varredura pega esses restos."""
    import shutil
    for base, dirs, _ in os.walk(RAIZ_PROJETO):
        if ("ambiente_virtual" in base) or ("NAO MEXER" in base) or ("pacotes_NAO_MEXER" in base) or (".git" in base):
            dirs[:] = []
            continue
        if "__pycache__" in dirs:
            shutil.rmtree(os.path.join(base, "__pycache__"), ignore_errors=True)
            dirs.remove("__pycache__")


if __name__ == "__main__":
    sys.exit(main())
