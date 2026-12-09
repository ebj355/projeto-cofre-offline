"""Reune as FALHAS REAIS da rodada em logs_de_compilacao/erros de compilação.

Falha real  = linha com [FALHOU], [ERRO], "ERRO:" ou "FALHAS:" seguido de algo diferente de 0 / [] / vazio.
Aviso       = [ALERTA] ou Traceback (ex.: "Exception ignored" do Tk): só é contado e listado, nunca vira "erro".
Arquivos sem falha real NÃO são copiados; a pasta de destino é limpa antes (sobras de rodadas antigas confundem).
"""
import datetime
import os
import re
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTADOS = os.path.join(RAIZ, "testes", "resultados")
DESTINO = os.path.join(RAIZ, "logs_de_compilacao", "erros de compilação")
NOME_RESUMO = "TODOS_OS_ERROS.txt"

_FALHAS_RE = re.compile(r"FALHAS(?: v\d+)?:\s*(.*)$")
_VAZIO = {"", "0", "[]", "nenhuma", "nenhum"}


def _linha_e_falha(linha):
    if "[FALHOU]" in linha or "[ERRO]" in linha or linha.lstrip().startswith("ERRO:"):
        return True
    m = _FALHAS_RE.search(linha)
    return bool(m) and m.group(1).strip().lower() not in _VAZIO


def _linha_e_aviso(linha):
    return "[ALERTA]" in linha or "Traceback" in linha


def contem_erro(linhas):
    """Compatível com o nome antigo: True só se houver falha REAL (e não 'FALHAS: []')."""
    return any(_linha_e_falha(linha) for linha in linhas)


def principal():
    os.makedirs(DESTINO, exist_ok=True)
    for nome in os.listdir(DESTINO):          # tira sobras de rodadas antigas
        antigo = os.path.join(DESTINO, nome)
        if os.path.isfile(antigo) and nome.lower().endswith(".txt"):
            os.remove(antigo)
    com_falha, com_aviso, total = [], [], 0
    if os.path.isdir(RESULTADOS):
        for nome in sorted(os.listdir(RESULTADOS)):
            origem = os.path.join(RESULTADOS, nome)
            if not os.path.isfile(origem) or not nome.lower().endswith(".txt"):
                continue
            try:
                with open(origem, "r", encoding="utf-8", errors="replace") as arquivo:
                    linhas = arquivo.readlines()
            except OSError:
                continue
            total += 1
            if contem_erro(linhas):
                destino = os.path.join(DESTINO, nome)
                shutil.copy2(origem, destino)
                com_falha.append((nome, destino))
            avisos = sum(1 for linha in linhas if _linha_e_aviso(linha))
            if avisos:
                com_aviso.append((nome, avisos))

    agora = datetime.datetime.now().isoformat(timespec="seconds")
    consolidado = os.path.join(DESTINO, NOME_RESUMO)
    with open(consolidado, "w", encoding="utf-8", newline="\n") as saida:
        saida.write("COFRE DE SENHAS - RESUMO DE FALHAS DA BATERIA\n")
        saida.write("Gerado em: %s\n" % agora)
        saida.write("Arquivos de resultado analisados: %d\n" % total)
        saida.write("Arquivos COM FALHA REAL: %d\n" % len(com_falha))
        if not com_falha:
            saida.write("\n>>> NENHUMA FALHA ENCONTRADA. <<<\n")
        saida.write("Arquivos só com avisos (não são falhas): %d\n\n" % len(com_aviso))
        if com_aviso:
            saida.write("Avisos (ex.: 'Exception ignored' do Tk ao fechar a janela; não reprovam teste):\n")
            for nome, n in com_aviso:
                saida.write("  - %s: %d linha(s)\n" % (nome, n))
            saida.write("\n")
        for nome, caminho in com_falha:
            saida.write("=" * 78 + "\n")
            saida.write("FALHA EM: %s\n" % nome)
            saida.write("=" * 78 + "\n")
            with open(caminho, "r", encoding="utf-8", errors="replace") as origem:
                saida.write(origem.read())
            saida.write("\n")
    print("Falhas reais: %d de %d arquivos (resumo em logs_de_compilacao\\erros de compilação\\%s)"
          % (len(com_falha), total, NOME_RESUMO))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
