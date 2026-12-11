# Diagramas do funcionamento do cofre

Este documento mostra, em figuras, como o cofre funciona por dentro: peças do programa, chaves, formato do arquivo, abrir, salvar, defesas, instalador, testes e ameaças. Cada figura tem uma explicação curta e os nomes do código para você localizar no `cofre_senhas.py` (use a busca do editor).

- **Cores:** amarelo = chaves e dados protegidos · verde = resultado seguro · vermelho = erro, perigo ou defesa ativa · cinza = algo de fora (você, o disco).
- As figuras estão em `diagramas/imagens/` (PNG para ver direto; SVG para ampliar sem perder qualidade). Os desenhos-fonte estão em `diagramas/fontes/` (arquivos `.dot`); para refazer as imagens depois de editar, use `diagramas/gerar_imagens.bat` (precisa do Graphviz).
- Os diagramas descrevem o código na data de 2026-12-09. Se mudar o funcionamento (formato do arquivo, ordem do desbloqueio, vigias), atualize o `.dot` correspondente e este texto.

## Índice

- [1. Arquitetura: quem faz o quê](#01_arquitetura)
- [2. Hierarquia de chaves: o que abre o quê](#02_hierarquia_de_chaves)
- [3. Formato do arquivo `cofre.dat`](#03_formato_do_arquivo)
- [4. O que acontece ao abrir o cofre](#04_abrir_o_cofre)
- [5. O que acontece ao salvar](#05_salvar_o_cofre)
- [6. Defesas enquanto o cofre está aberto](#06_vigias_em_execucao)
- [7. Segredos na memória com o cofre aberto](#07_segredos_na_memoria)
- [8. Instalador e compilação](#08_instalador_e_compilacao)
- [9. O .exe compilado se protege ao iniciar](#09_protecao_do_exe)
- [10. Área de fotos (Etapa 1)](#10_area_de_fotos)
- [11. Como os testes cobrem o cofre](#11_testes)
- [12. Ameaça → defesa](#12_ameacas_e_defesas)

<a id="01_arquitetura"></a>
## 1. Arquitetura: quem faz o quê

![1. Arquitetura: quem faz o quê](diagramas/imagens/01_arquitetura.png)

Mostra as peças do programa. A interface (`App`) só pede operações; quem sabe de criptografia, tentativas e gravação é o motor (`Cofre` + funções auxiliares). Os vigias de segurança ficam ao lado e podem bloquear a tela ou apagar as chaves da memória. Tudo o que vai para o disco sai cifrado.

**Onde olhar no código:** `class App`, `class Cofre`, `SegredosEmRAM`, `_vigiar_sistema`, `_watchdog_seguranca`, `fotos_cofre.py`, `icones_marcas.py`

---

<a id="02_hierarquia_de_chaves"></a>
## 2. Hierarquia de chaves: o que abre o quê

![2. Hierarquia de chaves: o que abre o quê](diagramas/imagens/02_hierarquia_de_chaves.png)

A senha nunca cifra os dados diretamente. Ela passa pelo Argon2id (lento e pesado de propósito) e vira uma chave de embrulho que guarda a **DEK**, uma chave aleatória de 256 bits criada com o cofre. A chave `.key`, a chave FIDO2, os computadores autorizados e o código de recuperação são outras "portas" que guardam a mesma DEK. Os fatores extras (FIDO e computador) também entram na chave dos dados. A DEK gera duas subchaves independentes: uma para ChaCha20-Poly1305 e outra para AES-256-GCM.

**Onde olhar no código:** `derivar_chave`, `_embrulhar`, `_desembrulhar`, `_kek_fido`, `_kek_pc`, `_kek_recuperacao`, `_fator_total`, `_chave_dados`, `_subchaves`, `NIVEIS`

---

<a id="03_formato_do_arquivo"></a>
## 3. Formato do arquivo `cofre.dat`

![3. Formato do arquivo `cofre.dat`](diagramas/imagens/03_formato_do_arquivo.png)

Como os bytes do arquivo estão organizados. O cabeçalho inteiro é autenticado: mexer em qualquer byte dele faz a abertura falhar. O contador de tentativas fica **fora** da parte autenticada (por isso quem copia o arquivo ataca sem contador: o que protege é a senha forte). Os dados são preenchidos até múltiplo de 4096 bytes para esconder a quantidade de itens.

**Onde olhar no código:** `MAGIC`, `HEADER_FMT`, `HEADER_FMT5`, `POS_CONTADOR`, `_serializar_secao`, `_ler_secao`, `TAM_BLOCO`

---

<a id="04_abrir_o_cofre"></a>
## 4. O que acontece ao abrir o cofre

![4. O que acontece ao abrir o cofre](diagramas/imagens/04_abrir_o_cofre.png)

O caminho de `Cofre.abrir`. Repare nas regras de ouro: arquivo danificado, fator faltando ou ambiente suspeito **não** gastam tentativa nem apagam nada. A tentativa é gasta antes de testar a senha, e só quando elas acabam o cofre é destruído. Ao acertar, o contador volta ao máximo.

**Onde olhar no código:** `Cofre.abrir`, `ambiente_suspeito`, `_ler_cabecalho`, `SenhaIncorreta`, `CofreDestruido`, `FatorFaltando`, `PcNaoAutorizado`, `ArquivoCorrompido`

---

<a id="05_salvar_o_cofre"></a>
## 5. O que acontece ao salvar

![5. O que acontece ao salvar](diagramas/imagens/05_salvar_o_cofre.png)

O caminho de `Cofre.salvar`. A gravação é "tudo ou nada": escreve num arquivo temporário e troca por `os.replace`, depois de rodar as cópias de segurança. Se falhar, a alteração é desfeita na memória e o arquivo anterior continua intacto.

**Onde olhar no código:** `Cofre.salvar`, `_salvar_sem_trava`, `_trava_gravacao`, `_rodar_copias`, `_gravar_atomico`, `_trocar`, `ConflitoGravacao`, `Cofre.transacao`

---

<a id="06_vigias_em_execucao"></a>
## 6. Defesas enquanto o cofre está aberto

![6. Defesas enquanto o cofre está aberto](diagramas/imagens/06_vigias_em_execucao.png)

Três grupos de vigias convergem para a mesma resposta: bloquear, apagando as chaves da memória (o arquivo do cofre não é apagado). Em paralelo ficam sempre ativos a janela invisível a prints, o teclado virtual embaralhado e a trava da DEK na RAM.

**Onde olhar no código:** `_vigiar_sistema`, `_watchdog_seguranca`, `WATCHDOG_PERIODO_S`, `WATCHDOG_TRAVADO_S`, `_bloquear_por_inatividade`, `LIMPAR_CLIPBOARD_MS`, `proteger_contra_captura`, `acesso_remoto_atual`

---

<a id="07_segredos_na_memoria"></a>
## 7. Segredos na memória com o cofre aberto

![7. Segredos na memória com o cofre aberto](diagramas/imagens/07_segredos_na_memoria.png)

Mesmo aberto, o cofre não guarda as senhas em texto na RAM: cada campo secreto fica cifrado com uma chave de sessão protegida pelo Windows e só é decifrado no instante do uso. Ao fechar, a chave de sessão é zerada, o que inutiliza tudo de uma vez.

**Onde olhar no código:** `SegredosEmRAM`, `ItemSelado`, `ListaSelada`, `CAMPOS_CIFRADOS_RAM`, `_crypt_memoria`, `_trancar_na_ram`

---

<a id="08_instalador_e_compilacao"></a>
## 8. Instalador e compilação

![8. Instalador e compilação](diagramas/imagens/08_instalador_e_compilacao.png)

Do clique no `.bat` ao `.exe`. A Preparação coleta suas escolhas em 3 passos; as 5 etapas seguintes só começam depois de você confirmar o SHA-256 anotado em papel. Os testes do motor rodam **antes** de compilar.

**Onde olhar no código:** `instalar_cofre.ps1`, `Etapa`, `Marca`, `Get-HashFonteConjunto`, `Conferir-Copia`, `Remover-Pasta-Rapida`

---

<a id="09_protecao_do_exe"></a>
## 9. O .exe compilado se protege ao iniciar

![9. O .exe compilado se protege ao iniciar](diagramas/imagens/09_protecao_do_exe.png)

Ao abrir, o programa confere se os arquivos que o Nuitka extraiu são idênticos aos de dentro do `.exe`, trava e esconde a pasta e só então mostra a tela de senha.

**Onde olhar no código:** `conferir_arquivos_extraidos`, `_travar_arquivos_extraidos`, `ocultar_pasta_onefile`, `blindar_processo`

---

<a id="10_area_de_fotos"></a>
## 10. Área de fotos (Etapa 1)

![10. Área de fotos (Etapa 1)](diagramas/imagens/10_area_de_fotos.png)

Cada foto vira um arquivo imutável e cifrado (`<id>.foto`, e a miniatura em `<id>.mini`), com chave própria (independente da chave do cofre). No modo padrão a chave fica dentro do cofre; no modo extra ("dois de dois") ela é protegida pela senha das fotos JUNTO com um segredo guardado no cofre, e por um código de recuperação. A imagem nunca é decodificada no processo do cofre: entra e sai pelo processo separado (`processo_isolado.py`). A imagem acima é da Etapa 1; o fluxo completo (etapas 1 a 6, 10/12/2026):

```
foto escolhida -> arquivo comum local? (rede/atalho: recusa) -> tipo pelo conteúdo -> PROCESSO SEPARADO
   (sem chave, sem variáveis, memória e tempo limitados) recusa bomba/truncada/animada, aplica a rotação e RECRIA
   a imagem sem metadados + miniatura -> cofre confere de novo -> cifra .foto e .mini -> índice (seq+1) -> meta[seq]
```

**Onde olhar no código:** `criar_area`, `abrir_area`, `AreaFotos`, `MODO_PADRAO`, `MODO_EXTRA`

---

<a id="10b_planilha"></a>
## 10b. Importar planilha (selo v2, 10/12/2026)

```
Baixar modelo -> cofre gera id do modelo + selo (HMAC com o segredo de meta["selo"]) -> registra (30 dias, uso único)
Importar -> pasta de rede? recusa -> só .xlsx -> bytes -> PROCESSO SEPARADO (sem o segredo): nomes exatos, sem
   fórmula, sem macro/vínculo, só abas do modelo -> devolve só texto (abas, selo, cabeçalho, linhas de Senhas)
   -> cofre confere o selo e o registro -> invisíveis/alfabetos -> prévia -> gravar -> consome o modelo
```

**Onde olhar no código:** `planilha_segura.emitir`, `planilha_segura.conferir`, `planilha_segura.tarefa_planilha`, `_ler_planilha_isolada`, `Cofre.emitir_modelo_planilha`

---

<a id="11_testes"></a>
## 11. Como os testes cobrem o cofre

![11. Como os testes cobrem o cofre](diagramas/imagens/11_testes.png)

O `.bat` chama `rodar_todos.py`, que executa cada pasta de testes e reúne os resultados. A pasta 2 pode gerar capturas de tela em tempo real (o cofre bloqueia print, então o teste desliga essa proteção só durante o teste e só fora do `.exe`).

**Onde olhar no código:** `rodar_todos.py`, `rodar_todos_windows.bat`, `COFRE_TESTE_CAPTURAS`, `_iniciar_capturas_de_teste`

---

<a id="12_ameacas_e_defesas"></a>
## 12. Ameaça → defesa

![12. Ameaça → defesa](diagramas/imagens/12_ameacas_e_defesas.png)

Resumo visual do `MODELO_DE_AMEACAS.md`: para cada ameaça principal, qual proteção a enfrenta. Os limites de cada defesa estão descritos no modelo de ameaças.

**Onde olhar no código:** Veja `MODELO_DE_AMEACAS.md`

---
