"""Senha CERTA digitada em forma NFD (acento decomposto) + falta de memória na hora de normalizar para NFC:
a abertura NÃO pode falhar. Defeito pego: o erro escapava de `Cofre.abrir` depois de a senha já ter sido aceita,
a tentativa ficava gasta e a tela dizia 'nenhuma tentativa foi gasta'."""
import importlib.util, os, sys, tempfile, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "6_TESTE_ferramentas_dos_testes"))
import _resultado; _resultado.registrar(__file__)
spec = importlib.util.spec_from_file_location("c", os.path.abspath(os.path.join(AQUI, "..", "..", "cofre_senhas.py")))
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
FAL = []


def ok(cond, msg):
    print(("  [OK]   " if cond else "  [FALHOU] ") + msg, flush=True)
    if not cond:
        FAL.append(msg)


nfd = unicodedata.normalize("NFD", "Senhá-Çecreta-2026!")
assert nfd != unicodedata.normalize("NFC", nfd)
P = os.path.join(tempfile.mkdtemp(prefix="cofre_nfd_"), "c.cofre")
v = c.Cofre.criar(P, "temporaria-123456", 5, c.MODO_S, "alto")
v._definir_senha(nfd, normalizar=False)                      # cofre antigo: senha gravada em NFD
v.salvar()

original = c.derivar_chave
chamadas = {"n": 0}


def derivar_que_falha_na_2a(*a, **k):
    chamadas["n"] += 1
    if chamadas["n"] >= 2:
        raise MemoryError("sem memória para o Argon2")
    return original(*a, **k)


c.derivar_chave = derivar_que_falha_na_2a
try:
    try:
        w = c.Cofre.abrir(P, nfd)
        abriu = True
    except BaseException as ex:
        w, abriu = None, False
        print("   escapou:", type(ex).__name__, ex)
finally:
    c.derivar_chave = original
ok(abriu, "senha certa em NFD abre mesmo com falta de memória na normalização")
c.derivar_chave = original
w2 = c.Cofre.abrir(P, nfd)
ok(w2 is not None, "e a senha NFD continua abrindo depois (a tentativa não foi perdida)")
print("\nPASSOU" if not FAL else f"\nFALHOU {len(FAL)}")
sys.exit(1 if FAL else 0)
