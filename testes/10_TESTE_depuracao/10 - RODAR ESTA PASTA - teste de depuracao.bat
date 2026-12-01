@rem ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
@echo off
rem Bateria 10 (depuracao): liga o CofreSenhas.exe compilado, tenta anexar um depurador (a blindagem deve reagir)
rem e le o programa real com o Ghidra (so leitura). Compile o exe primeiro. Nao abre cofre nem digita senha.
rem Uso: 10 - RODAR ESTA PASTA - teste de depuracao.bat [CAMINHO\CofreSenhas.exe] [OFFLINE]
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONIOENCODING=utf-8"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo ERRO: Python nao encontrado.
  pause
  exit /b 1
)
rem Qual .exe testar: se ninguem passou (nem o "2 - TESTAR TUDO" nem um caminho como 1o argumento), o _achar_exe.bat
rem lista TODOS os CofreSenhas.exe achados (compilacao, PC, pendrive) e PERGUNTA qual; sem resposta usa o mais novo.
if /i "%~x1"==".exe" set "COFRE_EXE=%~f1"
if not defined COFRE_EXE if not defined COFRE_PULAR_EXE call "%~dp0..\7_TESTE_de_compilacao\_achar_exe.bat"
if defined COFRE_EXE echo Testando: %COFRE_EXE%
rem Cada parte tambem fica gravada em testes\resultados\resultado_10_*.txt (a janela do TESTAR TUDO fecha sozinha)
set "R10=%~dp0..\resultados"
%PY% "%~dp010_teste_blindagem_dinamica.py" %* > "%R10%\resultado_10_blindagem_dinamica.txt" 2>&1
set "COD=%errorlevel%"
type "%R10%\resultado_10_blindagem_dinamica.txt"
rem Parte 2: o .exe contra variaveis de ambiente e arquivos plantados (Tcl, perfis do Tkinter, modulos Python).
%PY% "%~dp010_teste_exe_ambiente_hostil.py" %* > "%R10%\resultado_10_ambiente_hostil.txt" 2>&1
if errorlevel 1 set "COD=1"
type "%R10%\resultado_10_ambiente_hostil.txt"
rem Parte 3: DLL plantada ao lado do .exe (DLL de teste compilada com o Zig do pacotes_NAO_MEXER; numa copia temporaria ou, se o antivirus bloquear a copia, por instantes ao lado do exe instalado e apagada no fim).
%PY% "%~dp010_teste_exe_dll_plantada.py" %* > "%R10%\resultado_10_dll_plantada.txt" 2>&1
if errorlevel 1 set "COD=1"
type "%R10%\resultado_10_dll_plantada.txt"
if not defined COFRE_TEST_MINIMIZADO if not defined COFRE_AUTO pause
exit /b %COD%
