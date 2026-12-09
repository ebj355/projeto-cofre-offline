"""Achado F17: abrir() e salvar() montam o cofre inteiro em texto puro (todas as senhas) na memória, mas só o
fechar()/bloquear() chamavam varrer_memoria_livre() (a varredura de melhor esforço que sobrescreve blocos livres
do heap). Entre um abrir/salvar e o próximo fechar, os pedaços intermediários descartados podiam ficar soltos na
memória por muito tempo (o cofre pode ficar aberto horas). A correção chama varrer_memoria_livre() também logo
depois de salvar() e dos dois pontos de saída de abrir().

Prova: troca varrer_memoria_livre por um contador (sem mudar o que ele faz de verdade) e confere que salvar() e
abrir() de fato chamam a varredura, não só fechar()."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import cofre_senhas as c   # noqa: E402

falhas = 0
def ok(cond, nome):
    global falhas
    print(("  [OK] " if cond else "  [FALHOU] ") + nome)
    falhas += 0 if cond else 1

chamadas = []
original = c.varrer_memoria_livre
def contador(*a, **k):
    chamadas.append(1)
    return original(*a, **k)
c.varrer_memoria_livre = contador

try:
    d = tempfile.mkdtemp()
    caminho = os.path.join(d, "c.dat")
    SENHA = "Mestra-De-Teste-Aa1!-f17"
    c.Cofre.criar(caminho, SENHA, 3, c.MODO_S, "alto")

    antes = len(chamadas)
    v = c.Cofre.abrir(caminho, senha=SENHA)
    ok(len(chamadas) > antes, "abrir() chama varrer_memoria_livre() antes de devolver o cofre (achado F17)")

    v.registros.append(c.novo_item(servico="Conta", login="ana", senha="Pw-Teste-123!"))
    antes = len(chamadas)
    v.salvar()
    ok(len(chamadas) > antes, "salvar() chama varrer_memoria_livre() depois de gravar (achado F17)")

    # modo consulta (somente leitura) é outro ponto de saída de abrir() -- tem que varrer também
    antes = len(chamadas)
    v2 = c.Cofre.abrir(caminho, senha=SENHA, consulta=True)
    ok(len(chamadas) > antes, "abrir(consulta=True) também chama varrer_memoria_livre()")

    v.fechar()
    v2.fechar()
finally:
    c.varrer_memoria_livre = original

sys.exit(1 if falhas else 0)
