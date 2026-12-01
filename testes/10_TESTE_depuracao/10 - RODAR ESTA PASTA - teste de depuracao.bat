@rem ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
@echo off
rem Bateria 10 (depuracao): liga o CofreSenhas.exe compilado, tenta anexar um depurador (a blindagem deve reagir)
rem e le o programa real com o Ghidra (so leitura). Compile o exe primeiro. Nao abre cofre nem digita senha.
rem Uso: 10 - RODAR ESTA PASTA - teste de depuracao.bat [CAMINHO\CofreSenhas.exe] [OFFLINE]
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo ERRO: Python nao encontrado.
  pause
  exit /b 1
)
%PY% "%~dp010_teste_blindagem_dinamica.py" %*
set "COD=%errorlevel%"
if not defined COFRE_TEST_MINIMIZADO if not defined COFRE_AUTO pause
exit /b %COD%
