# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""NOMES INVISÍVEIS: conta, grupo ou pessoa com nome feito só de caracteres que não aparecem na tela (preenchimento
coreano U+3164, braile vazio U+2800, espaço de largura zero, junção de palavras U+2060...) virava uma linha "sem nome"
na lista. O núcleo (nome_visivel) recusa esses nomes e a importação de planilha troca por um nome de verdade.
Uso:  python testes/1_TESTE_motor_do_cofre/1_teste_nomes_visiveis.py"""
import os, sys, tempfile
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
os.chdir(tempfile.mkdtemp(prefix="teste_cofre_nomes_"))
import openpyxl, cofre_senhas as c
f = []
def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome, flush=True); f.append(bool(cond))

print("== 1) nome_visivel")
INVISIVEIS = ["", "   ", "\t", "ㅤ", "⠀⠀", "​", "⁠", "﻿", "ﾠ", "ᅟᅠ",
              "᠎", "͏", "‮", "  "]
for t in INVISIVEIS:
    ok(c.nome_visivel(t) == "", f"{t!r} não é nome")
for t, esperado in (("Banco", "Banco"), ("  Banco   Azul ", "Banco Azul"), ("‮Banco", "Banco"), ("中文", "中文"),
                    ("😀", "😀"), ("-", "-"), ("7", "7")):
    ok(c.nome_visivel(t) == esperado, f"{t!r} -> {esperado!r}")

print("== 2) importação: conta com nome invisível ganha um nome de verdade; grupo invisível vira 'sem grupo'")
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Contas"
ws.append(["Conta / App", "Login", "Senha", "Grupo"])
ws.append(["ㅤ", "ana@x.com", "Senha-Forte-1!", "⠀"])
ws.append(["​⁠", "", "Senha-Forte-2!", "Bancos"])
ws.append(["Gmail", "bia@x.com", "Senha-Forte-3!", "Email"])
wb.save("p.xlsx")
novos, avisos = c.ler_planilha("p.xlsx")
nomes = [r["servico"] for r in novos]
ok(len(novos) == 3, f"as 3 contas foram lidas ({len(novos)})")
ok(all(c.nome_visivel(n) for n in nomes), f"nenhuma conta importada fica sem nome visível {nomes!r}")
ok(nomes[0] == "ana@x.com", "sem nome: usa o login como nome")
ok(all(c.nome_visivel(r["grupo"]) or r["grupo"] == "" for r in novos), "grupo invisível vira sem grupo")
ok(novos[0]["grupo"] == "" and novos[1]["grupo"] == "Bancos", "os grupos de verdade continuam")

print("\nTODOS OK" if all(f) else "\nHOUVE FALHAS")
sys.exit(0 if all(f) else 1)
