"""'Transformar em pessoa' num grupo chamado 'eu' não pode criar uma pessoa 'Eu' separada do titular (ficava 'Eu' duas
vezes na lista e as contas 'sumiam' do perfil principal). Agora as contas vão para o titular. Linux e Windows."""
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _apoio_gui_novos as A      # noqa: E402

TMP = A.preparar("cofre_grupo_eu_", limite_segundos=200)
cs = A.importar_cofre()
cs.BLOQUEIO_SEM_FOCO_S = 6 * 3600
cs.App.INATIVIDADE_MS = 6 * 3600 * 1000
rel = A.Relatorio("Grupo 'eu' transformado em pessoa")
app, root, erros, msgs = A.abrir_app(cs, TMP, [dict(servico="A", login="a", senha="Abc-123-xyz-987-Q", grupo="eu"),
                                               dict(servico="B", login="b", senha="Def-456-xyz-987-Q", grupo="eu")])
app._grupo_para_pessoa("eu")
A.bombear(root, 0.3)
pessoas = {(r.get("pessoa") or "") for r in app.cofre.registros}
rel.verifica(pessoas == {""}, "as contas ficaram com o titular (pessoa vazia)", repr(pessoas))
rel.verifica(all(not (r.get("grupo") or "") for r in app.cofre.registros), "e saíram do grupo")
rel.verifica([p for p in app._pessoas() if p.lower() == "eu"] == [], "nenhuma pessoa 'Eu' duplicada na lista")
sys.exit(rel.fim())
