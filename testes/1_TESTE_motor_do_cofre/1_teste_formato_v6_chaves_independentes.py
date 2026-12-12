"""Formato COFRE06: cada camada da cifra (ChaCha20-Poly1305 e AES-256-GCM) tem a sua PRÓPRIA chave aleatória, embrulhada em
separado no cabeçalho. Confere as primitivas, o cabeçalho, a independência das camadas e os 3 modos de cofre novo."""
import os, sys, struct, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
import cofre_senhas as c

FAL = []
def ok(cond, nome):
    """Registra uma verificação."""
    print(("  [OK] " if cond else "  [FALHOU] ") + nome)
    if not cond:
        FAL.append(nome)

def levanta(exc, f):
    """True se f() levanta exc."""
    try:
        f()
    except exc:
        return True
    except Exception:
        return False
    return False

print("== 1) primitivas")
d = c._dek_nova()
ok(len(d) == 64 and d[:32] != d[32:], "_dek_nova: 64 bytes, duas metades diferentes")
ok(c._dek_nova() != c._dek_nova(), "_dek_nova: cada chamada é diferente")
kek = os.urandom(32)
n, w = c._embrulhar_dek(kek, d)
ok(len(n) == 24 and len(w) == 96, "embrulho v6: nonce 24 e embrulho 96 bytes")
ok(c._desembrulhar_dek(kek, n, w) == d, "ida e volta devolve as 64 bytes")
ok(levanta(InvalidTag, lambda: c._desembrulhar_dek(os.urandom(32), n, w)), "chave de embrulho errada: InvalidTag")
ok(levanta(InvalidTag, lambda: c._desembrulhar_dek(kek, n, w[48:] + w[:48])), "metades do embrulho trocadas de lugar: InvalidTag")
ok(levanta(InvalidTag, lambda: c._desembrulhar_dek(kek, n[12:] + n[:12], w)), "nonces trocados de lugar: InvalidTag")
ok(levanta(InvalidTag, lambda: c._desembrulhar_dek(kek, n[:12], w)), "tamanho de nonce/embrulho incoerente: InvalidTag")
ok(levanta(ValueError, lambda: c._embrulhar_dek(kek, os.urandom(32))), "chave interna de 32 bytes (formato inexistente) é recusada")
ok(levanta(InvalidTag, lambda: c._subchaves(os.urandom(32))), "subchaves de uma chave de 32 bytes: recusadas")

print("== 2) camadas independentes")
def hk(info, ikm):
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=info).derive(ikm)
k_cha, k_aes = c._subchaves(d)
ok(k_cha == hk(b"cofre-v6-camada-chacha20", d[:32]) and k_aes == hk(b"cofre-v6-camada-aes256", d[32:]),
   "cada camada deriva só da SUA metade")
outra = d[:32] + os.urandom(32)
a2, b2 = c._subchaves(outra)
ok(a2 == k_cha and b2 != k_aes, "mudar a 2ª metade muda só a camada AES; a ChaCha continua igual")
outra = os.urandom(32) + d[32:]
a3, b3 = c._subchaves(outra)
ok(a3 != k_cha and b3 == k_aes, "mudar a 1ª metade muda só a camada ChaCha; a AES continua igual")
f1 = os.urandom(32)
ck = c._chave_dados(d, f1)
ok(len(ck) == 64 and ck != d and c._chave_dados(d, os.urandom(32)) != ck and c._chave_dados(d, None) == d, "fator FIDO mistura nas duas metades")

print("== 3) cofres novos nos 3 modos")
SENHA = "cavalo azul come pizza na chuva"      # pragma: allowlist secret
for modo, nome in ((c.MODO_OU, "senha OU chave"), (c.MODO_E, "senha E chave"), (c.MODO_S, "só senha")):
    p = os.path.join(tempfile.mkdtemp(prefix="v6_"), "t.dat")
    orig = c.nova_chave_acesso
    vis = {}
    def esp():
        kb, txt = orig(); vis["t"] = txt.encode().decode(); return kb, txt
    c.nova_chave_acesso = esp
    v = c.Cofre.criar(p, SENHA, 5, modo, "alto")
    c.nova_chave_acesso = orig
    chave = vis.get("t")
    v.registros.append(c.novo_item(servico="Banco", login="eduardo", senha="S3nh@-Banco-1!", grupo="G1"))
    v.salvar(); v.fechar()
    bruto = open(p, "rb").read()
    ok(bruto[:8] == b"COFRE06\x00", f"{nome}: o arquivo novo é COFRE06")
    h = c._ler_cabecalho(bruto)
    ok(len(h["nonce_pw"]) == 24 and len(h["wrap_pw"]) == 96 and len(h["nonce_k"]) == 24 and len(h["wrap_k"]) == 96,
       f"{nome}: cabeçalho lido com nonces de 24 e embrulhos de 96 bytes")
    ok(h["hl"] == c.HEADER_LEN6, f"{nome}: tamanho do cabeçalho = HEADER_LEN6")
    kw = {"senha": SENHA}
    if modo == c.MODO_E:
        kw["chave"] = chave
    a = c.Cofre.abrir(p, **kw)
    ok(len(a.dek) == 64 and [r["servico"] for r in a.registros] == ["Banco"], f"{nome}: abre com a chave de 64 bytes e os registros")
    a.fechar()
    if modo == c.MODO_OU:
        b = c.Cofre.abrir(p, chave=chave)
        ok([r["servico"] for r in b.registros] == ["Banco"], f"{nome}: abre só com a chave de acesso")
        b.fechar()
    try:
        c.Cofre.abrir(p, senha="senha errada com bastante tamanho", **({"chave": chave} if modo == c.MODO_E else {}))
        errou = False
    except c.SenhaIncorreta as e:
        errou = True
    ok(errou, f"{nome}: senha errada recusada (SenhaIncorreta)")
    ok(c.tentativas_restantes(p) == 4, f"{nome}: a senha errada gastou 1 tentativa (restam 4)")

print("== 4) cabeçalho: um bit trocado é 'arquivo danificado', nunca 'senha errada'")
p = os.path.join(tempfile.mkdtemp(prefix="v6h_"), "t.dat")
v = c.Cofre.criar(p, SENHA, 5, c.MODO_S, "alto"); v.fechar()
bruto = bytearray(open(p, "rb").read())
estranhos = []
for pos in range(c.HEADER_LEN6):
    if pos == 0 and False:
        continue
    cp = bytearray(bruto); cp[pos] ^= 0x01
    try:
        c._ler_cabecalho(bytes(cp)); estranhos.append(pos)
    except (c.ArquivoCorrompido, c.ArquivoInvalido):
        pass
    except Exception as e:
        estranhos.append((pos, type(e).__name__))
ok(not estranhos, f"todos os {c.HEADER_LEN6} bytes do cabeçalho: bit trocado é recusado como danificado/inválido ({estranhos[:3]})")
nome_ruim = bytearray(bruto); nome_ruim[:8] = b"COFRE01\x00"
ok(c._e_cofre_com_nome_danificado(bytes(nome_ruim)), "nome do formato v6 danificado (virou o do v1) é reconhecido como dano")
ok(not c._e_cofre_com_nome_danificado(bytes(os.urandom(len(bruto)))), "arquivo qualquer não é tomado por cofre danificado")

print("== 5) troca de senha gira as DUAS metades")
v = c.Cofre.abrir(p, senha=SENHA)
antes = bytes(v.dek)
v.trocar_senha("outra senha bem comprida e forte 77")
depois = bytes(v.dek)
ok(len(depois) == 64 and depois[:32] != antes[:32] and depois[32:] != antes[32:], "as duas metades mudam")
v.fechar()
ok(levanta(c.SenhaIncorreta, lambda: c.Cofre.abrir(p, senha=SENHA)), "a senha velha não abre mais")
w = c.Cofre.abrir(p, senha="outra senha bem comprida e forte 77"); w.fechar()
ok(True, "a senha nova abre")

print("\nFALHAS:", len(FAL))
for f in FAL:
    print("  -", f)
sys.exit(1 if FAL else 0)
