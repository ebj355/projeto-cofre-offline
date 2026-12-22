"""Interface: no formulário de item, adicionar e depois remover as credenciais extras devolve a janela ao tamanho
original (antes ela só crescia e ficava com espaço vazio); a recomendação de grupo funciona para marcas como X, Xbox Live e PS Plus."""
import os as _os, sys as _sys, tempfile as _tf
_RAIZ = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
import faulthandler; faulthandler.dump_traceback_later(90, exit=True)
import os, sys, time
sys.path.insert(0, _RAIZ)
os.environ["COFRE_SEM_VERIFICACAO_INICIAL"] = "1"
import tkinter as tk
from tkinter import ttk, messagebox
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela roda em segundo plano (nao rouba foco, vai pro fundo)
import cofre_senhas as c
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))
W = _tf.mkdtemp(prefix="cofre_gui_"); P = os.path.join(W, "s.dat")
SENHA = "cavalo azul come pizza na chuva"
v = c.Cofre.criar(P, SENHA, 5, c.MODO_OU, "alto"); v.salvar(); v.fechar()
messagebox.askyesno = lambda *a, **k: True
messagebox.showinfo = messagebox.showwarning = messagebox.showerror = lambda *a, **k: None
root = tk.Tk(); app = c.App(root, P)
app.cofre = c.Cofre.abrir(P, senha=SENHA); app.tela_principal(); root.update()

def filhos(w):
    for ch in w.winfo_children():
        yield ch
        yield from filhos(ch)
def topos(): return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
def assentar(seg=0.6):
    t = time.time()
    while time.time() - t < seg:
        root.update(); time.sleep(0.02)
def botoes(d, inicio):
    return [w for w in filhos(d) if w.winfo_class() == "TButton" and str(w.cget("text")).startswith(inicio) and w.winfo_ismapped()]

root.after(50, lambda: app.dialogo_registro(None))
t0 = time.time()
while not topos() and time.time() - t0 < 10: root.update(); time.sleep(0.02)
d = topos()[-1]; assentar()
h0, w0 = d.winfo_height(), d.winfo_width()
ok(h0 > 200, "formulário abriu (altura %d)" % h0)

# --- adicionar TODAS as credenciais extras
for _ in range(6):
    chips = botoes(d, "＋ ")
    chips = [b for b in chips if "grupo" not in str(b.cget("text")).lower() and "perfil" not in str(b.cget("text")).lower()]
    if not chips: break
    chips[0].invoke(); assentar(0.3)
assentar()
h1 = d.winfo_height()
# Tela pequena: o diálogo já abre no teto (janela principal - 40 px) e rola de propósito; então não tem como crescer.
no_teto = h0 >= root.winfo_height() - c._px(40) - 2
if no_teto:
    print("  [PULADO] crescer ao adicionar campos: tela pequena (janela principal com %d px; precisa de ~870 px)"
          % root.winfo_height())
else:
    ok(h1 > h0, "adicionar campos extras aumenta a janela (%d -> %d)" % (h0, h1))
rem = botoes(d, "✕ Remover")
ok(len(rem) >= 5, "botões Remover visíveis: %d" % len(rem))

# --- remover todos: a janela volta ao tamanho original (sem espaço vazio, sem barra de rolagem sobrando)
for _ in range(10):
    rem = botoes(d, "✕ Remover")
    if not rem: break
    rem[0].invoke(); assentar(0.3)
assentar(0.8)
h2, w2 = d.winfo_height(), d.winfo_width()
ok(abs(h2 - h0) <= 4, "removeu tudo: altura voltou ao original (%d -> %d -> %d)" % (h0, h1, h2))
ok(abs(w2 - w0) <= 4, "largura também (%d -> %d)" % (w0, w2))
barras = [w for w in filhos(d) if isinstance(w, ttk.Scrollbar) and w.winfo_ismapped()]
if no_teto:
    print("  [PULADO] barra de rolagem some: no teto da tela pequena ela fica de propósito")
else:
    ok(not barras, "barra de rolagem sumiu")
ok(len(botoes(d, "＋ ")) >= 5, "os botões de adicionar voltaram")

# --- adicionar de novo depois de encolher: continua funcionando
b = [x for x in botoes(d, "＋ ") if "Senha extra" in str(x.cget("text"))]
if b: b[0].invoke(); assentar(0.4)
ok(d.winfo_height() >= h0, "adicionar de novo cresce normalmente")

# --- grupo recomendado: marcas que antes ficavam sem grupo
for nome, grupo in (("X", "Redes sociais"), ("Twitter", "Redes sociais"), ("Xbox Live", "Jogos"), ("PS Plus", "Jogos"),
                    ("PlayStation", "Jogos"), ("Nintendo Switch", "Jogos"), ("Uber", "Viagens e transporte")):
    ok(c.grupo_recomendado(nome) == grupo, "grupo de %s = %s (veio %s)" % (nome, grupo, c.grupo_recomendado(nome)))
d.destroy(); root.update()
app.cofre.fechar(); root.destroy()
print("FALHAS:", [i for i, x in enumerate(f) if not x])
sys.exit(1 if not all(f) else 0)
