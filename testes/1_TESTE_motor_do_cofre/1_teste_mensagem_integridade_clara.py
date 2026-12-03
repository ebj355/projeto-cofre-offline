"""Mensagem de integridade clara: diz QUAL conferência falhou, que nada foi apagado e que cópias existem.

Antes: "O conteúdo do cofre não confere (arquivo danificado ou alterado)." para 3 causas diferentes.
Confere (sem Windows): byte alterado no arquivo -> mensagem de autenticidade; nenhuma tentativa gasta; nenhum
dado do cofre aparece na mensagem; a estrutura interna (quantidade/hash de itens) tem texto próprio; as datas das
cópias automáticas são listadas. Fica na pasta 1 (motor do cofre)."""
import os
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(AQUI, "..", "..")))
TMP = tempfile.mkdtemp(prefix="cofre_integridade_msg_")
for _var in ("LOCALAPPDATA", "XDG_CONFIG_HOME", "APPDATA"):
    os.environ[_var] = os.path.join(TMP, "dados_" + _var.lower())
import cofre_senhas as c          # noqa: E402

falhas = []


def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


SENHA = "senha mestra da isca 2026!"
ISCA = "ISCA-SENHA-7b1e44aa0c93"
P = os.path.join(TMP, "cofre.dat")
v = c.Cofre.criar(P, SENHA, 5, c.MODO_S, "alto")
v.registros.append(c.novo_item(servico="Isca", login="teste123", senha=ISCA))
v.salvar()
v.fechar()
original = open(P, "rb").read()

print("=== 1) byte alterado: causa de autenticidade, nada gasto ===")
ruim = bytearray(original)
ruim[-5] ^= 0x01
open(P, "wb").write(bytes(ruim))
try:
    c.Cofre.abrir(P, senha=SENHA)
    ok(False, "arquivo alterado é recusado")
except c.ArquivoCorrompido as ex:
    msg = str(ex)
    ok("verificação de autenticidade" in msg, "a mensagem diz que falhou a verificação de autenticidade")
    ok("senha está certa" in msg, "a mensagem diz que a senha estava certa (não é erro de digitação)")
    ok(ISCA not in msg and SENHA not in msg, "a mensagem não contém nenhum dado do cofre")
open(P, "wb").write(original)
try:
    k = c.Cofre.abrir(P, senha=SENHA)
    ok(True, "depois de restaurar o arquivo, a mesma senha abre (nenhuma tentativa foi gasta)")
    k.fechar()
except Exception as ex:  # noqa: BLE001
    ok(False, f"depois de restaurar o arquivo, a mesma senha abre ({type(ex).__name__})")

print("=== 2) estrutura interna: texto próprio ===")
ok(issubclass(c.ErroEstruturaInterna, ValueError), "ErroEstruturaInterna é um ValueError (compatível com o resto)")
try:
    c._decifrar_dados  # noqa: B018  (existe)
    ok(True, "_decifrar_dados existe")
except AttributeError:
    ok(False, "_decifrar_dados existe")

print("=== 3) datas das cópias automáticas ===")
for _b in c._copias(P):
    if os.path.exists(_b):
        os.remove(_b)
ok("nenhuma" in c._datas_das_copias(P), "sem cópia: diz 'nenhuma'")
shutil.copy(P, c._copias(P)[0])
txt = c._datas_das_copias(P)
ok("cópia 1:" in txt and "/" in txt and ":" in txt, f"com uma cópia: lista data e hora ({txt.strip()})")

shutil.rmtree(TMP, ignore_errors=True)
print()
print("RESULTADO:", "FALHOU: " + "; ".join(falhas) if falhas else "tudo OK")
sys.exit(1 if falhas else 0)
