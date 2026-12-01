# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""VAZAMENTO DE MEMÓRIA na lista de processos do Windows (usada ao abrir/criar o cofre e pelo monitor anti-espião).

Defeito que este teste pega: se a estrutura do Windows (PROCESSENTRY32W) for declarada DENTRO da função, cada chamada
cria um tipo novo e o ctypes guarda o ponteiro dele para sempre (uns 7 KiB por chamada; com o cofre aberto o monitor
chama de poucos em poucos segundos). No Windows usa a lista real; fora dele, um Windows de mentira (só as 4 funções)."""
import ctypes, ctypes.wintypes, gc, importlib.util, os, sys, tracemalloc

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "6_TESTE_ferramentas_dos_testes"))
import _resultado; _resultado.registrar(__file__)          # grava resultados/resultado_vazamento_processos.txt

spec = importlib.util.spec_from_file_location("c", os.path.abspath(os.path.join(AQUI, "..", "..", "cofre_senhas.py")))
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
FAL = []


def ok(cond, msg):
    """Imprime [OK]/[FALHOU] (o executor procura estes marcadores) e guarda as falhas."""
    print(("  [OK]   " if cond else "  [FALHOU] ") + msg, flush=True)
    if not cond:
        FAL.append(msg)


if not c.EH_WINDOWS:                                       # Windows de mentira: lista vazia, mas passa pelo mesmo código
    class _Funcao:
        def __init__(self, resposta):
            self.resposta = resposta

        def __call__(self, *a):
            return self.resposta

    class _Kernel32:
        def __init__(self, *a, **k):
            self.CreateToolhelp32Snapshot = _Funcao(1)
            self.Process32FirstW = _Funcao(0)
            self.Process32NextW = _Funcao(0)
            self.CloseHandle = _Funcao(1)

    c.EH_WINDOWS = True
    c.wintypes = ctypes.wintypes
    ctypes.WinDLL = _Kernel32

for nome, chamar in (("processos_abertos", c.processos_abertos), ("_nome_do_processo", lambda: c._nome_do_processo(os.getpid()))):
    print(f"== {nome}: 200 chamadas seguidas")
    chamar(); chamar(); gc.collect()                       # aquecimento: o tipo é criado uma única vez
    cache = getattr(ctypes, "_pointer_type_cache", {})
    antes = len(cache)
    tracemalloc.start()
    m0 = tracemalloc.get_traced_memory()[0]
    for _ in range(200):
        chamar()
    gc.collect()
    cresceu = (tracemalloc.get_traced_memory()[0] - m0) / 1024
    tracemalloc.stop()
    ok(len(cache) - antes == 0, f"{nome}: nenhum tipo de ponteiro novo guardado ({len(cache) - antes} em 200 chamadas)")
    ok(cresceu < 200, f"{nome}: memória do Python estável ({cresceu:+.0f} KiB em 200 chamadas, limite 200)")

print("\nFALHAS: " + str(FAL) if FAL else "\nTODOS OK")
sys.exit(1 if FAL else 0)
