"""O bloqueio por inatividade NÃO pode apagar as chaves enquanto uma operação longa (trocar senha, nova chave...) ainda
roda em segundo plano: `_com_espera` deixa a janela atualizar e o relógio de inatividade podia disparar `bloquear`
no meio da regravação. Agora o relógio espera a operação acabar. Bloqueios de emergência continuam imediatos."""
import importlib.util, os, sys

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


class Raiz:
    def __init__(self): self.agendados = []
    def after(self, ms, f): self.agendados.append((ms, f)); return "t1"
    def after_cancel(self, t): pass


class Falso:
    _inatividade_ms = lambda self: 60000
    def __init__(self, em_espera):
        self.root, self.cofre, self._timer_bloqueio = Raiz(), object(), None
        self._em_espera, self.bloqueou = em_espera, 0
    def bloquear(self): self.bloqueou += 1
    def _bloquear_por_inatividade(self): pass
    def _rearmar_aviso_bloqueio(self): pass


ok(hasattr(c.App, "_bloquear_por_inatividade"), "existe App._bloquear_por_inatividade")
if hasattr(c.App, "_bloquear_por_inatividade"):
    f = Falso(1)
    c.App._bloquear_por_inatividade(f)
    ok(f.bloqueou == 0, "com operação longa rodando: NÃO bloqueia agora")
    ok(len(f.root.agendados) == 1, "com operação longa rodando: tenta de novo daqui a pouco")
    f = Falso(0)
    c.App._bloquear_por_inatividade(f)
    ok(f.bloqueou == 1, "sem operação longa: bloqueia na hora")
import inspect
src = inspect.getsource(c.App._com_espera)
ok("_em_espera" in src and src.count("_em_espera") >= 2, "_com_espera marca e desmarca a operação longa")
print("\nPASSOU" if not FAL else f"\nFALHOU {len(FAL)}")
sys.exit(1 if FAL else 0)
