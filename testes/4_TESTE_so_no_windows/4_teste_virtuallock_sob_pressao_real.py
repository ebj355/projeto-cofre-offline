"""Teste REAL (não simulado) do VirtualLock: confirma, no Windows de verdade, que travar uma página com
VirtualLock realmente impede o Windows de tirá-la da memória física -- mesmo quando o PROCESSO é forçado a
liberar memória.

Como: aloca duas páginas iguais (uma TRAVADA com VirtualLock, outra DESTRAVADA, igual à dek/_ks do cofre).
Chama EmptyWorkingSet (API do Windows que obriga o processo a devolver ao sistema toda página que puder: é a
forma oficial e documentada da Microsoft de testar isso, sem precisar lotar a RAM do computador inteiro, o que
seria arriscado para o resto do que está rodando no PC). Depois confere com QueryWorkingSetEx (também oficial)
se cada página ainda está fisicamente presente na RAM ("Valid").
Resultado esperado: a página TRAVADA continua presente (Valid=1). Isso é a prova de que dek/_ks realmente não
vazam para o pagefile.sys quando o Windows precisa de memória -- não é só "o Windows disse que aceitou",
é "a página continuou lá de verdade".
Não mexe na memória do resto do computador: só no processo deste próprio teste. Seguro de rodar quantas vezes
quiser. Uso: python 4_teste_virtuallock_sob_pressao_real.py (rodado também pelo "2 - TESTAR TUDO")."""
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


print("=== TESTE REAL: VirtualLock sob pressão de memória de verdade ===")
if os.name != "nt":
    print("Este teste só faz sentido no Windows. Nada foi feito.")
    sys.exit(2)
info(f"Windows {platform.version()} | {platform.machine()} | Python {sys.version.split()[0]}")

k = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)

MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_READWRITE = 0x04
TAMANHO_PAGINA = 4096  # página de 4 KiB; dek/_ks (32 bytes) cabem bem dentro de uma só


class PSAPI_WORKING_SET_EX_BLOCK(ctypes.Union):
    _fields_ = [("Flags", ctypes.c_size_t)]


class PSAPI_WORKING_SET_EX_INFORMATION(ctypes.Structure):
    _fields_ = [("VirtualAddress", ctypes.c_void_p), ("VirtualAttributes", PSAPI_WORKING_SET_EX_BLOCK)]


k.VirtualAlloc.restype = ctypes.c_void_p
k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
k.VirtualFree.restype = wintypes.BOOL
k.VirtualFree.argtypes = [ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD]
k.VirtualLock.restype = wintypes.BOOL
k.VirtualLock.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
k.VirtualUnlock.restype = wintypes.BOOL
k.VirtualUnlock.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
k.GetCurrentProcess.restype = wintypes.HANDLE
k.GetCurrentProcess.argtypes = []
k.SetProcessWorkingSetSize.restype = wintypes.BOOL
k.SetProcessWorkingSetSize.argtypes = [wintypes.HANDLE, ctypes.c_size_t, ctypes.c_size_t]
psapi.EmptyWorkingSet.restype = wintypes.BOOL
psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
psapi.QueryWorkingSetEx.restype = wintypes.BOOL
psapi.QueryWorkingSetEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]

proc = k.GetCurrentProcess()


def pagina_presente_na_ram(endereco):
    """True se a página desse endereço ainda está fisicamente na RAM (não foi paginada para o disco)."""
    info_ws = PSAPI_WORKING_SET_EX_INFORMATION()
    info_ws.VirtualAddress = ctypes.c_void_p(endereco)
    if not psapi.QueryWorkingSetEx(proc, ctypes.byref(info_ws), ctypes.sizeof(info_ws)):
        raise OSError(ctypes.get_last_error())
    return bool(info_ws.VirtualAttributes.Flags & 0x1)  # bit 0 = Valid (presente na RAM agora)


def principal():
    # 1) mesma blindagem que o cofre aplica antes de travar dek/_ks (achado F14): aumenta a cota do processo.
    ok_cota = bool(k.SetProcessWorkingSetSize(proc, 1 * 1024 * 1024, 4 * 1024 * 1024))
    ver("cota de páginas aumentada (SetProcessWorkingSetSize)", ok_cota)

    # 2) aloca duas páginas: uma vai ser travada (como a dek/_ks do cofre), a outra fica solta (controle).
    pag_travada = k.VirtualAlloc(None, TAMANHO_PAGINA, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    pag_solta = k.VirtualAlloc(None, TAMANHO_PAGINA, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    if not pag_travada or not pag_solta:
        ver("conseguiu alocar as páginas de teste", False, "VirtualAlloc falhou")
        return
    try:
        # toca as duas (escreve algo) para o Windows de fato comprometer a página física, não só reservar.
        ctypes.memset(pag_travada, 0xAA, TAMANHO_PAGINA)
        ctypes.memset(pag_solta, 0xBB, TAMANHO_PAGINA)
        ver("as duas páginas começam presentes na RAM", pagina_presente_na_ram(pag_travada) and pagina_presente_na_ram(pag_solta))

        # 3) trava só uma delas -- exatamente o que Cofre.dek/Cofre._ks fazem.
        ok_lock = bool(k.VirtualLock(pag_travada, TAMANHO_PAGINA))
        ver("VirtualLock aceitou travar a página", ok_lock)
        if not ok_lock:
            info(f"código de erro do Windows: {ctypes.get_last_error()}")
            return

        # 4) força o processo a devolver ao Windows toda página que puder (pressão real de memória,
        #    sem precisar lotar a RAM do computador inteiro -- é a forma oficial da Microsoft de testar isto).
        ok_vazio = bool(psapi.EmptyWorkingSet(proc))
        ver("EmptyWorkingSet (pressão real de memória) foi aplicado", ok_vazio)

        # 5) a prova: a página TRAVADA tem que continuar na RAM. A solta pode ou não sair (não é garantido
        #    que saia -- o Windows decide -- mas se ela sair, é uma confirmação extra de que o teste é real).
        presente_travada = pagina_presente_na_ram(pag_travada)
        presente_solta = pagina_presente_na_ram(pag_solta)
        ver("página TRAVADA continua na RAM depois da pressão (prova real do VirtualLock)", presente_travada)
        info(f"página solta (controle, sem travar) continua na RAM: {presente_solta} "
             + ("(não garantido sair; serve só de referência)" if presente_solta else
                "(saiu -- confirma que a pressão de memória foi real)"))

        k.VirtualUnlock(pag_travada, TAMANHO_PAGINA)
    finally:
        k.VirtualFree(pag_travada, 0, MEM_RELEASE)
        k.VirtualFree(pag_solta, 0, MEM_RELEASE)


try:
    principal()
except Exception as ex:
    ver("teste rodou sem erro inesperado", False, f"{type(ex).__name__}: {ex}")

print(f"\n{sum(1 for _, ok in res if ok)}/{len(res)} passaram.")
sys.exit(0 if all(ok for _, ok in res) else 1)
