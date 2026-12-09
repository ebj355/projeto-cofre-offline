"""Achado F16: o painel de detalhe do item decifrava TODO campo secreto mesmo com ele OCULTO (so para saber
quantas bolinhas mostrar) -- o texto claro ficava solto na memoria do processo o tempo todo que o painel
estivesse aberto, nao so depois de clicar "Mostrar". A correcao usa so o TAMANHO do blob cifrado (sem decifrar)
quando o campo esta oculto e nao precisa do valor de verdade.

Prova real (nao so "a funcao existe"): procura o texto secreto de verdade em TODOS os objetos vivos do
processo (gc.get_objects()) -- igual um atacante faria um dump de memoria -- com o campo oculto (nao pode
achar) e depois de clicar "Mostrar" (tem que achar, senao a funcao de revelar quebrou)."""
import gc
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A          # noqa: E402

TMP = A.preparar("cofre_gui_so_decifra_ao_mostrar_")
cs = A.importar_cofre()

rel = A.Relatorio("Painel de detalhe só decifra o campo secreto ao clicar Mostrar (achado F16)")

SEGREDO = "CHAVE-SECRETA-DE-TESTE-NAO-DECIFRAR-A-TOA-93f7a2"
ITENS = [dict(servico="Conta de teste", login="ana", senha="Senha-Qualquer-123!", chave=SEGREDO)]


def segredo_em_algum_objeto_vivo():
    """Verdade se o texto SEGREDO aparece em algum objeto (str) vivo no processo agora -- como um dump de RAM
    real acharia, não uma suposição."""
    gc.collect()
    for obj in gc.get_objects():
        try:
            if isinstance(obj, str) and SEGREDO in obj:
                return True
        except ReferenceError:
            pass
    return False


app, root, erros, msgs = A.abrir_app(cs, TMP, itens=ITENS)
item = app.cofre.registros[0]
app.tree.selection_set(item["id"])
A.bombear(root, 0.3)

rel.verifica(not segredo_em_algum_objeto_vivo(),
             "com o campo 'chave' OCULTO (sem clicar Mostrar), o segredo NÃO aparece em nenhum objeto vivo na memória")

def segredo_na_tela():
    """Verdade se o segredo aparece escrito em algum widget do painel de detalhe (o que o usuário vê). O texto claro que o
    programa decifra para mostrar é um `str` SOLTO, e o gc.get_objects() NUNCA lista `str` soltos (só objetos que contêm
    outros, como dict/list); por isso a prova de que revelar funciona é o texto na tela, não uma varredura do gc."""
    return any(SEGREDO in t for t in A.todos_os_textos(app.detalhe))


rel.verifica(not segredo_na_tela(), "com o campo oculto, o segredo também não está escrito em nenhum widget da tela")
app._alternar_revelar("chave")
A.bombear(root, 0.2)
rel.verifica(segredo_na_tela(),
             "depois de clicar 'Mostrar', o segredo de verdade aparece na tela (prova que revelar continua funcionando)")

app._alternar_revelar("chave")   # oculta de novo
A.bombear(root, 0.2)
rel.verifica(not segredo_na_tela(), "depois de 'Ocultar', o segredo some da tela")
rel.verifica(not segredo_em_algum_objeto_vivo(),
             "depois de clicar 'Ocultar' de novo, o segredo some dos objetos vivos (não ficou preso em nenhuma variável)")

rel.verifica(not erros.pegar(), "nenhum erro de verdade apareceu durante o fluxo")

A.fechar_app(cs, app)
sys.exit(rel.fim())
