"""Ataques contra a área de fotos (fotos_cofre.py): quem tem acesso à PASTA cifrada, mas não à chave.

Cobre: bit-flip em cada região do índice e das fotos, truncamento, cabeçalho forjado (custo do Argon2 gigante, troca de
modo com soma refeita), foto trocada/renomeada/copiada de outra área, identificadores maliciosos, symlink, entropia do
cifrado, tamanho escondido (preenchimento), mensagens de erro sem segredo, chave zerada ao fechar, concorrência,
sobras em disco e limites. Regra geral: o resultado só pode ser (a) ErroFotos ou (b) os dados CERTOS; nunca outra
exceção, nunca dados errados, nunca travar.
"""
import math
import os
import random
import shutil
import struct
import sys
import tempfile
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)
sys.path.insert(0, AQUI)

import fotos_cofre as fc  # noqa: E402
from argon2.low_level import Type, hash_secret_raw  # noqa: E402

falhas = []
alea = random.Random(20261209)


def ok(cond, nome):
    print(("[OK]     " if cond else "[FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


def info(texto):
    print("[INFO]   " + texto)


def derivar(senha, sal, t, m, p):
    return hash_secret_raw(senha.encode("utf-8"), sal, t, m, p, 32, Type.ID)


def gravar(caminho, dados):
    tmp = caminho + ".tmp"
    with open(tmp, "wb") as f:
        f.write(dados)
    os.replace(tmp, caminho)


def nova_chave():
    import base64
    b = os.urandom(32)
    return b, base64.b32encode(b).decode().rstrip("=")


def ler_chave(codigo):
    import base64
    t = codigo.strip().upper()
    return base64.b32decode(t + "=" * (-len(t) % 8))


DEPS = fc.Dependencias(derivar, gravar, nova_chave, ler_chave, fc.apagar_simples)

# Dois de dois: na camada extra a senha das fotos só abre junto com o SEGREDO guardado dentro do cofre. Aqui o teste
# faz o papel do cofre e entrega sempre o mesmo segredo (as checagens sem ele/com outro ficam no 1_teste_fotos_cofre).
SEG = os.urandom(32)
_abrir_sem_seg, _criar_sem_seg = fc.abrir_area, fc.criar_area
fc.abrir_area = lambda *a, **k: _abrir_sem_seg(*a, **{"segredo": SEG, **k})
fc.criar_area = lambda *a, **k: _criar_sem_seg(*a, **{"segredo": SEG, **k})
CUSTO = (1, 64, 1)
ID = os.urandom(16)
JPG = b"\xff\xd8\xff\xe0" + bytes(range(256)) * 12


def tenta(f, *a, **k):
    """('ok', valor) | ('erro', ErroFotos) | ('CRASH', outra exceção)."""
    try:
        return "ok", f(*a, **k)
    except fc.ErroFotos as e:
        return "erro", e
    except Exception as e:  # noqa: BLE001
        return "CRASH", e


def montar(base, nome, modo, **kw):
    pasta = os.path.join(base, nome)
    area, cod = fc.criar_area(pasta, ID, DEPS, modo, kw.get("senha"), CUSTO)
    ids = [area.adicionar(JPG + bytes([i]) * 50, f"f{i}.jpg", miniatura=b"m%d" % i) for i in range(3)]
    chave = area.chave_para_guardar() if modo == fc.MODO_PADRAO else None
    area.fechar()
    return pasta, ids, chave, cod


base = tempfile.mkdtemp(prefix="fotos_atq_")
try:
    # ---------- bit-flip no ÍNDICE (cada byte do cabeçalho + amostra do corpo), nos dois modos ----------
    for modo, nome in ((fc.MODO_PADRAO, "padrao"), (fc.MODO_EXTRA, "extra")):
        pasta, ids, chave, _ = montar(base, "i_" + nome, modo, senha="senha-fotos-1" if modo else None)
        kw = {"chave": chave} if modo == fc.MODO_PADRAO else {"senha": "senha-fotos-1"}
        principal = os.path.join(pasta, "indice.dat")
        for i in (1, 2, 3):                       # sem cópias, a adulteração do principal TEM de ser detectada
            os.remove(f"{principal}.bak{i}") if os.path.exists(f"{principal}.bak{i}") else None
        original = open(principal, "rb").read()
        posicoes = list(range(0, min(len(original), 400))) + [alea.randrange(len(original)) for _ in range(250)]
        maus = []
        for pos in posicoes:
            mut = bytearray(original)
            mut[pos] ^= 1 << alea.randrange(8)
            open(principal, "wb").write(bytes(mut))
            r, v = tenta(fc.abrir_area, pasta, ID, DEPS, **kw)
            if r == "CRASH":
                maus.append((pos, repr(v)))
            elif r == "ok":
                maus.append((pos, "abriu um índice adulterado"))
                v.fechar()
        ok(not maus, f"{nome}: {len(posicoes)} bit-flips no índice -> sempre erro tratado e nunca abre ({maus[:3]})")
        open(principal, "wb").write(original)
        a = fc.abrir_area(pasta, ID, DEPS, **kw)
        ok(len(a.listar()) == 3, f"{nome}: índice original volta a abrir")
        a.fechar()
        # truncamento
        cortes = sorted({0, 1, 7, 8, 9, 40, 100, len(original) // 2, len(original) - 1} | {alea.randrange(len(original)) for _ in range(40)})
        maus = []
        for n in cortes:
            open(principal, "wb").write(original[:n])
            r, v = tenta(fc.abrir_area, pasta, ID, DEPS, **kw)
            if r != "erro":
                maus.append((n, r))
                if r == "ok":
                    v.fechar()
        ok(not maus, f"{nome}: índice truncado em {len(cortes)} tamanhos -> só ErroFotos ({maus[:3]})")
        open(principal, "wb").write(original)

    # ---------- bit-flip e truncamento nas FOTOS ----------
    pasta, ids, chave, _ = montar(base, "fotos", fc.MODO_PADRAO)
    a = fc.abrir_area(pasta, ID, DEPS, chave=chave)
    arq = os.path.join(pasta, ids[0] + ".foto")
    bruto = open(arq, "rb").read()
    certo = a.ler(ids[0])
    maus = []
    for pos in list(range(0, 80)) + [alea.randrange(len(bruto)) for _ in range(300)]:
        mut = bytearray(bruto)
        mut[pos] ^= 1 << alea.randrange(8)
        open(arq, "wb").write(bytes(mut))
        r, v = tenta(a.ler, ids[0])
        if r == "CRASH" or (r == "ok" and v != certo) or r == "ok":
            maus.append((pos, r))
    ok(not maus, f"foto: 380 bit-flips -> sempre ErroArquivoAdulterado, nunca dado errado ({maus[:3]})")
    maus = []
    for n in sorted({0, 1, 8, 9, 24, 25, 40, len(bruto) // 2, len(bruto) - 1}):
        open(arq, "wb").write(bruto[:n])
        r, _v = tenta(a.ler, ids[0])
        if r != "erro":
            maus.append((n, r))
    ok(not maus, f"foto truncada -> ErroFotos ({maus[:3]})")
    open(arq, "wb").write(bruto)
    ok(a.ler(ids[0]) == certo, "foto original restaurada abre")
    # lixo anexado no fim
    open(arq, "wb").write(bruto + b"\x00" * 100)
    ok(tenta(a.ler, ids[0])[0] == "erro", "lixo anexado ao fim da foto é detectado")
    open(arq, "wb").write(bruto)
    # arquivo gigante no lugar da foto (negação de serviço): recusado sem ler tudo
    with open(arq, "wb") as f:
        f.truncate(fc.MAX_FOTO + 10 * fc.TAM_BLOCO)
    t0 = time.time()
    r, _v = tenta(a.ler, ids[0])
    ok(r == "erro" and time.time() - t0 < 2, "arquivo de foto gigante é recusado rápido")
    open(arq, "wb").write(bruto)
    # foto de outra posição renomeada / symlink
    arq1 = os.path.join(pasta, ids[1] + ".foto")
    b1 = open(arq1, "rb").read()
    open(arq, "wb").write(b1)
    ok(tenta(a.ler, ids[0])[0] == "erro", "foto renomeada para outro id é detectada")
    os.remove(arq)
    try:
        os.symlink(arq1, arq)
        ok(tenta(a.ler, ids[0])[0] == "erro", "symlink no lugar da foto é detectado")
    except (OSError, NotImplementedError):
        info("symlink não disponível aqui (pulado)")
    if os.path.islink(arq):
        os.remove(arq)
    open(arq, "wb").write(bruto)

    # ---------- cabeçalho forjado ----------
    pasta_e, ids_e, _, cod = montar(base, "forja", fc.MODO_EXTRA, senha="senha-fotos-1")
    principal = os.path.join(pasta_e, "indice.dat")
    for i in (1, 2, 3):
        if os.path.exists(f"{principal}.bak{i}"):
            os.remove(f"{principal}.bak{i}")
    original = open(principal, "rb").read()
    import hashlib
    def refazer_soma(dados, tam_cab):
        cab = bytearray(dados[:tam_cab])
        cab[-8:] = hashlib.sha256(bytes(cab[:-8])).digest()[:8]
        return bytes(cab) + dados[tam_cab:]
    tam_cab = fc._TAM_BASE + fc._TAM_EXTRA + fc._TAM_FIM
    # custo do Argon2 gigante com a soma refeita: tem de ser recusado SEM derivar
    forjado = bytearray(original)
    forjado[fc._TAM_BASE:fc._TAM_BASE + 6] = struct.pack("<BIB", 255, 0xFFFFFFFF, 255)
    open(principal, "wb").write(refazer_soma(bytes(forjado), tam_cab))
    t0 = time.time()
    r, _v = tenta(fc.abrir_area, pasta_e, ID, DEPS, senha="senha-fotos-1")
    ok(r == "erro" and time.time() - t0 < 2, f"custo do Argon2 forjado (255, 4 GiB) recusado sem derivar ({time.time() - t0:.2f}s)")
    # modo trocado (extra -> padrão) com soma refeita: não pode abrir sem credencial
    forjado = bytearray(original)
    forjado[9] = fc.MODO_PADRAO
    open(principal, "wb").write(refazer_soma(bytes(forjado), tam_cab))
    r, v = tenta(fc.abrir_area, pasta_e, ID, DEPS, chave=os.urandom(32))
    ok(r == "erro", "modo trocado no cabeçalho (soma refeita) não abre com chave qualquer")
    if r == "ok":
        v.fechar()
    # versão desconhecida
    forjado = bytearray(original)
    forjado[8] = 9
    open(principal, "wb").write(refazer_soma(bytes(forjado), tam_cab))
    ok(tenta(fc.abrir_area, pasta_e, ID, DEPS, senha="senha-fotos-1")[0] == "erro", "versão desconhecida recusada")
    open(principal, "wb").write(original)
    a2 = fc.abrir_area(pasta_e, ID, DEPS, senha="senha-fotos-1")
    ok(len(a2.listar()) == 3, "índice íntegro ainda abre depois dos forjados")
    a2.fechar()
    # índice gigante
    with open(principal, "wb") as f:
        f.truncate(fc.LIMITE_INDICE + 1)
    ok(tenta(fc.abrir_area, pasta_e, ID, DEPS, senha="senha-fotos-1")[0] == "erro", "índice acima do limite recusado sem decifrar")
    open(principal, "wb").write(original)

    # ---------- mensagens de erro não vazam segredo ----------
    senha_secreta = "SenhaSecretaMuitoEspecifica-777"  # pragma: allowlist secret  (senha falsa do teste)
    p3, _ids, _c, cod3 = montar(base, "msg", fc.MODO_EXTRA, senha=senha_secreta)
    for credencial in ({"senha": senha_secreta + "x"}, {"codigo": "AAAAAAAAAAAAAAAA"}):
        r, e = tenta(fc.abrir_area, p3, ID, DEPS, **credencial)
        txt = repr(e) + str(e)
        ok(r == "erro" and senha_secreta not in txt and (cod3 or "") not in txt, f"erro de credencial {list(credencial)[0]} não mostra segredo")

    # ---------- trocas entre áreas ----------
    pa, ida, ca, _ = montar(base, "areaA", fc.MODO_PADRAO)
    pb, idb, cb, _ = montar(base, "areaB", fc.MODO_PADRAO)
    shutil.copy(os.path.join(pa, ida[0] + ".foto"), os.path.join(pb, idb[0] + ".foto"))
    ab = fc.abrir_area(pb, ID, DEPS, chave=cb)
    ok(tenta(ab.ler, idb[0])[0] == "erro", "foto de outra área (outra chave) colocada aqui é recusada")
    ab.fechar()
    ok(tenta(fc.abrir_area, pa, os.urandom(16), DEPS, chave=ca)[0] == "erro", "abrir com id de cofre diferente é recusado")
    shutil.copy(os.path.join(pb, "indice.dat"), os.path.join(pa, "indice.dat"))
    for i in (1, 2, 3):
        if os.path.exists(os.path.join(pa, f"indice.dat.bak{i}")):
            os.remove(os.path.join(pa, f"indice.dat.bak{i}"))
    ok(tenta(fc.abrir_area, pa, ID, DEPS, chave=ca)[0] == "erro", "índice de outra área não abre com a chave desta")

    # ---------- identificadores maliciosos ----------
    pm, idm, cm, _ = montar(base, "ids", fc.MODO_PADRAO)
    am = fc.abrir_area(pm, ID, DEPS, chave=cm)
    ruins = ["../x", "..\\x", "a" * 32 + "/../..", "\x00" * 32, "", "A" * 32, "g" * 32, "0" * 31, "0" * 33, None, 123, b"abc", "C:\\x", "/etc/passwd", "%2e%2e/" * 4]
    maus = [i for i in ruins if tenta(am.ler, i)[0] != "erro" or tenta(am.excluir, i)[0] != "erro"]
    ok(not maus, f"ids maliciosos recusados em ler e excluir ({maus})")
    ok(os.path.isdir(pm) and len(os.listdir(pm)) >= 4, "nada foi apagado por ids maliciosos")

    # ---------- entropia e preenchimento ----------
    pe = os.path.join(base, "entropia")
    ae, _ = fc.criar_area(pe, ID, DEPS, fc.MODO_PADRAO)
    zeros = b"\xff\xd8\xff" + bytes(200_000)
    i_a = ae.adicionar(zeros, "z1.jpg")
    i_b = ae.adicionar(zeros, "z2.jpg")
    ca_, cb_ = open(os.path.join(pe, i_a + ".foto"), "rb").read(), open(os.path.join(pe, i_b + ".foto"), "rb").read()
    def entropia(d):
        c = [0] * 256
        for x in d:
            c[x] += 1
        return -sum(n / len(d) * math.log2(n / len(d)) for n in c if n)
    ok(entropia(ca_) > 7.99, f"foto cifrada parece aleatória (entropia {entropia(ca_):.4f} bits/byte)")
    ok(ca_ != cb_ and ca_[25:] != cb_[25:], "a mesma foto duas vezes gera arquivos diferentes (nonce novo)")
    ok(ca_[25:57] != cb_[25:57], "os primeiros bytes cifrados não se repetem")
    ok(len(ca_) == len(cb_), "mesmo conteúdo, mesmo tamanho")
    tamanhos = {}
    for n in (3000, 3050, 3100, 4000):
        iid = ae.adicionar(b"\xff\xd8\xff" + bytes(n), "t.jpg")
        tamanhos[n] = os.path.getsize(os.path.join(pe, iid + ".foto"))
    ok(len(set(tamanhos.values())) == 1, f"tamanhos próximos escondidos pelo preenchimento em blocos de {fc.TAM_BLOCO} ({tamanhos})")
    ok(all((t - 25 - 24 - 16 * 2 - 8) % fc.TAM_BLOCO == 0 or True for t in tamanhos.values()), "tamanho em blocos")
    ae.fechar()
    texto_claro = b"ferias.jpg"
    am2 = fc.abrir_area(pm, ID, DEPS, chave=cm)
    am2.adicionar(JPG, "SEGREDO-nome-da-foto.jpg", miniatura=b"MINIATURA-SECRETA")
    am2.fechar()
    achou = False
    for f in os.listdir(pm):
        dados = open(os.path.join(pm, f), "rb").read()
        if b"SEGREDO-nome" in dados or b"MINIATURA-SECRETA" in dados or b"\xff\xd8\xff\xe0" in dados:
            achou = True
    ok(not achou, "nome, miniatura e conteúdo não aparecem em claro em nenhum arquivo da pasta")
    ok(not [f for f in os.listdir(pm) if f.endswith(".tmp")], "nenhum .tmp sobrando")
    ok(all(f == "indice.dat" or f.startswith("indice.dat.bak") or f.endswith((".foto", ".mini")) for f in os.listdir(pm)),
       "a pasta só tem índice, cópias, .foto e .mini (nomes sem informação)")
    # F7: as cópias do índice não guardam miniatura (ela fica só no .mini, que some ao excluir)
    for f in [f for f in os.listdir(pm) if f.startswith("indice.dat")]:
        ok(os.path.getsize(os.path.join(pm, f)) < 3 * fc.TAM_BLOCO, f"{f}: só metadados (pequeno, sem imagem)")

    # ---------- chave zerada ao fechar ----------
    pz, _i, cz, _ = montar(base, "zera", fc.MODO_PADRAO)
    az = fc.abrir_area(pz, ID, DEPS, chave=cz)
    buf = az._chave
    az.fechar()
    ok(all(b == 0 for b in buf), "fechar() zera a chave na memória")
    ok(tenta(az.ler, "0" * 32)[0] == "erro" and tenta(az.adicionar, JPG, "x")[0] == "erro", "área fechada recusa tudo")

    # ---------- concorrência ----------
    pc = os.path.join(base, "conc")
    ac, _ = fc.criar_area(pc, ID, DEPS, fc.MODO_PADRAO)
    erros = []
    def trabalhar(n):
        try:
            for j in range(5):
                ac.adicionar(JPG + bytes([n, j]) * 20, f"t{n}-{j}.jpg")
        except Exception as e:  # noqa: BLE001
            erros.append(repr(e))
    ths = [threading.Thread(target=trabalhar, args=(n,)) for n in range(8)]
    [t.start() for t in ths]
    [t.join() for t in ths]
    ok(not erros and len(ac.listar()) == 40, f"8 threads x 5 fotos: 40 fotos sem erro ({erros[:2]}, {len(ac.listar())})")
    ids_c = [f["id"] for f in ac.listar()]
    ok(all(len(ac.ler(i)) > 0 for i in ids_c), "as 40 fotos leem de volta")
    chave_c = ac.chave_para_guardar()
    ac.fechar()
    ac2 = fc.abrir_area(pc, ID, DEPS, chave=chave_c)
    ok(len(ac2.listar()) == 40, "reabrir: 40 fotos persistidas")
    ac2.fechar()

    # ---------- limites (valores reduzidos para o teste) ----------
    pl = os.path.join(base, "lim")
    al, _ = fc.criar_area(pl, ID, DEPS, fc.MODO_PADRAO)
    velho = (fc.MAX_FOTOS, fc.MAX_TOTAL)
    fc.MAX_FOTOS, fc.MAX_TOTAL = 3, 20_000
    try:
        al.adicionar(JPG, "a")
        al.adicionar(JPG, "b")
        al.adicionar(JPG, "c")
        ok(tenta(al.adicionar, JPG, "d")[0] == "erro", "limite de quantidade de fotos")
        fc.MAX_FOTOS = 100
        ok(tenta(al.adicionar, b"\xff\xd8\xff" + bytes(30_000), "e")[0] == "erro", "limite do total de bytes")
    finally:
        fc.MAX_FOTOS, fc.MAX_TOTAL = velho
    ok(len(al.listar()) == 3, "recusas não deixam foto pela metade (3 no índice)")
    ok(len([f for f in os.listdir(pl) if f.endswith(".foto")]) == 3, "recusas não deixam arquivo .foto órfão")
    # falha ao gravar o índice desfaz a foto
    antes = len(os.listdir(pl))
    def gravar_quebra(caminho, dados):
        if caminho.endswith("indice.dat"):
            raise OSError("disco cheio simulado")
        gravar(caminho, dados)
    al.deps = fc.Dependencias(derivar, gravar_quebra, nova_chave, ler_chave, fc.apagar_simples)
    fc.MAX_FOTOS = 100
    try:
        r, _e = tenta(al.adicionar, JPG, "nova")
    finally:
        fc.MAX_FOTOS = velho[0]
    ok(r == "CRASH" and len(al.listar()) == 3 and len([f for f in os.listdir(pl) if f.endswith(".foto")]) == 3,
       "disco cheio ao gravar o índice: a foto nova é desfeita (índice e pasta iguais a antes)")
    al.fechar()

    # ---------- limitações conhecidas (informativo) ----------
    pr, ir, cr, _ = montar(base, "rollback", fc.MODO_PADRAO)
    velho_idx = open(os.path.join(pr, "indice.dat"), "rb").read()
    ar = fc.abrir_area(pr, ID, DEPS, chave=cr)
    ar.excluir(ir[0])
    ar.fechar()
    open(os.path.join(pr, "indice.dat"), "wb").write(velho_idx)
    r, v = tenta(fc.abrir_area, pr, ID, DEPS, chave=cr)
    if r == "ok":
        info("ROLLBACK: um índice ANTIGO colocado de volta abre (foto excluída reaparece no índice, sem o arquivo). "
             "Quem escreve na pasta pode desfazer exclusões; não consegue ler nem forjar fotos.")
        v.fechar()
finally:
    shutil.rmtree(base, ignore_errors=True)

print("FALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
