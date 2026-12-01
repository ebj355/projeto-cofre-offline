# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Vazamento ao bloquear: bloquear e desbloquear MUITAS vezes seguidas, pela tela de verdade, e conferir que nada
cresce: cada Cofre antigo e apagado e destruido (no maximo 1 vivo), os widgets, imagens e janelas do Tk voltam ao mesmo
numero, e (no Windows) as alcas do processo e as threads nao aumentam. O teste do bloqueio por inatividade ja prova
que UM cofre antigo fica zerado; este prova que REPETIR o ciclo nao acumula lixo (defeitos visuais, memoria, alcas).
Fica na pasta 2 (telas e botoes)."""
import gc
import os
import sys
import threading
import time
import traceback

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def _quebrou(tipo, valor, tb):
    """Se o proprio teste quebrar (antes de conseguir montar o relatorio), escreve a causa na tela com [FALHOU],
    para o resumo do GitHub mostrar o motivo em vez de so 'codigo 1'."""
    print(f"[FALHOU] o teste quebrou antes de terminar: {tipo.__name__}: {valor}", flush=True)
    traceback.print_exception(tipo, valor, tb, file=sys.stdout)
    sys.stdout.flush()
    sys.exit(1)


sys.excepthook = _quebrou
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import _apoio_gui_novos as A      # noqa: E402
except ImportError as _ex:
    print(f"[FALHOU] nao consegui carregar _apoio_gui_novos.py (precisa estar na mesma pasta deste teste): {_ex}",
          flush=True)
    sys.exit(1)

TMP = A.preparar("cofre_vazamento_bloqueio_", limite_segundos=900)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600     # so neste processo de teste: o proprio cofre nao se tranca no meio
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk                  # noqa: E402

CICLOS = int(os.environ.get("COFRE_VAZAMENTO_CICLOS", "15"))
AQUECER = 5                            # primeiros ciclos criam caches legitimos (fontes, imagens): nao contam
ITENS = [dict(servico="Banco", login="ana", senha="Abc-123-xyz-987-Q", grupo="Bancos", pessoa=""),
         dict(servico="Rede", login="ana", senha="Rede-Senha-2026!", grupo="Redes", pessoa="")]
rel = A.Relatorio("Vazamento ao bloquear e desbloquear (ciclos repetidos)")
MOTIVO = [""]                          # por que o ultimo ciclo falhou (aparece no relatorio)


def alcas():
    """Quantidade de alcas abertas do processo (so Windows); None nos outros sistemas."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32")
    n = wintypes.DWORD()
    k.GetProcessHandleCount.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    k.GetCurrentProcess.restype = wintypes.HANDLE
    return n.value if k.GetProcessHandleCount(k.GetCurrentProcess(), ctypes.byref(n)) else None


def medir(app, root):
    gc.collect()
    return {
        "widgets": len(list(A.todos(root))),     # list(): A.todos devolve um gerador
        "imagens": len(root.tk.call("image", "names")),
        "janelas": len([w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]),
        "cofres_vivos": sum(1 for o in gc.get_objects() if isinstance(o, cs.Cofre)),
        "threads": threading.active_count(),
        "alcas": alcas(),
    }


def ciclo(app, root):
    """Bloqueia, confere que o cofre foi apagado e desbloqueia pela tela. Devolve True se voltou a abrir."""
    antigo = app.cofre
    app.bloquear()
    A.bombear(root, 0.3)
    if app.cofre is not None:
        MOTIVO[0] = "depois de bloquear, o cofre continuou aberto na memoria"
        return False
    campo = next((w for w in A.todos(app.frame) if w.winfo_class() == "TEntry" and str(w.cget("show"))), None)
    botao = A.achar_botao(app.frame, "Desbloquear")
    if campo is None or botao is None:
        MOTIVO[0] = (f"tela de desbloqueio nao apareceu (campo de senha {'achado' if campo is not None else 'NAO achado'}, "
                     f"botao Desbloquear {'achado' if botao is not None else 'NAO achado'})")
        return False
    campo.insert(0, A.SENHA)
    botao.invoke()
    fim = time.time() + 40
    while app.cofre is None and time.time() < fim:
        A.bombear(root, 0.1)
    A.bombear(root, 0.2)
    del antigo
    if app.cofre is None:
        MOTIVO[0] = "o cofre nao reabriu em 40 segundos depois de digitar a senha"
    return app.cofre is not None


app, root, erros, msgs = A.abrir_app(cs, TMP, ITENS)
rel.secao(f"{CICLOS} ciclos de bloquear e desbloquear")
base = None
falhou_em = None
for i in range(1, CICLOS + 1):
    print(f"  ... ciclo {i}/{CICLOS}", flush=True)           # sinal de vida: o executor encerra teste mudo
    if not ciclo(app, root):
        falhou_em = i
        break
    if i == AQUECER:
        base = medir(app, root)
rel.verifica(falhou_em is None, f"todos os {CICLOS} ciclos voltam a abrir o cofre", f"falhou no ciclo {falhou_em}: {MOTIVO[0]}")
if base is not None and falhou_em is None:
    fim_m = medir(app, root)
    rel.info(f"depois do aquecimento: {base}")
    rel.info(f"depois de {CICLOS} ciclos: {fim_m}")
    rel.verifica(fim_m["cofres_vivos"] <= 1, "no maximo 1 objeto Cofre vivo (os antigos foram destruidos)",
                 str(fim_m["cofres_vivos"]))
    for chave, folga in (("widgets", 0), ("imagens", 4), ("janelas", 0), ("threads", 2), ("alcas", 12)):
        a, b = base[chave], fim_m[chave]
        if a is None or b is None:
            continue
        rel.verifica(b <= a + folga, f"{chave}: nao cresceu com os ciclos ({a} -> {b}, folga {folga})")
pend = erros.pegar()
rel.verifica(not pend, "nenhuma excecao escapou durante os ciclos", " || ".join(pend)[:300])
rel.verifica(not msgs.erros(), "nenhuma caixa de erro apareceu", msgs.texto_dos_erros())
try:
    A.fechar_app(cs, app)
except Exception:                     # noqa: BLE001
    pass
sys.exit(rel.fim())
