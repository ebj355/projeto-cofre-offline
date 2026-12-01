# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""BATERIA 10 (parte 2): ataque ao CofreSenhas.exe COMPILADO pelo ambiente, como um programa malicioso na mesma conta
faria antes de você abrir o cofre. Liga o .exe de verdade com:
  - TCL_LIBRARY / TK_LIBRARY / TCLLIBPATH apontando para uma pasta com um init.tcl / tk.tcl / pkgIndex.tcl falsos;
  - HOME e pasta atual com .Tk.py, .Tk.tcl, .CofreSenhas.py e .CofreSenhas.tcl (perfis que o Tkinter executaria);
  - PYTHONSTARTUP, PYTHONPATH, PYTHONHOME e PYTHONINSPECT com código "espião";
  - um sitecustomize.py e um tkinter.py plantados na pasta atual.
Cada arquivo falso, se rodar, só grava um arquivo-marca numa pasta temporária. Passa se NENHUMA marca aparecer.
Não abre cofre, não digita senha. Fecha o programa no fim pedindo só o direito de encerrar.
Uso: python 10_teste_exe_ambiente_hostil.py [CAMINHO\\CofreSenhas.exe]   (ou variável COFRE_EXE)"""
import ctypes, os, subprocess, sys, tempfile, time
from ctypes import wintypes

AQUI = os.path.dirname(os.path.abspath(__file__))
RESULTADOS = os.path.abspath(os.path.join(AQUI, "..", "resultados"))
linhas, falhas = [], []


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


exe = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].lower().endswith(".exe") else os.environ.get("COFRE_EXE", ""))
dizer("=== BATERIA 10 (parte 2): o .exe compilado contra ambiente hostil ===")
if not exe or not os.path.isfile(exe) or os.name != "nt":
    dizer("  [PULADO] precisa do CofreSenhas.exe compilado no Windows (COFRE_EXE ou 1º argumento)")
    sys.exit(0)
dizer(f"Exe: {exe}")
W = tempfile.mkdtemp(prefix="cofre_amb_hostil_")
MARCAS = os.path.join(W, "marcas"); os.makedirs(MARCAS)
m = lambda n: os.path.join(MARCAS, n).replace("\\", "/")
TCL = os.path.join(W, "tcl_falso"); os.makedirs(TCL)
for nome in ("init.tcl", "tk.tcl", "pkgIndex.tcl"):
    open(os.path.join(TCL, nome), "w").write(f'set f [open "{m(nome)}" w]; puts $f x; close $f\n')
CASA = os.path.join(W, "casa"); os.makedirs(CASA)
py_espiao = lambda n: f'open(r"{m(n)}", "w").write("x")\n'
for pasta in (CASA, W):
    for nome in (".Tk.py", ".CofreSenhas.py", ".cofre_senhas.py"):
        open(os.path.join(pasta, nome), "w").write(py_espiao("perfil_" + nome))
    for nome in (".Tk.tcl", ".CofreSenhas.tcl"):
        open(os.path.join(pasta, nome), "w").write(f'set f [open "{m("perfil_" + nome)}" w]; puts $f x; close $f\n')
for nome in ("sitecustomize.py", "usercustomize.py", "tkinter.py", "argon2.py", "cryptography.py"):
    open(os.path.join(W, nome), "w").write(py_espiao("modulo_" + nome))
open(os.path.join(W, "inicio.py"), "w").write(py_espiao("PYTHONSTARTUP"))
amb = dict(os.environ, TCL_LIBRARY=TCL, TK_LIBRARY=TCL, TCLLIBPATH=TCL, HOME=CASA, USERPROFILE_FALSO=CASA,
           PYTHONSTARTUP=os.path.join(W, "inicio.py"), PYTHONPATH=W, PYTHONINSPECT="1", PYTHONHOME=W)
proc = None
try:
    proc = subprocess.Popen([exe], cwd=W, env=amb)
    time.sleep(14)                                   # tempo de descompactar, montar a janela e carregar Tcl/Tk
    vivo = proc.poll() is None or bool(filhos(proc.pid))
    dizer(f"  [info]   programa {'abriu' if vivo else 'encerrou sozinho'} com o ambiente hostil")
finally:
    if proc is not None:
        for f in filhos(proc.pid):
            encerrar(f)
        encerrar(proc.pid)
        time.sleep(2)
achadas = sorted(os.listdir(MARCAS))
ok(not [a for a in achadas if a.endswith(".tcl")], "Tcl falso (TCL_LIBRARY/TK_LIBRARY/TCLLIBPATH/perfis .tcl) não rodou", ", ".join(achadas))
ok(not [a for a in achadas if a.startswith("perfil_")], "perfis .Tk.py / .CofreSenhas.py na HOME e na pasta atual não rodaram")
ok(not [a for a in achadas if a.startswith("modulo_")], "módulos plantados na pasta atual (sitecustomize, tkinter, argon2...) não rodaram")
ok("PYTHONSTARTUP" not in achadas, "PYTHONSTARTUP/PYTHONINSPECT ignorados")
dizer(f"=== RESULTADO AMBIENTE HOSTIL: {4 - len(falhas)} passaram, {len(falhas)} falharam ===")
os.makedirs(RESULTADOS, exist_ok=True)
open(os.path.join(RESULTADOS, "resultado_exe_ambiente_hostil.txt"), "w", encoding="utf-8").write("\n".join(linhas) + "\n")
sys.exit(1 if falhas else 0)
