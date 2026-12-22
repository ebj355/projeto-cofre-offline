"""Telas da área de fotos (ETAPA 4 do PLANO_AREA_DE_FOTOS.md). Abre janelas do cofre (de mentira) e clica sozinho.

1) o menu ⋯ tem "Fotos protegidas";
2) primeira vez: escolhe "usar só a senha do cofre", cria a área e a galeria abre;
3) adicionar uma foto com GPS: entra limpa, aparece a miniatura; "Ver" abre a foto numa janela; "Excluir" apaga;
4) senha própria desde o início: o código de recuperação aparece UMA vez; senha errada mostra erro e não apaga nada;
   a senha certa abre; o código de recuperação também abre;
5) Bloquear o cofre fecha a galeria e tranca as fotos.
Usa só cofres de teste em pasta temporária.
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import tkinter as tk  # noqa: E402
from tkinter import filedialog, messagebox  # noqa: E402

import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela roda em segundo plano (nao rouba foco, vai pro fundo)
import cofre_senhas as c  # noqa: E402
import fotos_cofre as fc  # noqa: E402
from PIL import Image  # noqa: E402

f = []


def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    f.append(bool(cond))


SENHA = "cavalo azul come pizza na chuva"  # pragma: allowlist secret  (senha falsa do teste)
SENHA_FOTOS = "girafa roxa dança samba no telhado 88"  # pragma: allowlist secret  (senha falsa do teste)
W = tempfile.mkdtemp(prefix="gui_fotos_")
log = []
messagebox.showinfo = lambda *a, **k: log.append(("info", a[1] if len(a) > 1 else ""))
messagebox.showwarning = lambda *a, **k: log.append(("aviso", a[1] if len(a) > 1 else ""))
messagebox.showerror = lambda *a, **k: log.append(("ERRO", a[1] if len(a) > 1 else ""))
messagebox.askyesno = lambda *a, **k: True

# foto de teste com GPS e câmera no EXIF
FOTO = os.path.join(W, "praia.jpg")
exif = Image.Exif()
exif[0x010F] = "CameraEspia"
exif[0x8825] = {1: "S", 2: (23.0, 33.0, 1.0)}
Image.new("RGB", (64, 48), (30, 140, 200)).save(FOTO, "JPEG", exif=exif.tobytes())


def todos(w):
    for ch in w.winfo_children():
        yield ch
        yield from todos(ch)


def janela_com(texto):
    """Último Toplevel que tem um botão/rádio com esse texto."""
    for d in reversed([w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]):
        for w in todos(d):
            if w.winfo_class() in ("TButton", "TRadiobutton") and str(w.cget("text")).startswith(texto):
                return d, w
    return None, None


def clicar(texto):
    _d, b = janela_com(texto)
    if b is not None:
        b.invoke()
    root.update()
    return b is not None


def abrir_app(caminho):
    global root
    root = tk.Tk()
    app = c.App(root, caminho)
    app.cofre = c.Cofre.abrir(caminho, senha=SENHA)
    app.tela_principal()
    app._com_espera = lambda funcao, texto="", atraso=0.0: funcao()   # sem a janelinha "aguarde" no teste
    root.update()
    return app


try:
    print("1) Menu ⋯")
    P1 = os.path.join(W, "a.dat")
    c.Cofre.criar(P1, SENHA, 5, c.MODO_OU, "alto").fechar()
    app = abrir_app(P1)
    rotulos = [i[0] for i in app._menu_mais.itens if isinstance(i, tuple)]
    ok(any(r.startswith("Fotos protegidas") for r in rotulos), "menu ⋯ tem 'Fotos protegidas…'")

    print("2) Primeira vez: usar a senha do cofre")
    passos = {"ok": False}

    def escolher():
        passos["ok"] = clicar("Usar só a senha do cofre") and clicar("Criar área de fotos")
    root.after(300, escolher)
    app.fotos()
    root.update()
    ok(passos["ok"], "janela de criação tem as 2 opções e o botão 'Criar área de fotos'")
    ok(app.cofre.fotos_existe() and not app.cofre.fotos_usa_senha_propria(), "área criada (senha do cofre)")
    gal, b_add = janela_com("Adicionar fotos")
    ok(gal is not None, "a galeria abriu")

    print("3) Adicionar, ver e excluir")
    filedialog.askopenfilenames = lambda **k: (FOTO,)
    log.clear()
    b_add.invoke()
    root.update()
    area = app.cofre.fotos_area()
    lista = area.listar()
    ok(len(lista) == 1 and lista[0]["nome"] == "praia.jpg", "foto guardada no cofre")
    ok(any(t == "info" and "1 foto" in m and "original continua" in m for t, m in log), "aviso: 1 foto, original ficou")
    ok(b"CameraEspia" not in area.ler(lista[0]["id"]), "a foto guardada não tem os dados da câmera")
    imgs = [w for w in todos(gal) if w.winfo_class() == "Label" and str(w.cget("image"))]
    ok(len(imgs) == 1, "a miniatura aparece na galeria")
    imgs[0].event_generate("<Button-1>")
    root.update()
    antes = len([w for w in todos(gal) if isinstance(w, tk.Toplevel)])
    clicar("Ver")
    vistas = [w for w in todos(gal) if isinstance(w, tk.Toplevel)]
    ok(len(vistas) == antes + 1, "'Ver' abre a foto numa janela")
    if vistas:
        foto_lbl = [w for w in todos(vistas[-1]) if w.winfo_class() == "Label" and str(w.cget("image"))]
        ok(bool(foto_lbl) and (int(foto_lbl[0].winfo_reqwidth()) >= 64), "a janela mostra a foto")
        vistas[-1].destroy()
    imgs[0].event_generate("<Button-1>")
    root.update()
    clicar("Excluir")
    ok(area.listar() == [], "'Excluir' apaga a foto")

    print("5a) Bloquear fecha a galeria e tranca as fotos")
    app.bloquear()
    root.update()
    ok(janela_com("Adicionar fotos")[0] is None, "galeria fechada ao bloquear")
    try:
        area.listar()
        ok(False, "área trancada ao bloquear")
    except fc.ErroAreaFechada:
        ok(True, "área trancada ao bloquear")
    root.destroy()

    print("4) Senha própria desde o início")
    P2 = os.path.join(W, "b.dat")
    c.Cofre.criar(P2, SENHA, 5, c.MODO_OU, "alto").fechar()
    app = abrir_app(P2)
    app._pedir_senha = lambda *a, **k: SENHA_FOTOS
    visto = {}

    def criar_extra():
        clicar("Senha própria para as fotos")
        clicar("Criar área de fotos")

    def anotar():
        d, b = janela_com("Já anotei")
        if d is not None:
            visto["codigo"] = [w.get() for w in todos(d) if w.winfo_class() == "TEntry"][0]
            b.invoke()
        else:
            root.after(200, anotar)
    root.after(300, criar_extra)
    root.after(500, anotar)
    app.fotos()
    root.update()
    ok(app.cofre.fotos_usa_senha_propria(), "área criada com senha própria")
    ok(len(visto.get("codigo", "")) > 20, "código de recuperação mostrado uma vez")
    for t in [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]:
        t.destroy()
    app.cofre.fechar_fotos()

    def digitar(texto, usar_codigo=False):
        def fazer():
            d, _b = janela_com("Abrir")
            if d is None:
                root.after(150, fazer)
                return
            if usar_codigo:
                clicar("Esqueci")
            e = [w for w in todos(d) if w.winfo_class() in ("TEntry", "Entry")][0]
            e.delete(0, "end")
            e.insert(0, texto)
            clicar("Abrir")
        root.after(200, fazer)

    log.clear()
    digitar("senha errada qualquer")
    app.fotos()
    root.update()
    ok(any(t == "ERRO" and "Nada foi apagado" in m for t, m in log), "senha das fotos errada: erro claro")
    ok(app.cofre.fotos_area() is None and os.path.isfile(os.path.join(c.pasta_fotos(P2), fc.NOME_INDICE)),
       "não abriu e nada foi apagado")
    app.cofre._fotos_bloqueado_ate = 0.0
    digitar(SENHA_FOTOS)
    app.fotos()
    root.update()
    ok(app.cofre.fotos_area() is not None and janela_com("Adicionar fotos")[0] is not None, "senha certa abre a galeria")
    for t in [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]:
        t.destroy()
    app.cofre.fechar_fotos()
    digitar(visto.get("codigo", ""), usar_codigo=True)
    app.fotos()
    root.update()
    ok(app.cofre.fotos_area() is not None, "código de recuperação abre")
    app.bloquear()
    root.update()
    root.destroy()
finally:
    shutil.rmtree(W, ignore_errors=True)

print("FALHAS:", f.count(False))
sys.exit(1 if False in f else 0)
