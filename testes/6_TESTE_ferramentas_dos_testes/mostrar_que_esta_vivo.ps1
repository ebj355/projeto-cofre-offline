# Mostra na janela, a cada 30 s, que os testes estao VIVOS: qual bateria (X de 10), ha quanto tempo ela roda e qual
# teste esta rodando agora. Sem isto a janela ficava muda por ate 40 min (cada bateria grava a saida direto no arquivo
# de resultado) e nao dava para saber se algo estava acontecendo.
# Le dois arquivos de estado (escritos pelos .bat e pelo rodar_todos.py / rodar_pentest.py):
#   <Status>        = "Bateria 1 de 10 - motor do cofre"
#   <Status>.teste  = nome do teste que esta rodando agora
# Termina sozinho quando <Status> e apagado (fim do Testar Tudo), se o processo que o chamou fechar, ou depois de 8 h.
param([Parameter(Mandatory = $true)][string]$Status, [int]$Intervalo = 30, [int]$PaiPid = 0)
$inicioGeral = Get-Date
$limite = $inicioGeral.AddHours(8)
Start-Sleep -Seconds 5
while ((Test-Path -LiteralPath $Status) -and ((Get-Date) -lt $limite)) {
    if ($PaiPid -gt 0 -and -not (Get-Process -Id $PaiPid -ErrorAction SilentlyContinue)) { break }
    try {
        $bat = (Get-Content -LiteralPath $Status -TotalCount 1 -ErrorAction Stop)
        $desde = (Get-Item -LiteralPath $Status).LastWriteTime
        $min = [int]((Get-Date) - $desde).TotalMinutes
        $total = [int]((Get-Date) - $inicioGeral).TotalMinutes
        $linha = "  [VIVO {0:HH:mm}] {1} | ha {2} min (total {3} min)" -f (Get-Date), $bat, $min, $total
        $arqTeste = "$Status.teste"
        if ((Test-Path -LiteralPath $arqTeste) -and ((Get-Item -LiteralPath $arqTeste).LastWriteTime -ge $desde)) {
            $teste = (Get-Content -LiteralPath $arqTeste -TotalCount 1 -ErrorAction SilentlyContinue)
            $mt = [int]((Get-Date) - (Get-Item -LiteralPath $arqTeste).LastWriteTime).TotalMinutes
            if ($teste) { $linha += " | agora: $teste (ha $mt min)" }
        }
        Write-Host $linha
    } catch { }
    for ($i = 0; $i -lt $Intervalo -and (Test-Path -LiteralPath $Status); $i++) { Start-Sleep -Seconds 1 }
}
