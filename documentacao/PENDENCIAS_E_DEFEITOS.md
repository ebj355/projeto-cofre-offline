# Pendências e defeitos conhecidos (atualizado em 2026-12-09)

## Do seu lado (Windows), nesta ordem
0. Antes de tudo: o build testado em 08/12 não tem o disfarce 6 Limpeza Profunda nem os ícones novos (12 recortes da arte escolhida + 3 desenhados). Recompile e rode de novo.
1. Recompilar o .exe (mudou: lista de disfarces e ícones, menu do instalador com dica pendrive/PC, título/ícone seguem o disfarce, `after_cancel` do gerador e do tooltip, WER).
2. Rodar `2 - TESTAR TUDO` completo com o .exe novo.
3. Rodar o instalador e conferir as dicas (pendrive/PC/ambos, verde = combina) no menu de disfarces; abrir o .exe disfarçado e conferir que o TÍTULO da janela e o ícone são os do disfarce.
4. Rodar o pip-audit (ou o Testar Tudo) para confirmar que `filelock` 4.3.3 limpou os avisos.
5. Anotar em papel o SHA-256 do .exe que o instalador mostrou (ele não fica em arquivo; o `SHA256.txt` de `pacotes_NAO_MEXER` já está conferido, 152/152).

## Confirmado no Windows
- Baterias 7, 9 e 10 acham o .exe com nome disfarçado. Bateria 9: 10 OK. Bateria 10: 8+4+0 OK em ~2 min (Ghidra com `PreAnalise.java`, 84.426 strings, sem segredo fixo).
- Bateria 8: integridade 19/19, visual bruto 126/126, sem rastro 30/30, cobertura sem alerta (32%). Os diálogos de aparência agora são varridos.
- Itens 54 (tamanho mínimo da janela) e o bloqueio por inatividade nos testes: encerrados.
- Rodada completa de 08/12 (23:47 a 23:58, build ANTES de Limpeza Profunda e dos ícones novos): `2 - TESTAR TUDO` 6.203 [OK], 0 falhas, 42 pulados (zoom 150%/200% que o Windows não oferece); bateria 8 passou; bateria 9 passou; bateria 10 com 8 passaram e 1 aviso aceito; pip-audit limpo com `filelock` 4.3.3; Nmap, PSScriptAnalyzer, segredos e integridade do repositório sem alertas. O soak passou (331 s) e o limite de 3,0 s da tela de criação e o alerta de ~260 ms não geraram alerta nessa rodada.

## Corrigido, aguardando confirmação no Windows
- Ruído "main thread is not in main loop" do soak: o teste agora solta as imagens em cache antes do `root.destroy()` (`2_teste_gui_soak_longa_duracao.py`); a próxima rodada deve vir sem os 4 Tracebacks.
- Qualidade: Ruff, Vulture, mypy e Bandit limpos (ver "Aceitos").
- Disfarces: 6 virou Limpeza Profunda; 12 ícones recortados da arte escolhida e 3 desenhados.
- Título e ícone da janela seguem o disfarce do .exe (só se a aparência nunca foi escolhida dentro do programa).
- `filelock` 4.2.12 -> 4.3.3 (lock e `pacotes_NAO_MEXER`).
- WER sem heap (`WerSetFlags` no kernel32); `after_cancel` com `AttributeError` (gerador e tooltip `sair`).
- Bateria 1 (4 falhas do motor), bateria 2 (7 falhas de telas), `verificar_segredos.py` (falsos positivos em `.trail/cache`).

## Em aberto (precisam de resultado novo do Windows para agir)
- Tela de criação do cofre: 3,31 s contra limite de 3,0 s (`2_teste_gui_botoes.py`). Rodar a bateria 2 de novo e me mandar o resultado.
- Teste de fluidez (`TypeError` num lambda) e `soak` do núcleo: causas não comprovadas; analisar com o log se falharem de novo.
- Alerta de congelamento de ~260-270 ms num clique sorteado da tela principal (limite 250 ms): variação, baixa gravidade.
- Validação geral no Windows (itens 59-60 do MODELO_DE_AMEACAS).

## Aceitos / baixa gravidade
- CFG desligado, sem assinatura Authenticode, "DLL alterada" não percebida pelo programa (defesa: SHA-256 do .exe).
- Bandit (6 achados baixos), Ruff (9), Vulture (6) e mypy (22 no Windows): corrigidos em 2026-12-09 sem mudar comportamento (anotações de tipo, `# nosec`/`# noqa` com motivo, `zip(strict=True)`, f-string no `rmdir`, parâmetros não usados com `_`). Conferidos no Linux: Ruff `All checks passed`, Vulture 0, mypy só `windll` (que só falha fora do Windows), Bandit 0; falta a rodada no Windows para confirmar.
- Radon: 6 funções com complexidade F (`Cofre.abrir` 77, `_ler_planilha_arquivo` 75, `App.atualizar_lista` 63, `avaliar_forca` 58, `App._montar_detalhe` 52, `_linhas_para_registros` 43). Aceito: é só medida informativa, e refatorar funções assim, no código que abre o cofre, sem testar no Windows traria mais risco que ganho. Só mexer com os testes rodando junto.
- `checar_vazamentos` e `_mostrar_atalhos` pulados no visual bruto (são só caixas de mensagem).
