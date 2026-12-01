# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
# Roda o instalar_cofre.ps1 SEM ALTERÁ-LO, respondendo as perguntas dele por um "Read-Host" substituto, para o
# assistente recompilar enquanto o dono está fora (ele só consegue clicar, não digitar). Regras das respostas:
#  - instala/atualiza no PENDRIVE (1 = portátil, letra $Letra), MANTENDO o cofre, as cópias e as chaves;
#  - nunca responde APAGAR nem apaga pasta nenhuma; a opção NTFS fica como já estava;
#  - o SHA-256 é o que o assistente calculou ao terminar as alterações ($Sha); se os arquivos mudarem depois disso,
#    a conferência falha e nada é compilado (a proteção do instalador continua valendo);
#  - qualquer pergunta que não esteja na lista abaixo PARA a instalação (nada de resposta no escuro).
# Arquivo temporário de apoio: pode ser apagado quando o dono voltar.
param([Parameter(Mandatory = $true)][string]$Sha, [string]$Letra = 'H', [switch]$NoComputador)
# -NoComputador: instala/atualiza em %USERPROFILE%\CofreSenhas (opção 2 do instalador), pedido do dono em 2026-12-01.
# (sem ErrorActionPreference = Stop: o instalador decide sozinho como tratar cada erro, igual ao uso normal)
$script:LetraAssistente = $Letra.ToUpper()   # nome próprio: o instalar_cofre.ps1 também usa a variável $Letra
$script:ShaAssistente = $Sha
$raiz = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$script:respostas = New-Object System.Collections.Generic.List[string]
function Read-Host {
    param([Parameter(Position = 0)][object]$Prompt)
    $p = "$Prompt"
    $r = $null
    if ($p -match 'Pressione ENTER para fechar') { $r = '' }
    elseif ($p -match 'APAGAR') { $r = 'N' }                                   # nunca apaga nada
    elseif ($p -match 'CofreBuild') { $r = 'N' }
    elseif ($p -match 'Digite 1 ou 2\s+\[ENTER = 1, recomendado\]') { $r = $(if ($NoComputador) { '2' } else { '1' }) }   # 2 = no computador, 1 = pendrive
    elseif ($NoComputador -and $p -match 'Instalar o cofre em .*\[ENTER = sim') { $r = '' }   # pasta padrão %USERPROFILE%\CofreSenhas
    elseif ($p -match 'Letra do pendrive') { $r = $script:LetraAssistente }
    elseif ($p -match "Digite SIM para instalar o cofre em $($script:LetraAssistente):") { $r = 'SIM' }   # o pendrive que o dono já usa
    elseif ($p -match 'exigir NTFS') { $r = $(if (Test-Path -LiteralPath "$($script:LetraAssistente):\exigir_ntfs.txt") { 'SIM' } else { '' }) }
    elseif ($p -match 'Escolha 1, 2 ou 3') { $r = '1' }                          # atualizar no mesmo lugar, mantendo os dados
    elseif ($p -match 'Continuar e atualizar') { $r = '' }
    elseif ($p -match 'Digite 1 ou 2 \[ENTER = 1\]') { $r = '1' }               # MANTER o cofre
    elseif ($p -match 'SHA-256 combinado') { $r = $script:ShaAssistente }
    if ($null -eq $r) { throw "Pergunta não prevista, instalação parada por segurança: $p" }
    $script:respostas.Add("$p  =>  " + $(if ($p -match 'SHA-256') { '(hash do assistente)' } else { "'$r'" }))
    Write-Host "$p : $r"
    return $r
}
. (Join-Path $raiz 'instalar_cofre.ps1')            # só define as funções (ver o fim do instalar_cofre.ps1)
$script:CodigoSaida = 1
try { Instalar-Cofre $(if ($NoComputador) { '' } else { $script:LetraAssistente }) } catch { Write-Host "PARADO: $($_.Exception.Message)" -ForegroundColor Red }
Write-Host ''
Write-Host 'Respostas dadas pelo assistente:'
$script:respostas | ForEach-Object { Write-Host "  $_" }
exit $script:CodigoSaida
