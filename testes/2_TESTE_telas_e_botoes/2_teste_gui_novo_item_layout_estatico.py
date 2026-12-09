"""Formulario 'Novo item': o dialogo de verdade nasce dentro da tela (nao extrapola a borda) e,
depois de recalculado (_recalcular_dialogo), continua dentro da tela, mesmo com o cofre cheio de
itens com textos enormes (o mesmo cenario de corte usado em 2_teste_gui_telas_fixas_sem_cortes.py).

Antes este arquivo so conferia, lendo o texto-fonte, se a funcao _recalcular_dialogo existia -- nao
abria nenhuma janela real nem provava nada sobre o layout. Agora abre o app de verdade e mede o
dialogo na tela."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A          # noqa: E402

TMP = A.preparar("cofre_gui_layout_novo_item_")
cs = A.importar_cofre()

rel = A.Relatorio("Novo item: dialogo nasce e fica dentro da tela")

ITENS = [
    dict(servico="Nome de conta absurdamente comprido " * 4, login="login" * 30, senha="s" * 200,
         grupo="Um grupo com nome muito muito comprido para testar o corte", notas="linha\n" * 60),
]


def dentro_da_tela(d):
    d.update_idletasks()
    x0, y0 = d.winfo_rootx(), d.winfo_rooty()
    x1, y1 = x0 + d.winfo_width(), y0 + d.winfo_height()
    sw, sh = d.winfo_screenwidth(), d.winfo_screenheight()
    return x0 >= 0 and y0 >= 0 and x1 <= sw and y1 <= sh, (x0, y0, x1, y1, sw, sh)


app, root, erros, msgs = A.abrir_app(cs, TMP, itens=ITENS)

app.novo()
A.bombear(root, 0.3)
dialogo = next((w for w in root.winfo_children() if getattr(w, "_formulario_item", False)), None)
rel.verifica(dialogo is not None, "o formulario 'Novo item' realmente abriu uma janela")

if dialogo is not None:
    ok, medida = dentro_da_tela(dialogo)
    rel.verifica(ok, "o dialogo nasce dentro dos limites da tela (nao extrapola)", str(medida))

    app._recalcular_dialogo(dialogo)
    A.bombear(root, 0.2)
    ok2, medida2 = dentro_da_tela(dialogo)
    rel.verifica(ok2, "depois de _recalcular_dialogo continua dentro da tela", str(medida2))

    rel.verifica(not erros.pegar(), "nenhum erro de verdade durante a abertura/recalculo do dialogo")
    dialogo.destroy()

A.fechar_app(cs, app)
sys.exit(rel.fim())
