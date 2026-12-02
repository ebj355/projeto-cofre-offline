"""Aparência discreta pela tela de verdade: título e ícone mudam, o cofre continua claro por dentro e abre normalmente.

Para "Normal" e para cada uma das 12 aparências:
  1) o título da janela é o da aparência (Normal = nome do cofre) e o ícone da janela tem os tamanhos certos;
  2) a tela de desbloqueio CONTINUA dizendo que é o cofre ("Arca — Cofre de Segurança" e "SENHA MESTRA"):
     o disfarce é só para fora, o usuário nunca é enganado por ele;
  3) a senha digitada na tela abre o cofre normalmente;
  4) um diálogo aberto depois (Novo item) leva o mesmo título discreto.
Depois, pela tela "Aparência discreta" (menu ⋯): escolher uma opção e Aplicar troca o título na hora e salva a escolha;
voltar para Normal restaura o nome do cofre. Linux (tela virtual) e Windows. Fica na pasta 2 (telas e botões)."""
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A      # noqa: E402

TMP = A.preparar("cofre_aparencia_discreta_", limite_segundos=900)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk                  # noqa: E402
import icones_marcas as im            # noqa: E402

rel = A.Relatorio("Aparência discreta: título, ícone, tela de senha e abertura do cofre")
caminho, cof = A.criar_cofre_de_teste(cs, TMP, [dict(servico="Conta", login="ana", senha="Abc-123-xyz-987-Q")])
cof.fechar()


def abrir_pela_tela(app):
    """Digita a senha no campo da tela de desbloqueio e clica em Desbloquear; devolve True se abriu."""
    campo = next((w for w in A.todos(app.frame) if w.winfo_class() == "TEntry" and str(w.cget("show"))), None)
    botao = A.achar_botao(app.frame, "Desbloquear")
    if campo is None or botao is None:
        return False
    campo.delete(0, "end")
    campo.insert(0, A.SENHA)
    botao.invoke()
    fim = time.time() + 60
    while app.cofre is None and time.time() < fim:
        A.bombear(app.root, 0.2)
    A.bombear(app.root, 0.4)
    return app.cofre is not None


opcoes = [(0, cs._NOME_PRODUTO)] + [(i + 1, nome) for i, (_k, nome, _c) in enumerate(im.APARENCIAS_DISCRETAS)]
for numero, titulo in opcoes:
    rotulo = "Normal" if numero == 0 else titulo
    cs._salvar_aparencia_discreta(numero)
    root = tk.Tk()
    root.withdraw()
    app = cs.App(root, caminho)
    app.mostrar_inicio()
    try:
        cs.revelar_janela(root)
    except Exception:                  # noqa: BLE001 — o teste não cai por causa do "revelar"
        root.deiconify()
    A.bombear(root, 0.4)
    esperado_icones = 3 if numero == 0 else len(im.TAMANHOS_ICONE_DISCRETO)
    rel.verifica(root.title() == titulo and len(getattr(app, "_icone_janela", [])) == esperado_icones,
                 f"{rotulo}: título e ícone da janela", f"título {root.title()!r}, {len(app._icone_janela)} ícones")
    textos = A.todos_os_textos(app.frame)
    rel.verifica(cs._NOME_PRODUTO in textos and "SENHA MESTRA" in textos,
                 f"{rotulo}: a tela de desbloqueio continua dizendo que é o cofre")
    rel.verifica(abrir_pela_tela(app), f"{rotulo}: a senha abre o cofre normalmente")
    if app.cofre is not None:
        antes = set(A.toplevels(root))
        app.novo()
        A.bombear(root, 0.6)
        novos = [t for t in A.toplevels(root) if t not in antes]
        esperado = "Novo item" if numero == 0 else titulo
        rel.verifica(bool(novos) and all(t.title() == esperado for t in novos),
                     f"{rotulo}: o diálogo Novo item leva o título certo",
                     str([t.title() for t in novos]))
        for t in novos:
            t.destroy()
    A.fechar_app(cs, app)

# ---- pela tela "Aparência discreta" ----
rel.secao("Escolher pela tela 'Aparência discreta'")
cs._salvar_aparencia_discreta(0)
app, root, erros, msgs = A.abrir_app(cs, TMP, [dict(servico="Outra", login="x", senha="y")])
for alvo, titulo in ((4, im.APARENCIAS_DISCRETAS[3][1]), (0, cs._NOME_PRODUTO)):
    antes = set(A.toplevels(root))
    app.dialogo_aparencia_discreta()
    A.bombear(root, 0.6)
    novos = [t for t in A.toplevels(root) if t not in antes]
    d = novos[0] if novos else None
    rel.verifica(d is not None, "a tela 'Aparência discreta' abriu")
    if d is None:
        break
    radios = [w for w in A.todos(d) if w.winfo_class() == "TRadiobutton"]
    rel.verifica(len(radios) == 13, f"a tela mostra Normal + 12 aparências ({len(radios)})")
    radios[alvo].invoke()
    A.achar_botao(d, "Aplicar").invoke()
    A.bombear(root, 0.4)
    rel.verifica(root.title() == titulo and cs._carregar_aparencia_discreta() == alvo,
                 f"Aplicar troca o título na hora e salva a escolha ({titulo})", root.title())
pend = erros.pegar()
rel.verifica(not pend, "nenhuma exceção do Tk", " || ".join(pend)[:300])
A.fechar_app(cs, app)
sys.exit(rel.fim())
