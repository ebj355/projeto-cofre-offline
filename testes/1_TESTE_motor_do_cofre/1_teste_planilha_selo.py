"""Planilha modelo SELADA (selo v2, PLANO_BLINDAGEM_PLANILHA.md): segredo dentro do cofre cifrado, MAC canônico por
modelo, esqueleto com TODAS as abas, registro de modelos (30 dias, uso único), Invalidar, selo v1 recusado, P1 a P4
do ANALISE_RED_BLUE.md. A leitura estrita roda no processo separado."""
import os, sys, tempfile
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import openpyxl
import cofre_senhas as c
f = []
def ok(cond, nome):
    """Registra uma verificação."""
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))
W = tempfile.mkdtemp(prefix="selo_"); os.chdir(W)
SENHA = "cavalo azul come pizza na chuva"  # pragma: allowlist secret  (senha falsa do teste)
VA = c.Cofre.criar(os.path.join(W, "a.dat"), SENHA, 5, c.MODO_OU, "alto")
VB = c.Cofre.criar(os.path.join(W, "b.dat"), "outra senha bem diferente 12345", 5, c.MODO_OU, "alto")
SA, SB = None, None

def modelo(nome, cofre=None):
    """Baixa um modelo NOVO (selo v2, registrado no cofre) como a tela faz."""
    c.criar_modelo_planilha(nome, (cofre or VA).emitir_modelo_planilha())

modelo("m.xlsx")
wb = openpyxl.load_workbook("m.xlsx")
ok(wb.sheetnames == ["Leia-me", "Senhas", "Listas", "_selo_cofre"], "modelo selado tem Leia-me, Senhas, Listas e a aba de selo")
ok(wb["_selo_cofre"].sheet_state == "veryHidden", "aba de selo é MUITO oculta (não aparece nem em 'Reexibir')")
pw = wb["Senhas"]
ok(pw.protection.sheet is True, "aba 'Senhas' protegida")
ok(pw["A1"].protection.locked and pw["J1"].protection.locked, "cabeçalho (linha 1) travado, de A a J")
ok(not pw["A2"].protection.locked and not pw["J50"].protection.locked, "linhas de dados destravadas (A2 e J50)")
ok(pw.protection.sort is False and pw.protection.autoFilter is False, "ordenar/filtrar liberados mesmo com a planilha protegida")
ok(pw.protection.insertRows is False and pw.protection.deleteRows is False, "inserir/apagar linha liberados (Leia-me promete poder apagar as linhas EXEMPLO)")
ok(wb["Listas"].protection.sheet is False, "aba 'Listas' continua livre (sem proteção), para acrescentar grupo/perfil")
selo_txt = {str(r[0].value): str(r[1].value or "") for r in wb["_selo_cofre"].iter_rows()}
ok(selo_txt.get("versao") == "2" and "COFRE-SELO-V2" in selo_txt, "selo versão 2")
segredo_b64 = VA.meta["selo"]
ok(all(segredo_b64 not in v for v in selo_txt.values()), "o segredo do selo NÃO vai na planilha")
cab_a = open("a.dat", "rb").read()
import base64
ok(base64.b64decode(segredo_b64) not in cab_a, "o segredo do selo não aparece em claro no cofre.dat (fica cifrado)")

def estrito(nome, cofre=None, selo="padrao"):
    """Importa como a tela (estrito, processo separado). Devolve (registros, avisos, erro, info)."""
    info = {}
    s = (cofre or VA).dados_selo() if selo == "padrao" else selo
    try: r, a = c.ler_planilha(nome, selo=s, exigir_selo=True, info=info); return r, a, "", info
    except ValueError as e: return None, None, str(e), info

r, a, e, info = estrito("m.xlsx")
ok(r == [] and any("Selo de autenticidade confere" in x for x in a), "modelo intacto: selo CONFERE (linhas EXEMPLO ignoradas)")
ok(len(info.get("id_modelo", "")) == 32, "a leitura devolve o código do modelo (para o uso único)")
wb = openpyxl.load_workbook("m.xlsx"); ws = wb["Senhas"]
ws["A8"], ws["B8"], ws["C8"], ws["I8"], ws["J8"] = "Meu Banco", "joao", "S3nha!Forte#2026", "Banco", "Eu"
ws["A9"], ws["C9"], ws["I9"], ws["J9"] = "Google", "OutraS3nha#9", "Google", "Eu - Trabalho"
wb.save("preenchida.xlsx")
r, a, e, info = estrito("preenchida.xlsx")
ok(r and len(r) == 2 and {x["pessoa"] for x in r} == {"Eu", "Eu - Trabalho"} and sum("🛡 OK" in x for x in a) >= 2,
   "preencher linhas e salvar de novo: selo continua válido")

for nome, mexer, txt in (
        ("adult1.xlsx", lambda w: w["Senhas"].__setitem__("C1", "Senha (editada)"), "título de coluna alterado"),
        ("adult2.xlsx", lambda w: setattr(w["Listas"], "title", "Outra"), "aba renomeada"),
        ("adult3.xlsx", lambda w: w.create_sheet("Extra"), "aba nova"),
        ("oculta.xlsx", lambda w: (w.create_sheet("Senhas2").append(["Conta / App", "Login", "Senha"]),
                                   w["Senhas2"].append(["Banco Falso", "x", "y"]),
                                   setattr(w["Senhas2"], "sheet_state", "hidden")), "aba OCULTA com linhas (P2)"),
        ("muito_oculta.xlsx", lambda w: (w.create_sheet("Z").append(["a"]), setattr(w["Z"], "sheet_state", "veryHidden")),
         "aba MUITO oculta (P2)"),
        ("listas_oculta.xlsx", lambda w: setattr(w["Listas"], "sheet_state", "hidden"), "aba do modelo escondida"),
        ("forjado1.xlsx", lambda w: w["_selo_cofre"].__setitem__("B8", "0" * 64), "MAC trocado"),
        ("forjado2.xlsx", lambda w: w["_selo_cofre"].__setitem__("B6", "f" * 32), "id do modelo trocado"),
        ("forjado3.xlsx", lambda w: w["_selo_cofre"].__setitem__("B5", "2020-01-01T00:00:00Z"), "data do selo trocada"),
        ("forjado4.xlsx", lambda w: w["_selo_cofre"].__setitem__("A1", "outra-coisa"), "marca do selo trocada"),
        ("sem_selo.xlsx", lambda w: w.remove(w["_selo_cofre"]), "aba do selo removida")):
    wb = openpyxl.load_workbook("preenchida.xlsx"); mexer(wb); wb.save(nome)
    r, a, e, _ = estrito(nome)
    ok(r is None and e, f"{txt}: importação RECUSADA")

# P4: campos do MAC com fronteira deslocada (codificação canônica) -> recusado
wb = openpyxl.load_workbook("preenchida.xlsx"); se = wb["_selo_cofre"]
se["B4"] = se["B4"].value + "|"; wb.save("fronteira.xlsx")
r, a, e, _ = estrito("fronteira.xlsx"); ok(r is None, "P4: deslocar a fronteira entre campos do selo é recusado")

# P1: selo forjado só com a cópia do cofre.dat (campos do cabeçalho, sem a senha) não passa
import hashlib
with open("a.dat", "rb") as fh: h = c._ler_cabecalho(fh.read(c.LIMITE_COFRE + 1))
falso = bytes(h["sal_k"]) + bytes(h["nonce_k"]) + bytes(h["wrap_k"])
seg_falso = hashlib.sha256(falso).digest()
wb = openpyxl.load_workbook("preenchida.xlsx"); se = wb["_selo_cofre"]
campos = {str(x[0].value): str(x[1].value or "") for x in se.iter_rows()}
novo_mac = c.planilha_segura.mac(seg_falso, campos["id_cofre"], "modelo", campos["criado_utc"], campos["id_modelo"], campos["esqueleto"])
se["B8"] = novo_mac; wb.save("forjado_cabecalho.xlsx")
r, a, e, _ = estrito("forjado_cabecalho.xlsx"); ok(r is None and "SELO" in e, "P1: selo forjado com os campos do cabeçalho do cofre.dat é RECUSADO")

# outro cofre / sem dados
modelo("de_b.xlsx", VB)
r, a, e, _ = estrito("de_b.xlsx"); ok(r is None and "OUTRO cofre" in e, "selo de OUTRO cofre é RECUSADO")
r, a, e, _ = estrito("preenchida.xlsx", selo=None); ok(r is None and e, "sem como conferir o selo: RECUSADO")

# P3: uso único e validade
r, a, e, info = estrito("preenchida.xlsx")
VA.consumir_modelo(info["id_modelo"])
r, a, e, _ = estrito("preenchida.xlsx"); ok(r is None and "UMA importação" in e, "P3: modelo já importado não importa de novo (uso único)")
modelo("velho.xlsx")
reg = VA.registro_modelos(); reg[-1]["criado"] = "2020-01-01T00:00:00Z"; VA.meta["selo_ids"] = reg
r, a, e, _ = estrito("velho.xlsx"); ok(r is None and e, "P3: modelo com data diferente do registro é RECUSADO")
import datetime as _dt
campos_v, _ent = None, None
r_ok = c.planilha_segura.conferir
try:
    seg = VA.selo_segredo()
    abas = [(x, "visible") for x in c.ABAS_DO_MODELO] + [(c.ABA_SELO, "veryHidden")]
    antigo = _dt.datetime.now(_dt.UTC) - _dt.timedelta(days=31)
    campos_v, ent = c.planilha_segura.emitir(seg, c.CABECALHO_COMPLETO, abas, agora=antigo)
    campos_v["_marca"] = c.planilha_segura.MARCA_SELO
    r_ok(seg, campos_v, abas, c.CABECALHO_COMPLETO, [ent]); ok(False, "P3: modelo vencido (31 dias) recusado")
except c.planilha_segura.ErroSelo as ex:
    ok(ex.codigo == "vencido", "P3: modelo vencido (31 dias) recusado")
for i in range(25): VA.emitir_modelo_planilha()
ok(len(VA.registro_modelos()) == c.planilha_segura.MAX_MODELOS, "registro guarda no máximo 20 modelos")

# selo v1 (antigo) é recusado
wb = openpyxl.load_workbook("preenchida.xlsx"); wb["_selo_cofre"]["A1"] = "COFRE-SELO-V1"; wb.save("v1.xlsx")
r, a, e, _ = estrito("v1.xlsx"); ok(r is None and "versão antiga" in e, "selo v1 RECUSADO com mensagem de versão antiga")

# Invalidar modelos e destruir
modelo("antes_invalidar.xlsx")
r, a, e, _ = estrito("antes_invalidar.xlsx"); ok(r == [], "controle: modelo novo importa")
seg_antes = VA.meta["selo"]; VA.invalidar_modelos()
ok(VA.meta["selo"] != seg_antes and VA.registro_modelos() == [], "Invalidar troca o segredo e zera o registro")
r, a, e, _ = estrito("antes_invalidar.xlsx"); ok(r is None and e, "depois de Invalidar, modelo anterior é RECUSADO")
VA.salvar(); VA.fechar()
v2 = c.Cofre.abrir(os.path.join(W, "a.dat"), senha=SENHA)
ok(v2.meta["selo"] != seg_antes and len(v2.meta["selo"]) > 40, "o segredo sobrevive a fechar e reabrir o cofre")
sel_antes_troca = v2.meta["selo"].encode("ascii").decode("ascii")  # cópia (o fechar zera a original)
v2.trocar_senha(SENHA + " nova")
v2.fechar()
v3 = c.Cofre.abrir(os.path.join(W, "a.dat"), senha=SENHA + " nova")
ok(v3.meta["selo"] == sel_antes_troca, "o segredo sobrevive à troca de senha (modelos continuam valendo)")
v3.fechar()
open("x.csv", "w", encoding="utf-8").write("Conta,Login,Senha\nA,b,c\n")
r, a, e, _ = estrito("x.csv", cofre=VB); ok(r is None and "CSV" in e, "ESTRITO: CSV é RECUSADO sem ser lido")
c.destruir(os.path.join(W, "a.dat"))
print("      sobrou:", [f for f in os.listdir(W) if f.startswith("a.dat")])
ok(not any(os.path.exists(os.path.join(W, f)) for f in os.listdir(W) if f.startswith("a.dat") and not f.endswith(".lock")),
   "autodestruição: cofre e cópias sumiram (o segredo do selo ia DENTRO deles)")
VB.fechar()

# modelo SEM selo e modo comum (não estrito) continuam como antes
c.criar_modelo_planilha("sem.xlsx")
wb = openpyxl.load_workbook("sem.xlsx"); ok(wb.sheetnames == ["Leia-me", "Senhas", "Listas"], "modelo sem selo não cria a aba de selo")
wb["Senhas"]["A8"], wb["Senhas"]["C8"] = "X", "y"; wb.save("sem2.xlsx")
r, a = c.ler_planilha("sem2.xlsx"); ok(r and len(r) == 1 and not any("confere" in x for x in a), "não estrito sem selo: importa (sem dizer que foi verificado)")
ok(c.IMPORTAR_SOMENTE_COM_SELO is True, "a importação do cofre está configurada como ESTRITA por padrão")

# ---- BIOMETRIA REMOVIDA: nada de digital / Windows Hello no programa ----
for nome_removido in ("MARCA_BIO", "tipo_das_credenciais", "tipo_fido_cofre", "_dicas_fido", "_biometria_disponivel"):
    ok(not hasattr(c, nome_removido), f"removido do programa: {nome_removido}")
import inspect
for fn in (c._fido_registrar, c.fido_registrar, c.fido_cadastrar_e_testar):
    ok("biometria" not in inspect.signature(fn).parameters, f"{fn.__name__} não tem mais o parâmetro 'biometria'")
ok("tipo" not in inspect.signature(c.fido_obter).parameters, "fido_obter não escolhe mais 'tipo' de autenticador")
fonte_c = inspect.getsource(c)
ok("Windows Hello" not in fonte_c and "biometri" not in fonte_c.lower() and '"platform"' not in fonte_c,
   "o código-fonte não cita biometria, Windows Hello nem autenticador de plataforma")
print("FALHAS:", f.count(False)); sys.exit(1 if False in f else 0)
