"""Depois de mostrar a chave de acesso (trocar senha, nova chave, adicionar chave), o texto dela não pode ficar na
memória: a janela apaga a cópia que recebeu. Defeito pego: só a criação do cofre apagava; nos outros três caminhos a
chave (que sozinha abre o cofre no modo OU) ficava solta. Linux (tela virtual) e Windows."""
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A      # noqa: E402

TMP = A.preparar("cofre_chave_apaga_", limite_segundos=200)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk                  # noqa: E402

rel = A.Relatorio("Chave de acesso apagada da memória depois de mostrada")
app, root, erros, msgs = A.abrir_app(cs, TMP, [dict(servico="Conta", login="ana", senha="Abc-123-xyz-987-Q")])
chave = "".join(["ZXQV-", str(os.getpid()), "-", "KLMN-PQRS-TUVW"])     # montada em tempo de execução (não internada)
import ctypes
TAM = len(chave)
ENDERECO = id(chave) + sys.getsizeof(chave) - TAM - 1       # onde o CPython guarda os caracteres (ASCII)


def fechar_janela():
    for w in app.root.winfo_children():
        if isinstance(w, tk.Toplevel) and getattr(w, "_e_chave", None) is None:
            w.destroy()


app.root.after(500, fechar_janela)
app.mostrar_chave_acesso(chave, cs.MODO_OU)
A.bombear(app.root, 0.3)
resto = ctypes.string_at(ENDERECO, TAM)
rel.verifica(set(resto) <= {0}, "o texto da chave foi apagado da memória ao fechar a janela", repr(resto[:6]))
sys.exit(rel.fim())
