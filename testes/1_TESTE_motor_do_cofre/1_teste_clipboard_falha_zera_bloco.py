"""Se o Windows recusa `SetClipboardData`, o bloco de memória com a senha copiada NÃO pode ser devolvido (GlobalFree)
sem antes ser zerado. Defeito pego: o bloco voltava ao sistema com a senha em UTF-16 dentro. Roda no Windows e no Linux
(usa um Windows de mentira injetado no módulo)."""
import ctypes, importlib.util, os, sys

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


class K32:
    def __init__(self): self.blocos, self.ao_liberar = {}, []
    def GlobalAlloc(self, flags, n):
        b = (ctypes.c_ubyte * n)(); self.blocos[id(b)] = b; return id(b)
    def GlobalLock(self, h): return ctypes.addressof(self.blocos[h])
    def GlobalUnlock(self, h): return 1
    def GlobalFree(self, h): self.ao_liberar.append(bytes(self.blocos[h])); return 0


class U32:
    def __init__(self, resultado): self.resultado = resultado
    def SetClipboardData(self, fmt, h): return self.resultado


velhos = (getattr(c, "_k32", None), getattr(c, "_u32", None))
try:
    segredo = "SenhaSecreta#42"
    for resultado, nome in ((0, "SetClipboardData recusa"),):
        k, u = K32(), U32(resultado)
        c._k32, c._u32 = k, u
        dados = ctypes.create_unicode_buffer(segredo)
        r = c._clipboard_set(13, dados)
        ok(r is False, f"{nome}: devolve False")
        ok(len(k.ao_liberar) == 1, f"{nome}: bloco devolvido ao sistema uma vez")
        if k.ao_liberar:
            bruto = k.ao_liberar[0]
            ok(segredo.encode("utf-16-le") not in bruto and not any(bruto), f"{nome}: bloco zerado antes de devolver")
finally:
    c._k32, c._u32 = velhos
print("\nPASSOU" if not FAL else f"\nFALHOU {len(FAL)}")
sys.exit(1 if FAL else 0)
