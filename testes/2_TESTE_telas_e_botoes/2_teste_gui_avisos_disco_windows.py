"""Tela de desbloqueio com os avisos do disco do Windows (BitLocker desligado e paginação não apagada): o botão
'Avançado' ganha o sinal de aviso, o painel mostra os dois avisos e nada lança exceção; sem avisos, o sinal some."""
import os, sys, tempfile
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
import tkinter as tk
from tkinter import messagebox
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela roda em segundo plano (nao rouba foco, vai pro fundo)
import cofre_senhas as c

f = []
def ok(cond, nome):
    """Registra uma verificação."""
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))

for n in ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel"):
    setattr(messagebox, n, lambda *a, **k: True)

W = tempfile.mkdtemp(prefix="avdisco_"); P = os.path.join(W, "t.dat")
v = c.Cofre.criar(P, "cavalo azul come pizza na chuva", 5, c.MODO_OU, "alto"); v.salvar(); v.fechar()

def todos(w):
    for ch in w.winfo_children():
        yield ch
        yield from todos(ch)

def textos(w):
    for x in todos(w):
        try:
            t = str(x.cget("text"))
        except tk.TclError:
            continue
        if t:
            yield t

def montar(avisos):
    """Abre a tela de desbloqueio com os avisos dados e devolve (root, textos de todos os widgets, erros capturados)."""
    c.avisos_do_disco_windows = lambda: avisos
    erros = []
    root = tk.Tk(); root.geometry("1366x768+0+0")
    root.report_callback_exception = lambda *a: erros.append(a)
    c.App(root, P); root.update()
    for b in [x for x in todos(root) if "Avançado" in str(x.cget("text") if "text" in x.keys() else "")]:
        b.invoke(); root.update(); break
    return root, list(textos(root)), erros

dois = [("bitlocker", "BitLocker desligado neste PC.", c.AVISO_BITLOCKER, "BitLocker desligado"),
        ("paginacao", "Arquivo de paginação não é apagado ao desligar.", c.AVISO_PAGINACAO, "Arquivo de paginação")]
print("1) com os dois avisos")
root, t, erros = montar(dois)
ok(not erros, "nenhuma exceção ao montar a tela e abrir o painel Avançado")
ok(any("avisos" in x and "Avançado" in x for x in t), "o botão Avançado mostra o sinal de aviso")
ok(any("BitLocker desligado neste PC." in x for x in t), "o painel mostra o aviso do BitLocker")
ok(any("Arquivo de paginação não é apagado" in x for x in t), "o painel mostra o aviso da paginação")
root.destroy()

print("2) sem avisos")
root, t, erros = montar([])
ok(not erros, "nenhuma exceção sem avisos")
ok(not any("BitLocker desligado neste PC." in x for x in t), "nenhum aviso do BitLocker na tela")
ok(not any("Avançado" in x and "avisos" in x for x in t), "o botão Avançado fica sem o sinal de aviso")
root.destroy()

print("\nPASSOU" if all(f) else "\nFALHOU", sum(f), "/", len(f))
sys.exit(0 if all(f) else 1)
