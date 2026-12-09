"""A varredura de segurança da planilha lê cada parte XML (até 8 MB) e havia até 5000 partes: um .xlsx malicioso pequeno
(zip bomba) fazia o cofre descompactar dezenas de GB só para varrer. Agora há um teto de bytes lidos no total."""
import importlib.util, os, sys, tempfile, zipfile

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


def zip_com(n_partes, tam):
    caminho = os.path.join(tempfile.mkdtemp(prefix="cofre_zb_"), "x.xlsx")
    with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as z:
        for i in range(n_partes):
            z.writestr(f"xl/worksheets/sheet{i}.xml", b"a" * tam)
    return caminho


ok(hasattr(c, "LIMITE_TOTAL_VARREDURA"), "existe o teto LIMITE_TOTAL_VARREDURA")
c.LIMITE_TOTAL_VARREDURA = 12 * 1024 * 1024                    # teto baixo só para o teste ser rápido
bl, _ = c.varrer_planilha(zip_com(2, 5 * 1024 * 1024))          # 10 MB < 12 MB: normal
ok(not any("grande" in b.lower() or "descompact" in b.lower() for b in bl), "abaixo do teto: sem bloqueio de tamanho")
bl, _ = c.varrer_planilha(zip_com(6, 5 * 1024 * 1024))          # 30 MB > 12 MB: zip bomba
ok(any("descompact" in b.lower() for b in bl), "acima do teto: bloqueia por tamanho descompactado")
print("\nPASSOU" if not FAL else f"\nFALHOU {len(FAL)}")
sys.exit(1 if FAL else 0)
