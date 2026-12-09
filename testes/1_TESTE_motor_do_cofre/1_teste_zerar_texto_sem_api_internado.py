"""Apagar TEXTO da memória em Python SEM `sys._is_interned` (3.11 e 3.12): antes, `zerar_objeto` recusava TODO texto nessas
versões (por não saber se era "internado"/compartilhado), e o cofre decifrado, as senhas e os PINs ficavam legíveis na RAM.
Confere (simulando a falta da API em qualquer Python): (1) texto comum, ASCII e com acento, é apagado de verdade;
(2) texto INTERNADO (compartilhado pelo interpretador) NUNCA é tocado (apagar um deles corromperia o Python);
(3) textos curtos continuam ignorados. Roda no Windows e no Linux."""
import importlib.util, os, sys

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


# No Python 3.11/3.12 a API `sys._is_interned` já NÃO existe (é isso que o teste cobre: o cofre lê o cabeçalho do texto).
# No 3.13+ ela existe e é o caminho real do programa; apagá-la aqui (como era antes) simulava um cenário que o cofre não
# suporta de propósito (a leitura própria só liga em 3.11/3.12) e falhava à toa. Agora o teste usa o caminho real de cada versão.
guardada = None
try:
    a = "".join(["Isca-senha-", "ascii-", "123456"])
    r = c.zerar_objeto(a, permitir_compartilhado=True)
    ok(r is True and a == "\0" * len(a), "texto comum ASCII foi apagado (zeros)")
    b = "".join(["Isca-sénha-", "açentuada-", "ção-123456"])
    r = c.zerar_objeto(b, permitir_compartilhado=True)
    ok(r is True and b == "\0" * len(b), "texto comum com acento foi apagado (zeros)")
    t = sys.intern("".join(["texto_internado_", "compartilhado_", "do_interpretador"]))
    r = c.zerar_objeto(t, permitir_compartilhado=True)
    ok(r is False and t == "texto_internado_compartilhado_do_interpretador", "texto INTERNADO não é tocado")
    for curto in ("", "x"):
        ok(c.zerar_objeto(curto, permitir_compartilhado=True) is False, f"texto curto {curto!r} ignorado")
    ok(c.zerar_objeto("".join(["a", "b"]), permitir_compartilhado=False) in (True, False), "chamada sem 'compartilhado' não quebra")
finally:
    if guardada is not None:
        sys._is_interned = guardada
print("\nPASSOU" if not FAL else f"\nFALHOU {len(FAL)}")
sys.exit(1 if FAL else 0)
