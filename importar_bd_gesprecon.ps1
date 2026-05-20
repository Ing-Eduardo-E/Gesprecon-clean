# Script de Importación de Base de Datos Gesprecon
# Este script importa la base de datos PostgreSQL en el equipo destino

$ErrorActionPreference = "Stop"

# Buscar automáticamente la instalación de PostgreSQL
Write-Host "Buscando instalación de PostgreSQL..." -ForegroundColor Yellow
$pgPath = Get-ChildItem "C:\Program Files\PostgreSQL" -Recurse -Filter "pg_restore.exe" -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty DirectoryName

if (-not $pgPath) {
    Write-Host "Error: No se encontró PostgreSQL instalado" -ForegroundColor Red
    exit 1
}

Write-Host "PostgreSQL encontrado en: $pgPath" -ForegroundColor Green

# Configuración
$PG_BIN = $pgPath
$DB_NAME = "gesprecon_db"
$DB_USER = "postgres"
$DB_HOST = "localhost"
$DB_PORT = "5432"

Write-Host "IMPORTACIÓN DE BASE DE DATOS GESPRECON" -ForegroundColor Cyan

# Buscar archivo de backup
$backupFiles = Get-ChildItem -Filter "gesprecon_db_backup_*.backup" | Sort-Object LastWriteTime -Descending

if ($backupFiles.Count -eq 0) {
    Write-Host "Error: No se encontró ningún archivo de backup" -ForegroundColor Red
    exit 1
}

$BACKUP_FILE = $backupFiles[0].Name
Write-Host "Archivo: $BACKUP_FILE" -ForegroundColor Green

# Solicitar contraseña
$DB_PASSWORD = Read-Host "Contraseña PostgreSQL (por defecto: root123)" -AsSecureString
$BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($DB_PASSWORD)
$PlainPassword = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)

if ([string]::IsNullOrWhiteSpace($PlainPassword)) {
    $PlainPassword = "root123"
}

$env:PGPASSWORD = $PlainPassword

try {
    Write-Host "Creando base de datos..." -ForegroundColor Yellow
    & "$PG_BIN\psql.exe" -U $DB_USER -h $DB_HOST -p $DB_PORT -d postgres -c "DROP DATABASE IF EXISTS $DB_NAME;"
    & "$PG_BIN\psql.exe" -U $DB_USER -h $DB_HOST -p $DB_PORT -d postgres -c "CREATE DATABASE $DB_NAME WITH ENCODING='UTF8';"
    
    Write-Host "Importando datos..." -ForegroundColor Yellow
    & "$PG_BIN\pg_restore.exe" -U $DB_USER -h $DB_HOST -p $DB_PORT -d $DB_NAME -v $BACKUP_FILE
    
    Write-Host "IMPORTACIÓN COMPLETADA!" -ForegroundColor Green
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
} finally {
    $env:PGPASSWORD = $null
}
