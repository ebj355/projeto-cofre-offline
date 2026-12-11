"""Processo separado do cofre: onde roda o código que lê ARQUIVOS DE FORA (fotos e planilhas).

Usado por fotos_validador.py (conferir/limpar/decodificar fotos) e planilha_segura.py (ler a planilha de importação).
Construído uma vez para os dois (PLANO_AREA_DE_FOTOS.md e PLANO_BLINDAGEM_PLANILHA.md).

Regras (endurecimento):
- recebe SÓ os bytes do arquivo pela entrada padrão: nenhuma chave, senha, segredo, caminho ou variável do usuário;
- linha de comando fixa (lista, sem shell): só o nome da operação;
- limita a própria memória (Windows: Job Object, que também o impede de abrir outros processos; Linux: RLIMIT_AS);
- o processo principal impõe limite de TEMPO e TETO de bytes na resposta; passou de um dos dois, mata o processo;
- resposta em formato fixo: 4 bytes com o tamanho + cabeçalho JSON + bytes. Nada de pickle ou eval;
- o processo principal confere tudo o que volta antes de usar.

Limite honesto: o processo separado roda com os direitos do seu usuário. Ele REDUZ o estrago de uma falha nas
bibliotecas que leem os arquivos (Pillow, openpyxl, zipfile); não é uma caixa trancada.
"""
import json
import os
import struct
import subprocess
import sys

ARG_WORKER = "--cofre-processo-isolado"   # argumento que faz o programa virar o processo separado
MAX_ENTRADA = 50 * 1024 * 1024            # o maior arquivo aceito por qualquer operação (planilha: 50 MB)
_MAX_CABECALHO = 4096
LIMITE_MEMORIA = 1536 * 1024 * 1024       # memória máxima do processo separado
# No .exe o processo separado é o próprio programa relançado (o --onefile se descompacta de novo a cada vez, o que
# num pendrive lento leva vários segundos), por isso a margem maior.
TEMPO_PADRAO = 120.0 if "__compiled__" in globals() else 30.0
_AMBIENTE_PERMITIDO = ("SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "TEMP", "TMP", "PATH", "LANG", "LC_ALL")


class ErroRecusa(Exception):
    """O arquivo foi recusado (motivo em português simples, sem trechos do conteúdo)."""


class ErroProcesso(ErroRecusa):
    """O processo separado falhou, demorou demais ou devolveu algo fora do combinado."""


# ----------------------------------------------------------------------------------------------- lado do cofre ----

def comando(op):
    """Linha de comando do processo separado. No .exe (Nuitka --onefile) relança o próprio programa com ARG_WORKER;
    no Python normal roda este arquivo isolado (-I: ignora PYTHON* do ambiente e a pasta do usuário)."""
    compilado = globals().get("__compiled__")
    if compilado is not None:
        exe = getattr(compilado, "original_argv0", None) or sys.argv[0]
        return [os.path.abspath(exe), ARG_WORKER, op]
    return [sys.executable, "-I", os.path.abspath(__file__), ARG_WORKER, op]


def ambiente():
    """Só o mínimo para o Windows/Python funcionar. Nada do cofre e nenhuma variável do usuário passa adiante."""
    env = {k: v for k, v in os.environ.items() if k.upper() in _AMBIENTE_PERMITIDO}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def executar(op, dados, tempo=TEMPO_PADRAO, comando_teste=None, max_resposta=64 * 1024 * 1024, nome="verificador"):
    """Roda o processo separado e devolve (cabeçalho, carga). `comando_teste` só existe para os testes.
    ErroRecusa = o arquivo foi recusado (motivo do processo separado); ErroProcesso = falha do processo separado."""
    if not isinstance(dados, (bytes, bytearray)) or len(dados) > MAX_ENTRADA:
        raise ErroRecusa("O arquivo passa do limite de tamanho.")
    cmd = comando_teste or comando(op)
    flags = 0
    extra = {}
    if os.name == "nt":
        flags = 0x08000000 | 0x00004000           # CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS
    else:
        extra["start_new_session"] = True
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                env=ambiente(), cwd=os.path.dirname(os.path.abspath(cmd[0])) or None,
                                creationflags=flags, close_fds=True, **extra)  # nosec B603 - lista fixa, sem shell
    except OSError as e:
        raise ErroProcesso(f"Não foi possível abrir o {nome}.") from e
    saida = _conversar(proc, bytes(dados), tempo, max_resposta, nome)
    if len(saida) < 4:
        raise ErroProcesso(f"O {nome} parou sem responder (o arquivo pode ser malicioso). Código de saída: {proc.returncode}.")
    (n,) = struct.unpack(">I", saida[:4])
    if n > _MAX_CABECALHO or 4 + n > len(saida):
        raise ErroProcesso(f"Resposta inválida do {nome}.")
    try:
        cab = json.loads(saida[4:4 + n].decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as e:
        raise ErroProcesso(f"Resposta inválida do {nome}.") from e
    if not isinstance(cab, dict):
        raise ErroProcesso(f"Resposta inválida do {nome}.")
    if not cab.get("ok"):
        motivo = cab.get("motivo")
        raise ErroRecusa(motivo if isinstance(motivo, str) and len(motivo) < 600 else "Arquivo recusado.")
    return cab, saida[4 + n:]


def _conversar(proc, dados, tempo, max_resposta, nome):
    """Manda os bytes e lê a resposta com TETO de tamanho e de tempo. Passou de um dos dois: mata o processo."""
    import threading
    import time
    partes, total, estouro = [], [0], [False]

    def escrever():
        try:
            proc.stdin.write(dados)
        except (OSError, ValueError):
            pass
        finally:
            try:
                proc.stdin.close()
            except (OSError, ValueError):
                pass

    def ler():
        try:
            while True:
                bloco = proc.stdout.read(1 << 20)
                if not bloco:
                    return
                total[0] += len(bloco)
                if total[0] > max_resposta:
                    estouro[0] = True
                    proc.kill()
                    return
                partes.append(bloco)
        except (OSError, ValueError):
            return

    fios = [threading.Thread(target=escrever, daemon=True), threading.Thread(target=ler, daemon=True)]
    for f in fios:
        f.start()
    limite = time.monotonic() + tempo
    fios[1].join(max(0.0, limite - time.monotonic()))
    if fios[1].is_alive():
        proc.kill()
        fios[1].join(5)
        _fechar(proc)
        raise ErroProcesso("O arquivo demorou demais para ser conferido e foi recusado.")
    try:
        proc.wait(max(1.0, limite - time.monotonic()))
    except subprocess.TimeoutExpired:
        proc.kill()
    _fechar(proc)
    if estouro[0]:
        raise ErroProcesso(f"O {nome} respondeu mais do que o permitido e foi parado.")
    return b"".join(partes)


def _fechar(proc):
    for canal in (proc.stdin, proc.stdout):
        try:
            canal.close()
        except (OSError, ValueError, AttributeError):
            pass
    try:
        proc.wait(5)
    except (subprocess.TimeoutExpired, OSError):
        pass


# --------------------------------------------------------------------------------------- processo separado ----

def limitar_memoria(limite):
    """O processo separado limita a si mesmo. Melhor esforço: se o sistema não deixar, segue só com o limite de
    tempo imposto pelo processo principal. Devolve True se o limite foi aplicado."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class _Basica(ctypes.Structure):
                _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                            ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                            ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                            ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                            ("SchedulingClass", wintypes.DWORD)]

            class _Io(ctypes.Structure):
                _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOperationCount", "WriteOperationCount",
                                                             "OtherOperationCount", "ReadTransferCount",
                                                             "WriteTransferCount", "OtherTransferCount")]

            class _Estendida(ctypes.Structure):
                _fields_ = [("BasicLimitInformation", _Basica), ("IoInfo", _Io),
                            ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                            ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]

            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            # Tipos declarados de propósito: sem argtypes o ctypes passa cada número como int de 32 bits, e o "handle"
            # do processo atual (GetCurrentProcess = -1, 0xFFFF... em 64 bits) estoura com ctypes.ArgumentError. Isso
            # derrubava o processo separado ANTES de ele responder (visto no Windows em 11/12/2026: "o verificador
            # de fotos parou sem responder"). O resto do projeto já declara os tipos.
            k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
            k32.CreateJobObjectW.restype = wintypes.HANDLE
            k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
            k32.SetInformationJobObject.restype = wintypes.BOOL
            k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
            k32.AssignProcessToJobObject.restype = wintypes.BOOL
            k32.GetCurrentProcess.argtypes = []
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            job = k32.CreateJobObjectW(None, None)
            if not job:
                return False
            info = _Estendida()
            # PROCESS_MEMORY | ACTIVE_PROCESS (1 processo: não abre filhos) | KILL_ON_JOB_CLOSE | DIE_ON_UNHANDLED_EXCEPTION
            info.BasicLimitInformation.LimitFlags = 0x100 | 0x8 | 0x2000 | 0x400
            info.BasicLimitInformation.ActiveProcessLimit = 1
            info.ProcessMemoryLimit = limite
            if not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
                return False
            if not k32.AssignProcessToJobObject(job, k32.GetCurrentProcess()):
                return False
            limitar_memoria.job = job              # o handle fica aberto enquanto o processo viver
            return True
        except Exception:  # noqa: BLE001 - melhor esforço: qualquer falha do ctypes/Windows só deixa de limitar
            return False
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (limite, limite))
        return True
    except (ImportError, ValueError, OSError):
        return False


def responder(cab, *partes):
    """Escreve a resposta no formato fixo: tamanho + cabeçalho JSON + bytes."""
    corpo = json.dumps(cab, ensure_ascii=True).encode("ascii")
    out = sys.stdout.buffer
    out.write(struct.pack(">I", len(corpo)) + corpo)
    for p in partes:
        out.write(p)
    out.flush()


def _tarefa(op, dados):
    """Despacha para o módulo dono da operação (importado aqui, só no processo separado)."""
    if op == "reconstruir" or op.startswith("decodificar:"):
        import fotos_validador
        return fotos_validador.tarefa(op, dados), "A foto está danificada, incompleta ou não é uma imagem válida."
    if op == "planilha":
        import planilha_segura
        return planilha_segura.tarefa_planilha(dados), "A planilha está danificada ou não pôde ser lida com segurança."
    raise ErroRecusa("Operação desconhecida.")


def rodar_worker(argv):
    """Corpo do processo separado. Lê o arquivo da entrada padrão e responde na saída padrão. Código de saída 0."""
    try:
        limitar_memoria(LIMITE_MEMORIA)
    except Exception:  # noqa: BLE001 - o limite é só um reforço; nunca pode impedir o processo de responder
        pass
    op = argv[0] if argv else ""
    dados = sys.stdin.buffer.read(MAX_ENTRADA + 1)
    generico = "O arquivo está danificado ou não pôde ser lido com segurança."
    try:
        if len(dados) > MAX_ENTRADA:
            raise ErroRecusa("O arquivo passa do limite de tamanho.")
        resposta, generico = _tarefa(op, dados)
        responder(*resposta)
    except ErroRecusa as e:
        responder({"ok": False, "motivo": str(e)})
    except MemoryError:
        responder({"ok": False, "motivo": "O arquivo precisa de memória demais para abrir e foi recusado."})
    except Exception:  # noqa: BLE001 - qualquer falha das bibliotecas vira recusa, sem detalhes do conteúdo
        responder({"ok": False, "motivo": generico})
    return 0


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == ARG_WORKER:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I tira a pasta do programa: devolve só ela
    import processo_isolado as _modulo      # a MESMA classe ErroRecusa que fotos/planilha importam (não a do __main__)
    sys.exit(_modulo.rodar_worker(sys.argv[2:]))
