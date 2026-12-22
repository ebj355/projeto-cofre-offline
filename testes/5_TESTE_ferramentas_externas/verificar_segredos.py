"""Procura arquivos de cofre/chave/copias e segredos em texto antes de enviar o projeto ao GitHub.
Uso: python verificar_segredos.py [pasta]  |  Saida: 0 = limpo | 1 = achados ou falha da auditoria."""
import ast
import base64
import fnmatch
import json
import os
import subprocess
import sys
import shutil
import tempfile

PROIBIDOS = ["cofre.dat", "*.dat", "*.key", "*.bak", "*.bak[1-5]", "*.diag", "*.lock", "cofre*.xlsx"]
PULAR = {
    ".git", "pacotes_NAO_MEXER", "ambiente_virtual_ferramentas (NAO MEXER)", "__pycache__", "resultados", "CACHE", "CACHE_PROJETO_NAO_MEXER", "logs_de_compilacao",
    "_to_delete",   # quarentena de restos de teste (dados falsos): esta no .gitignore e nunca e publicada
    ".mypy_cache", ".pytest_cache", ".ruff_cache", "_build",
    "graphify-out",   # mapa gerado pelo graphify: esta no .gitignore e nunca e publicado (so impressoes digitais)
    # (o cache do mapa do codigo, `.trail/cache`, tambem e gerado e fica fora do git pelo `.trail/.gitignore`: so as
    # impressoes digitais e o grafo dele davam ~2.800 falsos "possivel segredo" no detect-secrets; ver a regex abaixo)
    "backup_revisao",  # copias de antes de cada revisao (documentacao/backup_revisao): esta no .gitignore e nunca e publicada
}


def linhas_de_png_embutido(caminho):
    """Linhas de `ICONES_PRONTOS` (icones_marcas.py) cujo texto e MESMO um PNG em base64 (cabecalho PNG conferido).
    So essas linhas deixam de contar como "Base64 High Entropy String": os 12 icones embutidos davam ~2.860 falsos
    positivos. Qualquer outra coisa no arquivo (ou um valor que nao decodifica para PNG) continua sendo achado."""
    try:
        with open(caminho, encoding="utf-8") as f:
            arvore = ast.parse(f.read())
    except (OSError, SyntaxError, ValueError):
        return set()
    linhas = set()
    for no in ast.walk(arvore):
        if not (isinstance(no, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ICONES_PRONTOS" for t in no.targets)
                and isinstance(no.value, ast.Dict)):
            continue
        for valor in no.value.values:
            if not (isinstance(valor, ast.Constant) and isinstance(valor.value, str)):
                continue
            try:
                if base64.b64decode(valor.value, validate=True)[:8] != b"\x89PNG\r\n\x1a\n":
                    continue
            except ValueError:
                continue
            linhas.update(range(valor.lineno, (valor.end_lineno or valor.lineno) + 1))
    return linhas


def main():
    raiz = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    achados = []
    if not os.path.isdir(raiz):
        print(f"ERRO: pasta inexistente: {raiz}")
        return 1
    for pasta, subs, arqs in os.walk(raiz):
        subs[:] = [
            s for s in subs
            if s not in PULAR and not s.startswith(("venv", "_venv")) and s != ".venv"
        ]
        for a in arqs:
            if any(fnmatch.fnmatch(a.lower(), p) for p in PROIBIDOS):
                achados.append(f"arquivo sensivel: {os.path.relpath(os.path.join(pasta, a), raiz)}")
    try:
        ls = subprocess.run(["git", "ls-files", "-z"], cwd=raiz, capture_output=True, timeout=60)
        if ls.returncode != 0:
            achados.append("falha operacional: git ls-files retornou erro")
            rastreados = []
        else:
            rastreados = ls.stdout.decode("utf-8", "surrogateescape").split("\0")
        for a in rastreados:
            if a and any(fnmatch.fnmatch(os.path.basename(a).lower(), p) for p in PROIBIDOS):
                achados.append(f"JA RASTREADO PELO GIT: {a}")
    except (OSError, subprocess.SubprocessError):
        achados.append("falha operacional: git ls-files nao pode ser executado")
    try:
        r = subprocess.run([sys.executable, "-m", "detect_secrets", "scan", "--all-files",
                            "--exclude-files",                                                         r"(?:^|[/\\])(?:pacotes_NAO_MEXER|ambiente_virtual_ferramentas(?:[^/\\]*)|_venv[^/\\]*|venv[^/\\]*|\.venv|resultados|CACHE|CACHE_PROJETO_NAO_MEXER|logs_de_compilacao|\.mypy_cache|\.pytest_cache|\.ruff_cache|_build|\.git|graphify-out|\.trail[/\\]cache|backup_revisao)(?:[/\\]|$)"],
                           cwd=raiz, capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            achados.append("falha operacional: detect-secrets scan retornou erro")
        else:
            dados = json.loads(r.stdout)
            for arq, lista in dados.get("results", {}).items():
                png_embutido = (linhas_de_png_embutido(os.path.join(raiz, arq))
                                if os.path.basename(arq) == "icones_marcas.py" else set())
                for s in lista:
                    if s["type"] == "Base64 High Entropy String" and s["line_number"] in png_embutido:
                        continue
                    caminho = os.path.join(raiz, arq)
                    try:
                        with open(caminho, encoding="utf-8", errors="replace") as f:
                            linha = next((texto for numero, texto in enumerate(f, 1)
                                          if numero == s["line_number"]), "")
                    except OSError:
                        linha = ""
                    if "pragma: allowlist secret" in linha:
                        continue
                    achados.append(f"possivel segredo ({s['type']}): {arq}:{s['line_number']}")
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        achados.append("falha operacional: detect-secrets nao pode ser executado ou retornou JSON invalido")
    gitleaks = shutil.which("gitleaks")
    if not gitleaks:
        candidatos = (
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links", "gitleaks.exe"),
            os.path.join(os.environ.get("PROGRAMFILES", ""), "WinGet", "Links", "gitleaks.exe"),
        )
        gitleaks = next((caminho for caminho in candidatos if caminho and os.path.isfile(caminho)), None)
    if not gitleaks and os.environ.get("COFRE_GITLEAKS_EXTERNO") == "1":
        # o workflow roda o gitleaks em OUTRO job (ex.: gitleaks/gitleaks-action no ubuntu): aqui so avisa
        print(" [aviso] gitleaks nao esta neste computador; COFRE_GITLEAKS_EXTERNO=1: a verificacao fica a cargo do outro job")
    elif not gitleaks:
        achados.append("falha operacional: gitleaks nao esta instalado ou no PATH")
    else:
        with tempfile.TemporaryDirectory(prefix="arca-gitleaks-") as temporario:
            relatorio = os.path.join(temporario, "gitleaks.json")
            try:
                r = subprocess.run([gitleaks, "detect", "--source", raiz, "--report-format", "json",
                                    "--report-path", relatorio, "--exit-code", "1"],
                                   cwd=raiz, capture_output=True, text=True, timeout=600)
                if r.returncode == 1:
                    achados.append("gitleaks encontrou segredo no historico ou na area de trabalho")
                    try:
                        # lista onde (regra, arquivo:linha), SEM imprimir o segredo, para dar para corrigir ou marcar
                        with open(relatorio, encoding="utf-8") as f:
                            for item in json.load(f) or []:
                                achados.append("  gitleaks: %s em %s:%s (commit %s)" % (
                                    item.get("RuleID", "?"), item.get("File", "?"), item.get("StartLine", "?"),
                                    str(item.get("Commit", ""))[:8] or "area de trabalho"))
                    except (OSError, ValueError, TypeError, AttributeError):
                        pass
                elif r.returncode != 0:
                    achados.append("falha operacional: gitleaks retornou codigo %d" % r.returncode)
            except (OSError, subprocess.SubprocessError):
                achados.append("falha operacional: gitleaks nao pode ser executado")
    for a in achados:
        print(" -", a)
    print(f"Achados: {len(achados)}")
    return 1 if achados else 0


if __name__ == "__main__":
    sys.exit(main())
