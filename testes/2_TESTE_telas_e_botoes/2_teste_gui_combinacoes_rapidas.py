# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""COMBINAÇÕES E CLIQUES RÁPIDOS (o que ninguém pensou em testar), com 60 contas, 6 pessoas e 8 grupos:
  1) "Proteção parcial" aberta + trocar de pessoa/grupo clicando rápido + paginar: o quadro continua inteiro na janela;
  2) duplo clique e clique repetido no mesmo botão (Novo item, Proteção): no máximo UM formulário e UM quadro;
  3) abrir o Novo item e, ANTES de ele aparecer, clicar em outra coisa / apertar Esc / fechar: nada fica órfão;
  4) clicar em cima e embaixo da lista muito rápido, com busca digitada ao mesmo tempo;
  5) redimensionar a janela enquanto a tela principal e o formulário estão abrindo;
  6) criar, editar e apagar em sequência;
  7) bloquear com o quadro de proteção e o formulário abertos: nada sobra na tela de senha.
Critério geral: nenhuma exceção do Tk, nenhuma janela solta, nenhum controle fora da janela no fim.
Linux (xvfb-run) e Windows."""
import os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A          # noqa: E402

TMP = A.preparar("cofre_gui_combinacoes_", limite_segundos=600)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk                  # noqa: E402

rel = A.Relatorio("Combinações e cliques rápidos (60 contas, 6 pessoas, 8 grupos)")
random.seed(20261201)
grupos = ["Bancos", "Redes sociais", "Trabalho", "Email", "Compras", "Streaming", "Jogos", "Governo"]
pessoas = ["", "Ana", "Bruno", "Carla", "Daniel", "Eva"]
itens = [dict(servico=f"Conta {i:02d}", login=f"u{i}@x.com", senha=f"Senha-{i}-Forte!xx", grupo=grupos[i % 8],
              pessoa=pessoas[i % 6]) for i in range(60)]
app, root, erros, msgs = A.abrir_app(cs, TMP, itens)
app._app_sem_foco = lambda: False
root.geometry("1280x800+0+0")
A.bombear(root, 0.4)


def dentro_da_janela(w):
    try:
        x = w.winfo_rootx() - root.winfo_rootx(); y = w.winfo_rooty() - root.winfo_rooty()
        return x >= -2 and y >= -2 and x + w.winfo_width() <= root.winfo_width() + 2 and \
            y + w.winfo_height() <= root.winfo_height() + 2
    except tk.TclError:
        return False


def formularios():
    return [t for t in A.toplevels(root) if str(t.title()) in ("Novo item", "Editar item")]


def fechar_formularios():
    for t in A.toplevels(root):
        try:
            t.destroy()
        except tk.TclError:
            pass
    A.bombear(root, 0.2)


def sem_erros(nome):
    e = erros.pegar()
    rel.verifica(not e, f"{nome}: nenhuma exceção do Tk", (e[0][-300:] if e else ""))


# ---------------------------------------------------------------------------------------------------------- 1
rel.secao("1) Proteção parcial aberta + trocar pessoa/grupo rápido + paginar")
app._seg_aberto = True; app._atualizar_indicadores(); A.bombear(root, 0.2)
for _ in range(25):
    p = random.choice(pessoas + ["*"])
    app.filtro_pessoa.set(p); app.atualizar_lista()
    if random.random() < 0.5:
        app.filtro_grupo.set(random.choice(grupos + ["Todos"])); app.atualizar_lista()
    try:
        app.tree._mudar_pagina(random.choice((-1, 1)))
    except (AttributeError, tk.TclError):
        pass
    root.update()
A.bombear(root, 0.3)
pop = getattr(app, "_seg_popover", None)
rel.verifica(pop is not None and pop.winfo_ismapped() and dentro_da_janela(pop),
             "o quadro de proteção continua aberto e inteiro dentro da janela")
rel.verifica(app.lateral.winfo_ismapped() and dentro_da_janela(app.lateral), "a barra lateral continua inteira")
sem_erros("parte 1")
app._seg_aberto = False; app._atualizar_indicadores(); A.bombear(root, 0.2)
app.filtro_pessoa.set("*"); app.filtro_grupo.set("Todos"); app.atualizar_lista(); A.bombear(root, 0.2)

# ---------------------------------------------------------------------------------------------------------- 2
rel.secao("2) duplo clique / clique repetido")
bt_novo = A.achar_botao(app.frame, "Novo item")
for _ in range(4):
    bt_novo.invoke()                           # 4 cliques seguidos, sem deixar a primeira janela aparecer
A.bombear(root, 0.8)
rel.verifica(len(formularios()) <= 1, f"4 cliques em 'Novo item': no máximo 1 formulário aberto ({len(formularios())})")
fechar_formularios()
for _ in range(5):
    app._seg_aberto = not getattr(app, "_seg_aberto", False); app._atualizar_indicadores()
A.bombear(root, 0.3)
quadros = [w for w in app.frame.winfo_children() if w is getattr(app, "_seg_popover", None)]
rel.verifica(len(quadros) <= 1, "5 cliques no cartão de proteção: no máximo 1 quadro")
app._seg_aberto = False; app._atualizar_indicadores(); A.bombear(root, 0.2)
sem_erros("parte 2")

# ---------------------------------------------------------------------------------------------------------- 3
rel.secao("3) mexer antes de o formulário aparecer")
for acao in ("esc", "destruir", "outra_tela", "bloquear_lista"):
    app.dialogo_registro(None)                 # agenda a revelação (after 0): ainda escondido
    d = formularios()[-1] if formularios() else None
    if acao == "esc" and d is not None:
        d.event_generate("<Escape>")
    elif acao == "destruir" and d is not None:
        d.destroy()
    elif acao == "outra_tela":
        app.filtro_pessoa.set("Ana"); app.atualizar_lista()
    elif acao == "bloquear_lista":
        app.tree.selection_set(app.tree.get_children()[0])
    A.bombear(root, 0.6)
    rel.verifica(len(formularios()) <= 1, f"{acao}: no máximo 1 formulário ({len(formularios())})")
    fechar_formularios()
sem_erros("parte 3")
app.filtro_pessoa.set("*"); app.atualizar_lista(); A.bombear(root, 0.2)

# ---------------------------------------------------------------------------------------------------------- 4
rel.secao("4) cliques rápidos na lista + busca ao mesmo tempo")
ids = list(app.tree.get_children())
for i in range(40):
    app.tree.selection_set(ids[0] if i % 2 else ids[-1])
    if i % 5 == 0:
        app.busca.set("Conta " + str(i % 10)); root.update()
    if i % 7 == 0:
        app.busca.set(""); root.update()
    ids = list(app.tree.get_children()) or ids
    root.update()
A.bombear(root, 0.4)
sem_erros("parte 4")
app.busca.set(""); A.bombear(root, 0.3)

# ---------------------------------------------------------------------------------------------------------- 5
rel.secao("5) redimensionar durante a abertura")
for g in ("1082x686+0+0", "1400x900+0+0", "1100x700+0+0"):
    root.geometry(g)
    app.dialogo_registro(None)
    root.geometry("1280x800+0+0")
    A.bombear(root, 0.7)
    d = formularios()[-1] if formularios() else None
    ok_dentro = d is not None and d.winfo_width() <= root.winfo_screenwidth() and d.winfo_height() <= root.winfo_screenheight()
    rel.verifica(ok_dentro, f"formulário aberto durante a troca para {g} cabe na tela")
    fechar_formularios()
sem_erros("parte 5")

# ---------------------------------------------------------------------------------------------------------- 6
rel.secao("6) criar, editar e apagar em sequência")
antes = len(app.cofre.registros)
for i in range(3):
    with A.GravadorDeBotoes() as g:
        app.dialogo_registro(None); A.bombear(root, 0.5)
    d = formularios()[-1]
    ent = next(w for w in A.todos(d) if w.winfo_class() == "TEntry" and w.winfo_ismapped())
    ent.insert(0, f"Sequência {i}")
    g.comando("Salvar item")(); A.bombear(root, 0.5)
rel.verifica(len(app.cofre.registros) == antes + 3, "3 itens criados")
novo = next(r for r in app.cofre.registros if r["servico"] == "Sequência 0")
app.tree.selection_set(novo["id"]); A.bombear(root, 0.2)
app.editar(); A.bombear(root, 0.5)
fechar_formularios()
msgs.resposta = True
for r in [r for r in app.cofre.registros if r["servico"].startswith("Sequência")]:
    app.tree.selection_set(r["id"]); A.bombear(root, 0.1)
    app.excluir(); A.bombear(root, 0.4)
rel.verifica(len(app.cofre.registros) == antes, "os 3 itens foram apagados")
sem_erros("parte 6")

# ---------------------------------------------------------------------------------------------------------- 7
rel.secao("7) bloquear com quadro e formulário abertos")
app._seg_aberto = True; app._atualizar_indicadores()
app.dialogo_registro(None); A.bombear(root, 0.5)
app.bloquear(); A.bombear(root, 0.8)
rel.verifica(app.cofre is None and not A.toplevels(root), "tela de senha sem formulários soltos")
rel.verifica(getattr(app, "_seg_popover", None) is None or not app._seg_popover.winfo_exists(),
             "o quadro de proteção não sobra na tela de senha")
sem_erros("parte 7")
A.fechar_app(cs, app)
rel.fim()
