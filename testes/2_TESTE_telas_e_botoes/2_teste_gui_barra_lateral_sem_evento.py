"""Barra lateral: os ganchos de clique/passada do mouse não podem quebrar se o Tk os chamar SEM o evento.

Motivo (GitHub, 2026-12-02): '2_teste_gui_combinacoes_rapidas.py' falhou com
"TypeError: BarraLateral._desenhar.<locals>.<lambda>() missing 1 required positional argument: 'ev'".
Quando uma janela é destruída no meio de um clique/hover, o Tk pode chamar o gancho sem os dados do evento. Os ganchos
eram 'lambda ev, ...' (ev obrigatório). Agora são 'lambda ev=None, ...'.
O teste chama cada gancho de <Button-1>, <Button-3>, <Enter> e <Leave> de cada linha da barra SEM argumentos
e confere que nenhuma exceção chega ao Tk. Linux (xvfb-run) e Windows."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A          # noqa: E402

TMP = A.preparar("cofre_gui_barra_sem_evento_", limite_segundos=300)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
rel = A.Relatorio("Barra lateral: ganchos chamados sem o evento")
itens = [dict(servico=f"Conta {i}", login=f"u{i}@x.com", senha=f"Senha-{i}-Forte!xx", grupo=("Bancos", "Compras")[i % 2],
              pessoa=("", "Ana")[i % 2]) for i in range(8)]
app, root, erros, msgs = A.abrir_app(cs, TMP, itens)
app._app_sem_foco = lambda: False
A.bombear(root, 0.4)

barras = [b for b in (getattr(app, "lateral", None), getattr(app, "lateral_pessoas", None)) if b is not None and getattr(b, "_itens", None)]
rel.verifica(bool(barras), "a barra lateral existe e tem linhas")
chamadas = 0
for barra in barras:
    for iid, item in list(barra._itens.items()):
        acao = bool(item["ent"].get("acao"))
        for w in item["partes"]:
            for evento in ("<Button-1>", "<Button-3>", "<Enter>", "<Leave>"):
                if evento == "<Button-1>" and acao:
                    continue                                          # 'Adicionar pessoa/Novo grupo' abrem janela modal
                script = w.bind(evento)
                for nome in re.findall(r"\[(\S+)\s+%#", script or ""):  # nome do comando Tcl registrado pelo Tkinter
                    try:
                        w.tk.call(nome)                              # chamada SEM argumentos (sem o evento)
                        chamadas += 1
                    except Exception:                                # o erro do Python também sai pelo relatório do Tk
                        pass
A.bombear(root, 0.3)
rel.verifica(chamadas >= 4, f"ganchos chamados sem evento ({chamadas})")
e = erros.pegar()
rel.verifica(not e, "nenhuma exceção do Tk quando o gancho vem sem o evento", (e[0][-300:] if e else ""))
rel.fim()
