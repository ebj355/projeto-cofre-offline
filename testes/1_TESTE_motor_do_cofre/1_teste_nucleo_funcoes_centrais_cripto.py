"""Testes DIRETOS (unitários) das funções centrais de cripto/chave/memória que ainda não tinham teste próprio
(item 57 do MODELO_DE_AMEACAS). As outras peças (derivar_chave, _subchaves, _embrulhar, selar/abrir chave, força
da senha) já têm teste em 1_teste_nucleo_vetores_criptograficos.py, 1_teste_chave_selada.py e 1_teste_forca.py.

O que este arquivo confere, peça por peça:
1) _fator_total: sem computador autorizado devolve o fator FIDO IGUAL (formato antigo, byte a byte); com ele, mistura
   os dois e o resultado muda se qualquer um mudar (o computador é fator A MAIS, nunca substitui o FIDO);
2) _kek_pc e as demais derivações HKDF: determinísticas, 32 bytes, o sal importa, e "separação de domínio" (com a
   MESMA entrada, cada função dá uma chave diferente - uma não pode servir no lugar da outra);
3) _chave_dados: sem FIDO devolve a própria chave interna; com FIDO, outra chave;
4) exigir_memoria / derivar_chave: sem memória livre suficiente recusam com MemoryError ANTES de rodar o Argon2;
5) _decifrar_dados: ida e volta com a cascata (ChaCha20 dentro do AES-GCM); 1 bit adulterado, chave errada ou AAD
   errado são recusados; contagem/hash interno dos itens que não batem viram ErroEstruturaInterna;
6) _zerar: o bytearray fica todo em zeros (inclusive vazio, sem erro);
7) abrir_chave_selada: dado curto ou sem a marca do formato é recusado com mensagem clara.
Só dados falsos, em memória; nenhum arquivo de cofre é criado."""
import os, secrets, sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
import cofre_senhas as c
from cryptography.exceptions import InvalidTag

falhas = []
def ok(cond, nome):
    """Registra uma verificação (mostra [OK] ou [FALHOU])."""
    print(("  [OK] " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)

def recusa(func, erro, nome):
    """Confere que func() levanta a exceção 'erro' (e não outra, nem nenhuma)."""
    try:
        func()
    except erro:
        ok(True, nome)
    except Exception as ex:                       # exceção ERRADA também é falha (perderia a causa certa)
        ok(False, f"{nome} (levantou {type(ex).__name__})")
    else:
        ok(False, f"{nome} (não recusou)")

fido, pc = secrets.token_bytes(32), secrets.token_bytes(32)

print("1) _fator_total (FIDO + computador autorizado)")
ok(c._fator_total(fido, None) is fido, "sem computador: devolve o fator FIDO exatamente igual (formato antigo)")
ok(c._fator_total(None, None) is None, "sem FIDO e sem computador: nenhum fator")
t = c._fator_total(fido, pc)
ok(isinstance(t, bytes) and len(t) == 32, "com computador: fator de 32 bytes")
ok(t == c._fator_total(fido, pc), "mesma entrada = mesmo fator (determinístico)")
ok(t not in (fido, pc), "o fator misturado não é nenhum dos dois sozinho")
ok(c._fator_total(secrets.token_bytes(32), pc) != t, "FIDO diferente = fator diferente")
ok(c._fator_total(fido, secrets.token_bytes(32)) != t, "computador diferente = fator diferente")
so_pc = c._fator_total(None, pc)
ok(isinstance(so_pc, bytes) and len(so_pc) == 32 and so_pc != pc, "só computador (sem FIDO): ainda derivado, nunca o segredo cru")

print("\n2) _kek_pc e separação de domínio das derivações HKDF")
mat, sal = secrets.token_bytes(32), secrets.token_bytes(16)
k = c._kek_pc(mat, sal)
ok(len(k) == 32 and k == c._kek_pc(mat, sal), "_kek_pc: 32 bytes e determinística")
ok(c._kek_pc(mat, secrets.token_bytes(16)) != k, "_kek_pc: sal diferente = chave diferente")
ok(c._kek_pc(secrets.token_bytes(32), sal) != k, "_kek_pc: outro computador = chave diferente")
todas = {
    "_kek_pc": c._kek_pc(mat, sal),
    "kek_da_chave": c.kek_da_chave(mat, sal),
    "_kek_recuperacao": c._kek_recuperacao(mat, sal),
    "_kek_fido": c._kek_fido(mat),
    "_chave_dados": c._chave_dados(mat[:16], mat[16:]),
    "_fator_total": c._fator_total(mat[:16], mat[16:]),
    "kek_combinada": c.kek_combinada(mat[:16], mat[16:], sal),
}
ok(len(set(todas.values())) == len(todas), "com a MESMA entrada, cada derivação dá uma chave diferente das outras")
ok(mat not in todas.values(), "nenhuma derivação devolve o material de entrada cru")

print("\n3) _chave_dados (chave interna, com e sem FIDO)")
dek = secrets.token_bytes(32)
ok(c._chave_dados(dek, None) is dek, "sem FIDO: a própria chave interna")
cd = c._chave_dados(dek, fido)
ok(len(cd) == 32 and cd != dek and cd == c._chave_dados(dek, fido), "com FIDO: outra chave, determinística")
ok(c._chave_dados(dek, secrets.token_bytes(32)) != cd, "FIDO diferente = chave dos dados diferente")

print("\n4) exigir_memoria / derivar_chave sem memória livre")
original = c.memoria_fisica_livre
chamou_argon = []
hash_original = c.hash_secret_raw
try:
    c.memoria_fisica_livre = lambda: 1024 * 1024            # só 1 MiB "livre"
    recusa(lambda: c.exigir_memoria(65536), MemoryError, "pouca memória: exigir_memoria recusa com MemoryError")
    c.hash_secret_raw = lambda **kw: chamou_argon.append(1) or b"\0" * 32
    recusa(lambda: c.derivar_chave("x", b"s" * 16, 1, 65536, 1), MemoryError, "pouca memória: derivar_chave recusa")
    ok(not chamou_argon, "o Argon2 nem chega a rodar quando falta memória")
    c.memoria_fisica_livre = lambda: None                    # não deu para medir: não bloqueia
    c.exigir_memoria(65536); ok(True, "memória desconhecida (None): não bloqueia")
    c.memoria_fisica_livre = lambda: 65536 * 1024 * 2        # o dobro do pedido: passa (folga de 25%)
    c.exigir_memoria(65536); ok(True, "memória suficiente (com folga de 25%): passa")
    c.memoria_fisica_livre = lambda: int(65536 * 1024 * 1.2)  # acima do pedido, abaixo da folga: recusa
    recusa(lambda: c.exigir_memoria(65536), MemoryError, "memória acima do pedido mas sem a folga de 25%: recusa")
finally:
    c.memoria_fisica_livre = original
    c.hash_secret_raw = hash_original

print("\n5) _decifrar_dados (cascata ChaCha20 + AES-GCM)")
def montar(itens, chave, aad=b"cabecalho-falso", versao=5):
    """Cifra igual ao Cofre._salvar_sem_trava (sem gravar arquivo) e devolve (h, bruto)."""
    dados = c._json_do_cofre(itens, {"seq": 1})
    nonce_c, nonce_a = secrets.token_bytes(12), secrets.token_bytes(12)
    k_cha, k_aes = c._subchaves(chave)
    corpo = c.AESGCM(k_aes).encrypt(nonce_a, c.ChaCha20Poly1305(k_cha).encrypt(nonce_c, bytes(dados), aad), aad)
    prefixo = b"P" * 7                                          # simula o cabeçalho antes da seção de dados
    h = {"versao": versao, "ini_dados": len(prefixo), "nonce_a": nonce_a, "nonce_c": nonce_c, "aad": aad}
    return h, prefixo + corpo

itens = [{"id": "a1", "titulo": "Banco", "senha": "falsa-123"}, {"id": "b2", "titulo": "Email", "senha": "falsa-456"}]
chave = secrets.token_bytes(32)
h, bruto = montar(itens, chave)
lidos, meta = c._decifrar_dados(chave, h, bruto)
ok([r["id"] for r in lidos] == ["a1", "b2"] and lidos[0]["senha"] == "falsa-123", "ida e volta devolve os mesmos itens")
ok(meta.get("seq") == 1, "ida e volta devolve o meta (contador de salvamentos)")
recusa(lambda: c._decifrar_dados(secrets.token_bytes(32), h, bruto), InvalidTag, "chave errada é recusada")
recusa(lambda: c._decifrar_dados(chave, dict(h, aad=b"outro-cabecalho"), bruto), InvalidTag,
       "cabeçalho (AAD) diferente é recusado")
ruim = bytearray(bruto); ruim[-1] ^= 1
recusa(lambda: c._decifrar_dados(chave, h, bytes(ruim)), InvalidTag, "1 bit adulterado nos dados é recusado")
# manifesto interno adulterado ANTES de cifrar (simula alguém com a chave trocando itens sem refazer o hash)
dados_ok = bytes(c._json_do_cofre(itens, {})).rstrip(b"\0")
import json
conteudo = json.loads(dados_ok)
conteudo["n"] = conteudo["n"] + 1
def cifrar_conteudo(obj):
    """Cifra um conteúdo JSON arbitrário com a mesma cascata."""
    texto = json.dumps(obj).encode()
    nc, na = secrets.token_bytes(12), secrets.token_bytes(12)
    k_cha, k_aes = c._subchaves(chave)
    corpo = c.AESGCM(k_aes).encrypt(na, c.ChaCha20Poly1305(k_cha).encrypt(nc, texto, b"x"), b"x")
    return {"versao": 5, "ini_dados": 0, "nonce_a": na, "nonce_c": nc, "aad": b"x"}, corpo
recusa(lambda: c._decifrar_dados(chave, *cifrar_conteudo(conteudo)), c.ErroEstruturaInterna,
       "contagem de itens que não bate vira ErroEstruturaInterna")
# o hash interno cobre a contagem e os IDs (o conteúdo de cada item já é protegido pela cifra autenticada)
conteudo = json.loads(dados_ok); conteudo["itens"][0]["id"] = "trocado"
recusa(lambda: c._decifrar_dados(chave, *cifrar_conteudo(conteudo)), c.ErroEstruturaInterna,
       "item trocado (ID diferente) sem refazer o hash interno vira ErroEstruturaInterna")
recusa(lambda: c._decifrar_dados(chave, *cifrar_conteudo({"itens": "nao-e-lista"})), c.ErroEstruturaInterna,
       "lista de itens fora do formato vira ErroEstruturaInterna")

print("\n6) _zerar (apagar bytearray)")
buf = bytearray(b"segredo-falso-123")
c._zerar(buf)
ok(buf == bytearray(len(buf)), "bytearray fica todo em zeros (mesmo tamanho)")
vazio = bytearray()
c._zerar(vazio); ok(vazio == bytearray(), "bytearray vazio: sem erro")

print("\n7) abrir_chave_selada com dado inválido")
s16 = secrets.token_bytes(16)
recusa(lambda: c.abrir_chave_selada(b"curto", s16, s16[:12], s16), c.ChaveMalFormada, "dado curto é recusado")
recusa(lambda: c.abrir_chave_selada(b"X" * 100, s16, s16[:12], s16), c.ChaveMalFormada,
       "dado sem a marca do formato é recusado")

print("\nFALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
