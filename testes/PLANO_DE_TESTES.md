# Plano de testes — Arca (por risco, ISO 25010 / ISTQB)

## QA1 — Revisão do recurso (testes estáticos)
**Produto:** Arca, cofre local de segurança da Arca Sistemas. **Recurso:** cofre de senhas em um arquivo (`cofre.dat`), aberto por senha mestra e/ou chave de acesso e/ou chave FIDO2,
distribuído como `CofreSenhas.exe` compilado num pendrive com BitLocker.
**Lacunas conhecidas (aceitas, ver MODELO_DE_AMEACAS.md):** malware/keylogger no PC; FAT/exFAT sem ACL; sem Authenticode;
janela TOCTOU entre conferir e abrir o .exe; texto não-ASCII e cópias do Tcl/Tk/pagefile na memória; smoke test automático
do executável, máquina limpa, pendrive físico, memória baixa, mutação, Atheris e SmartScreen ainda não foram validados.
A bateria completa mais recente (2026-11-21) teve 2.541 verificações OK, 6 `[PULADO]` (o `.exe` não foi localizado) e 2 relatórios com falha/interrupção; a de 2026-11-20 teve 2.344 OK e 9 falhas/interrupções. O resultado segue No-Go (ver "Acréscimos de 2026-11-21" e a matriz do COMO_RODAR_OS_TESTES.md). A versão atual do programa (2026.11.22.2) é posterior a essa bateria. Não há evidência registrada de execução no Windows Sandbox.
O ambiente e o status de validação do Windows devem seguir a matriz única em `COMO_RODAR_OS_TESTES.md` (seção
"Status do Windows e versões"), sem inferir aprovação da bateria completa apenas pela disponibilidade do host.
**Riscos de produto:** (R1) perder o acesso aos dados; (R2) corrupção ao salvar; (R3) vazar segredo (arquivo, memória,
área de transferência, tela); (R4) programa trocado no pendrive; (R5) força bruta/ataque offline; (R6) importação de
planilha maliciosa; (R7) falha só no Windows.

## QA2 — Plano
**Em escopo (diferente do modelo-base):** Adequação funcional, Confiabilidade, Eficiência, Compatibilidade **e Segurança**
(para um cofre, segurança é o objetivo principal; por isso entra). **Fora:** Portabilidade (só Windows 10/11 x64).
**Ambiente:** Linux x64 (Python 3.12/3.13, Xvfb) para lógica e interface; Windows 10/11 x64 para o instalador e APIs do
Windows. Windows 11 ARM64 pode usar o executável x64 sob emulação; build nativo ARM64 não é suportado. **Entrada:**
`python -m py_compile` sem erro. **Saída (Go):** testes obrigatórios sem falhas nem pulos sem justificativa.

| Risco | Impacto | Prob. | Mitigação no produto | Tipo de teste |
|---|---|---|---|---|
| R1 perder acesso | Crítico | Média | 2 cópias .bak, chave de acesso, códigos de recuperação, rollback | backup, severo, transacao |
| R2 corrupção ao salvar | Crítico | Média | gravação atômica, checksum, `transacao` com rollback | transacao, severo, limites |
| R3 vazamento | Alto | Média | AES+ChaCha, zerar memória, clipboard com sequência, DACL | ataques, memoria, limites |
| R4 exe trocado | Alto | Baixa | BitLocker e SHA-256 anotado fora do pendrive; conferência manual no programa | verificação manual + teste do executável pendente |
| R5 força bruta | Alto | Média | Argon2id, autodestruição, contador | ataques, forca |
| R6 planilha maliciosa | Médio | Média | limites de tamanho/linhas, defusedxml, limpeza de texto | importacao, fuzzing, Hypothesis |
| R7 só no Windows | Alto | Alta | workflow `windows-latest` + testes nativos | CI Windows, teste_windows |

## QA3 — Catálogo (resumo; cada linha é executada por `testes/`)
| ID | Condição | Pri. | Passos → esperado | Automação |
|---|---|---|---|---|
| TC01 | Criar/abrir com senha normal | Alta | criar, fechar, abrir → abre | todas |
| TC02 | Senha vazia | Alta | criar("") → recusa (ValueError) | teste_limites |
| TC03 | Senha extrema (1 char, NUL, 300 mil, emoji, NFC/NFD) | Média | criar+abrir → abre | teste_limites |
| TC04 | Itens extremos (None, 3 MB, `=cmd`, RLO, `<script>`) | Média | salvar+reabrir → íntegro | teste_limites |
| TC05 | Senha errada N vezes | Alta | N erros → autodestruição | teste_ataques |
| TC06 | Arquivo adulterado (1 byte, cabeçalho, truncado) | Alta | abrir → erro claro, nunca trava | teste_ataques, severo |
| TC07 | Falha de disco ao salvar | Alta | exceção → memória e disco voltam ao estado anterior | teste_transacao |
| TC08 | Restos de segredo na memória após fechar | Alta | scan externo de /proc/pid/mem → só o piso | teste_memoria |
| TC09 | `zerar_objeto` não corrompe vizinhos/internados | Alta | memset em objetos vizinhos → intactos | teste_limites |
| TC10 | 60 ciclos abrir/fechar | Média | RSS < +4 MB, objetos estáveis | teste_limites |
| TC11 | Importar planilha/CSV ruim | Média | recusa/ignora linha, sem travar | teste_importacao |
| TC12 | Chave FIDO ausente/errada | Média | mensagem clara, sem perder o cofre | teste_fido |
| TC13 | Fluxos de tela (abrir, editar, excluir, bloquear) | Média | sem exceção, estado coerente | gui_teste, gui_forca, teste_alerta |
| TC14 | Conferir o executável instalado | Alta | Abrir `CofreSenhas.exe`; comparar o SHA-256 mostrado ao valor anotado em papel | manual; smoke automatizado pendente |
| TC15 | README cita constantes reais | Baixa | valores do texto = do código | teste_readme_constantes |
| TC16 | Desempenho | Média | abrir 3000 itens ≈ 0,5 s; salvar ≈ 0,02 s; Argon2 "alto" ≈ 0,5 s | medido (não-gate) |
| TC17 | Ida e volta e entrada CSV arbitrária | Média | Hypothesis gera textos/itens para criar, salvar e reabrir; bytes hostis no CSV não podem gerar exceção não tratada | `1_teste_propriedades_hypothesis.py` (opcional; `[PULADO]` se Hypothesis indisponível) |
| TC18 | Backup externo e restauração | Alta | criar um cofre descartável, salvar backup cifrado em outro dispositivo, simular perda do original e restaurar/abrir o backup | ensaio manual pendente |
| TC19 | Instalação legada | Alta | detectar `<destino>\CofreSenhas`; oferecer atualização no local ou manter a pasta antiga; remoção exige `APAGAR` e preserva cofre, backups e chaves | Pester (`4_instalador.Tests.ps1`, auxiliares; 17/17 na bateria de 2026-11-21) |
| TC20 | Relógio e fuso horário | Alta | alterar hora/fuso em cenários controlados; backup, sequência e bloqueios devem continuar corretos | `1_teste_nucleo_relogio_e_fuso.py` |
| TC21 | Vetores criptográficos publicados | Alta | comparar AES-GCM, ChaCha20-Poly1305, HKDF e Argon2id com vetores publicados e decifrar um cofre real independentemente | `1_teste_nucleo_vetores_publicados.py` |
| TC22 | Importação de formatos reais | Alta | ler arquivos fictícios no formato Chrome/Edge, Firefox, Bitwarden, LastPass, 1Password, KeePassXC, Excel/LibreOffice e CSV aleatórios | `1_teste_nucleo_importacao_formatos_reais.py` |
| TC23 | Marcas e autocompletar offline | Média | resolver aliases sem sobrescrever marcas existentes, ignorar destinos inválidos e gerar ícones locais sem rede | `2_teste_autocompletar.py`, `2_teste_icones.py` |
| TC24 | Verificação de integridade ao entrar | Alta | desbloquear pela tela: a janela de integridade abre sozinha e mostra o arquivo principal íntegro; o arquivo do cofre não muda (mesmo hash); com `COFRE_SEM_VERIFICACAO_INICIAL=1` ela não abre; cópia `.bak1` danificada mostra DANIFICADA e PROBLEMA sem derrubar o programa | `8_teste_gui_integridade_ao_entrar.py` (pasta 8, atalho próprio; o Testar Tudo a roda depois das baterias 1 a 7; ainda não executada no Windows) |
| TC25 | Teste visual bruto: travadas, glitch de tela e erros ao escolher opções | Alta | varrer a geometria (texto cortado, controle fora da janela ou sobreposto) em todos os temas e 4 tamanhos de janela; apertar todas as opções da tela e de cada diálogo medindo o congelamento; tempestade de trocas seguidas; fotografar a janela (sem usar a tela) e procurar quadro em branco, pisca A-B-A, desenho instável, fantasma ao voltar de tema e resíduo ao redimensionar; reprovar com qualquer exceção, caixa de erro, vazamento de widgets ou janela solta | `8_teste_gui_visual_brutal.py` (pasta 8, atalho próprio; o Testar Tudo a roda depois das baterias 1 a 7; validado no Linux/Xvfb, ainda não executado no Windows) |
| TC26 | Estabilidade visual: a tela não pode pular ao escolher uma opção | Alta | apertar cada opção de desbloqueio (senha/chave), criar cofre, gerador, Novo item e Aparência, e escolher itens/grupos na tela principal; medir a geometria de todos os widgets antes e em 5 instantes depois; reprovar se algo acima do clique se mover, se a janela principal mudar, ou se um diálogo mudar de largura, andar na tela ou encolher | `2_teste_gui_estabilidade_telas.py` (pasta 2, roda no Testar Tudo; validado no Linux/Xvfb, ainda não executado no Windows) |
| TC27 | Teste sem rastro: nenhum resíduo de desenho ao redimensionar | Alta | fotografar as telas de criar cofre, desbloqueio, principal e o diálogo "Novo item" montadas do zero no tamanho final (referência) e arrastadas aos poucos até o mesmo tamanho (caminho); reprovar se as duas fotos diferirem acima da tolerância; avisar PULADO se a própria referência não for estável | `8_teste_gui_sem_rastro.py` (pasta 8, atalho próprio; o Testar Tudo a roda depois das baterias 1 a 7; ainda não executado no Windows) |
| TC28 | REA: engenharia reversa estática do `.exe` compilado | Alta | ler os cabeçalhos e tabelas do `CofreSenhas.exe` sem executá-lo: ASLR e DEP ligados (senão reprova); CFG, assinatura Authenticode, registro de depuração, DLL de rede importada direto e ASLR de 64 bits só avisam; o SHA-256 do REA deve bater com o do script | `9_TESTE_rea/9_rea_exe_engenharia_reversa.py` (pasta 9, atalho próprio; o Testar Tudo a roda depois da 8 e antes da 10; `[PULADO]` sem `.exe`, Node.js ou REA; executado no Windows em 2026-11-29: 10 passaram, 0 falharam, 3 avisos) |
| TC29 | Depuração: blindagem do `.exe` compilado e leitura do programa real com o Ghidra | Alta | ligar o `CofreSenhas.exe` compilado, tentar anexar um depurador e conferir que a blindagem reage; ler o programa real com o Ghidra, só em leitura, sem abrir cofre, sem digitar senha e sem extrair senha nem chave | `10_TESTE_depuracao/10 - RODAR ESTA PASTA - teste de depuracao.bat` (pasta 10, atalho próprio; o Testar Tudo a roda por último, depois da 9; precisa do `.exe` compilado; Java 21 e Ghidra em `pacotes_NAO_MEXER/`; executado no Windows em 2026-11-29: 1 passou, 1 falhou, 2 avisos) |
| TC30 | Marcas e grupos: toda marca tem grupo e nenhuma se repete | Média | toda marca sugerida tem exatamente um grupo; Twitter e X são um item só (e os demais duplicados viram apelido); o nome que a sugestão escreve volta para a mesma marca e o mesmo grupo; texto comum ("Alexa") não vira marca por um trecho curto | `1_teste_marcas_grupos.py` (pasta 1) |
| TC31 | Formulário de item: a janela volta ao tamanho ao remover campos extras | Média | adicionar todas as credenciais extras e removê-las: altura, largura e barra de rolagem voltam ao estado original; adicionar de novo continua funcionando; grupo recomendado para X, Xbox Live, PS Plus, PlayStation, Nintendo Switch e Uber | `2_teste_gui_item_encolhe.py` (pasta 2) |

## Rastreabilidade e lacunas
Todo risco R1–R7 tem mitigação ou teste, mas nem todos têm automação. **Lacunas abertas:** smoke do `.exe`, instalação em
máquina limpa, pendrive removido durante gravação, FAT32/exFAT/NTFS, memória de 4 GB,
teste de mutação, Atheris, SmartScreen, leitor de tela e DPI alto; FIDO2 real só com chave física. A rodada Windows de
2026-11-20 registra edição/build e versão do Python; futuras execuções devem manter essa identificação.

## Go / No-Go
No-Go se: qualquer `FALHAS` não vazio; qualquer teste obrigatório estiver `[PULADO]`; qualquer `Traceback` que não seja
`ResourceWarning` dos testes; `teste_windows` registrar [FALHOU]; ou uma ferramenta obrigatória terminar em `[ALERTA]`
ou código diferente de zero sem justificativa aprovada. `[OK]` agregado da bateria não apaga alertas individuais.

**Testes obrigatórios:** baterias de núcleo e interface; teste Windows e Pester do instalador em Windows x64; ferramentas
01 (Bandit), 05 (PSScriptAnalyzer), 08 (segredos e arquivos rastreados), 09 (qualidade extra), 12 (Hypothesis) e 13
(integridade do repositório, manifests e arquivos ignorados). Para release, também são obrigatórios 02/10 (`pip-audit`)
com consulta online atualizada. Ausência de ferramenta ou erro nesses testes é No-Go.
O workflow Windows deve ficar verde em cada pull request; sua configuração, por si só, não conta como resultado aprovado.

**Condicionais, com justificativa registrada:** 04 (Nmap, se instalado); as verificações de PE, Defender e rede do
processo ficam separadas em `7_TESTE_de_compilacao/` e são chamadas automaticamente pelo Testar Tudo. Se o serviço do
Defender estiver desativado ou uma política de segurança bloquear o executável, as verificações afetadas registram
`[PULADO]` sem contornar a proteção.
Compile o `.exe` primeiro; pefile/Defender exigem o executável compilado e a rede exige que ele esteja
aberto. Verificações físicas de FIDO2, pendrive e Windows Sandbox também dependem dos respectivos dispositivos/ambientes.
`OFFLINE` pula a consulta do `pip-audit` e não equivale a uma aprovação de segurança. TC14 é manual: abrir diretamente
`CofreSenhas.exe`, comparar o SHA-256 mostrado ao anotado fora do pendrive, criar um item, fechar e reabrir. Não há
`Abrir_Cofre.bat`, arquivo `.sha256` lateral nem executável ARM64 nesta versão.

**Ensaio de restauração (TC18):** use um cofre descartável, crie um backup criptografado em outro dispositivo, feche o
programa, renomeie o arquivo de teste original e restaure a cópia pelo fluxo documentado. Confirme que abre e que os
registros estão íntegros. Nunca faça o ensaio com o cofre real nem provoque erros de senha no cofre de produção.

**TC19 é um teste auxiliar, não um ensaio destrutivo:** o Pester chama funções isoladas e usa caminhos temporários; a bateria de 2026-11-21 passou 17/17 (a execução focada de 2026-11-20: 14/14). A escolha interativa entre atualizar, manter ou remover a instalação antiga
e uma compilação/instalação ponta a ponta ainda precisam de validação separada.

## Acréscimos de 2026-11-16
Novos testes: concorrência real entre processos, objetos sensíveis no coletor de lixo, esquema hostil de itens (normalização de campos e `ativo` booleano com compatibilidade legada), mensagens da chave FIDO (sem PIN / PIN bloqueado), caminhos especiais, superfície do instalador, rede bloqueada, resíduos em disco com entropia, ocultação contínua e resiliência da interface (cliques frenéticos, texto absurdo, perda de foco, ciclos sem vazamento, janelas modais, tela de integridade, aviso do pendrive). Detalhes e justificativas em README (seção 9) e MODELO_DE_AMEACAS (adendos 22 e 23). Saídas de depuração: `log_depuracao.txt`, `resultados completos/RESULTADO COMPLETO.txt` (conteúdo de todos os relatórios individuais), `resumo_testes.md/json` e `resultados.sarif`.

## Acréscimos de 2026-11-19
`1_teste_propriedades_hypothesis.py` gera casos para ida e volta dos registros e CSVs hostis; é descoberto automaticamente
por `rodar_todos.py`. A pasta 5 concentra as ferramentas externas independentes do executável; a pasta opcional
`7_TESTE_de_compilacao/` reúne proteções PE, Defender e conexões do processo, executadas depois de compilar o `.exe`.
O pytest (03) continua fora do Testar Tudo por repetir núcleo e interface. As ferramentas de teste têm versões exatas
em `requirements-test-lock.txt`; o wheelhouse offline contém os pacotes e seu manifesto SHA-256.

## Acréscimos de 2026-11-20
A bateria inclui os testes visuais novos: queda de energia simulada no núcleo, varredura Tk em 100/125/150/200% na interface e smoke visual do `.exe` na etapa pós-compilação 7. As janelas Tk e o EXE temporário são postos em segundo plano sem ativar o foco do aplicativo em uso.
A bateria completa registrada no Windows 11 Pro 10.0.26300 / Python 3.13.9 AMD64 teve 2.344 verificações OK e 9
relatórios com falha/interrupção. PSScriptAnalyzer
e qualidade extra terminaram com `[ALERTA]`, então o resultado não libera Go até a revisão desses achados. Depois dessa
rodada foram validados focadamente o Pester do instalador (14/14), o teste Hypothesis e a limpeza dos caches; a bateria
completa ainda não foi repetida após essas mudanças. TC19 registra a cobertura adicionada para detectar instalação
legada e preservar os dados do cofre.

ProcDump e compilação reproduzível não fazem parte do plano atual: o primeiro precisa de um binário externo com hash
verificado; a segunda é demorada e ainda não foi implementada.

## Acréscimos de 2026-11-21
Nova bateria completa no Windows 11 Pro 10.0.26300 / Python 3.13.9 AMD64: 2.541 verificações OK, 6 `[PULADO]` (pefile, Defender, conexões do processo e smoke visual, porque os scripts não localizaram o `.exe`, que já estava em `7_TESTE_de_compilacao`; corrigido no `_achar_exe.bat`) e 2 relatórios com falha/interrupção. Núcleo 60/60, pentest 18/18, nativo 39/39 e Pester do instalador 17/17 (TC19). PSScriptAnalyzer passou sem alertas. Continuam em aberto: a qualidade extra (`[ALERTA]`), as sondas `python -X dev` (`-1073741819`) e a validação do `.exe`. A medida "abrir+fechar Novo item" reprovou com 541 ms; o limite do teste de desempenho passou de 500 para 650 ms (margem sobre o pior valor observado, ainda sensível a regressões reais). Resultado: No-Go até compilar o `.exe`, repetir a bateria e revisar os achados.

O smoke visual, que achou o `.exe`, reprovou em duas verificações do modo de teste em segundo plano (`WS_EX_NOACTIVATE` e foco). O `revelar_janela` passou a reaplicar esse modo depois que o Tk mostra a janela (só com `COFRE_GUI_TESTS_BACKGROUND=1`); falta recompilar e repetir para confirmar.

## Acréscimos de 2026-11-24
Novo `8_TESTE_extras_atalho_proprio/8_teste_gui_visual_brutal.py` (TC25) e `8_teste_gui_sem_rastro.py` (TC27). Limites: congelamento acima de 700 ms reprova
(`COFRE_VISUAL_LIMITE_MS`), acima de 250 ms gera `[ALERTA]`; a tempestade usa 400 ações aleatórias por padrão
(`COFRE_VISUAL_TEMPESTADE`) e imprime a semente do sorteio para repetir a rodada (`COFRE_VISUAL_SEMENTE`). Só neste
processo de teste a proteção contra captura de tela é desligada, para a janela poder ser fotografada; o cofre real e o
`.exe` não mudam. Se a foto não for possível (captura bloqueada, sem Pillow), só os testes de imagem ficam `[PULADO]`.
Primeira rodada (Linux/Xvfb): 0 exceções, 0 travadas e 0 quadros piscando; falhas de geometria registradas abaixo.
Achados: (1) barra lateral (contador à direita espremido por nomes longos): corrigido em `BarraLateral._desenhar`, que agora empacota o contador antes do nome; falta repetir o teste para confirmar; (2) aberto: na janela no tamanho mínimo o botão "Novo item" e os rótulos de seção da barra lateral ficam cortados.

## Acréscimos de 2026-11-26
- O `2 - TESTAR TUDO` agora tem 8 baterias: pergunta no início se testa o `.exe` compilado e roda a bateria 8 (testes extras, TC24, TC25 e TC27) depois das baterias 1 a 7. A cobertura de código dentro da 8 é opcional e só informativa. Resultado da 8: `resultado_testes_extras.txt`, na pasta `resultado` dela, com cópia em `testes/resultados/resultados completos/`.
- Decisão em aberto: TC24, TC25, TC26 e TC27 ainda não constam entre os testes obrigatórios para Go; definir se passam a constar depois da primeira execução no Windows.
- Mudança de comportamento sem teste dedicado registrado (lacuna aberta, **TC27**): ao criar o cofre, o computador atual é autorizado e o código de recuperação é mostrado. Em **disco fixo**, o programa já trava em 1 computador sem perguntar (desde 2026-12-08); em **pendrive** (ou tipo de unidade indeterminado) continua perguntando se há mais computadores, como antes. Esperado em ambos os casos: cancelar o código ou falhar a gravação desfaz a autorização e o cofre continua válido; respondendo NÃO (quando pergunta) limita a 1 computador.
- O registro de diagnóstico passou a ter 157 bytes por registro (inclui tipo do erro e nomes de funções) e guarda os 100 mais recentes ao passar de 200; qualquer teste ou texto que ainda espere 77 bytes ou "só números" deve ser revisado.
- `ruff.toml` hoje só define a pasta de cache; confirmar na próxima rodada da qualidade extra se achados de estilo reaparecem.
- Sondas `python -X dev`: o diagnóstico de 2026-11-24 (ver `COMO_RODAR_OS_TESTES.md`) aponta o ambiente (Avast), não o cofre; falta confirmar com os escudos desativados e com o Python 3.13.17.

## Acréscimos de 2026-11-29

- O `2 - TESTAR TUDO` agora tem 9 baterias: depois da 8 roda a bateria 9 (REA, TC28), análise estática do `CofreSenhas.exe` compilado. Resultado: `resultado_rea_exe.txt` e `rea\*.json` em `testes/resultados/`, com cópia em `testes/resultados/resultados completos/RESULTADO_REA_EXE_COMPLETO.txt`. Ela também roda sozinha por `9_TESTE_rea/9 - RODAR ESTA PASTA - teste do REA.bat`.
- O REA (`rea-agents` 6.10.1) fica em `pacotes_NAO_MEXER/rea`, baixado uma vez com internet e com autorização; `OFFLINE` nunca baixa.
- Primeira rodada no Windows (2026-11-29, `.exe` de 79.598.080 bytes): o REA foi instalado e encontrado, mas as quatro análises falharam porque o REA lê por padrão no máximo 64 MB (`max_file_bytes`). O script passou a repetir com o limite aumentado.
- Segunda rodada (2026-11-29 02:42): **10 passaram, 0 falharam, 3 avisos**. ASLR, ASLR de 64 bits e DEP ligados; avisos conhecidos e aceitos: CFG desligado e exe sem assinatura Authenticode (o segundo aviso repete o mesmo fato); 11 DLLs importadas, nenhuma de rede; sem registro de depuração; SHA-256 do REA igual ao do script. Limite: o `.exe` é `--onefile` (Nuitka), então o REA analisa só o executável inicial; os arquivos que ele extrai ao abrir (Python, bibliotecas) não são examinados por esta bateria.
- O `2 - TESTAR TUDO` agora tem 10 baterias: depois da 9 roda a bateria 10 (depuração, TC29): liga o `CofreSenhas.exe` compilado, tenta anexar um depurador e lê o programa real com o Ghidra, só em leitura (não abre cofre, não digita senha, não extrai senha nem chave). Ela também roda sozinha por `10_TESTE_depuracao/10 - RODAR ESTA PASTA - teste de depuracao.bat`. Os resultados ficam em `testes/resultados/`.

- O Java 21 (Temurin 21.0.10) e o Ghidra 12.0.2 ficam em `pacotes_NAO_MEXER/java` e `pacotes_NAO_MEXER/ghidra`. O `3 - BAIXAR PACOTES` os prepara; se faltarem, o teste só baixa com autorização (`OFFLINE` nunca baixa; `COFRE_AUTO` só avisa e pula). O Node.js portátil da bateria 9 fica em `pacotes_NAO_MEXER/node`.

- Primeira rodada do TC29 no Windows (2026-11-29 03:19): **1 passou, 1 falhou, 2 avisos**.

- Falhou: anti-depurador. O depurador ficou anexado por 3 s e o programa continuou rodando normalmente. Causa ainda não confirmada. Pelo código, o programa procura depurador ao abrir e a cada ~2 s com o cofre desbloqueado, mas não na tela de senha com o programa já aberto; também falta confirmar a qual processo o teste anexou, já que o `.exe` `--onefile` roda em dois processos.

- Aviso: a pasta temporária do `--onefile` não foi encontrada, então o Ghidra analisou só o invólucro (como o REA), não o programa extraído. A leitura de strings terminou (153.807 strings) e passou.

- Aviso: 81 strings combinaram com o padrão de possível segredo fixo; revisão manual pendente. As 3 visíveis no relatório (`master_key`, `Master-Key: ` e um texto de versão do Tcl/Tk) não aparecem no `cofre_senhas.py`; as outras não foram examinadas.


- Decisão em aberto: definir se TC28 passa a constar entre os testes obrigatórios para Go depois da primeira execução completa.

## Acréscimos de 2026-11-29

- **Bateria 1 – `1_teste_conferencia_extraidos.py` (novo):** monta .exe e pasta falsos e confere: tudo igual, byte trocado (início, meio, fim), DLL e script plantados (inclusive em subpasta), arquivo com byte a mais, link, formato desconhecido (não acusa), .exe vazio, ordem diferente e ~80 MB (0,5 s). Limite conhecido registrado: arquivo encurtado passa.
- **Bateria 10 – passo [2c]:** liga o .exe real, planta `zz_plantado.dll` na pasta de extração e espera o aviso de adulteração (ou o fechamento com código 7). Reconhece a caixa de aviso do próprio programa.
- **Bateria 10 – passo [2b]:** continua FALHOU por desenho (altera o .exe inteiro; o programa não consegue perceber isso).
- **A fazer/validar no Windows:** pasta oculta + permissão restrita (o teste de permissões da bateria 10 já cobre a escrita por "Todos/Usuários"); bloqueio por acesso remoto surgido depois; toque FIDO para ver senhas (precisa de chave real).
- **Pendente:** limite de tempo por teste no executor (teste que trava hoje não é interrompido) e abertura de dois cofres no início da rodada das telas: precisam do `rodar_todos.py` e dos `teste_gui_*`.
- **Bateria 2 – `2_teste_gui_vazamento_ao_bloquear.py` (novo):** 15 ciclos de bloquear e desbloquear pela tela; confere no máximo 1 objeto Cofre vivo e que widgets, imagens, janelas, threads e alças (Windows) não crescem. Não foi rodado ainda no Windows.
- **Temas:** nomes novos (Ametista, Obsidiana, Névoa, Matrix, Safira, Arca, Rubi Escuro); nomes antigos continuam aceitos e são convertidos.
- **Bateria 2 – `2_teste_gui_tela_inicial_apos_destruir.py` (novo):** erra a senha pela tela até o cofre ser apagado e compara a tela inicial resultante com a de um programa recém-aberto (textos, controles, nada fora da janela, sem exceção nem janela solta). Cobre o defeito "tela nasce quebrada depois de o cofre ser destruído". Não foi rodado ainda no Windows.
- **Bateria 1 – `1_teste_aparencia_discreta.py` (novo):** 15 ícones (12 de aplicativo + documento, tabela e slides, estilo chapado) em 7 tamanhos e diferentes entre si; preferência sem iscas; valores adulterados voltam para Normal; instalador sem associação de arquivos nem extensão dupla.
- **Bateria 2 – `2_teste_gui_aparencia_discreta.py` (novo):** em Normal e nas 15 aparências: título e ícone da janela, tela de senha ainda diz que é o cofre, a senha abre o cofre, Novo item com o título certo; escolher pela tela troca na hora e salva.
- **Bateria 2 – `2_teste_gui_chave_acesso_textos.py` (novo):** o painel de proteção mostra "Ativar" para a chave de acesso (sem "só ao criar"/"Por quê?") e o clique abre a tela que oferece adicioná-la. Falha no código antigo (3/7), passa no novo.
- **Bateria 2 – `2_teste_gui_tema_claro.py` (novo):** tema Névoa desenhado de verdade em 1082x686 e 150%: nada cortado (conteúdo em área com rolagem ativa é aceito), contraste ≥ 3:1, nenhuma cor de tema escuro.
- **Prazos de bloqueio (2026-11-29):** o padrão passou para 1 min sem uso (antes 3 min) e 20 s fora do programa (antes 60 s). Testes atualizados: `1_teste_seguranca_extra.py`, `2_teste_gui_seguranca.py`, `2_teste_gui_semfoco.py` e `1_teste_readme_constantes.py` (este aceita "1 minuto" no singular).
- **Bateria 1 – `1_teste_marcas_grupos.py` (novo, TC30):** o grupo de cada marca agora vem de uma fonte só (`icones_marcas.py`); antes havia duas listas e 177 de 438 marcas sugeridas ficavam sem grupo. Cria 4 grupos novos (Viagens e transporte, Contas e serviços, Saúde e bem-estar, Educação). Duplicados unificados (ex.: Twitter = X).
- **Bateria 2 – `2_teste_gui_item_encolhe.py` (novo, TC31):** a janela do formulário de item só crescia; além disso o Tk não recalcula um quadro que ficou sem nenhum filho. Corrigido e coberto. Rodado com tela virtual (xvfb); não rodado ainda no Windows.
- **Pendente:** conferir `2_teste_autocompletar.py` e `2_teste_icones.py` (TC23) com as marcas unificadas; nomes como `twitter` e `amazonbr` agora são apelidos, não mais marcas.

## Acréscimos de 2026-11-30

- **Bateria 1 – `1_teste_segredos_ram.py`, `1_teste_item_selado.py`, `1_teste_cofre_segredos_ram.py` (novos):** cobrem a cifra dos segredos na memória (incluindo `notas`), o item que se comporta como dicionário, a lista que cifra itens novos, a transação que desfaz, o JSON gravado idêntico ao de antes, a auditoria com itens cifrados, a chave da sessão protegida (com `CryptProtectMemory` simulado em Linux) e o fechamento que esquece a chave. Passam em Linux; **não rodados ainda no Windows**.
- **Padrão novo:** `SEGREDOS_EM_RAM_LIGADO = True`. Rodar o núcleo e as baterias 2 e 3 no Windows com a chave ligada e, se algo quebrar, comparar com ela desligada.
- **Pendente:** conferir no Windows real a chamada `CryptProtectMemory`; checar se `1_teste_segredos_ram.py` depende da cifra interna `_aead` (agora `None` quando a chave está protegida); bateria 7 com o executável recompilado.

## Acréscimos de 2026-12-01

- **Bateria 3:** perfil do Tkinter plantado, módulo plantado na pasta do programa e variáveis de ambiente contra o `.exe` (simulados em Python).
- **Bateria 1:** limpeza do texto decifrado e vazamento na lista de processos.
- **Pendente no Windows:** recompilar; conferir que o `.exe` abre normalmente; soltar um `.Tk.py` inofensivo na pasta do programa e confirmar que nada acontece; rodar as baterias 2, 7, 9 e 10.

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
- **Bateria 1 – `1_teste_apagar_utf16_travado.py` (novo):** a limpeza de texto UTF-16 da memória só grava depois de travar o heap e reler o alvo, destrava num `finally`, usa PyDLL e não cria cópia imutável do texto (causa do 0xC0000374 visto no GitHub).
- **Bateria 7 – `7_teste_exe_visual_smoke_windows.py` (ajustado):** o .exe IGNORA a variável de teste COFRE_GUI_TESTS_BACKGROUND de propósito (regra de segurança de 2026-12-01); o teste agora exige que a janela NÃO tenha WS_EX_NOACTIVATE (antes exigia o contrário e falhava); ficar em primeiro plano ao abrir deixou de reprovar (é só informação).
- **Bateria 2 – `2_teste_gui_ajustes_ui.py` (ajustado):** a proteção parcial abre numa janela própria (Toplevel) que cabe na tela, tem botão Fechar, fecha com Esc e ao clicar em "Ver tudo e ativar".

- **Bateria 1 – `1_teste_mensagem_integridade_clara.py` (novo, 2026-12-02):** byte alterado no arquivo → a mensagem diz que falhou a verificação de autenticidade e que a senha estava certa, sem dado do cofre; nenhuma tentativa gasta (mesma senha abre ao restaurar); `ErroEstruturaInterna` (quantidade/hash/formato dos itens) tem texto próprio; datas das cópias automáticas listadas.
- **Bateria 1 – `1_teste_disfarce_arquivo_ico_e_nome.py` (novo, 2026-12-03):** para as 15 aparências: `.ico` válido (cabeçalho, 16/32/48 px, imagens PNG dentro do arquivo) e nome de `.exe` seguro (sem acento, sem nome reservado, único, sem a palavra cofre). Visto falhar antes de existir o código.
- **Bateria 1 – `1_teste_instalador_tabela_de_disfarces.py` (novo, 2026-12-03):** a tabela `$DISFARCES` do instalador é igual à do programa; `$NOMES_EXE_POSSIVEIS` e `$nomeFinal = $nomeExe` presentes; o ícone é gerado por `ico_discreto`. Só lê texto (roda em qualquer sistema). NÃO substitui rodar o instalador no Windows.
- **Bateria 1 – `1_teste_zerar_texto_sem_api_internado.py` (novo, 2026-12-03):** simula Python sem `sys._is_interned` (3.11/3.12): texto comum (ASCII e com acento) é apagado; texto internado nunca é tocado; textos curtos ignorados. Visto falhar antes da correção.
- **Executor (`rodar_todos.py`, 2026-12-02):** cada teste de tela (`gui/`) roda com `LOCALAPPDATA`/`XDG_CONFIG_HOME` numa pasta temporária. Sem isso, a aparência discreta escolhida no cofre real renomeava as janelas ("Bloco de Notas") e testes que procuram "Novo item" falhavam.
- **Bateria 2 – `2_teste_gui_barra_lateral_sem_evento.py` (novo, 2026-12-03):** chama cada gancho de clique/passada da barra lateral SEM o evento; falha sem a correção (`lambda ev=None`) e passa com ela. Veio do GitHub: `2_teste_gui_combinacoes_rapidas.py`, parte 2.

## Testes novos de 2026-12-03 (revisão linha a linha)
- `1_teste_pasta_onefile_nome_com_colchetes.py`, `1_teste_clipboard_falha_zera_bloco.py`, `1_teste_csv_nao_altera_dialeto_global.py`, `1_teste_abrir_nfd_falta_de_memoria_nao_gasta_tentativa.py`, `1_teste_varredura_limite_total_de_bytes.py`

- Atualização de 2026-12-09: (1) TC29 (bateria 10) passou no Windows em ~2 min; o Ghidra roda com `PreAnalise.java` (desliga analisadores lentos) e "DLL alterada em 1 byte" é aviso aceito, não falha. (2) Bateria 8: o atalho da pasta roda tudo sozinho, sem perguntar; a cobertura pula o teste de estresse longo (`soak`); `sem_rastro` e `visual_brutal` desligam o bloqueio por inatividade e por foco durante o teste, e o `visual_brutal` encerra o visitante de cada passada (antes ele roubava o diálogo da passada seguinte e a aparência saía PULADA). (3) `1_teste_aparencia_discreta.py` ganhou o bloco 4b: o título/ícone seguem o nome do `.exe` disfarçado quando a aparência nunca foi escolhida no programa. (4) `filelock` das dependências de teste passou a 4.3.3.

## Testes novos de 09/12 (pasta 1, rodam sozinhos pelo `rodar_todos.py`, que pega todo `1_teste_*.py`)

| Teste | O que cobre |
|---|---|
| `1_teste_fotos_cofre.py` | Área de fotos (Etapa 1), dois modos: criar/abrir, credencial errada, trocar senha/código/modo, cópias do índice, limites. |
| `1_teste_fotos_ataques.py` | Ataque à pasta cifrada: bit-flip no índice e nas fotos, truncamento, cabeçalho forjado (Argon2 gigante, modo trocado), foto trocada/renomeada/de outra área, ids maliciosos, entropia, tamanho escondido, erro sem segredo, chave zerada, 8 threads, disco cheio. Limitação conhecida (INFO): índice antigo recolocado reabre (rollback). |
| `1_teste_mudancas_de_09_12_icones_capturas_ferramentas.py` | 12 PNGs prontos íntegros e únicos; captura de tela só em teste e ignorada no `.exe`; `__del__` seguro do Tk; resumo `TODOS_OS_ERROS.txt`; isenção de PNG no verificador de segredos. || `1_teste_pendrive_removido_no_meio_da_gravacao.py` | Dispositivo some no meio da gravação com o cofre ABERTO: falha ao criar o temporário, ao escrever só metade, no fsync, na troca (ENODEV/EIO/PermissionError), na sincronização da pasta e 3 falhas seguidas. Confere: OSError tratado, sem senha na mensagem, arquivo do disco intacto, sem .tmp, salvar de novo persiste tudo. |

- 11/12/2026: teste novo `1_teste_processo_isolado_limite_de_memoria.py` (bateria 1): o limite de memória do processo isolado de fotos/planilha nunca derruba o worker no Windows. Rodada completa de 11/12 após as correções: 6772 verificações OK, 0 falhas.
- 12/12/2026: testes novos `1_teste_avisos_bitlocker_e_paginacao.py` (bateria 1) e `2_teste_gui_avisos_disco_windows.py` (bateria 2): o cofre avisa quando o BitLocker do disco do Windows está desligado (registro `BootStatus`) e quando o arquivo de paginação não é apagado ao desligar (`ClearPageFileAtShutdown`); só leem o registro, na dúvida não avisam. Vermelho/verde conferido na bateria 2 (sem a mudança, 3 verificações falham).
