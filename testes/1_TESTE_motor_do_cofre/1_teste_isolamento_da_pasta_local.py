# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Os TESTES nunca podem tocar na pasta local VERDADEIRA do cofre (%LOCALAPPDATA%\\CofreSenhas: segredo do computador
autorizado e preferências). Rodando o .py, o cofre tem de obedecer a LOCALAPPDATA que o teste define; só o .exe
compilado pergunta ao Windows (para outro programa não conseguir redirecionar a pasta).
Pega o defeito de 2026-12-01: a troca para a pasta do Windows também no .py fez um teste sobrescrever o pc_local.bin real."""
import os, sys, tempfile
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import cofre_senhas as c
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))
W = tempfile.mkdtemp(prefix="cofre_isolamento_")
os.environ["LOCALAPPDATA"] = W
ok(c._arquivo_segredo_local().startswith(W), "no .py, o segredo local fica na LOCALAPPDATA do teste")
ok(c._caminho_preferencias().startswith(W) or not c.EH_WINDOWS, "no .py, as preferências ficam na LOCALAPPDATA do teste")
c.__compiled__ = True
try:
    ok(not c.EH_WINDOWS or not c._arquivo_segredo_local().startswith(W), "no .exe, a variável não redireciona a pasta")
finally:
    del c.__compiled__
print("FALHAS:", f.count(False)); sys.exit(1 if False in f else 0)
