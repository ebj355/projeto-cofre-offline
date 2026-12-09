"""Aparência discreta (opcional): ícones, preferência sem segredo e valores adulterados.

O que este teste confere (sem abrir janelas):
  1) os 15 ícones são gerados em todos os tamanhos (16 a 256), são quadrados, com transparência, e são diferentes
     entre si (nenhum é cópia de outro);
  2) a preferência só guarda números/nomes de aparência: depois de criar um cofre com iscas e salvar tema e
     aparência, nem as iscas nem a senha aparecem no arquivo de preferências;
  3) valor inválido ou adulterado (texto, negativo, grande demais, booleano, lista, JSON quebrado) volta para
     "Normal" (0) sem erro, e o tema continua sendo lido;
  4) salvar o tema não apaga a aparência e salvar a aparência não apaga o tema;
  5) o instalador não cria extensão dupla nem mexe em associação de arquivos do Windows.
Fica na pasta 1 (motor do cofre)."""
import hashlib
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, RAIZ)
TMP = tempfile.mkdtemp(prefix="cofre_aparencia_")
for _var in ("LOCALAPPDATA", "XDG_CONFIG_HOME", "APPDATA"):
    os.environ[_var] = os.path.join(TMP, "dados_" + _var.lower())
import cofre_senhas as c          # noqa: E402
import icones_marcas as im        # noqa: E402
N_APAR = 15                       # 12 de antes + documento, tabela e slides (estilo de pacote de escritório)

falhas = []


def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


print("=== Aparência discreta: ícones, preferência e valores adulterados ===")
# 1) ícones
ok(len(im.APARENCIAS_DISCRETAS) == N_APAR, "existem 15 aparências discretas")
ok(len({n for _k, n, _c in im.APARENCIAS_DISCRETAS}) == N_APAR and len({k for k, _n, _c in im.APARENCIAS_DISCRETAS}) == N_APAR,
   "nomes e chaves das aparências são únicos")
tamanhos_ok, assinaturas = True, {}
for chave, _nome, _cor in im.APARENCIAS_DISCRETAS:
    for t in im.TAMANHOS_ICONE_DISCRETO:
        img = im.icone_discreto(chave, t)
        if img.size != (t, t) or img.mode != "RGBA" or img.getpixel((0, 0))[3] >= 32:          # canto arredondado: transparente (a suavização deixa quase 0)
            tamanhos_ok = False
    assinaturas[chave] = hashlib.sha256(im.icone_discreto(chave, 64).tobytes()).hexdigest()
ok(tamanhos_ok, f"todos os ícones existem em {im.TAMANHOS_ICONE_DISCRETO}, quadrados e com canto transparente")
ok(len(set(assinaturas.values())) == N_APAR, "os 15 ícones são diferentes entre si")
ok(set(im.TAMANHOS_ICONE_DISCRETO) >= {16, 24, 32, 48, 64, 128, 256}, "tamanhos pedidos: 16, 24, 32, 48, 64, 128, 256")
try:
    im.icone_discreto("nao_existe", 32)
    ok(False, "aparência desconhecida é recusada")
except ValueError:
    ok(True, "aparência desconhecida é recusada")

# 2) preferência sem segredo
ISCAS = ["ISCA-PIN-9f3a71c2d4e5", "ISCA-SENHA-7b1e44aa0c93", "teste123", "senha mestra da isca 2026!"]
P = os.path.join(TMP, "cofre.dat")
v = c.Cofre.criar(P, ISCAS[3], 5, c.MODO_S, "alto")
v.registros.append(c.novo_item(servico="Isca", login=ISCAS[2], senha=ISCAS[1], pin=ISCAS[0]))
v.salvar()
c._salvar_preferencia_tema("Névoa")
c._salvar_aparencia_discreta(5)
v.fechar()
bruto = open(c._caminho_preferencias(), "rb").read()
ok(not any(i.encode() in bruto for i in ISCAS), "o arquivo de preferências não contém nenhuma isca nem a senha")
dados = json.loads(bruto.decode("utf-8"))
ok(set(dados) <= {"tema", "aparencia"}, f"a preferência só tem 'tema' e 'aparencia' ({sorted(dados)})")
ok(c._carregar_aparencia_discreta() == 5 and c._carregar_preferencia_tema() == "Névoa", "aparência e tema lidos de volta")

# 4) um não apaga o outro
c._salvar_preferencia_tema("Obsidiana")
ok(c._carregar_aparencia_discreta() == 5, "salvar o tema não apaga a aparência")
c._salvar_aparencia_discreta(0)
ok(c._carregar_preferencia_tema() == "Obsidiana", "salvar a aparência não apaga o tema")

# 3) adulterado volta para Normal
for ruim in ('"7"', "-1", "16", "999", "true", "[3]", "3.5", "null"):
    with open(c._caminho_preferencias(), "w", encoding="utf-8") as f:
        f.write('{"tema": "Névoa", "aparencia": %s}' % ruim)
    ok(c._carregar_aparencia_discreta() == 0 and c._carregar_preferencia_tema() == "Névoa",
       f"aparência adulterada ({ruim}) volta para Normal e o tema continua")
with open(c._caminho_preferencias(), "w", encoding="utf-8") as f:
    f.write('{"aparencia": 4, "tema": ')
ok(c._carregar_aparencia_discreta() == 0, "JSON quebrado volta para Normal sem erro")
for ruim in ("x", -1, 16, True, 2.0):
    try:
        c._salvar_aparencia_discreta(ruim)
        ok(False, f"salvar aparência inválida ({ruim!r}) é recusado")
    except ValueError:
        ok(True, f"salvar aparência inválida ({ruim!r}) é recusado")
c.APARENCIA_ATUAL = 3
ok(c._titulo_da_janela("Arca") == im.APARENCIAS_DISCRETAS[2][1], "título usa o nome da aparência escolhida")
c.APARENCIA_ATUAL = 0
ok(c._titulo_da_janela("Arca") == "Arca", "Normal mantém o título do cofre")

# 4b) .exe instalado com nome de disfarce: o título/ícone seguem o nome do arquivo, se o usuário nunca escolheu dentro do programa
_argv = sys.argv[:]
try:
    for chave, titulo, _cor in im.APARENCIAS_DISCRETAS:
        sys.argv[0] = os.path.join(TMP, im.nome_arquivo_discreto(chave))
        try:
            os.remove(c._caminho_preferencias())
        except OSError:
            pass
        numero = [k for k, (ch, _t, _c) in enumerate(im.APARENCIAS_DISCRETAS, 1) if ch == chave][0]
        ok(c._carregar_aparencia_discreta() == numero, f"exe '{im.nome_arquivo_discreto(chave)}' abre com a aparência '{titulo}'")
    sys.argv[0] = os.path.join(TMP, "CofreSenhas.exe")
    ok(c._carregar_aparencia_discreta() == 0, "exe com nome normal abre em Normal")
    sys.argv[0] = os.path.join(TMP, im.nome_arquivo_discreto("tarefas"))
    c._salvar_aparencia_discreta(0)
    ok(c._carregar_aparencia_discreta() == 0, "escolha explícita 'Normal' dentro do programa vale mais que o nome do exe")
    c._salvar_aparencia_discreta(2)
    ok(c._carregar_aparencia_discreta() == 2, "escolha dentro do programa vale mais que o nome do exe")
finally:
    sys.argv[:] = _argv
    try:
        os.remove(c._caminho_preferencias())
    except OSError:
        pass

# 5) instalador: sem extensão dupla e sem associação de arquivos
inst = open(os.path.join(RAIZ, "instalar_cofre.ps1"), encoding="utf-8", errors="replace").read().lower()
proibidos = ["assoc ", "ftype ", "hkcr", "fileexts", "hkey_classes_root", ".txt.exe", ".pdf.exe", ".jpg.exe"]
ok(not any(p in inst for p in proibidos), "instalador não mexe em associação de arquivos nem cria extensão dupla")
ok("cofresenhas.exe" in inst, "o programa instalado continua se chamando CofreSenhas.exe")

print("FALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
