# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Fecha CofreSenhas.exe abertos pelos TESTES (nunca os que já estavam abertos antes, se a lista for passada).

Por que existe: a blindagem do cofre tranca o processo e só deixa outros programas VER que ele existe e FECHÁ-LO
(direito PROCESS_TERMINATE). O taskkill e o Stop-Process pedem mais direitos que isso e recebem "Acesso negado",
então janelas abertas pelos testes ficavam esquecidas na tela. Aqui o fechamento pede SÓ o direito de encerrar.

Uso:  python encerrar_cofres_dos_testes.py [PID ...]        (sem PID: fecha TODOS os CofreSenhas.exe)
      python encerrar_cofres_dos_testes.py --menos 123,456  (fecha todos, menos estes, que já estavam abertos)"""
import ctypes, subprocess, sys
from ctypes import wintypes


def pids_do_cofre():
    """PIDs de todos os processos chamados CofreSenhas.exe (pelo tasklist, que só lê a lista)."""
    saida = subprocess.run(["tasklist", "/fi", "imagename eq CofreSenhas.exe", "/fo", "csv", "/nh"],
                           capture_output=True, text=True, errors="replace").stdout
    pids = []
    for linha in saida.splitlines():
        partes = [p.strip('"') for p in linha.split('","')]
        if len(partes) > 1 and partes[1].isdigit():
            pids.append(int(partes[1]))
    return pids


def encerrar(pid):
    """Pede só PROCESS_TERMINATE (0x0001) e encerra. True se conseguiu."""
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x0001, False, pid)
    if not h:
        return False
    try:
        return bool(k32.TerminateProcess(h, 1))
    finally:
        k32.CloseHandle(h)


if __name__ == "__main__":
    args = sys.argv[1:]
    poupar = set()
    if args[:1] == ["--menos"]:
        poupar = {int(x) for x in (args[1] if len(args) > 1 else "").split(",") if x.strip().isdigit()}
        args = []
    alvos = [int(a) for a in args if a.isdigit()] or [p for p in pids_do_cofre() if p not in poupar]
    for pid in alvos:
        print(f"CofreSenhas.exe {pid}: " + ("fechado" if encerrar(pid) else "não consegui fechar"))
