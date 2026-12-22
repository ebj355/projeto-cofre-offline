@echo off
setlocal
cd /d "%~dp0"
set "LOG=%TEMP%\envio_git.log"

echo ===== Enviar projeto para o GitHub =====
echo.
echo Pressione ENTER para comecar o envio (ou feche esta janela para cancelar).
pause >nul
echo.

where git >nul 2>nul
if errorlevel 1 goto SEMGIT

rem --- Primeira vez: cria o repositorio local ---
if not exist ".git" git init
if not exist ".git" goto ERRO
git symbolic-ref HEAD refs/heads/main >nul 2>nul

rem --- Se sobrou um rebase travado de antes, cancela ---
if exist ".git\rebase-merge" git rebase --abort
if exist ".git\rebase-apply" git rebase --abort

rem --- Nome (so pergunta se ainda nao estiver configurado) ---
:NOME
set "GNOME="
for /f "delims=" %%A in ('git config user.name') do set "GNOME=%%A"
if defined GNOME goto EMAIL
set /p GNOME=Seu nome para aparecer nos commits: 
if not defined GNOME goto NOME
git config user.name "%GNOME%"

rem --- E-mail (so pergunta se ainda nao estiver configurado) ---
:EMAIL
set "GEMAIL="
for /f "delims=" %%A in ('git config user.email') do set "GEMAIL=%%A"
if defined GEMAIL goto REMOTO
set /p GEMAIL=Seu e-mail do GitHub: 
if not defined GEMAIL goto EMAIL
git config user.email "%GEMAIL%"

rem --- Endereco do repositorio (so pergunta na primeira vez) ---
:REMOTO
set "URL="
for /f "delims=" %%A in ('git remote get-url origin 2^>nul') do set "URL=%%A"
if defined URL goto COMMIT
echo.
echo Primeira vez neste projeto. Crie um repositorio vazio no GitHub e cole o endereco dele.
echo Exemplo: https://github.com/seu-usuario/seu-projeto.git
set /p URL=Endereco do repositorio: 
if not defined URL goto REMOTO
git remote add origin "%URL%"
if errorlevel 1 goto ERRO

rem --- Mensagem e commit ---
:COMMIT
echo.
set "MSG="
set /p MSG=Descreva a mudanca (ou aperte Enter para usar data e hora): 
if "%MSG%"=="" set "MSG=Atualizacao %date% %time:~0,5%"

rem --- 1o add: TODO arquivo que o Git ja conhece (alteracoes e arquivos apagados na pasta somem do GitHub tambem).
rem     2o add: arquivos novos do projeto. Ficam FORA de proposito: CLAUDE.md, skills_plugins.txt e .claude\
rem     (configuracao pessoal do assistente) e tudo que o .gitignore barra (cofres, chaves, planilhas, .exe).
rem Os dois arquivos de pacotes entram so se existirem, e apenas no segundo "git add": o primeiro (-u) so aceita
rem arquivo que o Git ja conhece e parava tudo com "pathspec did not match any file(s) known to git".
set "PACOTES="
if exist "pacotes_NAO_MEXER\LEIA-ME.txt" set "PACOTES=pacotes_NAO_MEXER/LEIA-ME.txt"
if exist "pacotes_NAO_MEXER\SHA256.txt" set "PACOTES=%PACOTES% pacotes_NAO_MEXER/SHA256.txt"
git -c core.safecrlf=false add -u -- . > "%LOG%" 2>&1
if errorlevel 1 goto ERRO_ADD
git -c core.safecrlf=false add -- .gitignore LICENSE README.md cofre_senhas.py icones_marcas.py fotos_cofre.py fotos_validador.py processo_isolado.py planilha_segura.py PLANO_AREA_DE_FOTOS.md instalar_cofre.ps1 baixar_pacotes_offline.ps1 consolidar_logs_compilacao.ps1 "1 - INSTALAR O COFRE - compila e instala.bat" "2 - TESTAR TUDO - roda todos os testes.bat" "3 - BAIXAR PACOTES - so para instalar sem internet.bat" "4 - ATUALIZAR MAPA DO CODIGO - trail.bat" "5 - ENVIAR PRO GITHUB - publica no repositorio.bat" requirements.txt requirements-test-direct.in requirements-test-lock.txt ruff.toml ".github" documentacao testes ferramentas_windows_opcionais %PACOTES% >> "%LOG%" 2>&1
if errorlevel 1 goto ERRO_ADD
git diff --cached --quiet
if errorlevel 1 goto CRIAR_COMMIT
goto DEPOIS_COMMIT

:CRIAR_COMMIT
set "ARQUIVO_MSG=%TEMP%\arca_commit_%RANDOM%.txt"
>"%ARQUIVO_MSG%" echo %MSG%
git commit -F "%ARQUIVO_MSG%" > "%LOG%" 2>&1
set "RC=%errorlevel%"
del /q "%ARQUIVO_MSG%" >nul 2>nul
type "%LOG%"
if not "%RC%"=="0" goto ERRO_COMMIT

:DEPOIS_COMMIT
git branch -M main >nul 2>nul
if errorlevel 1 goto ERRO

rem --- Diferencia GitHub vazio de falha de rede/autenticacao ---
git ls-remote --exit-code --heads origin main > "%LOG%" 2>&1
set "RC=%errorlevel%"
if "%RC%"=="0" goto PUXAR
if "%RC%"=="2" goto ENVIAR
type "%LOG%"
goto ERRO

:PUXAR
echo.
echo Sincronizando com o GitHub...
git pull --rebase --autostash origin main > "%LOG%" 2>&1
set "RC=%errorlevel%"
type "%LOG%"
if "%RC%"=="0" goto ENVIAR
if exist ".git\rebase-merge" goto CONFLITO
if exist ".git\rebase-apply" goto CONFLITO
goto ERRO

:CONFLITO
echo.
echo Conflito encontrado. Nenhuma versao sera sobrescrita automaticamente.
git rebase --abort
goto ERRO

:ENVIAR
echo.
git push -u origin main > "%LOG%" 2>&1
set "RC=%errorlevel%"
type "%LOG%"
if not "%RC%"=="0" goto ERRO

echo.
echo ===== Terminado com sucesso! =====
goto FIM

:SEMGIT
echo O Git nao esta instalado. Baixe em https://git-scm.com/download/win e rode de novo.
goto FIM

:ERRO
echo.
echo ===== DEU ERRO. Leia a mensagem acima. =====
goto FIM

:ERRO_ADD
echo.
echo ===== O Git nao conseguiu preparar os arquivos permitidos =====
type "%LOG%"
goto ERRO

:ERRO_COMMIT
echo.
echo ===== O Git nao conseguiu criar o commit =====
goto ERRO

:FIM
echo.
pause
