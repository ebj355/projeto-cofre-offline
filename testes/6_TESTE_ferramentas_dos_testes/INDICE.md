# Ferramentas de teste da Arca

**Para que serve esta pasta:** Não são testes do cofre: são os executores (`rodar_*`), os ajudantes (`_resultado`, `_util_mem`), a limpeza, a cobertura e os relatórios. Também os documentos do plano de testes.

_Gerado por `testes/6_TESTE_ferramentas_dos_testes/gerar_indices.py` (não edite à mão: rode o script)._

| Arquivo | Para que serve |
|---|---|
| `_cache_testes.py` | Prepara cache isolado para uma execução e remove-o ao encerrar. |
| `_resultado.py` | Auxiliar dos testes (não é um teste): faz o teste gravar o SEU PRÓPRIO arquivo de resultado em testes/resultados/resultado_<nome-do-teste>.txt, além de mostrar tudo na tela como sempre. |
| `_util_mem.py` | Auxiliar dos testes (não é um teste): pico de memória do processo em KB, no Linux (resource) e no Windows (psapi). |
| `cobertura_codigo.py` | COBERTURA DE CÓDIGO (coverage.py): quais linhas e ramificações de cofre_senhas.py os testes realmente executam. Para quê: achar blocos de tratamento de erro importantes (falha de descriptografia, timeout de E/S em pendrive, queda no meio |
| `cobertura_codigo_windows.bat` | Atalho de dois cliques para medir a cobertura de código no Windows (chama cobertura_codigo.py). Fora do Testar_Tudo de propósito: é lento. |
| `consolidar_resultados.py` | Gera resumo_testes.md, resumo_testes.json e resultados.sarif em resultados/, além de resultado completo/RESULTADO COMPLETO.txt com todos os resultados individuais. |
| `encerrar_cofres_dos_testes.py` | Fecha CofreSenhas.exe abertos pelos TESTES (nunca os que já estavam abertos antes, se a lista for passada). Por que existe: a blindagem do cofre tranca o processo e só deixa outros programas VER que ele existe e FECHÁ-LO |
| `gerar_indices.py` | Gera o INDICE.md de cada pasta de testes: uma linha por arquivo dizendo PARA QUE SERVE (primeira linha do texto de abertura de cada .py; descrição escrita à mão para .bat/.ps1/.md) e POR QUE está naquela pasta. |
| `limpar_artefatos_testes.py` | Apaga TODAS as pastas temporárias que os testes criam, para nada sobrar depois de uma rodada. Onde procura: |
| `limpar_resultados.py` | Apaga os resultados da bateria ANTERIOR (testes/resultados/) e guarda cada coisa na pasta certa. Roda sozinho no começo do Testar_Tudo / rodar_todos: bateria nova SUBSTITUI a antiga (nunca mistura 'ontem' com 'hoje'). |
| `mostrar_que_esta_vivo.ps1` | Linha [VIVO] a cada 30 s durante o TESTAR TUDO: qual bateria e qual teste estão rodando e há quanto tempo. |
| `reunir_erros_compilacao.py` | Limpa e reúne só as FALHAS REAIS da bateria (ignora FALHAS: [] e avisos) em logs_de_compilacao/erros de compilação/TODOS_OS_ERROS.txt, com contagem no topo. |
| `rodar_pip_audit.py` | Executa pip-audit com limite de tempo e sem deixar o BAT preso aguardando a rede. |
| `rodar_todos.py` | Executa TODOS os testes do cofre e mostra um resumo. Uso (na pasta do projeto): |
| `rodar_todos_windows.bat` | Roda as 7 baterias no Windows, incluindo a verificação pós-compilação. Pode incluir a letra do pendrive. Limpa resultados antigos e gera resultado completo/RESULTADO COMPLETO.txt. |
| `test_pytest.py` | Ponte OPCIONAL para o pytest (cada teste vira um caso do pytest). Não é usada pelo Testar_Tudo. |
