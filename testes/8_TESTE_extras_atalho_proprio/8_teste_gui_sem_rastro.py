#!/usr/bin/env python3
"""Teste SEM RASTRO: depois de arrastar/redimensionar uma janela, a imagem tem de ficar IGUAL a de uma janela nova do mesmo tamanho.

Por que existe: o teste visual bruto so confere a tela principal e so volta ao tamanho original; ele nao pega rastro
de desenho (restos do brilho de fundo, faixas, pedacos da tela antiga) nas telas de CRIAR cofre, de DESBLOQUEIO e na
janela "Novo item". Aqui cada tela e fotografada em varios tamanhos, de duas formas:
  A) REFERENCIA: a tela e montada do zero ja no tamanho final;
  B) CAMINHO: a tela e montada num tamanho, e arrastada aos poucos (dezenas de passos, indo e voltando) ate o final.
As duas fotos tem de ser iguais. Se nao forem, o teste reprova e grava as imagens (certa, com rastro e diferenca) em
testes\\resultados\\sem_rastro\\ para voce ver onde ficou o defeito.
Controle: se a propria tela montada do zero duas vezes nao sai igual (cursor, animacao), o teste avisa PULADO em vez de reprovar.
Variaveis opcionais: COFRE_RASTRO_TOL (fracao de pixels aceita, padrao 0.002), COFRE_RASTRO_SEMENTE.
Saida no padrao dos outros testes: [OK]/[FALHOU]/[PULADO], 'PASSOU n / m' e 'FALHAS: [...]'."""
import os
import random
import shutil
import sys
import tempfile
import time
import traceback

for _f in (sys.stdout, sys.stderr):
    try:
        _f.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = AQUI
while True:
    if os.path.exists(os.path.join(RAIZ, "cofre_senhas.py")):
        break
    _pai = os.path.dirname(RAIZ)
    if _pai == RAIZ:
        print("[FALHOU] nao achei cofre_senhas.py acima desta pasta")
        print("PASSOU 0 / 1\nFALHAS: ['sem_cofre_senhas']")
        sys.exit(1)
    RAIZ = _pai
sys.path.insert(0, RAIZ)
os.environ["COFRE_GUI_TESTS_BACKGROUND"] = "1"
os.environ["COFRE_SEM_VERIFICACAO_INICIAL"] = "1"

TOL = float(os.environ.get("COFRE_RASTRO_TOL", "0.002"))
SEMENTE = int(os.environ.get("COFRE_RASTRO_SEMENTE", "7"))
SENHA = "Senha-Rastro-Teste-2026!"
SAIDA = os.path.join(RAIZ, "testes", "resultados", "sem_rastro")

total, falhas = 0, []


def ok(cond, msg):
    global total
    total += 1
    print(("  [OK]   " if cond else "  [FALHOU] ") + msg, flush=True)
    if not cond:
        falhas.append(msg[:90])
    return cond


def info(msg):
    print("  [info] " + msg, flush=True)


def pulado(msg):
    print("  [PULADO] " + msg, flush=True)


try:
    import tkinter as tk
except ImportError:
    print("[PULADO] Tkinter indisponivel neste Python")
    sys.exit(0)
try:
    from PIL import Image, ImageChops
except ImportError:
    print("[PULADO] Pillow indisponivel: sem fotos nao ha como comparar")
    sys.exit(0)

import cofre_senhas as cs
# Janelas em segundo plano nunca recebem foco: sem isto o bloqueio por falta de foco (20 s) tranca o cofre no meio do teste.
cs.App._app_sem_foco = lambda self: False
# O bloqueio por INATIVIDADE (padrao 1 min sem uso) tambem sai do caminho: sem cliques, o cofre se trancava no meio do teste
# (a foto da cena "principal" virava a tela de DESBLOQUEIO e o dialogo "Novo item" era destruido). Tem teste proprio.
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000

EH_WINDOWS = sys.platform == "win32"
cs.proteger_contra_captura = lambda janela: True          # SO neste processo de teste: sem isso a janela sai preta nas fotos
erros_tk = []

# ---------------------------------------------------------------- fotografia da janela (igual a do teste visual bruto)
def _capturar_windows(root):
    import ctypes
    from ctypes import wintypes
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    u.GetAncestor.restype, u.GetAncestor.argtypes = wintypes.HWND, (wintypes.HWND, wintypes.UINT)
    u.GetDC.restype, u.GetDC.argtypes = ctypes.c_void_p, (wintypes.HWND,)
    u.ReleaseDC.argtypes = (wintypes.HWND, ctypes.c_void_p)
    u.PrintWindow.argtypes = (wintypes.HWND, ctypes.c_void_p, wintypes.UINT)
    g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = ctypes.c_void_p, (ctypes.c_void_p,)
    g.CreateCompatibleBitmap.restype = ctypes.c_void_p
    g.CreateCompatibleBitmap.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_int)
    g.SelectObject.restype, g.SelectObject.argtypes = ctypes.c_void_p, (ctypes.c_void_p, ctypes.c_void_p)
    g.DeleteObject.argtypes = (ctypes.c_void_p,)
    g.DeleteDC.argtypes = (ctypes.c_void_p,)
    g.GetDIBits.argtypes = (ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
                            ctypes.c_void_p, wintypes.UINT)

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                    ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                    ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                    ("biClrImportant", wintypes.DWORD)]
    hwnd = u.GetAncestor(wintypes.HWND(root.winfo_id()), 2)
    rc = wintypes.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(rc))
    w, h = rc.right - rc.left, rc.bottom - rc.top
    if w <= 0 or h <= 0:
        return None
    dc_tela = u.GetDC(None)
    mem = g.CreateCompatibleDC(dc_tela)
    bmp = g.CreateCompatibleBitmap(dc_tela, w, h)
    antigo = g.SelectObject(mem, bmp)
    try:
        u.PrintWindow(hwnd, mem, 2)                       # PW_RENDERFULLCONTENT: pega a janela mesmo coberta por outras
        bih = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(w * h * 4)
        g.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bih), 0)
        return Image.frombuffer("RGBA", (w, h), bytes(buf), "raw", "BGRA", 0, 1).convert("RGB")
    finally:
        g.SelectObject(mem, antigo)
        g.DeleteObject(bmp)
        g.DeleteDC(mem)
        u.ReleaseDC(None, dc_tela)


def capturar(root):
    """Foto da janela principal como imagem RGB, ou None se nao for possivel."""
    if Image is None:
        return None
    try:
        root.update_idletasks()
        if EH_WINDOWS:
            return _capturar_windows(root)
        from PIL import ImageGrab
        x, y, w, h = root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()
        return ImageGrab.grab(bbox=(x, y, x + w, y + h)).convert("RGB")
    except Exception:
        return None


def capturar(janela):
    """Foto de uma janela (principal ou dialogo) como imagem RGB, ou None se nao for possivel."""
    try:
        janela.update_idletasks()
        if EH_WINDOWS:
            return _capturar_windows(janela)
        from PIL import ImageGrab
        x, y, w, h = janela.winfo_rootx(), janela.winfo_rooty(), janela.winfo_width(), janela.winfo_height()
        return ImageGrab.grab(bbox=(x, y, x + w, y + h)).convert("RGB")
    except Exception:
        return None


def foto_util(img):
    """True se a foto tem conteudo de verdade (nao e preta/vazia por protecao de captura)."""
    if img is None:
        return False
    peq = img.resize((48, 32)).convert("RGB")
    b = peq.tobytes()
    return len(set(zip(b[0::3], b[1::3], b[2::3]))) > 6


def fracao_diferente(a, b):
    if a is None or b is None or a.size != b.size:
        return 1.0
    d = ImageChops.difference(a, b).convert("L").point(lambda p: 255 if p > 14 else 0)
    return d.histogram()[255] / float(a.size[0] * a.size[1])



def assentar(janela, quadros=14, pausa=0.012):
    """Deixa o Tk desenhar tudo ate a imagem assentar."""
    for _ in range(quadros):
        janela.update()
        time.sleep(pausa)


def arrastar(janela, de, para, passos=24):
    """Imita o arrasto da borda: muitos tamanhos pequenos em sequencia, sem esperar a tela assentar."""
    for i in range(1, passos + 1):
        w = int(round(de[0] + (para[0] - de[0]) * i / passos))
        h = int(round(de[1] + (para[1] - de[1]) * i / passos))
        janela.geometry(f"{w}x{h}")
        janela.update()
        time.sleep(0.004)


def salvar(nome, certa, com_rastro):
    """Grava as imagens do defeito para o dono do projeto ver."""
    try:
        os.makedirs(SAIDA, exist_ok=True)
        base = os.path.join(SAIDA, nome)
        certa.save(base + "_certa.png")
        com_rastro.save(base + "_com_rastro.png")
        if certa.size == com_rastro.size:
            dif = ImageChops.difference(certa, com_rastro).convert("L").point(lambda p: 255 if p > 14 else 0)
            dif.save(base + "_diferenca.png")
    except Exception:
        pass


def comparar(rotulo, nome_arq, certa, atual):
    if certa is None or atual is None:
        ok(False, f"{rotulo}: nao deu para fotografar")
        return
    f = fracao_diferente(certa, atual)
    bom = ok(f <= TOL, f"{rotulo}: sem rastro ({f * 100:.3f}% dos pixels diferem; aceito ate {TOL * 100:.2f}%)")
    if not bom:
        salvar(nome_arq, certa, atual)


# ================================================================ PREPARO
print("=== Teste SEM RASTRO: imagem depois de redimensionar = imagem de uma janela nova ===")
random.seed(SEMENTE)
pasta = tempfile.mkdtemp(prefix="cofre_rastro_")
caminho = os.path.join(pasta, "cofre.dat")
caminho_novo = os.path.join(pasta, "ainda_nao_existe.dat")
root = None
try:
    if os.path.isdir(SAIDA):
        shutil.rmtree(SAIDA, ignore_errors=True)
    c = cs.Cofre.criar(caminho, SENHA, nivel="alto")
    for i in range(14):
        c.registros.append(cs.novo_item(servico=f"Conta {i}", login=f"usuario{i}@exemplo.com.br",
                                        senha=f"S3nh@-{i}-xyz", grupo=["Banco", "Trabalho", "Compras"][i % 3]))
    c.salvar()
    c.fechar()
    root = tk.Tk()
    root.withdraw()
    root.report_callback_exception = lambda t, v, tb: erros_tk.append("callback: " + "".join(
        traceback.format_exception_only(t, v)).strip())
    app = cs.App(root, caminho)
    cs.revelar_janela(root)
    assentar(root, 25)
except Exception:
    print("[FALHOU] nao foi possivel montar o cenario de teste")
    traceback.print_exc()
    print("PASSOU 0 / 1\nFALHAS: ['cenario']")
    shutil.rmtree(pasta, ignore_errors=True)
    sys.exit(1)

foto0 = capturar(root)
if not foto_util(foto0):
    pulado("nao deu para fotografar a janela neste ambiente (captura bloqueada); teste sem rastro pulado")
    try:
        root.destroy()
    except tk.TclError:
        pass
    shutil.rmtree(pasta, ignore_errors=True)
    print("PASSOU 0 / 0\nFALHAS: []")
    sys.exit(0)

larg0, alt0 = root.winfo_width(), root.winfo_height()
tela_w, tela_h = root.winfo_screenwidth() - 60, root.winfo_screenheight() - 120
TAM = []
for (a, b) in [(1040, 660), (1280, 720), (1500, 880), (1160, 780)]:
    t = (min(max(cs._px(a), 1), tela_w), min(max(cs._px(b), 1), tela_h))
    if t not in TAM:
        TAM.append(t)
info(f"janela inicial {larg0}x{alt0}; tamanhos testados: {TAM}")


# ================================================================ TELAS INTEIRAS (criar, desbloqueio, principal)
def monta_criar():
    app.cofre = None
    app.caminho = caminho_novo           # arquivo inexistente: e a tela de CRIAR cofre (senha e configuracao)
    app.tela_criar()


def monta_desbloqueio():
    app.cofre = None
    app.caminho = caminho
    app.tela_desbloqueio()


def monta_principal():
    app.caminho = caminho
    if app.cofre is None:
        app.cofre = cs.Cofre.abrir(caminho, senha=SENHA)
    app.tela_principal()


def cena_inteira(nome, monta):
    print(f"\n== Tela '{nome}'")
    try:
        refs = {}
        for tam in TAM:                                       # A) referencia: montada do zero no tamanho final
            root.geometry(f"{tam[0]}x{tam[1]}")
            assentar(root, 6)
            monta()
            assentar(root, 18)
            refs[tam] = capturar(root)
        root.geometry(f"{TAM[0][0]}x{TAM[0][1]}")             # controle de estabilidade
        assentar(root, 6)
        monta()
        assentar(root, 18)
        est = fracao_diferente(refs[TAM[0]], capturar(root))
        if est > TOL:
            pulado(f"'{nome}': montar duas vezes no mesmo tamanho ja da imagens diferentes ({est * 100:.3f}%); sem base para comparar")
            return
        root.geometry(f"{larg0}x{alt0}")                      # B) caminho: arrastar aos poucos, indo e voltando
        assentar(root, 6)
        monta()
        assentar(root, 18)
        atual = (larg0, alt0)
        for n, alvo in enumerate(TAM + TAM[::-1][1:]):
            arrastar(root, atual, alvo)
            atual = alvo
            assentar(root, 20)
            comparar(f"'{nome}' arrastada ate {alvo[0]}x{alvo[1]}", f"{nome}_{n}_{alvo[0]}x{alvo[1]}", refs[alvo], capturar(root))
    except Exception:
        ok(False, f"'{nome}': erro ao montar ou redimensionar a tela")
        traceback.print_exc()


cena_inteira("criar cofre", monta_criar)
cena_inteira("desbloqueio", monta_desbloqueio)
cena_inteira("principal", monta_principal)


# ================================================================ JANELA "NOVO ITEM"
def janelas_extras():
    try:
        return [w for w in root.winfo_children() if w.winfo_class() == "Toplevel"]
    except tk.TclError:
        return []


def com_dialogo(acao, limite=90):
    """Abre 'Novo item', roda acao(janela) de dentro do laco do Tk (o dialogo pode ser modal) e fecha."""
    feito = {"v": False, "r": None}

    def condutor():
        try:
            tops = janelas_extras()
            if tops:
                assentar(tops[-1], 12)
                feito["r"] = acao(tops[-1])
        except Exception:
            erros_tk.append("dialogo: " + traceback.format_exc()[-300:])
        finally:
            for t in janelas_extras():
                try:
                    t.destroy()
                except tk.TclError:
                    pass
            feito["v"] = True
    root.after(500, condutor)
    app.dialogo_registro(None)
    fim = time.time() + limite
    while not feito["v"] and time.time() < fim:
        root.update()
        time.sleep(0.02)
    return feito["r"]


print("\n== Janela 'Novo item'")
try:
    app.cofre = app.cofre or cs.Cofre.abrir(caminho, senha=SENHA)
    root.geometry(f"{larg0}x{alt0}")
    assentar(root, 10)
    monta_principal()
    assentar(root, 20)
    base_dlg = com_dialogo(lambda top: (top.winfo_width(), top.winfo_height()))
    if not base_dlg:
        ok(False, "'Novo item': o dialogo nao abriu")
    else:
        bw, bh = base_dlg
        info(f"'Novo item' abre com {bw}x{bh}")
        sw, sh = root.winfo_screenwidth() - 60, root.winfo_screenheight() - 120
        DTAM = []
        for (dw, dh) in [(140, 90), (40, 210), (220, 30), (90, 120)]:
            t = (min(bw + dw, sw), min(bh + dh, sh))
            if t not in DTAM:
                DTAM.append(t)
        refs_d = {}
        for tam in DTAM:                                       # A) referencia: dialogo novo ja no tamanho final
            refs_d[tam] = com_dialogo(lambda top, t=tam: (top.geometry(f"{t[0]}x{t[1]}"), assentar(top, 18), capturar(top))[2])

        def caminho_dialogo(top):
            atual = (top.winfo_width(), top.winfo_height())
            fotos = []
            for n, alvo in enumerate(DTAM + DTAM[::-1][1:]):    # B) caminho: muda de tamanho aos poucos, indo e voltando
                arrastar(top, atual, alvo, passos=16)
                atual = alvo
                assentar(top, 20)
                fotos.append((n, alvo, capturar(top)))
            return fotos
        fotos_d = com_dialogo(caminho_dialogo) or []
        ok(bool(fotos_d), "'Novo item': o teste conseguiu redimensionar o dialogo")
        for n, alvo, foto in fotos_d:
            comparar(f"'Novo item' redimensionada ate {alvo[0]}x{alvo[1]}", f"novo_item_{n}_{alvo[0]}x{alvo[1]}", refs_d[alvo], foto)
except Exception:
    ok(False, "'Novo item': erro ao montar ou redimensionar o dialogo")
    traceback.print_exc()

# ================================================================ RESUMO
ok(not erros_tk, f"nenhuma excecao de callback durante o teste ({erros_tk[:1]})")
if os.path.isdir(SAIDA):
    info(f"imagens dos defeitos gravadas em {SAIDA}")
try:
    root.destroy()
except tk.TclError:
    pass
shutil.rmtree(pasta, ignore_errors=True)
print(f"\nPASSOU {total - len(falhas)} / {total}")
print(f"FALHAS: {falhas}")
sys.exit(1 if falhas else 0)
