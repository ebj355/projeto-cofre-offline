"""Área de fotos ligada ao cofre (ETAPA 3 do PLANO_AREA_DE_FOTOS.md), sem tela.

Cobre: criar nos dois modos (chave dentro do cofre ou senha própria + código de recuperação), adicionar uma foto
limpa pelo processo separado e ler de volta depois de fechar e reabrir o cofre, senha das fotos errada (não apaga
nada, só faz esperar e a espera cresce), código de recuperação, trocar de modo nos dois sentidos, bloquear/fechar o
cofre tranca as fotos, pasta de fotos de OUTRO cofre não é aceita, autodestruição apaga a pasta de fotos.
Usa só cofres de teste em pasta temporária (nunca o seu cofre).
"""
import io
import os
import shutil
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)

import cofre_senhas as c  # noqa: E402
import fotos_cofre as fc  # noqa: E402
import fotos_validador as fv  # noqa: E402
from PIL import Image  # noqa: E402

falhas = []
SENHA = "frase de teste das fotos 2026 bem longa"  # pragma: allowlist secret  (senha falsa do teste)
SENHA_FOTOS = "outra frase so das fotos 777"  # pragma: allowlist secret  (senha falsa do teste)
CUSTO = (1, 64, 1)                                    # Argon2id mínimo: só para o teste ser rápido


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
        print(f"         (levantou {type(e).__name__}: {e})")
    return False


def foto_limpa():
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (10, 120, 200)).save(buf, "JPEG")
    r = fv.validar_e_reconstruir(buf.getvalue())
    return r


tmp = tempfile.mkdtemp(prefix="fotos_no_cofre_")
try:
    print("1) Modo padrão: chave guardada dentro do cofre")
    p1 = os.path.join(tmp, "a.dat")
    v = c.Cofre.criar(p1, SENHA, 5, c.MODO_OU, "alto")
    ok(v.fotos_info() is None and not v.fotos_existe(), "cofre novo não tem área de fotos")
    area, cod = v.fotos_criar(fc.MODO_PADRAO, custo=CUSTO)
    ok(cod is None and v.fotos_existe() and os.path.isdir(c.pasta_fotos(p1)), "área criada em <cofre>.fotos")
    ok(not v.fotos_usa_senha_propria() and v.fotos_info().get("chave"), "chave guardada no cofre (cifrada)")
    r = foto_limpa()
    id1 = area.adicionar(r["dados"], "praia.jpg", miniatura=r["miniatura"])
    v.fechar()
    ok(levanta(fc.ErroAreaFechada, area.listar), "fechar o cofre tranca a área de fotos")
    v = c.Cofre.abrir(p1, senha=SENHA)
    a2 = v.fotos_abrir()
    ok(a2.ler(id1) == r["dados"] and a2.listar()[0]["nome"] == "praia.jpg", "reabrir o cofre: foto volta igual")

    print("2) Trocar para senha própria (camada extra) e voltar")
    codigo = v.fotos_para_senha_propria(SENHA_FOTOS)
    ok(isinstance(codigo, str) and v.fotos_usa_senha_propria() and "chave" not in v.fotos_info(),
       "padrão -> camada extra: chave saiu do cofre e há código de recuperação")
    v.fechar()
    v = c.Cofre.abrir(p1, senha=SENHA)
    ok(levanta(fc.ErroModo, v.fotos_abrir), "sem a senha das fotos não abre")
    a3 = v.fotos_abrir(senha=SENHA_FOTOS)
    ok(a3.ler(id1) == r["dados"], "com a senha das fotos abre")
    v.fotos_para_chave_do_cofre(SENHA_FOTOS)
    v.fechar()
    v = c.Cofre.abrir(p1, senha=SENHA)
    ok(not v.fotos_usa_senha_propria() and v.fotos_abrir().ler(id1) == r["dados"],
       "camada extra -> padrão: abre de novo só com o cofre")
    v.fechar()

    print("3) Camada extra desde o início: senha errada só faz esperar")
    p2 = os.path.join(tmp, "b.dat")
    v = c.Cofre.criar(p2, SENHA, 5, c.MODO_OU, "alto")
    area, codigo = v.fotos_criar(fc.MODO_EXTRA, senha=SENHA_FOTOS, custo=CUSTO)
    id2 = area.adicionar(r["dados"], "doc.jpg")
    v.fechar()
    v = c.Cofre.abrir(p2, senha=SENHA)
    ok(levanta(fc.ErroChaveErrada, v.fotos_abrir, senha="senha errada"), "senha das fotos errada recusada")
    ok(levanta(c.FotosEspere, v.fotos_abrir, senha=SENHA_FOTOS), "logo depois: pede para esperar (mesmo certa)")
    v._fotos_bloqueado_ate = 0.0
    levanta(fc.ErroChaveErrada, v.fotos_abrir, senha="errada de novo")
    espera = v._fotos_bloqueado_ate - time.monotonic()
    ok(3 < espera <= 4.1, f"a espera cresce (2 s, depois 4 s; agora {espera:.1f} s)")
    v._fotos_bloqueado_ate = 0.0
    ok(os.path.isfile(os.path.join(c.pasta_fotos(p2), fc.NOME_INDICE)) and v.fotos_abrir(senha=SENHA_FOTOS).ler(id2)
       == r["dados"], "nada foi apagado: a senha certa abre e a foto está lá")
    v.fechar_fotos()
    ok(v.fotos_abrir(codigo=codigo).ler(id2) == r["dados"], "código de recuperação abre")
    v.fechar()

    print("3b) Dois de dois e índice antigo")
    v = c.Cofre.abrir(p2, senha=SENHA)
    info = v.fotos_info()
    ok("segredo" in info and "chave" not in info, "camada extra: o cofre guarda o SEGREDO, não a chave")
    ok(levanta(fc.ErroModo, fc.abrir_area, c.pasta_fotos(p2), bytes.fromhex(info["id"]), c._deps_fotos(),
               senha=SENHA_FOTOS), "pasta copiada sem o cofre: a senha das fotos sozinha não abre")
    v._fotos_bloqueado_ate = 0.0
    area = v.fotos_abrir(senha=SENHA_FOTOS)
    ok(not area.indice_antigo and v.fotos_info()["seq"] == area.seq, "contador do índice registrado no cofre")
    copia_velha = open(os.path.join(c.pasta_fotos(p2), fc.NOME_INDICE), "rb").read()
    area.adicionar(r["dados"], "nova.jpg")
    ok(v.fotos_info()["seq"] == area.seq, "cada gravação do índice atualiza o contador no cofre")
    v.fechar()
    open(os.path.join(c.pasta_fotos(p2), fc.NOME_INDICE), "wb").write(copia_velha)   # alguém volta a cópia antiga
    v = c.Cofre.abrir(p2, senha=SENHA)
    ok(v.fotos_abrir(senha=SENHA_FOTOS).indice_antigo, "índice antigo (volta de cópia) é detectado e avisado")
    v.fechar()

    print("3c) Caminho de rede e arquivo que não é comum")
    ok(c.caminho_de_rede(r"\\servidor\pasta\foto.jpg") and c.caminho_de_rede("//servidor/foto.jpg"),
       "caminho de rede reconhecido")
    ok(levanta(OSError, c.ler_arquivo_comum, r"\\servidor\pasta\foto.jpg", 100), "arquivo em pasta de rede recusado")
    ok(levanta(OSError, c.ler_arquivo_comum, tmp, 100), "pasta no lugar de arquivo recusada")
    alvo = os.path.join(tmp, "alvo.bin")
    open(alvo, "wb").write(b"x" * 50)
    ok(len(c.ler_arquivo_comum(alvo, 10)) == 11, "leitura com teto (lê no máximo o limite + 1)")
    if hasattr(os, "symlink"):
        try:
            os.symlink(alvo, os.path.join(tmp, "atalho.bin"))
            ok(levanta(OSError, c.ler_arquivo_comum, os.path.join(tmp, "atalho.bin"), 100), "atalho (link) recusado")
        except OSError:
            pass

    print("4) Pasta de fotos de OUTRO cofre")
    p3 = os.path.join(tmp, "c.dat")
    v3 = c.Cofre.criar(p3, SENHA, 5, c.MODO_OU, "alto")
    shutil.copytree(c.pasta_fotos(p1), c.pasta_fotos(p3))
    ok(levanta(fc.ErroAreaInexistente, v3.fotos_abrir), "cofre sem área não adota a pasta copiada")
    ok(levanta(fc.ErroFotos, v3.fotos_criar, fc.MODO_PADRAO, custo=CUSTO), "não cria por cima da pasta de outro")
    v3.meta["fotos"] = {"id": os.urandom(16).hex(), "chave": c.base64.b64encode(os.urandom(32)).decode()}
    ok(levanta(fc.ErroOutroCofre, v3.fotos_abrir), "id diferente: recusa como área de outro cofre")
    v3.fechar()

    print("5) Autodestruição apaga a área de fotos")
    ok(os.path.isdir(c.pasta_fotos(p2)), "pasta de fotos existe antes (controle)")
    c.destruir(p2)
    ok(not os.path.exists(c.pasta_fotos(p2)) and not os.path.exists(p2), "destruir: cofre e pasta de fotos sumiram")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print()
if falhas:
    print(f"RESULTADO: {len(falhas)} FALHA(S): {falhas}")
    sys.exit(1)
print("TODOS OS TESTES PASSARAM")
