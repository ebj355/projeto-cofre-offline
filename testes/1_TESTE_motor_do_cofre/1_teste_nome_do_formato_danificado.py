# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Um bit trocado no 'nome do formato' de um cofre ATUAL ('COFRE05' virando 'COFRE01') não pode fazer o cofre ser lido
como o formato antigo v1: antes isso GASTAVA uma tentativa (escrevendo no lugar errado do arquivo) e dizia 'senha
incorreta' com a senha certa. Agora: ArquivoCorrompido, arquivo intacto, nenhuma tentativa gasta.
Achado pelo 1_teste_severo (fuzz de bits) no Windows em 2026-12-01."""
import os, sys, tempfile
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import cofre_senhas as c
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))
c.NIVEIS["alto"] = (1, 8192)                       # Argon2 barato só aqui (o que se testa é a leitura do cabeçalho)
S = "cavalo azul come pizza na chuva"
ruins = []
for rodada in range(200):                           # o sal muda a cada cofre: o defeito dependia dele
    W = tempfile.mkdtemp(prefix="cofre_nome_"); P = os.path.join(W, "c.dat")
    v = c.Cofre.criar(P, S, 5, 0, "alto"); v.salvar(); v.fechar()
    d = bytearray(open(P, "rb").read()); d[6] ^= 0x04                 # '5' -> '1'
    open(P, "wb").write(bytes(d))
    try:
        c.Cofre.abrir(P, senha=S); r = "abriu"
    except Exception as e:
        r = type(e).__name__
    if r != "ArquivoCorrompido" or open(P, "rb").read() != bytes(d):
        ruins.append((rodada, r))
ok(not ruins, f"200 cofres com o nome do formato danificado: sempre 'arquivo danificado', sem tocar no arquivo {ruins[:3]}")
print("FALHAS:", f.count(False)); sys.exit(1 if False in f else 0)
