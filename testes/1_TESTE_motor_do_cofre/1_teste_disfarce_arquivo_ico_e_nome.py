"""Disfarce do ARQUIVO do cofre (nome do .exe + ícone .ico), para o instalador usar na compilação.

Confere (sem Windows): para cada uma das 15 aparências discretas, `ico_discreto` devolve um .ico válido (cabeçalho,
várias resoluções, cada imagem em PNG) e `nome_arquivo_discreto` devolve um nome de arquivo do Windows seguro
(sem caracteres proibidos, sem acento, termina em .exe, sem nome reservado, único entre as 15). Fica na pasta 1."""
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(AQUI, "..", "..")))
import icones_marcas as im  # noqa: E402

falhas = []


def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


nomes_vistos = set()
for chave, titulo, _cor in im.APARENCIAS_DISCRETAS:
    dados = im.ico_discreto(chave)
    ok(dados[:4] == b"\x00\x00\x01\x00", f"{chave}: cabeçalho .ico")
    n = struct.unpack("<H", dados[4:6])[0]
    ok(n >= 4, f"{chave}: {n} resoluções (mínimo 4)")
    todos_png = True
    larguras = []
    for i in range(n):
        ent = dados[6 + 16 * i: 22 + 16 * i]
        larg, alt = ent[0] or 256, ent[1] or 256
        tam, desl = struct.unpack("<II", ent[8:16])
        larguras.append(larg)
        if larg != alt or dados[desl:desl + 8] != b"\x89PNG\r\n\x1a\n" or desl + tam > len(dados):
            todos_png = False
    ok(todos_png, f"{chave}: todas as imagens são PNG quadradas e dentro do arquivo")
    ok({16, 32, 48} <= set(larguras), f"{chave}: tem 16, 32 e 48 px")
    nome = im.nome_arquivo_discreto(chave)
    ok(nome.lower().endswith(".exe") and len(nome) <= 40, f"{chave}: nome '{nome}' termina em .exe")
    base = nome[:-4]
    ok(all(ch.isascii() and (ch.isalnum() or ch in " -_") for ch in base), f"{chave}: nome só com letras/números/espaço")
    ok(base.upper() not in {"CON", "PRN", "AUX", "NUL", "COM1", "LPT1"} and not base.endswith((" ", ".")),
       f"{chave}: nome não reservado")
    ok("cofre" not in base.lower() and "arca" not in base.lower(), f"{chave}: nome não revela 'cofre'")
    ok(nome.lower() not in nomes_vistos, f"{chave}: nome único")
    nomes_vistos.add(nome.lower())

try:
    im.ico_discreto("nao_existe")
    ok(False, "chave desconhecida deve dar erro")
except ValueError:
    ok(True, "chave desconhecida dá ValueError")

print("\nPASSOU" if not falhas else f"\nFALHOU {len(falhas)}")
sys.exit(1 if falhas else 0)
