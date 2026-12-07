param(
    [string]$XamppPath = 'C:\xampp2',
    [string]$Usuario = 'root',
    [int]$Puerto = 3306,
    [switch]$SolicitarClave
)
$ErrorActionPreference = 'Stop'
$cliente = Join-Path $XamppPath 'mysql\bin\mysql.exe'
$servidor = Join-Path $XamppPath 'mysql\bin\mysqld.exe'
if (!(Test-Path $cliente)) { throw "No se encuentra MariaDB en $XamppPath" }
$conexion = New-Object Net.Sockets.TcpClient
try { $conexion.Connect('127.0.0.1', $Puerto); $activo = $true }
catch { $activo = $false }
finally { $conexion.Dispose() }
if (!$activo) {
    Start-Process -FilePath $servidor -ArgumentList "--defaults-file=$($XamppPath.Replace('\','/'))/mysql/bin/my.ini", '--bind-address=127.0.0.1', "--port=$Puerto" -WindowStyle Hidden
    Start-Sleep -Seconds 3
}
$opciones = @('--no-defaults', '--default-character-set=utf8mb4', '-h', '127.0.0.1', '-P', "$Puerto", '-u', $Usuario)
if ($SolicitarClave) { $opciones += '-p' }
$codificacionAnterior = $global:OutputEncoding
try {
    $global:OutputEncoding = New-Object Text.UTF8Encoding($false)
    $existe = & $cliente @opciones -N -B -e "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='lumbre_db';"
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo consultar el servidor' }
    if ($existe -eq '1') {
        $carpetaRespaldo = Join-Path $PSScriptRoot 'respaldos'
        New-Item -ItemType Directory -Force -Path $carpetaRespaldo | Out-Null
        $respaldo = Join-Path $carpetaRespaldo (('lumbre_db_{0}_{1}.sql' -f (Get-Date -Format 'yyyyMMdd_HHmmss'), [guid]::NewGuid().ToString('N')))
        $dump = Join-Path $XamppPath 'mysql\bin\mysqldump.exe'
        & $dump @opciones --single-transaction --routines --triggers --events "--result-file=$respaldo" lumbre_db
        if ($LASTEXITCODE -ne 0) { throw 'Error creando respaldo: importacion cancelada' }
        Write-Host "Respaldo: $respaldo"
    }
    foreach ($archivo in @('tablas.sql', 'integridad.sql')) {
        Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot $archivo) | & $cliente @opciones
        if ($LASTEXITCODE -ne 0) { throw "Error importando $archivo" }
    }
    $aplicada = & $cliente @opciones -N -B -e "SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA='lumbre_db' AND TABLE_NAME='esquema_migraciones';"
    if ($LASTEXITCODE -ne 0) { throw 'Error consultando migraciones' }
    $version = '0'
    if ($aplicada -eq '1') {
        $version = & $cliente @opciones -N -B -e "SELECT COUNT(*) FROM lumbre_db.esquema_migraciones WHERE version='002_funcionalidad';"
        if ($LASTEXITCODE -ne 0) { throw 'Error consultando version' }
    }
    if ($version -eq '0') {
        Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'migraciones\002_funcionalidad.sql') | & $cliente @opciones
        if ($LASTEXITCODE -ne 0) { throw 'Error migrando: conservar respaldo; DDL no es transaccional' }
    }
    Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'reglas.sql') | & $cliente @opciones
    if ($LASTEXITCODE -ne 0) { throw 'Error instalando reglas' }
} finally {
    $global:OutputEncoding = $codificacionAnterior
}
& $cliente @opciones -e 'SELECT VERSION(); USE lumbre_db; SHOW TABLES;'
if ($LASTEXITCODE -ne 0) { throw 'Error verificando la base' }
