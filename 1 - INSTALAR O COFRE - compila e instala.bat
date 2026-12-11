@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
title Arca - Cofre de Seguranca - compilar e instalar
echo.
echo  === ARCA: iniciar a compilacao do cofre de seguranca ===
echo  Pasta: %CD%
echo.
rem --- 1) conferencias antes de comecar (nada e instalado aqui) ---
if not exist "%~dp0cofre_senhas.py" (echo  ERRO: falta o cofre_senhas.py nesta pasta. & goto :erro)
if not exist "%~dp0instalar_cofre.ps1" (echo  ERRO: falta o instalar_cofre.ps1 nesta pasta. & goto :erro)
echo  ---------------------------------------------------------------
echo  Modo de instalacao das bibliotecas:
set "NPAC=0"
if exist "%~dp0pacotes_NAO_MEXER\" for /f %%A in ('dir /b /a-d "%~dp0pacotes_NAO_MEXER" 2^>nul ^| find /c /v ""') do set "NPAC=%%A"
if %NPAC% GTR 2 (echo    OFFLINE: %NPAC% arquivos na pasta pacotes_NAO_MEXER - nao baixa nada, so confere os hashes.) else (echo    ONLINE: a pasta pacotes_NAO_MEXER esta vazia; as bibliotecas serao baixadas e conferidas por hash.)
echo.
echo  ---------------------------------------------------------------
echo  Python:
where py >nul 2>nul && (py -3.13 -c "import sys;print('   ',sys.version.split()[0],'encontrado')" 2>nul || echo    3.13 nao encontrado: o instalador oferece instalar.) || (where python >nul 2>nul && (python -c "import sys;print('   ',sys.version.split()[0],'encontrado')") || echo    nao encontrado: o instalador oferece instalar.)
echo.
echo  ---------------------------------------------------------------
echo  Conferencia do codigo: o instalador vai mostrar o SHA-256 COMBINADO dos 6 fontes (cofre_senhas, icones_marcas, fotos_cofre, fotos_validador, processo_isolado, planilha_segura)
echo  e pedir o hash INTEIRO (64 caracteres). Tenha em maos o valor informado por quem entregou os arquivos
echo  (nao copie o numero da tela: ele e calculado pelos proprios arquivos e nao prova nada).
echo.
rem --- 2) registro de depuracao desta execucao (so texto da tela; nenhuma senha e digitada aqui) ---
set "LOGDIR=%~dp0logs_de_compilacao"
if not exist "%LOGDIR%" mkdir "%LOGDIR%"
set "STAMP_FILE=%TEMP%\cofre_stamp_%RANDOM%.txt"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss" > "%STAMP_FILE%"
set /p STAMP=<"%STAMP_FILE%"
del /q "%STAMP_FILE%" >nul 2>nul
if not defined STAMP set "STAMP=sem_stamp_%RANDOM%"
set "LOG=%LOGDIR%\compilar-%STAMP%.log"
set "COMPLETO=%LOGDIR%\resultado completo"
if not exist "%COMPLETO%" mkdir "%COMPLETO%"
set "LOG_COMPLETO=%COMPLETO%\LOG_COMPLETO_COMPILACAO.log"
set "LOG_ERROS=%COMPLETO%\LOG_COMPLETO_ERROS.log"
echo  ---------------------------------------------------------------
echo  Registro desta execucao: %LOG%
echo.
echo  O instalador vai perguntar PRIMEIRO onde instalar: 1 = portatil (pendrive) ou 2 = no computador.
echo  ---------------------------------------------------------------
echo.
rem --- 3) chama o instalador (aceita a letra do pendrive: 1 - INSTALAR O COFRE - compila e instala.bat H) ---
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -Command "Start-Transcript -LiteralPath '%LOG%' -Force | Out-Null; try { & '%~dp0instalar_cofre.ps1' %* ; $c = $LASTEXITCODE } finally { Stop-Transcript | Out-Null }; exit $c"
set "COD=%errorlevel%"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0consolidar_logs_compilacao.ps1" -Log "%LOG%" -Completo "%LOG_COMPLETO%" -Erros "%LOG_ERROS%" -Codigo "%COD%" -Stamp "%STAMP%"
call :limpar_sobras "%~dp0"
if not "%COD%"=="0" goto :erro
call :limpar_sobras "%~dp0"
echo.
echo  Concluido. O registro desta execucao ficou em: %LOG%
echo  O instalador tambem grava logs\instalacao-*.log e instalacao_detalhada.log na pasta CofreSenhas do destino.
pause
exit /b 0
:erro
echo.
echo  A compilacao terminou com ERRO (codigo %COD%). Veja as mensagens acima, o registro em %LOG%
echo  e o instalacao_detalhada.log na pasta CofreSenhas do destino.
pause
exit /b 1

:limpar_sobras
rem Apaga as sobras que o Python/pytest deixam na pasta do projeto: __pycache__ e .pytest_cache (em qualquer nivel).
rem Uso: call :limpar_sobras "RAIZ\DO\PROJETO\"
for /d /r "%~1" %%D in (__pycache__) do @if exist "%%D" rd /s /q "%%D" >nul 2>nul
for /d /r "%~1" %%D in (.pytest_cache) do @if exist "%%D" rd /s /q "%%D" >nul 2>nul
exit /b 0
