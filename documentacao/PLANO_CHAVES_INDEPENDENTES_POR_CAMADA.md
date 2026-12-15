> **Nota (12/12/2026):** este plano previa migração de cofres v5. Decidiu-se depois que COFRE06 é o único formato; migração, `.pre-v6` e fixtures v5 foram removidos. Os trechos de migração abaixo são histórico.

# Chaves independentes por camada (formato COFRE06) - Plano de implementação

> **Para quem executar:** usar superpowers:executing-plans (ou subagent-driven-development). Passos com `- [ ]`.

**Objetivo:** cada camada da cascata (ChaCha20-Poly1305 por dentro, AES-256-GCM por fora) passa a ter sua própria chave interna aleatória, guardada embrulhada separadamente no cabeçalho. Hoje as duas saem da MESMA chave interna (DEK) por HKDF (`_subchaves`).

**Arquitetura:** a DEK de 32 bytes vira um par de 64 bytes (`dek_cha` e `dek_aes`, cada uma de `secrets.token_bytes(32)`). Cada metade é embrulhada por AES-GCM em separado (nonce próprio, AAD com rótulo próprio, para uma metade não poder ser trocada pela outra). Os fatores FIDO/computador/recuperação NÃO mudam: continuam embrulhando 32 bytes com `_embrulhar`. Só os 8 pontos que embrulham a DEK passam a usar `_embrulhar_dek`.

**Stack:** Python 3.13, cryptography (AESGCM, ChaCha20Poly1305, HKDF), argon2-cffi. Sem dependência nova.

**Spec:** pedido do usuário de 11/12/2026 ("quero chave separada"); formato atual em `cofre_senhas.py` (MAGIC COFRE05, `_ler_cabecalho`, `_decifrar_dados`, `Cofre.salvar`).

## Restrições globais
- Cofres COFRE01 a COFRE05 continuam abrindo exatamente como hoje (caminho legado intacto, byte a byte).
- Nenhuma dependência nova; `requirements` e `instalar_cofre.ps1` não mudam.
- Ganho honesto a documentar: as duas metades continuam embrulhadas pelas MESMAS chaves de acesso (senha/chave). Quem descobre a senha abre as duas camadas. O ganho é contra vazamento da chave de UMA camada, não contra senha fraca.
- Antes de gravar v6 por cima de um cofre, guardar cópia do arquivo antigo e só trocar depois de reabrir o novo e conferir que os registros são idênticos.
- Contador de tentativas e autodestruição: o comportamento não muda; a migração nunca gasta nem devolve tentativa.
- Mensagens ao usuário em português do Brasil; senhas de teste com `# pragma: allowlist secret`.

## Foco da revisão (casos que os testes das tarefas precisam cobrir)
1. Queda de energia no meio da migração: o arquivo v5 continua intacto e abre.
2. Embrulho da camada ChaCha colocado no lugar da AES (ou o contrário) é recusado.
3. Um bit trocado no cabeçalho v6 (inclusive no nome do formato) é "arquivo danificado", não "senha incorreta", e não gasta tentativa.
4. Cópias `.bak` v5 deixadas após a migração não disparam o aviso de reversão nem quebram `_maior_seq_nas_copias`.
5. Modos senha-ou-chave, senha-e-chave, só senha, com e sem FIDO e computador autorizado, todos abrem, trocam senha (rotação da DEK) e regravam em v6.

## Mapa de arquivos
- `cofre_senhas.py`: constantes do formato (≈499-520), embrulhos/subchaves (≈1241-1275), `_hl_do_magic`, `_ler_cabecalho`, `_e_v5_com_nome_danificado` (≈2810-2880), `_decifrar_dados` (≈3053), `Cofre.__init__/criar/abrir/salvar` e os 3 pontos de rotação da DEK (≈5039-5613), `_maior_seq_nas_copias`.
- `testes/1_TESTE_motor_do_cofre/`: novos `1_teste_formato_v6_chaves_independentes.py` e `1_teste_migracao_v5_para_v6.py`; fixtures em `testes/1_TESTE_motor_do_cofre/fixtures_v5/`.
- Docs: `documentacao/MODELO_DE_AMEACAS.md` (Adendo 82), `testes/*/INDICE.md`, `PLANO_DE_TESTES.md`, `COMO_RODAR_OS_TESTES.md`, `O_QUE_FALTA.md`.

---

### Tarefa 1: Cofres v5 de referência (antes de mudar qualquer código)
**Arquivos:** criar `testes/1_TESTE_motor_do_cofre/fixtures_v5/` (um cofre por modo: OU, E, S) e `1_teste_migracao_v5_para_v6.py`.
**Produz:** arquivos v5 gerados pelo código ATUAL, com parâmetros Argon2 mínimos aceitos por `_validar_params`, senha de teste fixa e 3 registros conhecidos.
- [ ] Gerar os 3 cofres com `Cofre.criar` do código atual e gravar o JSON dos registros esperados ao lado.
- [ ] Teste `test_v5_abre_e_confere_registros` (3 modos): abre cada fixture e compara com o JSON. Rodar: deve PASSAR já.
- [ ] Commit.

### Tarefa 2: Primitivas v6
**Arquivos:** `cofre_senhas.py` (≈1241-1275); teste `1_teste_formato_v6_chaves_independentes.py`.
**Produz:** `_embrulhar_dek(kek, dek64) -> tuple[bytes, bytes]` (nonce de 24 bytes = nonce_cha+nonce_aes; embrulho de 96 bytes = 48+48); `_desembrulhar_dek(kek, nonce24, embrulho96) -> bytes` (64 bytes; `InvalidTag` se errado); `_dek_nova() -> bytes` (64 bytes: duas chamadas independentes de `secrets.token_bytes(32)`); `_chave_dados_v6(dek64, fator) -> bytes` (64 bytes; sem fator devolve a própria `dek64`; com fator, HKDF por metade, `info` `cofre-v6-dados-cha` e `cofre-v6-dados-aes`); `_subchaves_v6(chave64) -> tuple[bytes, bytes]` (HKDF por metade, `info` `cofre-v6-camada-chacha20` e `cofre-v6-camada-aes256`). AAD dos embrulhos: `b"COFRE06\x00cha"` e `b"COFRE06\x00aes"`. <!-- pragma: allowlist secret -->
- [ ] Testes: ida e volta; metades diferentes entre si; trocar a ordem das metades no embrulho falha com `InvalidTag`; `_subchaves_v6` não depende da outra metade (mudar `chave64[32:]` não altera `k_cha`).
- [ ] Rodar (falham), implementar, rodar (passam), commit.

### Tarefa 3: Cabeçalho COFRE06
**Arquivos:** `cofre_senhas.py` constantes e funções de leitura.
**Produz:** `MAGIC = b"COFRE06\x00"`, `MAGIC_V5 = b"COFRE05\x00"` (o atual); `HEADER_FMT6 = ">8sIIBBB16s24s96s16s24s96s12s12s8s"` e `HEADER_LEN6`; `_hl_do_magic` aceita o v6; `_ler_cabecalho` devolve `versao: 6` com `nonce_pw/wrap_pw/nonce_k/wrap_k` de 24 e 96 bytes; checksum conferido ANTES de tudo (como no v5); `_e_v5_com_nome_danificado` generalizada para o v6 (nome danificado do v6 vira "arquivo danificado"); `_assinatura` e `info_cofre` funcionam com o v6.
- [ ] Testes: cabeçalho v6 ida e volta; bit trocado em qualquer posição do cabeçalho -> `ArquivoCorrompido` sem gastar tentativa; v5 continua lendo igual.
- [ ] Implementar, rodar, commit.

### Tarefa 4: Criar, abrir, salvar e girar a DEK em v6
**Arquivos:** `cofre_senhas.py`: `Cofre.criar` (≈5102), `abrir` (≈5195-5280), `salvar` (≈5380-5410), rotação da DEK em ≈5555, 5582, 5609.
**Interfaces:** consome as primitivas da Tarefa 2. `Cofre` guarda `self.dek` de 64 bytes quando o arquivo é v6 e de 32 quando legado; `salvar` escolhe `_subchaves_v6/_chave_dados_v6` pelo tamanho; cofres legados continuam regravados em v5 até a Tarefa 5.
- [ ] Testes: cofre novo nasce v6 em cada modo; troca de senha gira a DEK (64 bytes novos, cofre antigo não abre mais com a senha velha); com FIDO e com computador autorizado; senha errada gasta 1 tentativa como hoje.
- [ ] Implementar os 8 pontos de embrulho/desembrulho da DEK; manter `_embrulhar` para fatores.
- [ ] Rodar a bateria 1 inteira no Linux; commit.

### Tarefa 5: Migração v5 -> v6
**Arquivos:** `cofre_senhas.py`: `Cofre.atualizar_formato(senha, chave_bytes=None)`; ação "Atualizar formato do cofre" no menu ⋯ (aparece só em cofre legado).
**Produz:** sequência: copiar o arquivo atual para `<cofre>.antes-do-v6`; gerar DEK de 64 bytes; embrulhar com os mesmos KEKs; gravar `<cofre>.v6.tmp`; reabrir o `.tmp` com as mesmas credenciais e comparar os registros; só então `os.replace`. Falta de credencial para algum embrulho (por exemplo modo OU sem a chave) = não migra e explica o motivo.
- [ ] Testes com as fixtures da Tarefa 1: migra os 3 modos e os registros batem; simular queda (exceção entre gravar o `.tmp` e o `replace`) deixa o v5 intacto; `.tmp` corrompido é recusado.
- [ ] Teste de UI sem janela real (padrão de `gui_*`): a ação só aparece em cofre legado.
- [ ] Implementar, rodar, commit.

### Tarefa 6: Cópias, backups e reversão
**Arquivos:** `cofre_senhas.py`: `_maior_seq_nas_copias`, restauração de cópia, backup do cofre/chave.
- [ ] Teste: depois de migrar, `.bak1/.bak2` ainda v5 não geram `alerta_reversao` nem exceção; restaurar uma cópia v5 continua possível com a senha e é oferecida a atualização.
- [ ] Ajustar `_maior_seq_nas_copias` para ignorar (sem erro) cópias que a chave atual não abre; rodar e commitar.

### Tarefa 7: Testes de todas as baterias, documentação e recompilação
- [ ] Registrar os 2 testes novos nos `INDICE.md`/`PLANO_DE_TESTES.md`/`COMO_RODAR_OS_TESTES.md`; Adendo 82 no `MODELO_DE_AMEACAS.md` (o ganho e o limite descritos nas restrições globais); `O_QUE_FALTA.md`.
- [ ] Rodar no Linux: bateria 1 e 3 (ataques simulados, incluindo os testes de formato/adulteração) e ruff.
- [ ] Recalcular o hash combinado; o usuário recompila e roda `2 - TESTAR TUDO` no Windows (junto com a recompilação pendente de AVIF/compressão).

## Autoverificação do plano
- Cobertura: pedido (duas chaves aleatórias, cada uma embrulhada) = Tarefas 2 e 4; compatibilidade = 1, 5 e 6; documentação = 7.
- Tipos consistentes: nonce 24 e embrulho 96 em todo lugar (Tarefas 2, 3, 4).
- Risco principal: ponto de falha único na migração; mitigado pela cópia, pelo `.tmp` e pela conferência dos registros.
