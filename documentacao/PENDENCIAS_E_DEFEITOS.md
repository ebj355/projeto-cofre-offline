# Pendências e defeitos conhecidos (atualizado em 2026-12-09)

## PRÓXIMOS PASSOS (anotado em 2026-12-09, para retomar em outro chat)

**Análise da rodada de 09/12 (Testar Tudo local + GitHub Actions)**
- Baterias 3 (pentest 24/24), 4 (nativo 39/39), 7 (compilação; avisos aceitos CFG/Authenticode), 8 (extras, 0 falhas), 9 (REA) e 10 (blindagem; aviso aceito da DLL) OK. Segredos e integridade locais OK.
- GitHub: `1_teste_fotos_cofre.py` e `1_teste_fotos_ataques.py` falhavam em 0,7 s porque `fotos_cofre.py` nunca foi enviado (não estava na lista do `ENVIAR PRO GITHUB.bat`). CORRIGIDO: o .bat agora envia TODAS as alterações e exclusões de arquivos já versionados (`git add -u -- .`) e os arquivos novos do projeto (`fotos_cofre.py`, `PLANO_AREA_DE_FOTOS.md`, `consolidar_logs_compilacao.ps1`, bat 4 do trail). Ficam fora de propósito: `CLAUDE.md`, `skills_plugins.txt`, `.claude/`. Detector de segredos rodado sobre exatamente esse conjunto: 0 achados.
- GitHub: `verificar_segredos.py` acusou `senha_secreta = "..."` em `1_teste_fotos_ataques.py:223` (senha falsa do teste). CORRIGIDO com `# pragma: allowlist secret`. (No PC o mesmo verificador deu 0 achados: o detect-secrets local não pegou essa linha; vale conferir por quê.)
- Local: `2_teste_gui_item_simples` (1 falha) e `2_teste_gui_visual_varredura` ("⇪ Caps" sobre "Crie uma senha longa") só falharam porque o Caps Lock estava LIGADO no PC (no GitHub passaram). Defeito real: o ícone de Caps aparecia num campo sem foco, ficava escuro sob o mouse e cobria a dica. CORRIGIDO em `cofre_senhas.py` (`_aviso_caps`/`_pista_entrada`): dentro do campo o ícone só aparece com o campo em foco e a dica cinza some enquanto ele está à vista. Conferido no Linux com Caps simulado (código antigo reproduz a falha do item_simples; o novo passa 30/30, caps_fido e varredura OK). Os testes de tela agora fixam o Caps como DESLIGADO (`2_TESTE_telas_e_botoes/sitecustomize.py`, carregado pelo `rodar_todos.py` em todo teste `gui/`; `COFRE_TESTE_CAPS_REAL=1` usa a tecla real): o teclado de quem roda não muda mais o resultado. `2_teste_gui_caps_fido.py` ganhou 3 verificações (ícone não cobre a dica; campo sem foco não mostra ícone), que falham no código antigo e passam no novo.
- `1_teste_pendrive_removido_no_meio_da_gravacao.py`: falha SÓ no Windows (local e GitHub), já na 1ª leitura ("ponto de partida"); no Linux passa 37/37. CAUSA ACHADA (10/12): defeito do TESTE, não do cofre. Os dados gravavam certo; o teste lia os nomes e chamava `fechar()`, que no Windows (e no Python 3.12+) ZERA na memória os textos dos itens; a lista do teste virava `'\x00...'`. Corrigido copiando os nomes antes de fechar. Reproduzido no Python 3.12 (teste antigo falha, novo passa 37/37).

- Sobras de teste (10/12): `limpar_artefatos_testes.py` reescrito: apaga TODAS as pastas temporárias dos testes (em %TEMP%, com os prefixos lidos automaticamente dos `mkdtemp` dos testes, e `_tmp_*` dentro de `testes/`), destravando somente-leitura; nunca toca em `CofreSenhas_em_uso_*`. O `2 - TESTAR TUDO` roda a limpeza no INÍCIO e no FIM (também `__pycache__`, `.mypy_cache`, `.ruff_cache`, `.pytest_cache`). Falta confirmar numa rodada no Windows.

- Janela muda durante os testes (10/12): agora cada bateria mostra `====== Bateria X de 10 ======` (número da pasta) e a cada 30 s uma linha `[VIVO]` com bateria, tempo e teste atual (`mostrar_que_esta_vivo.ps1`). Revisado só por leitura (sem PowerShell aqui): confirmar na próxima rodada no Windows.

**Do seu lado (Windows)**
1. Recompilar o .exe (mudaram `cofre_senhas.py`, `icones_marcas.py` e `instalar_cofre.ps1`: SHA-256 novo; anotar em papel).
2. Rodar `2 - TESTAR TUDO ... CAPTURAS` (gera PNGs em `testes\resultados\capturas\<teste>\`) e mandar o resultado + algumas capturas.
3. Conferir na tela do instalador o novo visual (quadro "O QUE VAI ACONTECER", `=====` por etapa, `[OK] ... concluída`); se o PowerShell reclamar de sintaxe, mandar o erro.
4. Enviar para o GitHub e ver se o job do Windows passa (o falso "segredo" dos PNGs de `icones_marcas.py` foi isento em `verificar_segredos.py`).
5. Rodar o teste novo das fotos e os 2 novos da pasta 1 no Windows (`1_teste_fotos_cofre.py`, `1_teste_fotos_ataques.py`, `1_teste_pendrive_removido_no_meio_da_gravacao.py`, `1_teste_mudancas_de_09_12_icones_capturas_ferramentas.py`).

**Para o Claude fazer**
- Descobrir por que a interface "se monta na frente" do usuário: analisar as capturas da bateria; suspeitas = avatares da lista (Pillow na hora de desenhar), `_aquecer_cache` depois de abrir, troca desbloqueio -> tela principal. Depois transformar em teste automático.
- Confirmar que o `__del__` seguro do Tk (`Image.__del__`) acabou com as 297 linhas de ruído (só a próxima rodada mostra).
- Área de fotos: Etapa 1 feita (`fotos_cofre.py`, sem tela). Faltam as Etapas 2 a 6 de `PLANO_AREA_DE_FOTOS.md` (validação com Pillow em processo separado, integração, tela, instalador, documentação). A Etapa 3 (mexe em `cofre_senhas.py`: `_todas_as_copias`, `destruir`, `apagar_copias`, `meta`) e a 5 exigem confirmação do usuário antes de gravar. Decidir na Etapa 3 o contador anti-rollback do índice (hoje um `indice.dat` antigo recolocado reabre).
- Padronizar com `-----` os blocos de perguntas da Preparação do instalador (opcional).
- Itens antigos: tela de criação 3,31 s vs 3,0 s; `TypeError` do teste de fluidez; causa do soak não comprovada; alerta de ~260 ms; itens 59-60 do MODELO_DE_AMEACAS; contato de segurança em `SECURITY.md` (não perguntar de novo).
- Radon: 6 funções grandes aceitas (não refatorar sem pedido).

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
- Rodada de 09/12 (build com Limpeza Profunda e ícones novos): 188 de 188 etapas ok, 0 falhas reais, soak 328,6 s sem vazamento. Sobrou só o ruído "main thread is not in main loop" (297 linhas em ~15 testes de tela): corrigido em `cofre_senhas.py` (`Image.__del__` seguro) e na lista de revisadas do pentest; precisa de nova compilação e rodada para confirmar que o ruído sumiu. `TODOS_OS_ERROS.txt` agora mostra só falhas reais.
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
