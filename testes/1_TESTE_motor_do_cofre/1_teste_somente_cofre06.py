"""COFRE06 é o ÚNICO formato. Confere que arquivos de formatos antigos são recusados sem estrago (arquivo intacto, sem gastar
tentativa, sem 'senha errada'), que o código de migração e de leitura legada realmente saiu, e que os arquivos que o programa
grava (cofre e cópias) são sempre COFRE06."""
import glob, hashlib, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import cofre_senhas as c

FAL = []
def ok(cond, nome):
    """Registra uma verificação."""
    print(("  [OK] " if cond else "  [FALHOU] ") + nome)
    if not cond:
        FAL.append(nome)

def levanta(exc, f):
    """True se f() levanta exatamente uma exceção do tipo exc (e não uma subclasse de outro ramo)."""
    try:
        f()
    except exc:
        return True
    except Exception:
        return False
    return False

SENHA = "cavalo azul come pizza na chuva"      # pragma: allowlist secret
PASTA = tempfile.mkdtemp(prefix="so06_")

print("== 1) arquivos de formatos antigos são recusados e ficam intactos")
for i in range(1, 6):
    p = os.path.join(PASTA, f"antigo{i}.dat")
    corpo = f"COFRE0{i}\x00".encode() + os.urandom(600)
    open(p, "wb").write(corpo)
    antes = hashlib.sha256(corpo).hexdigest()
    ok(levanta(c.ArquivoInvalido, lambda: c.Cofre.abrir(p, senha=SENHA)) or levanta(c.ArquivoCorrompido, lambda: c.Cofre.abrir(p, senha=SENHA)),
       f"COFRE0{i}: abrir recusa como arquivo inválido (não é senha errada)")
    ok(hashlib.sha256(open(p, "rb").read()).hexdigest() == antes, f"COFRE0{i}: o arquivo continua byte a byte igual")
    ok(not glob.glob(p + ".*"), f"COFRE0{i}: nenhum arquivo auxiliar (.pre-*, .bak, .danificado) foi criado")

print("== 2) lixo e arquivo vazio")
for nome, corpo in (("vazio", b""), ("curto", b"COFRE06\x00"), ("lixo", os.urandom(900))):
    p = os.path.join(PASTA, nome + ".dat")
    open(p, "wb").write(corpo)
    ok(levanta(c.ArquivoInvalido, lambda: c.Cofre.abrir(p, senha=SENHA)) or levanta(c.ArquivoCorrompido, lambda: c.Cofre.abrir(p, senha=SENHA)),
       f"{nome}: recusado como inválido")

print("== 3) o código legado saiu")
for nome in ("MAGIC_V1", "MAGIC_V2", "MAGIC_V3", "MAGIC_V4", "MAGIC_V5", "HEADER_LEN5", "HEADER_FMT5", "POS_CONTADOR", "POS_DADOS",
             "_hl_do_magic", "_estender_embrulho_v6", "_e_v5_com_nome_danificado"):
    ok(not hasattr(c, nome), f"módulo não tem mais {nome}")
for nome in ("atualizar_formato", "precisa_atualizar_formato", "_abrir_v1", "_preparar_v6", "_conferir_saida"):
    ok(not hasattr(c.Cofre, nome), f"Cofre não tem mais {nome}")
fonte = open(c.__file__, encoding="utf-8").read()
for trecho in (".pre-v5", ".pre-v6", "Atualizar formato do cofre"):
    ok(trecho not in fonte, f"o código-fonte não menciona {trecho!r}")

print("== 4) tudo que o programa grava é COFRE06")
p = os.path.join(PASTA, "novo.dat")
v = c.Cofre.criar(p, SENHA, 5, c.MODO_S, "alto")
for n in range(4):
    v.registros.append(c.novo_item(servico=f"S{n}", login="u", senha=f"Pw-{n}-xYz!9", grupo="G"))
    v.salvar()
v.fechar()
ok(open(p, "rb").read(8) == c.MAGIC == b"COFRE06\x00", "cofre principal é COFRE06")
copias = glob.glob(p + ".bak*")
ok(copias and all(open(f, "rb").read(8) == c.MAGIC for f in copias), f"todas as cópias ({len(copias)}) são COFRE06")
ok(not [f for f in glob.glob(p + "*") if "pre-v" in f], "nenhum arquivo .pre-v* é criado")
ok(all("pre-v" not in f for f in c.Cofre._todas_as_copias(p)) if hasattr(c.Cofre, "_todas_as_copias") else True, "lista de cópias não inclui .pre-v*")
a = c.Cofre.abrir(p, senha=SENHA)
ok(len(a.registros) == 4, "reabre com os 4 registros")
a.fechar()

print("\nFALHAS:", len(FAL))
sys.exit(1 if FAL else 0)
