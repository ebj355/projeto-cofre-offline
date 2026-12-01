# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
"""Tarefa temporária do assistente: roda NO WINDOWS, em sequência, os testes novos desta rodada (isca na memória,
tela aparece pronta, combinações rápidas, criar em tela estreita, formulário, proteção flutuante) e depois a sessão de
fotos quadro a quadro (tarefa_fotos_do_assistente.py) para conferir que as telas não se desenham mais na frente."""
import os, sys, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
amb = dict(os.environ, PYTHONPATH=RAIZ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
r = subprocess.run([sys.executable, os.path.join(AQUI, "diag_isca_do_assistente.py")], cwd=AQUI, env=amb,
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
print((r.stdout + r.stderr)[-12000:], flush=True)
for pasta, nome in (("2_TESTE_telas_e_botoes", "2_teste_gui_tela_aparece_pronta.py"),
                    ("2_TESTE_telas_e_botoes", "2_teste_gui_combinacoes_rapidas.py"),
                    ("2_TESTE_telas_e_botoes", "2_teste_gui_janelas_aparecem_prontas.py"),
                    ("2_TESTE_telas_e_botoes", "2_teste_gui_salvar_fluido.py")):
    caminho = os.path.join(RAIZ, "testes", pasta, nome)
    r = subprocess.run([sys.executable, caminho], cwd=os.path.dirname(caminho), env=amb, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=600)
    linhas = [l for l in (r.stdout + r.stderr).splitlines() if "FALHOU" in l or "PASSOU" in l or "TODOS" in l
              or "FALHAS" in l or "Traceback" in l]
    print(f"\n===== {nome} =====\n" + "\n".join(linhas[-12:]), f"-> código {r.returncode}", flush=True)
print("\n===== fotos =====", flush=True)
r = subprocess.run([sys.executable, os.path.join(AQUI, "tarefa_fotos_do_assistente.py")], cwd=AQUI, env=amb,
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
print((r.stdout + r.stderr)[-3000:], flush=True)
