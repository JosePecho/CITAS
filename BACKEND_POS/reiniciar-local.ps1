param([int]$Puerto = 8001)
$ErrorActionPreference = 'Stop'
$pythonLocal = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$listenerLocal = Get-NetTCPConnection -LocalPort $Puerto -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listenerLocal) {
    $procesoLocal = Get-CimInstance Win32_Process -Filter "ProcessId=$($listenerLocal.OwningProcess)"
    if ($procesoLocal.CommandLine -notmatch [regex]::Escape($pythonLocal) -or $procesoLocal.CommandLine -notmatch 'scripts[\\/]servir-local\.py') {
        throw "El puerto $Puerto está ocupado por otro proceso; no se detuvo"
    }
    Stop-Process -Id $listenerLocal.OwningProcess
}
Start-Process -FilePath $pythonLocal -ArgumentList 'scripts/servir-local.py','--host','127.0.0.1','--port',"$Puerto" -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'server-out.log') -RedirectStandardError (Join-Path $PSScriptRoot 'server-error.log')
for ($intentoLocal=0; $intentoLocal -lt 20; $intentoLocal++) {
    Start-Sleep -Milliseconds 500
    try {
        $saludLocal = Invoke-RestMethod "http://127.0.0.1:$Puerto/health" -TimeoutSec 1
        if ($saludLocal.status -eq 'ok') { Write-Host 'Backend activo y conectado a MariaDB'; return }
    } catch { }
}
throw 'No inició el backend; consultar server-error.log'
