"""ATAQUE COM ISCA PELA INTERFACE: cofre FALSO (pasta temporária) com o item "minha mãe" (senha "123", PIN e código de
recuperação de isca) e um segundo item com senha de isca. O teste usa a TELA de verdade: abre o cofre, seleciona cada
conta, aperta todos os botões do painel (olho, copiar), abre "Editar" e aperta o olho do formulário; depois BLOQUEIA.
Então lê a memória do PRÓPRIO processo (Linux: /proc/self/mem; Windows: VirtualQuery + ReadProcessMemory) procurando
a isca em UTF-8 e UTF-16. Depois de bloquear, nenhuma cópia da isca pode sobrar além da própria régua de busca.

Achado que este teste trava (2026-12-01): o PIN mostrado/copiado ficava num bloco liberado do Tcl e continuava legível
depois de bloquear. Correção: varrer_memoria_tcl() no bloquear(). A senha "123" é curta demais para ser procurada na
memória (aparece em qualquer lugar); a busca usa as iscas longas (PIN, código e senha do 2º item).
Melhor esforço: um atacante com o cofre ABERTO e permissão de depurar o processo lê tudo; aqui se prova só o "depois"."""
import ctypes, gc, os, secrets, sys, tempfile, time
AQUI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "3_TESTE_ataques_simulados")
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ); sys.path.insert(0, os.path.join(AQUI, "..", "6_TESTE_ferramentas_dos_testes"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import _resultado; _resultado.registrar(__file__)
import tkinter as tk
import cofre_senhas as c
from tkinter import messagebox
messagebox.askyesno = lambda *a, **k: True
messagebox.showinfo = lambda *a, **k: None
messagebox.showerror = lambda *a, **k: None
tk.Misc.wait_window = lambda self, window=None: None
c.NIVEIS["alto"] = (1, 8192)
falhas = []
def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome, flush=True)
    if not cond:
        falhas.append(nome)

# as iscas ficam EMBARALHADAS na memória do teste (XOR): a régua de busca é montada só na hora e apagada depois
K = 0x5A
def _emb(texto): return bytes(b ^ K for b in texto.encode("utf-8"))
def _claro(emb): return bytes(b ^ K for b in emb).decode("utf-8")
ISCAS = {"PIN": _emb("9" + "".join(secrets.choice("0123456789") for _ in range(9))),
         "código": _emb("ISCACOD" + secrets.token_hex(6).upper()),
         "senha": _emb("IscaSenha" + secrets.token_hex(6))}


def _regioes():
    if sys.platform.startswith("linux"):
        for linha in open("/proc/self/maps"):
            p = linha.split()
            if "r" in p[1]:
                a, b = p[0].split("-")
                yield int(a, 16), int(b, 16) - int(a, 16)
        return
    from ctypes import wintypes
    class MBI(ctypes.Structure):
        _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                    ("AllocationProtect", wintypes.DWORD), ("PartitionId", wintypes.WORD),
                    ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD), ("Protect", wintypes.DWORD),
                    ("Type", wintypes.DWORD)]
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.VirtualQuery.argtypes = [ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    k32.VirtualQuery.restype = ctypes.c_size_t
    end, addr, m = (1 << 47), 0, MBI()
    while addr < end and k32.VirtualQuery(ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m)):
        base, tam = m.BaseAddress or 0, m.RegionSize
        legivel = m.State == 0x1000 and not (m.Protect & 0x100) and not (m.Protect & 0x01) and m.Protect != 0
        if legivel:
            yield base, tam
        addr = base + tam


def _ler(base, tam):
    if sys.platform.startswith("linux"):
        with open("/proc/self/mem", "rb") as mem:
            mem.seek(base)
            return mem.read(tam)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    buf = ctypes.create_string_buffer(tam)
    lidos = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(ctypes.c_void_p(k32.GetCurrentProcess()), ctypes.c_void_p(base), buf, tam,
                                 ctypes.byref(lidos)):
        return b""
    return buf.raw[:lidos.value]


def contar(emb):
    """Ocorrências da isca (UTF-8 e UTF-16) na memória legível do processo. A régua conta 1 vez (ela mesma)."""
    reguas = [bytearray(_claro(emb).encode(enc)) for enc in ("utf-8", "utf-16-le")]
    total = [0, 0]
    for base, tam in list(_regioes()):
        if tam <= 0 or tam > 400 * 2 ** 20:
            continue
        try:
            bloco = _ler(base, tam)
        except (OSError, ValueError, OverflowError):
            continue
        for i, r in enumerate(reguas):
            total[i] += bloco.count(bytes(r))
        del bloco
    for r in reguas:
        r[:] = bytes(len(r))
    return total


try:
    contar(ISCAS["PIN"])
except Exception as ex:                                 # noqa: BLE001
    print(f"  [PULADO] não foi possível ler a própria memória aqui ({ex}); nada foi verificado")
    sys.exit(0)

W = tempfile.mkdtemp(prefix="cofre_isca_"); P = os.path.join(W, "isca.dat"); S = "senha mestra da isca 2026!"
v = c.Cofre.criar(P, S, 5, c.MODO_OU, "alto")
v.registros.append(c.novo_item(servico="minha mãe", login="mae@exemplo.com", senha="123",
                               pin=_claro(ISCAS["PIN"]), codigos=_claro(ISCAS["código"])))
v.registros.append(c.novo_item(servico="Isca 2", login="isca2", senha=_claro(ISCAS["senha"])))
v.salvar(); v.fechar(); del v; gc.collect(); c.varrer_memoria_livre()
base = {n: contar(e) for n, e in ISCAS.items()}
print("régua (antes da tela):", base, flush=True)

root = tk.Tk(); root.geometry("1280x800+0+0"); app = c.App(root, P)
app._app_sem_foco = lambda: False
app.cofre = c.Cofre.abrir(P, senha=S); app.tela_principal()
for _ in range(20):
    root.update()


def todos(w):
    yield w
    for ch in w.winfo_children():
        yield from todos(ch)


for iid in app.tree.get_children():
    app.tree.selection_set(iid)
    for _ in range(10):
        root.update()
    for w in list(todos(app.detalhe)):
        try:
            if w.winfo_exists() and w.winfo_class() == "TButton" and str(w.cget("text")) not in ("Excluir", "Editar"):
                w.invoke(); root.update()
        except tk.TclError:
            pass
    app.editar()
    for _ in range(10):
        root.update()
    for t in [x for x in root.winfo_children() if isinstance(x, tk.Toplevel)]:
        for w in list(todos(t)):
            try:
                if w.winfo_exists() and w.winfo_class() == "TButton" and str(w.cget("text")) == "👁":
                    w.invoke()
            except tk.TclError:
                pass
        root.update(); t.destroy()
    root.update()
aberto = {n: contar(e) for n, e in ISCAS.items()}
print("com o cofre ABERTO e tudo mostrado/copiado:", aberto, flush=True)
ok(any(aberto[n][0] > base[n][0] for n in ISCAS), "controle: com o cofre aberto e a isca mostrada, a busca ACHA a isca "
   "(prova que a busca funciona)")
app.bloquear()
fim = time.time() + 1.0                     # dá tempo da 2ª varredura do bloqueio (0,4 s depois)
while time.time() < fim:
    root.update(); time.sleep(0.02)
gc.collect()
depois = {n: contar(e) for n, e in ISCAS.items()}
print("depois de BLOQUEAR:", depois, flush=True)
for n in ISCAS:
    ok(depois[n][0] <= base[n][0] and depois[n][1] <= base[n][1],
       f"depois de bloquear, nenhuma cópia da isca ({n}) sobra na memória (UTF-8 {depois[n][0]}/{base[n][0]}, "
       f"UTF-16 {depois[n][1]}/{base[n][1]})")
import types
for nome_isca in ("PIN", "código"):
    _v = _claro(ISCAS[nome_isca])
    for o in gc.get_objects():
        try:
            if isinstance(o, types.CellType) and o.cell_contents == _v:
                print("REF célula", nome_isca, [type(r).__name__ for r in gc.get_referrers(o)][:4], flush=True)
            elif isinstance(o, types.FrameType) and _v in [x for x in o.f_locals.values() if isinstance(x, str)]:
                print("REF frame", nome_isca, o.f_code.co_name, o.f_lineno, flush=True)
            elif isinstance(o, dict) and o is not globals() and _v in [x for x in o.values() if isinstance(x, str)]:
                print("REF dict", nome_isca, [k for k in o.keys()][:10], flush=True)
            elif isinstance(o, (list, tuple, set)) and any(isinstance(x, str) and x == _v for x in o):
                print("REF seq", nome_isca, type(o).__name__, len(o), [type(r).__name__ for r in gc.get_referrers(o)][:3], flush=True)
        except Exception:
            pass
    del _v
# UTF-16: onde estão (pilha da thread? heap? imagem?) e o que há em volta
_lo, _hi = ctypes.c_size_t(), ctypes.c_size_t()
try:
    ctypes.windll.kernel32.GetCurrentThreadStackLimits(ctypes.byref(_lo), ctypes.byref(_hi))
except Exception:
    pass
print("PILHA da thread principal:", hex(_lo.value), "-", hex(_hi.value), flush=True)
for nome_isca in ("PIN", "código", "senha"):
    alvo16 = _claro(ISCAS[nome_isca]).encode("utf-16-le")
    for base0, tam0 in list(_regioes()):
        if tam0 > 400 * 2 ** 20:
            continue
        try:
            bl = _ler(base0, tam0)
        except Exception:
            continue
        i = bl.find(alvo16)
        while i >= 0:
            end = base0 + i
            onde = "PILHA" if _lo.value <= end < _hi.value else "outro"
            ctx = bl[max(0, i - 96): i + len(alvo16) + 48].replace(alvo16, b"<ISCA16>")
            print("CTX16", nome_isca, onde, hex(base0), hex(tam0), "off", hex(i), ctx, flush=True)
            i = bl.find(alvo16, i + 1)
        del bl
for nome_isca in ("PIN", "código"):
    alvo = _claro(ISCAS[nome_isca]).encode()
    for base0, tam0 in list(_regioes()):
        if tam0 > 400 * 2 ** 20:
            continue
        try:
            bl = _ler(base0, tam0)
        except Exception:
            continue
        i = bl.find(alvo)
        while i >= 0:
            ctx = bl[max(0, i - 80): i + len(alvo) + 40].replace(alvo, b"<ISCA>")
            print("CTX", nome_isca, hex(base0), hex(tam0), "off", hex(i), ctx, flush=True)
            i = bl.find(alvo, i + 1)
        del bl
try:
    root.destroy()
except tk.TclError:
    pass
print("\nFALHAS:", falhas)
sys.exit(1 if falhas else 0)
