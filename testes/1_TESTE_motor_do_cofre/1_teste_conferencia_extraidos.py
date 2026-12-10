"""Teste da conferencia dos arquivos extraidos (cofre_senhas.conferir_arquivos_extraidos). Roda em qualquer sistema:
monta um 'exe' falso (arquivos colados um depois do outro, como o --onefile sem compressao) e uma pasta extraida falsa,
e confere se a comparacao percebe: tudo igual, byte trocado, DLL plantada, arquivo apagado, link, formato diferente."""
import os
import sys
import shutil
import tempfile

PASTA_TESTE = os.path.dirname(os.path.abspath(__file__))   # arquivos temporarios ficam AQUI (nada em %TEMP%)
aqui = PASTA_TESTE
for _ in range(6):
    if os.path.isfile(os.path.join(aqui, "cofre_senhas.py")):
        break
    aqui = os.path.dirname(aqui)
sys.path.insert(0, aqui)
os.environ.setdefault("COFRE_TESTE_SEM_JANELA_FATAL", "1")
import cofre_senhas as C  # noqa: E402

falhas = []


def apagar_pasta(tmp):
    """Apaga a pasta temporária do teste. No Windows o antivírus pode segurar por instantes o .exe/.dll de mentira
    recém-criado, e um arquivo somente-leitura barra o rmtree: antes isso falhava calado (ignore_errors) e deixou
    24 pastas _tmp_conferencia_* em 08/12. Agora tira o somente-leitura, tenta de novo e AVISA se sobrar."""
    import stat
    import time

    def destravar(funcao, caminho, _erro):
        try:
            os.chmod(caminho, stat.S_IWRITE)
            funcao(caminho)
        except OSError:
            pass
    for _ in range(10):
        if not os.path.exists(tmp):
            return
        if sys.version_info >= (3, 12):         # onerror ficou obsoleto no 3.12 (aviso vira erro com -W error)
            shutil.rmtree(tmp, onexc=destravar)
        else:
            shutil.rmtree(tmp, onerror=destravar)
        if os.path.exists(tmp):
            time.sleep(0.5)
    if os.path.exists(tmp):
        print(f"  [aviso] nao consegui apagar {tmp} (o 2 - TESTAR TUDO apaga no fim)")


def conferir(cond, nome):
    print(("  PASSOU  " if cond else "  FALHOU  ") + nome)
    if not cond:
        falhas.append(nome)


def montar(tmp, extras=None, tamanho_grande=3_500_000):
    """Cria exe falso + pasta extraida. Devolve (exe, pasta, arquivos{rel: bytes})."""
    ale = bytearray(os.urandom(64))
    arqs = {"cofre_senhas.dll": os.urandom(tamanho_grande), "python313.dll": os.urandom(900_000),
            "_tkinter.pyd": os.urandom(50_000), "tcl/init.tcl": b"proc x {} {puts oi}\n" * 50,
            "tcl/auto.tcl": b"proc x {} {puts oi}\n" * 50,          # comeco igual ao outro: testa candidatos repetidos
            "PIL/_imaging.pyd": os.urandom(300_000), "cryptography/_rust.pyd": os.urandom(700_000),
            "pequeno.dll": b"MZ"}
    arqs.update(extras or {})
    pasta = os.path.join(tmp, "CofreSenhas_em_uso_123_20260101")
    exe = os.path.join(tmp, "CofreSenhas.exe")
    with open(exe, "wb") as f:
        f.write(b"MZ" + bytes(ale))
        for rel, dados in arqs.items():
            f.write(rel.encode("utf-16le") + b"\0\0" + len(dados).to_bytes(8, "little"))
            f.write(dados)
        f.write(b"fim" * 10)
    for rel, dados in arqs.items():
        c = os.path.join(pasta, *rel.split("/"))
        os.makedirs(os.path.dirname(c), exist_ok=True)
        with open(c, "wb") as f:
            f.write(dados)
    with open(os.path.join(pasta, "dados.txt"), "w") as f:      # extensao que nao e de codigo: ignorada
        f.write("qualquer coisa")
    return exe, pasta, arqs


def rodar(nome, preparar=None, esperado=None, achado_em=None, **kw):
    tmp = tempfile.mkdtemp(prefix="_tmp_conferencia_", dir=PASTA_TESTE)
    try:
        exe, pasta, arqs = montar(tmp, **kw)
        if preparar:
            preparar(exe, pasta, arqs)
        r = C._conferir_pasta_contra_exe(pasta, exe)
        conferir(r["estado"] == esperado, f"{nome}: estado {r['estado']!r} (esperado {esperado!r}) {r['motivo']}")
        if achado_em:
            nomes = [os.path.normpath(n) for n, _ in r["suspeitos"]]
            conferir(os.path.normpath(achado_em) in nomes, f"{nome}: apontou {achado_em} (apontou {nomes})")
        return r
    finally:
        apagar_pasta(tmp)


print("=== conferencia dos arquivos extraidos ===")
r = rodar("tudo igual", esperado="ok")
conferir(r["conferidos"] >= 7, f"tudo igual: conferiu {r['conferidos']} arquivos")


def trocar_byte(exe, pasta, arqs, rel="cofre_senhas.dll", pos=1_234_567):
    c = os.path.join(pasta, rel)
    with open(c, "r+b") as f:
        f.seek(pos)
        b = f.read(1)
        f.seek(pos)
        f.write(bytes([b[0] ^ 1]))


rodar("1 byte trocado no meio da DLL grande", trocar_byte, "adulterado", "cofre_senhas.dll")
rodar("1 byte trocado no ultimo byte", lambda e, p, a: trocar_byte(e, p, a, "_tkinter.pyd", 49_999), "adulterado", "_tkinter.pyd")
rodar("1 byte trocado no primeiro byte", lambda e, p, a: trocar_byte(e, p, a, "PIL/_imaging.pyd", 0), "adulterado",
      os.path.join("PIL", "_imaging.pyd"))
rodar("script .tcl alterado", lambda e, p, a: trocar_byte(e, p, a, "tcl/init.tcl", 5), "adulterado", os.path.join("tcl", "init.tcl"))


def plantar(exe, pasta, arqs):
    with open(os.path.join(pasta, "version.dll"), "wb") as f:
        f.write(b"MZ" + os.urandom(2000))


rodar("DLL plantada na pasta", plantar, "adulterado", "version.dll")


def plantar_subpasta(exe, pasta, arqs):
    os.makedirs(os.path.join(pasta, "tcl", "x"), exist_ok=True)
    with open(os.path.join(pasta, "tcl", "x", "evil.tcl"), "w") as f:
        f.write("exec calc.exe")


rodar("script plantado em subpasta", plantar_subpasta, "adulterado", os.path.join("tcl", "x", "evil.tcl"))


def aumentar(exe, pasta, arqs):
    with open(os.path.join(pasta, "python313.dll"), "ab") as f:
        f.write(b"\0")


rodar("arquivo com 1 byte a mais", aumentar, "adulterado", "python313.dll")


def truncar(exe, pasta, arqs):
    with open(os.path.join(pasta, "python313.dll"), "r+b") as f:
        f.truncate(899_999)


# LIMITE CONHECIDO (documentado em cofre_senhas.py): arquivo encurtado = pedaco de um original; passa. Se um dia a
# conferencia passar a exigir a entrada exata, troque "ok" por "adulterado" aqui.
rodar("LIMITE CONHECIDO: arquivo encurtado (pedaco do original) passa", truncar, "ok")


def trocado_pequeno(exe, pasta, arqs):
    with open(os.path.join(pasta, "_tkinter.pyd"), "r+b") as f:
        f.seek(40)
        f.write(b"\xff\xfe\xfd")


rodar("arquivo pequeno (50 KB) alterado em 3 bytes", trocado_pequeno, "adulterado", "_tkinter.pyd")


def dll_pequena_alterada(exe, pasta, arqs):
    with open(os.path.join(pasta, "pequeno.dll"), "wb") as f:
        f.write(b"exec calc.exe!")


rodar("arquivo minusculo com conteudo estranho: reprovado", dll_pequena_alterada, "adulterado", "pequeno.dll")

if hasattr(os, "symlink"):
    def link(exe, pasta, arqs):
        os.remove(os.path.join(pasta, "pequeno.dll"))
        try:
            os.symlink(os.path.join(pasta, "python313.dll"), os.path.join(pasta, "pequeno.dll"))
        except OSError:
            pass
    tmp = tempfile.mkdtemp(prefix="_tmp_conferencia_", dir=PASTA_TESTE)
    try:
        exe, pasta, arqs = montar(tmp)
        os.remove(os.path.join(pasta, "pequeno.dll"))
        try:
            os.symlink(os.path.join(pasta, "python313.dll"), os.path.join(pasta, "pequeno.dll"))
            r = C._conferir_pasta_contra_exe(pasta, exe)
            conferir(r["estado"] == "adulterado", "link no lugar de arquivo: reprovado")
        except OSError:
            print("  (sem permissao para criar link; pulado)")
    finally:
        apagar_pasta(tmp)


def exe_comprimido(exe, pasta, arqs):
    with open(exe, "wb") as f:
        f.write(os.urandom(200_000))


rodar("exe em formato diferente (nao acha nada): nao acusa adulteracao", exe_comprimido, "nao_conferido")


def pasta_vazia(exe, pasta, arqs):
    for rel in list(arqs):
        os.remove(os.path.join(pasta, *rel.split("/")))


rodar("pasta sem arquivos de codigo", pasta_vazia, "nao_conferido")


def exe_vazio(exe, pasta, arqs):
    open(exe, "wb").close()


rodar("exe vazio", exe_vazio, "nao_conferido")

# arquivo repetido no exe (mesmo comeco em varios lugares) e ordem diferente da pasta
def ordem_trocada(exe, pasta, arqs):
    itens = list(arqs.items())[::-1]
    with open(exe, "wb") as f:
        f.write(b"MZ")
        for rel, dados in itens:
            f.write(dados)
            f.write(b"\0" * 7)


rodar("ordem diferente dentro do exe", ordem_trocada, "ok")

# desempenho: ~80 MB, ~250 arquivos pequenos (tcl) + grandes
tmp = tempfile.mkdtemp(prefix="_tmp_conferencia_", dir=PASTA_TESTE)
try:
    extras = {f"tcl/lib/m{i}.tcl": (b"# modulo %d\n" % i) + os.urandom(2000) for i in range(250)}
    exe, pasta, arqs = montar(tmp, extras=extras, tamanho_grande=70_000_000)
    r = C._conferir_pasta_contra_exe(pasta, exe)
    conferir(r["estado"] == "ok", f"~80 MB com {len(arqs)} arquivos: ok")
    print(f"  tempo medido: {r['segundos']} s (arquivos na ordem do exe)")
    conferir(r["segundos"] < 20, "desempenho: menos de 20 s em maquina de teste")
finally:
    apagar_pasta(tmp)

# fora do .exe compilado: nao faz nada e nao fecha o programa
C.conferir_arquivos_extraidos()
conferir(C.ESTADO_ARQUIVOS_EXTRAIDOS["estado"] == "nao_aplicavel", "fora do .exe: estado nao_aplicavel")

print()
print("RESULTADO:", "FALHOU em " + str(len(falhas)) + " item(ns)" if falhas else "tudo passou")
sys.exit(1 if falhas else 0)
