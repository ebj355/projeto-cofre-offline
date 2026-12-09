# Testes da Arca — Windows real

**Para que serve esta pasta:** Conferem o que o Linux só consegue simular: atributos de arquivo, permissões (ACL), DPAPI, SMBIOS, instalador, Windows Sandbox.

_Gerado por `testes/6_TESTE_ferramentas_dos_testes/gerar_indices.py` (não edite à mão: rode o script)._

| Arquivo | Para que serve |
|---|---|
| `4 - A - testar o instalador.bat` | Atalho de dois cliques do teste do INSTALADOR no Windows (chama 4_teste_windows.ps1). |
| `4 - B - testar atributos e permissoes do Windows.bat` | Atalho de dois cliques do teste NATIVO (atributos, ACL, DPAPI, SMBIOS, DLLs). Aceita a letra do pendrive: 4 - B - testar atributos e permissoes do Windows.bat H. |
| `4 - C - testar o Windows tambem no pendrive H.bat` | Atalho que já roda o teste nativo também no pendrive H: (troque a letra dentro do arquivo se o seu for outro). |
| `4 - D - testar no Windows Sandbox limpo.wsb` | Configuração do Windows Sandbox: abre um Windows LIMPO e descartável com o projeto copiado, para testar a instalação do zero. Opcional. |
| `4_instalador.Tests.ps1` | Testes Pester (PowerShell) do instalar_cofre.ps1: funções internas do instalador. Chamado por 4_teste_windows.ps1. |
| `4_teste_virtuallock_sob_pressao_real.py` | Teste REAL (não simulado) do VirtualLock: confirma, no Windows de verdade, que travar uma página com VirtualLock realmente impede o Windows de tirá-la da memória física -- mesmo quando o PROCESSO é forçado a |
| `4_teste_windows.ps1` | Valida o instalador e o programa no Windows real (pastas, atributos, compilação, SmartScreen etc.). |
| `5_teste_wer_sem_heap_no_relatorio.py` | Teste REAL (nao simulado) do achado F15: confirma que o cofre pede ao Windows Error Reporting (WER) para NAO incluir o heap (a memoria de trabalho do processo, onde senhas decifradas podem estar no momento de um |
| `teste_nativo_windows.py` | Teste NATIVO no Windows real: confirma o que os testes em Linux só puderam simular. Cobre: atributos de arquivo (oculto/sistema/somente leitura), ACL NTFS (icacls do instalador), leitura do SMBIOS |
