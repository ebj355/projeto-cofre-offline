"""Barra lateral (PESSOAS + GRUPOS) na janela mínima 1082x686: nenhuma linha pode ficar espremida
nem sair da coluna. Com muitas pessoas e grupos, a paginação tem de cobrir o resto."""
import os, sys, tempfile, time
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, _RAIZ)
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela em segundo plano (nao rouba foco)
import tkinter as tk, cofre_senhas as c
from tkinter import messagebox
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))
W = tempfile.mkdtemp(prefix="cofre_gui_"); P = os.path.join(W, "g.dat")
SENHA = "cavalo azul come pizza na chuva"
v = c.Cofre.criar(P, SENHA, 5, c.MODO_OU, "alto")
for i in range(6):                                    # 6 pessoas e 14 grupos: mais do que cabe sem paginar
    for j in range(14):
        v.registros.append(c.novo_item(servico=f"Conta {i}-{j}", login="x@y.com", senha="Senha-Forte-123!",
                                       grupo=f"Grupo {j:02d}", pessoa=("" if i == 0 else f"Pessoa {i}")))
v.salvar()
messagebox.askyesno = lambda *a, **k: True
root = tk.Tk(); root.geometry("1082x686"); app = c.App(root, P)
app.cofre = c.Cofre.abrir(P, senha=SENHA); app.tela_principal()
t0 = time.time()
while time.time() - t0 < 1.0: root.update(); time.sleep(0.02)

def linhas_visiveis(barra):
    """Linhas desenhadas (cada uma é um Frame com altura fixa)."""
    return [it["linha"] for it in barra._itens.values()]

for nome, barra in (("pessoas", app.lateral_pessoas), ("grupos", app.lateral)):
    lin = linhas_visiveis(barra)
    ok(len(lin) >= 1, f"{nome}: mostra pelo menos 1 linha ({len(lin)})")
    alturas = [w.winfo_height() for w in lin]
    ok(all(h >= c._px(36) - 2 for h in alturas), f"{nome}: nenhuma linha espremida (alturas {sorted(set(alturas))})")
coluna = app.lateral.master.master                   # 'lat', a coluna inteira dos grupos
fundo_coluna = coluna.winfo_rooty() + coluna.winfo_height() - app._painel_seg.winfo_height()
ultima = max((w.winfo_rooty() + w.winfo_height() for w in linhas_visiveis(app.lateral)), default=0)
ok(ultima <= fundo_coluna + 2, f"grupos não passam do fim da coluna (última linha {ultima}, limite {fundo_coluna})")
ok(len(app.lateral.get_children()) > app.lateral._max_linhas and app.lateral._nav.winfo_ismapped(),
   "grupos que não cabem vão para outra página (botões ‹ › aparecem)")
# janela grande de novo: volta ao normal (4 pessoas e 8 grupos)
min_pessoas, min_grupos = app.lateral_pessoas._max_linhas, app.lateral._max_linhas
root.geometry("1600x1000")
t0 = time.time()
while time.time() - t0 < 1.0: root.update(); time.sleep(0.02)
# O Windows nao deixa a janela passar do tamanho da tela: numa tela baixa (ex.: o servidor do GitHub) ela nao chega a 1000 de altura.
# So exige 4/8 se a janela realmente ficou grande; senao exige apenas que nao tenha encolhido.
if root.winfo_height() >= 900:
    ok(app.lateral._max_linhas == 8 and app.lateral_pessoas._max_linhas == 4,
       f"janela grande: 4 pessoas e 8 grupos ({app.lateral_pessoas._max_linhas}/{app.lateral._max_linhas})")
else:
    ok(app.lateral._max_linhas >= min_grupos and app.lateral_pessoas._max_linhas >= min_pessoas,
       f"tela baixa (janela {root.winfo_height()} px): o numero de linhas nao diminuiu ({app.lateral_pessoas._max_linhas}/{app.lateral._max_linhas})")
root.destroy()
print(f"\n{sum(f)}/{len(f)} verificações passaram")
sys.exit(0 if all(f) else 1)
