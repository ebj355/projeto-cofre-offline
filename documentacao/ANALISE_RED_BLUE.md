# Análise red team / blue team: área de fotos e planilha de importação

> **Status (10/12/2026): aplicado.** Planilha: ver `PLANO_BLINDAGEM_PLANILHA.md` e o adendo 75 do `MODELO_DE_AMEACAS.md`. Fotos: ver `PLANO_AREA_DE_FOTOS.md` (raiz) e o adendo 74b. Cada linha Alta/Média virou teste em `3_teste_pentest_planilha_blindada.py` e `3_teste_pentest_fotos_validador.py` (e nos testes de núcleo `1_teste_planilha_selo.py`, `1_teste_fotos_*`). Não feito: token restrito de baixa integridade no processo separado (F1, hipótese).


Data: 2026-12-10. Escopo: as duas ideias novas do cofre. **Red** = como um atacante tentaria explorar. **Blue** = como defender. Este texto fica no nível de projeto: não traz código de ataque.

**Como ler**
- Gravidade: **Alta** (compromete dados ou o computador), **Média**, **Baixa**.
- Status: **Já no plano** · **NOVO** (surgiu nesta análise e já foi colocado nos planos) · **Limite aceito** (não dá para eliminar; fica documentado).
- **[código]** = confirmei lendo o `cofre_senhas.py` enviado. **[hipótese]** = precisa de teste para confirmar.
- Não recebi o `fotos_cofre.py` (Etapa 1 já feita). A parte das fotos analisa o projeto; confira o módulo contra ela.

---

## 1. Planilha de importação

### Quem ataca
A) quem só tem a planilha (e-mail, nuvem, pen drive) · B) quem tem uma cópia do `cofre.dat`, sem senha · C) quem tem um modelo em branco antigo · D) malware no seu usuário com o cofre fechado · E) malware ou pessoa com o cofre aberto.

### Ataques e defesas
| # | Red: como atacar | Grav. | Blue: como defender | Status |
|---|---|---|---|---|
| P1 | **Forjar o lacre** com os campos do cabeçalho do `cofre.dat` (legíveis sem senha) [código] | Alta | Segredo aleatório guardado em `meta` (cifrado). Lacre v2; v1 recusado | Já no plano |
| P2 | **Aba oculta com linhas.** O importador lê todas as abas cujo nome não seja de ajuda, e o lacre só cobre as abas **visíveis** [código]. Com um modelo válido, o atacante acrescenta uma aba oculta ou "muito oculta" com itens falsos, sem quebrar o lacre [hipótese: confirmar com teste] | Alta | Ler **só** a aba `Senhas`. O esqueleto do lacre passa a cobrir **todas** as abas com o estado de cada uma. Qualquer aba fora do modelo = recusa | NOVO |
| P3 | **Modelo em branco vazado** (esquecido em Downloads, na nuvem) preenchido com itens falsos (links de phishing, senhas trocadas). O lacre cobre a estrutura, não as linhas | Média | O cofre registra os modelos que emitiu (`meta`, máx. 20): **validade de 30 dias e uso único**. Modelo fora da lista ou vencido é recusado. Botão **Invalidar modelos anteriores** troca o segredo. Prévia obrigatória | NOVO |
| P4 | **Reorganizar os campos do lacre.** O MAC junta os campos com `\|` [código]; três deles vêm da própria planilha, então fronteiras podem ser deslocadas sem mudar o MAC | Média | Codificação canônica (tamanho na frente de cada campo, ou JSON ordenado) e formato fixo conferido (hex, data) | NOVO |
| P5 | **ZIP ambíguo:** nomes repetidos, maiúscula/minúscula, bytes extras no fim, diretório central diferente dos cabeçalhos locais, para o verificador ver uma coisa e o leitor outra | Média | Recusar nomes repetidos (sem diferenciar maiúscula) e bytes extras. Verificar e ler **a mesma cópia** em quarentena (o cofre já copia o `.xlsx` para quarentena privada) | Parcial; fechar no plano |
| P6 | **Partes `.xml` com nomes que não estão na lista proibida** (`macrosheets`, `customUI`, `queryTables`, `pivotCaches`, `webextensions`). Hoje o filtro olha só o final do nome [código] | Média | Lista de **nomes exatos** permitidos; `[Content_Types].xml` sem tipo com macro; recusar `.xlsm` | Já no plano |
| P7 | **Fórmula, DDE ou hiperlink** que age quando você abre a planilha no Excel | Média | Recusar qualquer célula com fórmula (hoje só as perigosas). O cofre nunca grava dados dentro da planilha | Já no plano |
| P8 | **Texto enganoso:** caracteres invisíveis, inversão de leitura (RTL) e letras parecidas para um item parecer outro site | Média | Remover ou avisar caracteres de formatação do Unicode (zero-width, RTL), normalizar o texto e marcar na prévia mistura de alfabetos | NOVO |
| P9 | **Bomba** (ZIP, XML, linhas) para travar o programa | Média | Limites que já existem (5000 partes, 256 MB lidos, `DOCTYPE`/`ENTITY`, limite de linhas) + leitura em processo separado com tempo e memória limitados | Já no plano |
| P10 | **Falha na biblioteca** (openpyxl, zipfile, defusedxml) | Média | Processo separado sem chaves; versões fixadas com hash; pip-audit | Já no plano |
| P11 | **Planilha preenchida vazando:** pasta sincronizada (OneDrive, Dropbox, Google Drive), indexação do Windows, cópias de recuperação do Excel, miniaturas, resto no SSD | **Alta (na prática)** | **Aviso** (sem impedir) quando a pasta de destino do modelo for de nuvem (OneDrive, Dropbox, Google Drive, iCloud) e sugestão de pasta que não sincroniza; lembrete forte na tela: importar na hora, apagar a planilha e esvaziar a Lixeira. Limite: não dá para garantir apagar em SSD, nem as cópias do Excel, e nem toda sincronização é detectável | Decidido (só avisar); limite aceito |
| P12 | **Caminho de rede (`\\servidor\pasta`)** ao escolher o arquivo: o Windows pode enviar credenciais ao servidor do atacante | Média | Recusar caminhos de rede e unidades remotas na importação | NOVO |
| P13 | **Enganar o usuário** ("importe este arquivo para recuperar suas senhas"), ou trocar o arquivo antes de você abri-lo no Excel | Média | Texto na tela: "só importe o modelo que você baixou agora"; mostrar o código curto do modelo | NOVO (textos) |
| P14 | **Rebaixar a defesa** aceitando CSV (sem lacre) | Média | `IMPORTAR_SOMENTE_COM_SELO = True` fixo no código compilado; teste garante que o `.exe` recusa CSV | Já existe |
| P15 | **Mensagens de erro ou log** que mostrem trecho do conteúdo | Baixa | Nunca gravar conteúdo no diagnóstico; teste | NOVO |
| P16 | **Cofre aberto** (pessoa ou malware gera modelos válidos ou lê o segredo na RAM) | Média | Nada a fazer além do que já vale: é a linha "parcial" do `SECURITY.md` | Limite aceito |
| P17 | **Cópia de backup do cofre** guarda o segredo e não some na autodestruição | Baixa | Botão Invalidar modelos; documentar | Limite aceito |

---

## 2. Área de fotos

### Quem ataca
F) quem entrega a imagem (arquivo vindo de fora) · G) quem tem a pasta de fotos, sem o cofre · H) quem tem a pasta **e** o `cofre.dat`, sem senha · I) malware no seu usuário · J) pessoa diante do PC desbloqueado.

### Ataques e defesas
| # | Red: como atacar | Grav. | Blue: como defender | Status |
|---|---|---|---|---|
| F1 | **Imagem que explora o leitor de imagens** (Pillow) para rodar código | Alta | Leitura **sempre** em processo separado, sem chaves, com limite de memória e tempo, sem criar outros processos (Job Object) e, se possível, com token restrito de baixa integridade **[hipótese de viabilidade]**. `Image.open(formats=[JPEG, PNG, WEBP])` para nem carregar formatos exóticos (como EPS, que chama programas externos) | Já no plano + NOVO |
| F2 | **Imagem-bomba** (milhões de pixels, blocos de texto gigantes) | Média | Ler as dimensões antes de decodificar e recusar acima do limite; limite de bytes de texto do PNG; memória e tempo do processo | Já no plano + NOVO |
| F3 | **Arquivo duplo** (foto + programa ou ZIP colado no fim) | Média | Reconstruir a imagem a partir dos pixels (imagem nova) e guardar só ela. Nada do arquivo original é guardado | Já no plano |
| F4 | **Metadados** (GPS, câmera, data, perfil de cor) | Média | Todos descartados na reconstrução | Já no plano |
| F5 | **Senha das fotos fraca + pasta copiada.** No modo "senha própria independente", quem copia só a pasta ataca offline, sem contador e **sem** chave de acesso nem FIDO, que o cofre tem. Esse modo pode ser **mais fraco** que o padrão | **Alta** | **Camada extra = dois de dois:** a chave das fotos só abre com a senha das fotos **e** um segredo guardado dentro do cofre. A pasta sozinha não serve. Mesmo custo do Argon2id do cofre, tamanho mínimo e medidor de força | NOVO (muda o plano; revisar Etapa 1) |
| F6 | **Voltar o índice para uma versão antiga** (rollback) para reaparecer foto apagada ou esconder foto nova | Média | Contador `fotos_seq` guardado no `meta` do cofre, gravado também no índice. Índice mais velho que o contador gera aviso. Limite: trocar cofre e índice juntos por conjuntos antigos não é detectado (igual ao `SECURITY.md`) | NOVO |
| F7 | **Foto "apagada" que continua recuperável:** miniaturas dentro das cópias `.bak` do índice, bloco antigo no disco, SSD | Alta (privacidade) | Miniaturas em arquivo próprio (`.mini`) apagado junto com a foto; o índice guarda só metadados; sobrescrever e apagar o bloco. Garantia real: apagar a **chave** (autodestruição). Limite: SSD não garante sobrescrita | NOVO |
| F8 | **Autodestruição que deixa as fotos legíveis.** Se a chave das fotos não estiver no cofre, destruir o cofre não as inutiliza | Alta | No padrão e na camada extra, destruir o cofre apaga a chave (e o segredo). `destruir` também apaga a pasta. Exceção consciente: o código de recuperação guardado por você fora do PC | NOVO |
| F9 | **Foto na tela ou na memória:** captura de tela, hibernação, arquivo de paginação | Média | Janela invisível a prints (mesma função do app), bloqueio ao minimizar e por inatividade, sem arquivo temporário, pixels reduzidos, apagar buffers. Limite: malware no seu usuário | Já no plano |
| F10 | **Sair pela interface:** copiar, arrastar, "salvar como", imprimir | Média | Sem exportar na primeira versão, sem copiar para a área de transferência, teste | Já no plano |
| F11 | **Trocar blocos entre fotos** ou reutilizar número aleatório (nonce) | Baixa | Dado autenticado inclui versão, id do cofre e id da foto; nonce aleatório de 96 bits (seguro para 2 GB) | Já no plano |
| F12 | **Rastros do sistema de arquivos:** datas de gravação, quantidade e tamanho dos arquivos | Baixa | Nomes aleatórios e tamanhos arredondados. Datas não dá para esconder: documentar | Limite aceito |
| F13 | **Caminho de rede ou atalho** ao escolher a foto | Média | Recusar caminho de rede; ler só arquivo comum, como bytes | NOVO |
| F14 | **Atacar o próprio processo separado:** resposta gigante, protocolo forjado, dado inesperado | Média | Saída com teto de bytes; formato fixo (tamanho + bytes), sem `pickle`/`eval`; o principal valida tudo; o processo só aceita um trabalho por vez e não recebe comandos | NOVO |
| F15 | **Cadeia de suprimento:** Pillow tem falhas com frequência | Média | Versão fixada com hash, pip-audit na bateria (já existe), superfície reduzida com `formats` | Já no plano |
| F16 | **Senha das fotos errada em série** (para travar ou adivinhar) | Baixa | Espera crescente sem apagar nada; contador só em memória (não é segurança contra ataque offline: quem protege é o Argon2id + dois de dois) | Já no plano |

---

## 3. Pontos que valem para os dois
- **Processo separado:** construir **uma vez** e usar nas fotos e na planilha. Lista de endurecimento: sem chaves, sem rede, sem filhos, limite de memória e tempo, saída com teto, formato fixo.
- Os módulos novos (`fotos_cofre.py`, `planilha_segura.py`) precisam entrar na conferência de arquivos extraídos do `.exe` e no SHA-256 combinado.
- Documentos: trocar promessas ("garante") por "reduz o risco", e corrigir o adendo antigo do `MODELO_DE_AMEACAS.md` (quem tem o arquivo do cofre gerava modelos válidos).
- Cada linha **Alta** ou **Média** das tabelas vira um teste da bateria 3 (`3_teste_pentest_planilha_*`, `3_teste_pentest_fotos_*`).

## 4. O que mudou nos planos
**Planilha:** segredo em `meta` (confirmado que o campo existe, é cifrado, tem `schema` e acompanha a troca de chave interna); lacre v2 com codificação canônica; ler só a aba `Senhas`; registro de modelos com validade e uso único; botão Invalidar; caracteres invisíveis; aviso de pasta de nuvem; recusar caminhos de rede.
**Fotos:** camada extra passa a ser "dois de dois"; modo independente fica só como opção não recomendada; miniaturas em arquivo próprio; contador `fotos_seq` em `meta`; endurecimento do processo separado e de `formats`; recusar caminhos de rede.

## 5. Decisões (respondidas em 2026-12-10)
1. **Fotos, camada extra:** dois de dois. **Sim.**
2. **Planilha:** validade de 30 dias e uso único dos modelos, com botão Invalidar. **Sim.**
3. **Aviso de pasta de nuvem ao salvar o modelo:** **Sim, só avisar** (sem recusar), decidido depois de explicado.
4. **Contador `fotos_seq`** no cofre para detectar índice antigo. **Sim.**
