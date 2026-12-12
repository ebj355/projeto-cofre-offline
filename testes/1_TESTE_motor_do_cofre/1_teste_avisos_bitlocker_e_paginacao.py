"""Avisos do disco do Windows: BitLocker desligado e arquivo de paginação não apagado ao desligar. Só LEEM o registro
(sem administrador, sem PowerShell); na dúvida (registro inacessível, não é Windows) não avisam nada."""
import os, sys, types, contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import cofre_senhas as c

FAL = []
def ok(cond, nome):
    """Registra uma verificação."""
    print(("  [OK] " if cond else "  [FALHOU] ") + nome)
    if not cond:
        FAL.append(nome)

REG = {}            # nome do valor -> número, ou exceção a levantar
def _abrir(*a):
    return contextlib.nullcontext(0)
def _ler(k, nome):
    v = REG.get(nome, FileNotFoundError())
    if isinstance(v, BaseException):
        raise v
    return (v, 4)
fake = types.SimpleNamespace(HKEY_LOCAL_MACHINE=1, OpenKey=_abrir, QueryValueEx=_ler)

print("== 1) fora do Windows: não sabe e não avisa")
c.EH_WINDOWS = False
ok(c.bitlocker_ligado() is None, "bitlocker_ligado() None")
ok(c.limpeza_paginacao_ligada() is None, "limpeza_paginacao_ligada() None")
ok(c.avisos_do_disco_windows() == [], "nenhum aviso")

print("== 2) BitLocker (BootStatus)")
sys.modules["winreg"] = fake; c.EH_WINDOWS = True
REG.clear(); REG["BootStatus"] = 1
ok(c.bitlocker_ligado() is True, "BootStatus=1: ligado")
REG["BootStatus"] = 0
ok(c.bitlocker_ligado() is False, "BootStatus=0: desligado")
REG["BootStatus"] = OSError("sem acesso")
ok(c.bitlocker_ligado() is None, "registro inacessível: None (não quebra)")

print("== 3) arquivo de paginação (ClearPageFileAtShutdown)")
REG.clear(); REG["ClearPageFileAtShutdown"] = 1
ok(c.limpeza_paginacao_ligada() is True, "valor 1: apaga ao desligar")
REG["ClearPageFileAtShutdown"] = 0
ok(c.limpeza_paginacao_ligada() is False, "valor 0: não apaga")
REG.clear()
ok(c.limpeza_paginacao_ligada() is False, "chave abre mas o valor não existe: não apaga (padrão do Windows)")

print("== 4) lista de avisos")
REG.clear(); REG.update(BootStatus=0, ClearPageFileAtShutdown=0)
chaves = [a[0] for a in c.avisos_do_disco_windows()]
ok(chaves == ["bitlocker", "paginacao"], f"sem BitLocker e sem limpeza: os dois avisos ({chaves})")
REG.update(BootStatus=1, ClearPageFileAtShutdown=0)
ok([a[0] for a in c.avisos_do_disco_windows()] == [], "com BitLocker ligado: nenhum aviso (paginação já cifrada)")
REG.update(BootStatus=0, ClearPageFileAtShutdown=1)
ok([a[0] for a in c.avisos_do_disco_windows()] == ["bitlocker"], "sem BitLocker mas limpando a paginação: só o do BitLocker")
REG.clear(); REG.update(BootStatus=OSError("x"), ClearPageFileAtShutdown=OSError("x"))
ok(c.avisos_do_disco_windows() == [], "registro ilegível: nada (nunca alarma por dúvida)")
REG.update(BootStatus=OSError("x"), ClearPageFileAtShutdown=0)
ok([a[0] for a in c.avisos_do_disco_windows()] == ["paginacao"], "só a paginação sabida e BitLocker desconhecido: avisa a paginação")

print("== 5) textos")
ok("BitLocker" in c.AVISO_BITLOCKER and "chave de recuperação" in c.AVISO_BITLOCKER, "aviso do BitLocker diz o que fazer")
ok("pagefile.sys" in c.AVISO_PAGINACAO and "limpar arquivo de paginação" in c.AVISO_PAGINACAO, "aviso da paginação diz o que fazer")
c.EH_WINDOWS = False

print("\nFALHAS:", len(FAL))
for f in FAL:
    print("  -", f)
sys.exit(1 if FAL else 0)
