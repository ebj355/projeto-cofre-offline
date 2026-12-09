# Pendências e defeitos conhecidos (atualizado em 2026-12-09)

## Do seu lado (Windows), nesta ordem
1. Recompilar o .exe (mudou: título/ícone seguem o disfarce, `after_cancel` do gerador e do tooltip, WER).
2. Rodar `2 - TESTAR TUDO` completo com o .exe novo.
3. Abrir o .exe disfarçado e conferir que o TÍTULO da janela e o ícone são os do disfarce.
4. Rodar o pip-audit (ou o Testar Tudo) para confirmar que `filelock` 4.3.3 limpou os avisos.
5. Atualizar o hash do .exe e o LEIA-ME.txt em `pacotes_NAO_MEXER/SHA256.txt`.
6. Preencher o contato de segurança em `documentacao/SECURITY.md` (placeholder).

## Confirmado no Windows
- Baterias 7, 9 e 10 acham o .exe com nome disfarçado. Bateria 9: 10 OK. Bateria 10: 8+4+0 OK em ~2 min (Ghidra com `PreAnalise.java`, 84.426 strings, sem segredo fixo).
- Bateria 8: integridade 19/19, visual bruto 126/126, sem rastro 30/30, cobertura sem alerta (32%). Os diálogos de aparência agora são varridos.
- Itens 54 (tamanho mínimo da janela) e o bloqueio por inatividade nos testes: encerrados.

## Corrigido, aguardando confirmação no Windows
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
- Bandit, Ruff, mypy, Radon, Vulture; ruído "main thread is not in main loop" do `Image.__del__`.
- `checar_vazamentos` e `_mostrar_atalhos` pulados no visual bruto (são só caixas de mensagem).
