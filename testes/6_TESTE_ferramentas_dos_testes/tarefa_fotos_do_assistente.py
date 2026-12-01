# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Investigação temporária do assistente: FOTOGRAFA quadro a quadro, no Windows de verdade, a abertura das telas do
cofre (tela principal, quadro de proteção, Novo item, detalhe, troca de pessoa) com um cofre de DEMONSTRAÇÃO temporário
(60 contas, 6 pessoas, 8 grupos; nada do cofre real). Só para ver defeitos de desenho; a proteção contra captura é
desligada SÓ neste processo de diagnóstico. Fotos em testes/resultados/_capturas_assistente/win_*.png."""
import os, sys, time, threading, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
SAIDA = os.path.join(RAIZ, "testes", "resultados", "_capturas_assistente")
os.makedirs(SAIDA, exist_ok=True)
import tkinter as tk
from PIL import ImageGrab
import cofre_senhas as c
from tkinter import messagebox
messagebox.askyesno = lambda *a, **k: False
messagebox.showinfo = lambda *a, **k: None
c.proteger_contra_captura = lambda janela: False          # só neste diagnóstico: a foto precisa ver a janela
c.NIVEIS["alto"] = (1, 8192)
W = tempfile.mkdtemp(prefix="cofre_demo_fotos_"); P = os.path.join(W, "demo.dat"); S = "cavalo azul come pizza na chuva"
v = c.Cofre.criar(P, S, 5, c.MODO_OU, "alto")
grupos = ["Bancos", "Redes sociais", "Trabalho", "Email", "Compras", "Streaming", "Jogos", "Governo"]
pessoas = ["", "Ana", "Bruno", "Carla", "Daniel", "Eva"]
marcas = ["Nubank", "Itaú", "Gmail", "Netflix", "Amazon", "Facebook", "Instagram", "Steam", "Spotify", "Outlook",
          "Gov.br", "Mercado Livre", "Banco do Brasil", "Bradesco", "WhatsApp"]
for i in range(60):
    v.registros.append(c.novo_item(servico=marcas[i % len(marcas)] + ("" if i < len(marcas) else f" {i}"),
                                   login=f"user{i}@x.com", senha=f"Senha-{i}-Forte!xx", grupo=grupos[i % len(grupos)],
                                   pessoa=pessoas[i % len(pessoas)]))
v.salvar(); v.fechar()
root = tk.Tk(); app = c.App(root, P)
gravando = {"nome": None, "n": 0, "fim": 0}


def caixa():
    root.update_idletasks()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    return (x, y, x + root.winfo_width(), y + root.winfo_height())


def fotografo():
    while True:
        nome = gravando["nome"]
        if nome and time.time() < gravando["fim"] and gravando["n"] < 14:
            try:
                img = ImageGrab.grab(bbox=gravando["bbox"], all_screens=True)
                img = img.resize((img.width // 2, img.height // 2))
                img.save(os.path.join(SAIDA, f"win_{nome}_{gravando['n']:02d}.png"))
                gravando["n"] += 1
            except Exception as ex:                  # noqa: BLE001
                print("foto falhou:", ex, flush=True)
        time.sleep(0.035)


threading.Thread(target=fotografo, daemon=True).start()


def cena(nome, acao, segundos=1.2):
    for _ in range(10):
        root.update()
    gravando.update(nome=nome, n=0, fim=time.time() + segundos, bbox=caixa())
    t0 = time.perf_counter()
    acao()
    dt = time.perf_counter() - t0
    fim = time.time() + segundos
    while time.time() < fim:
        root.update(); time.sleep(0.01)
    gravando["nome"] = None
    final = ImageGrab.grab(bbox=caixa(), all_screens=True)
    final.save(os.path.join(SAIDA, f"win_{nome}_final.png"))
    print(f"{nome}: ação {dt*1000:.0f} ms, {gravando['n']} quadros", flush=True)


root.update()
cena("principal", lambda: (setattr(app, "cofre", c.Cofre.abrir(P, senha=S)), app.tela_principal()), 2.0)
cena("protecao", lambda: (setattr(app, "_seg_aberto", True), app._atualizar_indicadores()))
cena("protecao_fecha", lambda: (setattr(app, "_seg_aberto", False), app._atualizar_indicadores()))
cena("novo_item", lambda: app.dialogo_registro(None), 1.5)
for w in root.winfo_children():
    if isinstance(w, tk.Toplevel):
        w.destroy()
primeiro = app.tree.get_children()[0] if app.tree.get_children() else None
if primeiro:
    cena("detalhe", lambda: (app.tree.selection_set(primeiro)))
cena("pessoa_ana", lambda: (app.filtro_pessoa.set("Ana"), app.atualizar_lista()))
cena("pessoa_todas", lambda: (app.filtro_pessoa.set("*"), app.atualizar_lista()))
root.destroy()
print("FIM DAS FOTOS", flush=True)
