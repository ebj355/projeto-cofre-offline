"""Lacunas L2, L3 e L5 (RED_BLUE_LACUNAS_DO_COFRE.md) na tela. Abre janelas do cofre de teste.

L2: depois de trocar a senha, o aviso diz que cópias FORA da pasta ainda abrem com a senha antiga e o que fazer.
L3: o cofre nasce com 5 tentativas; "Segurança adicional" lembra o backup fora da pasta.
L5: arquivo .key na mesma pasta do cofre gera alerta em "Segurança adicional"; sem ele, o alerta some.
"""
import inspect
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402

import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela roda em segundo plano (nao rouba foco, vai pro fundo)
import cofre_senhas as c  # noqa: E402

f = []


def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    f.append(bool(cond))


def todos(w):
    for ch in w.winfo_children():
        yield ch
        yield from todos(ch)


SENHA = "cavalo azul come pizza na chuva"  # pragma: allowlist secret  (senha falsa do teste)
W = tempfile.mkdtemp(prefix="gui_lacunas_")
log = []
messagebox.showinfo = lambda *a, **k: log.append(a[1] if len(a) > 1 else "")
try:
    print("L2) aviso depois de trocar a senha")
    fonte_app = inspect.getsource(c.App)                  # trocar_senha vem embrulhado (modo consulta): lê da classe
    FONTE_TROCAR = fonte_app[fonte_app.index("    def trocar_senha(self):"):][:6000]
    aviso = c.AVISO_DEPOIS_DA_TROCA.format(copias="")
    ok("AINDA ABREM COM A SENHA ANTIGA" in aviso and "cofre NOVO" in aviso and "backup novo" in aviso,
       "o aviso explica as cópias fora da pasta e o que fazer se a senha vazou")
    ok("AVISO_DEPOIS_DA_TROCA" in FONTE_TROCAR, "a tela de trocar senha usa esse aviso")
    ok("nem com uma cópia antiga" not in FONTE_TROCAR,
       "a promessa falsa ('nem com uma cópia antiga') saiu")

    print("L3) tentativas e backup")
    ok(c.TENTATIVAS_PADRAO == 5, "cofre novo nasce com 5 tentativas")
    P = os.path.join(W, "a.dat")
    c.Cofre.criar(P, SENHA, c.TENTATIVAS_PADRAO, c.MODO_OU, "alto").fechar()
    root = tk.Tk()
    app = c.App(root, P)
    app.cofre = c.Cofre.abrir(P, senha=SENHA)
    app.tela_principal()
    root.update()

    def textos_seguranca():
        for t in [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]:
            t.destroy()
        app._janela_seguranca = None
        app.tela_seguranca_adicional()
        root.update()
        janela = [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)][-1]
        return " ".join(str(w.cget("text")) for w in todos(janela) if w.winfo_class() == "TLabel")

    txt = textos_seguranca()
    ok("Backup FORA desta pasta" in txt, "Segurança adicional lembra o backup fora da pasta")
    ok("arquivo de chave" not in txt, "sem .key na pasta: nenhum alerta de chave")

    print("L5) chave de acesso na mesma pasta do cofre")
    open(os.path.join(W, "chave_cofre.key"), "wb").write(b"x")
    txt = textos_seguranca()
    ok("chave_cofre.key" in txt and "segundo fator" in txt, "com .key na pasta do cofre: alerta claro")
    ok(c.mesma_unidade(os.path.join(W, "chave_cofre.key"), P), "mesma_unidade reconhece o mesmo disco")
    app.bloquear()
    root.update()
    root.destroy()
finally:
    shutil.rmtree(W, ignore_errors=True)

print("FALHAS:", f.count(False))
sys.exit(1 if False in f else 0)
