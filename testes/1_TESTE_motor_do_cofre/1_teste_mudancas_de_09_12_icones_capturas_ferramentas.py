"""Guarda das mudanças de 09/12: ícones prontos, captura só em teste, __del__ seguro do Tk, resumo de falhas e isenção de PNG.

Roda sem tela (lê o código com ast): confere o que NÃO pode regredir.
  1. ICONES_PRONTOS: 12 PNGs 256x256 reais, únicos, de aparências que existem; os 3 com logotipo de terceiros ficam de fora.
  2. A captura de tela dos testes (COFRE_TESTE_CAPTURAS) é ignorada no .exe e desliga a proteção SÓ por essa variável.
  3. O __del__ de imagens do Tk engole apenas RuntimeError/TclError.
  4. reunir_erros_compilacao.py: 'FALHAS: []' não é falha; falha real é; resumo claro e sem sobras.
  5. verificar_segredos.py: só PNG de verdade fica isento; base64 qualquer continua achado.
"""
import ast
import base64
import contextlib
import io
import os
import shutil
import struct
import sys
import tempfile
import zlib

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)
falhas = []


def ok(cond, nome):
    print(("[OK]     " if cond else "[FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


# ---------------- 1. ícones prontos ----------------
try:
    import tkinter  # noqa: F401
except ImportError:        # Linux sem Tk (VM de revisão): o desenho dos ícones não usa janela, só o import precisa do módulo
    import types

    class _TkFalso(types.ModuleType):
        def __getattr__(self, nome):
            return sys.modules.get(f"{self.__name__}.{nome}") or type(nome, (), {})

    for _nome in ("tkinter", "tkinter.ttk", "tkinter.font", "tkinter.messagebox", "tkinter.filedialog"):
        sys.modules[_nome] = _TkFalso(_nome)
    print("[INFO]   tkinter ausente: usando módulo falso só para importar icones_marcas")
import icones_marcas as im  # noqa: E402

prontos = im.ICONES_PRONTOS
chaves_aparencia = [a[0] for a in im.APARENCIAS_DISCRETAS]
ok(len(chaves_aparencia) == 15, "15 aparências discretas")
ok(len(prontos) == 12, f"12 ícones prontos ({len(prontos)})")
ok(set(prontos) <= set(chaves_aparencia), "todo ícone pronto pertence a uma aparência que existe")
ok({"pdf", "documento", "slides"}.isdisjoint(prontos), "PDF, Documento e Slides NÃO usam arte com logotipo de terceiros")
vistos = set()
for chave, b64 in prontos.items():
    bruto = base64.b64decode(b64, validate=True)
    ok(bruto[:8] == b"\x89PNG\r\n\x1a\n", f"{chave}: é PNG")
    larg, alt = struct.unpack(">II", bruto[16:24])
    ok((larg, alt) == (256, 256), f"{chave}: 256x256 ({larg}x{alt})")
    ok(bruto[25] == 6 or bruto[25] == 3, f"{chave}: com transparência/paleta (tipo de cor {bruto[25]})")
    # CRC de todos os blocos confere
    pos, bom = 8, True
    while pos < len(bruto):
        n = struct.unpack(">I", bruto[pos:pos + 4])[0]
        bloco = bruto[pos + 4:pos + 8 + n]
        if zlib.crc32(bloco) & 0xFFFFFFFF != struct.unpack(">I", bruto[pos + 8 + n:pos + 12 + n])[0]:
            bom = False
        pos += 12 + n
    ok(bom and pos == len(bruto), f"{chave}: blocos do PNG íntegros")
    vistos.add(bruto)
ok(len(vistos) == 12, "os 12 PNGs são diferentes entre si")
try:
    import PIL.Image  # noqa: F401  (só confere que o Pillow existe)
    for chave in prontos:
        for tam in (16, 32, 256):
            img = im.icone_discreto(chave, tam)
            ok(img.size == (tam, tam) and img.getpixel((0, 0))[3] < 32, f"{chave} @{tam}: tamanho certo e canto transparente")
except ImportError:
    print("[PULADO] Pillow ausente: render dos ícones")

# ---------------- 2 e 3. cofre_senhas.py (lido por ast) ----------------
caminho_cofre = os.path.join(RAIZ, "cofre_senhas.py")
fonte = open(caminho_cofre, encoding="utf-8").read()
arvore = ast.parse(fonte)
funcs = {n.name: n for n in ast.walk(arvore) if isinstance(n, ast.FunctionDef)}

prot = funcs["proteger_contra_captura"]
texto_prot = ast.get_source_segment(fonte, prot)
ok("_variavel_de_teste(\"COFRE_TESTE_CAPTURAS\")" in texto_prot, "proteger_contra_captura só se desliga pela variável de TESTE")
ok(texto_prot.index("COFRE_TESTE_CAPTURAS") < texto_prot.index("SetWindowDisplayAffinity"),
   "o desvio da variável vem ANTES de chamar SetWindowDisplayAffinity")
ok("os.environ" not in texto_prot, "proteger_contra_captura não lê os.environ direto (o .exe ignoraria a variável)")
cap = funcs["_iniciar_capturas_de_teste"]
texto_cap = ast.get_source_segment(fonte, cap)
ok(texto_cap.count("os.environ") == 0 and "_variavel_de_teste(\"COFRE_TESTE_CAPTURAS\")" in texto_cap,
   "a captura de tela lê a variável pelo filtro do .exe")
ok("if not (pasta and EH_WINDOWS)" in texto_cap, "sem pasta ou fora do Windows a captura não faz nada")
ok("contador[0] < 600" in texto_cap, "limite de 600 imagens por execução")
ok(fonte.count("\n        _iniciar_capturas_de_teste(root)") == 1, "a captura é iniciada em um único lugar")
# a variável é mesmo ignorada no .exe: executa só a função real num escopo com __compiled__
ns = {"os": os, "__compiled__": object()}
exec(compile(ast.Module([funcs["_variavel_de_teste"]], []), caminho_cofre, "exec"), ns)  # noqa: S102
os.environ["COFRE_TESTE_CAPTURAS"] = "x"
ok(ns["_variavel_de_teste"]("COFRE_TESTE_CAPTURAS") is None, "no .exe (__compiled__) a variável de captura é ignorada")
ns2 = {"os": os}
exec(compile(ast.Module([funcs["_variavel_de_teste"]], []), caminho_cofre, "exec"), ns2)  # noqa: S102
ok(ns2["_variavel_de_teste"]("COFRE_TESTE_CAPTURAS") == "x", "no código-fonte a variável vale")
del os.environ["COFRE_TESTE_CAPTURAS"]
ok(ns2["_variavel_de_teste"]("COFRE_TESTE_CAPTURAS") is None, "sem a variável, a proteção continua ligada")

seguro = funcs["_del_imagem_segura"] if "_del_imagem_segura" in funcs else None
if seguro is None:   # a função fica dentro do bloco else do import; ast.walk a acha mesmo assim
    ok(False, "_del_imagem_segura existe")
else:
    tx = ast.get_source_segment(fonte, seguro)
    ok("except (RuntimeError, tk.TclError)" in tx and "Exception" not in tx.replace("(RuntimeError", ""),
       "o __del__ seguro engole só RuntimeError e TclError")
    ok("_del_imagem_original(self)" in tx, "o __del__ seguro ainda chama o original")
ok("tk.Image.__del__ = _del_imagem_segura" in fonte and "if _del_imagem_original is not None" in fonte, "o __del__ seguro é instalado no tk.Image")
# o mesmo para tk.Variable (StringVar...): o log de 09/12 tinha 21x "Exception ignored in: Variable.__del__"
seguro_var = funcs.get("_del_variavel_segura")
if seguro_var is None:
    ok(False, "_del_variavel_segura existe")
else:
    tx = ast.get_source_segment(fonte, seguro_var)
    ok("except (RuntimeError, tk.TclError)" in tx and "_del_variavel_original(self)" in tx,
       "o __del__ seguro da Variable engole só RuntimeError e TclError e ainda chama o original")
ok("tk.Variable.__del__ = _del_variavel_segura" in fonte and "if _del_variavel_original is not None" in fonte,
   "o __del__ seguro é instalado no tk.Variable")

# ---------------- 4. resumo de falhas ----------------
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "6_TESTE_ferramentas_dos_testes"))
import reunir_erros_compilacao as r  # noqa: E402

ok(not r.contem_erro(["FALHAS: []", "FALHAS: 0", "FALHAS v5: []", "FALHAS:", "[OK] x"]), "'FALHAS: []' e 'FALHAS: 0' NÃO são falha")
ok(r.contem_erro(["FALHAS: ['a']"]) and r.contem_erro(["FALHAS: 2"]) and r.contem_erro(["[FALHOU] x"]) and r.contem_erro(["[ERRO] x"]),
   "falha real é falha")
ok(not r.contem_erro(["Traceback (most recent call last):", "[ALERTA] x", "Exception ignored in: <function Image.__del__>"]),
   "Traceback de 'Exception ignored' e [ALERTA] são só avisos")
tmp = tempfile.mkdtemp()
try:
    res, dest = os.path.join(tmp, "res"), os.path.join(tmp, "dest")
    os.makedirs(res)
    os.makedirs(dest)
    open(os.path.join(dest, "sobra_antiga.txt"), "w").write("velho")
    open(os.path.join(res, "resultado_bom.txt"), "w").write("[OK] a\nFALHAS: []\n")
    open(os.path.join(res, "resultado_aviso.txt"), "w").write("[OK] a\nTraceback\nFALHAS: 0\n")
    r.RESULTADOS, r.DESTINO = res, dest
    with contextlib.redirect_stdout(io.StringIO()):
        r.principal()
    resumo = open(os.path.join(dest, "TODOS_OS_ERROS.txt"), encoding="utf-8").read()
    ok("NENHUMA FALHA ENCONTRADA" in resumo and "COM FALHA REAL: 0" in resumo, "só passou: o resumo diz NENHUMA FALHA")
    ok("resultado_aviso.txt" in resumo and "sobra_antiga.txt" not in os.listdir(dest), "avisos listados à parte; sobras antigas apagadas")
    open(os.path.join(res, "resultado_ruim.txt"), "w").write("[FALHOU] algo quebrou\nFALHAS: ['algo']\n")
    with contextlib.redirect_stdout(io.StringIO()):
        r.principal()
    resumo = open(os.path.join(dest, "TODOS_OS_ERROS.txt"), encoding="utf-8").read()
    ok("COM FALHA REAL: 1" in resumo and "FALHA EM: resultado_ruim.txt" in resumo and "NENHUMA FALHA" not in resumo,
       "com falha real o resumo mostra o arquivo e não diz 'nenhuma'")
    ok("resultado_bom.txt" not in os.listdir(dest), "arquivo sem falha não é copiado")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# ---------------- 5. isenção de PNG no verificador de segredos ----------------
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "5_TESTE_ferramentas_externas"))
import verificar_segredos as vs  # noqa: E402

tmp = tempfile.mkdtemp()
try:
    png_ok = base64.b64encode(b"\x89PNG\r\n\x1a\n" + os.urandom(300)).decode()
    falso = base64.b64encode(os.urandom(300)).decode()
    arq = os.path.join(tmp, "icones_marcas.py")
    open(arq, "w").write(f'ICONES_PRONTOS = {{\n    "a": (\n        "{png_ok}"\n    ),\n    "b": "{falso}",\n}}\nCHAVE = "{falso}"\n')
    linhas = vs.linhas_de_png_embutido(arq)
    ok(linhas == {3}, f"só a linha do PNG verdadeiro é isenta ({sorted(linhas)})")
    ok(vs.linhas_de_png_embutido(os.path.join(tmp, "nao_existe.py")) == set(), "arquivo inexistente: nada isento")
    open(arq, "w").write("isto não é python (((")
    ok(vs.linhas_de_png_embutido(arq) == set(), "arquivo inválido: nada isento")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
real = vs.linhas_de_png_embutido(os.path.join(RAIZ, "icones_marcas.py"))
ok(len(real) > 5000, f"no icones_marcas.py real, as linhas dos PNGs são isentas ({len(real)})")
texto_real = open(os.path.join(RAIZ, "icones_marcas.py"), encoding="utf-8").read().splitlines()
ok(all(texto_real[n - 1].strip().startswith('"') for n in real), "toda linha isenta é um literal de texto (nada executável escondido)")

print("FALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
