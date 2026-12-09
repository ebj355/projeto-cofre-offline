# Plano: área de fotos do cofre (criptografia isolada)

Status: PLANO, nenhum código escrito. Itens marcados **[conferir]** são hipóteses que o Claude Code deve verificar no código antes de agir (use `trail grep`, sem abrir o `cofre_senhas.py` inteiro).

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
cofre.dat                 (existente; só ganha um campo: a chave da área de fotos)
cofre.dat.fotos/          (nova pasta, segue o padrão "começa com o nome do cofre")
    indice.dat            (cifrado: lista de fotos, nomes, datas, miniaturas pequenas)
    indice.dat.bak1..bak3 (cópias do índice, mesma lógica das cópias do cofre)
    <id aleatório>.foto   (uma por foto; cifrada; NUNCA é alterada depois de gravada)
código novo: fotos_cofre.py   (módulo separado, como o icones_marcas.py)
```
- Fotos não mudam depois de gravadas, então **não precisam de cópias `.bak`**. Só o índice tem.
- Nomes dos arquivos são aleatórios: o nome real da foto fica só dentro do índice cifrado.
- Tamanhos arredondados para blocos, como o cofre já faz com 4 KiB, para esconder o tamanho real.

## 4. Chaves (isolamento) e os dois modos
- Chave das fotos: **256 bits aleatórios, independente** da chave interna do cofre (nunca derivada dela).
- Cifra: mesma cascata do cofre (ChaCha20-Poly1305 dentro de AES-256-GCM, chaves por HKDF) com **etiquetas novas** (ex.: `cofre-fotos-chacha20`, `cofre-fotos-aes256`). Sem biblioteca nova, sem algoritmo novo.
- Cada foto: nonce próprio; dado autenticado inclui versão, id do cofre e id da foto (impede trocar um arquivo por outro).
- Ao criar a área, o usuário escolhe o modo. A única diferença é **onde a chave das fotos fica guardada**:

| Modo | Onde fica a chave das fotos | Quem abre as fotos |
|---|---|---|
| Padrão | dentro do cofre cifrado | quem abriu o cofre |
| **Camada extra (recomendado)** | embrulhada no cabeçalho do `indice.dat` por uma chave derivada de **senha própria** (Argon2id, sal próprio, mesmos níveis do cofre) | só quem sabe a senha das fotos |

- **Camada extra:** ao criar, gerar também um **código de recuperação das fotos** (mostrado uma vez, para guardar em papel), que embrulha a mesma chave por outro caminho. Mesmo padrão que o cofre já usa **[conferir]** reuso das funções de recuperação. Sem a senha e sem o código, as fotos não abrem.
- **Camada extra:** pedir a senha das fotos a cada abertura da área. Ao sair da área, minimizar ou por inatividade, apagar a chave da memória e trancar de novo.
- **Senha das fotos errada:** não apaga nada. Só o custo do Argon2id e uma espera que cresce a cada erro. (Mexe no contador de tentativas: pede confirmação na etapa 3.)
- **Trocar de modo ou de senha depois:** só re-embrulha a chave; as fotos não são recifradas. Pede a senha atual das fotos (modo extra) ou o cofre aberto (padrão).
- Na memória, a chave usa o mesmo cuidado de `SegredosEmRAM` e é apagada ao bloquear.

## 5. Entrada de uma foto (validação)
1. Ler o arquivo com limite de tamanho (nunca além do máximo).
2. Conferir o **tipo pelo conteúdo** (JPEG, PNG, WebP), nunca pela extensão. Recusar o resto.
3. Enviar os bytes (por entrada padrão, sem caminho de arquivo) a um **processo separado** que:
   - não recebe chave nem senha e não grava nada;
   - tem limite de tempo e de memória (**[conferir]** viabilidade com Job Object via ctypes; se não der, só limite de tempo);
   - recusa imagem com mais de N megapixels, truncada, com vários quadros/animada;
   - aplica a rotação do EXIF e **descarta todos os metadados** (GPS, câmera, miniaturas embutidas, dados extras);
   - **recria** a imagem e devolve só a imagem nova.
4. O processo principal confere de novo o resultado (tipo, tamanho), cifra e grava.
- Processo separado: `subprocess` com lista de argumentos, **sem `shell=True`**. No `.exe` compilado, ele reinicia o próprio programa com um argumento especial tratado **antes** de qualquer outra inicialização (**[conferir]** guardas de "ambiente suspeito" no início, para o worker não ser barrado).

## 6. Ver uma foto
- Decifrar no processo principal, mas a **decodificação fica no processo separado**: ele devolve pixels crus já reduzidos, e o principal só usa `Image.frombytes`. Assim o decodificador de imagem nunca roda perto das senhas.
- A janela da foto usa as mesmas proteções do app: invisível a prints, bloqueio ao minimizar e por inatividade, sem arquivo temporário, sem copiar para a área de transferência.
- Ao bloquear: apagar pixels e chave da memória.

## 7. Integração com o que já existe
| Ponto | O que muda |
|---|---|
| Campo da chave no cofre | **[conferir]** se a validação `ErroEstruturaInterna` aceita campo novo, ou se precisa de versão nova do formato |
| `destruir(caminho)` | também sobrescreve e apaga `cofre.dat.fotos/` inteira (autodestruição continua só por tentativas de senha) |
| `_todas_as_copias` e a limpeza de rastros (perto da linha 3785) | incluir a pasta de fotos **[conferir]** |
| `_gravar_atomico` | reusar para gravar índice e fotos; passar como parâmetro para evitar importação circular |
| Gravação | usar o mesmo fluxo de `Cofre.transacao()` para o índice |
| Instalador / compilação | `fotos_cofre.py` entra no SHA-256 combinado e no build (como o `icones_marcas.py`) |
| Pillow | já é dependência; passa a ser peça crítica: manter atualizado e coberto pelo pip-audit |

## 8. Decisões (confirmadas)
1. **Dois modos, escolhidos ao criar a área:** padrão (chave dentro do cofre) ou camada extra (senha própria + código de recuperação), este último marcado como recomendado.
2. **Formatos aceitos:** JPEG, PNG, WebP. Fora: GIF, HEIC, SVG, RAW, PDF.
3. **Limites:** 25 MB por foto, 50 megapixels, 2 GB no total.
4. **Reconstruir o JPEG** (perde um pouco de qualidade; guardar o original seria menos seguro).
5. **Exportar a foto para fora do cofre:** não na primeira versão. Depois, só com confirmação e aviso.
6. **Módulo novo `fotos_cofre.py`** em vez de crescer o `cofre_senhas.py`. Exige mexer no instalador, que pede confirmação.
7. **Senha das fotos errada:** só atraso crescente, sem apagar as fotos (confirmar na etapa 3).

## 9. Etapas (uma por vez, cada uma com seu teste)
| # | Etapa | Modelo | Testes |
|---|---|---|---|
| 1 | `fotos_cofre.py`: formato, chaves, **os dois modos** (chave no cofre ou senha própria + código de recuperação), cifra, índice, gravação atômica (sem tela, sem Pillow) | Opus (cripto) | núcleo (`1_teste_fotos_*`): ida e volta, chave errada, senha das fotos errada, código de recuperação, trocar de modo e de senha, arquivo adulterado, troca de arquivo, índice corrompido |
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
- O processo separado **reduz** o estrago de uma falha no Pillow, mas **não é uma caixa trancada**: ele ainda roda com os direitos do seu usuário. Por isso ele não recebe nenhuma chave nem senha.
- Foto aberta na tela e em memória continua exposta a malware no seu usuário (mesma linha "parcial" do `SECURITY.md`). Hibernação do Windows pode gravar memória em disco.
- Quem copiar a pasta de fotos junto com o `cofre.dat` ataca offline, como já vale para o cofre.
- **Modo padrão:** sem o `cofre.dat` (e seus fatores), a chave das fotos se perde e as fotos também. **Camada extra:** as fotos abrem com a senha das fotos ou o código de recuperação, mesmo sem o cofre; perdendo os dois, perde as fotos. Em ambos, o backup precisa incluir a pasta `cofre.dat.fotos/`.
- Camada extra só vale se a senha das fotos for forte e diferente da senha mestra.
