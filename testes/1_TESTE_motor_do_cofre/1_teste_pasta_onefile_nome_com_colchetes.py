"""Conferência dos arquivos extraídos do .exe com a pasta do programa tendo [colchetes], * ou ? no nome.

Defeito que este teste pega: `_pasta_onefile_extraida` procurava a pasta de trabalho com glob SEM escapar o caminho. Numa
pasta como `E:\\Cofre [novo]` o glob não achava nada, a conferência virava "nao_conferido" e a checagem de arquivos
trocados era PULADA em silêncio. Roda no Windows e no Linux."""
import importlib.util, os, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "6_TESTE_ferramentas_dos_testes"))
import _resultado; _resultado.registrar(__file__)
spec = importlib.util.spec_from_file_location("c", os.path.abspath(os.path.join(AQUI, "..", "..", "cofre_senhas.py")))
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
FAL = []


def ok(cond, msg):
    """Imprime [OK]/[FALHOU] (o executor procura estes marcadores) e guarda as falhas."""
    print(("  [OK]   " if cond else "  [FALHOU] ") + msg, flush=True)
    if not cond:
        FAL.append(msg)


antigo_argv = sys.argv[:]
try:
    for nome_pasta in ("Cofre normal", "Cofre [novo]", "Cofre *", "Cofre ?"):
        if os.name == "nt" and any(ch in nome_pasta for ch in "*?"):
            # '*' e '?' são caracteres PROIBIDOS em nome de pasta no Windows (WinError 123): lá a pasta não pode existir,
            # então não há o que testar. O caso '[colchetes]' (o que o Windows aceita) continua testado nos dois sistemas.
            print(f"  [PULADO] pasta '{nome_pasta}': o Windows não permite esse caractere no nome de pasta", flush=True)
            continue
        base = tempfile.mkdtemp(prefix="cofre_glob_")
        raiz = os.path.join(base, nome_pasta)
        os.makedirs(raiz, exist_ok=True)
        for sub in ("", "Prog"):                                      # exe_base e exe_base/<nome do exe>
            alvo = os.path.join(raiz, sub, f"{c._PREFIXO_PASTA_ONEFILE}{os.getpid()}_123456_x")
            os.makedirs(alvo)
            sys.argv = [os.path.join(raiz, "Prog.exe")]
            achou = c._pasta_onefile_extraida()
            ok(achou is not None and os.path.samefile(achou, alvo), f"pasta '{nome_pasta}' ({sub or 'ao lado'}): pasta de trabalho encontrada")
            import shutil; shutil.rmtree(alvo)
finally:
    sys.argv = antigo_argv
print("\nPASSOU" if not FAL else f"\nFALHOU {len(FAL)}")
sys.exit(1 if FAL else 0)
