"""Cofre destruido por tentativas erradas: a tela inicial que nasce depois tem de ser IGUAL a de um programa novo.

Defeito relatado: ao errar a senha ate o limite, o cofre e apagado e a tela inicial (criar novo cofre) nascia quebrada.
O teste erra a senha pela tela de verdade ate o arquivo sumir e compara a tela resultante com a tela inicial de um
programa recem-aberto SEM cofre: mesmos textos, mesma quantidade de controles, tudo dentro da janela, sem excecao do Tk
e sem janelas soltas. Fica na pasta 2 (telas e botoes)."""
import os
import sys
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

TMP = A.preparar("cofre_tela_apos_destruir_", limite_segundos=600)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk                  # noqa: E402

rel = A.Relatorio("Tela inicial depois de o cofre ser destruido")
ITENS = [dict(servico="Banco", login="ana", senha="Abc-123-xyz-987-Q", grupo="Bancos", pessoa="")]


def abrir(caminho):
    root = tk.Tk()
    root.withdraw()
    erros = A.RecolhedorDeErros(root)
    app = cs.App(root, caminho)
    msgs = A.Mensagens(cs, resposta=False)
    app.mostrar_inicio()
    try:
        cs.revelar_janela(root)
    except Exception:                  # noqa: BLE001
        root.deiconify()
    A.bombear(root, 0.5)
    return app, root, erros, msgs


def fotografia(app, root):
    """Textos, quantidade de controles e controles fora da janela da tela atual."""
    A.bombear(root, 0.8)
    root.update_idletasks()
    largura, altura = root.winfo_width(), root.winfo_height()
    todos = list(A.todos(app.frame))      # list(): A.todos devolve um gerador, que não tem len()
    fora = []
    for w in todos:
        try:
            if not w.winfo_ismapped():
                continue
            if w.winfo_class() in ("TFrame", "Frame"):
                continue          # contêiner sem conteúdo próprio: se algo dentro dele for cortado, o filho aparece na lista
            x, y = w.winfo_rootx() - root.winfo_rootx(), w.winfo_rooty() - root.winfo_rooty()
            if x < -2 or y < -2 or x + w.winfo_width() > largura + 2 or y + w.winfo_height() > altura + 2:
                fora.append(f"{w.winfo_class()} {x},{y} {w.winfo_width()}x{w.winfo_height()}")
        except tk.TclError:
            continue
    return {"textos": sorted(set(A.todos_os_textos(app.frame))), "controles": len(todos), "fora": fora,
            "toplevels": [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]}


# ---- referencia: tela inicial de um programa novo (sem cofre) ----
rel.secao("Referência: tela inicial de um programa recém-aberto, sem cofre")
app_ref, root_ref, erros_ref, _ = abrir(os.path.join(TMP, "nao_existe", "cofre.dat"))
ref = fotografia(app_ref, root_ref)
rel.info(f"{len(ref['textos'])} textos, {ref['controles']} controles")
try:
    root_ref.destroy()
except tk.TclError:
    pass

# ---- cofre real, errando a senha ate ser destruido ----
rel.secao("Errar a senha pela tela até o cofre ser apagado")
caminho, cof = A.criar_cofre_de_teste(cs, TMP, ITENS)
cof.fechar()
app, root, erros, msgs = abrir(caminho)
# Antes da ÚLTIMA tentativa o cofre pergunta "Esta é a ÚLTIMA tentativa... continuar?". O espião de mensagens responde
# NÃO a tudo (resposta=False), então a última tentativa nunca era feita e o cofre nunca era apagado (o teste ficava
# preso em "Restam 1"). Aqui só ESSA pergunta recebe SIM, como faria quem quer errar até o fim; as demais seguem NÃO.
_perguntar_original = cs.messagebox.askyesno


def _sim_na_ultima_tentativa(*a, **kw):
    if a and "ÚLTIMA" in str(a[0]):
        msgs.chamadas.append(("askyesno", a, kw))
        return True
    return _perguntar_original(*a, **kw)


cs.messagebox.askyesno = _sim_na_ultima_tentativa
tentativas = 0
while os.path.exists(caminho) and tentativas < 15:
    campo = next((w for w in A.todos(app.frame) if w.winfo_class() == "TEntry" and str(w.cget("show"))), None)
    botao = A.achar_botao(app.frame, "Desbloquear")
    if campo is None or botao is None:
        rel.info(f"a tela de desbloqueio sumiu antes da hora (tentativa {tentativas}): "
                 f"campo de senha {'achado' if campo is not None else 'NAO achado'}, "
                 f"botao Desbloquear {'achado' if botao is not None else 'NAO achado'}; "
                 f"textos na tela: {sorted(set(A.todos_os_textos(app.frame)))[:8]}")
        break
    campo.delete(0, "end")
    campo.insert(0, "senha-errada-" + str(tentativas))
    botao.invoke()
    tentativas += 1
    fim = time.time() + 90
    A.bombear(root, 0.5)
    while os.path.exists(caminho) and getattr(app, "_trabalhando", False) and time.time() < fim:
        A.bombear(root, 0.2)
    A.bombear(root, 0.5)
rel.verifica(not os.path.exists(caminho), f"o cofre foi apagado depois de {tentativas} tentativas erradas")
A.bombear(root, 1.0)
rel.verifica(app.cofre is None, "nenhum cofre aberto na memória")
atual = fotografia(app, root)
rel.verifica(atual["textos"] == ref["textos"], "mesmos textos da tela inicial de um programa novo",
             f"só aqui: {sorted(set(atual['textos']) - set(ref['textos']))[:4]} | só lá: {sorted(set(ref['textos']) - set(atual['textos']))[:4]}")
rel.verifica(atual["controles"] == ref["controles"], "mesma quantidade de controles na tela",
             f"{atual['controles']} contra {ref['controles']}")
print(f"  [diag] janela {root.winfo_width()}x{root.winfo_height()} em ({root.winfo_rootx()},{root.winfo_rooty()}); tela {root.winfo_screenwidth()}x{root.winfo_screenheight()}; escala tk {root.tk.call('tk', 'scaling')}; tamanho pedido {root.winfo_reqwidth()}x{root.winfo_reqheight()}")
rel.verifica(not atual["fora"], "nenhum controle cortado ou fora da janela", f"janela {root.winfo_width()}x{root.winfo_height()}, tela {root.winfo_screenwidth()}x{root.winfo_screenheight()} | " + "; ".join(atual["fora"][:4]) + f" | janela {root.winfo_width()}x{root.winfo_height()}, tela {root.winfo_screenwidth()}x{root.winfo_screenheight()}")
rel.verifica(not atual["toplevels"], "nenhuma janela solta ficou aberta", str(len(atual["toplevels"])))
pend = erros.pegar()
rel.verifica(not pend, "nenhuma exceção do Tk durante a destruição e a nova tela", " || ".join(pend)[:300])
try:
    A.fechar_app(cs, app)
except Exception:                      # noqa: BLE001
    pass
sys.exit(rel.fim())
