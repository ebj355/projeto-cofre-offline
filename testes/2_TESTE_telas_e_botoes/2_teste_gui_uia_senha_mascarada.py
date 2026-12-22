"""Acessibilidade x senha mascarada: confere que o texto REAL do campo de senha (ttk.Entry com show) NAO vaza pela
API de acessibilidade do Windows (UI Automation / MSAA) -- o vetor em que uma ferramenta de automacao/IA ou leitor
de tela leria a senha mesmo com os bullets na tela. So roda no Windows e so se a lib `uiautomation` estiver
instalada (dependencia APENAS de teste; nao entra no requirements do produto). Sem ela: PULADO.

Como funciona: monta a tela de desbloqueio, digita uma senha-sentinela no campo mascarado e, de uma thread separada
(UIA no proprio processo trava se consultado da mesma thread que roda o loop do Tk), varre toda a arvore de
acessibilidade da janela coletando Name e o valor do ValuePattern de cada elemento. A sentinela NAO pode aparecer
em lugar nenhum da arvore."""
import os, sys, threading, time
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

if not sys.platform.startswith("win"):
    print("pulado: UI Automation so existe no Windows")
    sys.exit(9)
try:
    import uiautomation as auto
except Exception:
    print("pulado: uiautomation indisponivel (opcional, so-teste: pip install uiautomation)")
    sys.exit(9)

import ctypes
import tkinter as tk
from tkinter import messagebox, filedialog
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela roda em segundo plano (nao rouba foco, vai pro fundo)
import cofre_senhas as c
import tempfile

# Desliga as checagens anti-depurador por TEMPO (o mesmo que os outros testes de tela fazem): a varredura UIA
# demora e o vigia leria a pausa como depurador e fecharia a janela no meio do teste.
c.tempo_suspeito = lambda: False
c._tempo_suspeito_relogio_vs_cpu = lambda: False
messagebox.showinfo = messagebox.showwarning = messagebox.showerror = lambda *a, **k: None
filedialog.askopenfilename = filedialog.asksaveasfilename = lambda *a, **k: ""

SENTINELA = "SENTINELAUIAxyz9Q7segredo"
falhas = []
def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)

def todos(w):
    for ch in w.winfo_children():
        yield ch; yield from todos(ch)

W = tempfile.mkdtemp(prefix="cofre_uia_")
P = os.path.join(W, "t.dat")
c.Cofre.criar(P, "cavalo azul come pizza na chuva", 5, c.MODO_OU, "alto").fechar()

root = tk.Tk(); root.geometry("900x600+40+40")
app = c.App(root, P)
app._app_sem_foco = lambda: False
root.update()
root.deiconify(); root.lift(); root.update()

ents = [w for w in todos(app.frame) if w.winfo_class() == "TEntry" and w.winfo_ismapped()]
ok(len(ents) >= 1, f"achei o campo de senha mascarado (campos visiveis: {len(ents)})")
if ents:
    ents[0].focus_set(); ents[0].insert(0, SENTINELA); root.update()
    ok(str(ents[0].cget("show")) not in ("", "0"), f"o campo esta mascarado (show={ents[0].cget('show')!r})")

hwnd = ctypes.windll.user32.GetAncestor(int(root.winfo_id()), 2)   # GA_ROOT = 2 (a janela de topo)

coletados = []        # (Name, Value) de cada elemento da arvore de acessibilidade
erro_thread = [None]
pronto = threading.Event()

def inspecionar():
    try:
        with auto.UIAutomationInitializerInThread():   # inicializa o COM nesta thread (exigido pelo UIA fora da principal)
            janela = auto.ControlFromHandle(hwnd)
            pilha = [(janela, 0)] if janela else []
            vistos = 0
            while pilha and vistos < 4000:
                ctrl, prof = pilha.pop()
                vistos += 1
                try:
                    nome = ctrl.Name or ""
                except Exception:
                    nome = ""
                try:
                    valor = ctrl.GetValuePattern().Value or ""
                except Exception:
                    valor = ""
                coletados.append((nome, valor))
                if prof < 40:
                    try:
                        for filho in ctrl.GetChildren():
                            pilha.append((filho, prof + 1))
                    except Exception:
                        pass
    except Exception as e:
        erro_thread[0] = repr(e)
    finally:
        pronto.set()

t = threading.Thread(target=inspecionar, daemon=True)
t.start()
limite = time.time() + 15
while not pronto.is_set() and time.time() < limite:
    try:
        root.update()
    except tk.TclError:
        break
    time.sleep(0.03)
t.join(timeout=2)

ok(erro_thread[0] is None, f"a varredura UIA rodou sem erro (erro={erro_thread[0]})")
ok(len(coletados) > 0, f"a arvore de acessibilidade tem elementos (coletados={len(coletados)})")
vazou = [(n, v) for (n, v) in coletados if SENTINELA in (n or "") or SENTINELA in (v or "")]
ok(not vazou, f"a senha NAO aparece em Name/Value de nenhum elemento de acessibilidade (vazamentos={vazou})")

try:
    root.destroy()
except Exception:
    pass
print("\n" + ("TODOS OS TESTES PASSARAM" if not falhas else f"FALHAS: {falhas}"))
sys.exit(1 if falhas else 0)
