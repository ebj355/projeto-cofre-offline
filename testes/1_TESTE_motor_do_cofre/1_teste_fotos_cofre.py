"""Teste da ETAPA 1 da área de fotos (fotos_cofre.py): sem tela, sem Pillow, com os dois modos.

Cobre: criar/abrir nos dois modos, chave/senha/código errados, troca de senha, troca de modo, código novo,
índice com cópias (bak), foto adulterada/trocada/sumida, limites, tipo pelo conteúdo, outro cofre, área fechada.
As dependências do cofre entram por `Dependencias`; aqui usamos versões leves (Argon2id com custo mínimo).
"""
import base64
import hashlib
import os
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)

import fotos_cofre as fc  # noqa: E402
from argon2.low_level import Type, hash_secret_raw  # noqa: E402

falhas = []


def ok(cond, nome):
    print(("[OK]     " if cond else "[FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


def levanta(exc, f, *a, **k):
    try:
        f(*a, **k)
    except exc:
        return True
    except Exception as e:  # noqa: BLE001
        print("   exceção inesperada:", type(e).__name__, e)
        return False
    return False


def derivar(senha, sal, t, m, p):
    return hash_secret_raw(senha.encode("utf-8"), sal, t, m, p, 32, Type.ID)


def gravar(caminho, dados):
    tmp = caminho + ".tmp"
    with open(tmp, "wb") as f:
        f.write(dados)
    os.replace(tmp, caminho)


def nova_chave():
    b = os.urandom(32)
    return b, base64.b32encode(b).decode().rstrip("=")


def ler_chave(codigo):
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


def jpeg(n=3000):
    return b"\xff\xd8\xff\xe0" + os.urandom(n)


def png(n=2000):
    return b"\x89PNG\r\n\x1a\n" + os.urandom(n)


def webp(n=2000):
    return b"RIFF" + b"\x00\x00\x00\x00" + b"WEBP" + os.urandom(n)


base = tempfile.mkdtemp(prefix="fotos_")
try:
    # ---------------- tipo pelo conteúdo ----------------
    ok(fc.tipo_pelo_conteudo(jpeg()) == "jpeg" and fc.tipo_pelo_conteudo(png()) == "png"
       and fc.tipo_pelo_conteudo(webp()) == "webp", "tipo pelo conteúdo: jpeg/png/webp")
    ok(fc.tipo_pelo_conteudo(b"GIF89a....") is None and fc.tipo_pelo_conteudo(b"") is None, "tipo desconhecido -> None")

    # ---------------- modo padrão ----------------
    p1 = os.path.join(base, "padrao")
    area, cod = fc.criar_area(p1, ID, DEPS, fc.MODO_PADRAO)
    ok(cod is None, "padrão: sem código de recuperação")
    chave = area.chave_para_guardar()
    ok(len(chave) == 32, "padrão: chave de 32 bytes")
    f1, f2, f3 = jpeg(), png(), webp()
    i1 = area.adicionar(f1, "ferias.jpg", miniatura=b"mini1")
    i2 = area.adicionar(f2, "tela\x00.png")
    i3 = area.adicionar(f3, "x.webp")
    ok(area.ler(i1) == f1 and area.ler(i2) == f2 and area.ler(i3) == f3, "padrão: ida e volta das 3 fotos")
    lst = area.listar()
    ok(len(lst) == 3 and lst[0]["tem_mini"] and not lst[1]["tem_mini"] and lst[1]["nome"] == "tela.png",
       "listar: só metadados e nome limpo")
    ok(area.miniatura(i1) == b"mini1" and area.miniatura(i2) == b"", "miniatura vem do arquivo próprio .mini")
    ok(os.path.isfile(os.path.join(p1, i1 + ".mini")) and not os.path.exists(os.path.join(p1, i2 + ".mini")),
       "miniatura em arquivo separado (<id>.mini), só quando existe")
    ok(area.seq >= 4, f"contador do índice sobe a cada gravação (seq={area.seq})")
    ok(area.total_bytes() == len(f1) + len(f2) + len(f3), "total_bytes")
    arq = os.path.join(p1, i1 + ".foto")
    ok(f1[4:40] not in open(arq, "rb").read(), "arquivo da foto não contém o conteúdo em claro")
    ok(os.path.exists(os.path.join(p1, "indice.dat")), "índice existe")
    area.fechar()
    ok(levanta(fc.ErroAreaFechada, area.listar), "área fechada recusa operações")

    ok(levanta(fc.ErroChaveErrada, fc.abrir_area, p1, ID, DEPS, chave=os.urandom(32)), "padrão: chave errada")
    ok(levanta(fc.ErroModo, fc.abrir_area, p1, ID, DEPS), "padrão: sem chave -> ErroModo")
    ok(levanta(fc.ErroOutroCofre, fc.abrir_area, p1, os.urandom(16), DEPS, chave=chave), "outro cofre recusado")
    a = fc.abrir_area(p1, ID, DEPS, chave=chave)
    ok(len(a.listar()) == 3 and a.ler(i2) == f2 and a.restaurado_de is None, "padrão: reabre com a chave certa")

    # limites e validações
    ok(levanta(fc.ErroFotoInvalida, a.adicionar, b"GIF89a" + bytes(100), "g"), "recusa GIF")
    ok(levanta(fc.ErroFotoInvalida, a.adicionar, b"", "v"), "recusa vazio")
    ok(levanta(fc.ErroLimite, a.adicionar, b"\xff\xd8\xff" + bytes(fc.MAX_FOTO), "grande"), "recusa > 25 MB")
    ok(levanta(fc.ErroFotoInvalida, a.adicionar, jpeg(), "m", miniatura=bytes(fc.MAX_MINIATURA + 1)), "recusa miniatura grande")
    ok(levanta(fc.ErroFotoInexistente, a.ler, "00" * 16), "foto inexistente")
    ok(levanta(fc.ErroFotoInexistente, a.ler, "../../etc/passwd"), "id malformado recusado (sem path traversal)")
    ok(levanta(fc.ErroModo, a.trocar_senha, "a", "b"), "trocar_senha no padrão -> ErroModo")

    # adulteração de foto
    dados = bytearray(open(arq, "rb").read())
    dados[-5] ^= 1
    open(arq, "wb").write(bytes(dados))
    ok(levanta(fc.ErroArquivoAdulterado, a.ler, i1), "foto adulterada detectada")
    dados[-5] ^= 1
    open(arq, "wb").write(bytes(dados))
    ok(a.ler(i1) == f1, "foto restaurada volta a abrir")
    # troca de arquivos entre duas fotos
    arq2 = os.path.join(p1, i2 + ".foto")
    c1, c2 = open(arq, "rb").read(), open(arq2, "rb").read()
    open(arq, "wb").write(c2)
    ok(levanta(fc.ErroArquivoAdulterado, a.ler, i1), "foto trocada por outra detectada")
    open(arq, "wb").write(c1)
    os.remove(arq)
    ok(levanta(fc.ErroArquivoAdulterado, a.ler, i1), "foto sumida detectada")
    open(arq, "wb").write(c1)

    # excluir
    a.excluir(i3)
    ok(len(a.listar()) == 2 and not os.path.exists(os.path.join(p1, i3 + ".foto")), "excluir remove do índice e do disco")
    ix = a.adicionar(jpeg(), "mx.jpg", miniatura=b"mm")
    ok(os.path.exists(os.path.join(p1, ix + ".mini")), "foto com miniatura: .mini gravado (controle)")
    a.excluir(ix)
    ok(not os.path.exists(os.path.join(p1, ix + ".mini")) and not os.path.exists(os.path.join(p1, ix + ".foto")),
       "excluir apaga a foto E a miniatura")
    a.fechar()
    a = fc.abrir_area(p1, ID, DEPS, chave=chave)
    ok(len(a.listar()) == 2, "exclusão persistida")

    # índice: cópias
    ok(all(os.path.exists(os.path.join(p1, f"indice.dat.bak{i}")) for i in (1, 2, 3)), "cópias bak1..3 existem")
    a.fechar()
    principal = os.path.join(p1, "indice.dat")
    b = bytearray(open(principal, "rb").read())
    b[len(b) // 2] ^= 0xFF
    open(principal, "wb").write(bytes(b))
    a = fc.abrir_area(p1, ID, DEPS, chave=chave)
    ok(a.restaurado_de == "indice.dat.bak1" and len(a.listar()) >= 2, "índice estragado -> restaura de bak1")
    a.fechar()
    for i in (1, 2, 3):
        open(f"{principal}.bak{i}", "wb").write(b"lixo")
    open(principal, "wb").write(b"lixo")
    ok(levanta((fc.ErroIndiceCorrompido, fc.ErroFormato), fc.abrir_area, p1, ID, DEPS, chave=chave), "tudo estragado -> erro")
    ok(levanta(fc.ErroAreaInexistente, fc.abrir_area, os.path.join(base, "nada"), ID, DEPS, chave=chave), "área inexistente")
    ok(levanta(fc.ErroFotos, fc.criar_area, p1, ID, DEPS, fc.MODO_PADRAO), "criar sobre área existente")

    # ---------------- modo camada extra ----------------
    p2 = os.path.join(base, "extra")
    ok(levanta(fc.ErroFotoInvalida, fc.criar_area, os.path.join(base, "e0"), ID, DEPS, fc.MODO_EXTRA, ""), "senha vazia recusada")
    area, codigo = fc.criar_area(p2, ID, DEPS, fc.MODO_EXTRA, "senha-das-fotos", CUSTO)
    ok(isinstance(codigo, str) and codigo, "extra: devolve código de recuperação")
    ok(levanta(fc.ErroModo, area.chave_para_guardar), "extra: chave não sai")
    e1 = area.adicionar(jpeg(), "a.jpg")
    original = area.ler(e1)
    area.fechar()
    ok(levanta(fc.ErroChaveErrada, fc.abrir_area, p2, ID, DEPS, senha="errada"), "extra: senha errada")
    ok(levanta(fc.ErroChaveErrada, fc.abrir_area, p2, ID, DEPS, codigo=nova_chave()[1]), "extra: código errado")
    ok(levanta(fc.ErroModo, fc.abrir_area, p2, ID, DEPS), "extra: sem credencial -> ErroModo")
    ok(levanta(fc.ErroModo, _abrir_sem_seg, p2, ID, DEPS, senha="senha-das-fotos"),
       "dois de dois: a senha certa SEM o segredo do cofre não abre (copiar só a pasta não basta)")
    ok(levanta(fc.ErroChaveErrada, _abrir_sem_seg, p2, ID, DEPS, senha="senha-das-fotos", segredo=os.urandom(32)),
       "dois de dois: a senha certa com o segredo de OUTRO cofre não abre")
    ok(_abrir_sem_seg(p2, ID, DEPS, codigo=codigo).ler(e1) == original,
       "o código de recuperação (160 bits, em papel) abre sozinho, sem o cofre")
    a = fc.abrir_area(p2, ID, DEPS, senha="senha-das-fotos")
    ok(a.ler(e1) == original, "extra: abre com a senha")
    a.fechar()
    a = fc.abrir_area(p2, ID, DEPS, codigo=codigo)
    ok(a.ler(e1) == original, "extra: abre com o código de recuperação")

    # troca de senha: fotos não recifradas, código segue valendo
    arq_e = os.path.join(p2, e1 + ".foto")
    h_antes = hashlib.sha256(open(arq_e, "rb").read()).hexdigest()
    ok(levanta(fc.ErroChaveErrada, a.trocar_senha, "errada", "nova"), "trocar senha: atual errada")
    a.trocar_senha("senha-das-fotos", "senha-nova")
    a.fechar()
    ok(hashlib.sha256(open(arq_e, "rb").read()).hexdigest() == h_antes, "troca de senha não mexe nas fotos")
    ok(levanta(fc.ErroChaveErrada, fc.abrir_area, p2, ID, DEPS, senha="senha-das-fotos"), "senha antiga deixa de valer")
    a = fc.abrir_area(p2, ID, DEPS, senha="senha-nova")
    ok(a.ler(e1) == original, "senha nova abre")
    a.fechar()
    a = fc.abrir_area(p2, ID, DEPS, codigo=codigo)
    ok(a.ler(e1) == original, "código antigo continua valendo após trocar a senha")

    # código novo
    cod2 = a.novo_codigo_recuperacao("senha-nova")
    a.fechar()
    ok(levanta(fc.ErroChaveErrada, fc.abrir_area, p2, ID, DEPS, codigo=codigo), "código antigo deixa de valer")
    a = fc.abrir_area(p2, ID, DEPS, codigo=cod2)
    ok(a.ler(e1) == original, "código novo abre")

    # extra -> padrão
    ok(levanta(fc.ErroChaveErrada, a.para_modo_padrao, "errada"), "para_modo_padrao: senha errada")
    k = a.para_modo_padrao("senha-nova")
    ok(len(k) == 32 and a.modo == fc.MODO_PADRAO, "extra -> padrão devolve chave")
    a.fechar()
    ok(levanta(fc.ErroModo, fc.abrir_area, p2, ID, DEPS, senha="senha-nova"), "senha não abre mais (área voltou ao padrão)")
    a = fc.abrir_area(p2, ID, DEPS, chave=k)
    ok(a.ler(e1) == original, "depois de voltar ao padrão abre com a chave")
    # padrão -> extra
    c3 = a.para_modo_extra("outra-senha")
    ok(a.modo == fc.MODO_EXTRA and c3, "padrão -> extra devolve código")
    ok(levanta(fc.ErroModo, a.para_modo_extra, "x"), "já está no extra")
    a.fechar()
    a = fc.abrir_area(p2, ID, DEPS, senha="outra-senha")
    ok(a.ler(e1) == original, "extra novamente: abre com a senha")
    a.adicionar(png(), "b.png")   # garante que bak1 já está no modo extra com a mesma senha
    a.fechar()
    # cabeçalho adulterado
    ind = os.path.join(p2, "indice.dat")
    b = bytearray(open(ind, "rb").read())
    b[12] ^= 1
    open(ind, "wb").write(bytes(b))
    a = fc.abrir_area(p2, ID, DEPS, senha="outra-senha")
    ok(a.restaurado_de is not None, "cabeçalho adulterado cai na cópia (não aceita o adulterado)")
    a.fechar()
finally:
    shutil.rmtree(base, ignore_errors=True)

print("FALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
