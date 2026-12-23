"""Interface (SEVERO): formulário "Novo item" / "Editar item" ao adicionar, remover e ADICIONAR DE NOVO as credenciais
extras, várias vezes seguidas e em janelas principais de tamanhos diferentes. Em TODO passo o diálogo precisa:
 - ficar inteiro dentro da tela (nada cortado em cima, embaixo, à esquerda ou à direita);
 - não passar do tamanho da janela principal do cofre (altura - 40 px; sobra rolagem, não janela gigante);
 - manter Salvar/Cancelar visíveis e dentro do diálogo e da tela;
 - não gerar exceção no Tk;
 - voltar ao tamanho original quando tudo é removido (sem espaço vazio e sem saltar de posição)."""
import os as _os, sys as _sys, tempfile as _tf
_RAIZ = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
import faulthandler; faulthandler.dump_traceback_later(240, exit=True)
import os, sys, time, random
sys.path.insert(0, _RAIZ)
os.environ["COFRE_SEM_VERIFICACAO_INICIAL"] = "1"
import tkinter as tk
from tkinter import ttk, messagebox
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela roda em segundo plano (nao rouba foco, vai pro fundo)
import cofre_senhas as c
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))
W = _tf.mkdtemp(prefix="cofre_gui_"); P = os.path.join(W, "s.dat")
SENHA = "cavalo azul come pizza na chuva"
v = c.Cofre.criar(P, SENHA, 5, c.MODO_OU, "alto"); v.salvar(); v.fechar()
messagebox.askyesno = lambda *a, **k: True
messagebox.showinfo = messagebox.showwarning = messagebox.showerror = lambda *a, **k: None
root = tk.Tk(); app = c.App(root, P)
app.cofre = c.Cofre.abrir(P, senha=SENHA); app.tela_principal(); root.update()
app._app_sem_foco = lambda: False   # o foco do sistema não é medido aqui: sem isto o cofre bloqueia (20 s sem foco) e fecha o diálogo no meio
c.tempo_suspeito = lambda: False   # idem para o anti-debug por tempo: senão o diálogo "some sozinho" no meio do teste
c._tempo_suspeito_relogio_vs_cpu = lambda: False
app._bloquear_por_inatividade = lambda: None   # inatividade (1 min) fecharia o dialogo na volta 2: o teste usa .invoke() (sem input real que zere o relogio)
try:
    if getattr(app, "_timer_bloqueio", None): app.root.after_cancel(app._timer_bloqueio); app._timer_bloqueio = None
except Exception: pass
erros_tk = []
root.report_callback_exception = lambda exc, val, tb: erros_tk.append(repr(val))
random.seed(20261218)

def filhos(w):
    for ch in w.winfo_children():
        yield ch
        yield from filhos(ch)
def topos(): return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
def assentar(seg=0.5):
    t = time.time()
    while time.time() - t < seg:
        root.update(); time.sleep(0.02)
def botoes(d, inicio):
    return [w for w in filhos(d) if w.winfo_class() == "TButton" and str(w.cget("text")).startswith(inicio) and w.winfo_ismapped()]
def adicionaveis(d):
    return [b for b in botoes(d, "＋ ") if "grupo" not in str(b.cget("text")).lower() and "perfil" not in str(b.cget("text")).lower()]

SW, SH = root.winfo_screenwidth(), root.winfo_screenheight()
TOL = 3

def confere_limites(d, rotulo, tag):
    """Os invariantes que não podem quebrar em NENHUM passo."""
    try:
        d.update_idletasks()
        d.winfo_x()
    except tk.TclError:
        ok(False, f"{rotulo} {tag}: o diálogo SUMIU sozinho (fechou/bloqueou no meio do teste)")
        print("FALHAS:", [i for i, x in enumerate(f) if not x]); sys.exit(1)
    x, y, w, h = d.winfo_x(), d.winfo_y(), d.winfo_width(), d.winfo_height()
    rw, rh = root.winfo_width(), root.winfo_height()
    ok(x >= -TOL and y >= -TOL, f"{rotulo} {tag}: começa dentro da tela (x={x}, y={y})")
    ok(x + w <= SW + TOL and y + h <= SH + TOL, f"{rotulo} {tag}: termina dentro da tela ({x+w}x{y+h} de {SW}x{SH})")
    # janela principal pequena: o piso mínimo do diálogo é a única exceção aceita (sobra rolagem)
    teto = max(c._px(380), rh - c._px(40)) if rh > c._px(300) else None
    if teto is not None:
        ok(h <= teto + TOL, f"{rotulo} {tag}: altura {h} <= teto da janela principal {teto}")
    teto_l = max(c._px(560), rw - c._px(32)) if rw > c._px(300) else None
    if teto_l is not None:
        ok(w <= max(teto_l, c._px(780)) + TOL, f"{rotulo} {tag}: largura {w} dentro do teto")
    for nome in ("Salvar item", "Cancelar"):
        bs = botoes(d, nome)
        if not bs:
            ok(False, f"{rotulo} {tag}: botão '{nome}' visível")
            continue
        b = bs[0]
        bx, by = b.winfo_rootx(), b.winfo_rooty()
        bw, bh = b.winfo_width(), b.winfo_height()
        dentro_d = bx >= d.winfo_rootx() - TOL and by >= d.winfo_rooty() - TOL \
            and bx + bw <= d.winfo_rootx() + w + TOL and by + bh <= d.winfo_rooty() + h + TOL
        dentro_t = by + bh <= SH + TOL and bx + bw <= SW + TOL and bx >= -TOL and by >= -TOL
        ok(dentro_d and dentro_t, f"{rotulo} {tag}: '{nome}' inteiro dentro do diálogo e da tela")
    ok(not erros_tk, f"{rotulo} {tag}: nenhuma exceção no Tk" + (f" ({erros_tk[:1]})" if erros_tk else ""))
    erros_tk.clear()

def abrir(reg):
    for w in topos():
        try: w.destroy()
        except tk.TclError: pass
    root.update()
    root.after(50, lambda: app.dialogo_registro(reg))
    t0 = time.time()
    while not topos() and time.time() - t0 < 10: root.update(); time.sleep(0.02)
    d = topos()[-1]; assentar()
    return d

def ciclo(d, rotulo, voltas):
    h0, w0 = d.winfo_height(), d.winfo_width()
    confere_limites(d, rotulo, "ao abrir")
    for n in range(1, voltas + 1):
        # ADICIONAR: todos os extras, em ordem embaralhada
        for _ in range(8):
            bs = adicionaveis(d)
            if not bs: break
            random.choice(bs).invoke(); assentar(0.2)
            confere_limites(d, rotulo, f"volta {n} adicionando")
        assentar(0.4)
        # REMOVER: um a um (às vezes só metade) e conferir a cada clique
        parar_na_metade = (n % 2 == 0)
        total = len(botoes(d, "✕ Remover"))
        for _ in range(12):
            rem = botoes(d, "✕ Remover")
            if not rem or (parar_na_metade and len(rem) <= total // 2): break
            random.choice(rem).invoke(); assentar(0.2)
            confere_limites(d, rotulo, f"volta {n} removendo")
        # ADICIONAR DE NOVO logo depois de remover (o caso do defeito)
        bs = adicionaveis(d)
        if bs:
            random.choice(bs).invoke(); assentar(0.3)
            confere_limites(d, rotulo, f"volta {n} adicionando de novo")
    # limpa tudo: tem que voltar ao tamanho original
    for _ in range(14):
        rem = botoes(d, "✕ Remover")
        if not rem: break
        rem[0].invoke(); assentar(0.2)
    assentar(0.8)
    confere_limites(d, rotulo, "depois de remover tudo")
    ok(abs(d.winfo_height() - h0) <= 4, f"{rotulo}: voltou à altura original ({h0} -> {d.winfo_height()})")
    ok(abs(d.winfo_width() - w0) <= 4, f"{rotulo}: voltou à largura original ({w0} -> {d.winfo_width()})")

# janelas principais de vários tamanhos (grande, média, pequena, estreita e baixa), em posições diferentes
tamanhos = [(min(1500, SW - 40), min(900, SH - 80), 10, 10),
            (1200, 760, 80, 40), (1040, 660, 0, 0), (1040, 660, max(0, SW - 1060), max(0, SH - 740)),
            (900, 600, 40, 60)]
for larg, alt, px_, py_ in tamanhos:
    larg, alt = min(larg, SW), min(alt, SH)
    root.geometry(f"{larg}x{alt}+{px_}+{py_}"); assentar(0.6)
    rot = f"[principal {root.winfo_width()}x{root.winfo_height()}+{px_}+{py_}]"
    d = abrir(None)
    ciclo(d, rot + " novo", 3)
    d.destroy(); root.update()
    # edição de um item existente (mesmos invariantes)
    if not app.cofre.registros:
        app.cofre.registros.append(c.novo_item(servico="Teste janela", usuario="u", senha="s"))
    d = abrir(app.cofre.registros[0])
    ciclo(d, rot + " editar", 2)
    d.destroy(); root.update()

app.cofre.fechar(); root.destroy()
print("FALHAS:", [i for i, x in enumerate(f) if not x])
sys.exit(1 if not all(f) else 0)
