# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Marcas e grupos: toda marca sugerida tem grupo, nenhuma é repetida (Twitter = X), o nome sugerido volta para a
mesma marca, e textos comuns não viram marca por engano (um 'x' no meio de 'Alexa')."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import collections
import icones_marcas as im
import cofre_senhas as c
falhas = []
def ok(cond, msg):
    if not cond: falhas.append(msg)

# 1) toda marca tem exatamente um grupo, e o grupo só cita marcas que existem
sem = [k for k in im.MARCAS if k not in im.GRUPO_DA_MARCA]
ok(not sem, "marcas sem grupo: %s" % sem)
fantasma = [k for k in im.GRUPO_DA_MARCA if k not in im.MARCAS]
ok(not fantasma, "grupo cita marca que não existe: %s" % fantasma)
cont = collections.Counter(k for v in im.GRUPOS.values() for k in v.split())
ok(not [k for k, n in cont.items() if n > 1], "marca em dois grupos: %s" % [k for k, n in cont.items() if n > 1])

# 2) item único: X/Twitter e os demais duplicados
ok("twitter" not in im.MARCAS and "x" in im.MARCAS, "Twitter e X devem ser um item só")
nomes = [nome for _, nome in im.sugerir("tw", 20)] + [nome for _, nome in im.sugerir("x", 20)]
ok(nomes.count("X (Twitter)") == 2 and not [n for n in nomes if n in ("Twitter", "Tw")], "X apareceu repetido: %s" % nomes)
for dup, unica in im.UNIFICAR.items():
    ok(dup not in im.MARCAS, "duplicada ainda é marca: " + dup)
    ok(im.achar_marca(dup) == unica, "apelido %s não leva a %s (levou a %s)" % (dup, unica, im.achar_marca(dup)))
nomes_todos = [im._nome_exibicao(k) for k in im.MARCAS]
rep = [n for n, q in collections.Counter(n.casefold() for n in nomes_todos).items() if q > 1]
ok(not rep, "nome de exibição repetido: %s" % rep)

# 3) o nome que a sugestão escreve no campo sempre volta para a mesma marca e para o mesmo grupo
for k in im.MARCAS:
    nome = im._nome_exibicao(k)
    ok(im.achar_marca(nome) == k, "ida e volta falhou: %s -> %s -> %s" % (k, nome, im.achar_marca(nome)))
    ok(c.grupo_recomendado(nome) == im.GRUPO_DA_MARCA[k], "grupo errado para %s: %s" % (nome, c.grupo_recomendado(nome)))

# 4) a lista de sugestões mostra o nome digitado por inteiro primeiro (X antes de XP)
ok(im.sugerir("x")[0][0] == "x", "digitar 'x' deve sugerir o X primeiro")

# 5) sem falso positivo por trecho curto
for texto in ("Alexa", "Pearl", "Maxwell Silva", "Doidera", "Zebra"):
    ok(im.achar_marca(texto) is None, "%s virou marca: %s" % (texto, im.achar_marca(texto)))
ok(im.achar_marca("Netflix Brasil") == "netflix" and im.achar_marca("Banco do Brasil S.A.") == "bancodobrasil", "nome composto")
ok(im.achar_marca("LoL") == "leagueoflegends" and im.achar_marca("Banese") == "banese", "apelidos LoL/Banese")
ok(im.achar_marca("PS5") == "playstation" and c.grupo_recomendado("PS Plus") == "Jogos", "PlayStation/PS Plus")
print("FALHAS:", falhas)
sys.exit(1 if falhas else 0)
