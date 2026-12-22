"""Tela de criar cofre: o painel de análise da senha (abaixo de "Confirme a senha") NÃO muda de altura ao digitar
ou ao gerar a senha. Antes ele crescia de 1 linha ("A análise aparece...") para o relatório inteiro e empurrava a
tela, que parecia "se formar na frente" do usuário (relato de 10/12). Agora ele nasce com a altura do maior
relatório (PainelForca(reservar=True)) e fica nela. Confere também a tela de criar de verdade: a posição do botão
"Criar cofre" e dos controles da coluna da direita não muda depois de gerar a senha. Linux (xvfb-run) e Windows."""
import os, sys, tempfile
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, _RAIZ); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "6_TESTE_ferramentas_dos_testes"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import _resultado; _resultado.registrar(__file__)
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela em segundo plano (nao rouba foco)
import tkinter as tk, cofre_senhas as c
from tkinter import messagebox
messagebox.showinfo = lambda *a, **k: None
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome, flush=True); f.append(bool(cond))

W = tempfile.mkdtemp(prefix="cofre_gui_"); P = os.path.join(W, "novo.dat")   # não existe: abre a tela de criar
root = tk.Tk(); root.geometry("1280x800+0+0"); app = c.App(root, P)
app._app_sem_foco = lambda: False
for _ in range(20):
    root.update()

painel = app._dicas_mestra
campo = next(w for w in (lambda r: (lambda g: g(g, r))(lambda g, x: [x] + [y for k in x.winfo_children() for y in g(g, k)]))(app.frame)
             if w.winfo_class() == "TEntry" and str(w.cget("show")) == "•")


def alturas():
    root.update_idletasks(); root.update()
    return painel.winfo_height()


def geometria():
    """Posição de todos os controles visíveis da tela (para ver se algo se mexeu)."""
    pilha, sig = [app.frame], []
    while pilha:
        w = pilha.pop()
        try:
            if w.winfo_ismapped() and not str(w).startswith(str(painel)):
                sig.append((str(w), w.winfo_rootx(), w.winfo_rooty(), w.winfo_width(), w.winfo_height()))
                pilha.extend(w.winfo_children())
        except tk.TclError:
            pass
    return dict((s[0], s[1:]) for s in sig)


h_vazio = alturas()
g0 = geometria()
for senha in ("a", "senha123", "Abcdefgh1!", "cavalo azul come pizza na chuva 2026", c.gerar_senha(24), ""):
    campo.delete(0, "end"); campo.insert(0, senha)
    painel.mostrar(senha)
    h = alturas()
    ok(h == h_vazio, f"senha {len(senha):2d} caracteres: o painel fica com a mesma altura ({h} = {h_vazio})")
g1 = geometria()
mexeram = [k for k in g0 if k in g1 and g0[k] != g1[k]]
ok(not mexeram, f"nenhum outro controle da tela mudou de lugar ou de tamanho ({len(mexeram)}: {mexeram[:3]})")
try:
    root.destroy()
except tk.TclError:
    pass
print("FALHAS:", f.count(False)); sys.exit(1 if False in f else 0)
