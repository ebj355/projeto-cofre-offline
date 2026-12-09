@echo off
rem Atualiza o mapa do codigo (trail) do cofre e mostra se o mapa mudou. So mexe em .trail\cache.
cd /d "%~dp0"
set "MAPA=.trail\cache\.graph\wiring.json"
where trail >nul 2>nul
if errorlevel 1 (
    echo.
    echo O comando "trail" nao foi encontrado neste computador.
    echo Sem ele o mapa nao e atualizado. Fale com o Claude para instalar.
    echo.
    pause
    exit /b 1
)
set "ANTES=mapa nao existe"
if exist "%MAPA%" for %%F in ("%MAPA%") do set "ANTES=%%~tF  (%%~zF bytes)"
echo.
echo Mapa ANTES : %ANTES%
echo Atualizando o mapa do codigo...
rem "call" e obrigatorio: o trail e um .cmd do npm e, sem call, este .bat terminaria aqui (a janela fecharia sozinha).
call trail map >nul
if errorlevel 1 (
    echo.
    echo O trail deu erro ao atualizar. Veja a mensagem acima e mande para o Claude.
    echo.
    pause
    exit /b 1
)
rem O trail atualiza so o grafo; isto refaz tambem os mapas em texto (.trail\cache\*.md) que o Claude le com grep.
echo Atualizando os mapas em texto...
rem Tudo o que acontece aqui fica gravado em .trail\ultima_execucao.txt (o Claude le esse arquivo para ver o resultado).
echo Executado em %date% %time% por "%~f0" > ".trail\ultima_execucao.txt"
powershell -NoProfile -ExecutionPolicy Bypass -File ".trail\gerar_mapa_md.ps1" >> ".trail\ultima_execucao.txt" 2>&1
set "RESULTADO_MAPAS=%errorlevel%"
echo Codigo de saida do gerador: %RESULTADO_MAPAS% >> ".trail\ultima_execucao.txt"
type ".trail\ultima_execucao.txt"
if not "%RESULTADO_MAPAS%"=="0" (
    echo.
    echo AVISO: nao consegui atualizar os mapas em texto. Mande a mensagem acima para o Claude.
)
set "DEPOIS=mapa nao existe"
if exist "%MAPA%" for %%F in ("%MAPA%") do set "DEPOIS=%%~tF  (%%~zF bytes)"
echo Mapa DEPOIS: %DEPOIS%
for %%F in (".trail\cache\cofre_senhas.md") do echo Mapa em texto: %%~tF  (deve ser a hora de agora)
echo.
if "%ANTES%"=="%DEPOIS%" (
    echo RESULTADO: o grafo nao mudou: nenhum arquivo do codigo mudou desde a ultima vez, o que e normal. Veja a hora do Mapa em texto acima.
) else (
    echo RESULTADO: o mapa FOI atualizado.
)
echo.
echo Situacao do trail:
call trail status
echo.
pause
