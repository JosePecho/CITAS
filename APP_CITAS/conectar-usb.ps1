param([string]$Serial, [int]$PuertoBackend = 8001)
$ErrorActionPreference = 'Stop'
$adbLocal = Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe'
if (!(Test-Path -LiteralPath $adbLocal)) { throw 'No se encontró adb en el SDK local' }
if (!$Serial) {
    $dispositivos = @(& $adbLocal devices | Select-String '^([^\s]+)\s+device$' | ForEach-Object { $_.Matches[0].Groups[1].Value } | Where-Object { $_ -notlike 'emulator-*' })
    if ($dispositivos.Count -ne 1) { throw 'Conecta un celular autorizado o indica -Serial' }
    $Serial = $dispositivos[0]
}
try {
    $saludLocal = Invoke-RestMethod "http://127.0.0.1:$PuertoBackend/health" -TimeoutSec 2
    if ($saludLocal.status -ne 'ok') { throw 'Respuesta inesperada del backend' }
} catch {
    & (Join-Path (Split-Path $PSScriptRoot -Parent) 'BACKEND_POS\reiniciar-local.ps1') -Puerto $PuertoBackend
}
$apkLocal = Join-Path $PSScriptRoot 'app\build\outputs\apk\debug\app-debug.apk'
& $adbLocal -s $Serial install -r $apkLocal
if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar el APK' }
& (Join-Path $PSScriptRoot 'reconectar-usb.ps1') -Serial $Serial -PuertoBackend $PuertoBackend
$vigilanteLocal = Join-Path $PSScriptRoot 'mantener-usb.ps1'
Start-Process powershell.exe -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"`"$vigilanteLocal`"",'-PuertoBackend',"$PuertoBackend" -WindowStyle Hidden
& $adbLocal -s $Serial shell am force-stop pe.lumbre.citas
& $adbLocal -s $Serial shell monkey -p pe.lumbre.citas -c android.intent.category.LAUNCHER 1
if ($LASTEXITCODE -ne 0) { throw 'No se pudo iniciar Lumbre' }
Write-Host 'Celular conectado por USB al backend en http://127.0.0.1:8000'
