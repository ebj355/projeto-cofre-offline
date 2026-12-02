"""Apagar texto UTF-16 da memória: a gravação só pode acontecer com o heap travado e depois de conferir.

Motivo (GitHub, 2026-12-02): 'cliques_aleatorios' fechou com 0xC0000374 (heap corrompido) no Windows. Causa provável:
a varredura lia a memória e, DEPOIS, zerava o endereço achado sem conferir de novo; nesse intervalo o Windows pode
ter liberado o bloco e gravado nele os próprios ponteiros. A correção trava o heap, confere que o texto ainda está lá
e só então zera, sem soltar o GIL (PyDLL), e sem criar cópia imutável do texto.

O que este teste confere (sem Windows):
  1) fora do Windows a função não faz nada e devolve 0;
  2) no código, a chamada de gravação (WriteProcessMemory) vem DEPOIS de HeapLock e de uma releitura do alvo, e
     HeapUnlock está num 'finally';
  3) as chamadas de trava/releitura/gravação usam PyDLL (não soltam o GIL, sem risco de impasse);
  4) o texto não é copiado para um objeto imutável (nada de bytes(agulha) nem .raw).
Fica na pasta 1 (motor do cofre)."""
import inspect
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
TMP = tempfile.mkdtemp(prefix="cofre_utf16_trava_")
for _var in ("LOCALAPPDATA", "XDG_CONFIG_HOME", "APPDATA"):
    os.environ[_var] = os.path.join(TMP, "dados_" + _var.lower())
import cofre_senhas as c          # noqa: E402

falhas = []


def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


print("=== Apagar UTF-16 da memória: trava, confere e só então grava ===")
if not c.EH_WINDOWS:
    ok(c.apagar_texto_utf16_na_memoria("senha-de-teste-12345") == 0, "fora do Windows não faz nada (devolve 0)")
fonte = inspect.getsource(c.apagar_texto_utf16_na_memoria)
corpo = "\n".join(l for l in fonte.splitlines() if not l.lstrip().startswith("#"))
i_trava = corpo.find("kp.HeapLock(heap)")
i_rele = corpo.find("kp.ReadProcessMemory(proc, ctypes.c_void_p(alvo)")
i_grava = corpo.find("kp.WriteProcessMemory(proc, ctypes.c_void_p(alvo)")
ok(0 <= i_trava < i_rele < i_grava, "trava o heap, relê o alvo e só depois grava (nessa ordem)")
ok("finally:\n                    kp.HeapUnlock(heap)" in corpo, "o heap é destravado num 'finally'")
ok("ctypes.PyDLL(" in corpo, "trava/releitura/gravação usam PyDLL (sem soltar o GIL)")
ok("k32.WriteProcessMemory(proc, ctypes.c_void_p(alvo)" not in corpo,
   "não existe gravação às cegas pela via que solta o GIL")
ok("conferir == agulha" in corpo and "bytes(agulha)" not in corpo and ".raw" not in corpo,
   "a conferência não cria cópia imutável do texto")
ok("if not travou:" in corpo and "continue" in corpo[corpo.find("if not travou:"):][:60],
   "se não conseguir travar o heap, não grava")
print()
print("RESULTADO:", "TODOS OK" if not falhas else f"{len(falhas)} FALHA(S)")
sys.exit(0 if not falhas else 1)
