# Plano: blindagem da planilha de importação do cofre (versão 2, após red/blue team)

> **Status (10/12/2026): etapas 1 a 6 FEITAS.** Decisões tomadas: segredo em `meta` (1), sem compatibilidade com o selo v1 (2), recusar `.xlsm` e qualquer fórmula e só avisar pasta de nuvem (3), limites mantidos nos que o cofre já usava: 20.000 linhas e os tamanhos de `LIMITES_CAMPO` (4), processo separado comum com as fotos, `processo_isolado.py` (5), validade de 30 dias e uso único (6). Código: `planilha_segura.py`; integração em `cofre_senhas.py` (`Cofre.emitir_modelo_planilha`, `_ler_planilha_isolada`...). Modelo regravado pelo LibreOffice testado e aceito; com o Excel, falta você conferir (seção 10).


Status: PLANO, nenhum código escrito. Leia também `ANALISE_RED_BLUE.md` (ataques P1 a P17). Itens **[conferir]** são hipóteses para o Claude Code verificar no código (com `trail`, sem abrir o `cofre_senhas.py` inteiro).

## 1. O que você pediu e como o plano atende
| Pedido | Como será atendido |
|---|---|
| O lacre só é seguro se a chave for secreta | Segredo **aleatório de 256 bits**, que nunca fica no `.exe`, no cabeçalho do `cofre.dat` nem na planilha |
| Cada cofre só lê o que ele mesmo produz | Cada cofre tem **o seu** segredo. Planilha de outro cofre é recusada |
| Recompilar o programa mantém o segredo | O segredo mora **dentro do cofre cifrado**, não no `.exe` |
| Autodestruição faz o segredo sumir por completo | O segredo está no conteúdo cifrado, que `destruir()` já apaga junto com as cópias `.bak`. Cofre novo nasce com segredo novo |
| Só login, senha e dados esperados | Lista de nomes exatos dentro do `.xlsx`, só a aba `Senhas`, sem macro nem fórmula, colunas e limites fixos, leitura isolada |
| Separado do núcleo | Código novo em módulo próprio (`planilha_segura.py`); o núcleo só guarda um campo opaco em `meta` e o entrega ao módulo |

## 2. Como está hoje (conferido no código)
- A chave do lacre sai de `sal_k`, `nonce_k` e `wrap_k`, campos do **cabeçalho**, legíveis sem a senha mestra (`_chave_mac_planilha`). Quem tem uma cópia do `cofre.dat` fabrica um lacre válido.
- A chave interna dos dados (DEK) **é trocada** em `trocar_senha` e outras operações. Não usar a DEK como segredo do lacre: toda troca de senha invalidaria as planilhas.
- O cofre já tem `self.meta`: dados internos **cifrados** dentro do conteúdo, regravados a cada salvamento, com `schema` para migrações. É o lugar do segredo.
- `_selo_do_cofre` também sela o arquivo da chave de acesso: **não alterar**; o selo da planilha ganha função própria.
- `_mac_selo` junta os campos com `|`, e três deles (`tipo`, `criado`, `id_arq`) vêm da planilha.
- **O importador lê todas as abas** que não tenham nome de ajuda (`_ABAS_DE_AJUDA`), e o lacre cobre só as abas **visíveis**. Uma aba oculta ou muito oculta com linhas passaria **[conferir com teste]**.
- A varredura (`varrer_planilha`, modo estrito) já recusa: partes que não sejam `.xml`, `.rels` ou `.vml`, caminho malicioso, arquivo com senha, programas escondidos, macros, ActiveX, objetos embutidos, vínculos externos, `DOCTYPE`/`ENTITY`, mais de 5000 partes e excesso de bytes descompactados.
- Brechas que sobram: filtro por **final do nome**; `.xlsm` aceito com aviso; fórmulas só recusadas se tiverem cara de execução; `printerSettings` (binário) aceito sem limite.

## 3. Segredo do lacre
- 32 bytes aleatórios (`secrets`), um por cofre, guardados em `meta["selo"]`.
- Acompanha o cofre em tudo: troca de senha, troca de chave interna, recuperação, cópias `.bak`. Sem mudar o cabeçalho do arquivo. **[conferir]** limite de tamanho do `meta`.
- Cofres existentes: o segredo é criado no primeiro uso (ao baixar um modelo) e gravado pelo fluxo normal `Cofre.salvar()`.
- Na memória: mesmo cuidado de `SegredosEmRAM`; apagar ao bloquear.
- `destruir()` não precisa de código novo para isto; um teste obrigatório prova que nada resta.
- **Botão "Invalidar modelos anteriores":** troca o segredo. Serve se um modelo vazou ou se você restaurou o cofre de uma cópia.

## 4. Selo novo (versão 2)
- Id público do cofre = pedaço de `HMAC(segredo, "id")`. Não revela o segredo.
- Cada modelo ganha um **id único** (a "metade na planilha"). Chave do modelo = `HKDF(segredo, salt=id do modelo, info="cofre-selo-planilha-v2")`.
- MAC (HMAC-SHA256) com **codificação canônica**: cada campo com tamanho na frente (ou JSON ordenado) e formato conferido (hex, data). Cobre versão, id do cofre, tipo, data, id do modelo e o esqueleto.
- **Esqueleto:** nomes de **todas** as abas com o estado de cada uma (visível, oculta, muito oculta) e os títulos das colunas.
- **Registro de modelos emitidos** em `meta["selo_ids"]` (máx. 20): id + data. Modelo fora da lista ou com mais de 30 dias é recusado; ao confirmar a importação o id é consumido (uso único). Cancelar na prévia não consome.
- Selo v1 passa a ser **recusado**: "planilha de versão antiga, baixe um modelo novo". Sem modo de compatibilidade (manteria a brecha).
- Comparações em tempo constante (`hmac.compare_digest`).

## 5. O que o cofre lê e aceita dentro do `.xlsx`
- **Ler só a aba `Senhas`.** Qualquer aba fora do modelo (visível, oculta ou muito oculta) = recusa.
- **Nomes exatos** permitidos: `[Content_Types].xml`, `_rels/.rels`, `docProps/*.xml`, `xl/workbook.xml`, `xl/_rels/workbook.xml.rels`, `xl/styles.xml`, `xl/theme/theme1.xml`, `xl/sharedStrings.xml`, `xl/worksheets/sheetN.xml` (e seus `.rels`), comentários e desenho legado do modelo, `xl/calcChain.xml`. Lista final montada a partir do modelo do cofre **e** de arquivos regravados pelo Excel e pelo LibreOffice **[conferir]**.
- Recusar qualquer outro nome, mesmo terminando em `.xml` (`macrosheets`, `dialogsheets`, `customUI`, `queryTables`, `pivotCaches`, `webextensions`, `customXml`).
- `[Content_Types].xml` sem tipo com macro (`macroEnabled`). Recusar `.xlsm`.
- Recusar nomes repetidos no ZIP (sem diferenciar maiúscula) e bytes extras depois do fim do ZIP.
- Verificar e ler **a mesma cópia** em quarentena (já existe para `.xlsx`).
- `printerSettings`: só se o Excel exigir, com limite pequeno e nunca lido.
- **Recusar qualquer célula com fórmula.** Antes, conferir se o próprio modelo tem fórmula em célula **[conferir]**. Senhas que começam com `=`, `+`, `-` ou `@` exigem coluna formatada como texto **[conferir]**.

## 6. Validação dos dados e do ambiente
- Colunas exatamente as do modelo (`CABECALHO_COMPLETO`), na ordem. Linhas `EXEMPLO` ignoradas.
- Máximo de linhas e de tamanho por campo (decisão 4).
- Sem caracteres de controle (exceto quebra de linha em Notas) e sem caracteres invisíveis ou de inversão de leitura do Unicode; texto normalizado; mistura de alfabetos marcada na prévia.
- Tudo é tratado só como **texto**.
- **Caminhos de rede e unidades remotas recusados** na importação.
- Ao salvar o modelo, **avisar sem impedir** se a pasta de destino for de nuvem (OneDrive, Dropbox, Google Drive ou iCloud no caminho; também pelas variáveis de ambiente `OneDrive*` **[conferir]**): "esta pasta pode sincronizar com a nuvem; a planilha preenchida guarda suas senhas em texto aberto". Sugerir uma pasta que não sincroniza (por exemplo `C:\Temp`) ou o pen drive. É ajuda, não garantia: nem toda sincronização é detectável. Decisão do usuário, 10/12.
- Textos da tela: "importe só o modelo que você baixou agora"; mostrar o código curto do modelo; lembrar de apagar e esvaziar a Lixeira.
- Nunca gravar conteúdo da planilha em log ou diagnóstico.

## 7. Leitura em processo separado
- Um processo filho (sem chave, sem senha, sem rede, sem filhos, sem gravar nada, com limite de memória e tempo) abre o `.xlsx`, aplica a lista de nomes e devolve **só textos**: dados, campos do selo e o esqueleto observado.
- A conferência do MAC e do registro de modelos acontece no processo principal, que é o único com o segredo. Os dados só são aceitos depois do selo válido.
- Saída com teto de bytes e formato fixo (tamanho + bytes, sem `pickle` nem `eval`); o principal valida tudo.
- Mesma estrutura do processo separado do plano das fotos: construir uma vez e usar nos dois **[conferir]** a ordem.
- `subprocess` com lista de argumentos, sem `shell=True`. No `.exe` compilado, o filho reinicia o próprio programa com um argumento tratado antes de qualquer outra inicialização **[conferir]** guardas de "ambiente suspeito".

## 8. Decisões (confirmar)
1. **Onde guardar o segredo:** `meta` do cofre (recomendado e já verificado). Arquivo próprio `cofre.dat.selo` só se você insistir: teria de ser recifrado a cada troca de chave e apagado na autodestruição.
2. **Sem compatibilidade** com planilhas do selo antigo (recomendado).
3. **Recusar `.xlsm` e qualquer fórmula** (recomendado). Aviso de pasta de nuvem: **só avisar, sem recusar** (decisão do usuário, 10/12).
4. **Limites:** sugestão de 5.000 linhas e 4.096 caracteres por campo, conferindo o que o cofre já usa.
5. **Processo separado** junto com o plano das fotos (recomendado).
6. **Validade de 30 dias e uso único dos modelos**, com botão Invalidar (**confirmado em 10/12**).

## 9. Etapas (uma por vez, cada uma com seu teste)
| # | Etapa | Modelo | Testes |
|---|---|---|---|
| 1 | Segredo do lacre em `meta`: criar, guardar, carregar, apagar da memória; botão Invalidar | Opus | núcleo (`1_teste_selo_planilha_*`): sobrevive a salvar/reabrir, troca de senha, troca de chave interna, recuperação e `.bak`; **depois de `destruir` não resta nada**; cofre novo tem segredo diferente; Invalidar muda o segredo |
| 2 | Selo v2 (módulo `planilha_segura.py`): MAC canônico, id por modelo, registro de modelos, esqueleto com todas as abas; troca nos 2 pontos onde o cofre passa `(sal_k, nonce_k, wrap_k)` | Opus | núcleo + bateria 3: lacre forjado **só com a cópia do `cofre.dat` falha**; outro cofre recusado; selo v1 recusado; **aba oculta recusada**; modelo vencido ou já usado recusado; campos do MAC reorganizados recusados |
| 3 | Fechar as brechas da varredura (seção 5) e ler só a aba `Senhas` | Opus | bateria 3 (`3_teste_pentest_planilha_*`): `.xml` com nome estranho, `.xlsm`, macro, ActiveX, vínculo externo, fórmula, nomes repetidos, bytes extras, zip bomba, `ENTITY`, caminho `../`; **modelo regravado no Excel e no LibreOffice continua importando** |
| 4 | Validação dos dados e do ambiente (seção 6) | Sonnet | núcleo: colunas erradas, limites, caracteres invisíveis, caminho de rede, aviso de pasta de nuvem; nenhum conteúdo no diagnóstico |
| 5 | Leitura em processo separado (seção 7) | Opus | bateria 3 (o filho não recebe segredo; tempo, memória e saída limitados); `.exe` compilado |
| 6 | Instalador e compilação (novo módulo no SHA-256 combinado e na conferência de arquivos extraídos), documentos e aviso ao usuário | Sonnet | recompilar; baterias 7, 9, 10; pip-audit |

Etapas 1, 2, 5 e 6 pedem confirmação antes (formato do cofre, criptografia, autodestruição, `instalar_cofre.ps1`).

## 10. Do seu lado (Windows)
- **Antes de atualizar:** importe qualquer planilha preenchida que ainda não foi importada (as antigas deixam de valer).
- Depois da etapa 2: baixe um modelo novo, preencha no Excel, salve e importe.
- Depois de recompilar: importe um modelo gerado **antes** de recompilar (prova que recompilar não perde o segredo).
- Prove a autodestruição com um cofre de teste: gerar modelo, destruir, criar cofre novo, tentar importar o modelo antigo (deve recusar).

## 11. Documentos a atualizar
- `MODELO_DE_AMEACAS.md`: novo adendo; **corrigir** o adendo de 2026-11-12 (3), que hoje diz que quem tem o arquivo do cofre gera modelos válidos.
- `README.md` seção 22, `SECURITY.md` (linha na tabela), `MANUAL_COMPLETO.md` (modelos antigos não valem, validade, uso único, apagar a planilha), `GUIA_TECNICO_DO_CODIGO.md`, `DIAGRAMAS_DO_FUNCIONAMENTO.md`.

## 12. Riscos e limites
- Quem abre o cofre com a senha mestra continua podendo gerar modelos válidos.
- O lacre prova origem e estrutura, **não as linhas digitadas**; por isso existem lista de nomes, só a aba `Senhas`, recusa de fórmulas, validação e prévia.
- Malware no seu usuário com o cofre aberto pode ler o segredo na memória (linha "parcial" do `SECURITY.md`).
- Cópias de backup do cofre feitas por você fora da pasta guardam o segredo e **não** somem na autodestruição. O botão Invalidar anula os modelos.
- A planilha preenchida guarda as senhas em texto aberto. Cópias do Excel, nuvem e SSD podem deixar restos que o cofre não controla.
- A lista de nomes pode recusar planilha salva por outro programa (Google Planilhas, por exemplo). A etapa 3 testa Excel e LibreOffice; o manual dirá quais são suportados.
