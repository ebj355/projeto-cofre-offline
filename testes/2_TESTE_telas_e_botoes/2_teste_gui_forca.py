"""Forca das senhas na interface: senha repetida/fraca nos alertas, 'Verificar senhas', troca por senha forte e a
impressao (o cofre nao imprime senhas de itens).

Antes este arquivo so imprimia os resultados (sem nenhum assert): sempre saia OK mesmo se a senha nova nao
ficasse forte, mesmo se a verificacao nao detectasse a senha repetida, e mesmo se a impressao nao saisse.
Agora cada passo e conferido de verdade."""
import os as _os, sys as _sys, tempfile as _tf, subprocess as _sp
_RAIZ = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
def _foto(arq):
    """Captura a tela (so onde existe o ImageMagick 'import'); sem ele, ignora."""
    try: _sp.run(["import", "-window", "root", arq], check=False)
    except Exception: pass
import os, sys, subprocess
sys.path.insert(0, _RAIZ)
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela em segundo plano (nao rouba foco)
import tkinter as tk, cofre_senhas as c
from tkinter import messagebox
W = _tf.mkdtemp(prefix="cofre_gui_"); P = os.path.join(W, "g.dat")
for x in (P, P + ".tmp"):
    if os.path.exists(x): os.remove(x)
SENHA = "cavalo azul come pizza na chuva"
v = c.Cofre.criar(P, SENHA, 5, c.MODO_OU, "alto")
v.registros += [c.novo_item(servico="Banco", login="joao", senha="Flamengo2024", pin="1234"),
                c.novo_item(servico="Loja", login="joao", senha="Flamengo2024"),
                c.novo_item(servico="Gmail", login="joao@g", senha=c.gerar_senha(20))]
v.salvar()
impressos = []
c.escolher_impressora = lambda hwnd: (123, "EPSON L3250 Series", "USB001")
c.imprimir_linhas = lambda hdc, linhas: impressos.append(linhas)
log = []
messagebox.showinfo = lambda *a, **k: log.append(a[0])
messagebox.showerror = lambda *a, **k: log.append(("ERRO",) + a)
root = tk.Tk(); app = c.App(root, P)
app.cofre = c.Cofre.abrir(P, senha=SENHA); app.tela_principal()
app._pedir_senha = lambda *a, **k: SENHA

res = []

def ver(nome, cond, detalhe=""):
    res.append((nome, bool(cond)))
    print(("  [PASSOU] " if cond else "  [FALHOU] ") + nome + (f"  -> {detalhe}" if detalhe else ""), flush=True)

def shot(n): root.update(); _foto(os.path.join(W, n))
def topos(): return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
def achar(w, txt, cls=("TButton",)):
    for ch in w.winfo_children():
        if ch.winfo_class() in cls and str(ch.cget("text")).startswith(txt): return ch
        r = achar(ch, txt, cls)
        if r: return r
def p1():
    app.tree.selection_set(app.cofre.registros[0]["id"]); app.editar(); root.update()
    shot("1_item_medidor.png")
    d = topos()[-1]
    root.after(500, p2); achar(d, "Gerar").invoke()
def p2():
    g = topos()[-1]; root.update(); shot("2_gerador.png")
    achar(g, " Fácil", ("TRadiobutton",)).invoke(); root.update(); shot("3_gerador_frase.png")
    achar(g, " Aleatória", ("TRadiobutton",)).invoke(); root.update()
    achar(g, "Usar", ("TButton",)).invoke()
    root.after(300, p3)
def p3():
    d = topos()[-1]; root.update(); shot("4_item_apos_gerar.png")
    achar(d, "Salvar").invoke(); root.update()
    nota, rot, bits, _dicas = c.avaliar_forca(app.cofre.registros[0]["senha"])
    ver("senha trocada pelo gerador ficou de verdade Forte/Muito forte", rot in ("Forte", "Muito forte"),
        f"rotulo={rot!r} bits={bits}")
    app.verificar_senhas(); root.update(); shot("5_verificacao.png")
    a = topos()[-1]; t = [w for w in a.winfo_children()[0].winfo_children() if w.winfo_class() == "Treeview"][0]
    alertas = [t.item(i)["values"][:3] for i in t.get_children()]
    servicos_alertados = {linha[0] for linha in alertas if linha}
    ver("a verificacao de verdade aponta Banco e Loja (senha repetida 'Flamengo2024')",
        {"Banco", "Loja"} <= servicos_alertados, f"alertas={alertas}")
    a.destroy()
    app.tree.selection_set(app.cofre.registros[0]["id"])
    root.after(300, p5)               # (o cofre só imprime a chave de acesso: ver 2_teste_gui_imprimir_chave.py)
def p5():
    # Regra do programa (README): o cofre imprime SÓ a chave de acesso e o código de recuperação (cópia de emergência, pede a senha
    # mestra); senhas e itens NUNCA vão para a impressora. Este teste mexeu em itens com senha o tempo todo (gerar, verificar, salvar):
    # nada disso pode ter chegado à impressora. A impressão permitida (e a recusa das outras) é testada em 2_teste_gui_imprimir_chave.py.
    ver("nenhuma senha ou item foi enviado para a impressora (só a chave de acesso pode sair)", not impressos, f"impressos={impressos}")
    erros = [m for m in log if isinstance(m, tuple) and m and m[0] == "ERRO"]
    ver("nenhum erro de verdade apareceu durante o fluxo inteiro", not erros, f"log={log}")
    root.destroy()
root.after(500, p1); root.mainloop()

print(f"\n{sum(1 for _, ok in res if ok)}/{len(res)} passaram.")
sys.exit(0 if res and all(ok for _, ok in res) else 1)
