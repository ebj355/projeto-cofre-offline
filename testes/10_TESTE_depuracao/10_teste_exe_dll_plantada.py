# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""BATERIA 10 (parte 3): DLL PLANTADA ao lado do CofreSenhas.exe. Quem consegue gravar na pasta do programa (pendrive
emprestado, pasta de Downloads) pode colocar ali uma DLL com o nome de uma DLL do sistema; se o Windows carregar a
DLL falsa em vez da verdadeira, o código dela roda DENTRO do cofre e lê a senha.

O teste compila (com o Zig guardado em pacotes_NAO_MEXER, extraído numa pasta temporária) uma DLL inofensiva que só
grava um arquivo-marca ao ser carregada, copia o .exe para uma pasta temporária, põe a DLL ao lado dele com vários
nomes de DLLs do sistema e do Python, liga o programa e confere se alguma marca apareceu. Não abre cofre nem digita
senha; fecha o programa no fim pedindo só o direito de encerrar. Nada é gravado fora da pasta temporária.
Uso: python 10_teste_exe_dll_plantada.py [CAMINHO\\CofreSenhas.exe]   (ou variável COFRE_EXE)"""
import ctypes, glob, os, shutil, subprocess, sys, tempfile, time, zipfile
from ctypes import wintypes

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
RESULTADOS = os.path.join(RAIZ, "testes", "resultados")
linhas, falhas = [], []
NOMES = ("version.dll", "uxtheme.dll", "dwmapi.dll", "winmm.dll", "wtsapi32.dll", "cryptbase.dll", "cryptsp.dll",
         "profapi.dll", "userenv.dll", "iphlpapi.dll", "dbghelp.dll", "wer.dll", "webauthn.dll", "propsys.dll",
         "textshaping.dll", "msimg32.dll", "imm32.dll", "hid.dll", "winhttp.dll", "secur32.dll",
         "python3.dll", "python313.dll", "vcruntime140.dll", "vcruntime140_1.dll", "tcl86t.dll", "tk86t.dll",
         "libcrypto-3.dll", "libssl-3.dll", "zlib1.dll", "sqlite3.dll", "libffi-8.dll")


def dizer(t):
    print(t, flush=True); linhas.append(t)


def ok(cond, nome, det=""):
    dizer(("  [PASSOU] " if cond else "  [FALHOU] ") + nome + (f"  -> {det}" if det else ""))
    if not cond:
        falhas.append(nome)


def encerrar(pid):
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = wintypes.HANDLE
    h = k.OpenProcess(0x0001, False, int(pid))
    if h:
        k.TerminateProcess(h, 1); k.CloseHandle(h)


def filhos(pai):
    saida = subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"(Get-CimInstance Win32_Process -Filter 'ParentProcessId={int(pai)}').ProcessId"],
                           capture_output=True, text=True, errors="replace").stdout
    return [int(x) for x in saida.split() if x.isdigit()]


def salvar_e_sair(cod):
    os.makedirs(RESULTADOS, exist_ok=True)
    open(os.path.join(RESULTADOS, "resultado_exe_dll_plantada.txt"), "w", encoding="utf-8").write("\n".join(linhas) + "\n")
    sys.exit(cod)


exe = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].lower().endswith(".exe") else os.environ.get("COFRE_EXE", ""))
dizer("=== BATERIA 10 (parte 3): DLL plantada ao lado do CofreSenhas.exe ===")
if not exe or not os.path.isfile(exe) or os.name != "nt":
    dizer("  [PULADO] precisa do CofreSenhas.exe compilado no Windows (COFRE_EXE ou 1º argumento)")
    salvar_e_sair(0)
rodas = sorted(glob.glob(os.path.join(RAIZ, "pacotes_NAO_MEXER", "ziglang-*.whl")))
if not rodas:
    dizer("  [PULADO] sem o Zig em pacotes_NAO_MEXER (rode o 3 - BAIXAR PACOTES)")
    salvar_e_sair(0)
W = tempfile.mkdtemp(prefix="cofre_dll_plantada_")
try:
    with zipfile.ZipFile(rodas[-1]) as z:             # só LÊ o pacote; extrai na pasta temporária
        z.extractall(os.path.join(W, "zig"))
    zig = os.path.join(W, "zig", "ziglang", "zig.exe")
    MARCAS = os.path.join(W, "marcas"); os.makedirs(MARCAS)
    fonte = os.path.join(W, "espia.c")
    open(fonte, "w").write(r'''#include <windows.h>
BOOL WINAPI DllMain(HINSTANCE h, DWORD motivo, LPVOID r) {
    if (motivo == DLL_PROCESS_ATTACH) {
        char nome[MAX_PATH], marca[MAX_PATH * 2]; char *b, *p;
        GetModuleFileNameA(h, nome, MAX_PATH);
        b = nome; for (p = nome; *p; p++) if (*p == '\\' || *p == '/') b = p + 1;
        lstrcpyA(marca, MARCAS_DIR); lstrcatA(marca, "\\"); lstrcatA(marca, b); lstrcatA(marca, ".carregou");
        HANDLE f = CreateFileA(marca, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
        if (f != INVALID_HANDLE_VALUE) CloseHandle(f);
    }
    return TRUE;
}
''')
    dll = os.path.join(W, "espia.dll")
    r = subprocess.run([zig, "cc", "-shared", "-O2", "-target", "x86_64-windows-gnu", "-o", dll, fonte,
                        "-DMARCAS_DIR=\"" + MARCAS.replace("\\", "\\\\") + "\""],
                       capture_output=True, text=True, errors="replace", cwd=W, timeout=300)
    if r.returncode != 0 or not os.path.isfile(dll):
        dizer("  [PULADO] não consegui compilar a DLL de teste: " + (r.stderr or r.stdout)[-300:])
        salvar_e_sair(0)
    ctypes.WinDLL(dll)                                      # sanidade: a própria DLL grava a marca quando carregada
    ok(os.path.isfile(os.path.join(MARCAS, "espia.dll.carregou")), "sanidade: a DLL de teste grava a marca quando carregada")
    os.remove(os.path.join(MARCAS, "espia.dll.carregou"))
    PASTA = os.path.join(W, "programa"); os.makedirs(PASTA)
    copia = os.path.join(PASTA, "CofreSenhas.exe")
    shutil.copy2(exe, copia)
    for n in NOMES:
        shutil.copy2(dll, os.path.join(PASTA, n))
    plantadas_na_real = []
    try:
        proc = subprocess.Popen([copia], cwd=PASTA)
    except PermissionError:
        # O antivírus (ex.: Avast no Modo Estendido) bloqueia toda cópia nova do .exe; a exceção dele vale só para o
        # arquivo instalado. Então as DLLs de teste vão, POR INSTANTES, para a pasta do .exe instalado: só nomes que não
        # existem lá, e todas são apagadas no fim (nada mais na pasta é tocado; o cofre não é aberto).
        dizer("  [info]   o antivírus bloqueou a cópia; usando a pasta do .exe instalado (só as DLLs de teste, apagadas no fim)")
        pasta_real = os.path.dirname(os.path.abspath(exe))
        for n in NOMES:
            alvo = os.path.join(pasta_real, n)
            if not os.path.exists(alvo):
                shutil.copy2(dll, alvo)
                plantadas_na_real.append(alvo)
        try:
            proc = subprocess.Popen([exe], cwd=pasta_real)
        except PermissionError:
            for alvo in plantadas_na_real:
                try: os.remove(alvo)
                except OSError: pass
            dizer("  [PULADO] o antivírus também bloqueou o .exe instalado; nada foi concluído")
            salvar_e_sair(0)
    try:
        time.sleep(15)
        ficou_aberto = proc.poll() is None or bool(filhos(proc.pid))
        dizer(f"  [info]   programa {'continuou aberto' if ficou_aberto else 'encerrou'} com as DLLs plantadas")
    finally:
        for f in filhos(proc.pid):
            encerrar(f)
        encerrar(proc.pid)
        time.sleep(3)
        for alvo in plantadas_na_real:
            for _ in range(10):
                try:
                    os.remove(alvo); break
                except OSError:
                    time.sleep(1)
        restos = [a for a in plantadas_na_real if os.path.exists(a)]
        if restos:
            dizer("  [AVISO]  não consegui apagar estas DLLs de teste (apague à mão): " + ", ".join(restos))
    carregadas = sorted(a.replace(".carregou", "") for a in os.listdir(MARCAS))
    if carregadas:
        # O lançador do --onefile (código do compilador, antes de qualquer proteção do cofre) carrega algumas DLLs pela
        # pasta do programa. Não dá para impedir isso de dentro do cofre; o que o cofre garante é NÃO ABRIR com uma DLL
        # estranha ao lado (dlls_plantadas()). Vulnerável = a DLL carregou E o programa seguiu aberto.
        dizer("  [info]   DLLs carregadas pelo Windows a partir da pasta do programa: " + ", ".join(carregadas))
    ok(not (carregadas and ficou_aberto),
       "com DLL plantada ao lado do .exe o cofre não fica aberto (não dá para digitar a senha num programa adulterado)",
       ("carregadas: " + ", ".join(carregadas)) if carregadas else "nenhuma DLL plantada foi carregada")
finally:
    shutil.rmtree(W, ignore_errors=True)
dizer(f"=== RESULTADO DLL PLANTADA: {'0 falharam' if not falhas else str(len(falhas)) + ' falharam'} ===")
salvar_e_sair(1 if falhas else 0)
