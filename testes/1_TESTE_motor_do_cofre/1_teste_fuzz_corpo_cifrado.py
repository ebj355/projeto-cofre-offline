"""FUZZING DO CORPO CIFRADO (achado do red team, 2026-12-08): o `1_teste_fuzz_cabecalho.py` já troca CADA byte do
cabeçalho e da seção FIDO; este arquivo faz o mesmo com o CORPO (os dados cifrados em si: a cascata ChaCha20
dentro de AES-GCM) e com a etiqueta final do AES-GCM, que antes só tinham amostras pontuais (`1_teste_red_team.py`
testava só 2 posições). Com a SENHA CERTA e 1 bit trocado em CADA posição do corpo, confere que o programa:
  1) NUNCA abre com dado adulterado (a cascata teria de falhar);
  2) NUNCA destrói nada nem gasta tentativa que não devolve (senha certa = tentativa devolvida, documentado em
     Cofre.abrir: "Senha/chave CORRETAS, mas os dados não conferem... preserva o arquivo... devolve a tentativa");
  3) NUNCA altera o arquivo em disco só de tentar abrir;
  4) sempre levanta ArquivoCorrompido (nunca um erro técnico solto: TypeError/IndexError/struct.error...).
Usa Argon2 propositalmente fraco (como em 1_teste_nucleo_corrupcao_forcada.py): aqui se testa o FORMATO do
arquivo, não a força da senha. Roda em MODO CONSULTA (não grava, não gasta tentativa de verdade) para o teste
ficar rápido e não depender de reconstruir o arquivo entre tentativas.
Uso: python testes/1_TESTE_motor_do_cofre/1_teste_fuzz_corpo_cifrado.py
Saída: 0 = passou | 1 = falhou. Variável COFRE_TEST_FUZZ_CORPO_AMOSTRA limita quantos bytes testar (padrão: todos)."""
import os, sys, random, tempfile, shutil, importlib.util

_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _AQUI)
try:
    import _resultado
    _resultado.registrar(__file__)
except ImportError:
    pass

spec = importlib.util.spec_from_file_location("c", os.path.join(_AQUI, "..", "..", "cofre_senhas.py"))
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

FAL = []


def ok(cond, msg):
    print(("  [OK]   " if cond else "  [FALHOU] ") + msg, flush=True)
    if not cond:
        FAL.append(msg)


c.NIVEIS["alto"] = (1, 8192)          # Argon2 bem fraco de propósito: só o FORMATO do arquivo está em teste aqui
S = "cavalo azul come pizza na chuva 2026, corpo cifrado"
d = tempfile.mkdtemp(prefix="cofre_fuzz_corpo_")
P = os.path.join(d, "cofre.dat")
try:
    v = c.Cofre.criar(P, S, 3, c.MODO_S, "alto")
    v.registros.append(c.novo_item(servico="Banco", login="a@b.c", senha="Segredo-123!", notas="algo bem secreto"))
    v.salvar()
    v.fechar()
    bom = open(P, "rb").read()

    h = c._ler_cabecalho(bom)
    inicio, fim = h["ini_dados"], len(bom)
    tam_corpo = fim - inicio
    ok(tam_corpo >= c.TAM_BLOCO, f"o corpo cifrado tem {tam_corpo} bytes (>= 1 bloco de {c.TAM_BLOCO}, inclui a etiqueta)")

    rnd = random.Random(20261208)
    posicoes = list(range(inicio, fim))
    limite = os.environ.get("COFRE_TEST_FUZZ_CORPO_AMOSTRA")
    if limite:
        posicoes = rnd.sample(posicoes, min(int(limite), len(posicoes)))

    estat = {"corrompido": 0, "outro": {}}
    for pos in posicoes:
        novo = bytearray(bom)
        novo[pos] ^= rnd.choice([1, 2, 4, 8, 16, 32, 64, 128, rnd.randrange(1, 256)])
        if novo[pos] == bom[pos]:
            continue
        novo_bytes = bytes(novo)
        open(P, "wb").write(novo_bytes)
        try:
            c.Cofre.abrir(P, senha=S, consulta=True).fechar()
            r = "ABRIU"
        except c.ArquivoCorrompido:
            r = "corrompido"
        except Exception as ex:
            r = type(ex).__name__
        if r == "corrompido":
            estat["corrompido"] += 1
        else:
            estat["outro"][(pos, r)] = estat["outro"].get((pos, r), 0) + 1
        if open(P, "rb").read() != novo_bytes:
            estat["outro"][(pos, "ARQUIVO ALTERADO AO SÓ ABRIR")] = 1

    print(f"posições testadas: {len(posicoes)} | corrompido (esperado): {estat['corrompido']} | fora do esperado: {len(estat['outro'])}")
    for chave, n in list(estat["outro"].items())[:15]:
        print("   fora do esperado:", chave, n)
    ok(not estat["outro"],
       "nenhum byte trocado no corpo cifrado abriu o cofre, destruiu nada, alterou o arquivo ou deu erro técnico solto")
    ok(estat["corrompido"] == len(posicoes),
       f"TODAS as {len(posicoes)} posições trocadas no corpo deram ArquivoCorrompido (a cascata ChaCha20+AES-GCM pegou todas)")

    open(P, "wb").write(bom)
    reaberto = c.Cofre.abrir(P, senha=S)
    ok(reaberto.registros[0]["servico"] == "Banco", "o arquivo original (sem adulteração) continua abrindo normalmente")
    reaberto.fechar()
finally:
    shutil.rmtree(d, ignore_errors=True)

print("\nFALHAS:", len(FAL))
sys.exit(1 if FAL else 0)
