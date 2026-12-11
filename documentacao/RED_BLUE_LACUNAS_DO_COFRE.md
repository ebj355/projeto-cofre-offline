# Lacunas que ainda restam no cofre: red team e blue team

> **Status (10/12/2026): aplicado.** L1: `ferramentas_windows_opcionais/5 - VERIFICAR o programa do cofre (SHA-256) - so le.bat` + manual 15.1 (opção de pasta de administrador não feita: não combina com pendrive). L2: aviso na troca de senha + manual 15.2. L3: 5 tentativas por padrão (era 3) + lembrete de backup em *Segurança adicional* + manual 15.3. L4: conferido; acrescentada a conferência da assinatura do `python.exe` e o registro dos pacotes no log; teste `1_teste_instalador_downloads_com_hash.py`. L5: alerta de `.key` junto do cofre; `MIN_SENHA` mantido em 14. L6: limite aceito (manual 15.5). Detalhes no adendo 76 do `MODELO_DE_AMEACAS.md`.
>
> **L7 (achado pelo próprio usuário lendo o código, 11/12/2026): aplicado.** A frase de segurança pessoal passou a ser protegida com DPAPI (como o `pc_local.bin`) e selada com SHA-256 contra adulteração do arquivo (`ler_frase_seguranca`/`gravar_frase_seguranca`). Depois, um segundo achado do usuário fechou a ambiguidade da ausência: um sinal booleano (`meta["frase_configurada"]`), cifrado dentro do próprio cofre, acompanha se a frase foi configurada; a tela de desbloqueio agora distingue "nunca configurei" (nada aparece) de "configurei e sumiu/não confere" (aviso vermelho "Frase de segurança ausente"), mesmo que o arquivo `.frase` tenha sido apagado por inteiro. Teste automatizado: `1_teste_ataques.py` seção 19. Detalhes no adendo 78 do `MODELO_DE_AMEACAS.md`.


Data: 2026-12-10. Complementa `ANALISE_RED_BLUE.md` (que trata só da planilha e das fotos). Aqui está o **resto do cofre**.

**Honestidade sobre o alcance:** não li as ~17 mil linhas do `cofre_senhas.py`. Conferi pontos específicos onde cofres costumam falhar. Esta lista **não prova** que não há outras brechas. Itens **[conferir]** são hipóteses que o Claude Code deve verificar com `trail`, sem abrir arquivos inteiros.

## 0. Conferido e já resolvido (não precisa fazer nada)
- Senhas copiadas ficam **fora** do histórico do Windows (Win+V) e da área de transferência da nuvem.
- Aleatoriedade só com `secrets` (o módulo `random` não é usado).
- Parâmetros do Argon2 lidos do arquivo são validados antes do uso (`_validar_params`): arquivo adulterado não trava o programa pedindo memória absurda.
- Ao trocar a senha, as cópias `.bak` antigas (que abririam com a senha velha) são apagadas.
- O backup exige a chave de acesso.
- O código de recuperação usa o mesmo gerador de 160 bits da chave de acesso: a derivação rápida (HKDF) dele é segura.
- Fatores faltando (chave de acesso, toque FIDO, computador não autorizado) são conferidos **antes** de gastar tentativa.

## 1. Resumo
| # | Lacuna | Gravidade | Como resolver (resumo) | Pede sua confirmação? |
|---|---|---|---|---|
| L1 | Programa (`.exe`) trocado por um falso | **Alta** (impacto) | Script de só leitura que confere o SHA-256 do `.exe`; opção: instalar em pasta que só administrador altera | Só a opção do instalador |
| L2 | Cópias antigas do cofre fora da pasta continuam abrindo com a senha velha | Média | Aviso na troca de senha + capítulo no manual | Não |
| L3 | Sabotagem pela autodestruição | Média (depende da configuração) | Backup externo lembrado, número de tentativas recomendado, `.key` separada | Sim (contador de tentativas) |
| L4 | Ferramentas de compilação baixadas na instalação | Média (hipótese) | Conferir que tudo o que é baixado está na lista de hashes; fixar versões | Sim (`instalar_cofre.ps1`, `requirements*.txt`) |
| L5 | Senha mestra como elo + `.key` junto do cofre | Média | Nível Máximo, frase longa, aviso quando a `.key` estiver na mesma pasta | Só se mudar `MIN_SENHA` |
| L6 | Tela de desbloqueio falsa (malware no seu usuário) | Média | Limite conhecido: FIDO + hábito | Não |
| L7 | Frase de segurança: ausência não distinguia "nunca configurei" de "apagaram"/"corrompeu" | Média | DPAPI + selo SHA-256 no arquivo; sinal booleano em `meta` cifrado; aviso vermelho quando o sinal diz que havia frase e ela não aparece | Não |

---

## 2. Detalhe

### L1. Programa trocado por um falso
- **Red:** quem tem acesso à pasta troca o `.exe` por uma cópia que parece igual e captura a senha mestra. O `.exe` **não consegue se verificar sozinho**: quem confere é ele mesmo, e o falso mente. A conferência de arquivos extraídos (`conferir_arquivos_extraidos`) protege contra mexer nos arquivos *dentro* do `.exe`, não contra trocar o `.exe` inteiro.
- **Blue, resolver:**
  1. **`verificar_exe.ps1` (somente leitura),** em `ferramentas_windows_opcionais/`: acha o `.exe` (mesma lógica das baterias 7, 9 e 10, que acham o nome disfarçado **[conferir]**), calcula o SHA-256 com `Get-FileHash` e compara com o valor que você anotou no papel. Mostra "IGUAL" ou "DIFERENTE: não abra". Nunca grava nada.
  2. **Comando manual, imune a script trocado:** `Get-FileHash "caminho\do.exe" -Algorithm SHA256`, comparado por você com o papel. Colocar no manual.
  3. **Opcional:** instalar o `.exe` numa pasta que só administrador altera (por exemplo `C:\Program Files\...`). Um usuário comum e um malware sem administrador não conseguem trocar o arquivo. Não combina com o uso em pen drive. Mexe no `instalar_cofre.ps1` (pede confirmação) **[conferir]**.
  4. Assinatura Authenticode: já está como "aceito" em `O_QUE_FALTA.md`; fica fora.
- **Teste:** com um `.exe` de mentira em pasta temporária: igual → "IGUAL"; um byte alterado → "DIFERENTE"; arquivo ausente → mensagem clara; o script não grava nada.
- **Do seu lado:** anotar o SHA-256 depois de cada compilação e rodar a verificação de vez em quando e antes de digitar a senha num PC que ficou sem você por um tempo.
- **Limite:** administrador ou kernel comprometido vence tudo (já documentado).

### L2. Cópias antigas fora da pasta
- **Red:** a senha vazou e você trocou. O histórico de versões da nuvem, o pen drive de backup e a cópia que você fez há meses **ainda abrem com a senha antiga** e têm os mesmos dados. O cofre só apaga as cópias que ele mesmo mantém na pasta.
- **Blue, resolver:**
  1. Ao terminar a troca de senha, mostrar: "Cópias antigas fora desta pasta (nuvem, pen drive, backups seus) ainda abrem com a senha antiga. Se a senha vazou, crie um cofre novo e troque as senhas guardadas dentro dele."
  2. Se `copias_nao_apagadas` vier com algum arquivo (bloqueado, em uso), listar quais **[conferir]** que a tela já mostra isso.
  3. Manual: capítulo "Se a minha senha vazou".
- **Teste:** núcleo (trocar a senha apaga as cópias da pasta; já deve existir) e bateria 2 (a mensagem aparece).
- **Do seu lado:** guardar cofre e backups em pastas que não sincronizam; escrever a data em cada backup.

### L3. Sabotagem pela autodestruição
- **Correção ao que eu disse antes:** a tentativa só é gasta **depois** de conferir a chave de acesso, o toque FIDO e o computador autorizado (conferido em `Cofre.abrir`). Então quem não tem esses fatores não consegue gastar tentativas.
- **Red:** só é possível se (a) o cofre foi configurado como "só senha mestra", ou (b) o atacante tem a `.key` (por exemplo, no mesmo pen drive). Ele digita senhas erradas até o cofre e as cópias da mesma pasta serem apagados. Sobram só os backups de fora.
- **Blue, resolver:**
  1. Lembrar de **backup fora da pasta**: aviso na criação e quando passar de X dias sem backup **[conferir]** se já existe lembrete.
  2. Recomendar mais tentativas na criação (hoje o padrão é 3): decisão de política, mexe no contador e pede confirmação.
  3. Manter a `.key` **fora** do cofre (ver L5).
  4. Texto na criação: "as cópias que ficam na mesma pasta são apagadas junto".
- **Teste:** núcleo já cobre autodestruição e "fator faltando não gasta tentativa"; acrescentar teste do aviso de backup.
- **Limite:** é uma escolha de projeto (autodestruição só por tentativas), já registrada no README. A defesa real é o backup externo.

### L4. Ferramentas de compilação baixadas na instalação
- **Red:** um download adulterado do compilador (Nuitka e dependências) ou de uma biblioteca contamina o `.exe` **antes** de ele existir. As baterias 9 e 10 só leem o resultado e dificilmente enxergam isso.
- **Blue, resolver:**
  1. Conferir que **tudo** o que o instalador baixa entra no `SHA256.txt` (hoje 152/152 conferidos; falta saber se isso inclui o compilador e as ferramentas) **[conferir]**.
  2. Fixar versão e hash do Nuitka e de cada ferramenta baixada.
  3. Registrar os hashes usados em cada compilação num log (já existe `logs_de_compilacao`).
- **Teste:** script que compara a lista do que foi baixado com o `SHA256.txt` e falha se faltar algum item.
- **Pede confirmação:** mexe em `instalar_cofre.ps1` e em `requirements*.txt`.

### L5. Senha mestra como elo e `.key` junto do cofre
- **Red:** o contador de tentativas fica fora da parte protegida do arquivo, então quem copia o `cofre.dat` ataca offline sem limite. Se a `.key` está no mesmo pen drive, ela deixa de ser um segundo fator.
- **Blue, resolver:**
  1. Usar o nível **Máximo** (1 GiB por tentativa) se o PC aguenta.
  2. Frase longa (5 palavras ou 20+ caracteres). Hoje `MIN_SENHA = 14`; decidir se sobe (política de segurança) **[decisão]**.
  3. Avisar quando a `.key` estiver na mesma pasta ou unidade do cofre **[conferir]** como detectar.
  4. Ativar o FIDO (toque físico).
- **Teste:** núcleo para o aviso; bateria 3 se mudar `MIN_SENHA`.

### L6. Tela de desbloqueio falsa
- **Red:** malware no seu usuário desenha uma janela igual à do cofre para capturar a senha. O teclado virtual embaralhado ajuda contra quem só vê teclas, mas não contra quem também vê o mouse e a tela (já está como "não coberto" no `SECURITY.md`).
- **Blue:** o FIDO (toque físico) é o que mais protege. Hábito: abrir o cofre por você mesmo, nunca por um aviso que apareceu sozinho.
- **Limite aceito:** não se resolve só com software.

### L7. Frase de segurança: ausência ambígua
- **Achado 1 do usuário (lendo `ler_frase_seguranca`/`gravar_frase_seguranca`):** a frase ficava em texto puro ao lado do cofre; quem copiasse a pasta lia sem senha e podia reproduzir a frase certa numa tela falsa — o ataque exato que ela deveria impedir. **Corrigido:** protegida com DPAPI (como o `pc_local.bin`, entropia própria `cofre-frase-seguranca-v1`) e selada com SHA-256; gravação passou a ser atômica (`_gravar_atomico`).
- **Achado 2 do usuário:** o código devolvia `None` em três situações diferentes — nunca configurada, arquivo apagado/corrompido, ou DPAPI de outro usuário/computador — e a tela de desbloqueio tratava as três do mesmo jeito (nada aparece). O aviso ("se a frase não aparecer, não digite a senha") não funcionava, porque o usuário aprenderia a tratar o silêncio como normal.
- **Blue, resolvido:** um sinal booleano (`meta["frase_configurada"]`), cifrado dentro do próprio cofre (não o texto da frase), acompanha se ela foi configurada. Ligado/desligado junto com `configurar_frase_seguranca`. Na tela de desbloqueio, se o sinal diz que deveria haver frase e `ler_frase_seguranca` devolve `None`, aparece um aviso vermelho — "Frase de segurança ausente" — em vez de silêncio. Cobre inclusive o caso do arquivo `.frase` ser apagado por inteiro (não só corrompido).
- **Teste:** `1_teste_ataques.py` seção 19 (automatizado): frase não aparece em texto puro no Windows, frase adulterada volta `None`, sinal sobrevive a salvar/reabrir, sinal permanece ligado mesmo com o arquivo apagado por inteiro, remover a frase desliga o sinal.
- **Não pediu confirmação especial:** só um campo booleano a mais em `meta`; não mexeu em criptografia nem no formato do DPAPI já existente.

---

## 3. Ordem sugerida
1. **L2** (só texto) e **L1.1 e L1.2** (script e comando manual): rápidos, sem risco para o núcleo (Sonnet).
2. **L5.3** (aviso da `.key`) e **L3.1 e L3.4** (textos e lembrete de backup) (Sonnet).
3. **L4** (conferir hashes do que é baixado) (Sonnet, com confirmação).
4. **L3.2 e L5.2** (política de tentativas e tamanho mínimo da senha): decisão sua; no Claude Code, Opus.
5. **L1.3** (instalar em pasta só de administrador): opcional.

## 4. Como pedir ao Claude Code
Em plan mode, com o Opus para os itens de política (L3.2 e L5.2) e Sonnet para os demais:

```
Leia documentacao/RED_BLUE_LACUNAS_DO_COFRE.md. Confirme os itens [conferir] pelo trail, sem abrir arquivos inteiros. Execute só um item por vez, na ordem da seção 3, e me peça confirmação antes de mexer em contador de tentativas, instalar_cofre.ps1 ou requirements. Comece por L2.
```

## 5. Documentos que mudam
`MANUAL_COMPLETO.md` (verificação do `.exe`, "se a minha senha vazou", backup externo), `MODELO_DE_AMEACAS.md` (novos adendos), `SECURITY.md` (linha sobre o `.exe` trocado), `README.md` seção 22 se a política de tentativas mudar.
