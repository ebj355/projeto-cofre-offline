"""Guarda do processo isolado (fotos e planilhas): o limite de memória NUNCA pode impedir o processo de responder.

Defeito achado no Windows em 11/12/2026: limitar_memoria() chamava o kernel32 sem declarar os tipos dos argumentos; o
"handle" do processo atual (-1) estourava com ctypes.ArgumentError, que não era capturado. O processo separado caía
antes de responder e o cofre dizia "o verificador de fotos parou sem responder" (6 testes falharam no Windows).
Este teste roda em qualquer sistema (não precisa de Windows):
  1. o código declara argtypes/restype das 4 funções do kernel32 usadas e captura qualquer exceção do limite;
  2. rodar_worker responde (JSON com ok=False) mesmo quando limitar_memoria levanta qualquer exceção;
  3. a mensagem de "parou sem responder" mostra o código de saída (para diagnosticar da próxima vez).
"""
import ast
import io
import json
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)
falhas = []


def ok(cond, nome):
    print(("[OK]     " if cond else "[FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


import processo_isolado as pi  # noqa: E402

fonte = open(os.path.join(RAIZ, "processo_isolado.py"), encoding="utf-8").read()
arvore = ast.parse(fonte)
lim = next(n for n in ast.walk(arvore) if isinstance(n, ast.FunctionDef) and n.name == "limitar_memoria")
txt = ast.get_source_segment(fonte, lim)

# ---------------- 1. o código declara os tipos do kernel32 ----------------
for func in ("CreateJobObjectW", "SetInformationJobObject", "AssignProcessToJobObject", "GetCurrentProcess"):
    ok(f"k32.{func}.argtypes" in txt and f"k32.{func}.restype" in txt, f"{func}: argtypes e restype declarados")
ok("except Exception" in txt, "qualquer exceção do ctypes vira 'sem limite' (melhor esforço), não derruba o processo")


# ---------------- 2. o worker responde mesmo se o limite levantar exceção ----------------
class _Fluxo:
    def __init__(self, dados=b""):
        self.buffer = io.BytesIO(dados)


def rodar_com_limite_quebrado(excecao):
    original, entrada, saida = pi.limitar_memoria, sys.stdin, sys.stdout

    def quebrado(_limite):
        raise excecao

    pi.limitar_memoria = quebrado
    sys.stdin, sys.stdout = _Fluxo(b"isto nao e uma foto"), _Fluxo()
    try:
        codigo = pi.rodar_worker(["reconstruir"])
        bruto = sys.stdout.buffer.getvalue()
    finally:
        pi.limitar_memoria, sys.stdin, sys.stdout = original, entrada, saida
    return codigo, bruto


for excecao in (ValueError("x"), OSError("x"), RuntimeError("x"), MemoryError(), AttributeError("x")):
    codigo, bruto = rodar_com_limite_quebrado(excecao)
    resposta = None
    if len(bruto) >= 4:
        (n,) = struct.unpack(">I", bruto[:4])
        resposta = json.loads(bruto[4:4 + n].decode("utf-8"))
    ok(codigo == 0 and isinstance(resposta, dict) and resposta.get("ok") is False,
       f"limite levanta {type(excecao).__name__}: o worker ainda responde com recusa")

with open(os.path.join(RAIZ, "processo_isolado.py"), encoding="utf-8") as f:
    ok("Código de saída:" in f.read(), "a mensagem de 'parou sem responder' mostra o código de saída")

print("FALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
