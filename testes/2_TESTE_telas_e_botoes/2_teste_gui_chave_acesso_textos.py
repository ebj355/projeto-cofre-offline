"""Chave de acesso no painel "O que aumenta a proteção": o texto do painel precisa bater com a tela que ele abre.

Defeito relatado (2026-12-02): num cofre só com senha, o painel dizia "Chave de acesso (só se escolhida ao criar o
cofre)" com o link "Por quê?", como se não desse mais para ligar; mas a tela que abria ("Segurança adicional") diz
"Dá para adicionar agora, sem recriar o cofre" e tem os botões para adicionar. O teste confere, pela tela de verdade:
  1) o painel não diz mais "só se escolhida ao criar" nem mostra "Por quê?";
  2) cada item que falta tem "Ativar" (inclusive a chave de acesso);
  3) clicar em "Ativar" da chave de acesso abre a "Segurança adicional" com os dois botões de adicionar a chave;
  4) com a chave já ativa (senha E chave), o painel a mostra como ativa e sem "Ativar".
Linux (tela virtual) e Windows. Fica na pasta 2 (telas e botões)."""
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A      # noqa: E402

TMP = A.preparar("cofre_chave_textos_", limite_segundos=300)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
import tkinter as tk                  # noqa: E402

rel = A.Relatorio("Chave de acesso: painel de proteção e tela Segurança adicional dizem a mesma coisa")


def abrir_painel(app):
    """Abre o quadro 'O que aumenta a proteção' e devolve o widget dele."""
    app._seg_aberto = True
    app._atualizar_indicadores()
    A.bombear(app.root, 0.4)
    return getattr(app, "_seg_popover", None)


def linha_da_chave(pop):
    """(rótulo da chave de acesso, widgets da mesma linha da grade) dentro do painel."""
    for w in A.todos(pop):
        if w.winfo_class() == "Label" and A.texto_de(w).startswith("Chave de acesso"):
            grade, linha = w.master, int(w.grid_info().get("row", -1))
            mesma = [x for x in grade.grid_slaves(row=linha)]
            return w, [y for x in mesma for y in A.todos(x)]
    return None, []


# ---- cofre só com senha: a chave de acesso falta ----
rel.secao("Cofre só com senha")
app, root, erros, msgs = A.abrir_app(cs, TMP, [dict(servico="Conta", login="ana", senha="Abc-123-xyz-987-Q")])
rel.verifica(app.cofre.modo == cs.MODO_S, "cofre de teste no modo só senha")
pop = abrir_painel(app)
rel.verifica(pop is not None and pop.winfo_exists(), "o quadro 'O que aumenta a proteção' abriu")
textos = A.todos_os_textos(pop) if pop is not None else []
rel.verifica(not any("só se escolhida" in t for t in textos), "o painel não diz mais 'só se escolhida ao criar'",
             str([t for t in textos if "Chave" in t]))
rel.verifica("Por quê?" not in textos, "o painel não mostra mais 'Por quê?'")
_, _, itens = cs.nivel_protecao(app.cofre.modo, app.cofre.m, app.cofre.fido, app.cofre.pc)
faltam = [r for r in itens if not r[2]]
rel.verifica(textos.count("Ativar") == len(faltam), f"cada item que falta tem 'Ativar' ({len(faltam)})",
             f"{textos.count('Ativar')} 'Ativar'")
rot, mesma_linha = linha_da_chave(pop) if pop is not None else (None, [])
ativar = next((w for w in mesma_linha if A.texto_de(w) == "Ativar"), None)
rel.verifica(rot is not None and ativar is not None, "a linha da chave de acesso tem 'Ativar'",
             A.texto_de(rot) if rot is not None else "linha não achada")
if ativar is not None:
    antes = set(A.toplevels(root))
    ativar.event_generate("<Button-1>")
    A.bombear(root, 0.8)
    novos = [t for t in A.toplevels(root) if t not in antes]
    tela = novos[0] if novos else None
    rel.verifica(tela is not None and "Segurança adicional" in A.todos_os_textos(tela),
                 "clicar em 'Ativar' abre a tela 'Segurança adicional'")
    if tela is not None:
        rel.verifica(A.achar_botao(tela, "Senha E chave (recomendado)…") is not None
                     and A.achar_botao(tela, "Senha OU chave…") is not None,
                     "a tela oferece os dois jeitos de adicionar a chave de acesso")
        rel.verifica(any("Dá para adicionar agora" in t for t in A.todos_os_textos(tela)),
                     "a tela diz que dá para adicionar agora (igual ao painel)")
        tela.destroy()
A.fechar_app(cs, app)

# ---- cofre senha E chave: a chave de acesso já está ativa ----
rel.secao("Cofre com senha E chave")
caminho, cof = A.criar_cofre_de_teste(cs, TMP, [dict(servico="Conta", login="ana", senha="x")], modo=cs.MODO_E)
root = tk.Tk()
root.withdraw()
app = cs.App(root, caminho)
try:
    cs.revelar_janela(root)
except Exception:                      # noqa: BLE001 — o teste não cai por causa do "revelar"
    root.deiconify()
app.cofre = cof
app.tela_principal()
A.bombear(root, 0.4)
pop = abrir_painel(app)
rot, mesma_linha = linha_da_chave(pop) if pop is not None else (None, [])
rel.verifica(rot is not None and not any(A.texto_de(w) == "Ativar" for w in mesma_linha)
             and any(A.texto_de(w) == "✓" for w in mesma_linha),
             "chave de acesso ativa: aparece com ✓ e sem 'Ativar'",
             A.texto_de(rot) if rot is not None else "linha não achada")
A.fechar_app(cs, app)
sys.exit(rel.fim())
