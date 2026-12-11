# Lacuna L1 (RED_BLUE_LACUNAS_DO_COFRE.md): o .exe do cofre nao consegue se conferir sozinho (um .exe falso mentiria).
# Este script, SOMENTE LEITURA, acha o programa (tambem com nome de disfarce), calcula o SHA-256 e compara com o
# numero que VOCE anotou em papel depois de compilar. Nao grava nenhum arquivo, nao altera nada.
# Uso: -Caminho "D:\CofreSenhas\CofreSenhas.exe" -Esperado "ABCD..."   (sem parametros: procura e pergunta)
# Ainda mais seguro (imune a este proprio script ter sido trocado): no PowerShell, digite voce mesmo
#   Get-FileHash "caminho\do\programa.exe" -Algorithm SHA256
# e compare com o papel.
param([string]$Caminho = '', [string]$Esperado = '', [switch]$SemPergunta)
$ErrorActionPreference = 'SilentlyContinue'

function Achar-Programas {
    $raiz = Split-Path (Split-Path $PSScriptRoot)        # pasta do projeto (dois niveis acima)
    $locais = @($raiz, (Join-Path $raiz 'CofreSenhas'), (Join-Path $raiz 'CACHE_PROJETO_NAO_MEXER\compilacao'),
        (Join-Path $env:USERPROFILE 'CofreSenhas'), (Join-Path $env:USERPROFILE 'Desktop\CofreSenhas'),
        (Join-Path $env:LOCALAPPDATA 'CofreSenhas'), (Join-Path $env:LOCALAPPDATA 'Programs\CofreSenhas'))
    foreach ($u in [System.IO.DriveInfo]::GetDrives()) {
        if ($u.IsReady -and $u.Name -notlike 'C*') { $locais += $u.RootDirectory.FullName; $locais += (Join-Path $u.RootDirectory.FullName 'CofreSenhas') }
    }
    $nomes = @('CofreSenhas.exe')
    $instalador = Join-Path $raiz 'instalar_cofre.ps1'
    if (Test-Path -LiteralPath $instalador -PathType Leaf) {
        $txt = [IO.File]::ReadAllText($instalador)
        foreach ($m in [regex]::Matches($txt, "@\('[a-z]+',\s*'[^']+',\s*'([^']+\.exe)'\)")) { $nomes += $m.Groups[1].Value }
    }
    $achados = @{}
    foreach ($l in $locais) {
        if (-not $l) { continue }
        foreach ($n in $nomes) {
            $c = Join-Path $l $n
            if (-not (Test-Path -LiteralPath $c -PathType Leaf)) { continue }
            $f = Get-Item -LiteralPath $c -Force
            if ($n -ne 'CofreSenhas.exe') {          # nome de disfarce: so se parecer o cofre (mesma regra das baterias)
                $deCofre = (@(Get-ChildItem -LiteralPath $l -Force -Filter 'cofre.dat*').Count -gt 0) -or
                    (Test-Path -LiteralPath (Join-Path $l 'instalacao_detalhada.log') -PathType Leaf)
                if ($f.Length -le 20MB -or -not $deCofre) { continue }
            }
            $achados[$f.FullName.ToLower()] = $f
        }
    }
    return @($achados.Values | Sort-Object LastWriteTime -Descending)
}

function Limpar([string]$t) { return (($t -replace '[^0-9A-Fa-f]', '')).ToUpperInvariant() }

Write-Host ''
Write-Host '  VERIFICAR O PROGRAMA DO COFRE (somente leitura)' -ForegroundColor Cyan
Write-Host '  Compara o SHA-256 do programa com o numero que voce anotou em PAPEL depois de compilar.'
Write-Host ''
if (-not $Caminho) {
    $lista = Achar-Programas
    if ($lista.Count -eq 0) { Write-Host '  Nenhum programa do cofre encontrado. Rode de novo informando: -Caminho "pasta\CofreSenhas.exe"' -ForegroundColor Yellow; exit 2 }
    for ($i = 0; $i -lt $lista.Count; $i++) { Write-Host ("   {0}) {1}   ({2:dd/MM/yyyy HH:mm})" -f ($i + 1), $lista[$i].FullName, $lista[$i].LastWriteTime) }
    $escolha = 1
    if (-not $SemPergunta -and $lista.Count -gt 1) {
        $r = Read-Host '  Qual conferir? (numero, Enter = 1)'
        if ($r -match '^\d+$' -and [int]$r -ge 1 -and [int]$r -le $lista.Count) { $escolha = [int]$r }
    }
    $Caminho = $lista[$escolha - 1].FullName
}
if (-not (Test-Path -LiteralPath $Caminho -PathType Leaf)) {
    Write-Host "  Arquivo nao encontrado: $Caminho" -ForegroundColor Yellow
    exit 2
}
$hash = (Get-FileHash -LiteralPath $Caminho -Algorithm SHA256).Hash.ToUpperInvariant()
Write-Host ''
Write-Host "  Programa: $Caminho"
Write-Host '  SHA-256 calculado agora:'
Write-Host ('    ' + ($hash -replace '(.{8})', '$1 ').Trim()) -ForegroundColor Yellow
Write-Host ''
if (-not $Esperado -and -not $SemPergunta) {
    $Esperado = Read-Host '  Digite o SHA-256 que voce anotou no papel (inteiro, 64 caracteres; com ou sem espacos)'
}
$esp = Limpar $Esperado
if (-not $esp) { Write-Host '  Nada digitado: compare voce mesmo o numero acima com o papel.' -ForegroundColor Gray; exit 3 }
if ($esp.Length -lt 64) { Write-Host '  Digite o SHA-256 INTEIRO (64 caracteres) para a comparacao valer.' -ForegroundColor Yellow; exit 3 }
if ($hash.StartsWith($esp)) {
    Write-Host ("  IGUAL ({0} caracteres conferidos): e o mesmo programa que voce anotou." -f $esp.Length) -ForegroundColor Green
    exit 0
}
Write-Host '  DIFERENTE: NAO ABRA ESTE PROGRAMA nem digite sua senha nele.' -ForegroundColor Red
Write-Host '  Ele nao e o que voce compilou (foi trocado, atualizado sem voce anotar, ou o numero do papel e de outra' -ForegroundColor Red
Write-Host '  compilacao). Recompile com "1 - INSTALAR O COFRE" num PC confiavel e anote o novo numero.' -ForegroundColor Red
exit 1
