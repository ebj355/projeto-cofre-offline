param(
    [Parameter(Mandatory = $true)][string]$Log,
    [Parameter(Mandatory = $true)][string]$Completo,
    [Parameter(Mandatory = $true)][string]$Erros,
    [Parameter(Mandatory = $true)][string]$Codigo,
    [Parameter(Mandatory = $true)][string]$Stamp
)

$ErrorActionPreference = 'Stop'
$separador = ('=' * 80)

if (-not (Test-Path -LiteralPath $Log -PathType Leaf)) {
    exit 0
}

New-Item -ItemType Directory -Path (Split-Path -Parent $Completo) -Force -ErrorAction SilentlyContinue | Out-Null
New-Item -ItemType Directory -Path (Split-Path -Parent $Erros) -Force -ErrorAction SilentlyContinue | Out-Null

$cabecalho = "{0}`r`nINICIO DA EXECUCAO {1}`r`n{0}`r`n" -f $separador, $Stamp
Add-Content -LiteralPath $Completo -Value $cabecalho -Encoding UTF8
Get-Content -LiteralPath $Log -Encoding UTF8 | Add-Content -LiteralPath $Completo -Encoding UTF8

if ($Codigo -ne '0') {
    $cabecalhoErro = "{0}`r`nERROS DA EXECUCAO {1}`r`n{0}`r`n" -f $separador, $Stamp
    Add-Content -LiteralPath $Erros -Value $cabecalhoErro -Encoding UTF8
    Get-Content -LiteralPath $Log -Encoding UTF8 | Add-Content -LiteralPath $Erros -Encoding UTF8
}
