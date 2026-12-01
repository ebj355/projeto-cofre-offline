# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""zerar_objeto() apaga da memória também textos COM ACENTO (ç, ã, é), ideogramas e emoji -- antes só apagava ASCII e
uma senha como "coração-azul" ficava inteira na RAM depois de fechar o cofre. Confere também que nunca escreve em
texto compartilhado (curto ou "internado" pelo Python)."""
import os, sys
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
import cofre_senhas as c
f = []
def ok(cond, nome): print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))
if not hasattr(sys, "_is_interned") or sys.flags.dev_mode:
    print("  [PULADO] precisa de CPython 3.13+ fora do modo de desenvolvimento (sys._is_interned)")
    sys.exit(0)
for rotulo, base in (("acentos (1 byte por letra)", "coração-azul-ÉÇ"), ("ideogramas (2 bytes)", "senha中文密码"),
                     ("emoji (4 bytes)", "chave😀forte"), ("ASCII", "senha-simples-123")):
    s = "".join(list(base))                   # objeto novo, só deste teste
    ok(c.zerar_objeto(s, permitir_compartilhado=True) and set(s) == {"\0"}, f"{rotulo}: texto apagado (só zeros)")
curto = "é"
ok(not c.zerar_objeto(curto, permitir_compartilhado=True) and curto == "é", "texto de 1 letra (compartilhado) não é tocado")
internado = sys.intern("".join(["ação", "Interna"]))
ok(not c.zerar_objeto(internado, permitir_compartilhado=True) and internado == "açãoInterna", "texto internado não é tocado")
b = bytes(range(1, 40))
ok(c.zerar_objeto(b, permitir_compartilhado=True) and b == bytes(39), "bytes continuam sendo apagados")
print("FALHAS:", [i for i, x in enumerate(f) if not x])
print("TODOS OS TESTES PASSARAM" if all(f) else "HOUVE FALHAS")
sys.exit(0 if all(f) else 1)
