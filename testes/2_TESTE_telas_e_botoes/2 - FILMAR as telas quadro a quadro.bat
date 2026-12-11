@echo off
chcp 65001 >nul
setlocal
rem FILMA quadro a quadro (pixels reais da tela, ~100 fotos por segundo) os 4 momentos em que a tela se montava na
rem frente do usuario: senha -> tela principal, abrir Novo item, gerar a senha na tela de criar e destruir -> tela inicial. So Windows. Usa um cofre de mentira (pasta temporaria,
rem apagada no fim); nunca toca no seu cofre. Resultado: testes\resultados\resultado_filmagem_quadro_a_quadro.txt
rem e as fotos em testes\resultados\capturas\filmagem_quadro_a_quadro\.
cd /d "%~dp0"
set "RAIZ=%~dp0..\.."
set "VENV=%~dp0_venv_filme_tmp"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONDONTWRITEBYTECODE=1"
echo.
echo  ============================================================================
echo   FILMAGEM DAS TELAS, QUADRO A QUADRO
echo   Janelas do cofre (de mentira) vao abrir e fazer tudo sozinhas: desbloquear,
echo   abrir Novo item, gerar senha e destruir um cofre de teste. NAO MEXA no mouse nem no teclado ate terminar (~40 s).
echo  ============================================================================
echo.
where py >nul 2>nul || (echo  Python nao encontrado. Instale o Python 3.13 e rode de novo. & pause & exit /b 9)
if exist "%VENV%" rmdir /s /q "%VENV%"
echo  Preparando o ambiente de teste...
py -3.13 -m venv "%VENV%" || (echo  Falhou criar o ambiente Python 3.13. & pause & exit /b 9)
"%VENV%\Scripts\python.exe" -m pip install --no-index --find-links "%RAIZ%\pacotes_NAO_MEXER" --disable-pip-version-check -q argon2-cffi cryptography fido2 openpyxl defusedxml pillow
if errorlevel 1 (echo  Falhou instalar as bibliotecas. & rmdir /s /q "%VENV%" >nul 2>nul & pause & exit /b 9)
echo  Filmando...
"%VENV%\Scripts\python.exe" -u -X utf8 "%~dp0diagnostico_filmagem_quadro_a_quadro.py"
set "COD=%errorlevel%"
rmdir /s /q "%VENV%" >nul 2>nul
echo.
echo  Pronto. Avise o Claude que terminou.
pause
exit /b %COD%
