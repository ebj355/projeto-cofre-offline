"""Interface: dados bancários (número da conta / agência) no formulário de item.
Verifica que os campos aparecem ao marcar as caixas, salvam e sobrevivem a fechar/reabrir o cofre (cifrados),
e que a camada extra de proteção (pedir a senha mestra de novo) vale para itens bancários mesmo com a
'Proteção extra' geral DESLIGADA -- mas não se aplica a um item comum. Roda no Linux com xvfb-run."""
import os, sys, tempfile
_RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, _RAIZ)
import os as _bg; _bg.environ.setdefault("COFRE_GUI_TESTS_BACKGROUND", "1")  # teste de tela em segundo plano (nao rouba foco)
import tkinter as tk, cofre_senhas as c
from tkinter import messagebox
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))

W = tempfile.mkdtemp(prefix="cofre_gui_"); P = os.path.join(W, "b.dat")
SENHA = "cavalo azul come pizza na chuva"
c.Cofre.criar(P, SENHA, 5, c.MODO_OU, "alto")
messagebox.showinfo = lambda *a, **k: None
messagebox.showerror = lambda *a, **k: erros.append(a)
messagebox.askyesno = lambda *a, **k: False
tk.Misc.wait_window = lambda self, window=None: None
erros = []
root = tk.Tk(); root.geometry("1366x768+0+0"); app = c.App(root, P)
app.cofre = c.Cofre.abrir(P, senha=SENHA); app.tela_principal(); root.update()

def todos(w):
    for ch in w.winfo_children():
        yield ch; yield from todos(ch)
def achar(d, txt, cls="TButton"):
    return next((w for w in todos(d) if w.winfo_class() == cls and str(w.cget("text")).startswith(txt)), None)
def topos():
    return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
def novo():
    app.dialogo_registro(None); root.update(); root.update()
    return next(w for w in topos() if w.title() == "Novo item")

# 1) campos aparecem ao marcar as caixas e são do tipo CAMPOS/CAMPOS_SECRETOS esperado
ok("numero_conta" in c.CAMPOS and "agencia" in c.CAMPOS, "numero_conta/agencia estão em CAMPOS")
ok("numero_conta" in c.CAMPOS_SECRETOS and "agencia" in c.CAMPOS_SECRETOS, "numero_conta/agencia são CAMPOS_SECRETOS")

d = novo()
# agência e conta são UM item só ("＋ Dados bancários"), com os dois campos lado a lado (pedido de 10/12)
ok(achar(d, "＋ Nº da conta") is None and achar(d, "＋ Agência") is None, "não há mais dois botões separados")
chip = achar(d, "＋ Dados bancários")
ok(chip is not None, "credencial 'Dados bancários' está disponível para adicionar (um botão só)")
if chip is not None:
    chip.invoke()
    root.update()
v = " | ".join(str(w.cget("text")) for w in todos(d) if w.winfo_class() == "TLabel" and w.winfo_ismapped())
ok("DADOS BANCÁRIOS" in v and "Número da conta" in v and "Agência" in v,
   "um bloco 'Dados bancários' com Agência e Número da conta")

topo_ents = [w for w in todos(d) if w.winfo_class() == "TEntry" and w.winfo_ismapped()]
topo_ents[0].insert(0, "Banco Azul")     # servico
topo_ents[1].insert(0, "123.456-7")      # login
# cada campo secreto e um bloco: bloco > cabecalho(rotulo) e bloco > linha(campo). Acha o campo de cada rotulo
# subindo do rotulo ate o bloco e pegando o primeiro TEntry (o rotulo "SENHA" aparece 2x: titulo do cartao e do bloco).
def campo_por_rotulo(rot):
    for lbl in [w for w in todos(d) if w.winfo_class() == "TLabel" and str(w.cget("text")) == rot]:
        ents_p = [w for w in todos(lbl.master) if w.winfo_class() == "TEntry"]
        if len(ents_p) == 1:                 # Agência / Número da conta: rótulo e campo na mesma "parte"
            return ents_p[0]
    melhor = None
    for lbl in [w for w in todos(d) if w.winfo_class() == "TLabel" and str(w.cget("text")) == rot]:
        bloco = lbl.master.master
        ents_b = [w for w in todos(bloco) if w.winfo_class() == "TEntry"]
        if ents_b and (melhor is None or len(ents_b) < len(melhor)):
            melhor = ents_b          # o bloco do proprio campo tem UM so TEntry; o titulo do cartao engloba varios
    if melhor is None:
        raise AssertionError(f"campo do rotulo {rot!r} nao encontrado")
    return melhor[0]
e_senha = campo_por_rotulo("SENHA")
e_conta = campo_por_rotulo("Número da conta")
e_agencia = campo_por_rotulo("Agência")
ok(e_conta is not e_agencia and abs(e_conta.winfo_rooty() - e_agencia.winfo_rooty()) < 4,
   "Agência e Número da conta ficam na MESMA linha")
e_senha.insert(0, "s3nhaDoBanco!123")
e_conta.insert(0, "00012345-6")
e_agencia.insert(0, "0921")
achar(d, "Salvar").invoke(); root.update()
ok(not erros, "sem erro ao salvar item bancário")
regs = app.cofre.registros
item = next((r for r in regs if r.get("servico") == "Banco Azul"), None)
ok(item is not None, "item bancário foi criado")
ok(item is not None and item.get("numero_conta") == "00012345-6" and item.get("agencia") == "0921",
   "número da conta e agência salvos corretamente")

# 2) persistência: fecha e reabre o cofre do arquivo (passa pela criptografia inteira)
app.cofre.fechar()
v2 = c.Cofre.abrir(P, senha=SENHA)
item2 = next((r for r in v2.registros if r.get("servico") == "Banco Azul"), None)
ok(item2 is not None and item2.get("numero_conta") == "00012345-6" and item2.get("agencia") == "0921"
   and item2.get("senha") == "s3nhaDoBanco!123",
   "dados bancários sobrevivem a fechar/reabrir o cofre (cifrados corretamente)")
app.cofre = v2

# 3) camada extra: proteção global DESLIGADA, mas item bancário sempre pede a senha mestra de novo
ok(app._protecao_global() is False, "proteção extra geral está desligada (padrão)")
ok(app._item_tem_dados_bancarios(item2) is True, "_item_tem_dados_bancarios detecta o item bancário")
antes = len(topos())
liberado = app._liberar_protegido(item2)   # não digita senha (wait_window mockado) -> deve negar
depois_topos = topos()
ok(liberado is False, "item bancário NÃO libera sem confirmar a senha mestra (mesmo com proteção geral desligada)")
ok(len(depois_topos) > antes, "abriu o diálogo pedindo a senha mestra de novo")
for w in depois_topos:
    if w not in (d,):
        try: w.destroy()
        except Exception: pass
root.update()

# item comum (sem dados bancários): não deve pedir nada, já que a proteção geral está desligada
comum = c.novo_item(servico="Email", login="x", senha="y")
app.cofre.registros.append(comum)
ok(app._item_tem_dados_bancarios(comum) is False, "_item_tem_dados_bancarios é falso para item comum")
liberado2 = app._liberar_protegido(comum)
ok(liberado2 is True, "item comum libera direto, sem pedir senha (proteção geral desligada)")

print("PASSOU" if all(f) else "FALHOU", sum(f), "/", len(f))
root.destroy()
sys.exit(0 if all(f) else 1)
