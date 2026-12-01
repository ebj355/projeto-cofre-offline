# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""LIMPEZA DO TEXTO ABERTO NA MEMÓRIA: ao abrir e ao salvar, o cofre decifrado (todas as senhas em texto) é copiado em
variáveis temporárias que precisam ser sobrescritas com zeros.

Defeito que este teste pega: a limpeza era feita dentro de um laço (`for _o in (...)`); a tupla e a variável do laço
contam como "mais um dono" e a zerar_objeto recusava em silêncio, deixando o cofre inteiro em claro na memória.
Aqui conferimos que CADA pedido de limpeza dessas duas funções realmente apagou. Roda no Windows e no Linux
(a varredura da memória de verdade fica no 1_teste_memoria.py, só Linux)."""
import importlib.util, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "6_TESTE_ferramentas_dos_testes"))
import _resultado; _resultado.registrar(__file__)          # grava resultados/resultado_limpeza_texto_claro.txt

spec = importlib.util.spec_from_file_location("c", os.path.abspath(os.path.join(AQUI, "..", "..", "cofre_senhas.py")))
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
FAL = []


def ok(cond, msg):
    """Imprime [OK]/[FALHOU] (o executor procura estes marcadores) e guarda as falhas."""
    print(("  [OK]   " if cond else "  [FALHOU] ") + msg, flush=True)
    if not cond:
        FAL.append(msg)


original = c.zerar_objeto
pedidos = {}                                               # função que pediu -> [apagados, recusados]


def espiao(o, permitir_compartilhado=False):
    """Repassa o pedido e anota só o RESULTADO (não guarda o objeto, para não mudar a contagem de donos)."""
    quem = sys._getframe(1).f_code.co_name
    conta = type(o) in (str, bytes) and len(o) >= 2        # None e textos de 1 letra não são "recusa"
    r = original(o, permitir_compartilhado)
    if conta:
        pedidos.setdefault(quem, [0, 0])[0 if r else 1] += 1
    return r


c.zerar_objeto = espiao
c.NIVEIS["alto"] = (1, 8192)                               # Argon2id barato só aqui (o que se mede é a limpeza)
W = _resultado.pasta_temporaria("cofre_limpeza_")
P = os.path.join(W, "cofre.dat")
S = "".join(["cavalo azul come ", "pizza na chuva 2026"])

v = c.Cofre.criar(P, S, 5, 0, "alto")
v.registros.append(c.novo_item(servico="Banco", login="u", senha="".join(["Isca-", "senha-123456"]),
                               pin="".join(["99", "887766"]), notas="".join(["nota ", "secreta qualquer"])))
pedidos.clear()
v.salvar(); v.fechar()
a = pedidos.get("_json_do_cofre", [0, 0])
ok(a[0] > 0 and a[1] == 0, f"salvar: cada item serializado em texto foi apagado ({a[0]} apagados, {a[1]} recusados)")

pedidos.clear()
v = c.Cofre.abrir(P, senha=S)
a = pedidos.get("_decifrar_dados", [0, 0])
ok(a[0] >= 4 and a[1] == 0, f"abrir: o cofre decifrado em claro foi apagado ({a[0]} apagados, {a[1]} recusados)")
ok(v.registros[0]["senha"] == "Isca-senha-123456" and v.registros[0]["pin"] == "99887766"
   and v.registros[0]["notas"] == "nota secreta qualquer", "o item continua intacto depois da limpeza")
v.salvar(); v.fechar()
z = c.Cofre.abrir(P, senha=S)
ok(z.registros[0]["senha"] == "Isca-senha-123456", "salvar depois da limpeza grava o conteúdo certo")
z.fechar()

print("\nFALHAS: " + str(FAL) if FAL else "\nTODOS OK")
sys.exit(1 if FAL else 0)
