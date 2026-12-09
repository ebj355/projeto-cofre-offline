"""Instalador x programa: a tabela de disfarces do instalador (PowerShell) tem de ser IGUAL à do programa.

O instalador não roda Python antes da escolha, então guarda uma cópia da lista (chave, título, nome do .exe). Este teste
lê o instalador como texto e confere, para cada uma das 15 aparências: mesma chave, mesmo título e o mesmo nome de
arquivo que `nome_arquivo_discreto`. Também confere que o nome fixo CofreSenhas.exe foi trocado, nos pontos que mexem
com arquivos, pela lista de nomes possíveis. Procura `instalar_cofre.NOVO.ps1` e, se não existir, `instalar_cofre.ps1`.
Roda em qualquer sistema (só lê texto)."""
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
import icones_marcas as im  # noqa: E402

falhas = []


def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


alvo = next((os.path.join(RAIZ, n) for n in ("instalar_cofre.NOVO.ps1", "instalar_cofre.ps1")
             if os.path.exists(os.path.join(RAIZ, n))), None)
ok(alvo is not None, "achou o instalador")
txt = open(alvo, encoding="utf-8-sig").read()
bloco = re.search(r"\$DISFARCES\s*=\s*@\((.*?)\n\)", txt, re.S)
ok(bloco is not None, "instalador tem a tabela $DISFARCES")
linhas = re.findall(r"@\('([^']+)',\s*'([^']+)',\s*'([^']+)'\)", bloco.group(1)) if bloco else []
esperado = [(k, n, im.nome_arquivo_discreto(k)) for k, n, _c in im.APARENCIAS_DISCRETAS]
ok(len(linhas) == len(esperado), f"{len(linhas)} disfarces no instalador (esperado {len(esperado)})")
ok(linhas == esperado, "tabela do instalador igual à do programa (chave, título, nome do .exe, na mesma ordem)")
ok("$NOMES_EXE_POSSIVEIS" in txt, "instalador define $NOMES_EXE_POSSIVEIS")
ok(re.search(r"\$nomeFinal\s*=\s*\$nomeExe", txt) is not None, "nome final do programa vem do disfarce escolhido")
ok("($n -ne 'CofreSenhas.exe')" not in txt, "lista de arquivos de apoio não esconde só o nome fixo")
ok("ico_discreto" in txt, "instalador gera o ícone do disfarce (ico_discreto)")
ok("Boas-vindas" in txt and "Resumo da instalação" in txt, "instalador tem tela de boas-vindas e resumo antes de compilar")
ok(re.search(r"Resumo da instalação.*?\[ENTER = começar", txt, re.S) is not None, "resumo termina com ENTER = começar / N = cancelar")
ok(re.search(r"remove os outros nomes|programa antigo removido", txt) is not None, "instalador remove o programa antigo de outro nome")
prog = open(os.path.join(RAIZ, "cofre_senhas.py"), encoding="utf-8").read()
ok('WerRemoveExcludedApplication("CofreSenhas.exe", False)' not in prog, "relatório de falhas não usa só o nome fixo do .exe")
# SEGURANÇA: nomes de disfarce são nomes COMUNS (Agenda.exe, Calculadora.exe...). O instalador não pode apagar, nem tratar
# como "programa do cofre", um arquivo com esse nome que seja de outra pessoa/programa (pasta Documentos, Área de Trabalho...).
leg = re.search(r"function Remove-ProgramaLegado.*?\n\}", txt, re.S)
ok(leg is not None and "NOMES_EXE_POSSIVEIS" not in leg.group(0), "limpeza de instalação legada só apaga os nomes ORIGINAIS (nunca nomes de disfarce)")
cls = re.search(r"\$nomesPrograma = @\(.*?\)[^\n]*\n", txt, re.S)
ok(cls is not None and "NOMES_EXE_POSSIVEIS" not in cls.group(0), "detecção de instalação existente não trata nomes de disfarce como programa do cofre")
rem = re.search(r"foreach \(\$nomeAntigo in.*?\n    \}\n", txt, re.S)
ok(rem is not None and "20MB" in rem.group(0) and "cofre.dat" in rem.group(0),
   "remoção do programa antigo exige tamanho de programa do cofre (>20 MB) e cofre.dat na pasta")
ok(re.search(r"\$_\.Name -notin \$NOMES_EXE_POSSIVEIS", txt) is None, "limpeza da Área de Trabalho não usa nomes de disfarce")
uso = re.search(r"\$DISFARCE_USO = @\{(.*?)\n\}", txt, re.S)
chaves = re.findall(r"@\('([a-z]+)',", bloco.group(1)) if bloco else []
usadas = dict(re.findall(r"([a-z]+) = '(pendrive|pc|ambos)'", uso.group(1))) if uso else {}
ok(uso is not None and sorted(usadas) == sorted(chaves) and len(chaves) == 15, "todo disfarce tem um uso (pendrive, pc ou ambos) para a dica do instalador")
ok({"pendrive", "pc", "ambos"} <= set(usadas.values()), "a lista tem disfarces para pendrive, para PC e para os dois")
print("\nPASSOU" if not falhas else f"\nFALHOU {len(falhas)}")
sys.exit(1 if falhas else 0)
