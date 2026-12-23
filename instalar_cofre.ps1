# ============================================================================
#  INSTALADOR AUTOMÁTICO DO ARCA — COFRE DE SEGURANÇA
#  Faz tudo sozinho:
#   1. confere os 6 fontes ao lado deste instalador (cofre_senhas.py, icones_marcas.py, fotos_cofre.py,
#      fotos_validador.py, processo_isolado.py e planilha_segura.py; SHA-256 combinado digitado por você)
#   2. instala o Python 3.13 se não houver (python.org, com assinatura e SHA-256 conferidos; winget só como alternativa)
#   3. instala as bibliotecas em versões FIXAS e com hash (pip --require-hashes)
#   4. compila o CofreSenhas.exe (código nativo) DENTRO DO PENDRIVE, a partir de uma pasta limpa
#   5. deixa o .exe no destino escolhido e mostra o SHA-256; ao detectar a instalação antiga em
#      <pendrive>:\CofreSenhas, instala por padrão na raiz e mantém a pasta antiga intacta
#  O instalador PERGUNTA onde instalar: (1) pendrive/disco externo, recomendado, ou (2) uma pasta no computador.
#  Em qualquer dos dois a compilação roda DENTRO do destino escolhido (e não em %LOCALAPPDATA%): nada do cofre,
#  nem restos de compilação, vai parar em outro lugar. No pendrive ela é mais lenta (veja os tempos).
#  No pendrive, NADA do cofre fica no disco do Windows (C:): nem a compilação, nem o programa,
#  nem os arquivos que o programa descompacta ao abrir.
#  Reaproveitamento: o ambiente (Python virtual, Zig, ferramentas) é refeito do zero a cada execução, a partir de
#  arquivos conferidos por hash. Só sobrevive entre execuções a pasta CACHE_PROJETO_NAO_MEXER, na raiz deste projeto
#  (downloads conferidos por hash, caches do Zig/Nuitka e resultado parcial da compilação).
#  Pode ser executado com dois cliques no 1 - INSTALAR O COFRE - compila e instala.bat
# ============================================================================

# ----------------------------------------------------------------------------
#  Funções auxiliares PURAS (sem efeito colateral): são testadas pelo Pester em testes\4_TESTE_so_no_windows\instalador.Tests.ps1.
#  Carregar este arquivo com ". .\instalar_cofre.ps1" só define as funções; não instala nada.
# ----------------------------------------------------------------------------
function Confirmar-PalavraApagar([string]$valor) {
    # Vale a palavra APAGAR em maiusculas OU minusculas ("APAGAR", "apagar", "Apagar"); espacos nas pontas sao ignorados.
    # Qualquer outra palavra mantem o cofre.
    return ([string]$valor).Trim() -eq 'APAGAR'
}

function Test-PrefixoSha256([string]$hashCompleto, [string]$digitado) {
    # Confere o que foi colado com o SHA-256 calculado. Desde 2026-12-11 exige o hash INTEIRO (64 caracteres = 256 bits);
    # antes aceitava só os 16 primeiros (64 bits), o que um atacante com muito poder de cálculo poderia tentar forjar.
    $d = "$digitado".Trim()
    if ($d.Length -lt 64 -or $d -notmatch '^[0-9A-Fa-f]+$') { return $false }
    return ("$hashCompleto").StartsWith($d, [System.StringComparison]::OrdinalIgnoreCase)
}
function Get-HashFonteConjunto([string]$hashPrincipal, [string]$hashIcones, [string]$hashFotos = '', [string]$hashValidador = '',
                               [string]$hashIsolado = '', [string]$hashPlanilha = '') {
    # Desde 2026-12-10 o combinado cobre os 6 fontes: + fotos_cofre.py, fotos_validador.py, processo_isolado.py e
    # planilha_segura.py (cada par opcional só para os testes antigos de 2 e 4 fontes).
    $principal = "$hashPrincipal".ToUpperInvariant()
    $icones = "$hashIcones".ToUpperInvariant()
    if ($principal -notmatch '^[0-9A-F]{64}$' -or $icones -notmatch '^[0-9A-F]{64}$') {
        throw 'Os hashes dos arquivos-fonte devem ter 64 caracteres hexadecimais.'
    }
    $texto = "cofre_senhas.py=$principal`nicones_marcas.py=$icones`n"
    if ("$hashFotos$hashValidador") {
        $fotos = "$hashFotos".ToUpperInvariant()
        $validador = "$hashValidador".ToUpperInvariant()
        if ($fotos -notmatch '^[0-9A-F]{64}$' -or $validador -notmatch '^[0-9A-F]{64}$') {
            throw 'Os hashes dos arquivos-fonte devem ter 64 caracteres hexadecimais.'
        }
        $texto += "fotos_cofre.py=$fotos`nfotos_validador.py=$validador`n"
    }
    if ("$hashIsolado$hashPlanilha") {
        $isolado = "$hashIsolado".ToUpperInvariant()
        $planilha = "$hashPlanilha".ToUpperInvariant()
        if ($isolado -notmatch '^[0-9A-F]{64}$' -or $planilha -notmatch '^[0-9A-F]{64}$') {
            throw 'Os hashes dos arquivos-fonte devem ter 64 caracteres hexadecimais.'
        }
        $texto += "processo_isolado.py=$isolado`nplanilha_segura.py=$planilha`n"
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        return [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($texto))).Replace('-', '')
    } finally { $sha.Dispose() }
}
function Test-ArquiteturaArm([string]$arq) { return ("$arq" -match 'arm64') }
function Get-AvisoSistemaArquivos([string]$fs) {
    # Devolve o texto do aviso, ou '' quando o sistema de arquivos suporta permissões (NTFS/ReFS).
    $f = "$fs".Trim().ToUpper()
    if ($f -in 'NTFS', 'REFS') { return '' }
    if (-not $f) { return 'Não consegui identificar o sistema de arquivos (disco trancado pelo BitLocker?).' }
    return "O pendrive está em $f, que NÃO guarda permissões de arquivo (ACL): qualquer programa ou usuário deste PC pode ler, copiar ou trocar o que está nele."
}
function Get-EspacoLivreBytes([string]$letra, $volumeCim) {
    # Espaço livre da unidade: pelo WMI e, se ele não informar (disco trancado/lento), por [IO.DriveInfo].
    if ($volumeCim -and $volumeCim.FreeSpace) { return [double]$volumeCim.FreeSpace }
    try { return [double]([IO.DriveInfo]::new("$($letra):\").AvailableFreeSpace) } catch { return $null }
}
function Test-EspacoSuficiente($livreBytes, [double]$minimoBytes) {
    # 'ok', 'pouco' ou 'desconhecido'
    if ($null -eq $livreBytes) { return 'desconhecido' }
    if ([double]$livreBytes -lt $minimoBytes) { return 'pouco' }
    return 'ok'
}
function Test-Thumbprint([string]$t) { return ("$t".Trim() -match '^[0-9A-Fa-f]{40}$') }
function Remove-Caminhos([string]$texto) {
    # tira caminhos (C:\..., \\servidor\...) e o nome do usuário de uma mensagem antes de ir para o log
    $r = "$texto" -replace '(?i)[A-Z]:\\[^\s"''<>|]*', '<caminho>' -replace '\\\\[^\s"''<>|]+', '<caminho>'
    if ($env:USERNAME) { $r = $r -replace [regex]::Escape($env:USERNAME), '<usuario>' }
    return $r
}
function Limitar-Arquivo([string]$arq, [int]$maxBytes) {
    # mantém só o final do log quando passa do limite (o mais recente é o que importa)
    try {
        if ((Test-Path -LiteralPath $arq) -and (Get-Item -LiteralPath $arq).Length -gt $maxBytes) {
            $linhas = @(Get-Content -LiteralPath $arq -Encoding UTF8)
            $manter = $linhas[([int]($linhas.Count / 2))..($linhas.Count - 1)]
            Set-Content -LiteralPath $arq -Value $manter -Encoding UTF8
        }
    } catch {}
}
function Add-LogDetalhado([string]$arq, [string[]]$linhas) {
    # Log estruturado (uma linha por fato, 'chave=valor'). Sem caminhos, sem nome de usuário, sem senhas.
    try {
        $carimbo = (Get-Date).ToString('yyyy-MM-ddTHH:mm:ss')
        $texto = $linhas | ForEach-Object { "$carimbo $_" }
        Add-Content -LiteralPath $arq -Value $texto -Encoding UTF8 -ErrorAction Stop
        Limitar-Arquivo $arq 300000
    } catch {}
}

# Disfarce do ARQUIVO do programa (2026-12-03): nome e ícone do .exe escolhidos na instalação. Mesma lista de
# icones_marcas.py (APARENCIAS_DISCRETAS + nome_arquivo_discreto); o teste 1_teste_instalador_tabela_de_disfarces.py
# confere que as duas são iguais. Cada linha: chave, título (metadados do .exe), nome do arquivo.
$DISFARCES = @(
    @('calculadora', 'Calculadora', 'Calculadora.exe'),
    @('notas', 'Bloco de Notas', 'Bloco de Notas.exe'),
    @('pdf', 'Leitor de PDF', 'Leitor de PDF.exe'),
    @('planilha', 'Planilha de Contas', 'Planilha de Contas.exe'),
    @('agenda', 'Agenda', 'Agenda.exe'),
    @('limpeza', 'Limpeza Profunda', 'Limpeza Profunda.exe'),
    @('fotos', 'Visualizador de Fotos', 'Visualizador de Fotos.exe'),
    @('musica', 'Player de Música', 'Player de Musica.exe'),
    @('conversor', 'Conversor de Unidades', 'Conversor de Unidades.exe'),
    @('clima', 'Clima', 'Clima.exe'),
    @('arquivos', 'Arquivos', 'Arquivos.exe'),
    @('gravador', 'Gravador de Voz', 'Gravador de Voz.exe'),
    @('documento', 'Documento de Texto', 'Documento de Texto.exe'),
    @('sistema', 'Informações do Sistema', 'Informacoes do Sistema.exe'),
    @('slides', 'Apresentação de Slides', 'Apresentacao de Slides.exe')
)
# Onde cada disfarce convence mais (2026-12-09), mostrado entre parênteses na lista do instalador: 'pendrive' = ferramentas
# portáteis que as pessoas costumam carregar num pendrive; 'pc' = programas que já vêm em todo computador; 'ambos'.
$DISFARCE_USO = @{
    calculadora = 'ambos'; notas = 'ambos'; pdf = 'pendrive'; planilha = 'ambos'; agenda = 'pc'
    limpeza = 'pc'; fotos = 'pendrive'; musica = 'pendrive'; conversor = 'pendrive'; clima = 'pc'
    arquivos = 'pc'; gravador = 'pc'; documento = 'ambos'; sistema = 'pendrive'; slides = 'ambos'
}
# Nomes de disfarce que já existiram e foram trocados (2026-12-09; o Relógio saiu no mesmo dia): ainda são reconhecidos para o instalador remover o programa antigo.
$NOMES_EXE_ANTIGOS = @('Cronometro.exe', 'Lista de Tarefas.exe', 'Leitor de Ebooks.exe', 'Tabela de Calculo.exe', 'Relogio.exe')
$NOMES_EXE_POSSIVEIS = @('CofreSenhas.exe') + @($DISFARCES | ForEach-Object { $_[2] }) + $NOMES_EXE_ANTIGOS

# Arquivos do cofre que ficam escondidos e protegidos na pasta (Oculto + Sistema + Somente leitura). Só o
# CofreSenhas.exe (e qualquer .bat, por segurança) continua visível -- é a ÚNICA coisa que deve aparecer na pasta:
# não existe mais nenhum .bat nem .sha256 "ao lado" do programa (versões antigas tinham Abrir_Cofre.bat +
# CofreSenhas.sha256; removidos de propósito -- ver comentário de NOMES_APOIO_FIXOS em cofre_senhas.py). É camada
# de discrição/anti-acidente: quem ligar "mostrar ocultos" ainda vê os arquivos; o conteúdo é protegido pela cifra
# e pelo BitLocker. Mesma lista do programa (arquivos_de_apoio em cofre_senhas.py).
function Nomes-De-Apoio([string]$pasta) {
    try {
        Get-ChildItem -LiteralPath $pasta -Force -ErrorAction Stop | Where-Object {
            $n = $_.Name
            ($n -notin $NOMES_EXE_POSSIVEIS) -and ($n -notlike '*.bat') -and
            ($n -like 'cofre.dat*' -or $n -like 'CofreSenhas*' -or $n -in @('avisos_vistos.json', 'instalacao_detalhada.log', 'logs', 'exigir_ntfs.txt', '.tmp_cofre'))
        }
    } catch { @() }
}
function Revelar-Apoio([string]$pasta) {
    # Tira Oculto/Sistema/Somente leitura (7 = 1+2+4): o instalador precisa gravar por cima dos arquivos.
    $n = 0
    foreach ($i in (Nomes-De-Apoio $pasta)) {
        try { $i.Attributes = [IO.FileAttributes]([int]$i.Attributes -band (-bnot 7)); $n++ } catch {}
    }
    return $n
}
function Ocultar-Apoio([string]$pasta) {
    # Arquivos: Oculto+Sistema+Somente leitura (7). Pastas: Oculto+Sistema (6).
    # Repete cada item até 5x (meio segundo entre tentativas): o antivírus costuma travar por um instante
    # um .exe RECÉM-ESCRITO para escaneá-lo, e nesse instante alterar atributos falha (achado real: o usuário
    # viu CofreSenhas.exe/.sha256 ainda visíveis logo depois da instalação terminar). Sem essa espera, uma
    # falha assim ficava silenciosa (o catch{} engolia o erro) e o arquivo nunca mais era escondido.
    $n = 0; $falhou = @()
    foreach ($i in (Nomes-De-Apoio $pasta)) {
        $marca = if ($i.PSIsContainer) { 6 } else { 7 }
        $ok = $false
        for ($t = 0; $t -lt 5 -and -not $ok; $t++) {
            try { $i.Attributes = [IO.FileAttributes]([int]$i.Attributes -bor $marca); $ok = $true }
            catch { Start-Sleep -Milliseconds 500 }
        }
        if ($ok) { $n++ } else { $falhou += $i.Name }
    }
    return @{ n = $n; falhou = $falhou }
}
function Get-InstalacaoLegada([string]$destino) {
    $pasta = Join-Path $destino 'CofreSenhas'
    if (-not (Test-Path -LiteralPath $pasta -PathType Container)) { return $null }
    $itemPasta = Get-Item -LiteralPath $pasta -Force -ErrorAction Stop
    $itens = @(Get-ChildItem -LiteralPath $pasta -Force -File -ErrorAction Stop)
    $nomesPrograma = @('CofreSenhas.exe', 'CofreSenhas-arm64.exe', 'Abrir_Cofre.bat',
                       'CofreSenhas.sha256', 'CofreSenhas-arm64.sha256', 'cofre_senhas.py', 'icones_marcas.py')
    $programas = @($itens | Where-Object { $_.Name -in $nomesPrograma } | ForEach-Object { $_.Name })
    $cofres = @($itens | Where-Object { $_.Name -like 'cofre.dat*' } | ForEach-Object { $_.Name })
    $chaves = @($itens | Where-Object { $_.Extension -ieq '.key' } | ForEach-Object { $_.Name })
    if ($programas.Count -eq 0 -and $cofres.Count -eq 0 -and $chaves.Count -eq 0) { return $null }
    return [pscustomobject]@{
        Path = $pasta
        Programas = $programas
        Cofres = $cofres
        Chaves = $chaves
        ReparsePoint = [bool]($itemPasta.Attributes -band [IO.FileAttributes]::ReparsePoint)
    }
}
function Get-OpcaoInstalacaoLegada([string]$resposta) {
    $opcao = "$resposta".Trim()
    if (-not $opcao) { return '2' }
    return $opcao
}
function Remove-ProgramaLegado([string]$pasta) {
    $nomes = @('CofreSenhas.exe', 'CofreSenhas-arm64.exe', 'Abrir_Cofre.bat',
               'CofreSenhas.sha256', 'CofreSenhas-arm64.sha256', 'cofre_senhas.py', 'icones_marcas.py')
    $removidos = @()
    $falhas = @()
    foreach ($nome in $nomes) {
        $caminho = Join-Path $pasta $nome
        if (-not (Test-Path -LiteralPath $caminho -PathType Leaf)) { continue }
        try {
            Remove-Item -LiteralPath $caminho -Force -ErrorAction Stop
            if (Test-Path -LiteralPath $caminho) { $falhas += $nome }
            else { $removidos += $nome }
        } catch {
            $falhas += "$nome ($($_.Exception.Message))"
        }
    }
    return [pscustomobject]@{ Removidos = @($removidos); Falhas = @($falhas) }
}

function Instalar-Cofre([string]$LetraPedida = '') {
    $ErrorActionPreference = 'Continue'
    $ProgressPreference = 'SilentlyContinue'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    # Nunca deixa __pycache__\ para trás em nenhum Python chamado por este instalador (o teste do passo 4
    # já roda dentro de _cb, que é apagado no fim, mas isso garante que nada escape em nenhum cenário).
    $env:PYTHONDONTWRITEBYTECODE = '1'

    # Título de etapa + BARRA DE PROGRESSO em texto (funciona em qualquer console, mesmo com a saída redirecionada).
    # O título vem como "n/5  Texto": a barra mostra quantas etapas já foram concluídas antes desta.
    function Barra([int]$feitas, [int]$total) {
        $largura = 30
        $pct = [int][math]::Floor(100 * $feitas / [math]::Max(1, $total))
        $cheio = [int][math]::Floor($largura * $feitas / [math]::Max(1, $total))
        Write-Host ("   [{0}{1}] {2}%" -f ('#' * $cheio), ('.' * ($largura - $cheio)), $pct) -ForegroundColor Cyan
    }
    function Linha([string]$c, [ConsoleColor]$cor = 'DarkGray') { Write-Host ("   " + ($c * 64)) -ForegroundColor $cor }
    function Etapa([string]$t) {
        # Cada etapa abre com um quadro de "=" (título + barra de progresso) e fecha, em Marca, com uma linha "[OK] ... concluída".
        Write-Host ""
        Write-Host ""
        Linha '=' Cyan
        $m = [regex]::Match($t, '^(\d+)/(\d+)\s+(.*)$')
        if ($m.Success) {
            $n = [int]$m.Groups[1].Value; $tot = [int]$m.Groups[2].Value
            if ($n -ge 1) { Write-Host ("   ETAPA {0} DE {1}  -  {2}" -f $n, $tot, $m.Groups[3].Value) -ForegroundColor White }
            else          { Write-Host ("   PREPARAÇÃO  -  {0}" -f $m.Groups[3].Value) -ForegroundColor White }
            Linha '=' Cyan
            Barra ([math]::Max(0, $n - 1)) $tot
        } else {
            Write-Host "   $t" -ForegroundColor White
            Linha '=' Cyan
        }
        Linha '-'
    }
    function Ok([string]$t)    { Write-Host "   [OK] $t" -ForegroundColor Green }
    function Info([string]$t)  { Write-Host "   $t" -ForegroundColor Gray }
    function Erro([string]$t)  { try { $estadoT.erro = $t } catch {}; Write-Host ""; Write-Host "   [ERRO] $t" -ForegroundColor Red }
    # Separador visual simples: usado para respirar o texto entre blocos de informação e a pergunta que vem a
    # seguir, para não virar uma parede de texto só (achado de usabilidade 2026-11-13: usuário relatou dificuldade
    # de entender a tela por tudo vir grudado -- aqui é só espaçamento/organização, nenhuma pergunta de segurança
    # foi removida nem simplificada).
    function Sep() { Write-Host "   ----------------------------------------------------------------" -ForegroundColor DarkGray }

    # Ambiente limpo: variáveis do Python/pip/compilador de quem chamou não influenciam a compilação
    Get-ChildItem Env: | Where-Object { $_.Name -match '^(PYTHON|PIP_|NUITKA_|CC$|CXX$|CFLAGS$|CXXFLAGS$|CPPFLAGS$|LDFLAGS$)' } |
        ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" -ErrorAction SilentlyContinue }
    # QuickEdit do console: um clique na janela PAUSA toda a saída até você apertar ENTER, o que parece
    # travamento total numa compilação longa. Desligado aqui e RESTAURADO ao terminar (qualquer que seja o motivo).
    $modoConsoleOriginal = $null; $hc = $null
    try {
        Add-Type -Namespace W -Name C -MemberDefinition @'
[DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int h);
[DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out uint m);
[DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m);
'@ -ErrorAction Stop
        $hc = [W.C]::GetStdHandle(-10); $mc = [uint32]0
        if ([W.C]::GetConsoleMode($hc, [ref]$mc)) {
            $modoConsoleOriginal = $mc          # restaurado no 'finally' (o console do usuário volta como estava)
            [void][W.C]::SetConsoleMode($hc, [uint32](($mc -band [uint32]4294967231) -bor [uint32]128))
        }
    } catch {}
    Clear-Host
    Write-Host "INSTALADOR DO ARCA — COFRE DE SEGURANÇA" -ForegroundColor Cyan
    Write-Host "Não feche esta janela. A 1ª compilação leva de 5 a 20 minutos; as seguintes são bem mais rápidas." -ForegroundColor Cyan
    Write-Host "Se algo falhar, é só rodar de novo: o que já foi baixado e compilado fica guardado e é aproveitado." -ForegroundColor Cyan
    Write-Host "A cada 5 segundos a compilação mostra que está viva, a fase atual e o tempo restante." -ForegroundColor Cyan
    Write-Host ""
    Linha '='  Cyan
    Write-Host "   O QUE VAI ACONTECER" -ForegroundColor White
    Linha '-'
    Write-Host "   Preparação  Escolher onde instalar e conferir o pendrive/disco" -ForegroundColor Gray
    Write-Host "   Etapa 1/5   Conferir os arquivos-fonte (nada é compilado antes de conferir)" -ForegroundColor Gray
    Write-Host "   Etapa 2/5   Verificar o Python" -ForegroundColor Gray
    Write-Host "   Etapa 3/5   Instalar as bibliotecas (ambiente isolado, com verificação de hash)" -ForegroundColor Gray
    Write-Host "   Etapa 4/5   Testar o cofre antes de compilar" -ForegroundColor Gray
    Write-Host "   Etapa 5/5   Compilar o programa (5 a 20 minutos)  <-- só começa depois das etapas 1 a 4 passarem" -ForegroundColor Gray
    Linha '='  Cyan
    # MODO TESTE (opt-in, NUNCA ligado por padrão): só existe para testar em máquina virtual/Sandbox descartável,
    # onde quem aperta ENTER e quem "entregou" o arquivo são a MESMA pessoa -- aí as perguntas de segurança (pasta,
    # SIM, SHA-256) não defendem contra ninguém, só atrasam o teste. Numa instalação de verdade (pendrive, PC do
    # usuário) essa variável nunca é definida, então o fluxo todo continua 100% interativo como sempre foi.
    # NUNCA defina COFRE_TESTE_SANDBOX=1 fora de uma VM/Sandbox jogável fora.
    $testeSandbox = ("$env:COFRE_TESTE_SANDBOX" -eq '1')
    if ($testeSandbox) {
        Write-Host ""
        Write-Host "   ======================== MODO TESTE (COFRE_TESTE_SANDBOX=1) ========================" -ForegroundColor Magenta
        Write-Host "   As perguntas de local/pasta/SIM/SHA-256 serão respondidas SOZINHAS (sem pedir nada a você)." -ForegroundColor Magenta
        Write-Host "   Isso só é seguro aqui porque é uma máquina de teste descartável. NUNCA use isto numa instalação real." -ForegroundColor Magenta
        Write-Host "   ======================================================================================" -ForegroundColor Magenta
    }

    # Cronômetro por etapa: a tabela com os tempos aparece no fim (ou quando algo falha)
    $cron = [Diagnostics.Stopwatch]::StartNew()
    $tempos = New-Object System.Collections.ArrayList
    $estadoT = @{ ultimo = 0.0 }
    function Marca([string]$nome) {
        $agora = $cron.Elapsed.TotalSeconds
        [void]$tempos.Add([pscustomobject]@{ Etapa = $nome; Tempo = ('{0:N0} s' -f ($agora - $estadoT.ultimo)) })
        $gasto = $agora - $estadoT.ultimo
        $estadoT.ultimo = $agora
        Write-Host ""
        Linha '-'
        Write-Host ("   [OK] {0}: concluída em {1:N0} s" -f $nome, $gasto) -ForegroundColor Green
    }
    function Mostrar-Tempos {
        if ($tempos.Count -gt 0) {
            Write-Host ""
            Write-Host "Tempo de cada etapa (total $([math]::Round($cron.Elapsed.TotalMinutes, 1)) min):" -ForegroundColor Cyan
            ($tempos | Format-Table -AutoSize | Out-String).TrimEnd() | Write-Host
        }
    }

    # ------------------------------------------------------------------
    Etapa "0/5  Onde instalar o cofre"
    $sistema = $env:SystemDrive.TrimEnd(':').ToUpper()
    $discos = @(Get-CimInstance Win32_LogicalDisk -ErrorAction SilentlyContinue |
                Where-Object { $_.DeviceID.TrimEnd(':').ToUpper() -ne $sistema -and $_.DriveType -in 2, 3 })
    if ($discos.Count -gt 0) {
        Info "Discos removíveis/externos encontrados neste computador:"
        foreach ($dsk in $discos) {
            $tipo = if ($dsk.DriveType -eq 2) { 'pendrive' } else { 'disco externo/fixo' }
            $livre = if ($dsk.FreeSpace) { '{0:N1} GB livres' -f ($dsk.FreeSpace / 1GB) } else { 'TRANCADO (BitLocker?)' }
            Info "  - $($dsk.DeviceID)  $($dsk.VolumeName)  [$tipo, $livre]"
        }
    } else {
        Info "Nenhum pendrive/disco externo encontrado agora."
    }
    $padrao = if ($discos | Where-Object { $_.DeviceID -eq 'H:' }) { 'H' }
              elseif ($discos | Where-Object { $_.DriveType -eq 2 }) { ($discos | Where-Object { $_.DriveType -eq 2 } | Select-Object -First 1).DeviceID.TrimEnd(':') }
              else { '' }
    if ($LetraPedida) { $padrao = "$LetraPedida".Trim().TrimEnd(':', '\').ToUpper() }   # a letra do .bat é só a SUGESTÃO
    # Sempre pergunta onde instalar: pendrive (recomendado) ou uma pasta no computador.
    if (-not $testeSandbox) {
        Write-Host ""
        Sep
        Write-Host "   Boas-vindas! Este instalador monta o seu cofre de senhas em 3 passos:" -ForegroundColor White
        Write-Host "     1. escolher ONDE instalar (pendrive ou pasta no computador)"
        Write-Host "     2. escolher COMO o arquivo aparece (nome e ícone normais ou de disfarce)"
        Write-Host "     3. conferir o resumo e começar (leva de 5 a 20 minutos; é só esperar)"
        Write-Host ""
        Write-Host "   Dicas: V = voltar uma pergunta  |  N = cancelar  |  ENTER aceita a opção recomendada." -ForegroundColor DarkGray
        Write-Host "   Antes de compilar você vê um resumo e ainda pode cancelar." -ForegroundColor DarkGray
        Sep
    }
    $voltarMenu = $false
    do {   # 'V' (voltar) nas perguntas de baixo retorna a esta escolha (2026-12-03)
    $voltarMenu = $false
    $modoPc = $false; $pastaPc = $null
    $onde = ''
    if ($testeSandbox) {
        $onde = '2'
        Info "[MODO TESTE] respondendo sozinho: 2 = NO COMPUTADOR"
    } else {
        for ($q = 0; $q -lt 5 -and $onde -notin '1', '2'; $q++) {
            Write-Host ""
            Sep
            Write-Host "   PASSO 1 DE 3  -  ONDE INSTALAR" -ForegroundColor Cyan
            Write-Host "   Onde você quer instalar o cofre?" -ForegroundColor White
            Write-Host ""
            Write-Host "     1 = PORTÁTIL" -ForegroundColor Cyan
            Write-Host "         pendrive ou disco externo. RECOMENDADO: você leva o cofre com você"
            Write-Host "         e protege com BitLocker To Go."
            Write-Host ""
            Write-Host "     2 = NO COMPUTADOR" -ForegroundColor Cyan
            Write-Host "         uma pasta neste PC, trancada pelas permissões do Windows"
            Write-Host "         (só a sua conta acessa)."
            Sep
            $onde = "$(Read-Host '   Digite 1 ou 2  [ENTER = 1, recomendado]')".Trim()
            if (-not $onde) { $onde = '1' }
        }
    }
    if ($onde -notin '1', '2') { Erro "Escolha 1 (pendrive) ou 2 (pasta no computador) e rode de novo."; return }
    $letra = $null
    if ($onde -eq '2') {
        $modoPc = $true
        $padraoPasta = Join-Path $env:USERPROFILE 'CofreSenhas'
        Write-Host ""
        Sep
        Write-Host "   ATENÇÃO - instalação no computador:" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "   A pasta será trancada para a SUA conta do Windows (permissões NTFS)." -ForegroundColor Yellow
        Write-Host "   Quem usar a sua conta, ou tiver acesso ao disco desligado, ainda poderá" -ForegroundColor Yellow
        Write-Host "   copiar o cofre.dat (que continua CIFRADO) e trocar o programa por um falso." -ForegroundColor Yellow
        Write-Host ""
        Write-Host "   Recomendado:" -ForegroundColor Yellow
        Write-Host "     - Ligue o BitLocker no disco" -ForegroundColor Yellow
        Write-Host "     - Use senha forte no Windows" -ForegroundColor Yellow
        Write-Host "     - No cofre, ative 'Computadores autorizados' com o reforço do Windows" -ForegroundColor Yellow
        Write-Host "     - Guarde a chave de acesso (.key) separada, num pendrive à parte" -ForegroundColor Yellow
        Sep
        for ($i = 0; $i -lt 5 -and -not $letra; $i++) {
            # Pasta padrão + confirmação num SÓ passo: um ENTER aceita e já confirma a pasta recomendada (achado de
            # usabilidade 2026-11-13: ter uma pergunta de pasta e DEPOIS uma pergunta "SIM" separada só pra confirmar
            # o mesmo valor padrão era um clique a mais sem ganho de segurança nenhum). Só quando a pessoa digita uma
            # pasta DIFERENTE da padrão é que ainda pede uma confirmação extra (SIM) -- aí sim vale a pena perguntar de
            # novo, porque é um destino que ela escreveu, não um que o próprio instalador sugeriu.
            if ($testeSandbox) {
                $resp = $padraoPasta
                $usouPadrao = $true
                Info "[MODO TESTE] usando a pasta padrão sozinho: $resp"
            } else {
                $resp = "$(Read-Host "   Instalar o cofre em $padraoPasta ? [ENTER = sim / digite outra pasta / V = voltar / N = cancelar]")".Trim().Trim('"')
                if ($resp -match '^[nN]$') { Erro "Cancelado pelo usuário."; return }
                if ($resp -match '^[vV]$') { Info "Voltando à escolha de onde instalar."; $voltarMenu = $true; break }
                $usouPadrao = (-not $resp)
                if ($usouPadrao) { $resp = $padraoPasta }
            }
            if (-not $usouPadrao) { if ($resp -match '^\\\\' -or -not [IO.Path]::IsPathRooted($resp) -or $resp -match '\.\.') { Info "Digite um caminho completo de um disco local, por exemplo: D:\CofreSenhas"; continue } } { Info "Digite um caminho completo de um disco local, por exemplo: D:\CofreSenhas"; continue }
            $resp = $resp.TrimEnd('\')
            if (-not $usouPadrao) { if ($resp.Length -gt 40) { Info "Caminho comprido demais ($($resp.Length) caracteres; máximo 40): a compilação usa muitos subníveis e o Windows limita o caminho. Use uma pasta mais curta."; continue } }
            $raizResp = [IO.Path]::GetPathRoot($resp)
            if ($resp.TrimEnd('\') -eq $raizResp.TrimEnd('\')) { Info "Escolha uma PASTA (por exemplo $($raizResp)CofreSenhas), não a raiz do disco."; continue }
            if (-not (Test-Path -LiteralPath $raizResp)) { Info "O disco $raizResp não está acessível."; continue }
            if ($testeSandbox) { Info "[MODO TESTE] confirmando sozinho a instalação em $resp" }
            elseif ($usouPadrao) { Ok "pasta padrão confirmada: $resp" }
            elseif ((Read-Host "   Confirma: digite SIM para instalar em $resp") -ne 'SIM') { Info "Não confirmado. Escolha outra pasta."; continue }
            try { New-Item -ItemType Directory -Path $resp -Force -ErrorAction Stop | Out-Null }
            catch { Info "Não consegui criar a pasta: $($_.Exception.Message)"; continue }
            # Permissões reais do Windows (ACL): só a SUA conta e o SISTEMA acessam a pasta; outras contas recebem "Acesso negado".
            # Os arquivos criados depois herdam isso. Em disco FAT/exFAT não existe ACL: aí o aviso acima continua valendo.
            try {
                $meuSid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
                $saidaAcl = & icacls.exe $resp /inheritance:r /grant:r "*${meuSid}:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F" 2>&1 | Out-String
                $codigoAcl = $LASTEXITCODE
                if ($codigoAcl -eq 0) {
                    $saidaRemocao = & icacls.exe $resp /remove:g "*S-1-1-0" "*S-1-5-11" "*S-1-5-32-545" 2>&1 | Out-String
                    $codigoAcl = $LASTEXITCODE
                    if ($codigoAcl -ne 0) { $saidaAcl += $saidaRemocao }
                }
                if ($codigoAcl -eq 0) { Ok "pasta trancada: só a sua conta do Windows (e o sistema) acessa $resp" }
                else { Info "aviso: não consegui restringir as permissões da pasta (disco sem NTFS?): $($saidaAcl.Trim())" }
            } catch { Info "aviso: não consegui restringir as permissões da pasta: $($_.Exception.Message)" }
            $pastaPc = $resp
            $letra = $raizResp.Substring(0, 1).ToUpper()
        }
        if ($voltarMenu) { continue }
        if (-not $letra) { Erro "Nenhuma pasta válida escolhida."; return }
    }
    if (-not $letra) {
        Write-Host ""
        Sep
        Write-Host "   Em qual pendrive ou disco externo instalar?" -ForegroundColor White
        Write-Host "   Digite SÓ A LETRA que aparece na lista acima (por exemplo: H)."
        Write-Host "   O disco do Windows ($($sistema):) nunca é aceito: o cofre não fica nele." -ForegroundColor Gray
        Sep
    }
    for ($i = 0; $i -lt 5 -and -not $letra; $i++) {
        if ($i -eq 0 -and $LetraPedida -and -not $padrao) { $resp = $LetraPedida; Info "pendrive informado: $resp" }
        else {
            $resp = Read-Host "Letra do pendrive onde o cofre vai ficar (V = voltar)$(if ($padrao) { " [ENTER = $padrao]" })"
            if (-not $resp) { $resp = $padrao }
            if ("$resp".Trim() -match '^[vV2]$') { Info "Voltando à escolha de onde instalar."; $voltarMenu = $true; break }
        }
        $resp = "$resp".Trim().TrimEnd(':', '\').ToUpper()
        if ($resp -notmatch '^[A-Z]$') { Info "Digite só a letra, por exemplo: H"; continue }
        if ($resp -eq $sistema) { Info "O cofre NUNCA vai para o disco do Windows ($($sistema):). Escolha o pendrive."; continue }
        $dsk = $discos | Where-Object { $_.DeviceID.TrimEnd(':').ToUpper() -eq $resp }
        if (-not $dsk) { Info "$($resp): não é um disco removível/externo desta lista. Escolha uma das letras mostradas acima."; continue }
        if (-not (Test-Path "$($resp):\")) { Info "O disco $($resp): não está acessível. Se tiver BitLocker, desbloqueie-o e digite de novo."; continue }
        if ($dsk.DriveType -ne 2) {
            # SSD portátil aparece como disco fixo: permitido, mas só com confirmação explícita
            Write-Host "   $($resp): é um disco FIXO/externo (não um pendrive). Um SSD portátil serve; um disco interno do PC não." -ForegroundColor Yellow
            if ((Read-Host "   Digite SIM para instalar o cofre em $($resp): mesmo assim") -ne 'SIM') { Info "Não confirmado. Escolha outra letra."; continue }
        }
        $letra = $resp
        Ok "pendrive escolhido: $($letra):"
    }
    if ($voltarMenu) { continue }
    if (-not $letra) { Erro "Nenhum pendrive válido escolhido."; return }
    } while ($voltarMenu)
    # ---- Aparência do arquivo (disfarce): nome e ícone do programa já saem camuflados (2026-12-03) ----
    $nomeExe = 'CofreSenhas.exe'; $disfarceChave = ''; $disfarceTitulo = ''
    if (-not $testeSandbox) {
        Write-Host ""
        Sep
        Write-Host "   PASSO 2 DE 3  -  COMO O ARQUIVO APARECE" -ForegroundColor Cyan
        Write-Host "   Como o arquivo do programa deve aparecer na pasta?" -ForegroundColor White
        Write-Host "   (só o nome e o ícone do arquivo; o cofre por dentro é sempre o mesmo)"
        Write-Host ""
        Write-Host "      0 = Normal  (CofreSenhas.exe)" -ForegroundColor Cyan
        Write-Host "   Entre parênteses: onde o disfarce convence mais. Em verde: os que combinam com a sua instalação ($(if ($modoPc) { 'no computador' } else { 'em pendrive' }))." -ForegroundColor Gray
        for ($k = 0; $k -lt $DISFARCES.Count; $k++) {
            $uso = $DISFARCE_USO[$DISFARCES[$k][0]]
            $dica = switch ($uso) { 'pendrive' { '(melhor para pendrive)' } 'pc' { '(melhor para PC)' } default { '(serve no pendrive e no PC)' } }
            $combina = ($uso -eq 'ambos') -or ($uso -eq 'pc' -and $modoPc) -or ($uso -eq 'pendrive' -and -not $modoPc)
            Write-Host ("     {0,2} = {1}  {2}" -f ($k + 1), $DISFARCES[$k][2], $dica) -ForegroundColor $(if ($combina) { 'Green' } else { 'Cyan' })
        }
        Sep
        for ($q = 0; $q -lt 5; $q++) {
            $rd = "$(Read-Host '   Digite o número  [ENTER = 0, normal]')".Trim()
            if (-not $rd -or $rd -eq '0') { break }
            if ($rd -match '^\d{1,2}$' -and [int]$rd -ge 1 -and [int]$rd -le $DISFARCES.Count) {
                $d = $DISFARCES[[int]$rd - 1]
                $disfarceChave = $d[0]; $disfarceTitulo = $d[1]; $nomeExe = $d[2]
                break
            }
            Info "Digite um número da lista, ou só ENTER para o normal."
        }
    }
    if ($disfarceChave) { Ok "arquivo do programa: $nomeExe (disfarce)" } else { Info "arquivo do programa: $nomeExe" }
    $dskEsc = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($letra):'" -ErrorAction SilentlyContinue | Select-Object -First 1
    $fsEsc = if ($dskEsc) { "$($dskEsc.FileSystem)" } else { '' }
    $avisoFs = Get-AvisoSistemaArquivos $fsEsc
    if ($avisoFs -and -not $modoPc) {
        Write-Host ""
        Write-Host "   ============================ ATENÇÃO ============================" -ForegroundColor Red
        Write-Host "   $avisoFs" -ForegroundColor Red
        Write-Host "   O cofre.dat é CIFRADO (isso continua valendo), mas o programa (.exe -- a única coisa de fora" -ForegroundColor Yellow
        Write-Host "   dele nesta pasta) poderia ser trocado por um programa falso. O BITLOCKER TO GO É OBRIGATÓRIO neste caso (cifra o" -ForegroundColor Yellow
        Write-Host "   pendrive inteiro quando removido e impede trocar o programa). NTFS é recomendado, mas não substitui o BitLocker." -ForegroundColor Yellow
        Write-Host "   Conferir o SHA-256 anotado em papel antes de abrir o cofre continua sendo a defesa principal." -ForegroundColor Yellow
        Write-Host "   =================================================================" -ForegroundColor Red
        Write-Host ""
    }
    $destino = if ($modoPc) { $pastaPc } else { "$($letra):\" }
    if ($avisoFs -and -not $modoPc) {
        $marcadorNtfs = Join-Path $destino 'exigir_ntfs.txt'
        Sep
        $respostaNtfs = Read-Host "   Deseja ativar a opção de exigir NTFS e recusar FAT32/exFAT? Digite SIM para ativar [ENTER = não]"
        if ($respostaNtfs -eq 'SIM') {
            try {
                Set-Content -LiteralPath $marcadorNtfs -Value 'Exige NTFS/ReFS: escolhido pelo dono na instalação.' -Encoding UTF8
                Ok "opção escolhida: esta cópia recusa FAT32/exFAT (exigir_ntfs.txt)"
            } catch {
                Info "não consegui ativar a opção NTFS: $($_.Exception.Message)"
            }
        } else {
            Remove-Item -LiteralPath $marcadorNtfs -Force -ErrorAction SilentlyContinue
            Info "opção não ativada: esta cópia continua como só-alerta em FAT32/exFAT"
        }
    }
    $confirmouVersaoAnterior = $false
    $instalacaoLegada = Get-InstalacaoLegada $destino
    if ($instalacaoLegada) {
        if ($instalacaoLegada.ReparsePoint) {
            Info "Encontrei $($instalacaoLegada.Path), mas ela é um link/junção. Por segurança, não vou atualizar nem apagar o conteúdo dela."
        } else {
            Write-Host ""
            Sep
            Write-Host "   Encontrei uma versão/pasta antiga em $($instalacaoLegada.Path)." -ForegroundColor Yellow
            if ($instalacaoLegada.Cofres.Count -gt 0 -or $instalacaoLegada.Chaves.Count -gt 0) {
                Write-Host "   Há $($instalacaoLegada.Cofres.Count) arquivo(s) do cofre e $($instalacaoLegada.Chaves.Count) chave(s)." -ForegroundColor Yellow
                Write-Host "   Atualizar não apaga o cofre, os backups nem as chaves; a próxima tela oferece separadamente a opção APAGAR." -ForegroundColor Green
            }
            Write-Host "     1 = ATUALIZAR nessa pasta: substitui o programa antigo e mantém os dados (digite 1)"
            Write-Host "     2 = Instalar em $destino e deixar a pasta antiga intacta (ENTER = 2)"
            Write-Host "         O cofre e as chaves da pasta antiga não serão movidos para o novo destino."
            if ($instalacaoLegada.Programas.Count -gt 0) {
                Write-Host "     3 = Apagar só os arquivos antigos do programa; manter cofre, backups e chaves"
            }
            if ($testeSandbox) {
                $opcaoLegada = '1'
                Info "[MODO TESTE] atualizando no local antigo; dados preservados."
            } else {
                Sep
                $opcaoLegada = Get-OpcaoInstalacaoLegada (Read-Host "   Escolha 1, 2 ou 3 [ENTER = 2]")
                Sep
            }
            if ($opcaoLegada -eq '1') {
                $destino = $instalacaoLegada.Path
                $confirmouVersaoAnterior = $true
                [void](Revelar-Apoio $destino)
                Ok "a instalação antiga será atualizada no mesmo local; os arquivos do cofre serão mantidos"
            } elseif ($opcaoLegada -eq '2') {
                Info "A pasta antiga será mantida intacta; o novo programa será instalado em $destino."
            } elseif ($opcaoLegada -eq '3' -and $instalacaoLegada.Programas.Count -gt 0) {
                if (-not $testeSandbox -and -not (Confirmar-PalavraApagar (Read-Host "Para apagar somente o programa antigo, digite APAGAR"))) {
                    Info "Cancelado: a versão antiga, o cofre, os backups e as chaves foram mantidos. Instalação interrompida."
                    return
                }
                [void](Revelar-Apoio $instalacaoLegada.Path)
                $remocao = Remove-ProgramaLegado $instalacaoLegada.Path
                if ($remocao.Falhas.Count -gt 0) {
                    Erro "Não consegui remover todos os arquivos antigos do programa: $($remocao.Falhas -join ', '). Nada do cofre foi apagado."
                    return
                }
                Ok "arquivos antigos do programa removidos; cofre, backups e chaves permanecem em $($instalacaoLegada.Path)"
            } else {
                Erro "Escolha inválida. Nada da instalação antiga foi alterado."
                return
            }
        }
    }
    $exeExistente = @($NOMES_EXE_POSSIVEIS | ForEach-Object { Join-Path $destino $_ } | Where-Object { (Test-Path -LiteralPath $_ -PathType Leaf) -and ((Get-Item -LiteralPath $_).Length -gt 20MB) }) | Select-Object -First 1
    if (-not $confirmouVersaoAnterior -and $exeExistente) {
        Write-Host ""
        Sep   # separação visual: início do bloco "versão já instalada"
        Write-Host "   Já existe uma versão do programa em $destino." -ForegroundColor Yellow
        Write-Host "   A atualização substituirá somente o programa ($(Split-Path -Leaf $exeExistente)); o cofre e as cópias serão mantidos."
        if (-not $testeSandbox -and (Read-Host "   Continuar e atualizar? [ENTER = sim, N = cancelar]").Trim() -match '^[nN]$') {
            Info "Atualização cancelada; nenhum arquivo existente foi alterado."
            return
        }
        if ($testeSandbox) { Info "[MODO TESTE] confirmando atualização do executável existente." }
        Sep   # separação visual: fim do bloco
    }
    $raizObra = if ($modoPc) { $pastaPc } else { "$($letra):" }
    # Compilação dentro do pendrive, numa pasta de nome CURTO na raiz: o compilador C tem arquivos de nome
    # muito comprido, e caminhos longos passam do limite de 260 caracteres do Windows.
    $base = "$raizObra\_cb"
    function Remover-Pasta-Rapida([string]$pasta) {
        if (-not (Test-Path -LiteralPath $pasta)) { return }
        $pai = Split-Path -Parent $pasta
        $lixo = Join-Path $pai ("_cb_lixo_" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
        $cmd = Join-Path $env:SystemRoot 'System32\cmd.exe'
        $estadoT.erroRemocao = ''
        # 1) Sobras da compilação anterior (python/zig/nuitka ainda rodando DENTRO da pasta) seguram a pasta e
        #    impedem renomear/apagar. Só encerra programas cujo arquivo .exe está dentro da própria pasta _cb.
        try {
            foreach ($pr in @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith($pasta + '\', [StringComparison]::OrdinalIgnoreCase) })) {
                try { Stop-Process -Id $pr.Id -Force -ErrorAction Stop; Info "encerrei uma sobra da compilação anterior: $($pr.ProcessName)" } catch {}
            }
        } catch {}
        # 2) Renomear (instantâneo); se algo ainda segura a pasta, tenta de novo por até ~6 s (antivírus, Explorer).
        $renomeou = $false
        for ($t = 1; $t -le 6 -and -not $renomeou; $t++) {
            try { Rename-Item -LiteralPath $pasta -NewName (Split-Path -Leaf $lixo) -ErrorAction Stop; $renomeou = $true }
            catch { $estadoT.erroRemocao = $_.Exception.Message; Start-Sleep -Seconds 1 }
        }
        # 3) Se não renomeou, apaga AGORA e espera terminar (antes disparava em segundo plano e conferia cedo demais).
        #    Se renomeou, a remoção segue em segundo plano.
        try {
            $alvo = if ($renomeou) { $lixo } else { $pasta }
            Start-Process -FilePath $cmd -ArgumentList '/d', '/c', ('rmdir /s /q "{0}"' -f $alvo) -WindowStyle Hidden -Wait:(-not $renomeou) -ErrorAction SilentlyContinue
        } catch {}
    }
    $velha = Join-Path $destino '_compilacao'
    if (Test-Path $velha) { Remove-Item $velha -Recurse -Force -ErrorAction SilentlyContinue }
    # A pasta _cb (ambiente virtual, zig.exe, módulos e cópias dos fontes) é apagada por inteiro e refeita a cada vez:
    # um .exe, zig.exe ou módulo Python plantado ali nunca é executado nem embutido no programa.
    # O que fica entre execuções está em CACHE_PROJETO_NAO_MEXER e só tem o que é conferido por hash (downloads do pip),
    # o cache do compilador (endereçado pelo conteúdo) e o resultado parcial da compilação.
    if (Test-Path $base) {
        Info "Preparando uma pasta de compilacao limpa: a antiga sera renomeada agora e removida em segundo plano."
        Remover-Pasta-Rapida $base
        if (Test-Path $base) {
            Erro "Nao consegui liberar a pasta de compilacao antiga: $base"
            Write-Host ""
            Write-Host "   Motivo informado pelo Windows: $($estadoT.erroRemocao)" -ForegroundColor Gray
            Write-Host ""
            Write-Host "   O que fazer (nesta ordem):" -ForegroundColor White
            Write-Host "     1. Feche OUTRAS janelas deste instalador, do Explorador de Arquivos aberto nessa pasta e do cofre."
            Write-Host "     2. Espere 1 minuto (o antivírus pode estar examinando a pasta) e rode de novo."
            Write-Host "     3. Se continuar, reinicie o computador e rode de novo: a pasta é liberada na inicialização."
            Write-Host "     Nada do seu cofre foi tocado." -ForegroundColor Green
            return
        }
    }
    try { New-Item -ItemType Directory -Path $base -Force -ErrorAction Stop | Out-Null }
    catch { Erro "Não consegui criar $base : $($_.Exception.Message)"; return }
    # Oculto + Sistema (não só Oculto): assim a pasta só aparece se a pessoa ligar DUAS opções do Explorer
    # ("Mostrar itens ocultos" e também "Mostrar arquivos protegidos do sistema operacional", que quase
    # ninguém liga) - menos coisa de bastidor da compilação exposta na tela para alguém mexer por engano
    # ou tentar adulterar. Isso é só discrição (como os arquivos de apoio do cofre já instalado, ver 5.4);
    # quem souber mostrar arquivos de sistema ainda os vê, e a defesa de verdade continua sendo o
    # BitLocker do pendrive e a conferência de hash de cada arquivo usado na compilação.
    try { $pasta = Get-Item $base -Force; $pasta.Attributes = $pasta.Attributes -bor [IO.FileAttributes]::Hidden -bor [IO.FileAttributes]::System } catch {}
    $cache = Join-Path $PSScriptRoot 'CACHE_PROJETO_NAO_MEXER'
    $obra = Join-Path $cache 'compilacao'
    foreach ($d in 'pip', 'zig', 'nuitka', 'compilacao', 'testes') { try { New-Item -ItemType Directory -Path (Join-Path $cache $d) -Force -ErrorAction Stop | Out-Null } catch {} }
    try {
        Set-Content -LiteralPath (Join-Path $cache 'LEIA-ME - NAO MEXER.txt') -Value @'
ATENCAO: ESTA PASTA E GERADA PELO INSTALADOR.
NAO APAGUE, NAO MOVA, NAO RENOMEIE E NAO ALTERE SEUS ARQUIVOS.
Ela guarda o cache permanente do pip, Zig, Nuitka e da compilacao parcial.
O instalador localiza esta pasta pela raiz do projeto e reaproveita seu conteudo.
'@ -Encoding UTF8
        $pc = Get-Item $cache -Force
        $pc.Attributes = $pc.Attributes -bor [IO.FileAttributes]::Hidden -bor [IO.FileAttributes]::System
    } catch {}
    # Migra cache antigo do _cb_cache da unidade somente uma vez, sem deixar outro cache ativo.
    $cacheAntigo = "$raizObra\_cb_cache"
    if ((Test-Path -LiteralPath $cacheAntigo -PathType Container) -and (Get-Item -LiteralPath $cacheAntigo -Force).FullName -ne (Get-Item -LiteralPath $cache -Force).FullName) {
        foreach ($mig in @(@('pip','pip'), @('zig','zig'), @('nk','nuitka'), @('obra','compilacao'))) {
            $origemMig = Join-Path $cacheAntigo $mig[0]
            $destinoMig = Join-Path $cache $mig[1]
            if (Test-Path -LiteralPath $origemMig) {
                try { Get-ChildItem -LiteralPath $origemMig -Force -ErrorAction Stop | Copy-Item -Destination $destinoMig -Recurse -Force -ErrorAction SilentlyContinue } catch {}
            }
        }
        foreach ($arquivoMig in @('obra.chave', 'ultima_duracao_s.txt')) {
            $origemMig = Join-Path $cacheAntigo $arquivoMig
            if (Test-Path -LiteralPath $origemMig) {
                try { Copy-Item -LiteralPath $origemMig -Destination (Join-Path $cache $arquivoMig) -Force -ErrorAction SilentlyContinue } catch {}
            }
        }
        $semAssAntiga = Join-Path $cacheAntigo 'sem_assinatura'
        if (Test-Path -LiteralPath $semAssAntiga -PathType Container) {
            try { Get-ChildItem -LiteralPath $semAssAntiga -Force -ErrorAction Stop | Copy-Item -Destination (Join-Path $cache 'compilacao') -Recurse -Force -ErrorAction SilentlyContinue } catch {}
        }
        try { Remove-Item -LiteralPath $cacheAntigo -Recurse -Force -ErrorAction SilentlyContinue } catch {}
    }
    function Limpar-Obra { Get-ChildItem -LiteralPath $obra -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue }
    $logsDir = Join-Path $destino 'logs'
    $log = Join-Path $base 'log.txt'
    $saidaNk = Join-Path $base 'nuitka-saida.txt'
    $erroNk = Join-Path $base 'nuitka-erros.txt'
    $okFinal = $false
    try {   # tudo daqui até o fim: o 'finally' apaga a pasta de compilação e guarda só o LOG no pendrive
    $env:NUITKA_CACHE_DIR = Join-Path $cache 'nuitka'
    $env:ZIG_GLOBAL_CACHE_DIR = Join-Path $cache 'zig'
    $env:ZIG_LOCAL_CACHE_DIR = Join-Path $cache 'zig\l'
    # arquivos temporários da instalação e da compilação também ficam no pendrive
    $tmp = Join-Path $base 't'
    New-Item -ItemType Directory -Path $tmp -Force | Out-Null
    $env:TEMP = $tmp; $env:TMP = $tmp
    try { Start-Transcript -Path $log -Force | Out-Null } catch {}
    Ok "o cofre vai ficar diretamente em $destino"

    # Já existe um cofre neste destino? Pergunta se MANTÉM (padrão) ou APAGA TUDO para recomeçar do zero.
    # Apagar exige digitar a palavra APAGAR; qualquer outra resposta mantém o cofre. Nada é apagado sem isso.
    if (Test-Path -LiteralPath $destino) { [void](Revelar-Apoio $destino) }   # arquivos de uma instalação anterior estão ocultos e somente leitura: libera para atualizar
    $arqsCofre = @(Get-ChildItem -LiteralPath $destino -Force -File -ErrorAction SilentlyContinue |
                   Where-Object {
                       $_.Name -like 'cofre.dat*' -or $_.Name -like '*.key' -or
                       $_.Name -eq 'avisos_vistos.json' -or $_.Name -eq 'instalacao_detalhada.log'
                   })
    if ($arqsCofre.Count -gt 0) {
        Write-Host ""
        Sep   # separação visual: início do bloco "cofre já existe"
        Write-Host "   Já existe um cofre em $destino ($($arqsCofre.Count) arquivo(s): cofre, cópias de segurança e registro)." -ForegroundColor Yellow
        Write-Host "     1 = MANTER o cofre e só atualizar o programa  (recomendado)"
        Write-Host "     2 = APAGAR TUDO e começar do ZERO: cofre, cópias e registro. NÃO TEM VOLTA." -ForegroundColor Red
        $respZero = Read-Host "   Digite 1 ou 2 [ENTER = 1]"
        Sep   # separação visual: fim da pergunta
        if ($respZero.Trim() -eq '2') {
            Write-Host "   Isso apaga TODAS as suas senhas guardadas neste cofre. Se tem backup, ótimo; se não tem, pare agora." -ForegroundColor Red
            $confZero = Read-Host "   Para confirmar digite a palavra APAGAR (qualquer outra coisa mantém o cofre)"
            if (Confirmar-PalavraApagar $confZero) {
                $processosCofre = @(Get-Process -Name 'CofreSenhas' -ErrorAction SilentlyContinue)
                if ($processosCofre.Count -gt 0) {
                    Erro "Feche TODAS as janelas do CofreSenhas antes de apagar os dados. O processo ainda está aberto e pode recriar o cofre."
                    return
                }
                $faltou = @()
                foreach ($arq in $arqsCofre) {
                    try {
                        if ($arq.Length -gt 0 -and $arq.Length -lt 4MB) { [IO.File]::WriteAllBytes($arq.FullName, (New-Object byte[] ([int]$arq.Length))) }
                    } catch {}
                    try { Remove-Item -LiteralPath $arq.FullName -Force -ErrorAction Stop } catch { $faltou += $arq.Name }
                }
                foreach ($nomePasta in @('.tmp_cofre', 'cofre.dat.danificado', 'logs')) {
                    $pastaApagar = Join-Path $destino $nomePasta
                    if (Test-Path -LiteralPath $pastaApagar) {
                        try { Remove-Item -LiteralPath $pastaApagar -Recurse -Force -ErrorAction Stop }
                        catch { $faltou += $nomePasta }
                    }
                }
                if ($faltou.Count -gt 0) {
                    Erro "Não consegui apagar: $($faltou -join ', '). Feche o cofre e o antivírus que estiver lendo o destino e rode de novo."
                    return
                }
                $sobras = @(Get-ChildItem -LiteralPath $destino -Force -File -ErrorAction SilentlyContinue |
                             Where-Object { $_.Name -like 'cofre.dat*' -or $_.Name -like '*.key' -or $_.Name -eq 'avisos_vistos.json' })
                if ($sobras.Count -gt 0) {
                    Erro "O apagamento foi impedido; ainda restam arquivos do cofre. Feche o CofreSenhas e rode novamente."
                    return
                }
                # Marcador de NTFS (configuração guardada ao lado do cofre): "apagar tudo" leva junto.
                $marcadorNtfsAntigo = Join-Path $destino 'exigir_ntfs.txt'
                if (Test-Path -LiteralPath $marcadorNtfsAntigo) {
                    try { Remove-Item -LiteralPath $marcadorNtfsAntigo -Force -ErrorAction Stop }
                    catch { Info "aviso: não consegui apagar $marcadorNtfsAntigo (apague manualmente)." }
                }
                # O programa também guarda, FORA do pendrive, a preferência de cor e o segredo local deste computador.
                # "Apagar tudo" tem de levar isso junto, senão o cofre novo herda configurações do antigo.
                if ($env:LOCALAPPDATA) {
                    $dadosLocais = Join-Path $env:LOCALAPPDATA 'CofreSenhas'
                    if (Test-Path -LiteralPath $dadosLocais) {
                        try {
                            Remove-Item -LiteralPath $dadosLocais -Recurse -Force -ErrorAction Stop
                            Ok "configurações deste computador apagadas ($dadosLocais): cor escolhida e segredo local"
                            Info "Se outro cofre neste computador usa o reforço de 'computador autorizado', ele passa a pedir o código de recuperação."
                        } catch { Info "aviso: não consegui apagar $dadosLocais (apague essa pasta manualmente)." }
                    }
                }
                $apagouTudo = $true      # a limpeza final remove também os .exe e as pastas temporárias de nomes antigos
                Ok "cofre antigo APAGADO: você vai criar um cofre novo, do zero, quando abrir o programa"
            } else { Info ("Você digitou '{0}', e não a palavra APAGAR. NADA foi apagado: o cofre foi MANTIDO. Para apagar, rode de novo e digite APAGAR." -f ([string]$confZero).Trim()) }
        } else { Info "O cofre atual foi mantido; só o programa será atualizado." }
    }

    # Verificações antes de gastar tempo: espaço, memória, velocidade de escrita do pendrive
    $volume = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($letra):'" -ErrorAction SilentlyContinue
    $livreBytes = Get-EspacoLivreBytes $letra $volume
    $situacaoEspaco = Test-EspacoSuficiente $livreBytes 3GB
    if ($situacaoEspaco -eq 'pouco') {
        Erro ("Só há {0:N1} GB livres em {1}: (a compilação precisa de pelo menos 3 GB). Libere espaço e rode de novo." -f ($livreBytes / 1GB), $letra)
        return
    } elseif ($situacaoEspaco -eq 'desconhecido') {
        Info "Não consegui medir o espaço livre do pendrive; seguindo (a compilação precisa de pelo menos 3 GB)."
    } else {
        Info ("Espaço livre no pendrive: {0:N1} GB (mínimo 3 GB)" -f ($livreBytes / 1GB))
    }
    $sistemaOp = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
    $ramLivreGB = if ($sistemaOp) { [math]::Round($sistemaOp.FreePhysicalMemory / 1MB, 1) } else { 0 }
    if ($ramLivreGB -gt 0) {
        Info "Memória livre: $ramLivreGB GB"
        if ($ramLivreGB -lt 2) { Write-Host "   [AVISO] Pouca memória livre. Feche o navegador e outros programas pesados, senão a compilação pode falhar." -ForegroundColor Yellow }
    }
    try {
        $arqVel = Join-Path $base 'velocidade.tmp'
        $blocoVel = New-Object byte[] (32MB)
        (New-Object Random).NextBytes($blocoVel)
        $tv = [Diagnostics.Stopwatch]::StartNew()
        $fs = [IO.File]::Create($arqVel); $fs.Write($blocoVel, 0, $blocoVel.Length); $fs.Flush($true); $fs.Dispose()
        $tv.Stop()
        Remove-Item $arqVel -Force -ErrorAction SilentlyContinue
        $mbs = [math]::Round(32 / [math]::Max($tv.Elapsed.TotalSeconds, 0.01), 1)
        Info "Velocidade de escrita do pendrive: cerca de $mbs MB/s"
        if ($mbs -lt 15) {
            Write-Host "   [AVISO] Escrita lenta (abaixo de 15 MB/s): pode ser porta USB 2.0 ou pendrive barato. A compilação grava milhares de" -ForegroundColor Yellow
            Write-Host "           arquivos pequenos e pode levar bem mais de 20 minutos. Se puder, use uma porta USB 3 (azul)." -ForegroundColor Yellow
        }
    } catch {}
    Marca 'Preparação (pendrive, limpeza, verificações)'

    # restos de instalações antigas no disco do Windows
    $antigo = Join-Path $env:SystemDrive 'CofreBuild'
    $apagarAntigo = $false
    if (Test-Path $antigo) {
        Write-Host ""
        Sep
        Write-Host "   Existe uma pasta antiga de instalação em $antigo (no disco do Windows)." -ForegroundColor Yellow
        Write-Host "   Ela não é mais usada. Apagar libera espaço e não afeta o seu cofre." -ForegroundColor Gray
        Sep
        $apagarAntigo = ("$(Read-Host '   Apagar essa pasta antiga? [ENTER = sim, N = não]')" -notmatch '^[nN]')
        Sep
    }
    if ($apagarAntigo) {
        Remove-Item $antigo -Recurse -Force -ErrorAction SilentlyContinue
        if (Test-Path $antigo) { Info "aviso: não consegui apagar $antigo (apague manualmente)." }
        else { Ok "pasta antiga $antigo removida do disco do Windows" }
    }
    $mesa = Join-Path ([Environment]::GetFolderPath('Desktop')) 'CofreSenhas'
    if (Test-Path $mesa) {
        $itens = @(Get-ChildItem $mesa -Force -ErrorAction SilentlyContinue)
        if ($itens | Where-Object { $_.Extension -in '.dat', '.key' }) {
            Write-Host ""
            Write-Host "   ATENÇÃO: há um cofre (.dat) ou chave (.key) em $mesa (disco do Windows)." -ForegroundColor Yellow
            Write-Host "   Ele NÃO foi apagado. Mova-o para o pendrive ($destino) e apague da Área de Trabalho." -ForegroundColor Yellow
        } elseif (-not ($itens | Where-Object { $_.Name -ne 'CofreSenhas.exe' })) {
            Remove-Item $mesa -Recurse -Force -ErrorAction SilentlyContinue
            if (-not (Test-Path $mesa)) { Ok "cópia antiga do programa removida da Área de Trabalho" }
        }
    }

    # ------------------------------------------------------------------
    Etapa "1/5  Conferindo os arquivos-fonte"
    # Só o arquivo AO LADO do instalador: nada de procurar em Downloads/Documentos, onde qualquer programa
    # do seu usuário poderia plantar um "cofre" falso para ser compilado.
    $pasta = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
    $fonte = Get-Item -LiteralPath (Join-Path $pasta 'cofre_senhas.py') -ErrorAction SilentlyContinue
    if (-not $fonte) {
        Erro "Não achei o cofre_senhas.py na MESMA pasta do instalador ($pasta). Coloque os dois juntos e rode de novo."
        return
    }
    $moduloIcones = Get-Item -LiteralPath (Join-Path $pasta 'icones_marcas.py') -ErrorAction SilentlyContinue
    if (-not $moduloIcones) {
        Erro "Não achei o icones_marcas.py na MESMA pasta do instalador ($pasta). Coloque os dois arquivos juntos e rode de novo."
        return
    }
    $moduloFotos = Get-Item -LiteralPath (Join-Path $pasta 'fotos_cofre.py') -ErrorAction SilentlyContinue
    $moduloValidador = Get-Item -LiteralPath (Join-Path $pasta 'fotos_validador.py') -ErrorAction SilentlyContinue
    $moduloIsolado = Get-Item -LiteralPath (Join-Path $pasta 'processo_isolado.py') -ErrorAction SilentlyContinue
    $moduloPlanilha = Get-Item -LiteralPath (Join-Path $pasta 'planilha_segura.py') -ErrorAction SilentlyContinue
    if (-not $moduloFotos -or -not $moduloValidador -or -not $moduloIsolado -or -not $moduloPlanilha) {
        Erro "Faltam fontes na MESMA pasta do instalador ($pasta): fotos_cofre.py, fotos_validador.py, processo_isolado.py e planilha_segura.py. Baixe o projeto completo e rode de novo."
        return
    }
    function Versao-Do-Cofre($arq) {
        $m = Select-String -LiteralPath $arq.FullName -Pattern 'VERSAO_PROGRAMA = "([0-9.]+)"' -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($m) { try { return [version]$m.Matches[0].Groups[1].Value } catch {} }
        return [version]'0.0'
    }
    $hashPrincipal = (Get-FileHash -LiteralPath $fonte.FullName -Algorithm SHA256).Hash
    $hashIcones = (Get-FileHash -LiteralPath $moduloIcones.FullName -Algorithm SHA256).Hash
    $hashFotos = (Get-FileHash -LiteralPath $moduloFotos.FullName -Algorithm SHA256).Hash
    $hashValidador = (Get-FileHash -LiteralPath $moduloValidador.FullName -Algorithm SHA256).Hash
    $hashIsolado = (Get-FileHash -LiteralPath $moduloIsolado.FullName -Algorithm SHA256).Hash
    $hashPlanilha = (Get-FileHash -LiteralPath $moduloPlanilha.FullName -Algorithm SHA256).Hash
    $hashFonteTxt = Get-HashFonteConjunto $hashPrincipal $hashIcones $hashFotos $hashValidador $hashIsolado $hashPlanilha
    Write-Host ""
    Sep
    Write-Host "   Arquivo que será compilado:" -ForegroundColor White
    Write-Host "     $($fonte.FullName)" -ForegroundColor Gray
    Write-Host "     Versão: $(Versao-Do-Cofre $fonte)" -ForegroundColor Gray
    Write-Host ""
    Write-Host "   SHA-256 de cofre_senhas.py:" -ForegroundColor White
    Write-Host "     $hashPrincipal" -ForegroundColor Yellow
    Write-Host "   SHA-256 de icones_marcas.py:" -ForegroundColor White
    Write-Host "     $hashIcones" -ForegroundColor Yellow
    Write-Host "   SHA-256 de fotos_cofre.py e fotos_validador.py (área de fotos):" -ForegroundColor White
    Write-Host "     $hashFotos" -ForegroundColor Yellow
    Write-Host "     $hashValidador" -ForegroundColor Yellow
    Write-Host "   SHA-256 de processo_isolado.py e planilha_segura.py (leitura isolada de fotos e planilhas):" -ForegroundColor White
    Write-Host "     $hashIsolado" -ForegroundColor Yellow
    Write-Host "     $hashPlanilha" -ForegroundColor Yellow
    Write-Host "   SHA-256 combinado dos seis arquivos (este é o hash a conferir):" -ForegroundColor White
    Write-Host "     $hashFonteTxt" -ForegroundColor Yellow
    Sep
    Write-Host ""
    Write-Host "   Por que confirmar isso:" -ForegroundColor White
    Write-Host "     Esse SHA-256 combinado identifica exatamente os seis arquivos que vão virar o seu cofre." -ForegroundColor Gray
    Write-Host "     Compare com o que foi informado a você (por quem entregou o arquivo)." -ForegroundColor Gray
    Write-Host ""
    Write-Host "   DICA:" -ForegroundColor White
    Write-Host "     Copie o hash combinado da MENSAGEM de quem entregou e COLE aqui (botão direito do mouse)." -ForegroundColor Gray
    Write-Host "     Não copie da tela acima: colar o número calculado pelo próprio arquivo não prova nada." -ForegroundColor Gray
    Write-Host ""
    if ($testeSandbox) {
        $resp = $hashFonteTxt
        Sep
        Write-Host "   [MODO TESTE] conferência SOZINHA (o próprio script leu o hash acima -- isso NÃO prova nada contra" -ForegroundColor Magenta
        Write-Host "   adulteração; só é aceitável numa VM/Sandbox descartável que você mesmo controla)." -ForegroundColor Magenta
        Sep
    } else {
        Sep
        $resp = "$(Read-Host '   Cole o SHA-256 combinado INTEIRO (64 caracteres) informado  (obrigatório; N = cancelar)')".Trim()
        Sep
        if ($resp -match '^[nN]?$') { Erro "Cancelado: a conferência do SHA-256 é obrigatória."; return }
    }
    if (-not (Test-PrefixoSha256 $hashFonteTxt $resp)) {
        Erro "O SHA-256 combinado digitado NÃO confere com os arquivos (ou tem menos de 64 caracteres: cole o hash inteiro). Pode ser outro projeto. Nada foi compilado."
        return
    }
    Ok "SHA-256 conferido com o que você informou"
    $conteudo = Get-Content -LiteralPath $fonte.FullName -Raw -Encoding UTF8
    $conteudoIcones = Get-Content -LiteralPath $moduloIcones.FullName -Raw -Encoding UTF8
    $conteudoFotos = Get-Content -LiteralPath $moduloFotos.FullName -Raw -Encoding UTF8
    $conteudoValidador = Get-Content -LiteralPath $moduloValidador.FullName -Raw -Encoding UTF8
    $conteudoIsolado = Get-Content -LiteralPath $moduloIsolado.FullName -Raw -Encoding UTF8
    $conteudoPlanilha = Get-Content -LiteralPath $moduloPlanilha.FullName -Raw -Encoding UTF8
    if ($conteudo -notmatch 'class Cofre' -or $conteudo -notmatch 'MAGIC = b"COFRE0[4-9]' -or
        $conteudo -notmatch 'VERSAO_PROGRAMA = "' -or $conteudoIcones -notmatch 'class AutocompletarMarcas' -or
        $conteudoIcones -notmatch 'MARCAS_EXTRA' -or $conteudoFotos -notmatch 'class AreaFotos' -or
        $conteudoValidador -notmatch 'def validar_e_reconstruir' -or $conteudoIsolado -notmatch 'def rodar_worker' -or
        $conteudoPlanilha -notmatch 'def tarefa_planilha') {
        Erro "Os arquivos-fonte não correspondem à versão atual do cofre. Baixe novamente o projeto completo."
        return
    }
    # Pasta de compilação só com os seis fontes verificados; módulos adicionais não verificados não são embutidos.
    $src = Join-Path $base 'src'
    New-Item -ItemType Directory -Path $src -Force | Out-Null
    $fonteCopia = Join-Path $src 'cofre_senhas.py'
    $iconesCopia = Join-Path $src 'icones_marcas.py'
    Copy-Item -LiteralPath $fonte.FullName -Destination $fonteCopia -Force
    Copy-Item -LiteralPath $moduloIcones.FullName -Destination $iconesCopia -Force
    $fotosCopia = Join-Path $src 'fotos_cofre.py'
    $validadorCopia = Join-Path $src 'fotos_validador.py'
    Copy-Item -LiteralPath $moduloFotos.FullName -Destination $fotosCopia -Force
    Copy-Item -LiteralPath $moduloValidador.FullName -Destination $validadorCopia -Force
    $isoladoCopia = Join-Path $src 'processo_isolado.py'
    $planilhaCopia = Join-Path $src 'planilha_segura.py'
    Copy-Item -LiteralPath $moduloIsolado.FullName -Destination $isoladoCopia -Force
    Copy-Item -LiteralPath $moduloPlanilha.FullName -Destination $planilhaCopia -Force
    function Conferir-Copia {
        $hPrincipal = (Get-FileHash -LiteralPath $fonteCopia -Algorithm SHA256).Hash
        $hIcones = (Get-FileHash -LiteralPath $iconesCopia -Algorithm SHA256).Hash
        $hFotos = (Get-FileHash -LiteralPath $fotosCopia -Algorithm SHA256).Hash
        $hValidador = (Get-FileHash -LiteralPath $validadorCopia -Algorithm SHA256).Hash
        $hIsolado = (Get-FileHash -LiteralPath $isoladoCopia -Algorithm SHA256).Hash
        $hPlanilha = (Get-FileHash -LiteralPath $planilhaCopia -Algorithm SHA256).Hash
        if ($hPrincipal -ne $hashPrincipal -or $hIcones -ne $hashIcones -or $hFotos -ne $hashFotos -or
            $hValidador -ne $hashValidador -or $hIsolado -ne $hashIsolado -or $hPlanilha -ne $hashPlanilha -or
            (Get-HashFonteConjunto $hPrincipal $hIcones $hFotos $hValidador $hIsolado $hPlanilha) -ne $hashFonteTxt) {
            Erro "Um dos arquivos-fonte copiados para $src MUDOU depois da conferência do hash combinado. Nada foi compilado."
            return $false
        }
        return $true
    }
    if (-not (Conferir-Copia)) { return }
    # Somente leitura após a conferência; ambos os hashes são refeitos antes do compilador.
    foreach ($copiaFonte in @($fonteCopia, $iconesCopia)) {
        try { Set-ItemProperty -LiteralPath $copiaFonte -Name IsReadOnly -Value $true -ErrorAction Stop }
        catch { Info "aviso: não consegui marcar $copiaFonte como somente leitura (a conferência do hash continua valendo)." }
    }
    Ok "usando $($fonte.FullName) (versão $(Versao-Do-Cofre $fonte), modificado em $($fonte.LastWriteTime.ToString('dd/MM/yyyy HH:mm')))"
    if (-not $testeSandbox) {
        Write-Host ""
        Sep
        Write-Host "   PASSO 3 DE 3  -  CONFERIR E COMEÇAR" -ForegroundColor Cyan
        Write-Host "   Resumo da instalação" -ForegroundColor White
        Write-Host ""
        Write-Host "     Onde:     $destino"
        Write-Host "     Arquivo:  $nomeExe$(if ($disfarceChave) { '  (disfarce: ' + $disfarceTitulo + ')' } else { '  (normal)' })"
        Write-Host "     Duração:  de 5 a 20 minutos. Pode deixar o computador trabalhando."
        Write-Host "     Seguro:   se já houver cofre nesta pasta, ele é mantido; só o programa é trocado."
        Sep
        if ("$(Read-Host '   [ENTER = começar / N = cancelar]')".Trim() -match '^[nN]$') { Info "Cancelado pelo usuário. Nada foi instalado."; return }
    }
    $exe = Join-Path $obra $nomeExe
    $final = Join-Path $destino $nomeExe
    Marca '1/5 Conferência dos arquivos-fonte'

    # ------------------------------------------------------------------
    Etapa "2/5  Verificando o Python"
    # O build usa Python x64 em todas as máquinas. No Windows ARM64, o x64 roda por emulação; o pacote ARM64
    # de cryptography disponível tem vulnerabilidades corrigidas apenas em versões sem wheel ARM64 publicado.
    $osArq = ''
    try { $osArq = [string][System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture } catch {}
    if (-not $osArq) { $osArq = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE } }
    $hostArm = (Test-ArquiteturaArm $osArq)
    function Achar-Python([string]$exigir) {
        # py.exe escreve 'No suitable Python runtime found' no stderr quando a versão pedida não existe; sem isto o
        # Windows PowerShell 5.1 mostra isso como erro vermelho (NativeCommandError) mesmo com 2>$null. Vale só nesta função.
        $ErrorActionPreference = 'SilentlyContinue'
        $cands = @()
        $py = Get-Command py.exe -ErrorAction SilentlyContinue
        if ($py) {
            foreach ($v in '3.13', '3.12', '3.11') {
                $exe = & $py.Source "-$v" -c "import sys; print(sys.executable)" 2>$null
                if ($LASTEXITCODE -eq 0 -and $exe) { $cands += $exe.Trim() }
            }
        }
        foreach ($v in '313', '312', '311') {
            $cands += Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v\python.exe"
            $cands += Join-Path $env:LOCALAPPDATA "Programs\Python\Python$v-arm64\python.exe"
            $cands += Join-Path $env:ProgramFiles "Python$v\python.exe"
        }
        $cmd = Get-Command python.exe -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*WindowsApps*' }
        foreach ($c in $cmd) { $cands += $c.Source }
        foreach ($c in ($cands | Select-Object -Unique)) {
            if ($c -and (Test-Path -LiteralPath $c)) {
                $r = & $c -I -c "import sys, sysconfig, tkinter; print(sysconfig.get_platform() if (3,11) <= sys.version_info[:2] <= (3,13) else 'x')" 2>$null
                $plataforma = "$r".Trim()
                if ($LASTEXITCODE -eq 0 -and $plataforma -eq 'win-amd64' -and (-not $exigir -or $plataforma -eq $exigir)) { return $c }
            }
        }
        return $null
    }
    # Usa Python x64 também em hosts ARM64 para manter a mesma dependência criptográfica corrigida.
    function Achar-Preferido {
        return Achar-Python 'win-amd64'
    }

    $python = Achar-Preferido
    if (-not $python) {
        $sufixo = 'amd64'
        $shaPython = '5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190' # pragma: allowlist secret
        $instLocal = Join-Path (Join-Path $pasta 'pacotes_NAO_MEXER') "python-3.13.17-$sufixo.exe"
        if (Test-Path -LiteralPath $instLocal) {
            $shaLocal = (Get-FileHash -LiteralPath $instLocal -Algorithm SHA256).Hash
            $sigLocal = Get-AuthenticodeSignature -LiteralPath $instLocal
            if ($shaLocal -ne $shaPython.ToUpper() -or $sigLocal.Status -ne 'Valid' -or $sigLocal.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
                Erro "O instalador local do Python NÃO confere (SHA-256 ou assinatura). Instalação cancelada por segurança."
                return
            }
            Info "Python ausente; usando o instalador verificado de pacotes (modo offline)..."
            $pi = Start-Process -FilePath $instLocal -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_tcltk=1', 'Include_launcher=1', 'Include_pip=1', 'Include_test=0' -PassThru
            if (-not $pi.WaitForExit(600000)) { try { $pi.Kill() } catch {}; Info "A instalação do Python passou de 10 minutos e foi interrompida." }
            $python = Achar-Preferido
        }
        if (-not $python) {
            Info "Python 3.13 não encontrado. Baixando o instalador oficial do python.org (SHA-256 e assinatura conferidos)..."
            if (-not $python) {
                Info "Baixando o instalador oficial em python.org..."
                # 3.13.17: última versão 3.13 com instalador para Windows (as seguintes só têm código-fonte)
                $url = "https://www.python.org/ftp/python/3.13.17/python-3.13.17-$sufixo.exe"
                $inst = Join-Path $base "python-3.13.17-$sufixo.exe"
                $baixou = $false
                for ($t = 1; $t -le 3 -and -not $baixou; $t++) {
                    try { Invoke-WebRequest -Uri $url -OutFile $inst -UseBasicParsing -TimeoutSec 300; $baixou = $true }
                    catch { Info "Download do Python falhou (tentativa $t de 3): $($_.Exception.Message)"; if ($t -lt 3) { Start-Sleep -Seconds (5 * $t) } }
                }
                if (-not $baixou) { Info "Não consegui baixar o Python depois de 3 tentativas. Vou tentar o winget como alternativa." }
                if ($baixou) {
                    $shaBaixado = (Get-FileHash -LiteralPath $inst -Algorithm SHA256).Hash
                    $sig = Get-AuthenticodeSignature -LiteralPath $inst
                    if ($shaBaixado -ne $shaPython.ToUpper() -or $sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') {
                        Remove-Item $inst -Force -ErrorAction SilentlyContinue
                        Erro "O instalador baixado NÃO confere (SHA-256 ou assinatura da Python Software Foundation). Instalação cancelada por segurança."
                        return
                    }
                    Ok "instalador do Python: SHA-256 e assinatura oficial verificados"
                    $pi = Start-Process -FilePath $inst -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_tcltk=1', 'Include_launcher=1', 'Include_pip=1', 'Include_test=0' -PassThru
                    if (-not $pi.WaitForExit(600000)) { try { $pi.Kill() } catch {}; Info "A instalação do Python passou de 10 minutos e foi interrompida." }
                    Remove-Item $inst -Force -ErrorAction SilentlyContinue
                    $python = Achar-Preferido
                }
            }
            if (-not $python) {
                # Alternativa: o winget NAO passa pela conferência de SHA-256/assinatura deste script (usa a do próprio winget).
                $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
                if ($winget) {
                    # Tempo limite de 5 min: o winget pode ficar esperando uma janela de permissão (UAC) escondida atrás desta
                    Info "Se aparecer (ou piscar na barra de tarefas) um pedido de permissão do Windows, aceite. Esperando até 5 minutos..."
                    try {
                        $pw = Start-Process -FilePath $winget.Source -ArgumentList 'install', '-e', '--id', 'Python.Python.3.13', '--scope', 'user', '--silent', '--accept-package-agreements', '--accept-source-agreements' -PassThru -NoNewWindow
                        if (-not $pw.WaitForExit(300000)) {
                            try { $pw.Kill() } catch {}
                            Info "O winget não terminou em 5 minutos (provável janela de permissão escondida). Seguindo para o download direto."
                        }
                    } catch { Info "winget indisponível: $($_.Exception.Message)" }
                }
                $python = Achar-Preferido
            }
        }
        if (-not $python) {
            Erro "Não foi possível instalar o Python automaticamente. Instale pelo site python.org (marque 'Add python.exe to PATH') e rode este instalador de novo."
            return
        }
    }
    $versao = (& $python -I --version 2>&1 | Out-String).Trim()
    Ok "$versao em $python"
    # Lacuna L4 (RED_BLUE_LACUNAS_DO_COFRE.md): o Python que vai montar o cofre precisa ser o OFICIAL. O instalador
    # baixado já é conferido (SHA-256 + assinatura), mas um Python que já estava no PC ou que veio pelo winget não
    # passava por conferência nenhuma. Aqui o python.exe usado tem a assinatura digital conferida.
    $sigPy = Get-AuthenticodeSignature -LiteralPath $python -ErrorAction SilentlyContinue
    if ($sigPy -and $sigPy.Status -eq 'Valid' -and $sigPy.SignerCertificate.Subject -match 'Python Software Foundation') {
        Ok "python.exe com assinatura oficial da Python Software Foundation"
    } else {
        Write-Host "  ATENÇÃO: o python.exe encontrado ($python) NÃO tem a assinatura oficial da Python Software Foundation." -ForegroundColor Yellow
        Write-Host "  Pode ser um Python da Microsoft Store ou de outra origem. O cofre será montado com ele, mas o mais" -ForegroundColor Yellow
        Write-Host "  seguro é instalar o Python 3.13 do python.org e rodar este instalador de novo." -ForegroundColor Yellow
        Info "python.exe sem assinatura da PSF: status=$($sigPy.Status) assinante=$($sigPy.SignerCertificate.Subject)"
    }
    $plat = (& $python -I -c "import sysconfig; print(sysconfig.get_platform())" 2>$null | Out-String).Trim()
    if ($plat -ne 'win-amd64') { Erro "Este build requer Python x64 (win-amd64); no Windows ARM64, use o x64 sob emulação."; return }
    $arq = 'amd64'
    # O nome do programa é SEMPRE CofreSenhas.exe (sem sufixo de arquitetura nem arquivo nenhum ao lado dele):
    # reinstalar numa outra arquitetura substitui o programa anterior. Não há mais nada "de fora" que precise
    # escolher entre dois arquivos -- o único arquivo fora do cofre.dat nesta pasta é o próprio programa.
    $nomeFinal = $nomeExe
    $final = Join-Path $destino $nomeFinal
    Info "Arquitetura: programa para $arq (computador: $osArq) -> $nomeFinal"
    if ($hostArm) { Info "Windows ARM64: o programa x64 será executado por emulação; build nativo ARM64 não é suportado." }
    Marca '2/5 Python'

    # ------------------------------------------------------------------
    Etapa "3/5  Instalando as bibliotecas (ambiente isolado, versões fixas, com verificação de hash)"
    # O Python do sistema NÃO é alterado: tudo vai para um ambiente virtual novo dentro do pendrive (_cb\venv).
    # Cada arquivo baixado é conferido contra o hash gravado aqui (pip --require-hashes): se o PyPI ou a rede
    # entregarem qualquer outra coisa, a instalação é recusada. O Zig (compilador C) também vem com versão e hash fixos.
    $venv = Join-Path $base 'venv'
    & $python -I -m venv $venv
    $pyVenv = Join-Path $venv 'Scripts\python.exe'
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $pyVenv)) { Erro "Não consegui criar o ambiente isolado em $venv."; return }
    $python = $pyVenv
    $req = Join-Path $base 'req'
    New-Item -ItemType Directory -Path $req -Force | Out-Null
    $reqBin = Join-Path $req 'bibliotecas.txt'
    $reqBuild = Join-Path $req 'montagem.txt'
    $reqNuitka = Join-Path $req 'nuitka.txt'
    $reqZig = Join-Path $req 'zig.txt'
    @'
cryptography==50.0.2 --hash=sha256:7afa5a6602a9f29af1f3a2965f831bae7c9d5d597b7cbb716d41ab3b7d89879c # pragma: allowlist secret
argon2-cffi==25.1.0 --hash=sha256:fdc8b074db390fccb6eb4a3604ae7231f219aa669a2652e0f20e16ba513d5741 # pragma: allowlist secret
argon2-cffi-bindings==26.1.0 --hash=sha256:2c36ff87b5dfaa477d0bd51e9d7f6abdae7c8955d2983c97419085d842154b3e --hash=sha256:f9c4420a7a864fe1b86ce35befc95b8e39fb852493b81cf798671ddc265de638 # pragma: allowlist secret
openpyxl==3.1.5 --hash=sha256:5282c12b107bffeef825f4617dc029afaf41d0ea60823bbb665ef3079dc79de2 # pragma: allowlist secret
defusedxml==0.7.1 --hash=sha256:a352e7e428770286cc899e2542b6cdaedb2b4953ff269a210103ec58f6198a61 # pragma: allowlist secret
fido2==2.2.1 --hash=sha256:ed397da981b9ab133da6ead7309e41f924b566b749956129efe286fae097749f # pragma: allowlist secret
pillow==13.0.0 --hash=sha256:d7710eb676e9bb68965cb045be0d333b4c0d7f9dfbaa7fbf121385b1588683d3 --hash=sha256:ff3fe9eb621fbb9db4c4be33ab946f6bac5f98ab50ca8d3260503653656c961b --hash=sha256:9dda0788a9932776a75d8bcc020076edc308ce2508b51f6739a45e3158b3fc42 # pragma: allowlist secret
ordered-set==4.1.0 --hash=sha256:046e1132c71fcf3330438a539928932caf51ddbc582496833e23de611de14562 # pragma: allowlist secret
zstandard==0.25.0 --hash=sha256:daab68faadb847063d0c56f361a289c4f268706b598afbf9ad113cbe5c38b6b2 --hash=sha256:ffef5a74088f1e09947aecf91011136665152e0b4b359c42be3373897fb39b01 --hash=sha256:1f830a0dac88719af0ae43b8b2d6aef487d437036468ef3c2ea59c51f9d55fd5 --hash=sha256:22a06c5df3751bb7dc67406f5374734ccee8ed37fc5981bf1ad7041831fa1137 --hash=sha256:181eb40e0b6a29b3cd2849f825e0fa34397f649170673d385f3598ae17cca2e9 --hash=sha256:85304a43f4d513f5464ceb938aa02c1e78c2943b29f44a750b48b25ac999a049 # pragma: allowlist secret
cffi==2.1.1 --hash=sha256:42f6930c31dc7f50732c9ae793c2786c7b6b044195967bbdde40bb9be81c4cc0 --hash=sha256:f53e442b08449d42821fa4a4fba000095af9f62742a500f978a9f557ec44339a --hash=sha256:1aa5645c30469b09530c4ebca77ebf8f17618293c58f8549cb1a543a50236e7d --hash=sha256:c7659f22557c5a0bc4855cd635f55edec690cc008a40768527762cb9fb263455 --hash=sha256:7bde5e4cc5c10140859842b9d383af292b22639a4dffb725314baf45968cef80 --hash=sha256:63bbfd5ded17c4840ac07cd8f1c21ba9d9708141f840b324f422f41b207e3973 # pragma: allowlist secret
et-xmlfile==2.0.0 --hash=sha256:7a91720bc756843502c3b7504c77b8fe44217c85c537d85037f0f536151b2caa # pragma: allowlist secret
pycparser==3.12 --hash=sha256:a076f3f489b39b43ed13563a1dafe42447445bec2e294154ec5c57fcdda4c85e # pragma: allowlist secret
'@ | Set-Content -Path $reqBin -Encoding ASCII
    @'
setuptools==84.2.1 --hash=sha256:ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2 # pragma: allowlist secret
wheel==0.48.0 --hash=sha256:3217dcc807155e45db462d7ef2431f5ddda0d7273b700d05a67b271ceb1287ab # pragma: allowlist secret
'@ | Set-Content -Path $reqBuild -Encoding ASCII
    @'
nuitka==4.3.5 --hash=sha256:ca1dabc274b95efa7a46597f464ec27484b30f32cb89872d14d66541284d4f01 # pragma: allowlist secret
'@ | Set-Content -Path $reqNuitka -Encoding ASCII
    @'
ziglang==0.16.0 --hash=sha256:089a16a4eb5a2f45151993342f8fabad24ff1a0723dc146642895c29208a3939 --hash=sha256:e44a5271f7b72f7980017bb615823ed52e765f96b6482d93a2fd338cd53101bf # pragma: allowlist secret
'@ | Set-Content -Path $reqZig -Encoding ASCII
    # --cache-dir: os arquivos baixados ficam em CACHE_PROJETO_NAO_MEXER\pip (e continuam sendo conferidos por hash a cada uso).
    $pip = @('-I', '-m', 'pip', 'install', '--progress-bar', 'off', '--disable-pip-version-check', '--isolated', '--require-hashes', '--no-deps',
             '--retries', '5', '--timeout', '60', '--cache-dir', (Join-Path $cache 'pip'))
    function Pip-Tentar([string[]]$resto, [string]$oque) {
        for ($t = 1; $t -le 3; $t++) {
            & $python @pip @resto | Out-Host
            if ($LASTEXITCODE -eq 0) { return $true }
            if ($t -lt 3) { Info "Falhou ao instalar $oque (tentativa $t de 3). Tentando de novo em $(5 * $t) s; o que já foi baixado fica guardado..."; Start-Sleep -Seconds (5 * $t) }
        }
        return $false
    }
    # Pasta 'pacotes_NAO_MEXER' (ao lado deste instalador): instalação SEM internet. Os arquivos continuam sendo conferidos por hash.
    $pacotes = Join-Path $pasta 'pacotes_NAO_MEXER'
    if ("$env:COFRE_BAIXAR_PACOTES" -eq '1') {
        # Modo 'baixar pacotes': só baixa (com hash conferido) tudo o que a instalação usa para a pasta 'pacotes_NAO_MEXER' e termina.
        Info "Baixando os pacotes para a pasta 'pacotes_NAO_MEXER' (depois a instalação funciona SEM internet, neste tipo de computador)..."
        New-Item -ItemType Directory -Path $pacotes -Force | Out-Null
        if (-not (Pip-Tentar @('--only-binary=:all:', '-r', $reqBuild) 'as ferramentas de montagem')) { Erro "Falha ao preparar o download."; return }
        foreach ($par in @(@($reqBin, '--only-binary=:all:'), @($reqBuild, '--only-binary=:all:'), @($reqZig, '--only-binary=:all:'), @($reqNuitka, '--no-build-isolation'))) {
            & $python -I -m pip download --disable-pip-version-check --isolated --require-hashes --no-deps --retries 5 --timeout 60 -d $pacotes $par[1] -r $par[0] | Out-Host
            if ($LASTEXITCODE -ne 0) { Erro "Falha ao baixar os pacotes (veja as mensagens acima). Verifique a internet e rode de novo."; return }
        }
        $nPac = @(Get-ChildItem -LiteralPath $pacotes -File -ErrorAction SilentlyContinue).Count
        Ok "$nPac arquivo(s) guardados em $pacotes. Agora o 1 - INSTALAR O COFRE - compila e instala.bat funciona sem internet (precisa do Python 3.13 já instalado)."
        $okFinal = $true
        return
    }
    function Testar-Pacotes-Offline([string]$arquivo, [string[]]$opcoes) {
        $argumentos = @(
            '-I', '-m', 'pip', 'install', '--dry-run', '--disable-pip-version-check',
            '--isolated', '--no-index', '--find-links', $pacotes, '--require-hashes', '--no-deps'
        ) + $opcoes + @('-r', $arquivo)
        $saidaTeste = & $python @argumentos 2>&1
        if ($LASTEXITCODE -eq 0) { return $true }
        foreach ($linha in ($saidaTeste | Select-Object -Last 3)) {
            Info "Wheelhouse: $linha"
        }
        return $false
    }

    $offlineCompleto = $false
    if (Test-Path -LiteralPath $pacotes) {
        $offlineCompleto = (Testar-Pacotes-Offline $reqBin @('--only-binary=:all:')) `
            -and (Testar-Pacotes-Offline $reqBuild @('--only-binary=:all:')) `
            -and (Testar-Pacotes-Offline $reqNuitka @('--no-build-isolation')) `
            -and (Testar-Pacotes-Offline $reqZig @('--only-binary=:all:'))
    }
    if ($offlineCompleto) {
        $pip += @('--no-index', '--find-links', $pacotes)
        Info "Modo OFFLINE: todos os pacotes exigidos foram encontrados e conferidos em 'pacotes_NAO_MEXER'."
    } elseif (Test-Path -LiteralPath $pacotes) {
        Info "Wheelhouse incompleto para esta arquitetura/Python; continuarei com o indice online."
    }
    if (-not (Pip-Tentar @('--only-binary=:all:', '-r', $reqBin) 'as bibliotecas')) { Erro "Falha ao instalar as bibliotecas (veja as mensagens acima). Verifique a internet e rode de novo: o que já baixou fica guardado."; return }
    # ferramentas de montagem do Nuitka (que só existe como código-fonte), também com hash; sem baixar nada na montagem
    if (-not (Pip-Tentar @('--only-binary=:all:', '-r', $reqBuild) 'as ferramentas de montagem')) { Erro "Falha ao instalar as ferramentas de montagem."; return }
    if (-not (Pip-Tentar @('--no-build-isolation', '-r', $reqNuitka) 'o compilador Nuitka')) { Erro "Falha ao instalar o compilador Nuitka (veja as mensagens acima)."; return }
    # Registro (no log detalhado) de TUDO o que montou o cofre, com a versão e o SHA-256 de cada pacote (lacuna L4)
    foreach ($arqReq in @($reqBin, $reqBuild, $reqZig, $reqNuitka)) {
        foreach ($lin in (Get-Content -LiteralPath $arqReq)) {
            if ($lin -match '^([A-Za-z0-9_.-]+==[^ ]+)\s+--hash=sha256:([0-9a-f]{64})') { Info "pacote usado: $($Matches[1]) sha256=$($Matches[2])" }
        }
    }
    $zdir = Join-Path $base 'z'
    if (-not (Pip-Tentar @('--only-binary=:all:', '--target', $zdir, '-r', $reqZig) 'o compilador C (Zig)')) { Erro "Falha ao instalar o compilador C (Zig)."; return }
    $zigExe = Join-Path $zdir 'ziglang\zig.exe'
    if (-not (Test-Path -LiteralPath $zigExe)) { Erro "O zig.exe não foi encontrado em $zdir."; return }
    $env:PATH = (Split-Path $zigExe) + ';' + $env:PATH        # o Nuitka usa o zig que está no PATH (e não baixa outro)
    & $python -I -c "import cryptography, argon2, openpyxl, defusedxml, fido2, tkinter, nuitka" 2>$null
    if ($LASTEXITCODE -ne 0) { Erro "As bibliotecas não carregaram corretamente."; return }
    Ok "ambiente isolado pronto (Zig $((& $zigExe version 2>&1 | Out-String).Trim()))"
    Marca '3/5 Ambiente isolado e bibliotecas'

    # ------------------------------------------------------------------
    Etapa "4/5  Testando o cofre antes de compilar"
    if (-not (Conferir-Copia)) { return }
    Push-Location $base
    $arqTeste = Join-Path $tmp 'teste_cofre.dat'
    & $python -I -c "import sys; sys.path.insert(0, sys.argv[1]); import cofre_senhas as c; p=sys.argv[2]; v=c.Cofre.criar(p,'frase de teste bem longa 123',3,0,'alto'); assert c.Cofre.abrir(p,senha='frase de teste bem longa 123'); c.destruir(p); print('ok')" $src $arqTeste
    if ($LASTEXITCODE -ne 0) { Pop-Location; Erro "O teste do cofre falhou (veja as mensagens acima)."; return }
    Ok "criptografia funcionando neste computador"
    Marca '4/5 Teste do cofre'

    # ------------------------------------------------------------------
    Etapa "5/5  Compilando o CofreSenhas.exe (5 a 20 minutos)"
    Write-Host "   TUDO CONFERIDO. A COMPILAÇÃO COMEÇA AGORA." -ForegroundColor Green
    Info "Nome do programa gerado: $nomeExe"
    Info "Pasta de destino      : $destino"
    Info "Tudo acontece dentro do pendrive, por isso pode demorar um pouco mais."
    Linha '-'
    # Um ajuste no compilador (não muda o programa gerado): ele cria um 'scons-debug.bat' só para depuração;
    # o Avast bloqueia .bat e a compilação quebra.
    $patch = Join-Path $base 'ajustar_compilador.py'
    @'
import re
def ajustar(caminho, achar, trocar, marca):
    t = open(caminho, encoding="utf-8").read()
    if marca in t:
        return "ja"
    m = re.search(achar, t, re.M)
    if not m:
        return "nao"
    t = t[:m.start()] + trocar(m) + t[m.end():]
    open(caminho, "w", encoding="utf-8").write(t)
    return "ok"
try:
    import nuitka.build.SconsInterface as S
    a = ajustar(S.__file__, r"^def _createSconsDebugScript\([^)]*\):[^\n]*\n",
                lambda m: m.group(0) + "    return  # desativado pelo instalador do cofre (antivirus bloqueia .bat)\n",
                "# desativado pelo instalador do cofre")
except Exception:
    a = "nao"
print(a)
try:
    import os as _os
    import nuitka.build.SconsUtils as SU
    if _os.environ.get("COFRE_CFG") != "1":
        b = "desligado"
    else:
        b = ajustar(SU.__file__,
                    r'scons_details_logger\.info\("Overridden with Zig compiler: %r" % zig_exe_path\)\n',
                    lambda m: m.group(0)
                    + '        if __import__("os").environ.get("COFRE_CFG") == "1":\n'
                    + '            env.Append(CCFLAGS=["-Xclang", "-cfguard"])  # Control Flow Guard\n'
                    + '            env.Append(LINKFLAGS=["-Xlinker", "/guard:cf"])  # Control Flow Guard\n',
                    "# Control Flow Guard")
except Exception:
    b = "nao"
print(b)
'@ | Set-Content -Path $patch -Encoding ASCII
    $saidaPatch = "$(& $python -I $patch)" -split "`n"
    $r = $saidaPatch[0].Trim()
    $cfg = if ($saidaPatch.Count -gt 1) { $saidaPatch[1].Trim() } else { 'nao' }
    Remove-Item $patch -Force -ErrorAction SilentlyContinue
    $nuitkaVer = (& $python -I -m nuitka --version 2>&1 | Select-Object -First 1 | Out-String).Trim()
    Info "Compilador: Nuitka $nuitkaVer (remendo anti-bloqueio=$r, CFG experimental=$cfg)"
    if ($r -in 'ok', 'ja') { Ok "ajuste anti-bloqueio do antivírus aplicado no compilador" }
    else { Info "aviso: não consegui aplicar o ajuste anti-bloqueio do compilador; seguindo assim mesmo." }
    if ($cfg -in 'ok', 'ja') { Info 'Control Flow Guard (CFG) ligado nesta compilacao ($env:COFRE_CFG=1). O Zig 0.16 NAO aceita /guard:cf: se a compilacao falhar por causa disso, rode de novo sem essa variavel.' }
    elseif ($cfg -eq 'desligado') { Info 'CFG desligado nesta compilacao (padrao: o Zig 0.16 nao aceita /guard:cf; so liga com $env:COFRE_CFG=1).' }
    else { Info "aviso: não consegui aplicar o remendo de CFG; compilando sem ele (sem risco à compilação)." }
    Info "Se o compilador tentar baixar alguma coisa, a compilação falha de propósito (nada é baixado sem verificação)."
    Info "O aviso do Nuitka sobre '{PROGRAM_BASE}' é esperado (é o que mantém tudo no pendrive)."
    # Ícone do programa (gerado aqui, sem baixar nada) + dados do arquivo (nome, versão): o .exe não sai com o ícone do Python
    $ico = Join-Path $base 'cofre.ico'
    [IO.File]::WriteAllBytes($ico, [Convert]::FromBase64String('AAABAAEAQEAAAAEAIAB7AwAAFgAAAIlQTkcNChoKAAAADUlIRFIAAABAAAAAQAgGAAAAqmlx3gAAA0JJREFUeNrtm71uFDEQx08RiQCFgBBKg4QihESRgpYEUI6vfHQgUVGRlDQUlFBQI1okGlpKGl6AJ0geIAV1nmLR7ySjYfB6x3vsrb3ek0Z32vPaM3/PjP/+mkwMn6XlCxvLq+vPzl+79SEHQVd0nsz7Wbl8/dWlje2TK7f3qxwF3bEh2vBzF69O127u/MrVcC3Ygk3mXh+K4VoavWHIxjeCgIsM3Xgn3nAYUsxbcsJcrr978KT68m6nOv56rzr7vtWroAO6oFPrULAOdVvTp9WPTw96N7pO0A0drUPkH5JjNf7023ayxjtBRysIM7IEa2pjPK735uihubEuhLbRQYeiFQRsn0AdmwpqtyfmbtzZSyapoQs66XBoeg/bGwEguWjjU83uGoSmxGgCQFaKq+mef/H8cS+JkTZpW3uCDIemzjIBICsk3kKI9yHaSHSUHTY3ALIxmVhA3z3/+fn+P73RpdAWbbr2ZdvoKHX+rwD4EiOK9JEQadOBoBPeQgDwoW9hkB/fTmcKy2GV3zzjvxhGJ72wNwAsih6+fBRFmynLO5a6kwaAeJSxGiu820RokgUA96yjzhhG9n7/ejoTftcBRR2hMOsUAJRrA4CMTWkI9W3e3f0rNKSr8x9lfMDVgdApAFoJCwC+eQMJThouAUb0c8pqclXH75MDQLtyiI1BWjS5ChEt6k4aANzZNyHhtzWry3p8EzFdT1IAyKEOl3Vu7wyyTFEdk3OGUocMKU1vk0mCetaoY1sbD5NzSVAzSV1W6yHJUjLDICxOlvUlPenimgmGQoS6ZN20lRwAMlZ9yUr2vG+Y41loTiGTq+T+yQAgjQplfp0oQwmubkSgreQA0PGPMXzrYS4GAN6Vdfl0yQ6AmBDICgBrCLRJglmEgDUJ+oZNyxpA8kkwZhiMBSCLYTCWCIUAyJIIxVLhOgCSosKxAMRMhkIekMxkqM2CiHU6bMkB2U2HYxZEQgBkvSBiXRJz6/pyX2EQS2KDWhSdB4BBLIu3XRUeN0YWtDWWHQBdSO8ALHJbPKnN0SK3x4s8IFH8EZniD0kVf0xu8Acliz8qW/xh6eKPy48XJsYrM+OlqfHa3Hhxcrw6O16eLvb6/G+BUVXP7f2fhQAAAABJRU5ErkJggg==')) # pragma: allowlist secret
    if ($disfarceChave) {
        # disfarce: o .ico vem do próprio programa (icones_marcas.py conferido), sem baixar nada (sem aspas no código: o PowerShell 5.1 as perde ao chamar o Python)
        $pyIco = 'import sys; sys.path.insert(0, sys.argv[1]); import icones_marcas as m; open(sys.argv[2], chr(119) + chr(98)).write(m.ico_discreto(sys.argv[3]))'
        & $python -I -c $pyIco $src $ico $disfarceChave 2>$null
        if ($LASTEXITCODE -eq 0 -and (Test-Path -LiteralPath $ico) -and (Get-Item -LiteralPath $ico).Length -gt 1000) { Ok "ícone de disfarce gerado: $disfarceTitulo" }
        else { Info "aviso: não consegui gerar o ícone de disfarce; o arquivo sai com o ícone padrão (o nome continua o do disfarce)." }
    }
    $verTxt = "$(Versao-Do-Cofre $fonte)"
    if ($verTxt -notmatch '^\d+(\.\d+){0,3}$') { $verTxt = '1.0.0.0' }
    # núcleos x memória: cada compilação em paralelo usa ~1 GB
    $nuc = [Environment]::ProcessorCount
    $jobs = [int][math]::Max(1, [math]::Min($nuc, [math]::Floor($(if ($ramLivreGB -gt 0) { $ramLivreGB } else { 2 }) / 1.0)))
    Info "Compilando com $jobs processo(s) em paralelo ($nuc núcleos, $ramLivreGB GB livres)."
    $relato = Join-Path $base 'nuitka-crash-report.xml'
    # última conferência: o arquivo a compilar é exatamente o que você conferiu
    if (-not (Conferir-Copia)) { Pop-Location; return }
    function Q([string]$s) { return '"' + $s + '"' }
    $args_nk = @(
        '-I', '-u', '-m', 'nuitka', '--onefile', '--zig', '--windows-console-mode=disable', '--enable-plugin=tk-inter',
        '--experimental=force-dependencies-pefile',
        '--include-package=openpyxl', '--include-package=defusedxml', '--include-package=PIL',
        '--nofollow-import-to=PIL.AvifImagePlugin', '--nofollow-import-to=PIL._avif', '--nofollow-import-to=PIL.PsdImagePlugin', '--nofollow-import-to=PIL.IcoImagePlugin',
        '--include-module=fido2.client.windows', '--include-module=fido2.client.win_api', '--include-package-data=fido2',
        '--include-module=fotos_cofre', '--include-module=fotos_validador', '--include-module=processo_isolado',
        '--include-module=planilha_segura',
        '--lto=no', '--python-flag=no_docstrings', '--python-flag=no_asserts', "--jobs=$jobs",
        ('--onefile-tempdir-spec={PROGRAM_BASE}\' + $(if ($disfarceChave) { $disfarceChave } else { 'CofreSenhas' }) + '_em_uso_{PID}_{TIME}'),
        '--noinclude-data-files=tcl/tzdata', '--noinclude-data-files=tcl/msgs', '--noinclude-data-files=tk/msgs',
        ('--output-dir=' + (Q $obra)), ('--output-filename="' + $nomeExe + '"'),
        ('--windows-icon-from-ico=' + (Q $ico)),
        ('--product-name="' + $(if ($disfarceChave) { $disfarceTitulo } else { 'Arca' }) + '"'), "--file-version=$verTxt", "--product-version=$verTxt",
        ('--file-description="' + $(if ($disfarceChave) { $disfarceTitulo } else { 'Arca — Cofre de Segurança' }) + '"'), ('--company-name="' + $(if ($disfarceChave) { $disfarceTitulo } else { 'Arca Sistemas' }) + '"'),
        (Q $fonteCopia)
    )
    # Compilação incremental: se o Nuitka, o Zig, o Python ou as opções são os mesmos da vez anterior, o que já foi
    # compilado em CACHE_PROJETO_NAO_MEXER\compilacao é reaproveitado (só o que mudou é recompilado). Se algo mudou, começa limpo.
    $zigVer = (& $zigExe version 2>&1 | Out-String).Trim()
    # A versão do cofre (--file-version/--product-version) muda a cada atualização; fica FORA da chave para não apagar
    # o cache incremental (CACHE_PROJETO_NAO_MEXER\compilacao) toda vez que só o cofre_senhas.py mudou.
    $textoOpcoes = (@($args_nk | Where-Object { "$_" -notlike '--jobs=*' -and "$_" -notlike '--file-version=*' -and "$_" -notlike '--product-version=*' }) -join ' ')
    $chaveObra = "$nuitkaVer|zig $zigVer|$versao|$plat|$textoOpcoes|disfarce=$disfarceChave"
    $arqChave = Join-Path $cache 'obra.chave'
    $chaveVelha = if (Test-Path -LiteralPath $arqChave) { "$(Get-Content -LiteralPath $arqChave -Raw -ErrorAction SilentlyContinue)".Trim() } else { '' }
    if ($chaveVelha -eq $chaveObra) {
        if (@(Get-ChildItem -LiteralPath $obra -Force -ErrorAction SilentlyContinue).Count -gt 0) { Info "Reaproveitando a compilação anterior de $obra (só o que mudou é recompilado)." }
    } else {
        if ($chaveVelha) { Info "Compilador, Python ou opções mudaram desde a última vez: compilação limpa." }
        Limpar-Obra
    }
    try { Set-Content -LiteralPath $arqChave -Value $chaveObra -Encoding UTF8 } catch {}
    Remove-Item $saidaNk, $erroNk -Force -ErrorAction SilentlyContinue
    function Cpu-Arvore([int]$raiz) {
        # soma do tempo de CPU do Nuitka e de todos os processos filhos (zig, compilador C...) + quais PIDs existem
        $res = @{ cpu = 0.0; pids = '' }
        try {
            $todos = @(Get-CimInstance Win32_Process -ErrorAction Stop | Select-Object ProcessId, ParentProcessId)
            $ids = New-Object 'System.Collections.Generic.HashSet[int]'
            [void]$ids.Add($raiz)
            $mudou = $true
            while ($mudou) {
                $mudou = $false
                foreach ($p in $todos) { if ($ids.Contains([int]$p.ParentProcessId) -and $ids.Add([int]$p.ProcessId)) { $mudou = $true } }
            }
            foreach ($i in $ids) {
                $pr = Get-Process -Id $i -ErrorAction SilentlyContinue
                if ($pr) { try { $res.cpu += $pr.TotalProcessorTime.TotalSeconds } catch {} }
            }
            $res.pids = (($ids | Sort-Object) -join ',')
        } catch {}
        return $res
    }
    function Novas-Linhas([string]$arq, [hashtable]$pos, [string]$chave) {
        if (-not (Test-Path -LiteralPath $arq)) { return @() }
        try {
            $fs = [IO.File]::Open($arq, 'Open', 'Read', 'ReadWrite')
            try {
                [void]$fs.Seek([long]$pos[$chave], 'Begin')
                $sr = New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8)
                $txt = $sr.ReadToEnd()
                $pos[$chave] = $fs.Position
            } finally { $fs.Dispose() }
            return @($txt -split "\r?\n" | Where-Object { $_.Trim() })
        } catch { return @() }
    }
    $jobsInicial = $jobs
    # Estimativa de tempo restante da Etapa 5, guardada em CACHE_PROJETO_NAO_MEXER (sobrevive entre instalações) para virar uma
    # contagem REGRESSIVA em vez de só "tempo decorrido" (pedido do usuário 2026-11-13: mostrar quanto falta,
    # não só quanto já passou). Sem histórico (1ª vez), usa 600s (10 min) como chute inicial, dentro da faixa
    # documentada de 5 a 20 minutos. É só uma estimativa: se passar do previsto, a tela avisa e conta para cima.
    $arqDuracao = Join-Path $cache 'ultima_duracao_s.txt'
    $estimativaS = 600.0
    if (Test-Path -LiteralPath $arqDuracao) {
        try { $v = [double](Get-Content -LiteralPath $arqDuracao -Raw -ErrorAction Stop).Trim(); if ($v -ge 10) { $estimativaS = $v } } catch {}
    }
    $inicioNk = [Diagnostics.Stopwatch]::StartNew()
    for ($tent = 1; $tent -le 3; $tent++) {
    # Até 3 tentativas: a 2ª continua de onde parou (com menos processos, se faltou memória); a 3ª recomeça do zero.
    # Nunca entrega um .exe antigo: o de uma compilação anterior é apagado antes de cada tentativa.
    if (Test-Path -LiteralPath $exe) { Remove-Item -LiteralPath $exe -Force -ErrorAction SilentlyContinue }
    if ($tent -gt 1) {
        $jobs = [int][math]::Max(1, [math]::Floor($jobsInicial / [math]::Pow(2, $tent - 1)))
        $args_nk = @($args_nk | ForEach-Object { if ("$_" -like '--jobs=*') { "--jobs=$jobs" } else { $_ } })
        if ($tent -eq 3) { Info "Tentativa 3 de 3: recomeçando a compilação do zero (os downloads guardados continuam valendo)."; Limpar-Obra }
        else { Info "Tentativa $tent de 3: continuando de onde parou, com $jobs processo(s)." }
    }
    Remove-Item $saidaNk, $erroNk -Force -ErrorAction SilentlyContinue
    $pos = @{ o = 0L; e = 0L }
    $proc = Start-Process -FilePath $python -ArgumentList $args_nk -WorkingDirectory $base -PassThru -NoNewWindow `
        -RedirectStandardOutput $saidaNk -RedirectStandardError $erroNk
    $null = $proc.Handle            # necessário para ler o ExitCode depois
    # Sinal imediato de que o compilador realmente começou a rodar: sem isso, a tela fica muda entre o
    # cabeçalho da Etapa 5 e o primeiro "[vivo]" (que só vinha depois de 15s) - tempo suficiente para
    # parecer travado logo de cara. Achado da sessão de 2026-11-13: usuário reportou "parece ter travado"
    # bem no início da Etapa 5, quando na verdade só não havia nenhum sinal na tela ainda.
    Write-Host "   Compilador iniciado (processo $($proc.Id)). A partir daqui a tela mostra sinal de vida a cada poucos segundos." -ForegroundColor DarkGray
    $melhorCpu = 0.0; $ultimosPids = ''; $semAtividade = 0
    $tique = 0
    $giro = @('.', '..', '...')
    # Texto do "quanto falta" (contagem REGRESSIVA a partir da estimativa $estimativaS; ver comentário lá em
    # cima). Fica positivo e some perto do fim: nenhuma estimativa é exata, então quando passa do previsto
    # troca sozinho para "já passou da estimativa" em vez de mostrar um número negativo sem sentido.
    function Texto-Faltam([double]$decorridoS) {
        $faltam = $estimativaS - $decorridoS
        if ($faltam -gt 5) { "faltam uns {0} min (estimativa)" -f [math]::Ceiling($faltam / 60) }
        else { "já passou da estimativa de $([math]::Round($estimativaS / 60, 1)) min: pode ser a etapa final (mais lenta e muda)" }
    }
    $faseAtual = 'Preparando o código Python'
    function Atualizar-Fase([string[]]$linhas) {
        foreach ($linha in ($linhas | Select-Object -Last 40)) {
            $txtLinha = "$linha"
            if ($txtLinha -match 'Onefile|onefile|bootstrap|Keeping (onefile|dist|build)|Postprocessing|Adding 1 icon') { $faseAtual = 'Montando o arquivo único final' }
            elseif ($txtLinha -match 'linking|link com|Linking') { $faseAtual = 'Linkando o executável final' }
            elseif ($txtLinha -match 'C compilation|C compiler|Scons|Running C|Backend C') { $faseAtual = 'Compilando o código C com o Zig' }
            elseif ($txtLinha -match 'Generating source|C backend|data composer|constant value') { $faseAtual = 'Gerando e preparando o código C' }
            elseif ($txtLinha -match 'Completed Python|Starting Python|Python compilation|optimization') { $faseAtual = 'Otimizando e compilando o código Python' }
        }
        return $faseAtual
    }
    while (-not $proc.WaitForExit(5000)) {
        $tique++
        $decorridoS = $inicioNk.Elapsed.TotalSeconds
        $min = [math]::Floor($inicioNk.Elapsed.TotalMinutes); $seg = $inicioNk.Elapsed.Seconds
        $novasPulso = @((Novas-Linhas $saidaNk $pos 'o') + (Novas-Linhas $erroNk $pos 'e'))
        if ($novasPulso.Count -gt 0) { $faseAtual = Atualizar-Fase $novasPulso }
        if ($tique % 3 -ne 0) {
            Write-Host ("   [COMPILANDO{0}] {1} | {2} min {3:00} s | {4}" -f $giro[$tique % 3], $faseAtual, $min, $seg, (Texto-Faltam $decorridoS)) -ForegroundColor DarkGray
            continue
        }
        $c = Cpu-Arvore $proc.Id
        $ativo = ($c.cpu -gt $melhorCpu + 0.5) -or ($c.pids -ne $ultimosPids)
        if ($c.cpu -gt $melhorCpu) { $melhorCpu = $c.cpu }
        $ultimosPids = $c.pids
        if ($ativo) { $semAtividade = 0 } else { $semAtividade++ }
        $novasDetalhe = @((Novas-Linhas $saidaNk $pos 'o') + (Novas-Linhas $erroNk $pos 'e'))
        if ($novasDetalhe.Count -gt 0) { $faseAtual = Atualizar-Fase $novasDetalhe }
        foreach ($linha in @($novasDetalhe | Select-Object -Last 25)) { Write-Host "   | $linha" -ForegroundColor DarkGray }
        $estado = if ($semAtividade -ge 40) { 'SEM ATIVIDADE HÁ 10 MIN: provável travamento real (veja o antivírus)' }
                  elseif ($semAtividade -ge 8) { "sem atividade há $([math]::Floor($semAtividade / 4)) min (pode ser a etapa final, que fica muda)" }
                  else { 'trabalhando' }
        $corE = if ($semAtividade -ge 40) { 'Red' } elseif ($semAtividade -ge 8) { 'Yellow' } else { 'Green' }
        Write-Host ("   [VIVO] Fase: {5} | {0} min {1:00} s | CPU: {2:N0} s | {3} | {4}" -f $min, $seg, $melhorCpu, $estado, (Texto-Faltam $decorridoS), $faseAtual) -ForegroundColor $corE
    }
    foreach ($linha in @((Novas-Linhas $saidaNk $pos 'o') + (Novas-Linhas $erroNk $pos 'e') | Select-Object -Last 60)) { Write-Host "   | $linha" -ForegroundColor DarkGray }
    Info "Nuitka terminou (código $($proc.ExitCode)) em $([math]::Round($inicioNk.Elapsed.TotalMinutes, 1)) min."
    if (Test-Path -LiteralPath $exe) {
        # Guarda a duração de verdade para a PRÓXIMA instalação já nascer com uma estimativa melhor (não é
        # usado para nada de segurança, só para a contagem regressiva ficar mais precisa com o tempo).
        try { Set-Content -LiteralPath $arqDuracao -Value ([math]::Round($inicioNk.Elapsed.TotalSeconds)) -Encoding ASCII -ErrorAction Stop } catch {}
        break
    }
    if ($tent -lt 3) {
        Write-Host "   A compilação falhou na tentativa $tent. Últimas linhas:" -ForegroundColor Yellow
        foreach ($af in $erroNk, $saidaNk) { if (Test-Path -LiteralPath $af) { Get-Content -LiteralPath $af -Tail 12 -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "   | $_" -ForegroundColor DarkYellow } } }
        Start-Sleep -Seconds 5
    }
    }
    Marca '5/5 Compilação (Nuitka)'
    Pop-Location
    if (-not (Test-Path $exe)) {
        $motivo = if (Test-Path $relato) { "$(Get-Content $relato -Raw -ErrorAction SilentlyContinue)" } else { '' }
        foreach ($af in $erroNk, $saidaNk) { if (Test-Path -LiteralPath $af) { $motivo += "`n" + (Get-Content -LiteralPath $af -Tail 80 -ErrorAction SilentlyContinue | Out-String) } }
        Erro "O CofreSenhas.exe não foi criado."
        if ($motivo -match 'not enough memory|MemoryError|Allocation error') {
            Info "Causa: faltou memória livre no fim da compilação (não é o Avast)."
            Info "Feche o navegador e outros programas pesados e rode este instalador de novo."
        } elseif ($motivo -match 'Permission ?denied|PermissionError|WinError 5|Acesso negado') {
            Info "Causa: o antivírus bloqueou um arquivo no pendrive."
            Info "Abra o antivírus > Quarentena/Histórico e veja se algum arquivo de $base ou $destino foi bloqueado."
        } else {
            Info "Causa mais comum: o antivírus bloqueou a compilação ou colocou um arquivo em quarentena."
            Info "Se a mensagem acima tiver 'Permission denied', é o antivírus bloqueando o pendrive."
            Info "Abra o antivírus > Quarentena e veja se o CofreSenhas.exe está lá."
        }
        Info "Log completo em: $log"
        return
    }

    # ------------------------------------------------------------------
    try {
        if (-not (Test-Path -LiteralPath $destino -PathType Container)) {
            New-Item -ItemType Directory -Path $destino -Force -ErrorAction Stop | Out-Null
        }
        Move-Item $exe $final -Force -ErrorAction Stop
    }
    catch {
        Erro "Não consegui colocar o programa em $final ($($_.Exception.Message))."
        Info "Se o cofre estiver aberto, feche-o e rode de novo. O programa compilado ficou em $exe."
        return
    }
    # Trocou o nome do programa (disfarce <-> normal, ou outro disfarce): remove o programa ANTIGO com o outro nome, para
    # não ficar o CofreSenhas.exe velho ao lado do novo (2026-12-03). Só os nomes da lista; o cofre.dat nunca é tocado.
    foreach ($nomeAntigo in @($NOMES_EXE_POSSIVEIS | Where-Object { $_ -ne $nomeFinal })) {
        $exeAntigo = Join-Path $destino $nomeAntigo
        # Nomes de disfarce são nomes COMUNS (Agenda.exe...): só apaga se parecer o programa do cofre (mais de 20 MB) e
        # se a pasta for de cofre (tem cofre.dat ou o log do próprio instalador); nunca mexe num arquivo de outro programa com o mesmo nome.
        if ((Test-Path -LiteralPath $exeAntigo -PathType Leaf) -and ((Get-Item -LiteralPath $exeAntigo).Length -gt 20MB) -and
            (@(Get-ChildItem -LiteralPath $destino -Force -Filter 'cofre.dat*' -ErrorAction SilentlyContinue).Count -gt 0 -or
             (Test-Path -LiteralPath (Join-Path $destino 'instalacao_detalhada.log') -PathType Leaf) -or $apagouTudo -eq $true -or
             $nomeAntigo -eq 'CofreSenhas.exe')) {
            try {
                Remove-Item -LiteralPath $exeAntigo -Force -ErrorAction Stop
                Ok "programa antigo removido: $nomeAntigo"
            } catch { Info "aviso: não consegui remover o programa antigo $nomeAntigo (feche-o se estiver aberto e apague à mão)." }
        }
    }
    # Pastas temporárias que o programa deixou ao lado dos .exe (uma por nome de programa: 'Calculadora', 'Bloco de Notas'...,
    # com CofreSenhas_em_uso_* dentro) e sobras de execuções que travaram. Só pastas com o nome de um programa da lista E que
    # tenham dentro somente CofreSenhas_em_uso_*, ou nada; e só os CofreSenhas_em_uso_* (qualquer pasta que não seja isso fica).
    foreach ($nomeExe in $NOMES_EXE_POSSIVEIS) {
        $pastaTemp = Join-Path $destino ([IO.Path]::GetFileNameWithoutExtension($nomeExe))
        if (-not (Test-Path -LiteralPath $pastaTemp -PathType Container)) { continue }
        $outros = @(Get-ChildItem -LiteralPath $pastaTemp -Force -ErrorAction SilentlyContinue | Where-Object { $_.Name -notlike 'CofreSenhas_em_uso_*' })
        if ($outros.Count -gt 0) { continue }
        foreach ($sobra in @(Get-ChildItem -LiteralPath $pastaTemp -Force -Directory -ErrorAction SilentlyContinue)) {
            try { Remove-Item -LiteralPath $sobra.FullName -Recurse -Force -ErrorAction Stop } catch {}
        }
        if ($nomeExe -ne $nomeFinal) {
            try { Remove-Item -LiteralPath $pastaTemp -Force -ErrorAction Stop; Ok "pasta temporária antiga removida: $([IO.Path]::GetFileName($pastaTemp))" } catch {}
        }
    }
    # O destino guarda só o programa compilado: remove fontes soltos de instalações antigas.
    foreach ($nomeFonteSolto in @('cofre_senhas.py', 'icones_marcas.py', 'fotos_cofre.py', 'fotos_validador.py',
                                  'processo_isolado.py', 'planilha_segura.py')) {
        $fonteSolta = Join-Path $destino $nomeFonteSolto
        if (Test-Path -LiteralPath $fonteSolta) {
            Remove-Item -LiteralPath $fonteSolta -Force -ErrorAction SilentlyContinue
            Info "removido o código-fonte antigo $nomeFonteSolto de $destino (o destino guarda só o programa compilado)"
        }
    }
    # Assinatura digital (OPCIONAL, desligada por padrão). Só roda se a variável de ambiente COFRE_ASSINAR_SHA1 tiver a
    # impressão digital (40 caracteres hex) de um certificado de assinatura de código do SEU repositório de certificados.
    # COFRE_ASSINAR_TS (opcional) = endereço https do servidor de carimbo de tempo (sem ele, nada é enviado pela internet).
    # O programa sem assinatura fica guardado em CACHE_PROJETO_NAO_MEXER\compilacao e volta sozinho se a assinatura falhar.
    # Certificado próprio (autoassinado) NÃO remove o alerta do SmartScreen/Defender: só um certificado de uma
    # autoridade reconhecida muda isso.
    $assinatura = 'nao'
    $thumbAss = "$env:COFRE_ASSINAR_SHA1".Trim()
    if ($thumbAss) {
        if (-not (Test-Thumbprint $thumbAss)) { Info "COFRE_ASSINAR_SHA1 inválida (precisa de 40 caracteres hexadecimais): o programa fica SEM assinatura."; $assinatura = 'invalida' }
        else {
            $st = $null
            $kits = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\bin'
            if (Test-Path -LiteralPath $kits) {
                $todos = @(Get-ChildItem -LiteralPath $kits -Recurse -Filter signtool.exe -ErrorAction SilentlyContinue)
                $pref = if ($arq -eq 'arm64') { 'arm64' } else { 'x64' }
                $st = $todos | Where-Object { $_.FullName -match "\\$pref\\signtool\.exe$" } | Sort-Object FullName -Descending | Select-Object -First 1
                if (-not $st) { $st = $todos | Where-Object { $_.FullName -match '\\x64\\signtool\.exe$' } | Sort-Object FullName -Descending | Select-Object -First 1 }
            }
            if (-not $st) { Info "signtool.exe não encontrado (instale o Windows SDK): o programa fica SEM assinatura."; $assinatura = 'sem_signtool' }
            else {
                $semAss = Join-Path $cache 'sem_assinatura'
                New-Item -ItemType Directory -Path $semAss -Force | Out-Null
                Copy-Item -LiteralPath $final -Destination (Join-Path $semAss $nomeFinal) -Force
                $argsSt = @('sign', '/sha1', $thumbAss, '/fd', 'SHA256')
                $ts = "$env:COFRE_ASSINAR_TS".Trim()
                if ($ts -match '^https://') { $argsSt += @('/tr', $ts, '/td', 'SHA256') }
                $argsSt += $final
                $saidaSt = & $st.FullName @argsSt 2>&1 | Out-String
                $codSt = $LASTEXITCODE
                $sig = Get-AuthenticodeSignature -LiteralPath $final -ErrorAction SilentlyContinue
                if ($codSt -eq 0 -and $sig -and $sig.SignerCertificate -and $sig.SignerCertificate.Thumbprint -eq $thumbAss.ToUpper()) {
                    Ok "programa assinado digitalmente (a primeira abertura deve ser testada: se não abrir, use a cópia sem assinatura em $semAss)"
                    $assinatura = 'ok'
                } else {
                    Copy-Item -LiteralPath (Join-Path $semAss $nomeFinal) -Destination $final -Force
                    Info "A assinatura falhou (código $codSt): o programa foi mantido SEM assinatura. $($saidaSt.Trim())"
                    $assinatura = 'falhou'
                }
            }
        }
    }
    $hash = (Get-FileHash $final -Algorithm SHA256).Hash
    # Limpa qualquer Abrir_Cofre.bat/.sha256/variante ARM64 de uma instalação ANTERIOR (versão antiga deste
    # instalador): o pacote final não deixa mais NENHUM arquivo "de fora" do programa -- só o CofreSenhas.exe e o
    # cofre.dat. Um arquivo solto na mesma pasta podia ser trocado JUNTO com o .exe por quem já tivesse acesso de
    # escrita ali, então não protegia contra ninguém (ver verificar_integridade() no programa e MODELO_DE_AMEACAS.md).
    foreach ($velho in 'Abrir_Cofre.bat', 'CofreSenhas.sha256', 'CofreSenhas-arm64.exe', 'CofreSenhas-arm64.sha256') {
        $pVelho = Join-Path $destino $velho
        if (Test-Path -LiteralPath $pVelho) {
            try { Remove-Item -LiteralPath $pVelho -Force -ErrorAction Stop; Info "removido $velho de uma instalação antiga (não existe mais nesta versão)" } catch {}
        }
    }
    Marca '6 Finalização (hash)'

    Write-Host ""
    Barra 5 5
    Write-Host "================ PRONTO ================" -ForegroundColor Green
    Write-Host "$nomeFinal criado em: $destino" -ForegroundColor Green
    Write-Host "Nada mais fica ao lado dele (sem .bat, sem .sha256): tudo o que é do programa está dentro deste" -ForegroundColor Green
    Write-Host "único arquivo compilado -- não há nada de fora para ser mexido ou copiado." -ForegroundColor Green
    Write-Host "Ao executar, o programa se descompacta numa pasta temporária ao lado dele (CofreSenhas_em_uso_...), apagada ao fechar. Nada vai para o %TEMP% do Windows." -ForegroundColor Gray
    Write-Host ""
    Write-Host "CÓDIGO SHA256 DO PROGRAMA (anote em PAPEL -- é a ÚNICA cópia confiável deste número):" -ForegroundColor Yellow
    Write-Host ("  " + ($hash -replace '(.{8})', '$1 ').Trim()) -ForegroundColor Yellow
    Write-Host "  Inteiro, numa linha só (para copiar):" -ForegroundColor Gray
    Write-Host "$hash" -ForegroundColor Yellow
    try { Set-Clipboard -Value $hash; Write-Host "  (já copiado para a área de transferência: cole onde precisar guardar)" -ForegroundColor Gray } catch {}
    Write-Host ""
    Write-Host "De propósito, o programa NÃO grava este número em nenhum arquivo ao lado dele: um arquivo solto" -ForegroundColor Gray
    Write-Host "podia ser trocado JUNTO com o .exe por quem já tivesse acesso de escrita na pasta, e não protegeria" -ForegroundColor Gray
    Write-Host "contra ninguém. Para conferir depois, abra o cofre e use o menu '...' > Verificar integridade do" -ForegroundColor Gray
    Write-Host "programa, e compare à mão com o que você anotou agora em papel. Fora isso, o que vale é:" -ForegroundColor Gray
    Write-Host "  Get-FileHash '$final'" -ForegroundColor Gray
    Write-Host ""
    Write-Host "Próximos passos:" -ForegroundColor Cyan
    $ondeTxt = if ($modoPc) { 'na pasta do computador' } else { 'no pendrive' }
    Write-Host "  1. Dê dois cliques no $nomeFinal em $destino e crie o cofre (se quiser dois fatores: 'Senha E chave')."
    Write-Host "     O cofre (cofre.dat) é criado ao lado do programa, $ondeTxt."
    Write-Host "     O cofre.dat e seus arquivos de apoio ficam ocultos e somente leitura: só o $nomeFinal aparece na pasta."
    if ($modoPc) {
        Write-Host "  2. Se usar chave de acesso, salve o arquivo .key num pendrive à parte e anote a chave em papel."
        Write-Host "  3. Ao abrir, o programa se descompacta numa pasta temporária ao lado dele (CofreSenhas_em_uso_...),"
        Write-Host "     que é apagada sozinha ao fechar. Nada vai para o %TEMP% do Windows."
        Write-Host "  4. Ligue o BitLocker no disco do computador e faça backup do cofre.dat num pendrive."
    } else {
        Write-Host "  2. Se usar chave de acesso, salve o arquivo .key em OUTRO pendrive (nunca no disco $($sistema):) e anote a chave em papel."
        Write-Host "  3. Ao abrir, o programa se descompacta numa pasta temporária ao lado dele, no pendrive (CofreSenhas_em_uso_...),"
        Write-Host "     que é apagada sozinha ao fechar. Nada vai para o disco $($sistema): nem para o %TEMP%. O pendrive precisa aceitar gravação."
        Write-Host "  4. Mantenha o BitLocker To Go ligado no pendrive inteiro (programa e cofre)."
    }
    Write-Host "  5. Na PRIMEIRA abertura o Windows pode mostrar 'O Windows protegeu o computador' (SmartScreen): clique em"
    Write-Host "     'Mais informações' > 'Executar mesmo assim'. É normal para programa novo e sem assinatura paga."
    Write-Host "     Se o antivírus colocar o CofreSenhas.exe em quarentena, restaure-o pelo próprio antivírus (ele é um"
    Write-Host "     falso alarme comum em programas compilados) e confira o SHA256 acima antes de usar."
    $okFinal = $true
    } finally {
        $script:CodigoSaida = if ($okFinal) { 0 } else { 1 }     # código de saída do script (o .bat repassa e avisa se der erro)
        # Em QUALQUER saída (sucesso, erro, Ctrl+C): mostra os tempos, guarda só o LOG no pendrive e apaga a pasta
        # de trabalho (_cb: ambiente, restos). Só o CACHE_PROJETO_NAO_MEXER fica. Nada da compilação vai para o C:
        try { Mostrar-Tempos } catch {}
        try { Stop-Transcript | Out-Null } catch {}
        # Log detalhado e estruturado (uma linha por fato; sem caminhos, sem nome de usuário): útil para auditar e para
        # descobrir por que a compilação falhou em outro computador. Fica em <pendrive>:\CofreSenhas\instalacao_detalhada.log
        try {
            if ($destino -and (Test-Path -LiteralPath $destino)) {
                $verCofre = ''; try { if ($fonte) { $verCofre = (Versao-Do-Cofre $fonte).ToString() } } catch {}
                $hashCurto = ''; try { if ($hashFonteTxt) { $hashCurto = $hashFonteTxt.Substring(0, 16) } } catch {}
                $linhasLog = New-Object System.Collections.ArrayList
                [void]$linhasLog.Add(("INSTALACAO resultado={0} cofre_versao={1} cofre_sha256={2} plataforma={3} so={4} powershell={5} fs={6} livre_gb={7} assinatura={8} total_s={9}" -f
                    $(if ($okFinal) { 'ok' } else { 'falha' }), $verCofre, $hashCurto, $plat, [Environment]::OSVersion.Version, $PSVersionTable.PSVersion, $fsEsc,
                    $(if ($null -ne $livreBytes) { [math]::Round($livreBytes / 1GB, 1) } else { '?' }), $assinatura, [math]::Round($cron.Elapsed.TotalSeconds)))
                foreach ($t in $tempos) { [void]$linhasLog.Add(("  etapa=`"{0}`" tempo={1}" -f $t.Etapa, $t.Tempo)) }
                if (-not $okFinal -and $estadoT.erro) { [void]$linhasLog.Add("  erro=`"" + (Remove-Caminhos $estadoT.erro) + "`"") }
                Add-LogDetalhado (Join-Path $destino 'instalacao_detalhada.log') $linhasLog.ToArray()
            }
        } catch {}
        try {
            if (Test-Path -LiteralPath $log) {
                New-Item -ItemType Directory -Path $logsDir -Force -ErrorAction Stop | Out-Null
                $carimbo = Get-Date -Format 'yyyyMMdd-HHmmss'
                Copy-Item -LiteralPath $log -Destination (Join-Path $logsDir "instalacao-$carimbo.log") -Force
                if (-not $okFinal) {
                    foreach ($af in $saidaNk, $erroNk) {
                        if (Test-Path -LiteralPath $af) { Copy-Item -LiteralPath $af -Destination (Join-Path $logsDir ("instalacao-$carimbo-" + (Split-Path $af -Leaf))) -Force }
                    }
                }
                Info "Log guardado em $logsDir (instalacao-$carimbo.log)"
            }
        } catch {}
        try {
            if ($destino -and (Test-Path -LiteralPath $destino)) {
                $res = Ocultar-Apoio $destino
                $nomeVisivel = if ($nomeFinal) { $nomeFinal } else { 'o programa' }
                if ($res.n -gt 0) { Info "Arquivos do cofre ocultos e protegidos ($($res.n) itens): só o $nomeVisivel aparece na pasta." }
                if ($res.falhou.Count -gt 0) {
                    Write-Host "   [ATENÇÃO] Não consegui esconder: $($res.falhou -join ', '). Provável antivírus segurando o arquivo " -NoNewline -ForegroundColor Yellow
                    Write-Host "agora há pouco (normal em .exe recém-criado). Feche e abra a pasta de novo (ou aperte F5): " -NoNewline -ForegroundColor Yellow
                    Write-Host "costuma já aparecer certo." -ForegroundColor Yellow
                } elseif ($res.n -gt 0) {
                    Info "Se ainda aparecerem na pasta, é só o Explorer não ter atualizado a tela: feche e abra a pasta de novo (ou aperte F5)."
                }
            }
        } catch {}
        try { Set-Location -LiteralPath $env:USERPROFILE } catch {}
        if ($cache -and (Test-Path -LiteralPath $cache)) {
            Info "Cache permanente em ${cache}: NAO MEXER. Pip, Zig, Nuitka e compilacao parcial ficam nesta pasta da raiz do projeto."
        }
        Remover-Pasta-Rapida $base
        try { if ($null -ne $modoConsoleOriginal -and $hc) { [void][W.C]::SetConsoleMode($hc, [uint32]$modoConsoleOriginal) } } catch {}   # QuickEdit volta ao que era
        if (Test-Path $base) { Info "aviso: não consegui apagar $base inteira (pode apagar à mão; ela só guarda restos da compilação)." }
    }
}

# Só instala quando o arquivo é EXECUTADO. Carregado com ". .\instalar_cofre.ps1" (como faz o Pester) só define as funções.
if ($MyInvocation.InvocationName -ne '.') {
    $script:CodigoSaida = 1                                   # só vira 0 quando a instalação termina com sucesso
    Instalar-Cofre ([string]($args | Select-Object -First 1))
    Write-Host ""
    Read-Host "Pressione ENTER para fechar"
    exit $script:CodigoSaida
}
