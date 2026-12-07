param([string[]]$Tareas = @(':app:assembleDebug', ':domain:test', ':data:test', ':app:lintDebug'))
$ErrorActionPreference = 'Stop'
$jdkLocal = Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot '.tools') -Directory -Filter 'jdk-*' -ErrorAction SilentlyContinue | Select-Object -First 1
$javaAnterior = $env:JAVA_HOME
Push-Location $PSScriptRoot
try {
    if ($jdkLocal) { $env:JAVA_HOME = $jdkLocal.FullName }
    & (Join-Path $PSScriptRoot 'gradlew.bat') @Tareas --console=plain
    if ($LASTEXITCODE -ne 0) { throw 'Fallo la compilacion o una verificacion Gradle' }
} finally {
    $env:JAVA_HOME = $javaAnterior
    Pop-Location
}
