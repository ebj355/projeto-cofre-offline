@echo off
rem Confere se o CofreSenhas.exe (ou o nome de disfarce) e o MESMO que voce compilou: calcula o SHA-256 e compara com
rem o numero que voce anotou em PAPEL depois da instalacao. Somente leitura: nao grava nem altera nada.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0_scripts_internos_nao_mexer\verificar_exe.ps1" %*
echo.
pause
