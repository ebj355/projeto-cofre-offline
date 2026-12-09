"""Ler um CSV com ';' ou TAB não pode mudar o `csv.excel` do Python para o resto do programa (estado global).
Defeito pego: `dialeto = csv.excel; dialeto.delimiter = ...` alterava a classe de todos."""
import csv, importlib.util, os, sys, tempfile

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


pasta = tempfile.mkdtemp(prefix="cofre_csv_")
for delim, nome in ((";", "ponto e virgula"), ("\t", "tab"), (",", "virgula")):
    arq = os.path.join(pasta, "x.csv")
    with open(arq, "w", encoding="utf-8", newline="") as f:
        f.write(delim.join(["servico", "login", "senha"]) + "\n" + delim.join(["Site", "eu", "abc123"]) + "\n")
    try:
        regs, _ = c._ler_planilha_arquivo(arq)
    except Exception as ex:
        regs = None; print("   erro:", ex)
    ok(regs is not None and len(regs) == 1, f"CSV com {nome}: leu 1 registro")
    ok(csv.excel.delimiter == ",", f"CSV com {nome}: csv.excel continua com ','")
print("\nPASSOU" if not FAL else f"\nFALHOU {len(FAL)}")
sys.exit(1 if FAL else 0)
