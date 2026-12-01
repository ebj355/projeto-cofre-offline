# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Etapa 2b: o Cofre usa ItemSelado/ListaSelada quando SEGREDOS_EM_RAM_LIGADO = True.
Colocar em testes/1_TESTE_motor_do_cofre/. Usa pasta temporária e dados falsos."""
import copy
import os
import sys

try:
    import pytest
except ImportError:                                       # o executor roda este arquivo como script: sem pytest não há teste
    print("[FALHOU] pytest não está instalado neste ambiente (o .bat da pasta 1 precisa instalá-lo de pacotes_NAO_MEXER\\).")
    sys.exit(1)

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import cofre_senhas as c  # noqa: E402

MESTRA = "senha-mestra-bem-longa-123"
NIVEL = min(c.NIVEIS, key=lambda k: c.NIVEIS[k][1])      # o mais leve, só para o teste ser rápido


def _novo(tmp_path, ligado, monkeypatch):
    monkeypatch.setattr(c, "SEGREDOS_EM_RAM_LIGADO", ligado)
    return c.Cofre.criar(str(tmp_path / "t.dat"), MESTRA, nivel=NIVEL)


def _item():
    return {"id": "a1", "servico": "Banco", "login": "ana", "senha": "S3nh@-secreta", "pin": "1234",
            "notas": "n", "codigos": "x\ny"}


def test_desligado_nada_muda(tmp_path, monkeypatch):
    cf = _novo(tmp_path, False, monkeypatch)
    cf.registros.append(_item())
    assert type(cf.registros) is list and type(cf.registros[0]) is dict
    cf.fechar()


def test_ligado_segredos_ficam_cifrados_na_ram(tmp_path, monkeypatch):
    cf = _novo(tmp_path, True, monkeypatch)
    cf.registros.append(_item())
    r = cf.registros[0]
    assert isinstance(r, c.ItemSelado)
    assert isinstance(dict.get(r, "senha"), bytes) and b"S3nh@" not in dict.get(r, "senha")
    assert r["senha"] == "S3nh@-secreta" and r["login"] == "ana"
    assert "S3nh@" not in repr(cf.registros)
    cf.fechar()


def test_ligado_salvar_e_reabrir(tmp_path, monkeypatch):
    cf = _novo(tmp_path, True, monkeypatch)
    with cf.transacao():
        cf.registros.append(_item())
    cf.fechar()
    cf2 = c.Cofre.abrir(str(tmp_path / "t.dat"), senha=MESTRA)
    r = cf2.registros[0]
    assert isinstance(cf2.registros, c.ListaSelada) and isinstance(dict.get(r, "senha"), bytes)
    assert (r["senha"], r["pin"], r["codigos"], r["login"]) == ("S3nh@-secreta", "1234", "x\ny", "ana")
    cf2.fechar()


def test_ligado_transacao_desfaz_se_falhar(tmp_path, monkeypatch):
    cf = _novo(tmp_path, True, monkeypatch)
    cf.registros.append(_item())
    with pytest.raises(RuntimeError):
        with cf.transacao():
            cf.registros[0]["senha"] = "mudou"
            cf.registros.append({"id": "a2", "servico": "X", "senha": "y-y-y"})
            raise RuntimeError("falha de propósito")
    assert len(cf.registros) == 1 and cf.registros[0]["senha"] == "S3nh@-secreta"
    cf.fechar()


def test_ligado_item_novo_e_fatia_tambem_cifram(tmp_path, monkeypatch):
    cf = _novo(tmp_path, True, monkeypatch)
    cf.registros.append(_item())
    backup = [dict(r) for r in cf.registros]
    cf.registros[:] = backup
    cf.registros.insert(0, {"id": "a9", "servico": "Z", "senha": "zzz-zzz"})
    cf.registros += [{"id": "a8", "servico": "W", "pin": "9999"}]
    assert all(isinstance(r, c.ItemSelado) for r in cf.registros)
    assert all(isinstance(dict.get(r, "senha", b""), bytes) for r in cf.registros)
    cp = copy.deepcopy(cf.registros)
    assert cp == cf.registros and cp is not cf.registros
    cf.fechar()


def test_ligado_fechar_esquece_a_chave(tmp_path, monkeypatch):
    cf = _novo(tmp_path, True, monkeypatch)
    cf.registros.append(_item())
    guardado = cf.registros[0]
    seg = cf._seg
    cf.fechar()
    assert cf.registros == [] and cf._seg is None
    with pytest.raises((RuntimeError, ValueError)):
        _ = guardado["senha"]
    assert seg._aead is None


def test_ligado_json_gravado_igual_ao_desligado(tmp_path, monkeypatch):
    import json
    saidas = []
    for ligado in (False, True):
        cf = _novo_isolado(tmp_path, ligado, monkeypatch)
        cf.registros.append(_item())
        saidas.append(json.loads(c._json_do_cofre(cf.registros, {"seq": 1}).rstrip(b"\0"))["itens"])
        cf.fechar()
    assert saidas[0] == saidas[1]


def _novo_isolado(tmp_path, ligado, monkeypatch):
    pasta = tmp_path / ("ligado" if ligado else "desligado")
    pasta.mkdir()
    monkeypatch.setattr(c, "SEGREDOS_EM_RAM_LIGADO", ligado)
    return c.Cofre.criar(str(pasta / "t.dat"), MESTRA, nivel=NIVEL)


def test_notas_ficam_cifradas_mas_continuam_legiveis(tmp_path, monkeypatch):
    cf = _novo_isolado(tmp_path, True, monkeypatch)
    cf.registros.append(_item())
    r = cf.registros[0]
    assert isinstance(dict.get(r, "notas"), bytes)
    assert r["notas"] == "n" and "notas" not in c.CAMPOS_SECRETOS      # na interface continua como antes
    assert c.tem_valor(r, "senha") and not c.tem_valor(r, "agencia")
    cf.fechar()


def test_auditoria_igual_com_item_selado(tmp_path, monkeypatch):
    base = [dict(id="1", servico="A", login="x", senha="abc12345"),
            dict(id="2", servico="B", login="y", senha="abc12345", pin="1234"),
            dict(id="3", servico="C", login="z", senha="Zq9!vT7#mKp2$Lw8")]
    cf = _novo_isolado(tmp_path, True, monkeypatch)
    cf.registros.extend(copy.deepcopy(base))
    plano = [(a[0]["id"], a[1], a[2], a[4]) for a in c.auditar_cofre(base)]
    selado = [(a[0]["id"], a[1], a[2], a[4]) for a in c.auditar_cofre(cf.registros)]
    assert plano == selado and plano
    cf.fechar()


def test_backup_da_importacao_continua_cifrado(tmp_path, monkeypatch):
    cf = _novo_isolado(tmp_path, True, monkeypatch)
    cf.registros.append(_item())
    backup = [r.copy() if isinstance(r, c.ItemSelado) else dict(r) for r in cf.registros]
    assert isinstance(dict.get(backup[0], "senha"), bytes)
    cf.registros[:] = backup
    assert cf.registros[0]["senha"] == "S3nh@-secreta"
    cf.fechar()


# ---- Etapa 4: chave da sessão protegida (CryptProtectMemory). No Linux usa-se uma proteção FALSA (XOR) só para
# ---- testar a lógica; a chamada real do Windows precisa ser conferida no Windows.
def _falsa(buf, proteger):
    import ctypes
    b = (ctypes.c_char * len(buf)).from_address(ctypes.addressof(buf))
    dados = bytearray(b.raw)
    for i in range(len(dados)):
        dados[i] ^= 0xAA
    ctypes.memmove(buf, bytes(dados), len(dados))
    return True


def test_chave_protegida_ida_e_volta(monkeypatch):
    monkeypatch.setattr(c, "_crypt_memoria", _falsa)
    seg = c.SegredosEmRAM()
    assert seg._protegida and seg._aead is None            # nenhuma cifra pronta guardada
    antes = bytes(seg._buf.raw)
    blob = seg.selar("segredo-ã", "i1", "senha")
    assert seg.abrir(blob, "i1", "senha") == "segredo-ã"
    assert bytes(seg._buf.raw) == antes                    # volta a ficar protegida depois de cada uso
    with pytest.raises(ValueError):
        seg.abrir(blob, "i1", "pin")                       # contexto trocado continua sendo detectado
    seg.fechar()
    assert bytes(seg._buf.raw) == bytes(32)                # fechar zera o buffer
    with pytest.raises(RuntimeError):
        seg.abrir(blob, "i1", "senha")


def test_sem_protecao_usa_o_jeito_antigo(monkeypatch):
    monkeypatch.setattr(c, "_crypt_memoria", lambda buf, proteger: False)
    seg = c.SegredosEmRAM()
    assert not seg._protegida and seg._aead is not None and bytes(seg._buf.raw) == bytes(32)
    assert seg.abrir(seg.selar("x-y-z", "i", "senha"), "i", "senha") == "x-y-z"
    seg.fechar()


def test_falha_ao_proteger_de_novo_encerra_a_sessao(monkeypatch):
    estado = {"n": 0}

    def quebra(buf, proteger):
        estado["n"] += 1
        return False if estado["n"] == 3 else _falsa(buf, proteger)    # 1=proteger (ok), 2=liberar (ok), 3=proteger (falha)
    monkeypatch.setattr(c, "_crypt_memoria", quebra)
    seg = c.SegredosEmRAM()
    with pytest.raises(RuntimeError):
        seg.selar("abc-def", "i", "senha")
    assert bytes(seg._buf.raw) == bytes(32)                # a chave não fica solta em claro
    with pytest.raises(RuntimeError):
        seg.selar("abc-def", "i", "senha")


def test_cofre_inteiro_com_chave_protegida(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "_crypt_memoria", _falsa)
    cf = _novo_isolado(tmp_path, True, monkeypatch)
    with cf.transacao():
        cf.registros.append(_item())
    cf.fechar()
    cf2 = c.Cofre.abrir(str(tmp_path / "ligado" / "t.dat"), senha=MESTRA)
    assert cf2.registros[0]["senha"] == "S3nh@-secreta" and cf2.registros[0]["notas"] == "n"
    cf2.fechar()


def test_ligado_por_padrao():
    assert c.SEGREDOS_EM_RAM_LIGADO is True


if __name__ == "__main__":
    # Rodado como script (é assim que o rodar_todos.py chama cada teste_*.py): sem isto o arquivo só definia as
    # funções e saía com código 0 sem testar nada. -p no:cacheprovider: não deixa .pytest_cache na pasta.
    codigo = pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider", "-p", "no:randomly"])
    print("TODOS OS TESTES PASSARAM" if codigo == 0 else "[FALHOU] pytest terminou com código %s" % codigo)
    sys.exit(int(codigo))
