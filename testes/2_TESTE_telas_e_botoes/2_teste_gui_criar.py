"""Tela de CRIAR o cofre (primeiro uso): campos da senha mestra, validacoes e criacao do arquivo.

Prova real (nao so screenshot): digita a mesma senha nos dois campos e confirma que o rotulo
"As senhas conferem" aparece de verdade (logica de conferencia real do app), e que o medidor de
forca (PainelForca) deixou de ficar vazio e passou a ter uma analise de verdade."""
import os as _os, sys as _sys, tempfile as _tf, subprocess as _sp
_RAIZ = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
def _foto(arq):
    """Captura a tela (so onde existe o ImageMagick 'import'); sem ele, ignora."""
    try: _sp.run(["import", "-window", "root", arq], check=False)
    except Exception: pass
import os, sys, subprocess
sys.path.insert(0, _RAIZ)
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela em segundo plano (nao rouba foco)
import tkinter as tk, cofre_senhas as c

W = _tf.mkdtemp(prefix="cofre_gui_"); P = os.path.join(W, "novo.dat")
if os.path.exists(P): os.remove(P)
root = tk.Tk(); app = c.App(root, P)

res = []

def ver(nome, cond, detalhe=""):
    res.append((nome, bool(cond)))
    print(("  [PASSOU] " if cond else "  [FALHOU] ") + nome + (f"  -> {detalhe}" if detalhe else ""), flush=True)

def achar_label_conferem():
    """Procura, na arvore de widgets, um rotulo cujo texto fale de conferencia de senha."""
    def varre(w):
        for ch in w.winfo_children():
            try:
                if ch.winfo_class() == "TLabel":
                    t = ch.cget("text")
                    if "conferem" in t:
                        return t
            except Exception:
                pass
            achado = varre(ch)
            if achado is not None:
                return achado
        return None
    return varre(app.frame)

def p():
    ents = []
    def t(w):
        for ch in w.winfo_children():
            if ch.winfo_class() == "TEntry": ents.append(ch)
            t(ch)
    t(app.frame)
    ver("encontrou os 2 campos de senha (nova + confirme)", len(ents) >= 2, f"achou {len(ents)}")

    # medidor de forca: vazio antes de digitar qualquer coisa
    texto_antes = app._dicas_mestra.cget("text") if hasattr(app, "_dicas_mestra") else None
    ver("medidor de forca existe antes de digitar", texto_antes is not None)

    senha = "SenhaForteDeTeste#2026"
    for ch in senha:
        ents[0].insert("end", ch); ents[0].event_generate("<KeyRelease>")
    root.update()
    # O painel de força é redesenhado 70 ms DEPOIS que a digitação para (para não pesar a escrita): um único root.update()
    # logo após a última tecla lê o painel ainda vazio. Espera o painel aparecer (até 3 s), como o olho do usuário faria.
    import time as _t
    _fim = _t.time() + 3
    while not app._dicas_mestra.cget("text") and _t.time() < _fim:
        root.update(); _t.sleep(0.02)
    texto_depois = app._dicas_mestra.cget("text")
    ver("medidor de forca mudou de verdade ao digitar (nao ficou vazio)",
        bool(texto_depois) and texto_depois != texto_antes,
        f"antes={texto_antes!r} depois={texto_depois!r}")

    # confirmacao: antes de digitar a 2a senha, nao deve haver "conferem"
    ver("ainda nao diz 'conferem' antes de confirmar", achar_label_conferem() is None)

    for ch in senha:
        ents[1].insert("end", ch); ents[1].event_generate("<KeyRelease>")
    root.update()
    rotulo = achar_label_conferem()
    ver("rotulo real 'As senhas conferem' apareceu depois de repetir a senha certa",
        rotulo is not None and "conferem" in rotulo, f"rotulo={rotulo!r}")

    _foto(os.path.join(W, "criar.png"))
    root.destroy()

root.after(700, p); root.mainloop()

print(f"\n{sum(1 for _, ok in res if ok)}/{len(res)} passaram.")
sys.exit(0 if res and all(ok for _, ok in res) else 1)
