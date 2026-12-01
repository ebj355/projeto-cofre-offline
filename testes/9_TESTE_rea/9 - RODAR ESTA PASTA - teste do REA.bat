@rem ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
@echo off
rem BATERIA 9 - REA (Reverse Engineer Anything): engenharia reversa ESTATICA do CofreSenhas.exe compilado. O exe NAO e
rem executado nem alterado; o REA so le os cabecalhos e as tabelas dele. Confere ASLR e DEP (obrigatorios), CFG, assinatura,
rem DLLs importadas e TLS.
rem
rem O REA fica guardado em pacotes_NAO_MEXER\rea (na raiz do projeto). Na primeira vez, com internet, o script pergunta se pode baixar
rem (npm install --prefix pacotes_NAO_MEXER\rea rea-agents@6.10.1). Depois disso funciona SEM internet e sem mexer no npm global.
rem
rem Resultados: testes\resultados\resultado_rea_exe.txt  e  testes\resultados\rea\*.json  (saida bruta do REA)
rem             testes\resultados\resultados completos\RESULTADO_REA_EXE_COMPLETO.txt
rem
rem Uso: 9 - RODAR ESTA PASTA - teste do REA.bat [CAMINHO\CofreSenhas.exe] [LETRA_DO_PENDRIVE] [OFFLINE]
rem      OFFLINE = nao baixa nada (so usa o REA que ja estiver em pacotes_NAO_MEXER\rea, no PATH ou no npm global).
rem Dois cliques roda so esta bateria. Chamado tambem pelo "2 - TESTAR TUDO" da raiz (bateria 9, a ultima).
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONIOENCODING=utf-8"
set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3.13"
rem Qual .exe testar: se ninguem passou (nem o "2 - TESTAR TUDO" nem um caminho como 1o argumento), o _achar_exe.bat
rem lista TODOS os CofreSenhas.exe achados (compilacao, PC, pendrive) e PERGUNTA qual; sem resposta usa o mais novo.
if /i "%~x1"==".exe" set "COFRE_EXE=%~f1"
if not defined COFRE_EXE if not defined COFRE_PULAR_EXE call "%~dp0..\7_TESTE_de_compilacao\_achar_exe.bat"
if defined COFRE_EXE echo Testando: %COFRE_EXE%
%PY% 9_rea_exe_engenharia_reversa.py %*
set "COD=%errorlevel%"
if not "%COD%"=="0" (
  echo.
  echo FALHOU: veja as linhas [FALHOU] acima e o arquivo testes\resultados\resultado_rea_exe.txt
)
if not defined COFRE_AUTO if not defined COFRE_TEST_MINIMIZADO pause
exit /b %COD%
