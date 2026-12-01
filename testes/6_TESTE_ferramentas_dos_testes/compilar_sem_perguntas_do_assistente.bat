@rem ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
@echo off
rem Recompila e atualiza o cofre em %USERPROFILE%\CofreSenhas (no computador) sem perguntas (ver o .ps1 ao lado). Log em logs_de_compilacao\.
chcp 65001 >nul
cd /d "%~dp0..\.."
set "PYTHONDONTWRITEBYTECODE=1"
set /p SHA=<"%~dp0sha_esperado_do_assistente.txt"
for /f %%T in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%T"
set "LOG=%CD%\logs_de_compilacao\compilar-%STAMP%.log"
set "COMPLETO=%CD%\logs_de_compilacao\resultado completo"
if not exist "%COMPLETO%" mkdir "%COMPLETO%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Transcript -LiteralPath '%LOG%' -Force | Out-Null; try { & '%~dp0compilar_sem_perguntas_do_assistente.ps1' -Sha '%SHA%' -NoComputador; $c = $LASTEXITCODE } finally { Stop-Transcript | Out-Null }; exit $c"
set "COD=%errorlevel%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%CD%\consolidar_logs_compilacao.ps1" -Log "%LOG%" -Completo "%COMPLETO%\LOG_COMPLETO_COMPILACAO.log" -Erros "%COMPLETO%\LOG_COMPLETO_ERROS.log" -Codigo "%COD%" -Stamp "%STAMP%"
echo FIM codigo %COD% > "%~dp0..\resultados\resultado_compilacao_do_assistente.txt"
exit /b %COD%
