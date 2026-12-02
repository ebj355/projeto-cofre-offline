"""Interface (Tk): gerador com rodapé fixo e detalhes escondidos, 'Usar em um novo item', caixas de extras no Novo item,
grupos DENTRO de cada perfil, painel de proteção recolhido, convite do guia na 1ª entrada e troca de tela sem apagar a
janela. Roda no Windows ou no Linux (xvfb-run -a)."""
import os, sys, tempfile
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import tkinter as tk
from tkinter import messagebox
import cofre_senhas as c
f = []
def ok(cond, nome):
    """Registra uma verificação."""
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))
messagebox.showinfo = messagebox.showwarning = messagebox.showerror = lambda *a, **k: None
perguntas = []
messagebox.askyesno = lambda *a, **k: (perguntas.append(a), False)[1]
tk.Misc.wait_window = lambda self, window=None: None

def todos(w):
    """Todos os widgets filhos, recursivamente."""
    for x in w.winfo_children():
        yield x; yield from todos(x)
def tops(root): return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)]
def fecha(root):
    for w in tops(root): w.destroy()
    root.update()
def botao(d, trecho, classe="TButton"):
    for w in todos(d):
        if w.winfo_class() == classe and trecho in str(w.cget("text")) and w.winfo_ismapped(): return w
def textos(d): return [str(w.cget("text")) for w in todos(d) if w.winfo_class() in ("TLabel", "Label") and w.winfo_ismapped()]

W = tempfile.mkdtemp(prefix="ui_"); P = os.path.join(W, "t.dat"); SENHA = "cavalo azul come pizza na chuva"
v = c.Cofre.criar(P, SENHA, 5, c.MODO_OU, "alto")
v.registros.append(c.novo_item(servico="Banco Azul", login="a", senha="Xk9$mQ2!vL7@pR4#", grupo="Banco"))
v.registros.append(c.novo_item(servico="Conta do Pai", login="p", senha="Yz8#nB3@wM6$tQ1!", grupo="Banco", pessoa="Pai"))
v.salvar(); v.fechar()
root = tk.Tk(); root.geometry("1100x700+0+0")
app = c.App(root, P); root.update()
app.cofre = c.Cofre.abrir(P, senha=SENHA); app.tela_principal(); root.update()

# ---- troca de tela: a janela nunca fica transparente e a tela antiga some
alfas = []
orig = root.attributes
root.attributes = lambda *a, **k: (alfas.append(a), orig(*a, **k))[1]
app.tela_principal(); root.update()
ok(not any(a and a[0] == "-alpha" for a in alfas), "trocar de tela não pisca (nada de transparência na janela inteira)")
ok(len([w for w in root.winfo_children() if w.winfo_class() in ("TFrame", "Canvas")]) == 1, "só uma tela existe depois da troca (a antiga foi apagada)")
ok(app.frame.winfo_ismapped(), "a tela nova está visível")
root.attributes = orig

# ---- gerador avulso
app.dialogo_gerador(); root.update(); root.update()
d = tops(root)[-1]
ok(botao(d, "Usar em um novo item") is not None, "gerador avulso oferece 'Usar em um novo item'")
# senha gerada OCULTA por padrão; só o olho mostra
caixa_g = [w for w in todos(d) if w.winfo_class() == "Text"][0]
ver_g = lambda: caixa_g.get("1.0", "end").strip()
ok(set(ver_g()) == {"•"} and len(ver_g()) >= 8, "senha gerada NÃO aparece sozinha: só bolinhas")
olho = [w for w in todos(d) if w.winfo_class() == "TButton" and str(w.cget("text")) == "👁"][0]
olho.invoke(); root.update()
ok("•" not in ver_g() and len(ver_g()) >= 8, "clicar no olho mostra a senha")
olho.invoke(); root.update()
ok(set(ver_g()) == {"•"}, "clicar de novo no olho esconde")
botao(d, "Atualizar senha").invoke(); root.update()
ok(set(ver_g()) == {"•"}, "gerar outra senha mantém oculta")
for t in ("Copiar", "Atualizar senha"):
    b = botao(d, t); ok(b is not None and b.winfo_rooty() + b.winfo_height() <= d.winfo_rooty() + d.winfo_height() + 2, f"botão '{t}' está dentro da janela (rodapé fixo)")
ok(not any("Composição" in t or "TEMPO PARA" in t.upper() for t in textos(d)), "textos de análise escondidos até o clique")
ok(not any("bits" in t for t in textos(d)), "'bits' (técnico) não fica à vista")
b = botao(d, "Ver detalhes da senha"); b.invoke(); root.update()
ok(any("Composição" in t for t in textos(d)), "'Ver detalhes' mostra a composição")
botao(d, "Esconder detalhes").invoke(); root.update()
ok(not any("Composição" in t for t in textos(d)), "'Esconder detalhes' esconde de novo")
ok(botao(d, "Testar uma senha") is not None and not any("Verificado só" in t for t in textos(d)), "teste de senha escondido atrás de botão")
for w in todos(d):
    if w.winfo_class() == "TCheckbutton":
        w.invoke(); root.update()
senha_gerada = None
botao(d, "Usar em um novo item").invoke(); root.update(); root.update()
root.after(100); root.update()
for _ in range(10): root.update()
nd = tops(root)[-1]
ok(nd.title() == "Novo item", "abre 'Novo item'")
cand = [w for w in todos(nd) if w.winfo_class() in ("TEntry", "Entry") and len(w.get()) >= 8]
ok(len(cand) == 1, "a senha gerada já vem preenchida no Novo item")

# ---- Novo item: credenciais sob demanda e grupo
def adicionar_credencial(d_, nome):
    """Um clique no chip '＋ ...' da faixa 'Adicionar ao item' (o seletor com '+ Adicionar' nao existe mais)."""
    chip = {"PIN numérico": "PIN"}.get(nome, nome)
    bt = next((w for w in todos(d_) if w.winfo_class() == "TButton"
               and str(w.cget("text")) == "＋ " + chip and w.winfo_ismapped()), None)
    if bt is None:
        return False
    bt.invoke()
    d_.update()
    return True

vis = lambda: [t.upper() for t in textos(nd)]
ok(not any(t in ("PIN", "PIN NUMÉRICO", "SENHA EXTRA", "CÓDIGOS DE RECUPERAÇÃO") for t in vis()), "PIN, senha extra e códigos de recuperação escondidos por padrão")
ok(adicionar_credencial(nd, "Senha extra") and "SENHA EXTRA" in vis(),
   "adicionar 'Senha extra' mostra o campo")
ok(adicionar_credencial(nd, "PIN numérico") and "PIN NUMÉRICO" in vis(), "adicionar 'PIN' mostra o campo")
ok(adicionar_credencial(nd, "Códigos de recuperação") and "CÓDIGOS DE RECUPERAÇÃO" in vis(),
   "adicionar códigos de recuperação mostra a caixa")
ok(all(w.cget("show") == "•" for w in todos(nd) if w.winfo_class() == "TEntry" and str(w.cget("show"))) and
   any(w.winfo_class() == "TEntry" and str(w.cget("show")) == "•" for w in todos(nd)),
   "adicionar credenciais NÃO revela nenhuma senha (continuam em bolinhas)")
pin_label = next(w for w in todos(nd) if w.winfo_class() == "TLabel" and str(w.cget("text")) == "PIN NUMÉRICO")
next(w for w in pin_label.master.winfo_children() if w.winfo_class() == "TButton").invoke()
root.update()
ok("PIN NUMÉRICO" not in vis(), "remover uma credencial oculta seu campo")
cg = [w for w in todos(nd) if w.winfo_class() == "TCombobox" and w.winfo_ismapped()]
ok(len(cg) >= 1 and "＋ Criar novo grupo…" in list(cg[0].cget("values")), "grupo visível, com a opção '＋ Criar novo grupo…'")
cg[0].set("＋ Criar novo grupo…"); cg[0].event_generate("<<ComboboxSelected>>"); root.update()
ok(cg[0].get() == "", "criar novo grupo limpa o campo para o usuário escrever o nome que quiser")
ok(not any(w.winfo_class() == "TButton" and str(w.cget("text")) in ("Ativa", "Desativada", "Status: Ativa", "Status: Desativada") and w.winfo_ismapped()
           for w in todos(nd)), "item NOVO nasce Ativa, sem botão de estado (só a edição permite desativar)")
servico = next(w for w in todos(nd) if w.winfo_class() == "TEntry" and w.winfo_ismapped())
servico.insert(0, "Item desativado de teste")
next(w for w in todos(nd) if w.winfo_class() == "TButton" and str(w.cget("text")) == "Salvar item").invoke()
root.update()
salvo = next((r for r in app.cofre.registros if r.get("servico") == "Item desativado de teste"), None)
ok(salvo is not None and salvo.get("ativo") is not False, "item novo é gravado como Ativa")
# editar: aqui o botão de estado existe (Ativa <-> Desativada)
app.dialogo_registro(salvo); root.update(); root.update()
ed = tops(root)[-1]
status_bt = next((w for w in todos(ed) if w.winfo_class() == "TButton" and str(w.cget("text")) == "Status: Ativa" and w.winfo_ismapped()), None)
ok(status_bt is not None, "na edição aparece o botão de estado 'Ativa'")
if status_bt is not None:
    status_bt.invoke(); root.update()
ok(status_bt is not None and str(status_bt.cget("text")) == "Status: Desativada", "estado Ativa/Desativada pode ser alternado")
next(w for w in todos(ed) if w.winfo_class() == "TButton" and str(w.cget("text")) == "Salvar item").invoke()
root.update()
salvo = next((r for r in app.cofre.registros if r.get("servico") == "Item desativado de teste"), None)
ok(salvo is not None and salvo.get("ativo") is False, "estado desativado é persistido ao salvar")
if salvo is not None:
    app.tree.selection_set(salvo["id"]); app._montar_detalhe(); root.update()
ok(any("Desativada" in t for t in textos(app.detalhe)), "estado desativado fica visível nos detalhes do item")
legado = dict(salvo or {}); legado.pop("ativo", None)
ok(c._item_ativo(legado), "itens antigos sem estado salvo continuam ativos")
fecha(root)

# ---- grupos DENTRO do perfil
app._pedir_nome = lambda *a, **k: "Google"
app.filtro_pessoa.set("Pai"); ok(app._novo_grupo(), "cria grupo dentro do perfil 'Pai'")
ok("Google" in app._grupos("Pai") and "Google" not in app._grupos(""), "o grupo é do perfil 'Pai' e não aparece em 'Eu'")
app.filtro_pessoa.set(""); ok(app._novo_grupo(), "o mesmo nome pode existir em outro perfil")
ok("Google" in app._grupos("") and "Google" in app._grupos("Pai"), "cada perfil tem o seu 'Google'")
app._pedir_nome = lambda *a, **k: "Google"
ok(app._novo_grupo() is False, "repetir o nome dentro do MESMO perfil é recusado")
app.cofre.meta["grupos_extra"] = ["Velho"]
ok("Velho" in app._grupos("") and "Velho" not in app._grupos("Pai"), "grupo de cofre antigo passa a ser do titular (Eu)")
app.filtro_pessoa.set("Pai"); app.atualizar_lista(); root.update()
sec = [str(w.cget("text")) for w in todos(app.lateral) if w.winfo_class() == "Label"]
ok(any(t.upper() == "GRUPOS DE PAI" for t in sec), "barra lateral mostra 'Grupos de Pai'")
ok(not any("Velho" == t for t in sec), "grupos de outro perfil não aparecem no perfil 'Pai'")

# ---- painel de proteção recolhido
app.filtro_pessoa.set("*"); app.atualizar_lista(); root.update()
caixa = list(app._painel_seg.winfo_children())[0]
n_linhas = len([w for w in caixa.winfo_children()])
ok(n_linhas == 2, "painel de proteção recolhido: escudo + barra do nível")
rot_n = [str(w.cget("text")) for w in todos(caixa) if w.winfo_class() == "Label"]
ok(any(t.startswith("Proteção: ") for t in rot_n), "mostra o nível de proteção (ranking)")
ok(not any("Ativar" == t for t in rot_n), "recolhido: sem a lista de itens")
alt_lateral = app.lateral.winfo_height()
for w in list(todos(caixa)):
    if w.winfo_class() == "Label" and str(w.cget("text")) in ("Cofre protegido", "Proteção parcial"):
        w.event_generate("<Button-1>"); break
root.update()
# os detalhes abrem numa JANELA própria (antes: quadro colado à barra, que espremia pessoas e grupos)
pop = getattr(app, "_seg_popover", None)
rot_n = [str(w.cget("text")) for w in todos(pop) if w.winfo_class() == "Label"] if pop is not None else []
ok("Ativar" in rot_n and any("FIDO" in t for t in rot_n), "aberto: lista o que aumenta a proteção, com 'Ativar' no que falta")
ok(pop is not None and pop.winfo_class() == "Toplevel" and pop.winfo_ismapped()
   and app.lateral.winfo_height() == alt_lateral,
   "aberto: é uma janela própria; a barra lateral (pessoas e grupos) não muda de tamanho")
if pop is not None:
    sw, sh = pop.winfo_screenwidth(), pop.winfo_screenheight()
    ok(pop.winfo_rootx() >= 0 and pop.winfo_rooty() >= 0 and pop.winfo_rootx() + pop.winfo_width() <= sw
       and pop.winfo_rooty() + pop.winfo_height() <= sh, "a janela de proteção cabe inteira na tela")
    ok(any(str(w.cget("text")) == "Fechar" for w in todos(pop) if w.winfo_class() == "Label"),
       "a janela de proteção tem o botão Fechar")
    ok(bool(pop.bind("<Escape>")), "Esc está ligado à janela de proteção")
    pop._ao_fechar(); root.update()                   # a tecla em si exige foco de teclado (o teste roda sem foco)
    ok(getattr(app, "_seg_popover", None) is None and not getattr(app, "_seg_aberto", True), "fechar a janela recolhe o painel")
    app._seg_aberto = False
    for w in todos(app._painel_seg):
        if w.winfo_class() == "Label" and str(w.cget("text")) in ("Cofre protegido", "Proteção parcial"):
            w.event_generate("<Button-1>"); break
    root.update()
app._seg_aberto = False; app._atualizar_indicadores(); root.update()
for w in todos(app._painel_seg):
    if w.winfo_class() == "Label" and w.cget("text") in ("Cofre protegido", "Proteção parcial"):
        w.event_generate("<Button-1>"); break
root.update()
ok(getattr(app, "_seg_popover", None) is not None, "clicar no escudo mostra o resto das informações")
app._seg_aberto = False; app._atualizar_indicadores(); root.update()
ok(getattr(app, "_seg_popover", None) is None, "clicar de novo fecha o quadro de detalhes")
# a janela de proteção não sobrevive a trocar de tela nem a bloquear o cofre (não pode ficar aberta sobre a tela de senha)
app._seg_aberto = True; app._atualizar_indicadores(); root.update()
ok(getattr(app, "_seg_popover", None) is not None, "janela de proteção aberta de novo")
pop = app._seg_popover
alvo = next((w for w in todos(pop) if w.winfo_class() == "Label" and str(w.cget("text")) == "Ver tudo e ativar"), None)


def _fecha_modais():
    for w in root.winfo_children():
        if w.winfo_class() == "Toplevel":
            w.destroy()
root.after(500, _fecha_modais)                       # o diálogo que 'Ativar' abre é modal: fecha sozinho
if alvo is not None:
    alvo.event_generate("<Button-1>")
root.update()
ok(alvo is not None and getattr(app, "_seg_popover", None) is None and not app._seg_aberto,
   "'Ver tudo e ativar' fecha a janela de proteção e abre o lugar certo")
_fecha_modais(); root.update()
ok(not any("AES-256" in t for t in textos(app.root)), "informações técnicas (cifras) fora da tela principal")

# ---- guia na primeira entrada
app.cofre.meta.pop("tour_visto", None); perguntas.clear()
app._oferecer_passeio(); root.update()
ok(len(perguntas) == 1 and app.cofre.meta.get("tour_visto"), "guia é oferecido na primeira entrada (e marcado como visto)")
perguntas.clear(); app._oferecer_passeio(); ok(not perguntas, "não é oferecido de novo")
app.cofre.meta.pop("tour_visto", None)
t = tk.Toplevel(root); t.update()
app._oferecer_passeio(); ok(not perguntas, "com outra janela aberta, espera (não aparece por cima)")
t.destroy()
root.destroy()
print("FALHAS:", f.count(False)); sys.exit(1 if False in f else 0)
