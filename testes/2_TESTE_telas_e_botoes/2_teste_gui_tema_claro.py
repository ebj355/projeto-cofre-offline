"""TEMA CLARO (Névoa) desenhado de verdade: as telas precisam continuar legíveis e inteiras.

Antes isto era conferido por fotos manuais (1082x686 e zoom de 150%). O teste das paletas
(1_teste_temas_aparencia.py) só olha as cores da tabela; aqui as telas são MONTADAS no tema claro e o teste confere,
widget por widget, o que realmente foi desenhado:
  1) nenhum controle visível sai da janela (nada cortado; numa área com rolagem ativa só a área precisa caber);
  2) todo texto tem contraste de leitura com o fundo em que foi desenhado (mínimo 3:1; um texto claro "esquecido" do
     tema escuro sobre fundo claro dá perto de 1:1 e é pego aqui);
  3) nenhuma cor que só existe nos temas escuros sobrou na tela (cor fixa no código, fora do tema).
Telas: criar cofre, desbloqueio, principal (com item selecionado) e "Novo item". Duas situações: 1082x686 a 100% e a
mesma área a 150% (Windows com zoom). Linux (tela virtual) e Windows. Fica na pasta 2 (telas e botões)."""
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A      # noqa: E402

TMP = A.preparar("cofre_tema_claro_", limite_segundos=600)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk                  # noqa: E402
from tkinter import ttk               # noqa: E402

TEMA = "Névoa"                        # o tema claro do cofre (antigo "Claro")
CONTRASTE_MINIMO = 3.0                # 3:1 = mínimo de leitura para texto (WCAG, texto grande/controles)
rel = A.Relatorio("Tema claro desenhado de verdade (Névoa)")
ITENS = [dict(servico="Banco do Bairro", login="ana@exemplo.com", senha="Abc-123-xyz-987-Q", grupo="Bancos",
              pin="4321", notas="anotação de teste")]
ESCUROS = [n for n in cs.PALETAS if n != TEMA]
VELHAS = A.cores_so_do_outro(cs, TEMA, ESCUROS)       # cores que NÃO existem no tema claro


def _hex(w, cor):
    """Cor do Tk (nome ou #rrggbb) em '#rrggbb'; None se não der para ler."""
    try:
        r, g, b = w.winfo_rgb(str(cor))
        return "#%02x%02x%02x" % (r >> 8, g >> 8, b >> 8)
    except (tk.TclError, ValueError):
        return None


def _cor_ttk(w, opcao):
    """Cor que um widget ttk realmente usa: a do próprio estilo, senão a do estilo da classe."""
    estilo = ttk.Style(w)
    nome = ""
    try:
        nome = str(w.cget("style"))
    except tk.TclError:
        pass
    for s in (nome, w.winfo_class()):
        if s:
            v = estilo.lookup(s, opcao)
            if v:
                return v
    return estilo.lookup(".", opcao)


# Botões ttk do cofre são IMAGENS (cantos arredondados): o estilo não informa a cor de fundo. Os botões principais
# ("Primario"/"Accent") são pintados com a cor 'prim' do tema; os demais usam superfícies próximas da do pai.
_FUNDO_DOS_BOTOES = {"Primario": "prim", "Accent": "prim"}


def _fundo(w):
    """Fundo em que o widget foi desenhado: o dele mesmo; se ele não tiver, o do pai mais próximo que tenha."""
    if w.winfo_class() == "TButton":
        try:
            estilo = str(w.cget("style"))
        except tk.TclError:
            estilo = ""
        for marca, chave in _FUNDO_DOS_BOTOES.items():
            if marca in estilo:
                return _hex(w, cs.CORES[chave])
    atual = w
    while atual is not None:
        try:
            if atual.winfo_class().startswith("T"):          # ttk
                v = _cor_ttk(atual, "background")
            else:
                v = atual.cget("bg") if "bg" in atual.keys() else ""
        except tk.TclError:
            v = ""
        if v:
            return _hex(w, v)
        atual = atual.master
    return None


def _frente(w):
    """Cor do texto do widget (ttk pelo estilo; tk pela opção fg)."""
    try:
        if w.winfo_class().startswith("T"):
            v = _cor_ttk(w, "foreground")
        else:
            v = w.cget("fg") if "fg" in w.keys() else ""
    except tk.TclError:
        v = ""
    return _hex(w, v) if v else None


def _areas_rolaveis(raiz):
    """Áreas com rolagem ATIVA (Canvas com uma barra de rolagem visível ao lado): o que passa da janela dentro delas
    não está cortado, é só a parte de baixo da rolagem. A própria área continua sendo conferida como qualquer widget."""
    areas = []
    for w in A.todos(raiz):
        try:
            if w.winfo_class() != "Canvas" or not w.winfo_ismapped():
                continue
            irmaos = w.master.winfo_children() if w.master is not None else []
            if any(i.winfo_class() == "TScrollbar" and i.winfo_ismapped() for i in irmaos):
                areas.append(w)
        except tk.TclError:
            continue
    return areas


def _descende(w, ancestral):
    """True se w está DENTRO de 'ancestral' (não conta o próprio ancestral)."""
    atual = w.master
    while atual is not None:
        if atual is ancestral:
            return True
        atual = atual.master
    return False


def conferir(nome, raiz, janela):
    """As três verificações numa tela (ou diálogo) já desenhada."""
    A.bombear(janela, 0.6)
    janela.update_idletasks()
    larg, alt = janela.winfo_width(), janela.winfo_height()
    fora, ilegiveis, textos = [], [], 0
    rolaveis = _areas_rolaveis(raiz)
    for w in A.todos(raiz):
        try:
            if not w.winfo_ismapped():
                continue
            x, y = w.winfo_rootx() - janela.winfo_rootx(), w.winfo_rooty() - janela.winfo_rooty()
            dentro_da_rolagem = any(_descende(w, c) for c in rolaveis)
            if not dentro_da_rolagem and (x < -2 or y < -2 or x + w.winfo_width() > larg + 2
                                          or y + w.winfo_height() > alt + 2):
                fora.append(f"{w.winfo_class()} {A.texto_de(w)[:20]!r} {x},{y} {w.winfo_width()}x{w.winfo_height()}")
            texto = A.texto_de(w).strip()
            if not texto or w.winfo_class() in ("TEntry", "Entry", "Text", "Canvas", "TCombobox"):
                continue
            frente, fundo = _frente(w), _fundo(w)
            if not frente or not fundo:
                continue
            textos += 1
            c = cs._contraste_wcag(frente, fundo)
            if c < CONTRASTE_MINIMO:
                ilegiveis.append(f"{w.winfo_class()} {texto[:24]!r} {frente} sobre {fundo} ({c:.1f}:1)")
        except tk.TclError:
            continue
    rel.verifica(not fora, f"{nome}: nenhum controle cortado ou fora da janela ({larg}x{alt})", "; ".join(fora[:4]))
    rel.verifica(textos > 0, f"{nome}: a tela tem textos para conferir ({textos})")
    rel.verifica(not ilegiveis, f"{nome}: todo texto legível no tema claro (contraste >= {CONTRASTE_MINIMO}:1)",
                 "; ".join(ilegiveis[:4]))
    sobras = A.varrer_cores_antigas(cs, raiz, VELHAS)
    rel.verifica(not sobras, f"{nome}: nenhuma cor dos temas escuros sobrou", "; ".join(sobras[:4]))


def nova_janela(escala, largura, altura):
    """Janela Tk na escala pedida (zoom do Windows) e com o tema claro salvo como preferência."""
    cs._salvar_preferencia_tema(TEMA)
    root = tk.Tk()
    root.withdraw()
    root.tk.call("tk", "scaling", escala * 96 / 72)      # 96 ppp = 100%; o cofre lê isto em definir_escala()
    cs.definir_escala(root)
    return root, (largura, altura)


def mostrar(root, tamanho):
    """Mostra a janela no tamanho do teste (depois de o App escolher o dele)."""
    try:
        cs.revelar_janela(root)
    except Exception:                  # noqa: BLE001 — o teste não cai por causa do "revelar"
        root.deiconify()
    root.geometry(f"{tamanho[0]}x{tamanho[1]}+0+0")
    A.bombear(root, 0.5)


_medida = tk.Tk()
TELA = (_medida.winfo_screenwidth(), _medida.winfo_screenheight())
_medida.destroy()
for escala, largura, altura in ((1.0, 1082, 686), (1.5, 1623, 1029)):
    rotulo = f"{int(escala * 100)}% {largura}x{altura}"
    rel.secao(f"Tema claro a {rotulo}")
    if largura > TELA[0] or altura > TELA[1]:
        rel.aviso(f"{rotulo}: maior que a tela deste computador; situação pulada")
        continue

    # criar cofre (programa novo, sem cofre)
    root, tam = nova_janela(escala, largura, altura)
    app = cs.App(root, os.path.join(TMP, f"novo_{int(escala * 100)}", "cofre.dat"))
    rel.verifica(cs.TEMA_ATUAL == TEMA, f"{rotulo}: o programa abriu no tema claro", cs.TEMA_ATUAL)
    app.mostrar_inicio()
    mostrar(root, tam)
    conferir(f"{rotulo} criar cofre", app.frame, root)
    A.fechar_app(cs, app)

    # desbloqueio, principal e Novo item (cofre com um item)
    root, tam = nova_janela(escala, largura, altura)
    caminho, cof = A.criar_cofre_de_teste(cs, TMP, ITENS)
    cof.fechar()
    app = cs.App(root, caminho)
    app.mostrar_inicio()
    mostrar(root, tam)
    conferir(f"{rotulo} desbloqueio", app.frame, root)
    app.cofre = cs.Cofre.abrir(caminho, senha=A.SENHA)
    app.tela_principal()
    A.bombear(root, 0.5)
    filhos = app.tree.get_children()
    if filhos:
        app.tree.selection_set(filhos[0])
    conferir(f"{rotulo} principal", app.frame, root)
    antes = set(A.toplevels(root))
    app.novo()
    A.bombear(root, 0.8)
    novos = [t for t in A.toplevels(root) if t not in antes]
    rel.verifica(bool(novos), f"{rotulo}: o formulário Novo item abriu")
    for t in novos:
        conferir(f"{rotulo} Novo item", t, t)
        t.destroy()
    A.fechar_app(cs, app)

sys.exit(rel.fim())
