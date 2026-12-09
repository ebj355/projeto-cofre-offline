"""Checar vazamentos: os sufixos do SHA-1 das senhas (junto com o prefixo, o SHA-1 inteiro) são apagados da memória
mesmo se a janela for fechada antes de a consulta terminar. Defeito pego: só eram apagados no relógio da janela, que
para quando a janela fecha. Linux e Windows (a consulta de rede é trocada por uma de mentira)."""
import ctypes
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A      # noqa: E402

TMP = A.preparar("cofre_hibp_", limite_segundos=200)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk              # noqa: E402

rel = A.Relatorio("Vazamentos: sufixos do SHA-1 apagados ao fechar cedo")
app, root, erros, msgs = A.abrir_app(cs, TMP, [dict(servico="Conta", login="ana", senha="Abc-123-xyz-987-Q")])
enderecos = []
original = cs.hibp_dividir


def espiao(v):
    pre, suf = original(v)
    enderecos.append((id(suf), len(suf)))
    return pre, suf


guardados = []


def consulta_lenta(pedidos, ao_andar=None, cancelar=None, **_):    # **_: o programa agora também passa iscas= e atraso=
    guardados.append(pedidos)                    # mantém os textos vivos para o teste poder olhar a memória deles
    time.sleep(0.8)
    return []


cs.hibp_dividir, cs.hibp_verificar = espiao, consulta_lenta
def confirmar_escolha_e_fechar_cedo(tentativas=0):
    """Desde 2026-12-08 há a tela modal "Quais senhas checar?" antes da consulta: confirma "Todas" e, 300 ms depois (já com a
    consulta de mentira rodando), fecha todas as janelas -- é esse o "fecha cedo" que o teste quer."""
    for w in A.toplevels(root):
        sel = A.achar_botao(w, "Checar selecionadas")
        if sel is not None:
            A.achar_botao(w, "Todas").invoke()
            sel.invoke()
            root.after(300, lambda: [x.destroy() for x in root.winfo_children() if isinstance(x, tk.Toplevel)])
            return
    if tentativas < 400:
        root.after(50, lambda: confirmar_escolha_e_fechar_cedo(tentativas + 1))


root.after(50, confirmar_escolha_e_fechar_cedo)
app.checar_vazamentos()
time.sleep(1.2)                                   # a consulta de mentira termina com a janela já fechada
A.bombear(root, 0.3)
(end, n) = enderecos[0]
bruto = ctypes.string_at(end + sys.getsizeof("x" * n) - n - 1, n)
rel.verifica(set(bruto) <= {0}, "sufixo do SHA-1 apagado mesmo com a janela fechada antes", repr(bruto[:8]))
sys.exit(rel.fim())
