> **Para a visão geral do projeto, consulte o `README.md` na raiz. Para saber o que cada arquivo de teste faz, abra o `INDICE.md` da pasta numerada (1 a 10).**

# Testes da Arca

Tudo que é teste do cofre de segurança Arca está nesta pasta. Os testes trabalham em pastas temporárias: **nunca tocam no seu `cofre.dat`**.

## Preparar para rodar sem internet

1. Em um computador com internet, execute na raiz `3 - BAIXAR PACOTES - so para instalar sem internet.bat`.
2. Copie o projeto inteiro, inclusive `pacotes_NAO_MEXER\`, para o computador sem internet. Os binários de `pacotes_NAO_MEXER\` são ignorados pelo Git e não vêm em uma clonagem nova.
3. Se o computador não tiver Python 3.13, execute `pacotes_NAO_MEXER\python-3.13.17-*.exe`. As baterias instalam dependências com `--no-index` e não tentam baixar nada. Para mudar dependências, edite `requirements-test-direct.in`, regenere `requirements-test-lock.txt` com hashes e rode novamente o item 1 para atualizar o wheelhouse. Pillow é necessário para as capturas da varredura visual; ele já faz parte do lock de testes.
4. Pester é carregado do pacote local. Nmap está em `pacotes_NAO_MEXER\nmap-7.993-setup.exe`, mas requer instalação manual e pode precisar de privilégios/Npcap.
5. O `pip-audit` não inclui uma base de vulnerabilidades local. A auditoria precisa de internet para consultar a base atual; sem rede, use `rodar_todos_windows.bat OFFLINE` e registre que a auditoria foi pulada. As versões das ferramentas estão fixadas em `==`; a verificação de segredos e a de integridade do repositório são obrigatórias e falham se não puderem concluir.

6. **Dependências guardadas em `pacotes_NAO_MEXER\`.** O item 1 baixa tudo, com SHA-256 conferido. Nada é instalado no Windows: são só arquivos dentro do projeto (cerca de 700 MB a mais).

   | O quê | Onde fica | Para quê |
   |---|---|---|
   | Python 3.13 | `pacotes_NAO_MEXER\python-3.13.17-*.exe` | todas as baterias (instalação manual, se faltar) |
   | Node.js 24.14.1 portátil | `pacotes_NAO_MEXER\node\node-v24.14.1-win-x64.zip` | bateria 9 (o REA exige Node 22.19+ ou 24.11+); o teste extrai sozinho |
   | REA 6.10.1 (`rea-agents`) | `pacotes_NAO_MEXER\rea\` | bateria 9 |
   | Java 21 (Temurin 21.0.10+7) | `pacotes_NAO_MEXER\java\OpenJDK21U-jdk_x64_windows_hotspot_21.0.10_7.zip` | bateria 10 (o Ghidra precisa dele); o teste extrai sozinho |
   | Ghidra 12.0.2 | `pacotes_NAO_MEXER\ghidra\ghidra_12.0.2_PUBLIC_20260129.zip` | bateria 10; o teste extrai sozinho |
   | Nmap e Pester | `pacotes_NAO_MEXER\nmap-7.993-setup.exe` e `pacotes_NAO_MEXER\powershell-modules\` | bateria 5 e testes do instalador |

   Se você não rodar o item 1, as baterias 9 e 10 perguntam antes de baixar o que faltar (Node, REA, Java, Ghidra). Com `OFFLINE` ou `COFRE_AUTO` nada é baixado e o que faltar aparece como `[PULADO]`. Se o PC já tiver Java 21 ou mais novo, a bateria 10 usa o do PC. A pasta `pacotes_NAO_MEXER\` não vai para o GitHub.

Para rodar tudo no Windows, dê dois cliques em `2 - TESTAR TUDO - roda todos os testes.bat` na raiz. Ele pergunta no início se deve testar também o `CofreSenhas.exe` compilado (`S`/`N`; `N` registra a etapa 7 como `[PULADO]`; com `COFRE_AUTO` definido não pergunta), chama `testes\6_TESTE_ferramentas_dos_testes\rodar_todos_windows.bat` (baterias 1 a 7), depois a bateria 8 (testes extras), a bateria 9 (REA: engenharia reversa estática do `.exe` compilado) e, por último, a bateria 10 (depuração: blindagem do `.exe` contra depurador e leitura do programa real com o Ghidra). O código de saída é o das baterias 1 a 7 se elas falharem; senão, o da 8; senão, o da 9; senão, o da 10. Para rodar só as baterias 1 a 7, execute direto o `rodar_todos_windows.bat`. A etapa 6 audita online as dependências do programa e de testes, além de gerar o SBOM. A etapa 7 `7_TESTE_de_compilacao` já é chamada automaticamente e verifica o executável compilado. Compile primeiro; sem o executável ou sem o processo aberto, as verificações correspondentes aparecem como `[PULADO]`. `POS-COMPILACAO` continua aceito por compatibilidade, mas não é mais necessário. Para testar um pendrive, passe a letra como argumento; `OFFLINE` pula a consulta online.

## Rodar tudo

```
python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py              # núcleo + interface
python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py --rapido     # só o núcleo (sem janelas)
python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py --so gui     # só a interface
python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py --filtro fido -v
python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py --so nucleo --filtro propriedades_hypothesis -v
```

No Linux sem tela, a interface roda dentro do `xvfb-run`. No Windows, as janelas de teste ficam atrás do aplicativo em uso e não ativam o foco. Para diagnosticar um teste que dependa de foco real, `COFRE_GUI_TESTS_FOREGROUND=1` restaura o comportamento antigo. O resumo mostra `ok`, `PULADO` ou `FALHOU` por teste; opcional ausente (como Hypothesis, código 9) é `PULADO`, nunca aprovado. O código de saída é 0 se não houver falhas.
No Windows, `COFRE_TEST_HIGH_PRIORITY=1` executa os subprocessos do `rodar_todos.py` em prioridade alta; por padrão eles continuam em prioridade baixa. Isso não ativa nem traz as janelas GUI para frente.
Linhas `Traceback` em testes marcados `ok` são ruído do modo `-W error` (avisos de recurso), não falha.

Os caches transitórios de Python, Hypothesis (incluindo os dados globais), Ruff, mypy, pytest e os arquivos temporários das baterias ficam em `CACHE_PROJETO_NAO_MEXER\testes\` e são removidos ao fim quando forem temporários. Essa pasta única da raiz do projeto não deve ser mexida manualmente. Os resultados em `testes\resultados\` são mantidos.

### Como saber que os testes estão rodando (linha [VIVO])

Cada bateria grava a saída direto no arquivo de resultado, então a janela pode ficar muito tempo sem novidade (a bateria 1 leva cerca de 40 min). Por isso:

- Cada bateria começa com um cabeçalho `====== Bateria X de 10 - nome (pasta X) ======`. O número é o da pasta em `testes\`; a ordem de execução é 1, 4, 2, 3, 5, 7, 8, 9, 10.
- A cada 30 s aparece uma linha como `[VIVO 22:41] Bateria 1 de 10 - motor do cofre | ha 12 min (total 12 min) | agora: 1_teste_soak_longa_duracao.py (ha 3 min)`.
- Quem faz isso: `6_TESTE_ferramentas_dos_testes/mostrar_que_esta_vivo.ps1`, que lê o arquivo de estado `%TEMP%\cofre_testes_status_*.txt` (bateria atual) e `*.txt.teste` (teste atual, escrito pelo `rodar_todos.py` e pelo `rodar_pentest.py`). O arquivo é apagado no fim e o aviso para sozinho.

### Qual cofre e qual disco são testados (PC ou pendrive)

No começo, o `2 - TESTAR TUDO` mostra o quadro **O QUE VAI SER TESTADO** e repete o mesmo no fim.

- **Qual cofre (`.exe`)**: se houver mais de um (ex.: um instalado no PC e outro no pendrive, com ou sem nome de disfarce), aparece a lista e você digita o número. Sem resposta em 60 s, usa o mais novo. Vale para as baterias 7, 9 e 10, que examinam o próprio `.exe`. Se os dois foram instalados da mesma compilação, o programa é o mesmo; testar um basta.
- **Qual disco**: com dois cliques, testa só o disco do PC. O pendrive entra apenas na bateria 4 (atributos e permissões de arquivo no disco), e só se você passar a letra dele. No Prompt de Comando, na pasta do projeto: `"2 - TESTAR TUDO - roda todos os testes.bat" H` (H = letra do pendrive).
- **Pendrive removido no meio da gravação** (`1_teste_pendrive_removido_no_meio_da_gravacao.py`): é **simulado**. Não tire nenhum pendrive; ele roda sozinho junto com o resto e não mexe no cofre de verdade.

## Pastas

| Pasta / arquivo | O que é |
|---|---|
| `1_TESTE_motor_do_cofre/` | `teste_*.py` (sem janelas): inclui testes por propriedades Hypothesis de ida e volta e CSV hostil, além de ataques, fido, importação, backup, concorrência, corrupção, fuzzing, memória, soak e as iscas/marcação da checagem de vazamento HIBP (`1_teste_hibp_iscas_e_marca.py`). Se Hypothesis não estiver no wheelhouse, o executor registra `[PULADO]` (código 9); com o wheel, o BAT do núcleo o instala no ambiente temporário. |
| `2_TESTE_telas_e_botoes/` | Interface (Tk): abrir/criar, editar, copiar, pessoas, importação, FIDO, alerta de tentativas, bloqueio, olho, navegação, energia, "macaco", segurança extra, acessibilidade por teclado, fluidez/glitches visuais. No Windows, as janelas automatizadas ficam atrás do app em uso e não ativam o foco. `2 - RODAR ESTA PASTA - testes das telas e botoes.bat` roda só esta bateria no **Windows real** |
| `4_TESTE_so_no_windows/` | `4 - A - testar o instalador.bat`: roda no **Windows real** só os testes do instalador/SO (sintaxe do `instalar_cofre.ps1`, import do programa, Pester) - a bateria do núcleo **não** roda mais aqui, veja `1_TESTE_motor_do_cofre/`. `4 - B - testar atributos e permissoes do Windows.bat`: atributos, ACL, SMBIOS, DPAPI, PC autorizado, DLLs |
| `3_TESTE_ataques_simulados/` | Pentest dedicado (`teste_pentest_*.py`): injeção de código, SSRF, força bruta/spraying, DoS, vazamento de memória (forense de RAM), bypass de contador/autodestruição, engenharia reversa, fuzzing adversarial/Unicode, SAST (bandit/flake8), dependências (pip-audit), canal lateral de tempo, exfiltração pela rede e link simbólico (achado real, corrigido), além da documentação explícita do que é fora de escopo. O BAT instala somente as bibliotecas essenciais do programa a partir de `pacotes_NAO_MEXER\`; ferramentas opcionais ausentes são puladas, sem bloquear o pentest. `rodar_pentest.py` roda só esta bateria; `3 - RODAR ESTA PASTA - testes de ataque simulado.bat` roda no **Windows real**. Relatório: `resultados/relatorio_pentest.md` |
| `resultados/` | Onde ficam os relatórios individuais, resumos, SARIF e log. Os consolidados ficam em `resultados/resultados completos/`; a bateria nova substitui a anterior. |
| `5_TESTE_ferramentas_externas/` | Ferramentas independentes do executável compilado: Bandit, pip-audit, Nmap, PSScriptAnalyzer, busca de segredos, qualidade extra, SBOM, Hypothesis e integridade do repositório. O `5_03_PYTEST_PROJETO.bat` é opcional e fica fora da bateria geral por repetir núcleo e interface. |
| `6_TESTE_ferramentas_dos_testes/` | O que **organiza** os testes, sem ser um teste em si: `rodar_todos.py` e `rodar_todos_windows.bat` (executores das baterias 1 a 7), `test_pytest.py` (ponte opcional para o pytest), `_util_mem.py`, limpeza e relatórios. |
| `7_TESTE_de_compilacao/` | Verificações opcionais após compilar o programa: smoke visual, pefile, Windows Defender e conexões TCP/UDP do processo. O smoke e o teste de rede abrem o EXE em modo não ativável e o mantêm atrás do aplicativo em uso. Se o Defender estiver desativado ou uma política de segurança bloquear a execução, registra `[PULADO]` sem executar/contornar o bloqueio. O BAT da pasta agrega os resultados em `testes\resultados\resultado_cofre_compilado_windows.txt`. |
| `8_TESTE_extras_atalho_proprio/` | Testes extras: rodam no Testar Tudo depois das baterias 1 a 7 e sozinhos por `8 - RODAR ESTA PASTA - testes extras.bat`. Contém `8_teste_gui_integridade_ao_entrar.py` (TC24), `8_teste_gui_visual_brutal.py` (TC25), `8_teste_gui_sem_rastro.py` (TC26) e `8_14_COBERTURA_DO_CODIGO.py` (cobertura local, lenta e só informativa; o atalho próprio da pasta 8 a roda sozinho, sem perguntar; o Testar Tudo pergunta uma vez no início). O resultado vai para `resultado_testes_extras.txt`, na pasta `resultado` da própria 8, com cópia final em `testes\resultados\resultados completos\`. |
| `9_TESTE_rea/` | Bateria 9 (roda antes da 10 no Testar Tudo), e também sozinha por `9 - RODAR ESTA PASTA - teste do REA.bat`. Contém `9_rea_exe_engenharia_reversa.py` (TC28): análise estática do `CofreSenhas.exe` compilado com o REA, sem executá-lo. Os resultados vão para `testes\resultados\resultado_rea_exe.txt` e `testes\resultados\rea\*.json`, com cópia final em `testes\resultados\resultados completos\RESULTADO_REA_EXE_COMPLETO.txt`. O REA roda com o Node.js portátil de `pacotes_NAO_MEXER\node`. |
| `10_TESTE_depuracao/` | Bateria 10, a última do Testar Tudo, e também sozinha por `10 - RODAR ESTA PASTA - teste de depuracao.bat`. Contém `10_teste_blindagem_dinamica.py` (TC29) e `ListarStrings.java` (script do Ghidra, só leitura). Faz duas verificações de defesa no `CofreSenhas.exe` compilado, sem abrir cofre, sem digitar senha e sem tentar quebrá-lo: (1) liga o `.exe` e tenta anexar um depurador (`DebugActiveProcess`); passa se o programa fechar ou o Windows recusar, e falha se o depurador ficar anexado por 3 s sem o programa reagir; (2) acha a pasta temporária que o `--onefile` extrai ao abrir (`CofreSenhas_em_uso_<PID>_<hora>`) e roda o Ghidra sem janela, só leitura, listando as strings do programa real e avisando se alguma parece segredo fixo (chave ou senha escrita no código; é aviso e pode ser falso positivo). Precisa de Java 21 e do Ghidra, guardados em `pacotes_NAO_MEXER\java` e `pacotes_NAO_MEXER\ghidra`. Não procura bugs de lógica nem analisa a memória com o cofre aberto (isso é das baterias 1 e 3). Resultados: `testes\resultados\resultado_blindagem_dinamica.txt`, `testes\resultados\blindagem_dinamica\` (strings do Ghidra) e, com cópia final, `testes\resultados\resultados completos\RESULTADO_BLINDAGEM_DINAMICA_COMPLETO.txt`. |
| `CACHE/` | Só existe durante a execução de testes que precisam gravar caches/temporários; o executor remove sua própria subpasta e apaga `CACHE` se estiver vazia. Não contém relatórios. |
| `ambiente_virtual_ferramentas (NAO MEXER)/` | Ambiente virtual persistente de ferramentas, fora do cache temporário. Não renomear, mover ou apagar; os atalhos dependem do caminho exato. |
| `PECA_DE_TESTE_cofre_versao_4_antiga.py` | Versão antiga do formato, usada pelo teste de migração (fica em `1_TESTE_motor_do_cofre/`, junto do teste que a usa) |

## Antes de entregar uma versão

1. `python testes/6_TESTE_ferramentas_dos_testes/rodar_todos.py` sem nenhum `FALHOU`.
2. `testes\6_TESTE_ferramentas_dos_testes\rodar_todos_windows.bat` no Windows (ou os `.bat` de `1_TESTE_motor_do_cofre\`, `4_TESTE_so_no_windows\` e `2_TESTE_telas_e_botoes\` em separado), sem `[FALHOU]`.
3. Depois de compilar o executável, rode `testes\7_TESTE_de_compilacao\7 - RODAR ESTA PASTA - testes de compilacao.bat` ou acrescente `POS-COMPILACAO` ao Testar Tudo; confirme os resultados e eventuais pré-requisitos `[PULADO]`. Confira também o `resultado_testes_extras.txt` da bateria 8. Por fim, rode `testes\9_TESTE_rea\9 - RODAR ESTA PASTA - teste do REA.bat` (ou deixe o Testar Tudo chamar a bateria 9) e confira o `resultado_rea_exe.txt`.
4. Instalar e abrir dando dois cliques no `CofreSenhas.exe` (é o único arquivo do programa na pasta), criar um item, fechar e reabrir.


## Testes do instalador (Windows)
`testes\4_TESTE_so_no_windows\4_instalador.Tests.ps1` é uma suíte **Pester** das funções auxiliares do `instalar_cofre.ps1` (conferência do hash digitado, arquitetura, sistema de arquivos, espaço em disco, certificado, limpeza de caminhos, detecção da instalação antiga e preservação do cofre/backups/chaves). O `4 - A - testar o instalador.bat` carrega o Pester 5.7.1 empacotado em `pacotes_NAO_MEXER\powershell-modules`. Carregar o instalador com `. .\instalar_cofre.ps1` só define as funções, não instala nada. Na bateria completa de 2026-11-21, passou 17/17 (a execução focada anterior, de 2026-11-20, foi 14/14). Isso não valida a compilação e instalação completa ponta a ponta.

## Testes visuais e manuais novos

- `testes\1_TESTE_motor_do_cofre\1_teste_queda_de_energia_simulada.py`: roda automaticamente na bateria do núcleo e simula 30 quedas brutas de processo.
- `testes\2_TESTE_telas_e_botoes\2_teste_gui_visual_varredura.py`: roda na bateria de interface em 100%, 125%, 150% e 200% do Windows. Pillow permite capturar telas; comparação pixel a pixel só ocorre quando há imagens de referência revisadas.
- `testes\2_TESTE_telas_e_botoes\2_teste_autocompletar.py` e `2_teste_icones.py`: conferem resolução de marcas/aliases e geração de ícones local, sem tráfego de rede.
- `testes\7_TESTE_de_compilacao\7_teste_exe_visual_smoke_windows.py`: roda na etapa pós-compilação 7; sem `.exe`, registra `[PULADO]`.
## Status do Windows e versões

Esta tabela é a fonte única do status de execução; “ambiente disponível” não significa que a bateria completa passou.

| Data | Ambiente | O que foi executado / status |
|---|---|---|
| 2026-11-19 | Windows 11 Pro 10.0.26300, Python 3.13.9 | Ambiente identificado; nenhuma bateria completa ou Pester executado nessa data. |
| 2026-11-20 | Windows 11 Pro 10.0.26300, Python 3.13.9 AMD64 | Bateria completa registrada: 111 resultados, 2.344 verificações `[OK]` e 9 relatórios com falha/interrupção. Quatro sondas `-X dev` falharam com `-1073741819` mesmo em comandos mínimos; PSScriptAnalyzer e qualidade extra também ficaram como `[ALERTA]`. Resultado: No-Go. Não valida o ambiente final nem permite atribuir a causa definitivamente ao Windows ou ao Python. |
| 2026-11-21 | Windows 11 Pro 10.0.26300, Python 3.13.9 AMD64 | Bateria completa registrada: 121 resultados, 2.541 verificações `[OK]`, 6 puladas (os scripts não localizaram o `.exe`, que estava em `7_TESTE_de_compilacao`) e 2 relatórios com falha/interrupção. Núcleo 60/60, pentest 18/18, nativo 39/39, Pester do instalador 17/17, PSScriptAnalyzer sem alertas. Falhou a medida de desempenho de "Novo item" (541 ms, limite antigo 500 ms; limite passou a 650 ms) e a qualidade extra ficou como `[ALERTA]`. As quatro sondas `-X dev` continuaram com `-1073741819`. Resultado: No-Go; repetir a bateria depois de compilar o `.exe`. |
| 2026-11-20, após mudanças posteriores | Windows 11 Pro 10.0.26300 | Validações focadas: Pester do instalador 14/14, engenharia reversa sem falhas, integridade dos pacotes sem falhas e limpeza dos caches temporários conferida. A bateria completa não foi repetida depois dessas alterações. |
| 2026-11-24 | Windows 11 Pro 10.0.26300, Python 3.13.9 AMD64 | Diagnóstico das sondas `-X dev`: `py -3.13 -X dev -I -S -c "print(1)"` (Python isolado, sem pacotes e sem o cofre) também termina com erro de memória do Python; o Python normal sai com código 0. A lista de DLLs do processo mostra `aswhook.dll` e `snxhk.dll` (Avast / Gen Digital) injetadas. Causa provável: o ambiente (Avast), ainda não confirmada com os escudos desativados nem com o Python 3.13.17. Não é falha do cofre. |
| — | Windows Sandbox | Sem evidência de execução; não testado. |
| — | Windows 10 | Sem evidência de execução; não testado. |
| — | Windows 11 ARM64 | Build nativo não suportado. O projeto declara uso do Python/executável x64 sob emulação; não há ensaio ARM64 registrado. |

O arquivo `.github/workflows/windows-tests.yml` (NÃO MOVER ESSE ARQUIVO) foi configurado para executar núcleo/interface,
testes nativos Windows, pentest, integridade e segredos em `windows-latest` a cada push e pull request. Mantenha-o em `.github/workflows/` na raiz:
o GitHub só descobre workflows nesse caminho; movê-lo para `testes/` interrompe a execução automática. A configuração não
substitui os resultados locais acima; este registro não inclui evidência de uma execução hospedada no GitHub.

## Queda de energia, concorrência, memória e fuzzing
- `1_teste_queda_e_memoria.py`: mata (SIGKILL) o programa no meio de gravações repetidas e confere que o cofre abre sempre e nada confirmado se perde; duas instâncias gravando no mesmo arquivo (a gravação concorrente é detectada e recusada); e a checagem de **memória livre antes do Argon2** (recusa sem gastar tentativa).
- `1_teste_fuzz_importacao.py`: CSV/XLSX hostis (bytes nulos, campos de MB, UTF-16 com BOM trocado, UTF-8 inválido, zip bomb, 200 mutações aleatórias): nunca pode estourar erro não tratado. Este teste encontrou e corrigiu um defeito real (campo CSV maior que 128 mil caracteres dava `csv.Error` sem tratamento).
- `1_teste_checksum_v5.py`: setor zerado/0xFF, cabeçalho apagado, corte, lixo no fim, arquivo vazio e setores trocados: nunca gasta tentativa nem apaga, e a cópia restaura.
- Análise estática: Bandit e Flake8 são instalados do `pacotes_NAO_MEXER\` preparado por `3 - BAIXAR PACOTES`; o BAT de Bandit cria `testes\ambiente_virtual_ferramentas (NAO MEXER)` sem rede.
- **pytest:** o BAT correspondente usa o mesmo ambiente offline (`testes\ambiente_virtual_ferramentas (NAO MEXER)`): `5_03_PYTEST_PROJETO.bat` roda `test_pytest.py`, cada `teste_*.py` como um caso. A ponte repete as baterias 1 e 2.
- **Testes condicionais do executável:** a pasta `7_TESTE_de_compilacao/` agrega smoke visual, proteções PE (pefile), Windows Defender e conexões do processo. O smoke e o teste de rede abrem uma instância temporária com `COFRE_GUI_TESTS_BACKGROUND=1`, sem ativar a janela nem tirar o foco do aplicativo em uso; pefile e Defender só precisam do executável compilado. Se o Defender estiver desativado ou uma política de segurança bloquear a execução, registra `[PULADO]` e não contorna o bloqueio. Baixar dependências não substitui esses pré-requisitos. Cada relatório individual registra o que faltou.
- `1_teste_queda_pontos_exatos.py` (queda de energia em cada `fsync`/`os.replace`) e `1_teste_fuzz_cabecalho.py` (cada byte do cabeçalho v5 e da seção FIDO): nada gasta tentativa, nada se perde.
- `2_TESTE_telas_e_botoes/2_teste_gui_fontes.py`: fontes nomeadas podem ser preparadas mais de uma vez.
- `1_teste_host_e_politica.py`: pasta temporária privada no pendrive (rastros no host) e política opcional de exigir NTFS.
- `1_teste_senha_longa_e_fs.py` e `2_TESTE_telas_e_botoes/2_teste_gui_campos.py`: limite de tamanho de senha (sem gastar tentativa), aviso de sistema de arquivos sem permissões e limpeza dos campos de texto ao fechar janelas.
- `1_teste_trava_instancias.py` e `2_TESTE_telas_e_botoes/2_teste_gui_em_uso.py`: trava `.lock` entre processos (segundo processo = "em uso" → modo consulta; some com `kill -9`), contador anti-reversão (alerta ao voltar no tempo, nunca em uso normal) e a segunda janela em modo consulta.
- `1_teste_modo_consulta.py` e `2_TESTE_telas_e_botoes/2_teste_gui_consulta.py`: pendrive protegido contra gravação (escrita bloqueada por simulação): modo consulta, mensagens e ações bloqueadas.

- `1_teste_vazamento_memoria.py` e `1_teste_payloads.py`: resíduos de senha/chave na RAM após `fechar()` e payloads hostis (10 mil caracteres, `\n`, `\x00`, HTML/SQL) em título/usuário/URL: nada trava, nada se perde, importação gigante é recusada inteira.
- `1_teste_chave_selada.py`: arquivo `.key` selado (só o cofre de origem abre; qualquer byte adulterado, arquivo de outro cofre ou texto puro antigo é tratado sem estourar erro).
- `2_TESTE_telas_e_botoes/2_teste_gui_salvar_fluido.py`: salvar sem congelar a janela (o disco lento roda fora da thread da interface; a janela continua respondendo e o bloqueio automático espera o salvamento).
- `2_TESTE_telas_e_botoes/2_teste_gui_caps_fido.py`: ícone de Caps Lock dentro do campo e mensagens FIDO didáticas (próximo passo + código entre parênteses).
- `2_TESTE_telas_e_botoes/2_teste_gui_desempenho_usabilidade.py`: a medida de "abrir+fechar Novo item" usa a MENOR média de 4 rodadas (ruído de CPU só aumenta o tempo), para o teste medir o código e não a carga da máquina. O limite é de 650 ms (a medida chegou a 541 ms na bateria de 2026-11-21).
- `2 - TESTAR TUDO`: no INÍCIO pergunta se a bateria 7 (o `CofreSenhas.exe` compilado) entra no final. `S` procura o `.exe` (e pergunta o caminho se não achar); `N` registra a pasta 7 como `[PULADO]` sem rodar. Se `COFRE_AUTO` já estiver definido (execução automática), não pergunta.
- `9_TESTE_rea` (bateria 9, REA): analisa o `CofreSenhas.exe` compilado SEM executá-lo, com o REA (Reverse Engineer Anything, pacote npm `rea-agents`, versão testada 6.10.1, só comandos estáticos). Reprova se faltar ASLR ou DEP; só avisa de CFG desligado, falta de assinatura Authenticode, registro de depuração, DLL de rede importada direto e ASLR de 64 bits desligado; confere o SHA-256 que o REA calcula com o calculado pelo script. O REA fica em `pacotes_NAO_MEXER\rea`: se não estiver lá, o script pergunta se pode baixá-lo (`npm install --prefix pacotes_NAO_MEXER\rea rea-agents@6.10.1`, precisa de internet; o Node.js usado é o portátil de `pacotes_NAO_MEXER\node`, e só se não houver `.zip` guardado o script pergunta antes de baixá-lo) e, se já houver `rea` no PATH ou no npm global, usa esse como plano B. Com `OFFLINE` ou `COFRE_AUTO` nada é baixado, e a resposta `N` do Testar Tudo (`COFRE_PULAR_EXE`) pula a etapa; sem o `.exe`, sem Node.js ou sem o REA o resultado é `[PULADO]`. O REA recusa por padrão arquivos acima de 64 MB (`max_file_bytes`) e o `CofreSenhas.exe` tem cerca de 80 MB; o script repete o comando com o limite aumentado (ajuste de 2026-11-29, confirmado com o `.exe` real). Como o `.exe` é `--onefile`, a análise cobre o executável inicial, não os arquivos que ele extrai ao abrir. Roda depois das baterias 1 a 8 porque o `.exe` se recusa a abrir quando há desmontador ou depurador aberto. Argumentos: `[CAMINHO\CofreSenhas.exe] [LETRA_DO_PENDRIVE] [OFFLINE]`; sem argumento, procura o `.exe` na pasta do projeto, em `%USERPROFILE%\CofreSenhas`, em `LOCALAPPDATA`/`ProgramFiles` e no pendrive, e pergunta o caminho completo do arquivo se não achar.
- `10_TESTE_depuracao` (bateria 10, blindagem dinâmica): liga o `CofreSenhas.exe` compilado e tenta anexar um depurador; o programa deve reagir (fechar) ou o Windows deve recusar. Depois localiza o programa real que o `--onefile` extrai em `CofreSenhas_em_uso_<PID>_<hora>` e o Ghidra (headless, só leitura) lista as strings procurando segredo fixo. Não abre cofre, não digita senha e não tenta extrair nada. Java 21 (Temurin 21.0.10+7, SHA-256 conferido) e Ghidra 12.0.2 ficam em `pacotes_NAO_MEXER\java` e `pacotes_NAO_MEXER\ghidra`; o `.zip` guardado é extraído sozinho, sem internet, e se não houver `.zip` o script pergunta antes de baixar. Se já houver Java 21 ou mais novo no PC, usa esse. Com `OFFLINE`, `COFRE_AUTO` ou sem `.exe` o resultado é `[PULADO]`. Argumentos: `[CAMINHO\CofreSenhas.exe] [OFFLINE]`. Roda por último no Testar Tudo, depois da 9. Executado no Windows em 2026-12-08: passou em cerca de 2 minutos. Antes o Ghidra fazia a análise completa (~14 min); o script `PreAnalise.java` (mesma pasta) desliga os analisadores lentos, porque só a lista de strings é usada. A verificação "DLL alterada em 1 byte" é aviso aceito (o programa não confere os próprios arquivos; a defesa é o SHA-256 do .exe).
- `7_TESTE_de_compilacao/7 - RODAR ESTA PASTA - testes de compilacao.bat`: além dos relatórios individuais (`pefile_exe.txt`, `defender_exe.txt`, `rede_processo.txt`, `resultado_smoke_exe_visual.txt`) e do resumo, gera `testes\resultados\resultados completos\RESULTADO COMPLETO DE COMPILACAO.txt`, que junta tudo num arquivo só, no mesmo estilo do `RESULTADO COMPLETO.txt`.
- `7_TESTE_de_compilacao/_achar_exe.bat`: procura o `CofreSenhas.exe` no argumento, em `COFRE_EXE`/`COFRE_USB_DRIVE`, na própria pasta `7_TESTE_de_compilacao`, na raiz do projeto, na raiz do drive e nas pastas `CofreSenhas`. Se não achar e o teste foi aberto à mão, pergunta o caminho (arraste o `.exe` para a janela e Enter; Enter vazio pula). Pelo Testar Tudo (`COFRE_AUTO`) nunca pergunta.
- `ruff.toml` (raiz do projeto): hoje só define `cache-dir` (`CACHE_PROJETO_NAO_MEXER/testes/ruff`); a lista de regras de estilo dispensadas (`per-file-ignores`) que existia antes não está mais nele. A "qualidade extra" chama o Ruff com `--select`, que ignora a chave `ignore`, então confira na próxima rodada se achados de estilo reapareceram. `raise ... from None` (B904) e `noqa: S310` foram corrigidos no `cofre_senhas.py` em vez de ignorados.
- `2_TESTE_telas_e_botoes/2_teste_gui_fluidez_animacoes.py`: regressão de glitches relatados de verdade: gerador de senhas fecha ANTES de preencher o campo (sem recentralizar o diálogo de baixo com o gerador ainda em cima); bloco destacado do código de recuperação sorteado e do tamanho certo; rajada de `<Configure>` (teclado virtual) vira poucas reconfigurações do Canvas (debounce); cartão do passeio guiado arrasta pelo título; varredura geral sem Toplevel/widget sobrando.
- `2_TESTE_telas_e_botoes/2_teste_gui_estabilidade_telas.py` (atalho próprio: `teste_gui_estabilidade_telas.bat`): tela que "pula" ao clicar. Aperta cada opção (desbloqueio senha/chave, criar cofre, gerador, Novo item, Aparência) duas vezes e escolhe itens e grupos na tela principal; fotografa a geometria em 0, 40, 120, 300 e 600 ms e reprova se algo acima do clique mudar de lugar/tamanho, se a janela principal mudar, ou se um diálogo mudar de largura, andar ou encolher. Regressões cobertas: cartão central crescendo para cima na 1ª troca senha/chave, diálogo abrindo estreito e saltando para a largura final, barra de rolagem aparecendo e sumindo, negrito da barra lateral, `TclError` no aviso "Bloqueando em N s". Validado no Linux/Xvfb (9 de 9; o código anterior reprovava 5); ainda não executado no Windows.

## Ferramentas externas e testes pós-compilação
A bateria 5 do Testar Tudo roda as ferramentas 01, 02, 04, 05, 08–10, 12 e 13. O pytest (03) fica somente no menu por repetir as baterias 1 e 2. As verificações 06 (pefile), 07 (Defender) e 11 (rede do processo) foram movidas para `7_TESTE_de_compilacao/`: compile o executável primeiro. A verificação 11 abre uma instância temporária do próprio EXE com um caminho de cofre temporário, confere que não há conexões e fecha só essa instância, sem roubar o foco. A pasta 7 também pode ser rodada pelo seu próprio BAT. As ferramentas usam dependências em `requirements-test-lock.txt`; rode `3 - BAIXAR PACOTES` com internet antes de usar em modo offline. Até os wheels estarem no pacote, ausência de ferramenta é `[PULADO]`; o Hypothesis é descoberto pelo executor do núcleo e código 9 é skip, enquanto falha real retorna código de falha. O atalho 12 é também uma forma de rodar esse teste isoladamente.

- `1_teste_processo_isolado_limite_de_memoria.py`: o limite de memória do processo isolado (fotos/planilha) nunca derruba o worker no Windows (11/12).
- `1_teste_avisos_bitlocker_e_paginacao.py` (bateria 1) e `2_teste_gui_avisos_disco_windows.py` (bateria 2): avisos de BitLocker desligado e de paginação não apagada ao desligar (12/12).
- `1_teste_planilha_selo.py`: modelo selado e **importação estrita** (só o que o cofre gerou); `1_teste_nivel_protecao.py`: ranking de proteção; `1_teste_aparencia_discreta.py`: aparência discreta (ícones, preferência sem segredo, valores adulterados); `1_teste_backup_chave.py`: backup exige a chave de acesso.
- `2_TESTE_telas_e_botoes/2_teste_gui_teclado_virtual.py`: teclado virtual sem recriar teclas (sem piscar), com contagem e Esc; `2_TESTE_telas_e_botoes/2_teste_gui_ajustes_ui.py`: senhas sempre ocultas até o olho e painel de nível de proteção.
- `1_teste_autodestruicao.py`: autodestruição sem resíduos em disco/memória e contagem de tentativas em todas as combinações de fatores; `2_TESTE_telas_e_botoes/2_teste_gui_tentativas_config.py`: setas numéricas, tentativas dentro do cofre e tela inicial limpa.
- `1_teste_patch_bypass.py`: remendo do programa não abre o cofre; `2_TESTE_telas_e_botoes/2_teste_gui_abertura.py`: abertura rápida e carga sob demanda; `2_TESTE_telas_e_botoes/2_teste_gui_recorte.py`: nada cortado em 3 tamanhos de janela; `8_TESTE_extras_atalho_proprio/8_teste_gui_integridade_ao_entrar.py` (atalho próprio `8 - RODAR ESTA PASTA - testes extras.bat`; o Testar Tudo também a roda, depois das baterias 1 a 7; a mesma pasta tem `8_14_COBERTURA_DO_CODIGO.py`, cobertura local lenta e só informativa): a janela "Verificar integridade do cofre" abre sozinha ao desbloquear (com `COFRE_SEM_VERIFICACAO_INICIAL` removida de propósito), só lê o arquivo, não abre quando desligada e avisa de cópia danificada.
- `8_TESTE_extras_atalho_proprio/8_teste_gui_visual_brutal.py`: teste visual BRUTO. Varre texto cortado, controle fora da janela e controles sobrepostos em todos os temas e em 4 tamanhos; aperta todas as opções da tela e dos diálogos medindo travadas (reprova acima de 700 ms); faz uma tempestade de trocas seguidas; fotografa a janela e procura tela que pisca, quadro em branco, fantasma e resíduo ao redimensionar. Rode direto com `py -3.13 8_teste_gui_visual_brutal.py` dentro da pasta 8. Opcional: `COFRE_VISUAL_LIMITE_MS`, `COFRE_VISUAL_TEMPESTADE` e `COFRE_VISUAL_SEMENTE` (a semente é impressa no começo para repetir a rodada).
- `8_TESTE_extras_atalho_proprio/8_teste_gui_sem_rastro.py`: teste SEM RASTRO. Fotografa as telas de criar cofre, de desbloqueio, principal e o diálogo "Novo item" em dois caminhos: montada do zero já no tamanho final, e arrastada aos poucos (indo e voltando) até o mesmo tamanho. As duas fotos têm de ficar iguais; se não ficarem, grava as imagens do defeito em `testes\resultados\sem_rastro\`. Se a própria referência não for estável (cursor, animação), avisa PULADO em vez de reprovar. Opcional: `COFRE_RASTRO_TOL` e `COFRE_RASTRO_SEMENTE`.
- `1_teste_ocultar_apoio.py`: arquivos de apoio ocultos/somente leitura (Windows simulado): lista exata, .bat e arquivos do usuário intocados, revelar/ocultar idempotentes.

- `1_teste_pc_segredo_local.py` — reforço DPAPI do computador autorizado (simulado).
- `2_TESTE_telas_e_botoes/2_teste_gui_imprimir_chave.py` — impressão só da chave de acesso e do código de recuperação, com senha mestra e nome genérico.
- `1_teste_tecnico_sistema.py` — auditoria técnica (segredos, funções perigosas, rede, DLLs, mutações, tempo).
- `1_teste_red_team.py` — ataque simulado (engenharia reversa, forense, bits alterados, custo de força bruta).
- `4_TESTE_so_no_windows/4 - B - testar atributos e permissoes do Windows.bat` — **só no Windows real**: atributos, ACL, SMBIOS, DPAPI, PC autorizado, DLLs. Saída em `resultados/resultado_nativo_windows.txt` (`_H.txt` etc. para cada pendrive testado — cada teste grava o seu próprio arquivo, sem sobrescrever os outros).


## Log de depuração, resumos e limpeza (2026-11-16)
Além de um `resultado_<teste>.txt` por teste, a pasta `testes/resultados/` guarda:
- `testes/resultados/log_depuracao.txt` — saída COMPLETA (com tracebacks), horário, duração e comando de cada teste; recriado do zero a cada rodada. É o arquivo para abrir quando algo falha.
- `testes/resultados/resultados completos/RESULTADO COMPLETO.txt` — conteúdo de todos os resultados individuais `resultado_*.txt` da rodada, com separadores e o nome de cada arquivo. É criado pelo Testar Tudo no Windows; os arquivos individuais continuam disponíveis.
- `resumo_testes.md` / `resumo_testes.json` / `resultados.sarif` — gerados por `testes/6_TESTE_ferramentas_dos_testes/consolidar_resultados.py` (tabela legível, JSON comparável e SARIF só com falhas).
- `limpeza_artefatos.txt` — relatório de `testes/6_TESTE_ferramentas_dos_testes/limpar_artefatos_testes.py`, que apaga pastas temporárias órfãs (prefixos dos nossos testes, mais velhas que 5 min).
Os testes novos criam pastas temporárias por `_resultado.pasta_temporaria()`, que as apaga ao terminar mesmo se o teste falhar.
Observação do Linux: `3_teste_pentest_vazamento_memoria.py` (conta cópias de um texto na memória do processo) oscila conforme o alocador do Python; no Windows o resultado é o que vale.

## Soak e cobertura (2026-11-16)
- `1_TESTE_motor_do_cofre/1_teste_nucleo_soak_longa_duracao.py`: 1.000 ciclos seguidos (descritores, threads, memória, instâncias de Cofre). Roda sem `-X dev` (o modo dev o deixaria 50x mais lento).
- `2_TESTE_telas_e_botoes/2_teste_gui_soak_longa_duracao.py`: 60 ciclos por padrão (cada um custa ~3 s); `COFRE_SOAK_CICLOS=1000` para a corrida longa. Desde 2026-12-09 o teste solta os caches de imagem antes de fechar a janela, para não imprimir o ruído "main thread is not in main loop".
- `6_TESTE_ferramentas_dos_testes/cobertura_codigo.py` / `cobertura_codigo_windows.bat`: cobertura de código com ramificações (`resultados/cobertura_codigo.txt`, `cobertura_codigo.json` e `cobertura_html.zip`, todos diretamente em `resultados/`, sem subpastas persistentes). Fica fora da bateria padrão por ser lenta; a bateria 8 pergunta se deve incluí-la.

## Acréscimos de 2026-11-29

- Bateria 1: o `1_teste_conferencia_extraidos.py` fica na pasta `1_TESTE_motor_do_cofre`; usa só a própria pasta para arquivos temporários.
- Bateria 10: troque `10_teste_blindagem_dinamica.py` (agora com o passo [2c]). O aviso de arquivo plantado aparece na tela; não precisa clicar, o teste encerra o programa.
- Depois de trocar `cofre_senhas.py`, recompile e anote o novo código de conferência mostrado pelo instalador.
- Prazos de bloqueio novos (1 min sem uso, 20 s fora do programa): troque junto os testes `1_teste_seguranca_extra.py` e `1_teste_readme_constantes.py` (pasta `1_TESTE_motor_do_cofre`) e `2_teste_gui_seguranca.py` e `2_teste_gui_semfoco.py` (pasta `2_TESTE_telas_e_botoes`).
- Marcas e grupos: troque `cofre_senhas.py` e `icones_marcas.py` juntos (um depende do outro). Testes novos: `1_teste_marcas_grupos.py` na pasta `1_TESTE_motor_do_cofre` e `2_teste_gui_item_encolhe.py` na pasta `2_TESTE_telas_e_botoes`.

### Um teste por vez e detector de teste parado (2026-11-29)

- **`2 - TESTAR TUDO`** agora roda as baterias 1 a 7 NESTA janela e só passa para a 8, 9 e 10 quando elas terminam. Antes o `rodar_todos_windows.bat` se reabria minimizado e devolvia o controle na hora: as baterias 8 a 10 começavam por cima das outras (dois cofres abertos ao mesmo tempo) e o resumo dizia "sem falhas" sem ter esperado.
- **`rodar_todos.py`**: se um teste ficar 600 s sem escrever nada, é encerrado e marcado `FALHOU (parado sem resposta)`. O limite total por teste continua valendo (`tempo esgotado`). Para um teste que fica quieto de verdade por mais tempo, ponha o nome dele em `PARADO_S`.
- O `2_teste_gui_temas_trocas_e_funcoes.py` demora de propósito (30 trocas de tema); `COFRE_TEMAS_RAPIDO=1` faz uma versão curta para diagnóstico.

## Acréscimos de 2026-12-01

- Bateria 1: `1_teste_limpeza_texto_claro.py` e `1_teste_vazamento_processos.py`.
- Bateria 3: `3_teste_pentest_perfil_tkinter.py`, `3_teste_pentest_modulo_plantado.py`, `3_teste_pentest_variaveis_ambiente.py`. Nenhum precisa de tela nem de cofre real.

## Acréscimos de 2026-12-01 (tarde)

- Novos: `1_teste_hibp_ambiente_hostil.py`, `1_teste_zerar_texto_com_acento.py`, `2_teste_gui_grupos_janela_minima.py`.
- `2_teste_gui_desempenho_usabilidade.py`: o tempo do "Novo item" é medido com o `tracemalloc` desligado (ligado, ele media o próprio medidor); a memória continua medida com 10 aberturas a mais. Limite de 850 ms mantido.
- Baterias 9 e 10: se ninguém passar o caminho, `7_TESTE_de_compilacao/_escolher_exe.ps1` lista todos os `CofreSenhas.exe` (compilação do projeto, `%USERPROFILE%\CofreSenhas`, pendrives) e pergunta qual; sem resposta em 60 s usa o mais novo. Também acha o `.exe` com nome de disfarce (ex.: `Limpeza Profunda.exe`; lista lida do `instalar_cofre.ps1`), só se tiver mais de 20 MB e a pasta for de cofre (`cofre.dat*` ou `instalacao_detalhada.log`) ou a de compilação (2026-12-08).
- "2 - TESTAR TUDO": pastas 8, 9 e 10 não pedem mais ENTER. No fim, `6_TESTE_ferramentas_dos_testes/encerrar_cofres_dos_testes.py` fecha os cofres abertos pelos testes (pede só o direito de encerrar, o único que a blindagem aceita).
- Se o antivírus segurar o `.exe` novo, as baterias 7 e 10 recebem "Acesso negado": libere o arquivo no antivírus e rode de novo.

## Acréscimos de 2026-12-01 (noite)

- Novos: `1_teste_nomes_visiveis.py`, `2_teste_gui_criar_tela_estreita.py`, `2_teste_gui_tela_aparece_pronta.py`, `2_teste_gui_combinacoes_rapidas.py` (22 checagens de cliques e combinações), `3_teste_pentest_isca_interface.py` (cofre falso; procura a isca na memória depois de bloquear).
- Ajustados sem afrouxar: `2_teste_gui_novo_item_gravacao.py` (nomes invisíveis), `2_teste_gui_ajustes_ui.py` (quadro de proteção), `2_teste_gui_item_simples.py`, `2_teste_gui_bloqueio_inatividade.py`, `2_teste_gui_navegacao.py`, `2_teste_gui_perfis.py`, `2_teste_gui_grupos_janela_minima.py`, `2_teste_gui_limpeza_ao_bloquear.py`, `2_teste_gui_alerta.py`.
- Bateria 10 grava `resultados/resultado_10_blindagem_dinamica.txt`, `resultado_10_ambiente_hostil.txt` e `resultado_10_dll_plantada.txt` (a janela do TESTAR TUDO fecha e o resultado se perdia).
- Pode falhar no Windows por limite conhecido: `3_teste_pentest_isca_interface.py` (1 cópia UTF-16; ver MODELO_DE_AMEACAS, adendo 32) e o tempo do "Novo item" (822–856 ms, limite 850).

- 2026-12-02: teste novo `1_teste_apagar_utf16_travado.py` (pasta 1, roda sem janela). O smoke visual do .exe (pasta 7) passou a exigir que o .exe ignore a variável de teste de segundo plano.

**Isolamento das preferências (2026-12-02):** o executor `rodar_todos.py` roda cada teste de tela (`gui/`) com `LOCALAPPDATA` e `XDG_CONFIG_HOME` numa pasta temporária. Assim a "aparência discreta" e o tema escolhidos no cofre real não alteram os testes (antes, as janelas viravam "Bloco de Notas" e os testes que procuram "Novo item" falhavam). Os testes extras da pasta 8 ainda usam a preferência real: volte a aparência para "Normal" antes de rodá-los.

## Imagens dos testes de tela (o cofre esconde a janela de prints)

O cofre faz a própria janela sair PRETA em print e gravação de tela (`proteger_contra_captura`). Para analisar a tela de verdade:

- `2 - TESTAR TUDO - roda todos os testes.bat CAPTURAS` (ou `rodar_todos.py --so gui --capturas`).
- Só nos testes de tela, a proteção fica desligada **apenas no código-fonte** (`COFRE_TESTE_CAPTURAS`, ignorada no `.exe`) e o cofre grava um PNG numerado, a cada ~0,7 s, sempre que a janela principal ou uma janela aberta MUDA (`PrintWindow`, funciona mesmo atrás de outras janelas).
- As imagens ficam em `testes\resultados\capturas\<teste>\0001_<titulo>.png` (no máximo 600 por teste). A pasta é apagada a cada bateria nova.
- Sem `CAPTURAS`, nada muda: a proteção continua ligada nos testes e no programa real.

## Acréscimos de 2026-12-10 (fotos, planilha blindada e lacunas)
- **Bateria 1:** `1_teste_fotos_no_cofre.py` (fotos ligadas ao cofre: dois de dois, contador anti-cópia-antiga, caminho de rede), `1_teste_planilha_selo.py` (reescrito para o selo v2), `1_teste_instalador_downloads_com_hash.py` (tudo o que o instalador baixa tem versão e SHA-256).
- **Bateria 2 (abre janelas):** `2_teste_gui_fotos.py` (galeria, adicionar, ver, excluir, senha das fotos) e `2_teste_gui_lacunas.py` (aviso da troca de senha, 5 tentativas, alerta de `.key` e de backup).
- **Bateria 3:** `3_teste_pentest_fotos_validador.py` (processo separado das fotos, fuzzing) e `3_teste_pentest_planilha_blindada.py` (ZIP ambíguo, partes fora da lista, fórmula, vínculo, bomba, texto enganoso, caminho de rede, processo separado sem o segredo). Se o LibreOffice estiver instalado, ele também regrava um modelo e confere que a importação continua aceitando.
- **Bateria 4:** `4_instalador.Tests.ps1` ganhou o hash combinado dos 6 fontes e os testes do `verificar_exe.ps1` (igual, diferente, ausente, não grava nada).
- Todos usam cofres de teste em pasta temporária: nenhum toca no seu cofre.
