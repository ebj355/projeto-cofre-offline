"""Checagem de vazamento com ISCAS, ATRASO e MARCA de "já checada" (melhoria pedida pelo usuário, 2026-12-08):
1) `hibp_verificar` mistura consultas falsas (iscas) às de verdade -- confere que elas NUNCA entram no resultado
   e que todas (reais + iscas) realmente são baixadas, embaralhadas.
2) `cancelar()` interrompe o laço cedo, isca ou real.
3) `_hibp_gerar_iscas` nunca sorteia um prefixo que já é de verdade.
4) A marca de "já checada" (`_hibp_<campo>` no item) é só um campo extra (como `id`): sobrevive a `_sanear_itens`
   sem mudar o formato do arquivo nem precisar de chave nova.
Não usa a rede: `baixar` é uma função falsa."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
import cofre_senhas as c
f = []
def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome); f.append(bool(cond))

BASE = {
    "AAAAA": "SUF1REAL1234567890123456789012345:3\nFFFF0:0\n",
    "BBBBB": "SUF2REAL1234567890123456789012345:7\n",
}
chamadas = []
def baixar_falso(pre, timeout=15):
    chamadas.append(pre)
    if pre not in BASE:
        return "LIXO0000000000000000000000000000000:0\n"      # isca: nunca bate com sufixo nenhum
    return BASE[pre]

pedidos = [(("ServicoA", "Senha"), "AAAAA", "SUF1REAL1234567890123456789012345"),
           (("ServicoB", "Senha"), "BBBBB", "SUF2REAL1234567890123456789012345")]

# 1) iscas nunca colidem com prefixos reais
iscas = c._hibp_gerar_iscas(["AAAAA", "BBBBB"], 5)
ok(len(iscas) == 5 and all(p not in ("AAAAA", "BBBBB") for p in iscas), "iscas geradas sem colidir com prefixos reais")

# 2) resultado correto e iscas descartadas
achados = c.hibp_verificar(pedidos, baixar=baixar_falso, iscas=iscas, atraso=(0, 0))
ok(achados == [(("ServicoB", "Senha"), 7), (("ServicoA", "Senha"), 3)], f"achados corretos e ordenados: {achados}")
ok(set(chamadas) == set(["AAAAA", "BBBBB"] + iscas), "todas as consultas (reais + iscas) foram baixadas")
ok(len(chamadas) == 2 + len(iscas), f"nenhuma consulta a mais nem a menos ({len(chamadas)})")

# 3) uma isca que falha (erro de rede) não derruba a checagem real
def baixar_isca_falha(pre, timeout=15):
    if pre not in BASE:
        raise OSError("isca falhou de propósito")
    return BASE[pre]
achados_b = c.hibp_verificar(pedidos, baixar=baixar_isca_falha, iscas=iscas, atraso=(0, 0))
ok(achados_b == achados, "isca que falha não atrapalha o resultado real")

# 4) cancelar() para o laço cedo
chamadas.clear()
c.hibp_verificar(pedidos, baixar=baixar_falso, iscas=iscas, atraso=(0, 0), cancelar=lambda: len(chamadas) >= 2)
ok(len(chamadas) <= 3, f"cancelar() interrompe rápido (chamou {len(chamadas)}x)")

# 5) a marca de "já checada" é um campo extra comum, sobrevive a _sanear_itens sem virar outra coisa
item = c.novo_item(servico="Banco", senha="trocar-123")
item["_hibp_senha"] = c.hashlib.sha256(b"trocar-123").hexdigest() + "|2026-12-08 10:00"
antes = dict(item)
corrigidos = c._sanear_itens([item])
ok(corrigidos == 0, "item válido não é 'corrigido' por causa do campo extra")
ok(item["_hibp_senha"] == antes["_hibp_senha"], "a marca de checagem não é alterada por _sanear_itens")

print("FALHAS:", [i for i, v in enumerate(f) if not v])
print("TODOS OS TESTES PASSARAM" if all(f) else "HOUVE FALHAS")
sys.exit(0 if all(f) else 1)
