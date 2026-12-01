@rem ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
@echo off
chcp 65001 >nul
setlocal
if not defined COFRE_TEST_MINIMIZADO (
  set "COFRE_TEST_MINIMIZADO=1"
  start "" /min cmd.exe /d /c ""%~f0" %*"
  exit /b
)
rem Bateria de PENTEST (os teste_pentest_*.py desta pasta) no Windows real, com o Python do Windows.
rem Independente das outras baterias (nucleo/windows/gui): roda so o pentest, sozinho.
rem Offline: usa a pasta pacotes_NAO_MEXER, se existir, para as bibliotecas OBRIGATORIAS (as mesmas do nucleo).
rem bandit/flake8/pip-audit sao OPCIONAIS (3_teste_pentest_sast.py e 3_teste_pentest_dependencias.py pulam direto,
rem com aviso, se nao estiverem instalados) - por isso a instalacao delas aqui e so "melhor esforco", nunca
rem trava o script se nao tiver internet.
cd /d "%~dp0"
set "RAIZ=%~dp0..\.."
set "VENV=%~dp0_venv_pentest_tmp"
rem tudo fica DENTRO desta pasta (nada em %TEMP%\ ou solto no C:): o ambiente de teste fica aqui do lado e e
rem apagado sozinho no fim. So o RESULTADO vai uma pasta acima, em testes\resultados\, junto com os outros.
if not exist "%~dp0..\resultados" mkdir "%~dp0..\resultados"
set "SAIDA=%~dp0..\resultados\resultado_pentest_windows.txt"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONDONTWRITEBYTECODE=1"
echo.
echo  Bateria de PENTEST do Cofre de Senhas - aguarde (pode levar alguns minutos)...
where py >nul 2>nul || (echo  Python nao encontrado. Instale o Python 3.13 e rode de novo. & pause & exit /b 9)
if not exist "%RAIZ%\pacotes_NAO_MEXER\*.whl" (echo  Dependencias offline nao encontradas em pacotes_NAO_MEXER\. Rode primeiro 3 - BAIXAR PACOTES. & pause & exit /b 9)
if exist "%VENV%" rmdir /s /q "%VENV%"
py -3.13 -m venv "%VENV%" || (echo  Falhou criar o ambiente Python 3.13. & pause & exit /b 9)
"%VENV%\Scripts\python.exe" -m pip install --no-index --find-links "%RAIZ%\pacotes_NAO_MEXER" --disable-pip-version-check -q argon2-cffi cryptography fido2 openpyxl defusedxml pillow
if errorlevel 1 (
  echo  Falhou instalar as bibliotecas essenciais offline.
  rmdir /s /q "%VENV%" >nul 2>nul
  pause
  exit /b 9
)
set "COFRE_OFFLINE=1"
rem -u (sem buffer) + -v: mesmo truque das outras baterias, para o arquivo de resultado trazer tambem a saida
rem de quem falhar, e nao so o resumo final.
"%VENV%\Scripts\python.exe" -u -X utf8 "%~dp0rodar_pentest.py" -v > "%SAIDA%" 2>&1
set "COD=%errorlevel%"
type "%SAIDA%"
rmdir /s /q "%VENV%" >nul 2>nul
set "COFRE_OFFLINE="
echo.
if "%COD%"=="0" (echo  TUDO PASSOU.) else (echo  ATENCAO: houve falhas. Mande o arquivo de resultado acima.)
echo  Resultado salvo em: %SAIDA%
pause
exit /b %COD%
