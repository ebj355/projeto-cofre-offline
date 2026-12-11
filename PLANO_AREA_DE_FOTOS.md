# Plano: área de fotos do cofre (criptografia isolada)

> **Status (10/12/2026): etapas 1 a 6 FEITAS**, inclusive a revisão do red team (dois de dois, `.mini` separado, contador `fotos_seq`, caminho de rede, teto de saída do processo separado, limite de texto do PNG). Falta só você recompilar e conferir no `.exe` quanto demora para adicionar uma foto no pendrive. Não feito: token restrito de baixa integridade (hipótese).


Status: PLANO revisado após red/blue team (ver `ANALISE_RED_BLUE.md`, ataques F1 a F16). A **Etapa 1 (`fotos_cofre.py`) já foi feita**: revisar o módulo contra as seções 3 e 4 abaixo (dois de dois, miniaturas separadas, contador). Itens marcados **[conferir]** são hipóteses que o Claude Code deve verificar no código antes de agir (use `trail grep`, sem abrir o `cofre_senhas.py` inteiro).

## 1. Objetivo
- Guardar fotos dentro do cofre, com **chave e arquivos próprios**, separados do `cofre.dat`.
- **Validar e reconstruir** cada foto antes de ela entrar (não dá para prometer "detectar tudo": o cofre barra o que não passa na validação e guarda só uma imagem nova e limpa).
- A leitura de imagem (parte arriscada) acontece **fora do processo que tem as senhas**.

## 2. Por que arquivo separado (e não dentro do `cofre.dat`)
- `Cofre.salvar()` regrava e recifra o arquivo inteiro a cada salvamento, e ainda há 5 cópias `.bak`. Com fotos dentro, salvar uma senha ficaria lento e as cópias pesariam 6 vezes.
- `LIMITE_COFRE` é de 200 MiB.
- Um defeito no código de fotos não pode corromper o cofre das senhas.

## 3. Estrutura de arquivos
```
cofre.dat                 (existente; guarda em `meta` o segredo das fotos e o contador do índice)
cofre.dat.fotos/          (nova pasta, segue o padrão "começa com o nome do cofre")
    indice.dat            (cifrado: só metadados: id, nome, tamanho, data, ordem, contador)
    indice.dat.bak1..bak3 (cópias do índice, mesma lógica das cópias do cofre)
    <id aleatório>.foto   (a imagem; cifrada; NUNCA é alterada depois de gravada)
    <id aleatório>.mini   (miniatura pequena; cifrada; NUNCA alterada; apagada junto com a foto)
código novo: fotos_cofre.py   (módulo separado, como o icones_marcas.py)
```
- Fotos e miniaturas não mudam depois de gravadas, então **não têm cópias `.bak`**. Só o índice tem.
- **Miniaturas fora do índice** (achado do red team F7): as cópias `.bak` do índice guardariam miniaturas de fotos já apagadas.
- Nomes aleatórios: o nome real da foto fica só dentro do índice cifrado. Tamanhos arredondados para blocos, como o cofre faz com 4 KiB.

## 4. Chaves (isolamento) e os modos
- Chave das fotos: **256 bits aleatórios, independente** da chave interna do cofre (nunca derivada dela).
- Cifra: mesma cascata do cofre (ChaCha20-Poly1305 dentro de AES-256-GCM, chaves por HKDF) com **etiquetas novas** (ex.: `cofre-fotos-chacha20`, `cofre-fotos-aes256`). Sem biblioteca nova, sem algoritmo novo.
- Cada foto: nonce aleatório próprio; dado autenticado inclui versão, id do cofre e id da foto.
- O que muda entre os modos é **como a chave das fotos é protegida**:

| Modo | Proteção da chave das fotos | Quem abre as fotos |
|---|---|---|
| Padrão | guardada dentro do cofre, em `meta` | quem abriu o cofre |
| **Camada extra (recomendado): dois de dois** | derivada da **senha das fotos (Argon2id, sal próprio) E de um segredo aleatório guardado em `meta`** | só quem abriu o cofre **e** sabe a senha das fotos |
| Independente (não recomendado) | só senha própria; abre sem o cofre | quem sabe a senha das fotos, mesmo com a pasta copiada |

- **Por que dois de dois:** no modo independente, quem copia só a pasta ataca offline, sem contador e sem a chave de acesso nem o FIDO que o cofre tem. Ele pode ser mais fraco que o modo padrão. No dois de dois, a pasta sozinha não serve.
- **Código de recuperação das fotos** (camada extra): código aleatório longo (mínimo 160 bits), mostrado uma vez, que embrulha a chave por outro caminho. Para guardar em papel, fora do PC. Sem o cofre e sem o código, as fotos não abrem.
- **Autodestruição:** no padrão e na camada extra, destruir o cofre apaga a chave (e o segredo), e as fotos viram bytes inúteis mesmo que sobre algum bloco no disco. Exceção consciente: o código de recuperação que você guardou. `destruir` também apaga a pasta.
- **Senha das fotos errada:** não apaga nada. Custo do Argon2id e espera crescente; o contador fica só na memória (proteção real contra ataque offline é o dois de dois, não o contador).
- **Contador anti-rollback:** `meta["fotos_seq"]` sobe a cada gravação do índice, que o guarda também. Índice mais velho que o contador gera aviso. Limite: trocar cofre e índice juntos por conjuntos antigos não é detectado (igual ao `SECURITY.md`).
- Trocar de modo ou de senha: só re-embrulha a chave; as fotos não são recifradas.
- Na memória: mesmo cuidado de `SegredosEmRAM`; apagar ao bloquear.

## 5. Entrada de uma foto (validação)
1. Ler o arquivo com limite de tamanho (nunca além do máximo). **Recusar caminho de rede** (`\\servidor\...`) e ler só arquivo comum.
2. Conferir o **tipo pelo conteúdo** (JPEG, PNG, WebP), nunca pela extensão. Recusar o resto.
3. Enviar os bytes (entrada padrão, sem caminho de arquivo) a um **processo separado** que:
   - não recebe chave nem senha, não grava nada, **não cria outros processos** (Job Object) e tem limite de memória e de tempo; se for viável, roda com token restrito de baixa integridade **[conferir]**;
   - abre a imagem com `Image.open(formats=[JPEG, PNG, WEBP])`, para nem carregar formatos exóticos (como EPS, que chama programas externos);
   - lê as dimensões **antes** de decodificar e recusa acima do limite; limita blocos de texto do PNG; recusa imagem truncada ou com vários quadros;
   - aplica a rotação do EXIF e **descarta todos os metadados** (GPS, câmera, perfil de cor, miniaturas embutidas, dados extras);
   - **recria** a imagem a partir dos pixels (imagem nova) e gera a miniatura; devolve só isso, com teto de bytes na saída.
4. O processo principal confere de novo o resultado (tipo, tamanho), cifra e grava a foto, a miniatura e o índice.
- Processo separado: `subprocess` com lista de argumentos, **sem `shell=True`**; formato fixo de troca (tamanho + bytes), sem `pickle` nem `eval`. No `.exe` compilado, ele reinicia o próprio programa com um argumento tratado **antes** de qualquer outra inicialização **[conferir]** guardas de "ambiente suspeito".
- **Construir uma vez e usar também na planilha** (ver `PLANO_BLINDAGEM_PLANILHA.md`).

## 6. Ver uma foto
- Decifrar no processo principal, mas a **decodificação fica no processo separado**: ele devolve pixels crus já reduzidos, e o principal só usa `Image.frombytes`. Assim o decodificador de imagem nunca roda perto das senhas.
- A janela da foto usa as mesmas proteções do app: invisível a prints, bloqueio ao minimizar e por inatividade, sem arquivo temporário, sem copiar para a área de transferência.
- Ao bloquear: apagar pixels e chave da memória.

## 7. Integração com o que já existe
| Ponto | O que muda |
|---|---|
| Segredo e contador das fotos no cofre | guardar em `meta` (já cifrado, regravado a cada salvamento, com `schema` para migração). **[conferir]** limite de tamanho do `meta` |
| `destruir(caminho)` | também sobrescreve e apaga `cofre.dat.fotos/` inteira (autodestruição continua só por tentativas de senha) |
| `_todas_as_copias` e a limpeza de rastros (perto da linha 3785) | incluir a pasta de fotos **[conferir]** |
| `_gravar_atomico` | reusar para gravar índice e fotos; passar como parâmetro para evitar importação circular |
| Gravação | usar o mesmo fluxo de `Cofre.transacao()` para o índice |
| Instalador / compilação | `fotos_cofre.py` entra no SHA-256 combinado e no build (como o `icones_marcas.py`) |
| Pillow | já é dependência; passa a ser peça crítica: manter atualizado e coberto pelo pip-audit |

## 8. Decisões
1. **Modos:** padrão e **camada extra em dois de dois** (**confirmado em 10/12**). O modo independente fica fora, a menos que você peça (é mais fraco contra quem copia a pasta). Código de recuperação obrigatório na camada extra.
2. **Formatos aceitos:** JPEG, PNG, WebP. Fora: GIF, HEIC, SVG, RAW, PDF.
3. **Limites:** 25 MB por foto, 50 megapixels, 2 GB no total.
4. **Reconstruir o JPEG** (perde um pouco de qualidade; guardar o original seria menos seguro).
5. **Exportar a foto para fora do cofre:** não na primeira versão.
6. **Módulo novo `fotos_cofre.py`** (já criado na Etapa 1).
7. **Senha das fotos errada:** só atraso crescente, sem apagar.
8. **Contador `fotos_seq` em `meta`** para detectar índice antigo (**confirmado em 10/12**).

## 9. Etapas (uma por vez, cada uma com seu teste)
| # | Etapa | Modelo | Testes |
|---|---|---|---|
| 1 | `fotos_cofre.py` (**feita; revisar**): formato, chaves, modos padrão e dois de dois (senha própria + segredo do cofre + código de recuperação), cifra, índice sem miniaturas, `.mini` separado, gravação atômica (sem tela, sem Pillow) | Opus (cripto) | núcleo (`1_teste_fotos_*`): ida e volta, chave errada, senha das fotos errada, código de recuperação, trocar de modo e de senha, arquivo adulterado, troca de arquivo, índice corrompido |
| 2 | Processo de validação/reconstrução com Pillow, sem tela | Opus | bateria 3 (`3_teste_pentest_fotos_*`): imagem bomba, truncada, extensão falsa, arquivo duplo (ex.: foto + executável), GPS removido, tempo estourado, worker sem acesso à chave; usar a skill `fuzzing` |
| 3 | Ligar ao cofre: escolha do modo ao criar, campo da chave (modo padrão), espera crescente, `destruir`, cópias, apagar da memória ao bloquear | Opus | núcleo + bateria 3 (autodestruição apaga as fotos; restaurar cópia do índice) |
| 4 | Telas: galeria com miniaturas, adicionar, ver, excluir | Sonnet | bateria 2 (abre janelas; avisar antes) |
| 5 | Instalador e compilação: novo módulo no hash e no build; worker no `.exe` | Sonnet | recompilar; baterias 7, 9, 10; pip-audit |
| 6 | Documentação | Sonnet | só texto |

Etapas 1, 3 e 5 pedem confirmação antes (formato do cofre, autodestruição, `instalar_cofre.ps1`).

## 10. Documentos que precisam mudar (etapa 6)
- `README.md` seção 22 (decisão nova) e `MODELO_DE_AMEACAS.md` (novo adendo).
- `SECURITY.md`: nova linha na tabela do que protege e não protege.
- `POLITICA_DE_PRIVACIDADE_E_TERMOS.md`: tabela da seção 2 (novos arquivos) e **seção 4, que hoje diz que o programa não lê fotos**: precisa ser corrigida.
- `MANUAL_COMPLETO.md` (como usar e como fazer backup da pasta de fotos) e `GUIA_TECNICO_DO_CODIGO.md`.

## 11. Riscos e limites (dizer sem rodeio)
- O processo separado **reduz** o estrago de uma falha no Pillow, mas **não é uma caixa trancada**: roda com os direitos do seu usuário. Por isso ele não recebe chave nem senha.
- Foto aberta na tela e em memória continua exposta a malware no seu usuário (linha "parcial" do `SECURITY.md`). Hibernação e arquivo de paginação do Windows podem gravar memória em disco.
- Apagar uma foto remove a chave dela do índice e sobrescreve o bloco, mas **SSD não garante sobrescrita**. A garantia real é apagar a chave (autodestruição).
- Quem copiar a pasta junto com o `cofre.dat` ataca offline, como já vale para o cofre; na camada extra precisa também da senha das fotos.
- Datas de gravação, quantidade e tamanho aproximado dos arquivos aparecem no sistema de arquivos e não dá para esconder.
- Sem o cofre e sem o código de recuperação, a chave das fotos se perde e as fotos também. O backup precisa incluir `cofre.dat` **e** a pasta `cofre.dat.fotos/`.
- Camada extra só vale se a senha das fotos for forte e diferente da senha mestra.

## 12. Red team
Cada linha de gravidade Alta ou Média de `ANALISE_RED_BLUE.md` (F1 a F16) vira um teste de `3_teste_pentest_fotos_*`.
