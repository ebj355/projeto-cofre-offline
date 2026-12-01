# ARCA SISTEMAS | PRODUTO ARCA | IDENTIFICACAO INTERNA; CONSULTE MARCA_ARCA.txt
$ErrorActionPreference = 'Stop'

$raiz = $PSScriptRoot
$pacotes = Join-Path $raiz 'pacotes_NAO_MEXER'
$requisitos = Join-Path $raiz 'requirements-test-lock.txt'
New-Item -ItemType Directory -Path $pacotes -Force | Out-Null

$pyLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
if (-not $pyLauncher) {
    Write-Error "O Python 3.13/launcher 'py' nao esta disponivel. Instale o Python e rode novamente."
    exit 1
}
$python = (& $pyLauncher.Source '-3.13-64' -c 'import sys; print(sys.executable)' 2>$null | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or -not $python -or -not (Test-Path -LiteralPath $python)) {
    Write-Error "Python 3.13 x64 nao encontrado. A preparacao offline requer o Python x64 (inclusive em hosts ARM64)."
    exit 1
}
$plataformaPython = (& $python -I -c 'import sysconfig; print(sysconfig.get_platform())' 2>$null | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $plataformaPython -ne 'win-amd64') {
    Write-Error "A preparacao offline requer Python x64 (win-amd64); arquitetura encontrada: $plataformaPython."
    exit 1
}

function Testar-Hash([string]$caminho, [string]$algoritmo, [string]$esperado) {
    if (-not (Test-Path -LiteralPath $caminho)) { return $false }
    return (Get-FileHash -LiteralPath $caminho -Algorithm $algoritmo).Hash -eq $esperado
}

function Baixar-Verificado([string]$url, [string]$caminho, [string]$algoritmo, [string]$esperado, [int]$tempo = 600) {
    if (Testar-Hash $caminho $algoritmo $esperado) {
        Write-Host "Ja conferido: $(Split-Path $caminho -Leaf)"
        return
    }
    if (Test-Path -LiteralPath $caminho) { Remove-Item -LiteralPath $caminho -Force }
    Write-Host "Baixando $(Split-Path $caminho -Leaf)..."
    Invoke-WebRequest -Uri $url -OutFile $caminho -UseBasicParsing -TimeoutSec $tempo
    if (-not (Testar-Hash $caminho $algoritmo $esperado)) {
        Remove-Item -LiteralPath $caminho -Force -ErrorAction SilentlyContinue
        throw "Hash $algoritmo nao confere para $(Split-Path $caminho -Leaf)."
    }
}

# Os requisitos estao pinados; o wheelhouse recebe tambem as dependencias transitivas.
Write-Host 'Baixando as bibliotecas e ferramentas Python para testes...'
& $python -I -m pip download --disable-pip-version-check --only-binary=:all: --require-hashes --dest $pacotes --requirement $requisitos
if ($LASTEXITCODE -ne 0) { throw 'Falha ao baixar as dependencias Python de teste.' }

$sufixo = 'amd64'
$shaPython = if ($sufixo -eq 'arm64') {
    '3089A1977C32B26F5078E5A7D0285B7A861B8C96250C5DAC3B6AF59FBE9E9A75' # pragma: allowlist secret
} else {
    '5DA012101BA2E17113A9A1CD901E9CE1441086F2B7ECB5DE06EC94163899A190' # pragma: allowlist secret
}
$pythonInstaller = Join-Path $pacotes "python-3.13.17-$sufixo.exe"
Baixar-Verificado "https://www.python.org/ftp/python/3.13.17/python-3.13.17-$sufixo.exe" $pythonInstaller 'SHA256' $shaPython
$assinaturaPython = Get-AuthenticodeSignature -LiteralPath $pythonInstaller
if ($assinaturaPython.Status -ne 'Valid' -or $assinaturaPython.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
    throw 'A assinatura do instalador Python nao e valida; pacote offline recusado.'
}

$nmapInstaller = Join-Path $pacotes 'nmap-7.993-setup.exe'
Baixar-Verificado 'https://nmap.org/dist/nmap-7.993-setup.exe' $nmapInstaller 'SHA256' '22E5928D1738A1B94FFD3643014F52CB87D467DBEC4CFF9E5F721FE0B3782F1B' # pragma: allowlist secret

$pesterPackage = Join-Path $pacotes 'Pester-5.7.1.nupkg'
$pesterShaBytes = [Convert]::FromBase64String('TZlqSN2UgW0mtOnmk1ro5sy8Gfg5DqOCY0XxIeHOKufM4WNptRfBkM6tBev/AxI/gmarvTVWBK3V8SnCTc8oAg==') # pragma: allowlist secret
$pesterShaHex = [BitConverter]::ToString($pesterShaBytes).Replace('-', '')
if (-not (Testar-Hash $pesterPackage 'SHA512' $pesterShaHex)) {
    if (Test-Path -LiteralPath $pesterPackage) { Remove-Item -LiteralPath $pesterPackage -Force }
    Write-Host 'Baixando Pester 5.7.1...'
    Invoke-WebRequest -Uri 'https://www.powershellgallery.com/api/v2/package/Pester/5.7.1' -OutFile $pesterPackage -UseBasicParsing -TimeoutSec 300
    if (-not (Testar-Hash $pesterPackage 'SHA512' $pesterShaHex)) {
        Remove-Item -LiteralPath $pesterPackage -Force -ErrorAction SilentlyContinue
        throw 'Hash SHA-512 do pacote Pester nao confere.'
    }
}

$modulos = Join-Path $pacotes 'powershell-modules'
$pesterDir = Join-Path $modulos 'Pester\5.7.1'
$pesterManifest = Join-Path $pesterDir 'Pester.psd1'
if (-not (Test-Path -LiteralPath $pesterManifest)) {
    if (Test-Path -LiteralPath $pesterDir) { Remove-Item -LiteralPath $pesterDir -Recurse -Force }
    New-Item -ItemType Directory -Path $pesterDir -Force | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory($pesterPackage, $pesterDir)
}
if (-not (Test-Path -LiteralPath $pesterManifest)) { throw 'O modulo Pester nao foi extraido corretamente.' }

# Java 21 portatil e Ghidra para a bateria 10 (depuracao). Ficam como .zip conferido por SHA-256; o teste extrai sozinho.
# Nada e instalado no Windows. Sao arquivos grandes (~200 MB e ~490 MB): pode levar varios minutos.
$ProgressPreference = 'SilentlyContinue'
$pacotesJava = Join-Path $pacotes 'java'
New-Item -ItemType Directory -Path $pacotesJava -Force | Out-Null
$javaZip = 'OpenJDK21U-jdk_x64_windows_hotspot_21.0.10_7.zip'
Baixar-Verificado "https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.10%2B7/$javaZip" (Join-Path $pacotesJava $javaZip) 'SHA256' '08CAE782814F027F8B159D6B68823F0F87422EB475C1A0EA1ABC7A4357AAF11F' 3600 # pragma: allowlist secret

$pacotesGhidra = Join-Path $pacotes 'ghidra'
New-Item -ItemType Directory -Path $pacotesGhidra -Force | Out-Null
$ghidraZip = 'ghidra_12.0.2_PUBLIC_20260129.zip'
Baixar-Verificado "https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.0.2_build/$ghidraZip" (Join-Path $pacotesGhidra $ghidraZip) 'SHA256' 'CF6E9DE0B4D6E4AD2810BB4CD7FDA59DA726A98A454CD140694782AEAF2580E1' 3600 # pragma: allowlist secret

# Node.js portatil e REA (bateria 9). O REA precisa de Node 22.19+ ou 24.11+; fica tudo dentro de pacotes_NAO_MEXER\ (nada e instalado no Windows).
$pacotesNode = Join-Path $pacotes 'node'
New-Item -ItemType Directory -Path $pacotesNode -Force | Out-Null
$nodeZip = 'node-v24.14.1-win-x64.zip'
Baixar-Verificado "https://nodejs.org/dist/v24.14.1/$nodeZip" (Join-Path $pacotesNode $nodeZip) 'SHA256' '6E50CE5498C0CEBC20FD39AB3FF5DF836ED2F8A31AA093CECAD8497CFF126D70' # pragma: allowlist secret
$nodeDir = Join-Path $pacotesNode 'node-v24.14.1-win-x64'
if (-not (Test-Path -LiteralPath (Join-Path $nodeDir 'node.exe'))) {
    Expand-Archive -LiteralPath (Join-Path $pacotesNode $nodeZip) -DestinationPath $pacotesNode -Force
}
if (-not (Test-Path -LiteralPath (Join-Path $nodeDir 'npm.cmd'))) { throw 'O Node.js portatil nao foi extraido corretamente.' }

$pacotesRea = Join-Path $pacotes 'rea'
New-Item -ItemType Directory -Path $pacotesRea -Force | Out-Null
$pjRea = Join-Path $pacotesRea 'package.json'
if (-not (Test-Path -LiteralPath $pjRea)) {
    Set-Content -LiteralPath $pjRea -Value '{"name": "rea-local", "version": "1.0.0", "private": true}' -Encoding ASCII
}
if (-not (Test-Path -LiteralPath (Join-Path $pacotesRea 'node_modules\.bin\rea.cmd'))) {
    Write-Host 'Baixando o REA (rea-agents 6.10.1) com o Node portatil...'
    $env:PATH = "$nodeDir;$env:PATH"
    & (Join-Path $nodeDir 'npm.cmd') install --prefix $pacotesRea rea-agents@6.10.1 --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao baixar o REA com o npm.' }
}

$scriptAnalyzer = Join-Path $raiz 'testes\5_TESTE_ferramentas_externas\baixar_psscriptanalyzer.ps1'
if (-not (Test-Path -LiteralPath $scriptAnalyzer)) { throw 'O script para baixar PSScriptAnalyzer nao foi encontrado.' }
& $scriptAnalyzer

# O manifesto permite conferir o conjunto que deve ser copiado para o computador offline.
$manifesto = Join-Path $pacotes 'SHA256.txt'
$linhas = @()
foreach ($arquivo in (Get-ChildItem -LiteralPath $pacotes -File -Recurse | Where-Object { $_.FullName -ne $manifesto -and $_.FullName -notmatch '\\(java\\jdk-[^\\]+|ghidra\\ghidra_[^\\]+|node\\node-v[^\\]+|rea\\node_modules)\\' } | Sort-Object FullName)) {
    $relativo = $arquivo.FullName.Substring($pacotes.Length + 1).Replace('\', '/')
    $hash = (Get-FileHash -LiteralPath $arquivo.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    $linhas += "$hash  $relativo"
}
Set-Content -LiteralPath $manifesto -Value $linhas -Encoding ASCII
Write-Host "Pacotes offline prontos em $pacotes (Python x64, ferramentas Python, Pester, PSScriptAnalyzer, Nmap, Java 21, Ghidra, Node.js e REA)."
Write-Host 'O pip-audit esta empacotado, mas precisa de internet ou de uma base local atualizada para consultar vulnerabilidades.'
