ARCA SISTEMAS

# Segurança: limites de proteção e como relatar um problema

Este arquivo explica duas coisas: o que o cofre protege (e o que não protege) e como avisar se você achar uma falha.

## 1. Situação do projeto

- O cofre é um gerenciador de senhas **offline** para Windows. Ele não tem servidor nem conta online.
- O projeto **não passou por auditoria de segurança independente**. Os testes são feitos pela própria Arca Sistemas.
- Use por sua conta e risco e **mantenha sempre um backup** do cofre, da chave de acesso e do código de recuperação, em locais diferentes (veja a seção 24 do README).

## 2. Versões que recebem correção

Só a **versão mais recente** deste repositório recebe correções de segurança. Se você achou uma falha numa versão antiga, confira antes se ela continua na versão atual.

## 3. O que o cofre protege e o que não protege

| Situação | Proteção |
|---|---|
| Cofre fechado, arquivo copiado por outra pessoa | O arquivo continua ilegível sem a senha mestra. |
| Tentativas de adivinhar a senha | Limite de tentativas erradas e autodestruição. |
| Alguém olhando as teclas digitadas | Teclado virtual embaralhado e chave FIDO (mitiga). |
| Malware no seu usuário lendo a memória do programa | **Parcial (melhor esforço).** Segredos cifrados na memória, memória trancada, e limpeza dos textos copiados ao esvaziar a área de transferência e ao bloquear. Não impede um malware determinado nem quem copia a senha da área de transferência enquanto ela está lá. |
| Malware no seu usuário com o cofre aberto | **Parcial.** Não impede um malware determinado. |
| Captura de tela ou do mouse por malware com a janela aberta | **Não coberto.** |
| Foto preparada para atacar (arquivo de imagem malicioso) | **Reduzido.** Cada foto é aberta num processo separado, sem chave nem senha, com limite de tempo e de memória, e é recriada só com os pixels (sem metadados). Esse processo ainda roda com os direitos do seu usuário: reduz o estrago de uma falha no leitor de imagens, não é uma caixa trancada. |
| Foto aberta na tela | Mesma proteção das senhas: invisível a capturas de tela do Windows, fecha ao bloquear. Malware no seu usuário pode vê-la enquanto está aberta. |
| Planilha de importação forjada ou maliciosa | **Defendido** no fluxo do programa: só o modelo do **seu** cofre (selo v2 com segredo dentro do cofre), válido por 30 dias e uso único, sem fórmulas, macros, vínculos ou abas extras, lido num processo separado. Limite: o selo prova origem e estrutura, não as linhas que você digitou (por isso há a prévia). |
| Programa (`.exe`) trocado por um falso | **Parcial.** O programa não consegue se conferir sozinho. Confira o SHA-256 com o papel (`ferramentas_windows_opcionais\5 - VERIFICAR o programa do cofre`). |
| Cópias antigas do cofre fora da pasta depois de trocar a senha | **Não defendido** pelo programa: elas abrem com a senha antiga. O aviso da troca de senha e o manual (15.2) dizem o que fazer. |
| Malware com administrador ou kernel | **Não defendido.** |
| Computador comprometido | O elo mais fraco é o computador onde o cofre é usado. Num PC comprometido, nenhuma defesa de software vence. |

A "aparência discreta" (título e ícone da janela) é só discrição visual, **não é proteção**. O que o programa faz com os seus dados está em `documentacao/POLITICA_DE_PRIVACIDADE_E_TERMOS.md` (nada sai do computador; única exceção: consulta opcional de senha vazada, que envia só 5 caracteres de um código).

A tabela completa e a lista de decisões estão no `README.md` e em `documentacao/MODELO_DE_AMEACAS.md`.

## 4. Como relatar uma falha de segurança

**Não abra uma issue pública** com detalhes de uma vulnerabilidade. Avise em particular antes, por um destes caminhos:

- **Relato privado do GitHub:** na página do repositório, aba **Security**, botão **Report a vulnerability** (se estiver ativado).
- **Se esse botão não aparecer:** abra uma issue pública só pedindo contato privado, **sem nenhum detalhe da falha** (escreva apenas "quero relatar um problema de segurança"). O responsável responde por ali e combina um canal privado.

Para ajudar a resolver mais rápido, conte:

1. A versão do programa (aparece no instalador e no código, em `VERSAO_PROGRAMA`).
2. O que você fez, passo a passo.
3. O que aconteceu e o que você esperava que acontecesse.
4. O que um atacante conseguiria com isso.

## 5. Regras para quem testa

- Teste **só em cofres de teste**, com dados falsos. Nunca use senhas, arquivos ou cofres reais, seus ou de outras pessoas.
- **Não envie** senhas reais, cofres reais, chaves ou códigos de recuperação no relato.
- Não acesse nem tente acessar dados de terceiros.
- Não divulgue a falha publicamente antes de ela estar corrigida.

## 6. O que esperar depois do relato

- Procuramos confirmar o recebimento em até **7 dias**.
- Se a falha for confirmada, ela é corrigida, testada e registrada em `documentacao/MODELO_DE_AMEACAS.md`.
- Se você quiser, o seu nome é citado como quem encontrou o problema.

## 7. Fora do escopo

Estes casos não contam como falha do cofre (e nenhuma defesa aqui é "inquebrável"):

- Ataques que exigem malware com administrador ou kernel (veja a seção 3).
- Detecção de sandbox ou de antivírus e técnicas de evasão: fora do escopo de um cofre.
- Falhas nas bibliotecas de terceiros em si (cryptography, argon2-cffi, Pillow e outras): relate aos autores delas. Se uma delas afetar o cofre, avise-nos também.
- Versões antigas que já foram corrigidas.

**Limite conhecido (reversão):** se só o `cofre.dat` for trocado por uma cópia `.bakN` mais nova, o programa pode avisar ("possível reversão"). Se o cofre e todas as cópias forem trocados juntos por um conjunto antigo e válido, não há aviso; não há contador fora do arquivo. Guarde o cofre em local que só você altere. Detalhes em `MODELO_DE_AMEACAS.md` (adendos 36 e 37).
