"""TELA DE CRIAÇÃO EM MONITOR ESTREITO: em 1024x768 a janela do cofre fica com ~957 px de largura e as duas colunas da
tela "Criar seu cofre" (1007 px) passavam da janela, cortando os dois lados (achado pelo GitHub Actions, cuja tela é
1024x768). Aqui a janela é forçada para várias larguras e nenhum controle visível pode sair dela. Linux e Windows."""
import os, sys, tempfile
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, _RAIZ); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "6_TESTE_ferramentas_dos_testes"))
import _resultado; _resultado.registrar(__file__)
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela em segundo plano (nao rouba foco)
import tkinter as tk, cofre_senhas as c
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome, flush=True); f.append(bool(cond))

def fora_da_janela(root, raiz):
    largura, altura = root.winfo_width(), root.winfo_height()
    fora, pilha = [], [raiz]
    while pilha:
        w = pilha.pop(); pilha.extend(w.winfo_children())
        if w is raiz or not w.winfo_ismapped():
            continue
        x, y = w.winfo_rootx() - root.winfo_rootx(), w.winfo_rooty() - root.winfo_rooty()
        if x < -2 or x + w.winfo_width() > largura + 2:
            fora.append(f"{w.winfo_class()} x={x} w={w.winfo_width()}")
    return fora

W = _resultado.pasta_temporaria("cofre_estreita_") if hasattr(_resultado, "pasta_temporaria") else tempfile.mkdtemp()
for largura, altura in ((957, 631), (1100, 680), (1280, 720)):
    root = tk.Tk(); root.geometry(f"{largura}x{altura}+0+0")
    app = c.App(root, os.path.join(W, "nao_existe", "cofre.dat"))
    root.geometry(f"{largura}x{altura}+0+0")      # o App ajusta a janela à tela; aqui a largura é imposta
    root.minsize(1, 1); root.maxsize(largura, altura)   # como num monitor desse tamanho: a janela não passa disso
    app.tela_criar()
    try:
        c.revelar_janela(root)
    except Exception:                               # noqa: BLE001
        root.deiconify()
    for _ in range(30):
        root.update()
    fora = fora_da_janela(root, app.frame)
    ok(root.winfo_width() <= largura + 2 and not fora,
       f"janela {root.winfo_width()} px: nenhum controle da tela de criação sai pelos lados {fora[:3]}")
    root.destroy()

print("\nTODOS OK" if all(f) else "\nHOUVE FALHAS")
sys.exit(0 if all(f) else 1)
