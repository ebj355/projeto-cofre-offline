"""Bateria: ISCA (honeypot) anti-engenharia-reversa. Uso: python3.12 1_teste_iscas.py /caminho/pasta_do_cofre

Confirma que a isca `_desbloquear_recuperacao_tecnica` existe só como chamariz: o fluxo real (criar/abrir/salvar/
confere_senha e operações comuns) NUNCA a chama, ela SEMPRE devolve False (nunca autoriza nada) e nunca dispara
autodestruição (a autodestruição continua só por tentativas de senha). Também confere que ela fica alcançável
(para o compilador não a remover do .exe)."""
import os, sys, tempfile
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import cofre_senhas as c

W = tempfile.mkdtemp(prefix="cofre_iscas_")
P = os.path.join(W, "alvo.dat")
SENHA = "cavalo azul come pizza na chuva"
SENHA_ERRADA = "errada nao bate com nada aqui"
falhas = []


def ok(cond, nome):
    print(("  [OK]   " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


# A isca existe e esta alcancavel (anti-remocao pelo compilador).
ok(hasattr(c, "_desbloquear_recuperacao_tecnica"), "a isca _desbloquear_recuperacao_tecnica existe no modulo")
ok(getattr(c, "_ISCAS_ANTI_RE", ()) and c._desbloquear_recuperacao_tecnica in c._ISCAS_ANTI_RE,
   "a isca esta referenciada em _ISCAS_ANTI_RE (nao some na compilacao)")

# Zera o contador e exercita TODO o fluxo real; o contador tem de continuar 0 no fim.
c._ISCA_ACIONADA = 0
v = c.Cofre.criar(P, SENHA, 5, 0, "alto")
v.registros.append({"id": "1", "servico": "Banco", "login": "joao", "senha": "x", "pin": "1", "notas": ""})
v.salvar()
chave = v.chave_gerada

va = c.Cofre.abrir(P, senha=SENHA)
ok(va.confere_senha(SENHA) is True, "confere_senha aceita a senha certa (fluxo real)")
ok(va.confere_senha(SENHA_ERRADA) is False, "confere_senha recusa a senha errada (fluxo real)")
with va.transacao():
    va.registros.append({"id": "2", "servico": "Email", "login": "a", "senha": "b", "pin": "", "notas": ""})
c.Cofre.abrir(P, chave=chave)                      # abrir pela chave de acesso (por ultimo: so abre, nao grava depois)

ok(c._ISCA_ACIONADA == 0, f"o fluxo real NUNCA tocou a isca (contador={c._ISCA_ACIONADA}, esperado 0)")

# Chamando a isca diretamente: sempre False, para qualquer entrada, e nunca autoriza.
antes = c._ISCA_ACIONADA
resultados = [c._desbloquear_recuperacao_tecnica(x) for x in (None, "", "qualquer", "123456", chave, SENHA)]
ok(all(r is False for r in resultados), f"a isca devolve sempre False (resultados={resultados})")
ok(c._ISCA_ACIONADA == antes + len(resultados),
   f"cada chamada da isca e contabilizada (contador={c._ISCA_ACIONADA}, esperado {antes + len(resultados)})")

for x in (P, P + ".tmp", P + ".diag", P + ".frase"):
    if os.path.exists(x):
        os.remove(x)
print("\n" + ("TODOS OS TESTES PASSARAM" if not falhas else f"FALHAS: {falhas}"))
sys.exit(1 if falhas else 0)
