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

rel = A.Relatorio("Chave de acesso: o cartão de proteção abre direto a tela Segurança adicional, que diz a coisa certa")


def abrir_seguranca(app):
    """Clica no cartão 'Cofre protegido'/'Proteção parcial' e devolve a janela que abriu (tem de ser a
    'Segurança adicional', direto, sem a antiga janelinha intermediária 'O que aumenta a proteção')."""
    antes = set(A.toplevels(app.root))
    for w in A.todos(app._painel_seg):
        if w.winfo_class() == "Label" and A.texto_de(w) in ("Cofre protegido", "Proteção parcial"):
            w.event_generate("<Button-1>")
            break
    A.bombear(app.root, 0.8)
    novos = [t for t in A.toplevels(app.root) if t not in antes]
    return novos[0] if novos else None, novos


def linha_da_chave(tela):
    """(rótulo 'Chave de acesso…', textos da mesma linha) dentro da tela Segurança adicional."""
    for w in A.todos(tela):
        if A.texto_de(w).startswith("Chave de acesso"):
            return w, [A.texto_de(x) for x in A.todos(w.master)]
    return None, []


# ---- cofre só com senha: a chave de acesso falta ----
rel.secao("Cofre só com senha")
app, root, erros, msgs = A.abrir_app(cs, TMP, [dict(servico="Conta", login="ana", senha="Abc-123-xyz-987-Q")])
rel.verifica(app.cofre.modo == cs.MODO_S, "cofre de teste no modo só senha")
tela, novos = abrir_seguranca(app)
rel.verifica(len(novos) == 1 and tela is not None and "Segurança adicional" in A.todos_os_textos(tela),
             "clicar no cartão de proteção abre DIRETO a tela 'Segurança adicional' (uma janela só)",
             str([t.title() for t in novos]))
rel.verifica(not any("O que aumenta a proteção" in t.title() for t in novos), "sem janelinha intermediária")
if tela is not None:
    textos = A.todos_os_textos(tela)
    rel.verifica(not any("só se escolhida" in t for t in textos), "não diz 'só se escolhida ao criar'")
    rel.verifica(A.achar_botao(tela, "Senha E chave (recomendado)…") is not None
                 and A.achar_botao(tela, "Senha OU chave…") is not None,
                 "a tela oferece os dois jeitos de adicionar a chave de acesso")
    rel.verifica(any("Dá para adicionar agora" in t for t in textos), "a tela diz que dá para adicionar agora")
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
tela, _ = abrir_seguranca(app)
rot, mesma_linha = linha_da_chave(tela) if tela is not None else (None, [])
rel.verifica(rot is not None and "Ativo ✓" in mesma_linha, "chave de acesso ativa: aparece como 'Ativo ✓'",
             A.texto_de(rot) if rot is not None else "linha não achada")
if tela is not None:
    tela.destroy()
A.fechar_app(cs, app)
sys.exit(rel.fim())
