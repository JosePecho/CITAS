param([string]$Serial, [int]$PuertoBackend = 8001)
$ErrorActionPreference = 'Stop'
$adbLocal = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
if (!$Serial) {
    $dispositivos = @(& $adbLocal devices | Select-String '^([^\s]+)\s+device$' | ForEach-Object { $_.Matches[0].Groups[1].Value } | Where-Object { $_ -notlike 'emulator-*' })
    if ($dispositivos.Count -ne 1) { throw 'Conecta un celular autorizado o indica -Serial' }
    $Serial = $dispositivos[0]
}
try {
    $saludLocal = Invoke-RestMethod "http://127.0.0.1:$PuertoBackend/health" -TimeoutSec 3
    $catalogoLocal = Invoke-RestMethod "http://127.0.0.1:$PuertoBackend/api/v1/intereses" -TimeoutSec 3
    $interesesLocal = @($catalogoLocal)
    if ($saludLocal.status -ne 'ok' -or !$interesesLocal.Count) { throw 'Respuesta de backend invalida' }
}
catch { throw 'El backend está apagado. Ejecutar BACKEND_POS\reiniciar-local.ps1' }
& $adbLocal -s $Serial reverse tcp:8000 "tcp:$PuertoBackend"
if ($LASTEXITCODE -ne 0) { throw 'No se pudo restaurar el túnel USB' }
$tunelLocal = & $adbLocal -s $Serial reverse --list
if ($tunelLocal -notmatch "tcp:8000\s+tcp:$PuertoBackend(?:\s|$)") { throw 'No se encontro el tunel USB esperado' }
Write-Host "USB conectado al puerto $PuertoBackend; API y MariaDB responden con $($interesesLocal.Count) intereses."
