"""Teste estático (não precisa de Windows): garante que a limpeza da pasta-pai do onefile
(`_esconder_e_remover_pasta_pai` em cofre_senhas.py) nunca mais monta uma string de comando
de shell (cmd.exe) com o caminho da pasta. Corrigido em 17/12/2026 (ver Adendo 86 do
MODELO_DE_AMEACAS.md): a versão antiga interpolava o caminho em `rmdir "{pai}" ...` dentro de
um `subprocess.Popen(["cmd.exe", ...])`. Esse caminho vem de onde o usuário salva o .exe, então
uma pasta com caractere especial no nome ia direto pro shell. Rodar antes de cada build."""
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ALVO = RAIZ / "cofre_senhas.py"


def extrair_funcao(codigo, nome):
    m = re.search(rf"^def {re.escape(nome)}\(.*?\):\n(?:.*\n)*?(?=\n\S|\Z)", codigo, re.MULTILINE)
    if not m:
        raise AssertionError(f"função {nome} não encontrada em cofre_senhas.py (foi renomeada ou removida?)")
    return m.group(0)


def main():
    codigo = ALVO.read_text(encoding="utf-8")
    corpo = extrair_funcao(codigo, "_esconder_e_remover_pasta_pai")

    # ignora a docstring (ela cita "cmd.exe" e "rmdir" só para explicar o que foi corrigido)
    sem_docstring = re.sub(r'(?s)^def _esconder_e_remover_pasta_pai\(.*?\):\s*""".*?"""', "", corpo, count=1)

    falhas = []
    if re.search(r"subprocess\.Popen|subprocess\.run|subprocess\.call|cmd\.exe", sem_docstring):
        falhas.append("a função voltou a usar subprocess/cmd.exe -- isso reabre o risco de "
                       "injeção via nome de pasta (ver Adendo 86)")
    if "RemoveDirectoryW" not in corpo:
        falhas.append("a função não chama mais RemoveDirectoryW (ctypes) -- confirme que a "
                       "remoção da pasta ainda é feita sem shell")
    if "re.search" not in corpo:
        falhas.append("sumiu a trava que recusa mexer na pasta quando o caminho tem caractere "
                       "incomum (& | ^ < > ( ) % ! aspas)")

    if falhas:
        print("FALHOU:")
        for f in falhas:
            print(f"  - {f}")
        sys.exit(1)
    print("OK: _esconder_e_remover_pasta_pai continua sem shell e com a trava de caractere incomum.")


if __name__ == "__main__":
    main()
