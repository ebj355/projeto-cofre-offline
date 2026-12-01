# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Tarefa temporária do assistente: só confere se o CofreSenhas.exe preso (PID 44480) já saiu da lista."""
import subprocess
print(subprocess.run(["tasklist", "/FI", "IMAGENAME eq CofreSenhas.exe", "/V"], capture_output=True, text=True, errors="replace").stdout)
