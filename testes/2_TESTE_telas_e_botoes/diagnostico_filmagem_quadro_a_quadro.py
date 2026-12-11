"""DIAGNÓSTICO (só Windows, em PRIMEIRO PLANO): filma, quadro a quadro, os momentos em que o usuário viu a tela "se
montando na frente dele" (relatos de 10/12), do jeito que ele vê na tela:

  1. senha_para_tela_principal   digitar a senha e clicar em Desbloquear (com a verificação de integridade que abre sozinha)
  2. abrir_novo_item             clicar em "Novo item"
  3. gerar_senha_na_tela_criar   tela de criar cofre: a senha mestra é preenchida (como faz o "Gerar…")
  4. destruir_e_tela_inicial     errar a senha até o limite: o cofre é destruído e volta a tela inicial

Usa o caminho de verdade (botões e campos) e fotografa os PIXELS da tela (BitBlt da área de trabalho, o mesmo que o olho
vê) cerca de 100 vezes por segundo numa thread à parte, guardando só os quadros que MUDAM.

Saída: testes/resultados/capturas/filmagem_quadro_a_quadro/<momento>/quadro_NN_+XXXms.png e o relatório
testes/resultados/resultado_filmagem_quadro_a_quadro.txt. Quadros intermediários entre a tela de antes e a tela final =
a tela se montando na frente do usuário.

NÃO roda dentro das baterias (o nome não começa com "2_teste_"): as baterias deixam as janelas atrás das outras e a
foto da tela pegaria o que estiver na frente. Rode com o .bat desta pasta e NÃO mexa no mouse/teclado (~40 s).
Usa cofres de mentira numa pasta temporária (apagada no fim); nunca toca no seu cofre de verdade."""
import ctypes
import hashlib
import os
import shutil
import sys
import tempfile
import threading
import time

if os.name != "nt":
    print("Este diagnóstico é só para o Windows (fotografa a tela de verdade).")
    sys.exit(0)

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
SAIDA = os.path.join(RAIZ, "testes", "resultados", "capturas", "filmagem_quadro_a_quadro")
RELATORIO = os.path.join(RAIZ, "testes", "resultados", "resultado_filmagem_quadro_a_quadro.txt")
# Liga o modo de captura de teste do cofre: sem ele o cofre se esconde de prints (a foto sairia preta).
# A pasta abaixo recebe as fotos lentas (700 ms) do próprio cofre; não são usadas aqui.
os.environ["COFRE_TESTE_CAPTURAS"] = os.path.join(SAIDA, "_fotos_lentas_do_cofre")
# Isola as preferências e o segredo local: o cenário 4 DESTRÓI um cofre de mentira, e a destruição apaga as
# preferências do usuário (%LOCALAPPDATA%\CofreSenhas). Rodando o .py, o cofre respeita estas variáveis.
_ISOLADA = tempfile.mkdtemp(prefix="cofre_filme_dados_")
for _var in ("LOCALAPPDATA", "APPDATA", "XDG_CONFIG_HOME"):
    os.environ[_var] = os.path.join(_ISOLADA, _var.lower())
    os.makedirs(os.environ[_var], exist_ok=True)

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)      # igual ao main() do cofre: coordenadas em pixels reais
except (AttributeError, OSError):
    ctypes.windll.user32.SetProcessDPIAware()

import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402
from ctypes import wintypes  # noqa: E402
from PIL import Image  # noqa: E402
import cofre_senhas as c  # noqa: E402

messagebox.showinfo = lambda *a, **k: None
messagebox.showwarning = lambda *a, **k: None
messagebox.showerror = lambda *a, **k: None
messagebox.askyesno = lambda *a, **k: False
c.NIVEIS["alto"] = (1, 8192)                 # derivação leve: a senha abre em ~1 s, como num PC rápido
linhas_rel = []


def rel(texto):
    print(texto, flush=True)
    linhas_rel.append(texto)


# ---------- foto da TELA (pixels reais), numa thread à parte ----------
u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32
u32.GetDC.restype = wintypes.HDC
u32.GetDC.argtypes = [wintypes.HWND]
u32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u32.GetAncestor.restype = wintypes.HWND
u32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
g32.CreateCompatibleDC.restype = wintypes.HDC
g32.CreateCompatibleDC.argtypes = [wintypes.HDC]
g32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
g32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
g32.SelectObject.restype = wintypes.HGDIOBJ
g32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
g32.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HDC,
                       ctypes.c_int, ctypes.c_int, wintypes.DWORD]
g32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
                          ctypes.c_void_p, wintypes.UINT]
g32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
g32.DeleteDC.argtypes = [wintypes.HDC]


class _Cab(ctypes.Structure):
    _fields_ = [("tam", wintypes.DWORD), ("larg", wintypes.LONG), ("alt", wintypes.LONG), ("planos", wintypes.WORD),
                ("bits", wintypes.WORD), ("comp", wintypes.DWORD), ("imagem", wintypes.DWORD),
                ("xppm", wintypes.LONG), ("yppm", wintypes.LONG), ("usadas", wintypes.DWORD),
                ("importantes", wintypes.DWORD)]


def foto_da_tela(x, y, w, h):
    """Pixels REAIS da tela nesse retângulo (o que o olho vê, já composto pelo Windows)."""
    tela = u32.GetDC(None)
    mem = g32.CreateCompatibleDC(tela)
    bmp = g32.CreateCompatibleBitmap(tela, w, h)
    velho = g32.SelectObject(mem, bmp)
    try:
        g32.BitBlt(mem, 0, 0, w, h, tela, x, y, 0x00CC0020 | 0x40000000)    # SRCCOPY | CAPTUREBLT
        cab = _Cab(ctypes.sizeof(_Cab), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(w * h * 4)
        g32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(cab), 0)
        return buf.raw
    finally:
        g32.SelectObject(mem, velho)
        g32.DeleteObject(bmp)
        g32.DeleteDC(mem)
        u32.ReleaseDC(None, tela)


class Filmadora(threading.Thread):
    """Fotografa o retângulo a cada ~10 ms e guarda só os quadros diferentes do anterior (máx. 60)."""

    def __init__(self, ret):
        super().__init__(daemon=True)
        self.ret, self.quadros, self.parar, self.t0, self.fotos = ret, [], threading.Event(), None, 0

    def run(self):
        x, y, w, h = self.ret
        self.t0 = time.perf_counter()
        ultimo = None
        while not self.parar.is_set() and len(self.quadros) < 60:
            dados = foto_da_tela(x, y, w, h)
            self.fotos += 1
            marca = hashlib.blake2b(dados, digest_size=16).digest()
            if marca != ultimo:
                self.quadros.append((time.perf_counter() - self.t0, dados))
                ultimo = marca
            time.sleep(0.008)


def retangulo_da_janela(root):
    hwnd = u32.GetAncestor(root.winfo_id(), 2)      # GA_ROOT: a janela de verdade (com a moldura)
    r = wintypes.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def todos(w):
    yield w
    for filho in w.winfo_children():
        yield from todos(filho)


def bombear(root, segundos):
    fim = time.perf_counter() + segundos
    while time.perf_counter() < fim:
        try:
            root.update()
        except tk.TclError:
            return
        time.sleep(0.005)


def cofre_de_mentira(pasta, nome, tentativas=5):
    caminho = os.path.join(pasta, nome)
    v = c.Cofre.criar(caminho, SENHA, tentativas, c.MODO_OU, "alto")
    grupos = ["Bancos", "Redes sociais", "Trabalho", "Email", "Compras", "Streaming", "Jogos", "Governo"]
    pessoas = ["", "Ana", "Bruno", "Carla", "Daniel", "Eva"]
    for i in range(60):
        v.registros.append(c.novo_item(servico=f"Conta {i:02d}", login=f"u{i}@x.com", senha=f"Senha-{i}-Forte!xx",
                                       grupo=grupos[i % 8], pessoa=pessoas[i % 6]))
    v.salvar()
    v.fechar()
    return caminho


def abrir_app(caminho):
    root = tk.Tk()
    root.geometry("1280x800+40+40")
    app = c.App(root, caminho)
    app._app_sem_foco = lambda: False
    root.attributes("-topmost", True)               # nada pode ficar na frente enquanto filmamos
    root.lift()
    root.focus_force()
    bombear(root, 0.8)
    return root, app


def desbloquear_sem_filmar(root, senha):
    campo = next(w for w in todos(root) if w.winfo_class() == "TEntry" and str(w.cget("show")) == "•")
    campo.focus_force()
    campo.insert(0, senha)
    next(w for w in todos(root) if w.winfo_class() == "TButton" and str(w.cget("text")) == "Desbloquear").invoke()
    bombear(root, 3.0)
    for t in [w for w in root.winfo_children() if w.winfo_class() == "Toplevel"]:
        t.destroy()                                 # fecha a verificação de integridade que abre sozinha
    bombear(root, 0.5)


def filmar(nome, root, acao, segundos=4.0):
    """Liga a câmera, espera 0,25 s (referência), faz a ação e deixa o laço rodar; grava os quadros e o resumo."""
    ret = retangulo_da_janela(root)
    cam = Filmadora(ret)
    cam.start()
    time.sleep(0.25)
    t_acao = time.perf_counter() - cam.t0
    acao()
    bombear(root, segundos)
    cam.parar.set()
    cam.join(2)
    pasta = os.path.join(SAIDA, nome)
    os.makedirs(pasta, exist_ok=True)
    w, h = ret[2], ret[3]
    for i, (t, dados) in enumerate(cam.quadros):
        arq = f"quadro_{i:02d}_{'+' if t >= t_acao else '-'}{abs(t - t_acao) * 1000:05.0f}ms.png"
        Image.frombuffer("RGBA", (w, h), dados, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(pasta, arq))
    depois = [q for q in cam.quadros if q[0] >= t_acao]
    inter = max(0, len(depois) - 1)
    rel(f"\n[{nome}] fotos: {cam.fotos} | quadros diferentes depois da ação: {len(depois)}"
        f" (ideal: 1; +1 ou +2 se uma janela surgir por cima depois)")
    rel(("[AVISO] " if inter > 2 else "[OK]    ") + f"{inter} quadro(s) intermediário(s) -> fotos em {pasta}")


SENHA = "cavalo azul come pizza na chuva"
W = tempfile.mkdtemp(prefix="cofre_filme_")
if os.path.isdir(SAIDA):
    shutil.rmtree(SAIDA, ignore_errors=True)
os.makedirs(SAIDA, exist_ok=True)
rel("=== Filmagem quadro a quadro (pixels reais da tela, ~100 fotos por segundo) ===")

# 1 e 2: cofre com 60 contas
P1 = cofre_de_mentira(W, "f1.dat")
root, app = abrir_app(P1)
campo = next(w for w in todos(root) if w.winfo_class() == "TEntry" and str(w.cget("show")) == "•")
campo.focus_force()
campo.insert(0, SENHA)
bombear(root, 0.2)
botao = next(w for w in todos(root) if w.winfo_class() == "TButton" and str(w.cget("text")) == "Desbloquear")
filmar("1_senha_para_tela_principal", root, botao.invoke)
for t in [w for w in root.winfo_children() if w.winfo_class() == "Toplevel"]:
    t.destroy()
bombear(root, 0.5)
filmar("2_abrir_novo_item", root, app.novo, 2.5)
root.destroy()

# 3: tela de criar cofre, a senha mestra é preenchida (como faz o "Gerar…")
root, app = abrir_app(os.path.join(W, "novo.dat"))
campo = next(w for w in todos(root) if w.winfo_class() == "TEntry" and str(w.cget("show")) == "•")
filmar("3_gerar_senha_na_tela_criar", root,
       lambda: (campo.insert(0, c.gerar_senha(24)), campo.event_generate("<KeyRelease>")), 2.0)
root.destroy()

# 4: errar a senha até o limite (2 tentativas): destrói e volta à tela inicial
P4 = cofre_de_mentira(W, "f4.dat", tentativas=2)
root, app = abrir_app(P4)


def errar():
    campo_ = next(w for w in todos(root) if w.winfo_class() == "TEntry" and str(w.cget("show")) == "•")
    campo_.delete(0, "end")
    campo_.insert(0, "senha errada qualquer 999")
    next(w for w in todos(root) if w.winfo_class() == "TButton" and str(w.cget("text")) == "Desbloquear").invoke()


errar()
bombear(root, 2.5)
filmar("4_destruir_e_tela_inicial", root, errar, 5.0)
try:
    root.destroy()
except tk.TclError:
    pass

shutil.rmtree(W, ignore_errors=True)
shutil.rmtree(_ISOLADA, ignore_errors=True)
os.makedirs(os.path.dirname(RELATORIO), exist_ok=True)
with open(RELATORIO, "w", encoding="utf-8") as arq:
    arq.write("\n".join(linhas_rel) + "\n")
print(f"\nRelatório: {RELATORIO}")
