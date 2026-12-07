param([int]$PuertoBackend = 8001)
$ErrorActionPreference = 'Stop'
$adbLocal = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
$backendLocal = Join-Path (Split-Path $PSScriptRoot -Parent) 'BACKEND_POS'
$mutexLocal = New-Object System.Threading.Mutex($false, "Local\LumbreUsb_$PuertoBackend")
if (!$mutexLocal.WaitOne(0)) { $mutexLocal.Dispose(); exit 0 }
try {
    while ($true) {
        try {
            try {
                $saludLocal = Invoke-RestMethod "http://127.0.0.1:$PuertoBackend/health" -TimeoutSec 2
                if ($saludLocal.status -ne 'ok') { throw 'Respuesta inesperada' }
            } catch {
                $ocupadoLocal = Get-NetTCPConnection -LocalPort $PuertoBackend -State Listen -ErrorAction SilentlyContinue
                if (!$ocupadoLocal) {
                    & (Join-Path $backendLocal 'reiniciar-local.ps1') -Puerto $PuertoBackend
                }
            }
            $dispositivosLocal = @(& $adbLocal devices | Select-String '^([^\s]+)\s+device$' | ForEach-Object { $_.Matches[0].Groups[1].Value } | Where-Object { $_ -notlike 'emulator-*' })
            foreach ($serialLocal in $dispositivosLocal) {
                $tunelesLocal = & $adbLocal -s $serialLocal reverse --list
                if ($tunelesLocal -notmatch "tcp:8000\s+tcp:$PuertoBackend(?:\s|$)") {
                    & $adbLocal -s $serialLocal reverse tcp:8000 "tcp:$PuertoBackend"
                    if ($LASTEXITCODE -ne 0) { throw 'No se pudo restaurar el tunel USB' }
                    Write-Output "Tunel USB restaurado: $serialLocal"
                }
            }
        } catch { Write-Output "Reconexión pendiente: $($_.Exception.Message)" }
        Start-Sleep -Seconds 5
    }
} finally {
    $mutexLocal.ReleaseMutex()
    $mutexLocal.Dispose()
}
