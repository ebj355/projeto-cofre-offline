"""Apaga TODAS as pastas temporárias que os testes criam, para nada sobrar depois de uma rodada.

Onde procura:
  1. Na pasta temporária do sistema (%TEMP%): pastas criadas pelos testes com tempfile.mkdtemp(prefix=...).
     A lista de prefixos é lida AUTOMATICAMENTE dos próprios testes (o prefix= de cada mkdtemp em testes/**/*.py), então
     um teste novo já entra na limpeza sem ninguém lembrar de atualizar esta lista.
  2. Dentro de testes/ (até 2 níveis): pastas `_tmp_*` (ex.: _tmp_conferencia_xxxx, _tmp_nativo_windows) e pastas com
     os mesmos prefixos.

Segurança: só apaga pasta cujo nome é EXATAMENTE "prefixo + 8 letras/números" (o formato do mkdtemp) ou que começa com
"_tmp_" dentro de testes/. Nunca segue atalho/link, nunca sai da pasta temporária ou de testes/, e nunca toca nas
pastas do cofre de verdade (CofreSenhas_em_uso_*). Arquivos somente-leitura são destravados antes de apagar.

Uso: python limpar_artefatos_testes.py [minutos]   (padrão 0 = apaga tudo; use 5 se houver teste rodando ao mesmo
tempo). Grava o resumo em testes/resultados/limpeza_artefatos.txt"""
import datetime
import glob
import os
import re
import shutil
import stat
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
TESTES = os.path.dirname(AQUI)
PASTA_RESULTADO = os.path.join(TESTES, "resultados")
NUNCA = ("CofreSenhas_em_uso_",)                 # pasta do programa de verdade aberto: nunca apagar
FIXOS = ("cofre_gui_", "cofre_conc_", "teste_cofre_", "_tmp_conferencia_")   # garantia se a leitura dos testes falhar


def prefixos_dos_testes():
    """Lê o prefix="..." de cada mkdtemp/TemporaryDirectory dos arquivos .py de testes/."""
    achados = set(FIXOS)
    for arq in glob.glob(os.path.join(TESTES, "**", "*.py"), recursive=True):
        if os.sep + "resultados" + os.sep in arq or "ambiente_virtual" in arq:
            continue
        try:
            with open(arq, encoding="utf-8", errors="ignore") as f:
                texto = f.read()
        except OSError:
            continue
        # só o prefix= de mkdtemp/TemporaryDirectory (outros "prefix=" do código não são pastas)
        achados.update(re.findall(r"""(?:mkdtemp|TemporaryDirectory)\([^)]*?prefix\s*=\s*["']([A-Za-z0-9_ -]{2,40})["']""",
                                  texto))
    return sorted(p for p in achados if not p.startswith(NUNCA))


def e_do_teste(nome, prefixos, dentro_de_testes):
    if nome.startswith(NUNCA):
        return False
    if dentro_de_testes and nome.startswith("_tmp_"):
        return True
    return any(nome.startswith(p) and re.fullmatch(r"[A-Za-z0-9_]{8}", nome[len(p):]) for p in prefixos)


def apagar(caminho):
    def destravar(funcao, alvo, _erro):
        try:
            os.chmod(alvo, stat.S_IWRITE)
            funcao(alvo)
        except OSError:
            pass
    for _ in range(5):
        if sys.version_info >= (3, 12):
            shutil.rmtree(caminho, onexc=destravar)
        else:
            shutil.rmtree(caminho, onerror=destravar)
        if not os.path.exists(caminho):
            return True
        time.sleep(0.5)                       # antivírus segurando um arquivo recém-criado: espera e tenta de novo
    return False


def candidatos(base, profundidade):
    nivel = [base]
    for _ in range(profundidade):
        proximo = []
        for pasta in nivel:
            try:
                nomes = os.listdir(pasta)
            except OSError:
                continue
            for nome in nomes:
                p = os.path.join(pasta, nome)
                if os.path.isdir(p) and not os.path.islink(p):
                    yield p, nome
                    if nome not in ("resultados", "CACHE") and not nome.startswith("ambiente_virtual"):
                        proximo.append(p)
        nivel = proximo


def main():
    minutos = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    prefixos = prefixos_dos_testes()
    agora, apagadas, falhas = time.time(), [], []
    temp = os.path.realpath(tempfile.gettempdir())
    for base, profundidade, dentro in ((temp, 1, False), (os.path.realpath(TESTES), 2, True)):
        for p, nome in list(candidatos(base, profundidade)):
            if not e_do_teste(nome, prefixos, dentro):
                continue
            if not os.path.realpath(p).startswith(base + os.sep):     # nunca fora da base
                continue
            try:
                if agora - os.path.getmtime(p) < minutos * 60:
                    continue
            except OSError:
                continue
            (apagadas if apagar(p) else falhas).append(p)
    texto = ("Limpeza de pastas temporárias dos testes (%s)\n%d prefixos lidos dos testes | mais velhas que %.0f min\n"
             "Apagadas: %d\nNão foi possível apagar: %d\n%s\n") % (
        datetime.datetime.now().isoformat(timespec="seconds"), len(prefixos), minutos, len(apagadas), len(falhas),
        "\n".join("  - " + f for f in falhas))
    print(texto)
    try:
        os.makedirs(PASTA_RESULTADO, exist_ok=True)
        with open(os.path.join(PASTA_RESULTADO, "limpeza_artefatos.txt"), "w", encoding="utf-8") as f:
            f.write(texto)
    except OSError:
        pass
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
