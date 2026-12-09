# Procura TODOS os CofreSenhas.exe conhecidos (tambem com nome de disfarce, ex.: 'Lista de Tarefas.exe') (compilação do projeto, instalação no PC e na raiz ou na pasta
# CofreSenhas de cada unidade/pendrive), mostra a lista do mais novo para o mais antigo e PERGUNTA qual testar.
# Sem resposta em $Espera segundos, usa o primeiro (o mais novo): assim o "2 - TESTAR TUDO" nunca fica parado.
# Escreve o caminho escolhido em $Saida (uma linha) ou deixa o arquivo vazio para "pular".
param([string]$Raiz, [string]$Saida, [int]$Espera = 60, [switch]$SemPergunta)
$ErrorActionPreference = 'SilentlyContinue'
$locais = @(
    (Join-Path $Raiz 'CACHE_PROJETO_NAO_MEXER\compilacao'),
    $Raiz, (Join-Path $Raiz 'CofreSenhas'),
    (Join-Path $env:USERPROFILE 'CofreSenhas'), (Join-Path $env:USERPROFILE 'Desktop\CofreSenhas'),
    (Join-Path $env:LOCALAPPDATA 'CofreSenhas'), (Join-Path $env:LOCALAPPDATA 'Programs\CofreSenhas'))
foreach ($u in [System.IO.DriveInfo]::GetDrives()) {            # cada unidade pronta (pendrive, outro disco)
    if ($u.IsReady -and $u.Name -notlike 'C*') { $locais += $u.RootDirectory.FullName; $locais += (Join-Path $u.RootDirectory.FullName 'CofreSenhas') }
}
# Nomes que o .exe pode ter: o normal e os 15 de disfarce (2026-12-08). A lista vem do PROPRIO instalar_cofre.ps1
# (tabela $DISFARCES), para nao ter uma segunda copia que fique desatualizada. Sem isso, um cofre instalado com
# disfarce (ex.: 'Lista de Tarefas.exe') nao era achado e as baterias 7, 9 e 10 eram puladas.
$nomes = @('CofreSenhas.exe')
$instalador = Join-Path $Raiz 'instalar_cofre.ps1'
if (Test-Path -LiteralPath $instalador -PathType Leaf) {
    $txtInst = [IO.File]::ReadAllText($instalador)
    foreach ($m in [regex]::Matches($txtInst, "@\('[a-z]+',\s*'[^']+',\s*'([^']+\.exe)'\)")) { $nomes += $m.Groups[1].Value }
}
$cache = Join-Path $Raiz 'CACHE_PROJETO_NAO_MEXER\compilacao'
$achados = @{}
foreach ($l in $locais) {
    if (-not $l) { continue }
    foreach ($n in $nomes) {
        $c = Join-Path $l $n
        if (-not (Test-Path -LiteralPath $c -PathType Leaf)) { continue }
        $f = Get-Item -LiteralPath $c -Force
        # Nomes de disfarce sao nomes COMUNS (Agenda.exe, Calculadora.exe...): so aceita se parecer o cofre, com a
        # mesma regra do instalador: mais de 20 MB E pasta de cofre (tem cofre.dat* ou o log do instalador) ou a
        # pasta de compilacao do projeto. Assim nunca testa um programa de outra pessoa com o mesmo nome.
        if ($n -ne 'CofreSenhas.exe') {
            $pastaDeCofre = ($l -eq $cache) -or (Test-Path -LiteralPath (Join-Path $l 'instalacao_detalhada.log') -PathType Leaf) -or
                (@(Get-ChildItem -LiteralPath $l -Force -Filter 'cofre.dat*' -ErrorAction SilentlyContinue).Count -gt 0)
            if ($f.Length -le 20MB -or -not $pastaDeCofre) { continue }
        }
        $achados[$f.FullName.ToLower()] = $f
    }
}
$lista = @($achados.Values | Sort-Object LastWriteTime -Descending)
[IO.File]::WriteAllText($Saida, '')
if ($lista.Count -eq 0) { Write-Host '  Nenhum CofreSenhas.exe (nem com nome de disfarce) encontrado (compile com "1 - INSTALAR O COFRE").'; exit 0 }
Write-Host ''
Write-Host '  Qual CofreSenhas.exe testar? (baterias 7, 9 e 10)'
for ($i = 0; $i -lt $lista.Count; $i++) {
    Write-Host ("   {0}) {1}   ({2:dd/MM HH:mm})" -f ($i + 1), $lista[$i].FullName, $lista[$i].LastWriteTime)
}
Write-Host '   0) pular os testes do executavel'
$escolha = 1
$temTeclado = $true
try { [void][Console]::KeyAvailable } catch { $temTeclado = $false }   # entrada redirecionada (automacao): nao da para perguntar
if (-not $SemPergunta -and $temTeclado -and $lista.Count -gt 1) {
    Write-Host ("  Digite o numero e Enter (sem resposta em {0} s: usa o 1, o mais novo): " -f $Espera) -NoNewline
    $fim = (Get-Date).AddSeconds($Espera); $txt = ''
    while ((Get-Date) -lt $fim) {
        if ([Console]::KeyAvailable) {
            $k = [Console]::ReadKey($true)
            if ($k.Key -eq 'Enter') { break }
            if ($k.KeyChar -match '\d') { $txt += $k.KeyChar; Write-Host $k.KeyChar -NoNewline }
        } else { Start-Sleep -Milliseconds 100 }
    }
    Write-Host ''
    if ($txt -ne '') { $escolha = [int]$txt }
}
if ($escolha -eq 0) { Write-Host '  Pulando os testes do executavel.'; exit 0 }
if ($escolha -lt 1 -or $escolha -gt $lista.Count) { $escolha = 1 }
Write-Host ('  Usando: ' + $lista[$escolha - 1].FullName)
[IO.File]::WriteAllText($Saida, $lista[$escolha - 1].FullName, (New-Object Text.UTF8Encoding $false))   # UTF-8 sem BOM: o 'for /f' do .bat le o caminho certo
