# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Investigação temporária do assistente: o 2_teste_gui_alerta.py travou no TESTAR TUDO (420 s). Roda ele de novo,
sozinho, com um 'despertador' que imprime onde cada thread está se passar de 90 s. Depois roda o teste da barra GRUPOS."""
import os, sys, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
GUI = os.path.join(RAIZ, "testes", "2_TESTE_telas_e_botoes")
amb = dict(os.environ, PYTHONPATH=RAIZ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
for nome in ("2_teste_gui_alerta.py", "2_teste_gui_alerta.py", "2_teste_gui_grupos_janela_minima.py"):
    print(f"\n===== {nome} =====", flush=True)
    cod = ("import faulthandler, runpy, sys; faulthandler.dump_traceback_later(90, exit=True); "
           f"sys.argv=[{os.path.join(GUI, nome)!r}]; runpy.run_path(sys.argv[0], run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", cod], cwd=GUI, env=amb, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=200)
    print((r.stdout + r.stderr)[-6000:], f"\n-> código {r.returncode}", flush=True)
