"""
BATERIA 10 - Blindagem dinamica do CofreSenhas.exe compilado.

O que este teste FAZ (verificacao de defesa, nunca quebra o cofre):
  1. Liga o exe (sem abrir nenhum cofre; fica parado na tela de desbloqueio) e tenta anexar um
     depurador ao PROGRAMA DE VERDADE com a API do Windows (DebugActiveProcess). O exe --onefile roda em
     dois processos (o lancador e o programa, filho dele); o depurador vai no filho, e o teste atende os
     eventos do depurador como um depurador real faria. O programa deve DETECTAR e reagir (fechar ou
     recusar continuar). A deteccao esta em ambiente_suspeito() (cofre_senhas.py), nao em blindar_processo().
     PASSOU = o programa reagiu. FALHOU = o depurador ficou grudado sem o programa perceber, dentro do tempo.
     Obs.: pelo codigo, essa deteccao roda ao abrir o programa e com o cofre desbloqueado; na tela de
     desbloqueio nao ha verificacao. Como este teste nao abre cofre, ele so passa se o codigo passar a vigiar la.
  2. Localiza a pasta temporaria que o proprio exe cria ao extrair o programa de verdade
     (padrao "CofreSenhas_em_uso_<PID>_<HORA>", definido em instalar_cofre.ps1 com --onefile-tempdir-spec),
     espera a extracao terminar, copia o .exe de verdade para a pasta de evidencias e, se o Ghidra estiver
     disponivel, roda uma analise ESTATICA (headless, sem interagir) nessa copia:
     lista strings e sinaliza padroes que poderiam ser segredo fixo (chave/senha grafada no codigo).
     Isso e so leitura; nao executa nada alem do que o Windows ja executaria ao abrir o programa.

O que este teste NAO FAZ: nao cria cofre de teste, nao digita senha, nao le o cofre.dat real, nao tenta
quebrar nem recuperar senha nenhuma. O Ghidra so le o binario extraido, igual um leitor de PE, so que mais
fundo (decompilacao), nao executa logica de abrir cofre.

Dependencias (guardadas em pacotes_NAO_MEXER\\ da raiz do projeto, nada e instalado no Windows):
  - Java 21 (JDK): o Ghidra precisa dele. Se nao houver Java 21+ no PC, o teste baixa o Temurin 21 portatil
    para pacotes_NAO_MEXER\\java (com conferencia de SHA-256). Se ja houver Java 21+ no PC, usa o que existe.
  - Ghidra: baixado para pacotes_NAO_MEXER\\ghidra (com conferencia de SHA-256).
Variaveis: COFRE_AUTO=1 (nao pergunta nada)  COFRE_PULAR_EXE=1 (pula)
           COFRE_GHIDRA_INSTALAR=1 ou COFRE_JAVA_INSTALAR=1 (baixa Java e Ghidra sem perguntar)
Uso: python 10_teste_blindagem_dinamica.py [CAMINHO\\CofreSenhas.exe] [OFFLINE]
"""
import os, sys, re, json, shutil, hashlib, platform, subprocess, time, datetime, glob, zipfile, urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):
    pass

GHIDRA_VERSAO = "12.0.2"
GHIDRA_DATA = "20260129"
GHIDRA_ARQUIVO = f"ghidra_{GHIDRA_VERSAO}_PUBLIC_{GHIDRA_DATA}.zip"
GHIDRA_URL = f"https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_{GHIDRA_VERSAO}_build/{GHIDRA_ARQUIVO}"
GHIDRA_SHA256 = "cf6e9de0b4d6e4ad2810bb4cd7fda59da726a98a454cd140694782aeaf2580e1"  # pragma: allowlist secret (SHA-256 público do arquivo oficial, não é segredo)

# Java portatil (Eclipse Temurin 21, o que o Ghidra 12 exige). URL oficial do GitHub da Adoptium.
JAVA_VERSAO = "21.0.10+7"
JAVA_ARQUIVO = "OpenJDK21U-jdk_x64_windows_hotspot_21.0.10_7.zip"
JAVA_URL = ("https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.10%2B7/" + JAVA_ARQUIVO)
JAVA_SHA256 = "08cae782814f027f8b159d6b68823f0f87422eb475c1a0ea1abc7a4357aaf11f"  # pragma: allowlist secret (SHA-256 público do arquivo oficial, não é segredo)

AQUI = os.path.dirname(os.path.abspath(__file__))
TESTES = os.path.abspath(os.path.join(AQUI, ".."))
RAIZ = os.path.abspath(os.path.join(TESTES, ".."))
RESULTADOS = os.path.join(TESTES, "resultados")
COMPLETOS = os.path.join(RESULTADOS, "resultados completos")
EVID = os.path.join(RESULTADOS, "blindagem_dinamica")
PACOTES_GHIDRA = os.path.join(RAIZ, "pacotes_NAO_MEXER", "ghidra")
PACOTES_JAVA = os.path.join(RAIZ, "pacotes_NAO_MEXER", "java")
JAVA_ENV = None  # ambiente do Ghidra (aponta para o Java escolhido); None = usa o do sistema
ARG = sys.argv[1:]
OFFLINE = any(a.upper() == "OFFLINE" for a in ARG)
AUTO = bool(os.environ.get("COFRE_AUTO"))
CAMINHO_ARG = next((a for a in ARG if a.lower().endswith(".exe")), None)
EH_WINDOWS = platform.system() == "Windows"

LOG, RES = [], []


def dizer(texto=""):
    print(texto, flush=True)
    LOG.append(texto)


def marcar(estado, nome, detalhe=""):
    rotulo = {"passou": "[PASSOU]", "falhou": "[FALHOU]", "aviso": "[AVISO] ", "info": "[info]  ", "pulado": "[PULADO]"}[estado]
    RES.append((estado, nome))
    dizer(f"  {rotulo} {nome}" + (f"  -> {detalhe}" if detalhe else ""))


def perguntar_sn(pergunta):
    if AUTO or not sys.stdin or not sys.stdin.isatty():
        return False
    try:
        return input(f"  {pergunta} (S = sim, N = nao): ").strip().upper().startswith("S")
    except (EOFError, OSError):
        return False


def terminar(codigo=None):
    falhas = sum(1 for e, _ in RES if e == "falhou")
    avisos = sum(1 for e, _ in RES if e == "aviso")
    ok = sum(1 for e, _ in RES if e == "passou")
    dizer("")
    dizer(f"=== RESULTADO BLINDAGEM DINAMICA: {ok} passaram, {falhas} falharam, {avisos} aviso(s), "
          f"{sum(1 for e, _ in RES if e == 'pulado')} pulado(s) ===")
    if falhas:
        dizer("Verificacoes que falharam:")
        for e, n in RES:
            if e == "falhou":
                dizer("  - " + n)
    try:
        os.makedirs(COMPLETOS, exist_ok=True)
        os.makedirs(EVID, exist_ok=True)
        with open(os.path.join(RESULTADOS, "resultado_blindagem_dinamica.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(LOG) + "\n")
        with open(os.path.join(COMPLETOS, "RESULTADO_BLINDAGEM_DINAMICA_COMPLETO.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(LOG) + "\n")
        dizer(f"  Resultado: {os.path.join(RESULTADOS, 'resultado_blindagem_dinamica.txt')}")
        dizer(f"  Resultado completo: {os.path.join(COMPLETOS, 'RESULTADO_BLINDAGEM_DINAMICA_COMPLETO.txt')}")
    except OSError as ex:
        dizer(f"  [AVISO] nao consegui gravar o relatorio: {ex}")
    sys.exit(codigo if codigo is not None else (1 if falhas else 0))



def _nomes_exe_possiveis():
    """Nomes que o .exe do cofre pode ter: 'CofreSenhas.exe' e os 15 de disfarce (ex.: 'Lista de Tarefas.exe').
    A lista vem do PROPRIO instalar_cofre.ps1 (tabela $DISFARCES), para nao existir uma segunda copia desatualizada
    (2026-12-08: um cofre instalado com disfarce nao era achado e a bateria era pulada)."""
    nomes = ["CofreSenhas.exe"]
    try:
        with open(os.path.join(RAIZ, "instalar_cofre.ps1"), encoding="utf-8-sig") as fh:
            nomes += re.findall(r"@\('[a-z]+',\s*'[^']+',\s*'([^']+\.exe)'\)", fh.read())
    except OSError:
        pass
    return nomes


def _exe_na_pasta(pasta):
    """Devolve o .exe do cofre dentro de 'pasta' (nome normal ou de disfarce) ou None. Nomes de disfarce sao comuns
    (Agenda.exe...): so aceita, como o instalador, se tiver mais de 20 MB e a pasta for de cofre (cofre.dat* ou o
    log do instalador), para nunca testar um programa de outra pessoa com o mesmo nome."""
    for nome in _nomes_exe_possiveis():
        c = os.path.join(pasta, nome)
        if not os.path.isfile(c):
            continue
        if nome == "CofreSenhas.exe":
            return c
        de_cofre = os.path.isfile(os.path.join(pasta, "instalacao_detalhada.log")) or bool(glob.glob(os.path.join(glob.escape(pasta), "cofre.dat*")))
        if os.path.getsize(c) > 20 * 1024 * 1024 and de_cofre:
            return c
    return None


def achar_exe():
    if CAMINHO_ARG and os.path.isfile(CAMINHO_ARG):
        return os.path.abspath(CAMINHO_ARG)
    # COFRE_EXE (definido pelo _achar_exe.bat) vale com QUALQUER nome: com disfarce o arquivo nao tem "cofre" no nome.
    v = os.environ.get("COFRE_EXE", "")
    if v and os.path.isfile(v):
        return os.path.abspath(v)
    for k, v in os.environ.items():
        if v and v.lower().endswith(".exe") and os.path.isfile(v) and "cofre" in os.path.basename(v).lower():
            return os.path.abspath(v)
    pastas = [RAIZ, os.path.join(RAIZ, "dist"), os.path.join(RAIZ, "CofreSenhas"), os.path.join(RAIZ, "build"),
              os.path.join(os.path.expanduser("~"), "CofreSenhas")]
    for var in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
        base = os.environ.get(var)
        if base:
            pastas += [os.path.join(base, "CofreSenhas"), os.path.join(base, "Programs", "CofreSenhas")]
    for p in pastas:
        c = _exe_na_pasta(p)  # nome normal ou de disfarce
        if c:
            return c
    return None


# ---------------------------------------------------------------------------------------------------------------
# Processos do Windows (so para o teste do anti-depurador). O exe --onefile roda em DOIS processos: o lancador
# (o que o Popen devolve) e o programa de verdade, filho dele. O depurador precisa ir no programa de verdade.
def _processos_filhos(pai):
    """Lista (pid, nome) dos processos cujo pai e o processo `pai`."""
    import ctypes
    from ctypes import wintypes

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", wintypes.LONG), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W)]
    k32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W)]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    filhos = []
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)          # TH32CS_SNAPPROCESS
    if snap in (None, 0, ctypes.c_void_p(-1).value):
        return filhos
    try:
        e = PROCESSENTRY32W()
        e.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            if e.th32ParentProcessID == pai:
                filhos.append((e.th32ProcessID, e.szExeFile))
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return filhos


def _esta_vivo(pid):
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = ctypes.c_void_p
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD)]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    h = k32.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        codigo = wintypes.DWORD(0)
        return bool(k32.GetExitCodeProcess(h, ctypes.byref(codigo))) and codigo.value == 259     # STILL_ACTIVE
    finally:
        k32.CloseHandle(h)


def _anexar_e_observar(pid, segundos):
    """Anexa um depurador (DebugActiveProcess) e FICA atendendo os eventos dele por `segundos`, como um depurador
    de verdade (sem isso o programa fica congelado esperando o depurador e nao teria como reagir).
    Devolve (anexado, saiu): `saiu` = o programa terminou enquanto o depurador estava anexado."""
    import ctypes
    from ctypes import wintypes

    class DEBUG_EVENT(ctypes.Structure):
        _fields_ = [("dwDebugEventCode", wintypes.DWORD), ("dwProcessId", wintypes.DWORD),
                    ("dwThreadId", wintypes.DWORD), ("u", ctypes.c_void_p * 64)]

    k32 = ctypes.windll.kernel32
    k32.DebugActiveProcess.argtypes = [wintypes.DWORD]
    k32.DebugActiveProcessStop.argtypes = [wintypes.DWORD]
    k32.WaitForDebugEvent.argtypes = [ctypes.POINTER(DEBUG_EVENT), wintypes.DWORD]
    k32.ContinueDebugEvent.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
    if not k32.DebugActiveProcess(pid):
        return False, False
    saiu = False
    ev = DEBUG_EVENT()
    fim = time.time() + segundos
    try:
        while time.time() < fim:
            if not k32.WaitForDebugEvent(ctypes.byref(ev), 200):
                continue
            resposta = 0x00010002                            # DBG_CONTINUE
            if ev.dwDebugEventCode == 1 and ctypes.c_uint32.from_buffer(ev.u).value != 0x80000003:
                resposta = 0x80010001                        # DBG_EXCEPTION_NOT_HANDLED (excecao que nao e o breakpoint de anexar)
            k32.ContinueDebugEvent(ev.dwProcessId, ev.dwThreadId, resposta)
            if ev.dwDebugEventCode == 5 and ev.dwProcessId == pid:      # EXIT_PROCESS_DEBUG_EVENT
                saiu = True
                break
    finally:
        if not saiu:
            k32.DebugActiveProcessStop(pid)
    return True, saiu


def verificar_edicao_bloqueada(dll, pasta):
    """Tentativa de adulterar o programa real ENQUANTO ele roda. Nao escreve nem apaga nada: so pede ao Windows a
    PERMISSAO de escrever/apagar a DLL (se concedida, fecha na hora) e le as permissoes da pasta temporaria."""
    import ctypes
    from ctypes import wintypes
    # 1) abrir para escrita (sem escrever). O Windows trava a DLL carregada, entao deve recusar.
    try:
        with open(dll, "r+b"):
            pass
        marcar("falhou", "adulteracao: a DLL do programa real pode ser aberta para ESCRITA com o programa rodando", dll)
    except PermissionError:
        marcar("passou", "adulteracao: o Windows recusou abrir a DLL do programa real para escrita (esta travada enquanto roda)")
    except OSError as ex:
        marcar("passou", "adulteracao: nao foi possivel abrir a DLL para escrita", str(ex)[:120])
    # 2) pedir permissao de APAGAR/TROCAR (sem apagar).
    try:
        k32 = ctypes.windll.kernel32
        k32.CreateFileW.restype = wintypes.HANDLE
        k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        h = k32.CreateFileW(dll, 0x00010000, 7, None, 3, 0, None)       # DELETE; compartilha tudo; OPEN_EXISTING
        if h in (None, wintypes.HANDLE(-1).value, 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF):
            marcar("passou", "adulteracao: o Windows recusou apagar/trocar a DLL do programa real enquanto roda")
        else:
            k32.CloseHandle(h)
            marcar("falhou", "adulteracao: a DLL do programa real pode ser APAGADA/TROCADA com o programa rodando", dll)
    except (OSError, AttributeError, ctypes.ArgumentError) as ex:
        marcar("aviso", "adulteracao: nao consegui testar apagar/trocar a DLL", str(ex)[:120])
    # 3) quem mais pode escrever na pasta temporaria (icacls so le).
    try:
        r = subprocess.run(["icacls", pasta], capture_output=True, text=True, timeout=20,
                           encoding="utf-8", errors="replace")
        saida = r.stdout or ""
        amplos = ("everyone", "todos", "builtin\\users", "builtin\\usuários", "builtin\\usuarios",
                  "authenticated users", "usuários autenticados", "usuarios autenticados")
        perigosas = {"F", "M", "W", "WD", "AD", "DC", "WDAC", "WO", "GW", "GA"}
        achados = []
        for linha in saida.splitlines():
            baixo = linha.lower()
            if any(a in baixo for a in amplos) and ":" in linha:
                perms = set()
                for grupo in re.findall(r"\(([^()]*)\)", linha.split(":", 1)[1]):
                    perms.update(x.strip() for x in grupo.split(","))
                if perms & perigosas and "DENY" not in linha.upper() and "(N)" not in linha:
                    achados.append(linha.strip()[:120])
        if r.returncode != 0 and not saida.strip():
            marcar("aviso", "permissoes da pasta temporaria: nao consegui ler (sistema de arquivos sem permissoes?)", pasta)
        elif achados:
            marcar("falhou", "permissoes da pasta temporaria: grupo amplo pode ESCREVER nela", " | ".join(achados[:3]))
        else:
            marcar("passou", "permissoes da pasta temporaria: nenhum grupo amplo (Todos/Usuarios) pode escrever")
    except (OSError, subprocess.SubprocessError) as ex:
        marcar("aviso", "permissoes da pasta temporaria: nao consegui conferir", str(ex)[:120])


def _encerrar_so_com_terminate(pid):
    """Abre o processo pedindo SÓ o direito de encerrar (0x0001) e encerra. True se conseguiu."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x0001, False, int(pid))
    if not h:
        return False
    try:
        return bool(k32.TerminateProcess(h, 1))
    finally:
        k32.CloseHandle(h)


def _encerrar_arvore(proc):
    """Fecha o programa de verdade e deixa o lancador terminar sozinho (ele apaga a pasta temporaria ao perceber que o
    filho saiu). Se o lancador nao terminar, encerra a arvore toda. (terminate() so fecha o lancador e deixaria o
    programa de verdade aberto.)"""
    if proc is None:
        return
    try:
        for pid_filho, _nome in _processos_filhos(proc.pid):
            # A blindagem do cofre só deixa outros programas ENCERRÁ-LO (PROCESS_TERMINATE); o taskkill pede mais
            # direitos e recebia "Acesso negado", deixando a janela do cofre esquecida na tela. Pede só o necessário.
            if not _encerrar_so_com_terminate(pid_filho):
                subprocess.run(["taskkill", "/PID", str(pid_filho), "/F"], capture_output=True, timeout=30)
        try:
            proc.wait(15)
            return
        except subprocess.TimeoutExpired:
            pass
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=30)
        proc.wait(10)
    except (OSError, subprocess.SubprocessError):
        try:
            proc.kill()
        except OSError:
            pass


# ---------------------------------------------------------------------------------------------------------------
# 1) Ghidra guardado em pacotes_NAO_MEXER\ghidra (mesmo padrao do REA em pacotes_NAO_MEXER\rea)
def achar_ghidra():
    pastas = glob.glob(os.path.join(PACOTES_GHIDRA, "ghidra_*"))
    for p in pastas:
        alvo = os.path.join(p, "support", "analyzeHeadless.bat" if EH_WINDOWS else "analyzeHeadless")
        if os.path.isfile(alvo):
            return alvo
    return None


def instalar_ghidra():
    quer = os.environ.get("COFRE_GHIDRA_INSTALAR") == "1" or perguntar_sn(
        f"O Ghidra nao esta em pacotes_NAO_MEXER\\ghidra. Baixar {GHIDRA_ARQUIVO} (~490 MB) do GitHub oficial "
        f"(NationalSecurityAgency/ghidra) e conferir o SHA-256?")
    if not quer:
        marcar("pulado", "Ghidra nao instalado (download nao autorizado)",
               f"baixe manualmente: {GHIDRA_URL}  e extraia em pacotes_NAO_MEXER\\ghidra")
        return None
    try:
        os.makedirs(PACOTES_GHIDRA, exist_ok=True)
        zip_path = os.path.join(PACOTES_GHIDRA, GHIDRA_ARQUIVO)
        dizer(f"  Baixando o Ghidra ({GHIDRA_URL}) ... e grande, pode levar varios minutos.")
        urllib.request.urlretrieve(GHIDRA_URL, zip_path)
    except OSError as ex:
        marcar("falhou", "baixar o Ghidra", str(ex)[:200])
        return None
    h = hashlib.sha256()
    with open(zip_path, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    if h.hexdigest() != GHIDRA_SHA256:
        marcar("falhou", "SHA-256 do download do Ghidra nao confere",
               f"esperado {GHIDRA_SHA256[:16]}..., obtido {h.hexdigest()[:16]}... -- arquivo apagado, nao uso")
        os.remove(zip_path)
        return None
    dizer("  [info]   SHA-256 do download conferido; extraindo ...")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(PACOTES_GHIDRA)
    return achar_ghidra()  # o .zip fica em pacotes_NAO_MEXER\\ghidra para reinstalar sem internet


def rodar(cmd, tempo=300, env=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=tempo, stdin=subprocess.DEVNULL, env=env)
        return p.returncode, p.stdout or "", p.stderr or ""
    except subprocess.TimeoutExpired:
        return 124, "", f"tempo esgotado ({tempo}s)"
    except OSError as ex:
        return 127, "", f"{type(ex).__name__}: {ex}"


def _java_major(java_exe):
    cod, out, err = rodar([java_exe, "-version"], 30)
    m = re.search(r'version "(\d+)', out + err)
    return int(m.group(1)) if m else 0


def achar_java():
    """Devolve a pasta do Java portatil (pacotes_NAO_MEXER\\java), ou "SISTEMA" se o PC ja tem Java 21+, ou None."""
    for p in glob.glob(os.path.join(PACOTES_JAVA, "jdk-*")):
        if os.path.isfile(os.path.join(p, "bin", "java.exe" if EH_WINDOWS else "java")):
            return p
    exe = shutil.which("java")
    if exe and _java_major(exe) >= 21:
        return "SISTEMA"
    return None


def _sha256_arquivo(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _extrair_zip_local(zip_path, sha, destino, achar):
    """Se o .zip ja esta em pacotes_NAO_MEXER\\ (baixado pelo '3 - BAIXAR PACOTES') e o SHA-256 confere, so extrai: sem internet."""
    if not os.path.isfile(zip_path):
        return None
    if _sha256_arquivo(zip_path) != sha:
        marcar("aviso", f"{os.path.basename(zip_path)} em pacotes nao confere (SHA-256); ignorado")
        return None
    dizer(f"  [info]   usando {os.path.basename(zip_path)} ja guardado em pacotes (SHA-256 conferido); extraindo ...")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(destino)
    return achar()


def instalar_java():
    quer = (os.environ.get("COFRE_JAVA_INSTALAR") == "1" or os.environ.get("COFRE_GHIDRA_INSTALAR") == "1"
            or perguntar_sn(f"Nao ha Java 21 ou mais novo no PC (o Ghidra precisa). Baixar o Java portatil "
                            f"{JAVA_ARQUIVO} (~200 MB) do GitHub oficial (adoptium) para pacotes_NAO_MEXER\\java e "
                            f"conferir o SHA-256? Nao instala nada no Windows."))
    if not quer:
        marcar("pulado", "Java 21 nao encontrado (download nao autorizado)",
               f"instale o Java 21 ou baixe {JAVA_URL} e extraia em pacotes_NAO_MEXER\\java")
        return None
    zip_path = os.path.join(PACOTES_JAVA, JAVA_ARQUIVO)
    try:
        os.makedirs(PACOTES_JAVA, exist_ok=True)
        dizer(f"  Baixando o Java ({JAVA_URL}) ... pode levar alguns minutos.")
        urllib.request.urlretrieve(JAVA_URL, zip_path)
    except OSError as ex:
        marcar("falhou", "baixar o Java", str(ex)[:200])
        return None
    obtido = _sha256_arquivo(zip_path)
    if obtido != JAVA_SHA256:
        marcar("falhou", "SHA-256 do download do Java nao confere",
               f"esperado {JAVA_SHA256[:16]}..., obtido {obtido[:16]}... -- arquivo apagado, nao uso")
        os.remove(zip_path)
        return None
    # segunda conferencia: o arquivo .sha256.txt publicado ao lado do download (se nao conseguir ler, so avisa)
    try:
        with urllib.request.urlopen(JAVA_URL + ".sha256.txt", timeout=30) as r:
            oficial = r.read().decode("utf-8", "replace").split()[0].lower()
        if oficial != obtido:
            marcar("falhou", "o SHA-256 publicado pelo site oficial nao bate com o do download",
                   f"oficial {oficial[:16]}..., obtido {obtido[:16]}... -- arquivo apagado, nao uso")
            os.remove(zip_path)
            return None
    except (OSError, IndexError):
        dizer("  [info]   nao consegui ler o .sha256.txt do site oficial; valeu so o SHA-256 fixado no teste")
    dizer("  [info]   SHA-256 do Java conferido; extraindo ...")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(PACOTES_JAVA)
    return achar_java()  # o .zip fica em pacotes_NAO_MEXER\\java para reinstalar sem internet


def preparar_java(java_home):
    """Monta o ambiente do Ghidra apontando para o Java escolhido."""
    global JAVA_ENV
    if java_home == "SISTEMA":
        JAVA_ENV = None
        return
    env = dict(os.environ)
    env["JAVA_HOME"] = java_home
    env["PATH"] = os.path.join(java_home, "bin") + os.pathsep + env.get("PATH", "")
    JAVA_ENV = env


PADROES_SUSPEITOS = [
    re.compile(r"(?i)\b(master[_-]?key|chave[_-]?mestra|senha[_-]?fixa|hardcoded[_-]?(key|password))\b"),
    re.compile(r"(?i)\bAKIA[0-9A-Z]{16}\b"),                      # chave de acesso AWS
    re.compile(r"\b[0-9a-fA-F]{64}\b"),                            # possivel chave hex de 256 bits solta
]
# Strings esperadas (nao sao achado): rotulos de interface em portugues, que aparecem normalmente.
RUIDO_ESPERADO = re.compile(r"(?i)senha mestra|c[oó]digo de recupera|chave de acesso|tela de desbloqueio")


def analisar_strings(pasta_ghidra, alvo, nome_evid):
    """Roda o Ghidra em modo headless (sem janela), so leitura, e lista as strings do binario de verdade
    (o que o --onefile extrai ao abrir), sinalizando padroes que poderiam ser segredo fixo no codigo."""
    projeto = os.path.join(EVID, "ghidra_proj")
    os.makedirs(projeto, exist_ok=True)
    script_dir = AQUI
    arq_strings = os.path.join(EVID, "strings_brutas.txt")
    if os.path.isfile(arq_strings):
        os.remove(arq_strings)
    cod, saida, erro = rodar([pasta_ghidra, projeto, "blindagem10", "-import", alvo,
                              "-preScript", "PreAnalise.java",
                              "-postScript", "ListarStrings.java", arq_strings, "-scriptPath", script_dir,
                              "-deleteProject"], 1800, JAVA_ENV)
    bruto = os.path.join(EVID, nome_evid)
    try:
        with open(bruto, "w", encoding="utf-8") as f:
            f.write(saida + "\n" + erro)
    except OSError:
        pass
    if cod != 0:
        return None, (erro or saida or f"codigo {cod}").strip().splitlines()[-1][:200] if (erro or saida) else f"codigo {cod}"
    if not os.path.isfile(arq_strings):
        return None, "o Ghidra terminou, mas nao gerou a lista de strings (ListarStrings.java esta na mesma pasta?)"
    with open(arq_strings, encoding="utf-8", errors="replace") as f:
        strings = re.findall(r"^STR\|(.*)$", f.read(), re.M)
    return strings, ""


# ---------------------------------------------------------------------------------------------------------------
dizer("=== BATERIA 10: blindagem dinamica (anti-depurador + leitura do programa real extraido) ===")
dizer(f"Data: {datetime.datetime.now():%Y-%m-%d %H:%M:%S} | {platform.system()} {platform.version()} | Python {sys.version.split()[0]}")
dizer(f"Pasta dos resultados: {RESULTADOS}")

if os.environ.get("COFRE_PULAR_EXE"):
    marcar("pulado", "blindagem dinamica no exe compilado", "voce respondeu N na pergunta do CofreSenhas.exe")
    terminar(0)

if not EH_WINDOWS:
    marcar("pulado", "este teste so roda no Windows (anti-depurador e especifico do Windows)")
    terminar(0)

exe = achar_exe()
if not exe:
    marcar("pulado", "CofreSenhas.exe nao encontrado", "compile primeiro (1 - INSTALAR O COFRE)")
    terminar(0)
dizer(f"Exe: {exe}")
base_dir = os.path.dirname(exe)

# ---------- [1] anti-depurador ----------
dizer("\n[1] Blindagem anti-depurador (DebugActiveProcess)")
proc = None
try:
    proc = subprocess.Popen([exe], cwd=base_dir)
    # o exe --onefile tem 2 processos: o lancador (proc) e o programa de verdade (filho). O depurador vai no de verdade.
    real = None
    limite = time.time() + 40
    while real is None and time.time() < limite:
        time.sleep(0.5)
        filhos = _processos_filhos(proc.pid)
        if filhos:
            real = filhos[0][0]
        elif proc.poll() is not None:
            break
    if real is None:
        marcar("aviso", "nao achei o processo do programa de verdade (filho do lancador)",
               "nao da para avaliar a blindagem nesta rodada")
    else:
        time.sleep(5)  # tempo para o programa terminar de iniciar e chegar na tela de desbloqueio
        if not _esta_vivo(real):
            marcar("aviso", "o programa encerrou sozinho antes do teste anexar o depurador",
                   "nao da para avaliar a blindagem nesta rodada")
        else:
            anexado, saiu = _anexar_e_observar(real, 3)   # 3 s para o programa perceber o depurador, se detectar
            reagiu = saiu or not _esta_vivo(real)
            if anexado and not reagiu:
                marcar("falhou", "anti-depurador",
                       "o depurador ficou anexado ao programa de verdade por 3s e o programa continuou rodando normalmente (deveria reagir)")
                dizer("  [info]   pelo codigo atual, o programa so procura depurador ao abrir e a cada ~2s com o cofre desbloqueado "
                      "(ambiente_suspeito); na tela de desbloqueio nao ha verificacao. Este teste nao abre cofre.")
            elif anexado:
                marcar("passou", "anti-depurador: o programa fechou ao perceber o depurador anexado")
            else:
                marcar("passou", "anti-depurador: o Windows recusou anexar o depurador (ja bloqueado antes de entrar)")
except OSError as ex:
    marcar("falhou", "rodar o teste anti-depurador", str(ex)[:200])
finally:
    _encerrar_arvore(proc)

# ---------- [2] localizar o programa de verdade (--onefile extrai para pasta temporaria) ----------
dizer("\n[2] Programa real extraido pelo --onefile (para o Ghidra olhar, em vez do invólucro)")
proc2 = None
alvo_ghidra = None
copia_real = None
t0 = time.time()
try:
    proc2 = subprocess.Popen([exe], cwd=base_dir)
    nome_exe = os.path.splitext(os.path.basename(exe))[0]
    pastas_busca = [base_dir, os.path.join(base_dir, nome_exe)]       # {PROGRAM_BASE} pode valer a pasta do exe ou esta pasta + nome
    achadas = []
    limite = time.time() + 40                                          # extrair ~80 MB com antivirus pode levar varios segundos
    while not achadas and time.time() < limite and proc2.poll() is None:
        time.sleep(1)
        for pb in pastas_busca:
            achadas += [d for d in glob.glob(os.path.join(pb, "CofreSenhas_em_uso_*"))
                        if os.path.isdir(d) and os.path.getmtime(d) >= t0 - 2]
    if not achadas:
        marcar("aviso", "pasta temporaria do --onefile nao encontrada",
               "procurei CofreSenhas_em_uso_* em " + " e ".join(pastas_busca) + "; o Ghidra vai analisar so o invólucro, como o REA ja fez")
    else:
        pasta_payload = max(achadas, key=os.path.getmtime)
        candidatos, tamanho_antes, estavel = [], -1, 0
        while time.time() < limite + 20 and proc2.poll() is None:   # espera a extracao terminar (tamanho do .exe parar de mudar)
            # O programa de verdade (codigo do cofre compilado) e a cofre_senhas.dll; se nao houver, cai para um .exe.
            candidatos = glob.glob(os.path.join(pasta_payload, "**", "cofre_senhas*.dll"), recursive=True) or \
                         [f for f in glob.glob(os.path.join(pasta_payload, "**", "*.exe"), recursive=True)
                          if "cofre" in os.path.basename(f).lower()] or \
                         glob.glob(os.path.join(pasta_payload, "**", "*.exe"), recursive=True)
            tam = os.path.getsize(max(candidatos, key=os.path.getsize)) if candidatos else -1
            estavel = estavel + 1 if (tam > 0 and tam == tamanho_antes) else 0
            tamanho_antes = tam
            if estavel >= 2:
                break
            time.sleep(1)
        if candidatos and estavel >= 2:
            origem = max(candidatos, key=os.path.getsize)
            marcar("passou", "programa real localizado", origem)
            if EH_WINDOWS:
                verificar_edicao_bloqueada(origem, pasta_payload)
            try:   # copia para a pasta de evidencias: a pasta temporaria some quando o programa fecha
                os.makedirs(os.path.join(EVID, "programa_real"), exist_ok=True)
                copia_real = os.path.join(EVID, "programa_real", os.path.basename(origem))
                shutil.copy2(origem, copia_real)
                alvo_ghidra = copia_real
            except OSError as ex:
                copia_real = None
                marcar("aviso", "nao consegui copiar o programa real para a pasta de evidencias", str(ex)[:200])
        elif candidatos:
            marcar("aviso", "o .exe de dentro da pasta temporaria ainda estava mudando de tamanho", pasta_payload)
        else:
            marcar("aviso", "pasta temporaria achada, mas sem cofre_senhas.dll nem .exe dentro", pasta_payload)
            try:   # diagnostico: mostra o que tem na pasta, para eu saber onde o programa real esta
                conteudo = []
                for raiz_, _pastas, arqs in os.walk(pasta_payload):
                    for a_ in arqs:
                        p_ = os.path.join(raiz_, a_)
                        conteudo.append((os.path.getsize(p_), os.path.relpath(p_, pasta_payload)))
                conteudo.sort(reverse=True)
                dizer(f"  [info]   {len(conteudo)} arquivo(s) na pasta temporaria; os maiores:")
                for tam_, rel_ in conteudo[:15]:
                    dizer(f"  [info]     {tam_/1048576:8.1f} MB  {rel_}")
            except OSError as ex:
                dizer(f"  [info]   nao consegui listar a pasta temporaria: {str(ex)[:120]}")
finally:
    _encerrar_arvore(proc2)

def preparar_exe_alterado(dados_exe, dados_dll):
    """Acha a cofre_senhas.dll dentro do .exe (o instalador nao comprime) e muda 1 byte INOFENSIVO: uma letra do texto
    'This program cannot be run in DOS mode', que o Windows nao executa. Devolve (bytes novos, posicao) ou (None, motivo)."""
    cab = dados_dll[:4096]
    pos = dados_exe.find(cab)
    if pos < 0:
        return None, "a DLL nao aparece inteira dentro do .exe (compactada?)"
    if dados_exe.find(cab, pos + 1) >= 0:
        return None, "o inicio da DLL aparece mais de uma vez dentro do .exe"
    msg = cab.find(b"This program cannot be run in DOS mode")
    if msg < 0:
        return None, "nao achei o texto do cabecalho DOS dentro da DLL"
    alvo = pos + msg + 5                       # a letra 'p' de 'program'
    novo = bytearray(dados_exe)
    novo[alvo] ^= 0x01                         # 'p' vira 'q'
    return bytes(novo), alvo - pos


def verificar_dll_alterada(exe, dll_original):
    """Roda uma COPIA do .exe com a DLL embutida alterada em 1 byte inofensivo e confere se o programa percebe.
    O .exe e a DLL verdadeiros nao sao tocados."""
    pasta = os.path.join(EVID, "exe_alterado")
    shutil.rmtree(pasta, ignore_errors=True)
    os.makedirs(pasta, exist_ok=True)
    copia = os.path.join(pasta, os.path.basename(exe))
    with open(exe, "rb") as f:
        dados_exe = f.read()
    with open(dll_original, "rb") as f:
        dados_dll = f.read()
    novo, info = preparar_exe_alterado(dados_exe, dados_dll)
    del dados_exe
    if novo is None:
        marcar("aviso", "DLL alterada: nao consegui preparar o teste", info)
        shutil.rmtree(pasta, ignore_errors=True)
        return
    with open(copia, "wb") as f:
        f.write(novo)
    deslocamento = info
    del novo
    proc3 = None
    try:
        t0 = time.time()
        proc3 = subprocess.Popen([copia], cwd=pasta)
        achada = []
        limite = time.time() + 40
        while not achada and time.time() < limite and proc3.poll() is None:
            time.sleep(1)
            for pb in (pasta, os.path.join(pasta, os.path.splitext(os.path.basename(copia))[0])):
                achada += [d for d in glob.glob(os.path.join(pb, "CofreSenhas_em_uso_*")) if os.path.isdir(d)]
        extraida = None
        estavel, ant = 0, -1
        while achada and time.time() < limite + 20 and proc3.poll() is None:
            cand = glob.glob(os.path.join(max(achada, key=os.path.getmtime), "**", "cofre_senhas*.dll"), recursive=True)
            tam = os.path.getsize(cand[0]) if cand else -1
            estavel = estavel + 1 if (tam > 0 and tam == ant) else 0
            ant = tam
            if estavel >= 2:
                extraida = cand[0]
                break
            time.sleep(1)
        if extraida is None:
            codigo = proc3.poll()
            if codigo is not None:
                marcar("passou", "DLL alterada: o programa nao chegou a abrir com o arquivo alterado", f"saiu com codigo {codigo}")
            else:
                marcar("aviso", "DLL alterada: nao consegui achar a DLL extraida da copia alterada")
            return
        with open(extraida, "rb") as f:
            lida = f.read()
        if len(lida) != len(dados_dll) or lida[deslocamento] == dados_dll[deslocamento]:
            marcar("aviso", "DLL alterada: a DLL extraida nao veio alterada; teste inconclusivo")
            return
        marcar("info", "a copia do programa extraiu uma DLL com 1 byte diferente do original")
        time.sleep(8)
        if proc3.poll() is None:
            marcar("aviso", "DLL alterada: o programa abriu e continuou rodando com uma DLL diferente da original: ja conhecido e aceito",
                   "o programa nao confere os proprios arquivos; a defesa e o SHA-256 do .exe (veja o texto abaixo)")
            dizer("  [info]   Explicacao: este e um achado, nao um erro do teste. Quem trocar um arquivo dentro do .exe nao e")
            dizer("  [info]   percebido pelo programa. A defesa hoje e conferir o SHA-256 do .exe (anotado em papel) e proteger")
            dizer("  [info]   a pasta; uma conferencia feita pelo proprio programa nao prova nada, porque o programa trocado")
            dizer("  [info]   poderia pular a conferencia. Por isso e aviso aceito (como CFG e Authenticode), nao falha.")
        else:
            marcar("passou", "DLL alterada: o programa se recusou a rodar com a DLL diferente", f"codigo {proc3.poll()}")
    except OSError as ex:
        marcar("aviso", "DLL alterada: erro ao rodar a copia alterada", str(ex)[:200])
    finally:
        _encerrar_arvore(proc3)
        time.sleep(1)
        shutil.rmtree(pasta, ignore_errors=True)


# ---------- [2b] adulteracao: 1 byte da DLL alterado numa copia do .exe ----------
dizer("\n[2b] DLL alterada em 1 byte (numa COPIA do .exe): o programa percebe?")
if EH_WINDOWS and copia_real and os.path.isfile(copia_real):
    try:
        verificar_dll_alterada(exe, copia_real)
    except (OSError, MemoryError) as ex:
        marcar("aviso", "DLL alterada: nao consegui fazer o teste", str(ex)[:200])
else:
    marcar("pulado", "DLL alterada", "precisa do Windows e da DLL do programa real extraida no passo [2]")

def _janela_de_aviso(pid_raiz):
    """True se algum processo da arvore de 'pid_raiz' tem uma caixa de mensagem do Windows (classe #32770) aberta."""
    if not EH_WINDOWS:
        return False
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.WinDLL("user32")
        achou = []

        def cb(hwnd, _):
            if not u.IsWindowVisible(hwnd):
                return True
            classe = ctypes.create_unicode_buffer(64)
            u.GetClassNameW(hwnd, classe, 64)
            if classe.value != "#32770":
                return True
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in _pids_da_arvore(pid_raiz):
                achou.append(hwnd)
            return True
        proto = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        u.EnumWindows(proto(cb), 0)
        return bool(achou)
    except (OSError, AttributeError, ValueError):
        return False


def _pids_da_arvore(pid_raiz):
    """Conjunto com o pid e todos os descendentes (o .exe --onefile abre um processo filho)."""
    import ctypes
    from ctypes import wintypes

    class PE(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]
    k = ctypes.WinDLL("kernel32")
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    snap = k.CreateToolhelp32Snapshot(2, 0)
    pares = []
    try:
        e = PE()
        e.dwSize = ctypes.sizeof(PE)
        ok = k.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            pares.append((e.th32ProcessID, e.th32ParentProcessID))
            ok = k.Process32NextW(snap, ctypes.byref(e))
    finally:
        k.CloseHandle(snap)
    todos = {pid_raiz}
    mudou = True
    while mudou:
        mudou = False
        for filho, pai in pares:
            if pai in todos and filho not in todos:
                todos.add(filho)
                mudou = True
    return todos


def verificar_arquivo_plantado(exe):
    """Liga o .exe e, assim que a pasta de extracao aparece (antes de a extracao terminar), coloca la um arquivo
    'zz_plantado.dll' (texto inofensivo, nao e uma DLL de verdade). O programa deve perceber o arquivo estranho ao
    conferir os proprios arquivos e FECHAR com codigo 7, sem abrir nenhuma tela."""
    pasta_exe = os.path.dirname(exe)
    nome_exe = os.path.splitext(os.path.basename(exe))[0]
    pastas_busca = [pasta_exe, os.path.join(pasta_exe, nome_exe)]
    antes = set()
    for pb in pastas_busca:
        antes |= set(glob.glob(os.path.join(pb, "CofreSenhas_em_uso_*")))
    proc4 = None
    plantado = None
    try:
        proc4 = subprocess.Popen([exe], cwd=pasta_exe)
        limite = time.time() + 40
        while plantado is None and time.time() < limite and proc4.poll() is None:
            for pb in pastas_busca:
                for d in glob.glob(os.path.join(pb, "CofreSenhas_em_uso_*")):
                    if d not in antes and os.path.isdir(d):
                        try:
                            alvo = os.path.join(d, "zz_plantado.dll")
                            with open(alvo, "wb") as f:
                                f.write(b"arquivo de teste da bateria 10: nao e uma DLL de verdade\n")
                            plantado = alvo
                        except OSError:
                            pass
                        break
            time.sleep(0.02)
        if plantado is None:
            marcar("aviso", "arquivo plantado: nao consegui colocar o arquivo na pasta de extracao a tempo; teste inconclusivo")
            return
        marcar("info", "arquivo de teste colocado na pasta de extracao do programa")
        # O aviso de adulteracao fica na tela ate alguem clicar OK, entao "fechou" pode demorar: vale tambem
        # enxergar a janela de aviso do processo (titulo "Arca", caixa de mensagem) e encerrar o programa a seguir.
        fim = time.time() + 90
        aviso = False
        while proc4.poll() is None and time.time() < fim and not aviso:
            aviso = _janela_de_aviso(proc4.pid)
            time.sleep(0.3)
        codigo = proc4.poll()
        if aviso:
            marcar("passou", "arquivo plantado: o programa percebeu o arquivo estranho e mostrou o aviso de adulteracao")
        elif codigo == 7:
            marcar("passou", "arquivo plantado: o programa percebeu o arquivo estranho e fechou (codigo 7)")
        elif codigo is None:
            marcar("falhou", "arquivo plantado: o programa abriu e continuou rodando com um arquivo estranho na sua pasta",
                   "a conferencia dos arquivos extraidos nao reagiu (esperado: aviso e fechar com codigo 7)")
        else:
            marcar("aviso", f"arquivo plantado: o programa fechou com codigo {codigo} (esperado 7); veja se foi por outro motivo")
    except OSError as ex:
        marcar("aviso", "arquivo plantado: erro ao rodar o teste", str(ex)[:200])
    finally:
        _encerrar_arvore(proc4)
        time.sleep(1)
        if plantado:
            try:
                os.remove(plantado)
            except OSError:
                pass


# ---------- [2c] arquivo estranho colocado na pasta de extracao ----------
dizer("\n[2c] Arquivo plantado na pasta de extracao: o programa percebe e fecha?")
if EH_WINDOWS:
    try:
        verificar_arquivo_plantado(exe)
    except (OSError, MemoryError) as ex:
        marcar("aviso", "arquivo plantado: nao consegui fazer o teste", str(ex)[:200])
else:
    marcar("pulado", "arquivo plantado", "precisa do Windows")

# ---------- [3] Ghidra: strings do programa real, so leitura ----------
dizer("\n[3] Ghidra (headless, so leitura): strings do programa real")
if alvo_ghidra is None:
    alvo_ghidra = exe
    dizer("  [info]   usando o invólucro (.exe principal), por nao ter achado o payload extraido")

java_home = achar_java() or _extrair_zip_local(os.path.join(PACOTES_JAVA, JAVA_ARQUIVO), JAVA_SHA256,
                                              PACOTES_JAVA, achar_java)
if java_home is None:
    if OFFLINE:
        marcar("pulado", "Java 21 nao encontrado e o modo e OFFLINE (nada e baixado)",
               "rode '3 - BAIXAR PACOTES' com internet, ou instale o Java 21")
        terminar()
    java_home = instalar_java()
    if java_home is None:
        terminar()
preparar_java(java_home)
dizer("  [info]   Java: " + ("o do sistema (21 ou mais novo)" if java_home == "SISTEMA" else java_home))

if OFFLINE:
    ghidra = achar_ghidra() or _extrair_zip_local(os.path.join(PACOTES_GHIDRA, GHIDRA_ARQUIVO), GHIDRA_SHA256,
                                                  PACOTES_GHIDRA, achar_ghidra)
    if ghidra is None:
        marcar("pulado", "Ghidra nao instalado e o modo e OFFLINE (nada e baixado)")
        terminar()
else:
    ghidra = (achar_ghidra()
              or _extrair_zip_local(os.path.join(PACOTES_GHIDRA, GHIDRA_ARQUIVO), GHIDRA_SHA256,
                                    PACOTES_GHIDRA, achar_ghidra)
              or instalar_ghidra())
    if ghidra is None:
        terminar()

os.makedirs(EVID, exist_ok=True)
strings, erro = analisar_strings(ghidra, alvo_ghidra, "strings_ghidra.txt")
if strings is None:
    marcar("falhou", "rodar o Ghidra headless", erro)
else:
    marcar("passou", f"leitura de strings concluida ({len(strings)} string(s))")
    achados = []
    for s in strings:
        if RUIDO_ESPERADO.search(s):
            continue  # texto normal da interface, nao e achado
        for pad in PADROES_SUSPEITOS:
            if pad.search(s):
                achados.append(s[:120])
                break
    if achados:
        marcar("aviso", f"{len(achados)} string(s) combinam com padrao de possivel segredo fixo",
               "; ".join(achados[:5]) + (" ..." if len(achados) > 5 else ""))
        dizer("  [info]   revise manualmente: strings podem ser falso-positivo (ex.: nome de variavel, comentario)")
    else:
        marcar("passou", "nenhuma string combinou com padrao de segredo fixo (chave/senha gravada no codigo)")

if copia_real:
    shutil.rmtree(os.path.dirname(copia_real), ignore_errors=True)    # a copia ja foi analisada; strings ficam em strings_ghidra.txt

terminar()
