"""Tarefa temporária do assistente: diagnóstico da cópia UTF-16 da isca que sobra na memória depois de bloquear
(cofre FALSO em pasta temporária; nada do cofre real). Mostra em que região da memória ela está."""
import os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
amb = dict(os.environ, PYTHONPATH=RAIZ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
for _ in range(2):
    r = subprocess.run([sys.executable, os.path.join(AQUI, "diag_isca_do_assistente.py")], cwd=AQUI, env=amb,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if l.startswith(("CTX16", "PILHA", "depois", "régua", "  [")))[-8000:], flush=True)
    print("-----", flush=True)
