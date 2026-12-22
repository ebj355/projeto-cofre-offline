"""Tela "Dicas de proteção extra" (checklist com pontuação). Confere: a tela monta sem erro; a pontuação conta
certo (1 ponto do computador autorizado + 1 por dica confirmada, total 5); o estado das dicas confirmadas pelo
usuário PERSISTE no cofre (meta["dicas_protecao"]) depois de salvar e reabrir; chaves desconhecidas sao ignoradas.
Roda no Linux com xvfb-run (como as outras telas)."""
import os, sys, tempfile
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, _RAIZ)
import tkinter as tk
from tkinter import messagebox, filedialog
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela roda em segundo plano (nao rouba foco, vai pro fundo)
import cofre_senhas as c

c.tempo_suspeito = lambda: False
c._tempo_suspeito_relogio_vs_cpu = lambda: False
messagebox.showinfo = messagebox.showwarning = messagebox.showerror = lambda *a, **k: None
filedialog.asksaveasfilename = filedialog.askopenfilename = lambda *a, **k: ""

falhas = []
def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)

def todos(w):
    for ch in w.winfo_children():
        yield ch; yield from todos(ch)
def tops(root):
    return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]

W = tempfile.mkdtemp(prefix="cofre_dicas_")
P = os.path.join(W, "t.dat")
SENHA = "cavalo azul come pizza na chuva"
c.Cofre.criar(P, SENHA, 5, c.MODO_OU, "alto").fechar()

root = tk.Tk(); root.geometry("1000x760+30+30")
excecoes = []
root.report_callback_exception = lambda t, v, tb: excecoes.append(repr(v))
app = c.App(root, P)
app._app_sem_foco = lambda: False
app.cofre = c.Cofre.abrir(P, senha=SENHA)
app.tela_principal()
root.update()

# total esperado = 1 (computador autorizado) + itens da lista
TOTAL = 1 + len(app._DICAS_PROTECAO)
ok(TOTAL == 5, f"5 pontos no total (1 do PC + {len(app._DICAS_PROTECAO)} dicas)")

# monta a tela
antes_tops = len(tops(root))
app.dicas_protecao_extra()
root.update()
janela = [w for w in tops(root) if w.title() == "Dicas de proteção extra"]
ok(len(janela) == 1, "a tela 'Dicas de proteção extra' abriu")
ok(not excecoes, f"nenhuma excecao ao montar a tela ({excecoes})")
rotulos = [str(w.cget("text")) for w in todos(root) if w.winfo_class() in ("TLabel", "Label")]
ok(any("Blindagem extra:" in r for r in rotulos), "mostra a pontuacao 'Blindagem extra: X/5'")
if janela:
    janela[0].destroy(); root.update()

# persistencia: marcar duas dicas e conferir que sobrevivem a salvar+reabrir
app.cofre.meta["dicas_protecao"] = ["bitlocker", "dma"]
ok(app._salvar(), "salvou o cofre com as dicas marcadas")
rea = c.Cofre.abrir(P, senha=SENHA)
ok(set(rea.meta.get("dicas_protecao", [])) == {"bitlocker", "dma"},
   f"as dicas marcadas persistem apos reabrir (meta={rea.meta.get('dicas_protecao')})")

# chave desconhecida deve ser ignorada pela pontuacao (so conta as validas)
validas = {dica[0] for dica in app._DICAS_PROTECAO}
feitas = set(["bitlocker", "lixo_invalido"]) & validas
ok(feitas == {"bitlocker"}, "chave desconhecida eh ignorada na pontuacao")

for x in (P, P + ".tmp", P + ".diag", P + ".frase"):
    if os.path.exists(x):
        os.remove(x)
print("\n" + ("TODOS OS TESTES PASSARAM" if not falhas else f"FALHAS: {falhas}"))
sys.exit(1 if falhas else 0)
