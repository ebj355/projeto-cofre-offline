# Guia técnico para ler o código

Este guia ajuda quem vai ler, manter ou testar a implementação da **Arca**, produto da **Arca Sistemas**. O programa foi mantido intencionalmente em um único arquivo, `cofre_senhas.py`; por isso, as partes são organizadas por seções e funções, não por módulos separados.

O objetivo é mostrar por onde começar, qual parte é responsável por cada assunto e como os fluxos principais se conectam. Não é uma lista de cada função auxiliar: detalhes locais continuam documentados nas docstrings e nos comentários junto ao código.

## Por onde começar

Uma leitura útil, sem precisar percorrer o arquivo inteiro em ordem:

1. Leia a docstring no início de `cofre_senhas.py` para conhecer os limites e os principais recursos.
2. Procure `main()` no fim do arquivo e veja a criação de `App` e a preparação do ambiente.
3. Leia a docstring e o `__init__` de `App` para entender o estado da interface.
4. Leia a classe `Cofre`, começando por `criar()`, `abrir()`, `salvar()`, `transacao()` e `fechar()`.
5. Volte às seções auxiliares chamadas por esses métodos, como derivação de chaves, leitura do cabeçalho, serialização, gravação e cópias.
6. Para entender uma ação da interface, procure o método correspondente de `App` e siga as chamadas até `Cofre` ou até o helper de importação.

No VS Code, `Ctrl+Shift+F` localiza um nome de função ou classe; o painel **Estrutura** e o comando **Ir para definição** ajudam a navegar sem depender de números de linha.

## Mapa do arquivo

> Prefere figuras? Veja [`DIAGRAMAS_DO_FUNCIONAMENTO.md`](DIAGRAMAS_DO_FUNCIONAMENTO.md): 12 diagramas (arquitetura, hierarquia de chaves, formato do arquivo, abrir, salvar, vigias, segredos na RAM, instalador, proteção do .exe, fotos, testes, ameaças).

Os títulos das seções no próprio `cofre_senhas.py` são os pontos de referência. Os nomes abaixo são bons termos para busca:

| Parte | Responsabilidade | Símbolos para localizar |
|---|---|---|
| Inicialização e configuração | Importações, dependências, detecção do Windows e constantes gerais. | `EH_WINDOWS`, `ARQUIVO_PADRAO`, `MIN_SENHA` |
| Formato e criptografia | Versões do arquivo, parâmetros, derivação e combinação de chaves, cifragem e decifragem. | `MAGIC`, `HEADER_FMT5`, `derivar_chave()`, `_embrulhar()`, `_desembrulhar()`, `_subchaves()`, `_decifrar_dados()` |
| Integridade e armazenamento | Leitura do cabeçalho, escrita atômica, travas, cópias de segurança, recuperação e erros de arquivo. | `_ler_cabecalho()`, `_gravar_atomico()`, `_trava_gravacao()`, `_rodar_copias()`, `restaurar_copia()` |
| Proteções e fatores do Windows | Proteção do processo, identidade do computador, segredo local, FIDO2, impressão e área de transferência. | `blindar_processo()`, `identidades_do_pc()`, `segredo_local()`, `fido_obter()`, `copiar_seguro_windows()` |
| Senhas e diagnósticos | Geração e avaliação de senhas, auditoria opcional, erros e diagnóstico cifrado (registros de 157 bytes, selados com a chave pública do cofre). | `gerar_senha()`, `gerar_frase()`, `avaliar_forca()`, `auditar_cofre()`, `diag_registrar()`, `DIAG_REG`, `DIAG_MAX` |
| Modelo dos itens e importação | Campos do registro, validação, leitura e conferência de CSV/Excel. | `CAMPOS`, `CAMPOS_SECRETOS`, `ROTULOS`, `novo_item()`, `ler_planilha()`, `sanear_registros()`, `classificar_importacao()` |
| Objeto do cofre | Estado aberto em memória, fatores de desbloqueio, tentativas, transações e persistência. | `class Cofre`, `Cofre.criar()`, `Cofre.abrir()`, `Cofre.salvar()`, `Cofre.transacao()`, `Cofre.fechar()` |
| Aparência e componentes | Tema, controles, lista de marcas, ícones locais e sugestões offline do campo Serviço. | `aplicar_tema()`, `_Tela`, `BarraLateral`, `ListaContas`, `PainelForca`, `icones_marcas.py` (`MARCAS`, `ALIASES`, `AutocompletarMarcas`), aparência discreta (`APARENCIAS_DISCRETAS`, `icone_discreto`, `fotos_discretas` em `icones_marcas.py`; `_carregar_aparencia_discreta`, `_titulo_da_janela`, `App._aplicar_aparencia_discreta`, `App.dialogo_aparencia_discreta` em `cofre_senhas.py`) |
| Interface e ações | Telas, diálogos, eventos, ações sobre itens, bloqueio e coordenação com o cofre. | `class App`, `tela_criar()`, `tela_desbloqueio()`, `tela_principal()`, `dialogo_registro()`, `importar()` |
| Inicialização do programa | Modo consulta, preparação das proteções e início do laço da interface. | `_so_com_escrita()`, `main()`, `root.mainloop()` |

Alguns assuntos aparecem em mais de uma seção. Por exemplo, a interface solicita uma operação FIDO2, mas as rotinas de comunicação com a chave física ficam nos helpers FIDO2; a interface não deve implementar a criptografia por conta própria.

## Como as partes se relacionam

- **`App` é a camada de interface.** Recebe ações, apresenta mensagens e telas e chama as operações do objeto `Cofre`. Não é o formato do arquivo nem a autoridade criptográfica.
- **`Cofre` é o objeto de domínio aberto.** Mantém os registros e metadados em memória e controla desbloqueio, fatores, tentativas, transações e salvamento.
- **Os helpers de módulo fazem tarefas específicas.** Exemplos: validar um cabeçalho, derivar uma chave, ler uma planilha ou gravar um arquivo de forma atômica. Eles são usados pelo `Cofre`, pela interface ou por ambos.
- **Os testes exercitam esses caminhos.** Os testes do motor verificam o comportamento sem depender das telas; os testes de interface verificam a integração com Tk e as ações visíveis.

O fluxo normal de dados é: a interface solicita uma ação → o objeto `Cofre` altera ou consulta o estado → os helpers validam, cifram ou persistem quando necessário → a interface apresenta o resultado. Falhas de gravação devem ser tratadas sem deixar uma alteração recusada como se estivesse salva.

## Fluxos principais

### Criar um cofre

`App.tela_criar()` coleta as escolhas na interface e chama `Cofre.criar()`. O objeto cria a chave interna, configura os fatores escolhidos e salva o primeiro arquivo. A persistência passa pelo mesmo caminho de cifragem e gravação usado nas alterações posteriores.

Depois de mostrar a chave de acesso (quando existe) e abrir a tela principal, `App._autorizar_primeiro_pc_na_criacao()` autoriza o computador atual (`Cofre.pc_adicionar()`). Em seguida, se `unidade_disco_fixo(_caminho_cofre)` disser que o cofre está num disco fixo do Windows (`GetDriveTypeW` == `DRIVE_FIXED`), chama direto `Cofre.definir_pcs_multiplos(False)` (trava em 1 PC, sem perguntar); senão (pendrive ou tipo de unidade indeterminado) pergunta se há mais computadores (`_perguntar_mais_computadores()` e `Cofre.definir_pcs_multiplos()`) como antes. Depois mostra o código de recuperação. Se algo falhar ou o código não for confirmado, a função desfaz a mudança (`restaurar_pc()`) e o cofre continua válido, sem a exigência. A variável de ambiente `COFRE_SEM_VERIFICACAO_INICIAL=1` pula esse passo e a verificação de integridade ao entrar; ela existe para os testes de interface.

### Abrir um cofre

`App.tela_desbloqueio()` coleta os fatores e chama `Cofre.abrir()`. O método valida o formato e os fatores necessários, verifica o cabeçalho, deriva ou combina as chaves, abre a chave interna e decifra os dados. Em seguida, valida e prepara os registros para uso.

Depois que a tela principal abre, `App.verificar_integridade_cofre(automatica=True)` mostra a tela de integridade do arquivo principal e das cópias `.bak` (dados vindos de `Cofre.verificar_estado_arquivos()`). Ela só lê; uma falha na conferência é registrada com `diag_registrar()` e nunca impede o uso. Em seguida roda `_alerta_invasao()`.

Nem todo erro significa senha incorreta. O código distingue, entre outros casos, fator ausente ou malformado, computador não autorizado, memória insuficiente, arquivo danificado e senha incorreta. Ao alterar a lógica de tentativas ou recuperação, preserve essas distinções e confira os testes do motor.

### Salvar alterações

As ações da interface usam `App._salvar()` ou `App._transacao()`. A transação coordena a mudança e o salvamento; se a gravação falhar, `Cofre.transacao()` restaura o estado anterior em memória. `Cofre.salvar()` delega a gravação serializada e cifrada, com verificação de conflito, trava, cópia de segurança e substituição atômica.

### Importar uma planilha

`App.importar()` chama `ler_planilha()` para ler e validar o arquivo. A interface classifica os registros como novos, iguais ou conflitantes, mostra uma prévia e só altera o cofre depois da confirmação. Para entender esse fluxo, siga também `varrer_planilha()`, `sanear_registros()` e `classificar_importacao()`.

## Ao alterar o código

- **Novo campo de item:** confira `CAMPOS`, `CAMPOS_SECRETOS` quando aplicável, `ROTULOS`, `novo_item()`, o formulário/detalhe da interface, o mapeamento de importação e os testes afetados. Não presuma que adicionar o nome a uma constante atualiza todas as telas ou os formatos de entrada.
- **Criptografia ou formato do arquivo:** siga as constantes de versão e os métodos de `Cofre`; mantenha compatibilidade e restauração de cópias testadas. Não altere o formato com base apenas na aparência do cabeçalho.
- **Ação da interface:** mantenha validação e persistência no caminho existente (`Cofre` e helpers), com mensagens claras para falhas; não grave diretamente fora do fluxo de salvamento.
- **Dependências:** confira os arquivos de requisitos e as instruções de instalação/teste antes de adicionar uma biblioteca.
- **Regressão:** use `testes/COMO_RODAR_OS_TESTES.md` para selecionar a bateria apropriada. Comece pelos testes do motor para regras do cofre e pelos testes de telas para comportamento da interface. A pasta `8_TESTE_extras_atalho_proprio` reúne os testes de integridade ao entrar e o visual bruto, que o `2 - TESTAR TUDO` roda depois das baterias 1 a 7. A pasta `9_TESTE_rea` guarda a análise estática do `.exe` compilado com o REA, e a `10_TESTE_depuracao` guarda a bateria de depuração do `.exe` compilado (anti-depurador e leitura com o Ghidra), a última.

- **Achar código sem abrir o arquivo inteiro (`cofre_senhas.py` tem ~900 KB):** use o mapa `trail`. Sabe o nome: `trail grep "def nome"` e `trail callers NOME`. Não sabe: `trail ask "palavras que existem no código"` (use "bloquear", não "bloqueado") e `trail map` para a visão geral. Sem o comando, `.trail\cache\cofre_senhas.md` serve para `grep`. Depois de mudar código, rode `4 - ATUALIZAR MAPA DO CODIGO - trail.bat` e confira se as linhas citadas em documentação ainda batem. `.trail\learnings\` guarda o que sessões anteriores decidiram e descartaram.

Antes de editar uma função, leia sua docstring, os helpers chamados e os testes que a exercitam. Os nomes com `_` indicam detalhes internos por convenção, não uma API estável.

## Até onde esta documentação vai

Este guia é um mapa de orientação, não uma especificação completa de cada helper, algoritmo ou evento gráfico. As regras detalhadas devem ser confirmadas no código e nos testes correspondentes. A documentação voltada a quem usa o cofre continua no [MANUAL_COMPLETO.md](./MANUAL_COMPLETO.md), e a visão geral está no [README.md](../README.md).

## Proteções do .exe compilado (novidades de 2026-11-29)

Todas ficam em `cofre_senhas.py` e só agem no `.exe` do Windows (no Python normal não fazem nada). Símbolos para buscar:

| Assunto | Símbolos | O que faz |
|---|---|---|
| Conferência dos arquivos extraídos | `conferir_arquivos_extraidos()`, `_conferir_pasta_contra_exe()`, `_achar_arquivo_no_exe()`, `_pasta_onefile_extraida()`, `_exe_original()`, `ESTADO_ARQUIVOS_EXTRAIDOS` | Roda no início do módulo, antes de carregar as bibliotecas: compara cada arquivo de código da pasta `CofreSenhas_em_uso_...` com o conteúdo do próprio `.exe`. Diferença = aviso e `sys.exit(7)`. Não conseguir conferir = abre e avisa em "Verificar integridade". Limites estão no comentário do bloco. |
| Arquivos travados | `_travar_arquivos_extraidos()` | Mantém abertos (só leitura para os outros) os arquivos extraídos e a pasta: ninguém apaga, renomeia ou escreve neles enquanto o programa roda. |
| Pasta temporária oculta e restrita | `ocultar_pasta_onefile()`, `_restringir_pasta_ao_dono()`, `ESTADO_PASTA_ONEFILE` | Oculta+Sistema, confere de volta e deixa a permissão só para o SISTEMA e o dono. A pasta é achada de forma exata, nunca "a mais recente". |
| Acesso remoto durante o uso | `acesso_remoto_atual()`, `REMOTOS_ACEITOS`, vigia em `_vigiar_sistema` | Remoto que surgir depois de abrir o cofre bloqueia e apaga as chaves. O que já existia ao abrir (e foi aceito) não bloqueia. |
| FIDO para ver senhas | `Cofre.confere_fido()`, `App._exige_fido_para_ver()`, `App._confirmar_fido()`, `meta["revelar_com_fido"]` | Opção em "Proteção extra": exige o toque na chave para ver ou copiar (vale 30 s). Entra em `_liberar_protegido()`. |
| Depurador na tela de senha | vigia do `App` | Checagem a cada 2 s, mesmo com o cofre fechado. |

Limites que não mudam: um `.exe` trocado por inteiro leva a conferência junto (vale o código anotado em papel); arquivo encurtado (pedaço do original) passa na conferência; vírus com poder de administrador controla o Windows. Testes: `1_teste_conferencia_extraidos.py` (bateria 1) e os passos [2], [2b] e [2c] da bateria 10 (`10_teste_blindagem_dinamica.py`). O executor `rodar_todos.py` encerra teste parado há 600 s.

## Engenharia reversa defensiva (novidades de 2026-11-30)

Reforços pedidos pelo dono, por cima do que a tabela anterior já cobre (`ambiente_suspeito()` etc.). Detalhe e limites de cada um: `MODELO_DE_AMEACAS.md`, adendo 28. Também só agem no `.exe` do Windows, salvo onde indicado.

| Assunto | Símbolos | O que faz |
|---|---|---|
| Ofuscação de strings sensíveis | `_CHAVE_OFUSCACAO`, `_desof()`, `_FERRAMENTAS_ESPIAS_OFUSC`, `_ACESSO_REMOTO_OFUSC`, `_PREFIXOS_ESPIOES_OFUSC`, `MSG_DEPURADOR_*` | As listas de depuradores/dumpers e de acesso remoto, e as mensagens de erro do depurador, ficam cifradas (XOR + base64) no arquivo; só viram texto normal em memória, na hora de usar. Não é criptografia de segurança (a chave está ao lado); só atrapalha uma varredura estática de texto (Ghidra "strings"). |
| Depurador checado dentro do motor, não só na tela | `AmbienteSuspeito`, `Cofre.abrir()`, `Cofre.criar()` | `ambiente_suspeito()` roda de novo, internamente, no início das duas funções que mexem com a senha/chave — não só antes de chamá-las pela tela. Se disparar, levanta `AmbienteSuspeito`, pega pela tela (`tela_desbloqueio`, `tela_criar`) e reage como o caso já existente (`App._invasao_em_andamento()`). |
| Timing check | `tempo_suspeito()`, `_tempo_de_um_calculo_fixo()`, `_VOLTAS_TEMPO_CHECK`, `_LIMIAR_TEMPO_SUSPEITO_S` | Mede quanto tempo um laço fixo e repetitivo leva, a cada ~2 s junto com `ambiente_suspeito()` (`App._vigiar_sistema`). Uma pausa de depurador no meio do cálculo faz o tempo disparar; só age depois de 2 voltas seguidas acima do limiar (`App._atrasos_tempo_seguidos`), para não reagir a uma máquina só momentaneamente ocupada. |
| Anti-dump de memória (`VirtualLock`) | `Cofre.dek` (property), `Cofre._ks` (property), `_trancar_na_ram()`, `_destrancar_na_ram()`, `_endereco_bytes()` | A DEK e a `_ks` (chave derivada da senha) são travadas na RAM pelo Windows sempre que seu valor muda, para não serem jogadas ao `pagefile.sys`/hibernação por falta de memória livre enquanto estão em uso. `zerar_objeto()` continua sendo quem sobrescreve com zeros quando elas deixam de ser usadas. |
| Watchdog em thread separada | `App._watchdog_seguranca()`, `App._parar_watchdog()`, `App._watchdog_resultado`, `WATCHDOG_PERIODO_S`, `WATCHDOG_TRAVADO_S` | Thread à parte do laço do Tkinter, revalidando `ambiente_suspeito()`/`tempo_suspeito()` sozinha a cada 3 s e conferindo se o laço principal (`App._ultimo_tique`) parou de bater por mais de 12 s. Nunca mexe em widgets (não é thread-safe); só grava o motivo, e quem reage é sempre o laço principal, no próximo tique. |
| Detecção de Wine | `ambiente_wine_suspeito()`, `MSG_WINE` | Wine roda o `.exe` fora de qualquer VM, escapando das checagens de VM/sandbox. Três sinais independentes (export `wine_get_version` da ntdll; variáveis `WINEPREFIX`/`WINELOADERNOEXEC`; chave de registro `Software\\Wine`). Integrada nos 5 pontos que já usam `ambiente_analise_suspeito()` (criar/abrir cofre, watchdog, `App._vigiar_sistema`, `main()`). |
| Isca / honeypot anti-RE | `_desbloquear_recuperacao_tecnica()`, `_ISCAS_ANTI_RE`, `DIAG_ISCA` | Função que NADA no fluxo real chama; no `.exe` decompilado parece um "atalho técnico de recuperação" que daria acesso sem senha (chamariz para quem faz RE). Se executada (binário instrumentado para desviar o fluxo até ela), registra `DIAG_ISCA` e devolve `False` — NUNCA concede acesso e NUNCA autodestrói (autodestruição só por tentativas de senha). Mantida alcançável por `_ISCAS_ANTI_RE` para o compilador não a remover. Teste: `1_teste_iscas.py`. |

Limite comum a tudo isto, para não repetir internamente: nenhum item acima é à prova de um depurador nativo pausando o PROCESSO inteiro (todas as threads juntas); o ganho real é contra quem desativa as defesas uma de cada vez, ou usa uma ferramenta que suspende só uma thread. Testes: ainda nenhuma bateria automatizada dedicada (lacuna registrada no adendo 28 do modelo de ameaças).

## Segredos cifrados na memória (novidades de 2026-11-30)

Com o cofre aberto, os campos secretos dos itens ficam cifrados na RAM. O resto do programa continua tratando cada item como um dicionário comum. Todos os símbolos estão em `cofre_senhas.py`, perto da classe `Cofre`.

| Símbolo | Para que serve |
|---|---|
| `SEGREDOS_EM_RAM_LIGADO` | Liga/desliga (padrão `True`). `False` = tudo em texto na memória, como antes. |
| `SegredosEmRAM` | `selar()`, `abrir()`, `selar_item()`, `campo()`, `fechar()`. Cifra campo a campo (ChaCha20-Poly1305), amarrado ao item e ao campo. `_cifra()` entrega a cifra só durante o uso. |
| `_crypt_memoria(buf, proteger)` | Chama `CryptProtectMemory` / `CryptUnprotectMemory` no buffer da chave da sessão (`SegredosEmRAM._buf`). Devolve `False` fora do Windows ou se falhar. |
| `ItemSelado(dict)` | Item com os campos de `CAMPOS_CIFRADOS_RAM` cifrados. Ler `item["senha"]` devolve o texto; escrever cifra de novo; `repr` mostra `<cifrado>`; `copy()` mantém cifrado; `como_texto()` devolve texto; não aceita pickle. |
| `ListaSelada(list)` | É o `Cofre.registros`. Todo item que entra (`append`, `insert`, `extend`, `+=`, `[i]=`, `[:]=`) vira `ItemSelado`. |
| `CAMPOS_SECRETOS` x `CAMPOS_CIFRADOS_RAM` | O primeiro é o que a interface esconde e protege; o segundo é o que fica cifrado na RAM (os mesmos mais `notas`). |
| `tem_valor(item, campo)` | Diz se o campo está preenchido, sem decifrar. |
| `_digest_senha(v)` | HMAC da senha, usado por `auditar_cofre()` para achar repetidas sem mapa de senhas em texto. |

Onde entra no `Cofre`: `__init__` (cria a sessão e a `ListaSelada`, apaga o texto original dos segredos), `transacao()` (a cópia profunda mantém tudo cifrado) e `fechar()` (não decifra nada para limpar; fecha a sessão e zera a chave).

**Ao mexer nisto:** quem precisa só de saber se um campo existe usa `tem_valor`. Quem precisa do texto lê `item["campo"]` e solta o valor logo. Não faça `dict(item)` em massa nem guarde várias senhas em texto numa estrutura. Testes: bateria 1 (`1_teste_segredos_ram.py`, `1_teste_item_selado.py`, `1_teste_cofre_segredos_ram.py`). Ainda não rodados no Windows real. Decisões e limites: adendo 29 do `MODELO_DE_AMEACAS.md`.

## Revisão de 2026-12-01

- `_variavel_de_teste()`: único jeito de ler variável que desliga proteção; devolve `None` no `.exe`.
- Depois de importar o Tkinter: `tk.Tk.readprofile` desligado e `TCLLIBPATH` retirada. Não remover.
- `_tirar_pastas_inseguras_da_importacao()`: no `.exe`, tira de `sys.path` a pasta do programa e a atual.
- `_pasta_onefile_extraida()` usa `__file__` ou o PID; não lê variável de ambiente.
- `_tipo_pe32()`: o molde `ctypes` é criado uma vez só (criar por chamada vazava memória).
- `_decifrar_dados` e `_json_do_cofre` zeram com `permitir_compartilhado=True` (sem isso a limpeza era recusada).

## Revisão de 2026-12-01 (noite)
| Símbolo | Para que serve |
|---|---|
| `nome_visivel(texto)` | Recusa nome sem letra, número, pontuação ou símbolo visível (`_INVISIVEIS`). Usado no formulário, em `_pedir_nome`, `_valor_pessoa` e na importação. |
| `_abrir_popover_protecao` / `_fechar_popover_protecao` | Quadro flutuante com os detalhes de "Proteção parcial"; não mexe na barra lateral. |
| `_seta_pagina()` | Setas pequenas da paginação da barra lateral. |
| `_encaixar_colunas_na_largura()` | Empilha colunas quando a tela é estreita (criar cofre em 1024x768). |
| `_formulario_item` | Impede dois formulários "Novo item"/"Editar" ao mesmo tempo. |
| `_montando_tela` + `_publicar_tela(forcar)` | A garantia não publica a tela no meio da montagem. |
| `_assentar_por_baixo(novo, antigo)` | A tela nova termina atrás da antiga, no tamanho final; só então a antiga sai. |
| `_congelar_pintura()` | `LockWindowUpdate` no Windows durante a troca de tela (contador aninhável). |
| `_opaca_quando_pintada()` | Diálogo nasce transparente e fica opaco depois de pintado. |
| `versao_dados` | Contador em `Cofre`; chave do detalhe sem segredos. |
| `varrer_memoria_tcl(interp)` | Sobrescreve blocos livres do alocador do Tcl ao bloquear (chama comando pelo nome, sem `eval`). |
| `_zerar_texto_do_clipboard()` | Zera o texto da área de transferência antes de esvaziá-la. |
| `varrer_pilha_livre()` | Zera a pilha livre da thread (Windows x64). **Desligada de propósito:** o diagnóstico de 2026-12-02 mostrou que as cópias ficam no heap, não na pilha. |
| `varrer_heap_windows()` | Zera blocos livres do heap padrão do processo (Windows) ao limpar a área de transferência e ao bloquear. |
| `apagar_texto_utf16_na_memoria(texto)` | Procura o texto copiado em UTF-16 na memória gravável do processo e o zera (Windows; só via Read/WriteProcessMemory). Cada ocorrência é regravada só com o heap travado (`HeapLock`), depois de reler e conferir o texto, via `PyDLL` (sem soltar o GIL). |
| `ErroEstruturaInterna` | `ValueError` com texto da causa (quantidade/conteúdo de itens ou formato) quando os dados decifram mas a estrutura interna não confere; `Cofre.abrir` o transforma em `ArquivoCorrompido` com a causa. |
| `_datas_das_copias(caminho)` | Texto com data e hora de cada cópia automática (`.bak1`…`.bak5`) para a tela de arquivo danificado. |
| `_oferecer_restauracao(motivo)` | Tela de arquivo danificado: O QUE ACONTECEU / O QUE FOI PRESERVADO / CÓPIAS AUTOMÁTICAS; oferece restaurar a mais recente. |
| `APARENCIAS_DISCRETAS` (`icones_marcas.py`) | 15 aparências (12 de aplicativo + Documento de Texto, Informações do Sistema, Apresentação de Slides); a posição na lista é o número salvo. 12 ícones são PNGs prontos em `ICONES_PRONTOS` (`_icone_pronto`); PDF, Documento e Slides saem de `_desenho_discreto`. Ícones com degradê (`gr()` dentro de `_desenho_discreto`), estilo Windows 11; a 6ª é Limpeza Profunda (HD com vassoura). |
| `ico_discreto(chave)` / `nome_arquivo_discreto(chave)` (`icones_marcas.py`) | Disfarce do ARQUIVO: bytes de um `.ico` (7 tamanhos em PNG) e nome do `.exe` sem acento e sem a palavra cofre. Usados pelo instalador (tabela `$DISFARCES`, que o teste `1_teste_instalador_tabela_de_disfarces.py` mantém igual à daqui). |
| `_MASCARAS_FORMAS` / `_Tela.pintar(..., chave=)` (`cofre_senhas.py`) | Cache da cobertura por pixel de cada forma (ret, contorno, circ, anel): calculada uma vez, reaproveitada em outras cores/estados. Limite de 400 formas. |
| `BarraLateral._desenhar` | Ganchos de clique/passada do mouse são `lambda ev=None, ...`: o Tk pode chamá-los sem o evento (erro visto no GitHub em 2026-12-02). |

## Área de fotos (2026-12-10)

Três partes, em arquivos separados para o `cofre_senhas.py` não crescer e o leitor de imagens ficar longe das chaves:

| Arquivo | Responsabilidade | Símbolos para localizar |
|---|---|---|
| `fotos_cofre.py` | Formato da pasta `<cofre>.fotos`, chave própria, os dois modos (chave no cofre / senha própria + código de recuperação), cifra, índice com cópias, gravação atômica. Sem tela e sem Pillow; recebe do cofre só as funções de `Dependencias`. | `AreaFotos`, `criar_area()`, `abrir_area()`, `Dependencias` |
| `fotos_validador.py` | Regras das fotos no processo separado: confere e **recria** cada foto (Pillow) e decodifica para a tela. O lado do cofre só manda bytes e confere a resposta. | `validar_e_reconstruir()`, `decodificar_para_tela()`, `tarefa()` |
| `processo_isolado.py` | O processo separado COMUM (fotos e planilhas): linha de comando fixa, ambiente mínimo, limite de memória (Job Object/RLIMIT_AS), limite de tempo, teto de bytes na resposta, formato fixo (tamanho + JSON + bytes). | `executar()`, `rodar_worker()`, `limitar_memoria()`, `ARG_WORKER`, `ErroRecusa`, `ErroProcesso` |
| `planilha_segura.py` | Selo v2 da planilha (segredo, MAC canônico, esqueleto, registro de modelos com validade e uso único) e a leitura do `.xlsx` no processo separado (lista de nomes exatos, sem fórmulas, só a aba Senhas). | `emitir()`, `conferir()`, `ErroSelo`, `conferir_zip()`, `tarefa_planilha()`, `ler_no_processo_separado()` |
| `cofre_senhas.py` | Liga ao cofre: `meta["fotos"]` (id, contador `seq` e a chave no modo padrão ou o segredo do dois de dois), espera crescente para senha errada, autodestruição da pasta, telas; `meta["selo"]`/`meta["selo_ids"]` da planilha; leitura de arquivo comum local. | `Cofre.fotos_criar()`, `Cofre.fotos_abrir()`, `FotosEspere`, `Cofre.selo_segredo()`, `Cofre.emitir_modelo_planilha()`, `Cofre.dados_selo()`, `Cofre.consumir_modelo()`, `Cofre.invalidar_modelos()`, `_ler_planilha_isolada()`, `avisos_texto_enganoso()`, `caminho_de_rede()`, `ler_arquivo_comum()`, `pasta_de_nuvem()`, `mesma_unidade()`, `alertas_de_guarda()`, `AVISO_DEPOIS_DA_TROCA` |

- **No `.exe`:** o processo separado é o próprio programa relançado com `--cofre-processo-isolado`; o desvio fica no começo do `cofre_senhas.py`, logo depois da conferência dos arquivos extraídos e da limpeza do `sys.path`, antes das bibliotecas de cripto e da tela.
- **Ao bloquear/fechar:** `Cofre.fechar()` chama `fechar_fotos()` (a chave das fotos sai da memória) e zera a cópia da chave guardada em `meta["fotos"]`.
- **Trocar de modo** grava primeiro o lado que preserva o acesso (nunca há um instante em que nenhuma das duas formas abre as fotos).


## Revisão de 2026-12-21 (endurecimento anti-RE e correções)

- **Correção ctypes do anti-debug (`ambiente_suspeito`):** ao declarar `GetCurrentProcess.restype = HANDLE`, o pseudo-handle passou a vir como inteiro de 64 bits e `CheckRemoteDebuggerPresent` (sem `argtypes`) estourava, caindo em `MSG_DEPURADOR_INDEFINIDO` e travando `Cofre.criar()`/`Cofre.abrir()` com `AmbienteSuspeito`. Declarados `argtypes`/`restype` de `CheckRemoteDebuggerPresent` e `IsDebuggerPresent`. Reproduzido e confirmado no Windows real.
- **`zerar_objeto()` — trava simétrica:** o ramo `bytes`/ASCII agora confere 1º byte, último byte e terminador no endereço calculado ANTES de sobrescrever (o ramo com acento já fazia). Se o layout interno do CPython mudar, não bate e nada é escrito.
- **Detecção de Wine e isca/honeypot:** ver a tabela "Reforços pedidos pelo dono" acima. Símbolos novos: `ambiente_wine_suspeito()`, `MSG_WINE`, `_desbloquear_recuperacao_tecnica()`, `_ISCAS_ANTI_RE`, `DIAG_ISCA`.
- **DLLs do sistema pré-carregadas da System32:** `comdlg32` e `shcore` entraram na lista (junto de `wer`/`wtsapi32`/`dwmapi`/`webauthn`) carregada pelo caminho completo, para uma DLL falsa ao lado do `.exe` nunca ser consultada.
- **UI Automation / acessibilidade:** confirmado (Windows real) que a senha mascarada (`ttk.Entry` com `show`) NÃO vaza pela árvore de acessibilidade (UIA/MSAA). Teste automatizado `2_teste_gui_uia_senha_mascarada.py` (lib só-teste `uiautomation`; PULADO se ausente — fora do `requirements.txt` do produto).
- **Testes novos:** `1_TESTE_motor_do_cofre/1_teste_iscas.py` e `2_TESTE_telas_e_botoes/2_teste_gui_uia_senha_mascarada.py`. Runner `rodar_todos.py`: regra de "pulado" generalizada (antes só reconhecia o Hypothesis).
- **Pop-up do "computador autorizado" (criação)** reescrito com ênfase: deixa claro que, com SIM, uma cópia roubada do cofre não abre em nenhum outro PC, nem com a senha. O reforço DPAPI (`pc_local.bin`) já era o padrão no Windows (só cai para o nível básico se o Windows bloquear gravar o segredo).
- **Tela "Dicas de proteção extra"** (`App.dicas_protecao_extra`, menu ⋯ › Segurança): checklist de 5 pontos com barra "Blindagem extra: X/5". Item 1 (computador autorizado) reflete o estado REAL do cofre (`self.cofre.pc`) e oferece "Ativar agora"; itens 2-5 (BitLocker, Proteção DMA, hibernação, senha longa) são confirmados pelo usuário e salvos em `cofre.meta["dicas_protecao"]` (chave nova, opcional, retrocompatível; pontuação SEPARADA da criptográfica real). Constantes em `App._DICAS_PROTECAO`. Teste: `2_teste_gui_dicas_protecao_extra.py`.
- **Computador autorizado comprovado em teste real (Windows, 21/12):** `1_teste_pc_autorizado.py` e `1_teste_pc_segredo_local.py` passaram — cópia do cofre em outro computador é recusada, e sem o segredo local não abre (só com código de recuperação).
- Detalhes e decisões: `MODELO_DE_AMEACAS.md`, adendo 88.
