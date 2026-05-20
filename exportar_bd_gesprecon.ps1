# Script de Exportación de Base de Datos Gesprecon
# Este script exporta la base de datos PostgreSQL local

$ErrorActionPreference = "Stop"

# Configuración
$PG_BIN = "C:\Program Files\PostgreSQL\18\bin"
$DB_NAME = "gesprecon_db"
$DB_USER = "postgres"
$DB_HOST = "localhost"
$DB_PORT = "5432"
$BACKUP_FILE = "gesprecon_db_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').backup"

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  EXPORTACIÓN DE BASE DE DATOS GESPRECON" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Solicitar contraseña
$DB_PASSWORD = Read-Host "Ingresa la contraseña de PostgreSQL (por defecto: root123)" -AsSecureString
$BSTR = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($DB_PASSWORD)
$PlainPassword = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($BSTR)

# Si no se ingresa contraseña, usar la por defecto
if ([string]::IsNullOrWhiteSpace($PlainPassword)) {
    $PlainPassword = "root123"
}

Write-Host "Exportando base de datos: $DB_NAME" -ForegroundColor Yellow
Write-Host "Archivo de destino: $BACKUP_FILE" -ForegroundColor Yellow
Write-Host ""

# Configurar variable de entorno para la contraseña
$env:PGPASSWORD = $PlainPassword

try {
    # Ejecutar pg_dump
    & "$PG_BIN\pg_dump.exe" -U $DB_USER -h $DB_HOST -p $DB_PORT -F c -b -v -f $BACKUP_FILE $DB_NAME
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "================================================" -ForegroundColor Green
        Write-Host "  ¡EXPORTACIÓN COMPLETADA EXITOSAMENTE!" -ForegroundColor Green
        Write-Host "================================================" -ForegroundColor Green
        Write-Host ""
        Write-Host "Archivo generado: $BACKUP_FILE" -ForegroundColor Green
        Write-Host "Tamaño: $((Get-Item $BACKUP_FILE).Length / 1MB) MB" -ForegroundColor Green
        Write-Host ""
        Write-Host "SIGUIENTE PASO:" -ForegroundColor Cyan
        Write-Host "1. Transfiere el archivo '$BACKUP_FILE' a tu otro equipo" -ForegroundColor White
        Write-Host "2. Ejecuta el script 'importar_bd_gesprecon.ps1' en el otro equipo" -ForegroundColor White
    } else {
        Write-Host "Error al exportar la base de datos" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
    exit 1
} finally {
    # Limpiar la contraseña de la memoria
    $env:PGPASSWORD = $null
}
