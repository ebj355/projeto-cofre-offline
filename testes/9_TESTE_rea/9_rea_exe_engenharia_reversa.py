"""Engenharia reversa ESTATICA do CofreSenhas.exe compilado, com o REA (Reverse Engineer Anything,
https://github.com/morluto/rea, licenca MIT). O exe NUNCA e executado nem alterado: o REA so le os cabecalhos e tabelas do
arquivo. Nao precisa de Ghidra, Hopper nem IDA.

O que confere (REA 6.x, comandos estaticos, saida em JSON):
  * inspect-binary-hardening  -> ASLR (dynamic_base) e DEP (nx_compat) OBRIGATORIOS; CFG, Authenticode, HighEntropyVA, debug = avisos
  * inspect-pe-certificates   -> assinatura Authenticode (ausente = aviso aceito)
  * inspect-pe-imports        -> DLLs importadas; DLL de rede = aviso
  * inspect-pe-load-config    -> TLS callbacks e campos do load config (informativo)
  * o SHA-256 que o REA calcula tem de bater com o que este script calcula sozinho

Resultados:
  testes\\resultados\\resultado_rea_exe.txt                     (esta tela, em texto)
  testes\\resultados\\rea\\*.json                                (a saida bruta de cada comando do REA)
  testes\\resultados\\resultados completos\\RESULTADO_REA_EXE_COMPLETO.txt   (tela + resumo de cada comando)

Uso:  python 9_rea_exe_engenharia_reversa.py [CAMINHO\\CofreSenhas.exe] [LETRA_DO_PENDRIVE] [OFFLINE]
Variaveis: COFRE_PULAR_EXE=1 (pula)  COFRE_AUTO=1 (nao pergunta nada)  COFRE_REA_INSTALAR=1 (baixa o REA para pacotes_NAO_MEXER\\rea sem perguntar)
           COFRE_REA=caminho\\do\\rea  (usa este REA)  COFRE_EXE=caminho\\do\\exe
           COFRE_NODE_INSTALAR=1  (baixa o Node.js portatil para pacotes_NAO_MEXER\\node sem perguntar, se nao houver Node no PC)
O REA precisa de Node.js 22.19+ ou 24.11+. O Node portatil fica em pacotes_NAO_MEXER\\node (nada e instalado no Windows) e e usado
de preferencia ao do sistema; o '3 - BAIXAR PACOTES' ja deixa o .zip la.
Sai com 0 (sem falhas; PULADO nao e falha) ou 1 (alguma verificacao FALHOU)."""
import os, sys, re, json, shutil, hashlib, platform, subprocess, time, datetime, glob, zipfile, urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, OSError):
    pass

REA_VERSAO_TESTADA = "6.10.1"              # versao com que estas verificacoes foram escritas e testadas
REA_PACOTE = "rea-agents"                  # nome do pacote no npm (o comando se chama "rea")
AQUI = os.path.dirname(os.path.abspath(__file__))
TESTES = os.path.abspath(os.path.join(AQUI, ".."))
RAIZ = os.path.abspath(os.path.join(TESTES, ".."))
RESULTADOS = os.path.join(TESTES, "resultados")
COMPLETOS = os.path.join(RESULTADOS, "resultados completos")
EVID = os.path.join(RESULTADOS, "rea")
PACOTES_REA = os.path.join(RAIZ, "pacotes_NAO_MEXER", "rea")   # copia do REA guardada no projeto (uso offline)
# Node.js portatil. O REA 6.x exige Node 22.x (>=22.23.4), 24.x (>=24.22.1) ou 26.12.1+; o 24.14.1 usado antes e RECUSADO por ele.
# Fonte oficial: nodejs.org. NODE_SHA256 vazio = o script baixa o SHASUMS256.txt da MESMA versao no nodejs.org, confere o
# .zip por ele e MOSTRA o hash na tela: copie-o para ca para fixar (assim a conferencia deixa de depender do site).
NODE_VERSAO = "24.22.1"
NODE_ARQUIVO = f"node-v{NODE_VERSAO}-win-x64.zip"
NODE_URL = f"https://nodejs.org/dist/v{NODE_VERSAO}/{NODE_ARQUIVO}"
NODE_SHA256 = ""                      # ainda nao fixado para a versao nova (veja acima)  # pragma: allowlist secret (SHA-256 público do arquivo oficial, não é segredo)
PACOTES_NODE = os.path.join(RAIZ, "pacotes_NAO_MEXER", "node")
ARG = sys.argv[1:]
OFFLINE = any(a.upper() == "OFFLINE" for a in ARG)
AUTO = bool(os.environ.get("COFRE_AUTO"))
LETRA = next((a[0].upper() for a in ARG if re.fullmatch(r"[A-Za-z]:?\\?", a)), None)
CAMINHO_ARG = next((a for a in ARG if a.lower().endswith(".exe")), None)

LOG, RES, RESUMOS = [], [], {}
REDE = {"ws2_32.dll", "wsock32.dll", "winhttp.dll", "wininet.dll", "urlmon.dll", "dnsapi.dll", "mswsock.dll",
        "netapi32.dll", "wlanapi.dll", "websocket.dll", "httpapi.dll"}


def dizer(texto=""):
    """Mostra e guarda uma linha do relatorio."""
    print(texto, flush=True)
    LOG.append(texto)


def marcar(estado, nome, detalhe=""):
    """Registra uma verificacao. estado: passou | falhou | aviso | info | pulado."""
    rotulo = {"passou": "[PASSOU]", "falhou": "[FALHOU]", "aviso": "[AVISO] ", "info": "[info]  ", "pulado": "[PULADO]"}[estado]
    RES.append((estado, nome))
    dizer(f"  {rotulo} {nome}" + (f"  -> {detalhe}" if detalhe else ""))


def rodar(cmd, tempo=300):
    """Executa um comando sem janela, sem entrada e com limite de tempo. Devolve (codigo, saida, erro)."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=tempo, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout or "", p.stderr or ""
    except subprocess.TimeoutExpired:
        return 124, "", f"tempo esgotado ({tempo}s)"
    except OSError as ex:
        return 127, "", f"{type(ex).__name__}: {ex}"


def json_de(texto):
    """Le o JSON de uma saida (tolera linhas de aviso antes do primeiro '{')."""
    try:
        return json.loads(texto)
    except ValueError:
        i = texto.find("{")
        if i >= 0:
            try:
                return json.loads(texto[i:])
            except ValueError:
                return None
    return None


def perguntar_sn(pergunta):
    """S/N no teclado. Sem teclado (automacao) ou COFRE_AUTO: devolve False, sem perguntar."""
    if AUTO or not sys.stdin or not sys.stdin.isatty():
        return False
    try:
        return input(f"  {pergunta} (S = sim, N = nao): ").strip().upper().startswith("S")
    except (EOFError, OSError):
        return False


def sha256_de(caminho):
    """SHA-256 do arquivo, lido em blocos."""
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def salvar_relatorio(tem_resumos=True):
    """Grava o texto em testes\\resultados e a versao COMPLETA em testes\\resultados\\resultados completos."""
    try:
        os.makedirs(COMPLETOS, exist_ok=True)
        with open(os.path.join(RESULTADOS, "resultado_rea_exe.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(LOG) + "\n")
        with open(os.path.join(COMPLETOS, "RESULTADO_REA_EXE_COMPLETO.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(LOG) + "\n")
            if tem_resumos and RESUMOS:
                f.write("\n\n==================== SAIDA DO REA (resumo de cada comando; o bruto esta em testes\\resultados\\rea) "
                        "====================\n")
                for nome, dados in RESUMOS.items():
                    f.write(f"\n--- {nome} ---\n")
                    f.write(json.dumps(dados, ensure_ascii=False, indent=1)[:120000] + "\n")
        dizer(f"  Resultado: {os.path.join(RESULTADOS, 'resultado_rea_exe.txt')}")
        dizer(f"  Resultado completo: {os.path.join(COMPLETOS, 'RESULTADO_REA_EXE_COMPLETO.txt')}")
    except OSError as ex:
        dizer(f"  [AVISO] nao consegui gravar o relatorio: {ex}")


def terminar(codigo=None):
    """Resumo final, relatorio em disco e codigo de saida."""
    falhas = sum(1 for e, _ in RES if e == "falhou")
    avisos = sum(1 for e, _ in RES if e == "aviso")
    ok = sum(1 for e, _ in RES if e == "passou")
    dizer("")
    dizer(f"=== RESULTADO REA: {ok} passaram, {falhas} falharam, {avisos} aviso(s), "
          f"{sum(1 for e, _ in RES if e == 'pulado')} pulado(s) ===")
    if falhas:
        dizer("Verificacoes que falharam:")
        for e, n in RES:
            if e == "falhou":
                dizer("  - " + n)
    salvar_relatorio()
    sys.exit(codigo if codigo is not None else (1 if falhas else 0))


# ---------------------------------------------------------------------------------------------------------------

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
    """Procura o CofreSenhas.exe: argumento, variaveis de ambiente (qualquer uma que aponte para um CofreSenhas*.exe, como a
    que o _achar_exe.bat define), pastas conhecidas, pendrive e uma busca rasa na pasta do projeto."""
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
    if LETRA:
        pastas += [f"{LETRA}:\\", f"{LETRA}:\\CofreSenhas"]
    for p in pastas:
        c = _exe_na_pasta(p)  # nome normal ou de disfarce
        if c:
            return c
    pular = {"testes", ".git", "pacotes_NAO_MEXER", "__pycache__", "logs_de_compilacao", "CACHE_PROJETO_NAO_MEXER", "documentacao"}
    for atual, subs, arqs in os.walk(RAIZ):
        subs[:] = [s for s in subs if s not in pular and not s.startswith(("venv", "_venv", "ambiente_virtual"))]
        if atual[len(RAIZ):].count(os.sep) >= 3:
            subs[:] = []
        for a in arqs:
            if a.lower() == "cofresenhas.exe":
                return os.path.join(atual, a)
    return None


def achar_rea():
    """Devolve o comando do REA (lista) ou None. Ordem: COFRE_REA, 'rea' no PATH, pasta global do npm."""
    explicito = os.environ.get("COFRE_REA")
    if explicito and os.path.isfile(explicito):
        return [explicito]
    achado = shutil.which("rea")
    if achado:
        return [achado]
    npm = shutil.which("npm")
    if npm:
        cod, saida, _ = rodar([npm, "prefix", "-g"], 60)
        prefixo = saida.strip().splitlines()[-1] if cod == 0 and saida.strip() else ""
        for nome in ("rea.cmd", "rea.exe", os.path.join("bin", "rea"), "rea"):
            c = os.path.join(prefixo, nome) if prefixo else ""
            if c and os.path.isfile(c):
                return [c]
    return None


def achar_rea_local():
    """O REA guardado DENTRO do projeto (pacotes_NAO_MEXER\\rea): funciona sem internet e nao mexe no npm global do computador.
    COFRE_REA (caminho explicito) continua tendo prioridade."""
    explicito = os.environ.get("COFRE_REA")
    if explicito and os.path.isfile(explicito):
        return [explicito]
    pasta_bin = os.path.join(PACOTES_REA, "node_modules", ".bin")
    for nome in ("rea.cmd", "rea.exe", "rea"):
        c = os.path.join(pasta_bin, nome)
        if os.path.isfile(c):
            return [c]
    return None


def achar_node_local():
    """Pasta do Node.js portatil DA VERSAO PEDIDA (NODE_VERSAO) em pacotes_NAO_MEXER\\node, com node.exe e npm.cmd, ou None.
    Pastas de outras versoes sao ignoradas de proposito: uma antiga fazia o REA recusar o Node e a bateria falhar."""
    for p in glob.glob(os.path.join(PACOTES_NODE, f"node-v{NODE_VERSAO}-win-x64")):
        if os.path.isfile(os.path.join(p, "node.exe")) and os.path.isfile(os.path.join(p, "npm.cmd")):
            return p
    return None


def extrair_node_local():
    """Se o .zip do Node ja esta em pacotes_NAO_MEXER\\node e o SHA-256 confere, so extrai (sem internet)."""
    zip_path = os.path.join(PACOTES_NODE, NODE_ARQUIVO)
    if not os.path.isfile(zip_path):
        return None
    if not NODE_SHA256:
        return None                       # sem hash fixado nao da para conferir offline: baixa de novo e confere pelo SHASUMS256.txt
    if sha256_de(zip_path) != NODE_SHA256:
        marcar("aviso", f"{NODE_ARQUIVO} em pacotes_NAO_MEXER\\node nao confere (SHA-256); ignorado")
        return None
    dizer(f"  [info]   usando {NODE_ARQUIVO} ja guardado em pacotes (SHA-256 conferido); extraindo ...")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(PACOTES_NODE)
    return achar_node_local()


def instalar_node():
    """Baixa o Node.js portatil para pacotes_NAO_MEXER\\node (so com permissao). Nao instala nada no Windows. Devolve a pasta ou None."""
    quer = (os.environ.get("COFRE_NODE_INSTALAR") == "1" or os.environ.get("COFRE_REA_INSTALAR") == "1"
            or perguntar_sn(f"Nao ha Node.js no PC (o REA precisa). Baixar o Node.js portatil {NODE_ARQUIVO} (~38 MB) "
                            f"do nodejs.org para pacotes_NAO_MEXER\\node e conferir o SHA-256? Nao instala nada no Windows."))
    if not quer:
        marcar("pulado", "Node.js nao encontrado (download nao autorizado)",
               f"baixe {NODE_URL} e extraia em pacotes_NAO_MEXER\\node, ou instale o Node.js LTS")
        return None
    zip_path = os.path.join(PACOTES_NODE, NODE_ARQUIVO)
    try:
        os.makedirs(PACOTES_NODE, exist_ok=True)
        dizer(f"  Baixando o Node.js ({NODE_URL}) ...")
        urllib.request.urlretrieve(NODE_URL, zip_path)
    except OSError as ex:
        marcar("falhou", "baixar o Node.js", str(ex)[:200])
        return None
    obtido = sha256_de(zip_path)
    esperado = NODE_SHA256
    if not esperado:
        try:
            with urllib.request.urlopen(f"https://nodejs.org/dist/v{NODE_VERSAO}/SHASUMS256.txt", timeout=60) as r:
                for linha in r.read().decode("utf-8", "replace").splitlines():
                    partes = linha.split()
                    if len(partes) == 2 and partes[1] == NODE_ARQUIVO:
                        esperado = partes[0].lower()
        except OSError as ex:
            marcar("falhou", "baixar o SHASUMS256.txt do Node.js", str(ex)[:200])
            os.remove(zip_path)
            return None
        if esperado:
            dizer(f"  [info]   hash oficial do {NODE_ARQUIVO}: {esperado}  <- copie para NODE_SHA256 neste script para fixar")
    if not esperado or obtido != esperado:
        marcar("falhou", "SHA-256 do download do Node.js nao confere",
               f"esperado {esperado[:16] or '(nao achei)'}..., obtido {obtido[:16]}... -- arquivo apagado, nao uso")
        os.remove(zip_path)
        return None
    dizer("  [info]   SHA-256 do Node.js conferido; extraindo ...")
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(PACOTES_NODE)
    return achar_node_local()  # o .zip fica em pacotes_NAO_MEXER\\node para reinstalar sem internet


def instalar_rea(tem_alternativa=False):
    """Baixa o REA para pacotes_NAO_MEXER\\rea (so com permissao: pergunta, ou COFRE_REA_INSTALAR=1). Nao usa o npm global.
    tem_alternativa=True: ja existe um REA em outro lugar, entao recusar ou falhar aqui nao e erro. Devolve o comando ou None."""
    def sem_sucesso(estado, nome, detalhe=""):
        if not tem_alternativa:
            marcar(estado, nome, detalhe)
        elif estado == "falhou":
            marcar("aviso", nome, detalhe)

    npm = shutil.which("npm")
    if not npm:
        sem_sucesso("pulado", "REA nao instalado e o Node.js/npm nao foi encontrado",
                    "instale o Node.js LTS em https://nodejs.org e rode de novo")
        return None
    comando = f'npm install --prefix "{PACOTES_REA}" {REA_PACOTE}@{REA_VERSAO_TESTADA}'
    pergunta = ("O REA ja esta no computador, mas nao ha copia em pacotes_NAO_MEXER\\rea (para usar sem internet). Baixar uma copia agora?"
                if tem_alternativa else f"O REA nao esta instalado. Baixar para pacotes_NAO_MEXER\\rea com: {comando} ?")
    quer = os.environ.get("COFRE_REA_INSTALAR") == "1" or perguntar_sn(pergunta)
    if not quer:
        sem_sucesso("pulado", "REA nao instalado (instalacao nao autorizada)",
                    f"para instalar: {comando}   (ou, sem instalar: npx -y {REA_PACOTE}@latest --version)")
        return None
    dizer(f"  Baixando o REA para {PACOTES_REA} ... pode levar alguns minutos.")
    try:
        os.makedirs(PACOTES_REA, exist_ok=True)
        pj = os.path.join(PACOTES_REA, "package.json")
        if not os.path.isfile(pj):
            with open(pj, "w", encoding="utf-8") as f:
                f.write('{"name": "rea-local", "version": "1.0.0", "private": true}\n')
    except OSError as ex:
        sem_sucesso("falhou", "criar a pasta pacotes_NAO_MEXER\\rea", str(ex)[:200])
        return None
    cod, saida, erro = rodar([npm, "install", "--prefix", PACOTES_REA, f"{REA_PACOTE}@{REA_VERSAO_TESTADA}",
                              "--no-audit", "--no-fund"], 900)
    if cod != 0:
        sem_sucesso("falhou", "baixar o REA com o npm",
                    (erro or saida).strip().splitlines()[-1][:200] if (erro or saida).strip() else f"codigo {cod}")
        return None
    achado = achar_rea_local()
    if achado is None:
        sem_sucesso("falhou", "REA baixado, mas o comando nao apareceu em pacotes_NAO_MEXER\\rea\\node_modules\\.bin")
    return achado


# ---------------------------------------------------------------------------------------------------------------
dizer("=== REA: engenharia reversa estatica do CofreSenhas.exe compilado ===")
dizer(f"Data: {datetime.datetime.now():%Y-%m-%d %H:%M:%S} | {platform.system()} {platform.version()} | Python {sys.version.split()[0]}")
dizer(f"Pasta dos resultados: {RESULTADOS}")

if os.environ.get("COFRE_PULAR_EXE"):
    marcar("pulado", "REA no exe compilado", "voce respondeu N na pergunta do CofreSenhas.exe")
    terminar(0)

exe = achar_exe()
if not exe and not AUTO and sys.stdin and sys.stdin.isatty():
    try:
        digitado = input("  Nao achei o CofreSenhas.exe. Digite o caminho completo (ou Enter para pular): ").strip().strip('"')
    except (EOFError, OSError):
        digitado = ""
    if digitado and os.path.isfile(digitado):
        exe = os.path.abspath(digitado)
if not exe:
    marcar("pulado", "CofreSenhas.exe nao encontrado", "compile primeiro (1 - INSTALAR O COFRE) ou passe o caminho como argumento")
    terminar(0)
tamanho = os.path.getsize(exe)
meu_sha = sha256_de(exe)
dizer(f"Exe: {exe}")
dizer(f"Tamanho: {tamanho} bytes | SHA-256 (calculado aqui): {meu_sha}")

# ---------- 0) o REA esta instalado? ----------
dizer("\n[0] REA instalado e pronto")
# Node.js: usa o portatil de pacotes_NAO_MEXER\\node (de preferencia); senao o do sistema; senao oferece baixar o portatil.
node_dir = achar_node_local() or extrair_node_local()
if node_dir is None and not shutil.which("node") and not OFFLINE:
    node_dir = instalar_node()
if node_dir:
    os.environ["PATH"] = node_dir + os.pathsep + os.environ.get("PATH", "")
    dizer(f"  [info]   Node.js portatil: {node_dir}")
elif not shutil.which("node"):
    if not any(e == "pulado" and "Node.js" in n for e, n in RES):
        marcar("pulado", "Node.js nao encontrado e o modo e OFFLINE (nada e baixado)",
               "rode '3 - BAIXAR PACOTES' com internet, ou instale o Node.js LTS")
    terminar()
base = achar_rea_local()
if base is None:
    outro = achar_rea()          # 'rea' no PATH ou no npm global (plano B)
    if OFFLINE:
        base = outro
        if base is None:
            marcar("pulado", "REA nao instalado e o modo e OFFLINE (nada e baixado)",
                   "com internet, rode uma vez sem OFFLINE: o REA e guardado em pacotes_NAO_MEXER\\rea e depois funciona sem internet")
    else:
        base = instalar_rea(tem_alternativa=outro is not None) or outro
        if base is not None and base == outro:
            dizer("  [info]   usando o REA do npm global/PATH (nao ha copia em pacotes_NAO_MEXER\\rea)")
if base is None:
    terminar()
cod, saida, erro = rodar(base + ["--version", "--json"], 600)
ver = json_de(saida) if cod == 0 else None
if not ver:
    marcar("falhou", "rea --version", (erro or saida or f"codigo {cod}").strip()[:200])
    terminar()
marcar("passou", f"REA encontrado: {base[0]}", f"versao {ver.get('version')} | Node {ver.get('runtime', {}).get('version')}")
satisfeito = bool(ver.get("supported_runtime", {}).get("satisfied"))
marcar("passou" if satisfeito else "falhou", "versao do Node.js aceita pelo REA",
       f"exige {ver.get('supported_runtime', {}).get('range')}" if not satisfeito else "")
if ver.get("version") != REA_VERSAO_TESTADA:
    marcar("info", f"versao do REA diferente da testada ({REA_VERSAO_TESTADA})", "as verificacoes leem campos que podem mudar; avise se algo falhar sem motivo")
os.makedirs(EVID, exist_ok=True)


FLAG_LIMITE = []   # flag que aumenta o limite de leitura do REA (descoberta so se precisar; guardada para os proximos comandos)


def descobrir_flag_limite(sub):
    """O REA le no maximo 64 MB por padrao (max_file_bytes) e o exe compilado passa disso. Procura no --help do comando o nome
    da opcao que aumenta o limite; se o --help nao disser, tenta os dois nomes mais provaveis."""
    achados = []
    for ajuda in ([sub, "--help"], ["--help"]):
        cod, saida, erro = rodar(base + ajuda, 120)
        for m in re.finditer(r"--max[-_]file[-_]bytes", (saida or "") + (erro or "")):
            if m.group(0) not in achados:
                achados.append(m.group(0))
        if achados:
            break
    return achados or ["--max-file-bytes", "--max_file_bytes"]


def comando_rea(sub, arquivo_saida):
    """Roda um comando estatico do REA no exe, guarda o JSON bruto e devolve (dados, mensagem_de_erro).
    Se o REA recusar o exe por tamanho (max_file_bytes), repete com o limite aumentado."""
    extra = list(FLAG_LIMITE[:2])
    cod, saida, erro = rodar(base + [sub, exe, "--json"] + extra, 300)
    if cod != 0 and "max_file_bytes" in (saida + erro) and not extra:
        limite = str(max(128 * 1024 * 1024, tamanho * 2))
        dizer(f"  [info]   o REA limita a leitura a 64 MB por padrao e o exe tem {tamanho} bytes: repetindo com limite de {limite} bytes")
        for flag in descobrir_flag_limite(sub):
            cod, saida, erro = rodar(base + [sub, exe, "--json", flag, limite], 300)
            if cod == 0 or "max_file_bytes" not in (saida + erro) and "unknown" not in (saida + erro).lower():
                FLAG_LIMITE[:] = [flag, limite]
                break
    try:
        with open(os.path.join(EVID, arquivo_saida), "w", encoding="utf-8") as f:
            f.write(saida)
    except OSError:
        pass
    dados = json_de(saida)
    if cod != 0 or not isinstance(dados, dict) or "normalized_result" not in dados:
        motivo = (erro or saida or f"codigo {cod}").strip().replace("\n", " ")[:220]
        return None, motivo
    RESUMOS[sub] = dados.get("normalized_result")
    return dados, ""


# ---------- 1) endurecimento do executavel ----------
dizer("\n[1] Protecoes do executavel (ASLR, DEP, CFG...)")
dados, erro = comando_rea("inspect-binary-hardening", "hardening.json")
if not dados:
    marcar("falhou", "inspect-binary-hardening", erro)
else:
    n = dados["normalized_result"]
    sha_rea = (n.get("artifact") or {}).get("sha256")
    marcar("passou" if sha_rea == meu_sha else "falhou", "o SHA-256 do REA bate com o calculado aqui (mesmo arquivo lido)",
           "" if sha_rea == meu_sha else f"REA={sha_rea} aqui={meu_sha}")
    imagens = n.get("images") or []
    analisadas = [i for i in imagens if i.get("status") == "parsed"]
    marcar("passou" if analisadas and len(analisadas) == len(imagens) else "falhou",
           "cabecalho PE lido por completo", "" if analisadas else "; ".join(str(i.get("reason")) for i in imagens)[:160])
    for img in analisadas:
        linhas = {r.get("property"): r for r in img.get("rows") or []}
        estado = lambda p: (linhas.get(p) or {}).get("state", "ausente")
        for prop, nome in (("dynamic_base", "ASLR (endereco base aleatorio)"), ("nx_compat", "DEP/NX (pilha e dados nao executam)")):
            marcar("passou" if estado(prop) == "enabled" else "falhou", f"{nome}: obrigatorio", f"{prop} = {estado(prop)}")
        if img.get("bits") == 64:
            marcar("passou" if estado("high_entropy_va") == "enabled" else "aviso",
                   "ASLR de alta entropia (64 bits)", f"high_entropy_va = {estado('high_entropy_va')}")
        marcar("passou" if estado("guard_cf") == "enabled" else "aviso",
               "Control Flow Guard (CFG)" + ("" if estado("guard_cf") == "enabled" else " desligado: ja conhecido e aceito"),
               f"guard_cf = {estado('guard_cf')}; cfg_instrumented = {estado('cfg_instrumented')}")
        marcar("passou" if estado("authenticode_present") == "enabled" else "aviso",
               "assinatura Authenticode" + ("" if estado("authenticode_present") == "enabled" else " ausente: ja conhecido e aceito"),
               f"authenticode_present = {estado('authenticode_present')}")
        if estado("debug_record_present") == "enabled":
            marcar("aviso", "o exe tem registro de depuracao (pode guardar o caminho do projeto no PC de quem compilou)",
                   "debug_record_present = enabled")
        marcar("info", "outras propriedades", f"force_integrity = {estado('force_integrity')}; no_seh = {estado('no_seh')}")

# ---------- 2) assinatura ----------
dizer("\n[2] Assinatura digital (tabela Authenticode)")
dados, erro = comando_rea("inspect-pe-certificates", "certificados.json")
if not dados:
    marcar("falhou", "inspect-pe-certificates", erro)
else:
    n = dados["normalized_result"]
    entradas = n.get("entries") or []
    if entradas:
        marcar("info", f"{len(entradas)} entrada(s) na tabela de certificados (a validade da assinatura NAO e verificada pelo REA)",
               json.dumps(entradas[0], ensure_ascii=False)[:300])
    else:
        marcar("aviso", "sem tabela de certificados (exe sem assinatura): ja conhecido e aceito")
    marcar("passou" if (n.get("coverage") or {}).get("status") == "complete" else "aviso", "leitura da tabela completa",
           str((n.get("coverage") or {}).get("status")))

# ---------- 3) importacoes ----------
dizer("\n[3] DLLs que o exe importa")
dados, erro = comando_rea("inspect-pe-imports", "importacoes.json")
if not dados:
    marcar("falhou", "inspect-pe-imports", erro)
else:
    n = dados["normalized_result"]
    dlls = [i.get("name", "?") for i in (n.get("imports") or [])] + [i.get("name", "?") for i in (n.get("delay_imports") or [])]
    marcar("passou" if (n.get("coverage") or {}).get("status") == "complete" else "aviso", "tabela de importacao lida por completo",
           f"{len(dlls)} DLL(s), {(n.get('coverage') or {}).get('imports')} funcao(oes)")
    marcar("info", "DLLs importadas", ", ".join(sorted(dlls, key=str.lower)) or "nenhuma")
    rede = sorted(d for d in dlls if d.lower() in REDE)
    marcar("aviso" if rede else "passou", "nenhuma DLL de rede importada direto pelo exe" if not rede else
           "o exe importa DLL de rede direto (confira com o teste de rede do processo)", ", ".join(rede))
    if n.get("issues"):
        marcar("aviso", "o REA relatou problemas na tabela de importacao", json.dumps(n["issues"], ensure_ascii=False)[:300])

# ---------- 4) TLS e load config ----------
dizer("\n[4] TLS callbacks e configuracao de carga")
dados, erro = comando_rea("inspect-pe-load-config", "load_config.json")
if not dados:
    marcar("falhou", "inspect-pe-load-config", erro)
else:
    n = dados["normalized_result"]
    marcar("info", "TLS callbacks", f"{n.get('examined_callbacks', 0)} callback(s)" if n.get("tls") else "sem diretorio TLS")
    marcar("info", "load config (campos de protecao)",
           json.dumps(n.get("load_config"), ensure_ascii=False)[:300] if n.get("load_config") else "sem diretorio load config")

# ---------- 5) arquivo .sha256 ao lado do exe ----------
lateral = os.path.join(os.path.dirname(exe), "CofreSenhas.sha256")
if os.path.isfile(lateral):
    try:
        conteudo = open(lateral, encoding="utf-8", errors="replace").read().lower()
        marcar("info", "CofreSenhas.sha256 ao lado do exe contem o hash deste exe", "sim" if meu_sha in conteudo else "nao (o arquivo pode guardar outro hash)")
    except OSError:
        pass

terminar()
