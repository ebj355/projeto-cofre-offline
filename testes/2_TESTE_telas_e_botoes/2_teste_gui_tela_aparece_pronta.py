"""TELA APARECE PRONTA: no momento em que a tela nova substitui a antiga (desbloquear -> tela principal, bloquear ->
desbloqueio), ela já tem de estar no TAMANHO e na POSIÇÃO finais de todos os controles. Antes a tela principal se
desenhava por partes na frente do usuário (no Windows ~8 quadros: cabeçalho, pessoas, seções, grupos, contas,
detalhe, rodapé). O teste fotografa a geometria de todos os controles NA TROCA e de novo 1,5 s depois: tem de ser a
mesma (nenhum controle novo, nenhum mudou de lugar ou de tamanho). Com 60 contas, 6 pessoas e 8 grupos.
Linux (xvfb-run) e Windows."""
import os, sys, time, tempfile
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, _RAIZ); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "6_TESTE_ferramentas_dos_testes"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import _resultado; _resultado.registrar(__file__)
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela em segundo plano (nao rouba foco)
import tkinter as tk, cofre_senhas as c
from tkinter import messagebox
messagebox.showinfo = lambda *a, **k: None; messagebox.askyesno = lambda *a, **k: False
c.NIVEIS["alto"] = (1, 8192)
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome, flush=True); f.append(bool(cond))

W = tempfile.mkdtemp(prefix="cofre_pronta_"); P = os.path.join(W, "p.dat"); S = "cavalo azul come pizza na chuva"
v = c.Cofre.criar(P, S, 5, c.MODO_OU, "alto")
grupos = ["Bancos", "Redes sociais", "Trabalho", "Email", "Compras", "Streaming", "Jogos", "Governo"]
pessoas = ["", "Ana", "Bruno", "Carla", "Daniel", "Eva"]
for i in range(60):
    v.registros.append(c.novo_item(servico=f"Conta {i:02d}", login=f"u{i}@x.com", senha=f"Senha-{i}-Forte!xx",
                                   grupo=grupos[i % 8], pessoa=pessoas[i % 6]))
v.salvar(); v.fechar()
root = tk.Tk(); root.geometry("1280x800+0+0"); app = c.App(root, P)
app._app_sem_foco = lambda: False
for _ in range(20):
    root.update()


def geometria():
    """(classe, x, y, largura, altura) de todo controle visível da tela atual, relativo à janela."""
    pilha, sig = [app.frame], []
    rx, ry = root.winfo_rootx(), root.winfo_rooty()
    while pilha:
        w = pilha.pop()
        try:
            if w.winfo_ismapped():
                sig.append((w.winfo_class(), w.winfo_rootx() - rx, w.winfo_rooty() - ry, w.winfo_width(), w.winfo_height()))
                pilha.extend(w.winfo_children())
        except tk.TclError:
            pass
    return sorted(sig)


na_troca = {}
_publicar = c.App._publicar_tela
def publicar_espiao(self, *a, **k):
    pend = self._tela_pendente
    _publicar(self, *a, **k)
    if pend is not None and self._tela_pendente is None:     # a troca aconteceu de fato agora
        na_troca["sig"] = geometria()                    # o PRIMEIRO quadro que o usuário vê da tela nova
c.App._publicar_tela = publicar_espiao


def conferir(nome):
    sig0 = na_troca.get("sig")
    fim = time.time() + 1.5
    while time.time() < fim:
        root.update(); time.sleep(0.02)
    sig1 = geometria()
    novos = len(set(sig1) - set(sig0 or []))
    ok(sig0 is not None and novos == 0,
       f"{nome}: a tela aparece pronta (controles que surgiram/mudaram depois da troca: {novos} de {len(sig1)})")


app.cofre = c.Cofre.abrir(P, senha=S); na_troca.clear(); app.tela_principal()
conferir("desbloquear -> tela principal com 60 contas")
na_troca.clear(); app.bloquear()
conferir("bloquear -> tela de desbloqueio")
app.cofre = c.Cofre.abrir(P, senha=S); na_troca.clear(); app.tela_principal()
conferir("desbloquear de novo")
try:
    root.destroy()
except tk.TclError:
    pass
print("\nTODOS OK" if all(f) else "\nHOUVE FALHAS")
sys.exit(0 if all(f) else 1)
