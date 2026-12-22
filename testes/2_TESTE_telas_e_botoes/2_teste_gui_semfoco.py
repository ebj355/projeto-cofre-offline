"""Teste de interface: fora do programa por 20 s bloqueia e apaga as chaves; voltar antes disso não bloqueia."""
import os as _os, sys, tkinter as tk, tempfile, time
_RAIZ = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela em segundo plano (nao rouba foco)
sys.path.insert(0, _RAIZ); import cofre_senhas as c
from tkinter import messagebox
messagebox.showinfo=messagebox.showwarning=messagebox.showerror=lambda *a,**k:None; messagebox.askyesno=lambda *a,**k:True
d=tempfile.mkdtemp(); P=_os.path.join(d,"cofre.dat"); S="cavalo azul come pizza na chuva"
c.Cofre.criar(P,S,3,0,"alto").salvar()
root=tk.Tk(); app=c.App(root,P); app.cofre=c.Cofre.abrir(P,senha=S); app.tela_principal(); root.update()
fora=[True]; app._app_sem_foco=lambda: fora[0]
relogio=[time.time()]; monotono=[time.monotonic()]; real=time.time; real_monotonic=time.monotonic
c.time.time=lambda: relogio[0]
c.time.monotonic=lambda: monotono[0]
app._ultimo_tique=relogio[0]
falhas=[]
def verificar(condicao, mensagem):
    print(("OK" if condicao else "[FALHOU]"), mensagem)
    if not condicao: falhas.append(mensagem)
def passo(seg):
    relogio[0]+=seg; monotono[0]+=seg; app._ultimo_tique=relogio[0]-1     # relógio contínuo (não é "PC dormiu")
    app._vigiar_sistema(); root.update()
passo(1); passo(10)
verificar(app.cofre is not None,"10 s fora do programa: ainda aberto")
fora[0]=False; passo(2)
verificar(app._sem_foco_desde is None,"voltou ao programa: contagem zerada")
fora[0]=True; passo(1); passo(10); passo(5)
verificar(app.cofre is not None,"15 s no total após voltar: ainda aberto (a contagem recomeçou)")
passo(10)
verificar(app.cofre is None,">=20 s fora do programa: bloqueou e apagou as chaves")
c.time.time=real; c.time.monotonic=real_monotonic
app.sair()
print("FALHAS:", falhas)
sys.exit(1 if falhas else 0)
