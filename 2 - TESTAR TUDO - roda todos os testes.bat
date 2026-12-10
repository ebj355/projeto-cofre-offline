@echo off
rem Atalho na RAIZ do projeto (fora da pasta testes\) para rodar as 10 baterias:
rem nucleo, incluindo Hypothesis quando disponivel; instalador, nativo, interface, pentest e ferramentas externas independentes do executavel compilado.
rem A pasta 7 roda sempre; compile o executavel primeiro para evitar itens PULADO. CHAMA o
rem rodar_todos_windows.bat de la (baterias 1 a 7) e, DEPOIS, a pasta 8 (testes extras: integridade ao entrar,
rem visual brutal e cobertura) - nao duplica nenhuma logica, so facilita o acesso.
rem
rem Cada pasta de teste (testes\1_TESTE_motor_do_cofre\, testes\4_TESTE_so_no_windows\, testes\2_TESTE_telas_e_botoes\, testes\3_TESTE_ataques_simulados\) ja tem o seu PROPRIO
rem .bat individual, para rodar so aquela bateria sozinha (dois cliques direto na pasta dela). Este .bat
rem aqui e so o atalho GERAL, para rodar as dez baterias de uma vez, sem precisar abrir cada uma.
rem A bateria 9 (REA) analisa o CofreSenhas.exe compilado SEM executa-lo: roda depois da 8 de proposito, porque o
rem proprio exe se recusa a abrir quando ha desmontador/depurador aberto. A bateria 10 (depuracao) liga o exe, tenta
rem anexar um depurador e le o programa real com o Ghidra; roda depois da 9. Resultados em testes\resultados\ e
rem testes\resultados\resultados completos\.
rem
rem Uso: 2 - TESTAR TUDO - roda todos os testes.bat                 (pip-audit online; nativo testa o disco do sistema)
rem      2 - TESTAR TUDO - roda todos os testes.bat H               (nativo testa tambem o pendrive H:)
rem      2 - TESTAR TUDO - roda todos os testes.bat OFFLINE         (pula consultas online do pip-audit)
rem      2 - TESTAR TUDO - roda todos os testes.bat H OFFLINE       (pendrive H: e sem consultas online)
rem      2 - TESTAR TUDO - roda todos os testes.bat POS-COMPILACAO (compatibilidade; a pasta 7 ja esta incluida)
rem      2 - TESTAR TUDO - roda todos os testes.bat H OFFLINE POS-COMPILACAO
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
call :limpar_sobras "%~dp0"
rem --- SEM PERGUNTAS: este atalho roda as 10 baterias seguidas, ate o fim, sem parar para confirmar nada.
rem     COFRE_AUTO=1 faz as duas perguntas do inicio serem puladas e o REA/Ghidra nunca esperarem resposta
rem     (se a ferramenta nao estiver em pacotes_NAO_MEXER\rea ou pacotes_NAO_MEXER\ghidra, a bateria avisa e pula; use o bat 3 antes
rem     para deixa-las prontas). Cobertura do codigo: troque o 0 por 1 na ultima linha deste bloco se quiser medir (e mais lento).
set "COFRE_AUTO=1"
if not defined COFRE_COBERTURA set "COFRE_COBERTURA=0"
rem Guarda quais CofreSenhas.exe JA estavam abertos (o seu uso normal): no fim, so os que os testes abriram sao fechados.
set "PIDS_ANTES=%TEMP%\cofre_pids_antes_%RANDOM%.txt"
powershell -NoProfile -Command "(Get-Process CofreSenhas -ErrorAction SilentlyContinue).Id -join ','" > "%PIDS_ANTES%" 2>nul
rem --- Pergunta no INICIO se a bateria 7 (CofreSenhas.exe compilado) entra no final. So pergunta quando voce abriu
rem     este atalho; se algum script automatico ja definiu COFRE_AUTO, nao pergunta (nao trava a automacao).
rem     S = procura o .exe (e pergunta o caminho se nao achar) | N = a pasta 7 registra PULADO sem rodar.
rem     A pergunta da COBERTURA (bateria 8) tambem e feita aqui, uma unica vez, e repassada ao atalho da pasta 8.
set "COFRE_PULAR_EXE="
set "EXTRAS_ARG="
if defined COFRE_AUTO goto :sem_pergunta
echo.
echo  Duas perguntas AGORA; depois disso tudo roda sozinho, sem parar para perguntar de novo.
echo.
echo  1) A bateria 7 testa o CofreSenhas.exe ja compilado: protecoes, Defender, rede e janela.
choice /c SN /n /m "  Testar tambem o CofreSenhas.exe compilado no final? (S = sim, N = nao): "
if errorlevel 2 goto :nao_exe
call "%~dp0testes\7_TESTE_de_compilacao\_achar_exe.bat"
goto :pergunta_cobertura
:nao_exe
set "COFRE_PULAR_EXE=1"
:pergunta_cobertura
echo.
echo  2) A bateria 8 pode medir a COBERTURA do codigo (lenta; so informa, nao reprova nada).
choice /c SN /n /m "  Rodar tambem a cobertura do codigo no final? (S = sim, N = nao): "
if errorlevel 2 (set "EXTRAS_ARG=SO-INTEGRIDADE") else (set "EXTRAS_ARG=COBERTURA")
:sem_pergunta
rem Modo automatico (COFRE_AUTO): nunca pergunta; cobertura so se COFRE_COBERTURA=1.
rem No modo automatico o .exe tambem precisa ser procurado (sem perguntar): antes ninguem chamava o _achar_exe.bat
rem aqui, o COFRE_EXE ficava vazio e as baterias 7, 9 e 10 eram puladas. Com COFRE_AUTO ele so procura, nao pergunta.
if not defined COFRE_PULAR_EXE call "%~dp0testes\7_TESTE_de_compilacao\_achar_exe.bat"
if not defined COFRE_PULAR_EXE if not defined COFRE_EXE echo  AVISO: CofreSenhas.exe nao encontrado; as baterias 7, 9 e 10 serao puladas. Defina COFRE_EXE com o caminho dele.
if not defined EXTRAS_ARG (
  if "%COFRE_COBERTURA%"=="1" (set "EXTRAS_ARG=COBERTURA") else (set "EXTRAS_ARG=SO-INTEGRIDADE")
)
if not exist "%~dp0testes\6_TESTE_ferramentas_dos_testes\rodar_todos_windows.bat" (
  echo ERRO: nao achei testes\6_TESTE_ferramentas_dos_testes\rodar_todos_windows.bat
  echo Este atalho precisa estar na RAIZ do projeto, do lado da pasta "testes".
  pause
  exit /b 1
)
rem --- Quadro "O QUE VAI SER TESTADO": diz com todas as letras qual cofre e quais discos entram nesta rodada.
set "LETRA_PEN="
for %%A in (%*) do call :eh_letra "%%~A"
echo.
echo  ====================== O QUE VAI SER TESTADO ======================
rem (sem parenteses em volta do caminho: um caminho com ")" quebraria o bloco)
if defined COFRE_PULAR_EXE echo  Cofre ^(.exe^): NENHUM - baterias 7, 9 e 10 puladas
if not defined COFRE_PULAR_EXE if defined COFRE_EXE echo  Cofre ^(.exe^): %COFRE_EXE%
if not defined COFRE_PULAR_EXE if not defined COFRE_EXE echo  Cofre ^(.exe^): nao encontrado - baterias 7, 9 e 10 puladas
if defined LETRA_PEN (echo  Discos: o do PC e o PENDRIVE %LETRA_PEN%: ^(bateria 4: atributos e permissoes^)) else (
  echo  Discos: so o do PC. O pendrive NAO entra nesta rodada.
  echo          Para incluir o pendrive, rode no Prompt de Comando, nesta pasta:
  echo          "2 - TESTAR TUDO - roda todos os testes.bat" H      ^(H = letra do pendrive^)
)
echo  Pendrive removido no meio da gravacao: teste SIMULADO, nao tire nenhum pendrive.
echo  Tudo roda sozinho ate o fim; nao precisa apertar nada.
echo  ===================================================================
echo.
rem O rodar_todos_windows.bat, se COFRE_TEST_MINIMIZADO nao estiver definido, ABRE OUTRA JANELA minimizada e devolve o
rem controle NA HORA: as baterias 8, 9 e 10 comecavam enquanto a 1 a 7 ainda rodavam la (dois cofres abertos ao mesmo
rem tempo, testes se atrapalhando e resumo dizendo "sem falhas" sem ter esperado nada). Definindo a variavel aqui,
rem ele roda NESTA janela e so volta quando termina. Nunca mais de um teste por vez.
set "COFRE_TEST_MINIMIZADO=1"
rem "< nul": o rodar_todos_windows.bat termina com "Pressione uma tecla"; aqui ele segue sozinho para as baterias 8 a 10.
rem Aviso de VIVO: a cada 30 s uma linha mostra qual bateria (X de 10) roda, ha quanto tempo e qual teste esta rodando.
rem Sem isto a janela ficava muda por ate 40 min (cada bateria grava a saida no arquivo de resultado).
set "COFRE_STATUS_ARQ=%TEMP%\cofre_testes_status_%RANDOM%.txt"
>"%COFRE_STATUS_ARQ%" echo Preparando os testes
start "" /b powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0testes\6_TESTE_ferramentas_dos_testes\mostrar_que_esta_vivo.ps1" -Status "%COFRE_STATUS_ARQ%"
call "%~dp0testes\6_TESTE_ferramentas_dos_testes\rodar_todos_windows.bat" %* < nul
set "COD_TESTES=%errorlevel%"
rem --- 8) testes extras (pasta 8): rodam DEPOIS das baterias 1 a 7, para nao serem apagados pela limpeza da rodada.
rem     COFRE_TEST_MINIMIZADO evita que o .bat da pasta 8 abra outra janela e devolva o controle antes de terminar.
set "EXTRAS=%~dp0testes\8_TESTE_extras_atalho_proprio\8 - RODAR ESTA PASTA - testes extras.bat"
set "COD_EXTRAS=0"
if not exist "%EXTRAS%" (
  echo.
  echo AVISO: nao achei testes\8_TESTE_extras_atalho_proprio\8 - RODAR ESTA PASTA - testes extras.bat ^(bateria 8 nao rodou^).
  goto :bateria9
)
echo.
echo ====== Bateria 8 de 10 - testes extras: integridade ao entrar, visual brutal (pasta 8) ======
echo  Rodando... a cada 30 s aparece uma linha [VIVO] mostrando que os testes continuam.
>"%COFRE_STATUS_ARQ%" echo Bateria 8 de 10 - testes extras: integridade ao entrar, visual brutal (pasta 8)
set "COFRE_TEST_MINIMIZADO=1"
rem COFRE_TEST_SEM_PAUSA e "< nul": a pasta 8 nao para no fim esperando ENTER (tudo roda de uma vez so).
set "COFRE_TEST_SEM_PAUSA=1"
call "%EXTRAS%" %EXTRAS_ARG% < nul
set "COD_EXTRAS=%errorlevel%"
:bateria9
rem --- 9) REA: engenharia reversa ESTATICA do CofreSenhas.exe compilado (nao executa o exe). Roda depois da 8: o exe se
rem     recusa a abrir com desmontador aberto, entao nada que o REA abrir pode atrapalhar as baterias anteriores.
rem     Se o REA nao estiver em pacotes_NAO_MEXER\rea, o proprio script pergunta se baixa (COFRE_AUTO: so avisa e pula).
rem     A resposta N da pergunta 1 (COFRE_PULAR_EXE) tambem faz o REA pular. Com OFFLINE nada e baixado.
set "COFRE_TEST_MINIMIZADO=1"
set "REA_BAT=%~dp0testes\9_TESTE_rea\9 - RODAR ESTA PASTA - teste do REA.bat"
set "COD_REA=0"
if not exist "%REA_BAT%" (
  echo.
  echo AVISO: nao achei testes\9_TESTE_rea\9 - RODAR ESTA PASTA - teste do REA.bat ^(bateria 9 nao rodou^).
  goto :bateria10
)
echo.
echo ====== Bateria 9 de 10 - REA: engenharia reversa do .exe, sem abrir (pasta 9) ======
echo  Rodando... a cada 30 s aparece uma linha [VIVO] mostrando que os testes continuam.
>"%COFRE_STATUS_ARQ%" echo Bateria 9 de 10 - REA: engenharia reversa do .exe, sem abrir (pasta 9)
call "%REA_BAT%" %* < nul
set "COD_REA=%errorlevel%"
:bateria10
rem --- 10) Depuracao: liga o exe, tenta anexar um depurador (a blindagem deve reagir) e le o programa real com o Ghidra.
rem     So leitura; nao abre cofre nem digita senha. Roda depois da 9. Se o Ghidra nao estiver em pacotes_NAO_MEXER\ghidra, o
rem     proprio script pergunta se baixa (COFRE_AUTO: so avisa e pula). OFFLINE: nada e baixado.
set "COFRE_TEST_MINIMIZADO=1"
set "DEP_BAT=%~dp0testes\10_TESTE_depuracao\10 - RODAR ESTA PASTA - teste de depuracao.bat"
set "COD_DEP=0"
if not exist "%DEP_BAT%" (
  echo.
  echo AVISO: nao achei testes\10_TESTE_depuracao\10 - RODAR ESTA PASTA - teste de depuracao.bat ^(bateria 10 nao rodou^).
  goto :resumo
)
echo.
echo ====== Bateria 10 de 10 - depuracao: blindagem anti-depurador e Ghidra (pasta 10) ======
echo  Rodando... a cada 30 s aparece uma linha [VIVO] mostrando que os testes continuam.
>"%COFRE_STATUS_ARQ%" echo Bateria 10 de 10 - depuracao: blindagem anti-depurador e Ghidra (pasta 10)
call "%DEP_BAT%" %* < nul
set "COD_DEP=%errorlevel%"
:resumo
rem Fecha o que os testes deixaram aberto (so os CofreSenhas.exe que NAO estavam abertos antes) e apaga as sobras.
rem Fecha so os cofres abertos pelos testes pedindo apenas o direito de ENCERRAR (a blindagem do cofre recusa o
rem Stop-Process/taskkill, que pedem mais direitos; antes as janelas ficavam esquecidas). O PowerShell abaixo fica de reserva.
set "PIDS_ANT="
for /f "usebackq delims=" %%P in ("%PIDS_ANTES%") do set "PIDS_ANT=%%P"
py -3 "%~dp0testes\6_TESTE_ferramentas_dos_testes\encerrar_cofres_dos_testes.py" --menos "%PIDS_ANT%" 2>nul || python "%~dp0testes\6_TESTE_ferramentas_dos_testes\encerrar_cofres_dos_testes.py" --menos "%PIDS_ANT%" 2>nul
powershell -NoProfile -Command "$a=@((Get-Content -LiteralPath '%PIDS_ANTES%' -ErrorAction SilentlyContinue) -split ',' | Where-Object {$_}); Get-Process CofreSenhas -ErrorAction SilentlyContinue | Where-Object { $a -notcontains [string]$_.Id } | Stop-Process -Force -ErrorAction SilentlyContinue" >nul 2>nul
del /q "%PIDS_ANTES%" >nul 2>nul
call :limpar_sobras "%~dp0"
echo.
if not "%COD_TESTES%"=="0" (echo Baterias 1 a 7 terminaram com codigo %COD_TESTES%.) else (echo Baterias 1 a 7: sem falhas.)
if not "%COD_EXTRAS%"=="0" (echo Bateria 8 terminou com codigo %COD_EXTRAS%.) else (echo Bateria 8: sem falhas.)
if not "%COD_REA%"=="0" (echo Bateria 9 ^(REA^) terminou com codigo %COD_REA%.) else (echo Bateria 9 ^(REA^): sem falhas.)
if not "%COD_DEP%"=="0" (echo Bateria 10 ^(depuracao^) terminou com codigo %COD_DEP%.) else (echo Bateria 10 ^(depuracao^): sem falhas.)
if defined COFRE_EXE if not defined COFRE_PULAR_EXE echo Cofre testado: %COFRE_EXE%
if defined LETRA_PEN (echo Discos testados: PC e pendrive %LETRA_PEN%:) else (echo Discos testados: so o do PC ^(pendrive nao entrou^))
del /q "%COFRE_STATUS_ARQ%" "%COFRE_STATUS_ARQ%.teste" >nul 2>nul
echo Resultados: testes\resultados\   e   testes\resultados\resultados completos\
if not "%COD_TESTES%"=="0" exit /b %COD_TESTES%
if not "%COD_EXTRAS%"=="0" exit /b %COD_EXTRAS%
if not "%COD_REA%"=="0" exit /b %COD_REA%
exit /b %COD_DEP%

:eh_letra
rem Um argumento de UMA letra so (ex.: H ou H:) e a letra do pendrive; OFFLINE e POS-COMPILACAO nao contam.
set "_ARG=%~1"
if not defined _ARG exit /b 0
if "%_ARG:~1%"=="" set "LETRA_PEN=%_ARG%"
if "%_ARG:~1%"==":" set "LETRA_PEN=%_ARG:~0,1%"
exit /b 0

:limpar_sobras
rem Apaga as sobras que o Python e as ferramentas deixam na pasta do projeto (em qualquer nivel): __pycache__,
rem .pytest_cache, .mypy_cache, .ruff_cache e TODAS as pastas temporarias dos testes (%TEMP% e testes\_tmp_*).
rem Roda no INICIO (limpa o que uma rodada interrompida deixou) e no FIM.
rem Uso: call :limpar_sobras "RAIZ\DO\PROJETO\"
for /d /r "%~1" %%D in (__pycache__ .pytest_cache .mypy_cache .ruff_cache) do @if exist "%%D" rd /s /q "%%D" >nul 2>nul
rem Pastas temporarias dos testes: em %TEMP% (prefixos lidos dos proprios testes) e _tmp_* dentro de testes\.
py -3 "%~1testes\6_TESTE_ferramentas_dos_testes\limpar_artefatos_testes.py" 0 >nul 2>nul || python "%~1testes\6_TESTE_ferramentas_dos_testes\limpar_artefatos_testes.py" 0 >nul 2>nul
rem reserva, se o Python nao rodar:
for /d /r "%~1testes" %%D in (_tmp_conferencia_*) do @if exist "%%D" (attrib -r -h -s "%%D\*" /s /d >nul 2>nul & rd /s /q "%%D" >nul 2>nul)
exit /b 0
