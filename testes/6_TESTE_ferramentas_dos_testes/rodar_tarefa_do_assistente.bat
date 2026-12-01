@rem ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
@echo off
rem Tarefa temporaria do assistente: fotografa a abertura das telas com um cofre de demonstracao (diagnostico visual).
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "SAIDA=%~dp0..\resultados\resultado_tarefa_do_assistente.txt"
set "PY=%~dp0..\ambiente_virtual_ferramentas (NAO MEXER)\Scripts\python.exe"
set "COFRE_GUI_TESTS_BACKGROUND="
"%PY%" "%~dp0tarefa_do_assistente.py" > "%SAIDA%" 2>&1
echo FIM >> "%SAIDA%"
