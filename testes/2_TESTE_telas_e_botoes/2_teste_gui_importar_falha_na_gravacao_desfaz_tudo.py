"""Importar planilha: se a gravação falha com erro que não é de disco (ex.: falta de memória), as contas importadas NÃO
podem ficar só na memória (seriam gravadas escondido no próximo salvamento). Tudo volta ao que era. Linux e Windows."""
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A      # noqa: E402

TMP = A.preparar("cofre_import_falha_", limite_segundos=200)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk              # noqa: E402

rel = A.Relatorio("Importar: falha na gravação desfaz tudo")
app, root, erros, msgs = A.abrir_app(cs, TMP, [dict(servico="Antiga", login="x", senha="Abc-123-xyz-987-Q")])
antes = len(app.cofre.registros)
novos = [cs.novo_item(servico="Nova1", login="n", senha="Zzz-111-xyz-987-Q"),
         cs.novo_item(servico="Nova2", login="m", senha="Yyy-222-xyz-987-Q")]


def falhar(*a, **k):
    raise MemoryError("sem memória (simulado)")


app.cofre.salvar = falhar


def clicar_importar():
    for w in root.winfo_children():
        if isinstance(w, tk.Toplevel):
            b = A.achar_botao(w, "Importar", exato=True)
            if b is not None:
                try:
                    b.invoke()
                except Exception:
                    pass
            w.destroy()


root.after(600, clicar_importar)
try:
    app._previa_importacao("planilha.xlsx", novos, [], [], [])
except Exception:
    pass
A.bombear(root, 0.4)
rel.verifica(len(app.cofre.registros) == antes, "as contas importadas foram desfeitas na memória",
             f"{len(app.cofre.registros)} em vez de {antes}")
sys.exit(rel.fim())
