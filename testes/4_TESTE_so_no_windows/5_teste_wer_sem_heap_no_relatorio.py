"""Teste REAL (nao simulado) do achado F15: confirma que o cofre pede ao Windows Error Reporting (WER) para
NAO incluir o heap (a memoria de trabalho do processo, onde senhas decifradas podem estar no momento de um
travamento) no relatorio de erro, caso o programa trave de verdade.

Por que isso importa: se o cofre travar com um segredo destravado na RAM (ex.: o travamento real que ja
aconteceu uma vez neste projeto, 0xC0000374, registrado no Adendo 35), o Windows Error Reporting pode gerar
um arquivo .dmp com um retrato da memoria do processo -- e esse arquivo fica salvo em disco
(%LOCALAPPDATA%\\Microsoft\\Windows\\WER\\...), fora do controle do cofre. O sinalizador
WER_FAULT_REPORTING_FLAG_NOHEAP (documentado pela propria Microsoft) evita isso: o relatorio de erro,
se vier a existir, nao carrega o heap.

Diferente de excluir o programa do WER (WerAddExcludedApplication), que grava no Registro do Windows e deixa
rastro permanente no computador (contra o principio de "zero rastros" do projeto), o WerSetFlags vale so para
este processo em execucao: nao grava nada em disco nem no Registro, e nao precisa de administrador.

Como o teste confirma: chama WerSetFlags(NOHEAP) exatamente como o cofre faz em blindar_processo(), depois le
de volta com WerGetFlags do PROPRIO processo. Sem a chamada, a leitura voltaria 0 (nada pedido); com ela, o
bit do NOHEAP tem que estar presente. E a prova de que o pedido realmente chegou ao Windows, nao so que a
chamada "nao deu erro".
Uso: python 5_teste_wer_sem_heap_no_relatorio.py (rodado tambem pelo "2 - TESTAR TUDO")."""
import ctypes
import os
import platform
import sys
from ctypes import wintypes

res = []

def ver(nome, cond, detalhe=""):
    res.append((nome, bool(cond)))
    print(("  [PASSOU] " if cond else "  [FALHOU] ") + nome + (f"  -> {detalhe}" if detalhe else ""), flush=True)

def info(t):
    print("  [info]   " + t, flush=True)

print("=== TESTE REAL: WER sem heap no relatorio de erro (achado F15) ===")
if os.name != "nt":
    print("Este teste so faz sentido no Windows. Nada foi feito.")
    sys.exit(2)
info(f"Windows {platform.version()} | {platform.machine()} | Python {sys.version.split()[0]}")

WER_FAULT_REPORTING_FLAG_NOHEAP = 0x2

try:
    # As funcoes WerSetFlags/WerGetFlags ficam na KERNEL32 (documentacao da Microsoft); o Windows 10/11 atual nao as exporta pela
    # wer.dll (era o "function 'WerSetFlags' not found" deste teste e, no cofre, a protecao nunca ligava). Usa a DLL que as tiver,
    # na mesma ordem do programa: kernel32 primeiro, wer.dll depois.
    wer = next((d for d in (ctypes.WinDLL("kernel32"), ctypes.WinDLL("wer.dll")) if hasattr(d, "WerSetFlags")), None)
    if wer is None:
        raise OSError("WerSetFlags nao existe nem na kernel32 nem na wer.dll deste Windows")
    info(f"WerSetFlags encontrada em: {wer._name}")
    wer.WerSetFlags.argtypes = [wintypes.DWORD]
    wer.WerSetFlags.restype = ctypes.c_long  # HRESULT
    wer.WerGetFlags.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    wer.WerGetFlags.restype = ctypes.c_long  # HRESULT

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.GetCurrentProcess.argtypes = []
    proc = k.GetCurrentProcess()

    # 0) estado ANTES de pedir nada -- prova que a leitura de verdade reflete o processo, nao um valor fixo.
    flags_antes = wintypes.DWORD(0)
    hr_antes = wer.WerGetFlags(proc, ctypes.byref(flags_antes))
    info(f"sinalizadores ANTES do pedido: 0x{flags_antes.value:x} (HRESULT leitura: 0x{hr_antes & 0xFFFFFFFF:x})")
    ver("NOHEAP ainda NAO estava presente antes do pedido (linha de base real)",
        not (flags_antes.value & WER_FAULT_REPORTING_FLAG_NOHEAP))

    # 1) exatamente a chamada que blindar_processo() faz no cofre.
    hr_set = wer.WerSetFlags(WER_FAULT_REPORTING_FLAG_NOHEAP)
    ver("WerSetFlags(NOHEAP) foi aceito pelo Windows (HRESULT nao-negativo)", hr_set >= 0,
        f"HRESULT=0x{hr_set & 0xFFFFFFFF:x}")

    # 2) le de volta do PROPRIO Windows (nao e um cache nosso) e confirma que o bit realmente ficou marcado.
    flags_depois = wintypes.DWORD(0)
    hr_depois = wer.WerGetFlags(proc, ctypes.byref(flags_depois))
    ver("leitura dos sinalizadores depois do pedido funcionou", hr_depois >= 0)
    ver("NOHEAP esta marcado de verdade no processo (prova real, nao so 'a chamada nao deu erro')",
        bool(flags_depois.value & WER_FAULT_REPORTING_FLAG_NOHEAP),
        f"sinalizadores depois: 0x{flags_depois.value:x}")
except Exception as ex:
    ver("teste rodou sem erro inesperado", False, f"{type(ex).__name__}: {ex}")

print(f"\n{sum(1 for _, ok in res if ok)}/{len(res)} passaram.")
sys.exit(0 if all(ok for _, ok in res) else 1)
