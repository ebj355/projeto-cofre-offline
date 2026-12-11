# Arca — Política de Privacidade e Termos de Uso

*Atualizado em 02/12/2026. Texto em linguagem simples. Vale se o cofre for entregue a outras pessoas; para uso só seu, serve como registro do que o programa faz. Não é aconselhamento jurídico: antes de distribuir, peça a um advogado para conferir (LGPD).*

## 1. Resumo

**Nada sai do seu computador.** Não há conta, nuvem, servidor, publicidade, telemetria nem envio de relatórios. A **única exceção** é a consulta opcional de senha vazada (seção 3), que envia só um pedaço de um código, nunca a senha.

## 2. Que dados o programa guarda, e onde

| Dado | Onde fica | Observação |
|---|---|---|
| Seus itens (serviço, login, senha, anotações, PIN, códigos) | `cofre.dat`, ao lado do programa | Cifrado. Sem a senha mestra ninguém lê. |
| Cópias de segurança | `cofre.dat.bak1` a `.bak5` | Também cifradas, na mesma pasta. |
| Preferências | `preferencias.json` | Só tema e aparência (um número). Nenhum segredo. |
| Segredo do computador autorizado (se você ativar) | Pasta de dados do seu usuário no Windows, protegido pelo próprio Windows | Só existe se você autorizar o computador. |
| Diagnóstico de erros | Arquivo local, cifrado | Só código do evento, tipo do erro, função, linha e versão. Nunca texto, caminho nem segredo. |
| Fotos protegidas (só se você usar) | Pasta `cofre.dat.fotos`, ao lado do cofre | Cifradas. Cada foto é limpa antes de entrar (sem localização/GPS nem dados da câmera). Abrem com a senha do cofre ou com uma senha só das fotos, como você escolher. |

Tudo é local. Nenhum desses arquivos é enviado a lugar nenhum pelo programa. Quem tem acesso à sua pasta ou ao seu Windows pode copiá-los; por isso a senha mestra é a sua proteção.

## 3. A única conexão com a internet (opcional)

A função "consultar senha vazada" usa o serviço público Have I Been Pwned (Pwned Passwords):

- só roda quando **você** pede;
- calcula o SHA-1 da senha **no seu computador** e envia apenas os **5 primeiros caracteres** do código, por HTTPS;
- a resposta traz centenas de códigos parecidos e a comparação final é feita **aqui**;
- a senha, o login e o nome do serviço **nunca** saem do computador; o pedido usa preenchimento (padding) para não revelar o tamanho da resposta.

O serviço de destino vê o seu endereço de rede e esses 5 caracteres, como em qualquer acesso à internet. Se você não quiser isso, não use essa função: o resto do programa funciona sem internet.

**Instalação:** ao instalar ou compilar, o instalador pode baixar as bibliotecas do programa (ou usar a pasta offline). Isso não envia nada do seu cofre.

## 4. O que o programa NÃO faz

Não coleta uso, não identifica você, não envia nada ao autor, não compartilha dados com terceiros, não usa cookies, não lê seus documentos, fotos nem navegador por conta própria. Só abre uma foto quando VOCÊ a escolhe em `⋯ → Fotos protegidas`; ela é limpa e guardada cifrada, e o arquivo original continua onde estava. A "aparência discreta" só muda o título e o ícone da janela; não é proteção.

## 5. Seus direitos e controle

Os dados são seus e ficam com você. Para exportar, use a exportação do programa; para apagar, apague a pasta do cofre ou use a autodestruição. Como o autor não recebe dado algum, não há conta a encerrar nem dado a pedir de volta.

## 6. Termos de uso

*Limites de proteção, o que o cofre defende e o que não defende: veja `SECURITY.md` e `MODELO_DE_AMEACAS.md`.*

1. **Licença:** uso pessoal e estudo, conforme o arquivo `LICENSE`. Uso comercial e revenda dependem de autorização do autor.
2. **Sem recuperação da senha mestra:** se você a perder (e perder também os códigos de recuperação), ninguém consegue abrir o cofre, nem o autor. Guarde os códigos fora do computador.
3. **Autodestruição:** depois do número de tentativas erradas configurado, o cofre é apagado de propósito. Faça cópias de segurança.
4. **Sem garantia:** o programa é entregue "como está". A segurança é forte, mas **nenhum sistema é inquebrável**: um computador já comprometido (vírus, acesso de administrador, câmera, alguém olhando a tela) pode vencer qualquer cofre. Os limites estão no `MODELO_DE_AMEACAS.md`.
5. **Responsabilidade:** o autor não responde por perda de dados, senhas perdidas ou uso indevido. Mantenha o Windows e o antivírus atualizados.
6. **Mudanças:** mudanças nesta política aparecem neste arquivo, com a data no topo.

## 7. Contato

Arca Sistemas (autor do programa). Dúvida geral sobre privacidade: pergunta no repositório do projeto. **Falha de segurança: não abra pergunta pública**; siga o `SECURITY.md` (relato privado). O canal oficial de contato ainda precisa ser preenchido no `SECURITY.md` antes de distribuir.
