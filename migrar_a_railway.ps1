# Script de Migración de Base de Datos Local a Railway
# Este script exporta datos locales y los importa a Railway

$ErrorActionPreference = "Stop"

# Configuración LOCAL
$PG_BIN = "C:\Program Files\PostgreSQL\18\bin"
$LOCAL_DB_NAME = "gesprecon_db"
$LOCAL_DB_USER = "postgres"
$LOCAL_DB_HOST = "localhost"
$LOCAL_DB_PORT = "5432"
$BACKUP_FILE = "railway_migration_$(Get-Date -Format 'yyyyMMdd_HHmmss').sql"

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "  MIGRACIÓN LOCAL → RAILWAY" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# PASO 1: Solicitar credenciales locales
Write-Host "PASO 1: Exportar base de datos local" -ForegroundColor Yellow
Write-Host ""
$LOCAL_PASSWORD = Read-Host "Contraseña PostgreSQL local (por defecto: root123)" -AsSecureString
$BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($LOCAL_PASSWORD)
$LocalPlainPassword = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)

if ([string]::IsNullOrWhiteSpace($LocalPlainPassword)) {
    $LocalPlainPassword = "root123"
}

# PASO 2: Exportar datos locales
Write-Host "Exportando base de datos local..." -ForegroundColor Yellow
$env:PGPASSWORD = $LocalPlainPassword

try {
    & "$PG_BIN\pg_dump.exe" -U $LOCAL_DB_USER -h $LOCAL_DB_HOST -p $LOCAL_DB_PORT --clean --if-exists --no-owner --no-acl -f $BACKUP_FILE $LOCAL_DB_NAME
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Exportación local completada" -ForegroundColor Green
        Write-Host "  Archivo: $BACKUP_FILE" -ForegroundColor Gray
        Write-Host "  Tamaño: $((Get-Item $BACKUP_FILE).Length / 1KB) KB" -ForegroundColor Gray
        Write-Host ""
    } else {
        throw "Error al exportar la base de datos local"
    }
} catch {
    Write-Host "✗ Error: $_" -ForegroundColor Red
    exit 1
}

# PASO 3: Configuración de Railway (credenciales obtenidas automáticamente)
Write-Host "PASO 2: Configurar conexión a Railway" -ForegroundColor Yellow
Write-Host ""
Write-Host "Usando credenciales de Railway del proyecto Gesprecon..." -ForegroundColor Cyan
Write-Host ""

# Credenciales de Railway - Conexión TCP externa
$RAILWAY_HOST = "mainline.proxy.rlwy.net"
$RAILWAY_PORT = "31308"
$RAILWAY_USER = "postgres"
$RAILWAY_DB = "railway"
$RailwayPlainPassword = "kEGJjpHcPFqwBGmaJXutwQwBPmQHDJBJ"

Write-Host "✓ Host: $RAILWAY_HOST" -ForegroundColor Gray
Write-Host "✓ Port: $RAILWAY_PORT" -ForegroundColor Gray
Write-Host "✓ Database: $RAILWAY_DB" -ForegroundColor Gray

Write-Host ""
Write-Host "Verificando conexión a Railway..." -ForegroundColor Yellow

# Probar conexión
$env:PGPASSWORD = $RailwayPlainPassword
& "$PG_BIN\psql.exe" -U $RAILWAY_USER -h $RAILWAY_HOST -p $RAILWAY_PORT -d $RAILWAY_DB -c "SELECT 1;" 2>&1 | Out-Null

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Conexión a Railway exitosa" -ForegroundColor Green
    Write-Host ""
} else {
    Write-Host "✗ Error al conectar a Railway" -ForegroundColor Red
    Write-Host "Verifica las credenciales e intenta nuevamente" -ForegroundColor Yellow
    exit 1
}

# PASO 4: Importar datos a Railway
Write-Host "PASO 3: Importar datos a Railway" -ForegroundColor Yellow
Write-Host ""
Write-Host "⚠️  ADVERTENCIA: Esto eliminará todos los datos existentes en Railway" -ForegroundColor Red
$confirm = Read-Host "¿Deseas continuar? (escribe 'SI' para confirmar)"

if ($confirm -ne "SI") {
    Write-Host "Operación cancelada" -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "Importando datos a Railway..." -ForegroundColor Yellow
Write-Host "(Esto puede tomar varios minutos)" -ForegroundColor Gray

try {
    $env:PGPASSWORD = $RailwayPlainPassword
    & "$PG_BIN\psql.exe" -U $RAILWAY_USER -h $RAILWAY_HOST -p $RAILWAY_PORT -d $RAILWAY_DB -f $BACKUP_FILE 2>&1 | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "=========================================" -ForegroundColor Green
        Write-Host "  ✓ MIGRACIÓN COMPLETADA" -ForegroundColor Green
        Write-Host "=========================================" -ForegroundColor Green
        Write-Host ""
        Write-Host "Los datos se han migrado exitosamente a Railway" -ForegroundColor Green
        Write-Host ""
        Write-Host "SIGUIENTES PASOS:" -ForegroundColor Cyan
        Write-Host "1. Verifica los datos en tu aplicación de Vercel" -ForegroundColor White
        Write-Host "2. Puedes eliminar el archivo: $BACKUP_FILE" -ForegroundColor White
    } else {
        throw "Error al importar datos a Railway"
    }
} catch {
    Write-Host ""
    Write-Host "✗ Error durante la importación: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "Archivo de backup guardado: $BACKUP_FILE" -ForegroundColor Yellow
    Write-Host "Puedes intentar importarlo manualmente" -ForegroundColor Yellow
    exit 1
} finally {
    $env:PGPASSWORD = $null
}
