"""Pendrive/disco que some NO MEIO de uma gravação, com o cofre ABERTO (sem queda de energia: o programa continua vivo).

Em cada etapa de _gravar_atomico (criar o temporário, escrever só metade, fsync, trocar pelo definitivo, sincronizar a pasta)
o dispositivo "some" (ENODEV/EIO/ENOENT/PermissionError). Confere, depois de cada falha:
  - quem chamou recebe OSError (ErroGravacao), nunca outro tipo de exceção, e a mensagem não contém a senha;
  - o arquivo do cofre no disco continua ABRINDO com os dados de antes (ou com os novos, se a troca já tinha acontecido);
  - nenhum .tmp sobra na pasta;
  - o cofre em memória continua utilizável: "reinserido" o pendrive, salvar de novo funciona e persiste TUDO;
  - falhas seguidas (3x) não corrompem nada e a gravação seguinte recupera.
"""
import errno
import os
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(AQUI)))
try:
    import tkinter  # noqa: F401
except ImportError:        # Linux sem Tk (VM de revisão): o núcleo não usa janela, só o import precisa do módulo
    import types

    class _TkFalso(types.ModuleType):
        def __getattr__(self, nome):
            return sys.modules.get(f"{self.__name__}.{nome}") or type(nome, (), {})

    for _nome in ("tkinter", "tkinter.ttk", "tkinter.font", "tkinter.messagebox", "tkinter.filedialog"):
        sys.modules[_nome] = _TkFalso(_nome)
import cofre_senhas as c  # noqa: E402

SENHA = "Senha-do-pendrive-777-segredo"
falhas = []
ultima_leitura = {"v": None}   # o que servicos() leu por último: aparece no [FALHOU] (no Windows falhou sem dizer o quê)


def ok(cond, nome):
    print(("[OK]     " if cond else "[FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)
        print(f"         ultima leitura do disco: {ultima_leitura['v']!r}")


def reg(n):
    return {"id": str(n), "servico": f"servico{n}", "pessoa": "", "grupo": "g"}


def servicos(caminho):
    try:
        lido = _servicos(caminho)
    except Exception as ex:          # diagnóstico: mostra o erro no lugar da lista (a verificação falha do mesmo jeito)
        lido = f"ERRO {type(ex).__name__}: {ex}"
    ultima_leitura["v"] = lido
    return lido


def _servicos(caminho):
    v = c.Cofre.abrir(caminho, senha=SENHA, consulta=True)     # consulta não grava (abrir normal altera o arquivo e a janela original veria "outra janela")
    try:
        # CÓPIA de cada nome (objeto novo): no Windows, fechar() ZERA na memória os textos dos itens (proteção contra
        # sobras de senha na RAM) e a lista devolvida chegava como '\x00\x00...' (falha falsa de 09/12, só no Windows)
        return sorted(r["servico"].encode("utf-8").decode("utf-8") for r in v.registros)
    finally:
        v.fechar()


def sobras(pasta):
    return [f for f in os.listdir(pasta) if f.endswith(".tmp") or ".tmp" in f]


print("=" * 78)
print("TESTE AUTOMATICO - VOCE NAO PRECISA TIRAR NENHUM PENDRIVE.")
print("O teste SIMULA o pendrive sendo arrancado em cada ponto da gravacao (antes de criar o")
print("temporario, no meio da escrita, no fsync e na troca pelo arquivo definitivo), usando uma")
print("pasta temporaria do PC. Ele confere que o cofre antigo nao estraga e que, com o pendrive")
print("\"de volta\", salvar de novo grava tudo. Nao mexe em nenhum cofre de verdade.")
print("=" * 78)
pasta = tempfile.mkdtemp(prefix="cofre_pendrive_")
try:
    caminho = os.path.join(pasta, "c.dat")
    v = c.Cofre.criar(caminho, SENHA, 3, 0, "alto")
    v.registros.append(reg(1))
    v.salvar()
    ok(servicos(caminho) == ["servico1"], "ponto de partida: 1 item gravado")

    orig = {"open": os.open, "fsync": os.fsync, "trocar": c._trocar, "sync": c._sincronizar_pasta, "fdopen": os.fdopen}

    def restaurar():
        os.open, os.fsync, c._trocar, c._sincronizar_pasta, os.fdopen = (orig["open"], orig["fsync"], orig["trocar"],
                                                                          orig["sync"], orig["fdopen"])

    def falha_open(*a, **k):
        if str(a[0]).endswith(".tmp"):
            raise OSError(errno.ENODEV, "No such device")
        return orig["open"](*a, **k)

    def falha_fsync(*a, **k):
        raise OSError(errno.EIO, "Input/output error")

    def falha_trocar(*a, **k):
        raise OSError(errno.ENODEV, "No such device")

    def falha_perm(*a, **k):
        raise PermissionError(errno.EACCES, "Access is denied")

    def falha_sync(*a, **k):
        raise OSError(errno.EIO, "Input/output error")

    class MetadeDoArquivo:
        """Arquivo que escreve só a primeira metade e então 'perde o dispositivo'."""

        def __init__(self, f):
            self._f = f

        def write(self, dados):
            self._f.write(dados[: len(dados) // 2])
            self._f.flush()
            raise OSError(errno.EIO, "Input/output error")

        def __getattr__(self, nome):
            return getattr(self._f, nome)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self._f.close()
            return False

    def fdopen_metade(*a, **k):
        return MetadeDoArquivo(orig["fdopen"](*a, **k))

    cenarios = [
        ("não consegue criar o temporário (ENODEV)", lambda: setattr(os, "open", falha_open), False),
        ("escreve só metade e some (EIO)", lambda: setattr(os, "fdopen", fdopen_metade), False),
        ("fsync falha (EIO)", lambda: setattr(os, "fsync", falha_fsync), False),
        ("troca pelo definitivo falha (ENODEV)", lambda: setattr(c, "_trocar", falha_trocar), False),
        ("troca pelo definitivo negada (PermissionError)", lambda: setattr(c, "_trocar", falha_perm), False),
    ]
    esperados = ["servico1"]
    proximo = 2
    for nome, armar, _ in cenarios:
        v.registros.append(reg(proximo))
        armar()
        try:
            try:
                v.salvar()
                resultado = "salvou"
            except OSError as e:
                resultado = "OSError"
                texto = repr(e) + str(e)
            except Exception as e:  # noqa: BLE001
                resultado = "OUTRA:" + type(e).__name__
                texto = repr(e)
        finally:
            restaurar()
        ok(resultado == "OSError", f"{nome}: a falha chega como OSError ({resultado})")
        if resultado == "OSError":
            ok(SENHA not in texto, f"{nome}: a mensagem de erro não contém a senha")
        ok(servicos(caminho) == esperados, f"{nome}: o arquivo no disco continua com os dados de antes {esperados}")
        ok(not sobras(pasta), f"{nome}: nenhum .tmp sobrando ({sobras(pasta)})")
        # pendrive volta: salvar de novo grava TUDO o que estava em memória
        v.salvar()
        esperados = sorted(esperados + [f"servico{proximo}"])
        ok(servicos(caminho) == esperados, f"{nome}: com o pendrive de volta, salvar persiste tudo {esperados}")
        proximo += 1

    # a pasta não sincroniza DEPOIS da troca (dispositivo some só nesse instante): _sincronizar_pasta engole o erro, porque
    # o arquivo novo já está no lugar; a gravação conta como feita e a janela segue com a assinatura certa
    v.registros.append(reg(proximo))

    def falha_open_pasta(caminho_, *a, **k):
        if os.path.isdir(caminho_):
            raise OSError(errno.ENODEV, "No such device")
        return orig["open"](caminho_, *a, **k)

    os.open = falha_open_pasta
    try:
        try:
            v.salvar()
            resultado = "salvou"
        except Exception as e:  # noqa: BLE001
            resultado = "ERRO:" + type(e).__name__
    finally:
        restaurar()
    esperados = sorted(esperados + [f"servico{proximo}"])
    ok(resultado == "salvou", f"pasta não sincroniza depois da troca: a gravação conta como feita ({resultado})")
    ok(servicos(caminho) == esperados, "pasta não sincroniza: o arquivo tem os dados novos e abre")
    proximo += 1
    v.registros.append(reg(proximo))
    v.salvar()                       # a assinatura em memória continua certa: a gravação seguinte NÃO vira 'outra janela'
    esperados = sorted(esperados + [f"servico{proximo}"])
    ok(servicos(caminho) == esperados, "depois disso, salvar de novo funciona (sem falso 'alterado por outra janela')")
    proximo += 1

    # 3 falhas seguidas e depois sucesso
    for i in range(3):
        v.registros.append(reg(proximo + i))
        os.fsync = falha_fsync
        try:
            try:
                v.salvar()
                resultado = "salvou"
            except c.ConflitoGravacao:
                resultado = "conflito (falso 'outra janela')"
            except OSError:
                resultado = "OSError"
        finally:
            restaurar()
        ok(resultado == "OSError", f"falha seguida {i + 1}/3: falha de verdade, não conflito ({resultado})")
        ok(servicos(caminho) == esperados, f"falha seguida {i + 1}/3: o arquivo no disco não mudou nem corrompeu")
    v.salvar()
    esperados = sorted(esperados + [f"servico{proximo + i}" for i in range(3)])
    ok(servicos(caminho) == esperados, "depois de 3 falhas seguidas, a gravação seguinte persiste os 3 itens pendentes")
    ok(not sobras(pasta), "nenhum .tmp sobrando no fim")
    v.fechar()
finally:
    restaurar = None
    shutil.rmtree(pasta, ignore_errors=True)

print("FALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
