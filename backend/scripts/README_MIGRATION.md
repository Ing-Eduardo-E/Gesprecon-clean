# Script de Migración de Fechas

## Problema

Las fechas ingresadas por el usuario estaban sufriendo un offset de -1 día al guardarse debido a conversiones incorrectas de timezone entre frontend (local) y backend (UTC).

**Ejemplo:**
- Usuario ingresa: `30-01-2025` (Colombia, UTC-5)
- Se guardaba como: `29-01-2025` ❌

## Solución Implementada

### Backend
1. `NaiveDateField` en todos los serializers
2. Middleware de timezone para Colombia
3. Configuración de formatos de fecha en DRF

### Frontend
1. `toISODateString()` en todos los servicios
2. Utilidades de fecha mejoradas
3. Componentes de formulario actualizados

## Script de Migración de Datos Existentes

El script `fix_timezone_dates.py` corrige las fechas que ya están guardadas con offset.

### Prerequisitos

```bash
# Asegurarse de estar en el entorno virtual
cd backend
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Instalar django-extensions si no está instalado
pip install django-extensions
```

### Uso

#### 1. Análisis (Dry-Run) - SIEMPRE PRIMERO

```bash
# Analizar todas las fechas (sin modificar)
python manage.py runscript fix_timezone_dates --script-args=--dry-run

# Analizar con más detalles
python manage.py runscript fix_timezone_dates --script-args=--dry-run --verbose

# Analizar solo un módulo específico
python manage.py runscript fix_timezone_dates --script-args=--dry-run --module=cdp
python manage.py runscript fix_timezone_dates --script-args=--dry-run --module=rp
python manage.py runscript fix_timezone_dates --script-args=--dry-run --module=op
python manage.py runscript fix_timezone_dates --script-args=--dry-run --module=pp
```

#### 2. Backup de la Base de Datos

**CRÍTICO:** Siempre hacer backup antes de corregir fechas.

```bash
# PostgreSQL
pg_dump -U postgres -d gesprecon_db > backup_antes_migracion_fechas.sql

# O usar el script de backup del proyecto
python manage.py dumpdata > backup_antes_migracion_fechas.json
```

#### 3. Corrección de Fechas

```bash
# Corregir TODAS las fechas con offset detectadas
python manage.py runscript fix_timezone_dates --script-args=--fix

# Corregir solo un módulo específico
python manage.py runscript fix_timezone_dates --script-args=--fix --module=cdp
```

### Ejemplo de Salida

```
================================================================================
SCRIPT DE CORRECCIÓN DE FECHAS CON OFFSET DE TIMEZONE
================================================================================

🔧 MODO FIX: Se corregirán las fechas detectadas
⚠️  ASEGÚRESE DE TENER UN BACKUP DE LA BASE DE DATOS

¿Desea continuar? (escriba 'si' para confirmar): si

🔍 Analizando CertificadoDisponibilidadPresupuestal...
  ✅ CertificadoDisponibilidadPresupuestal #123.fecha_expedicion: 2025-01-29 → 2025-01-30
  ✅ CertificadoDisponibilidadPresupuestal #124.fecha_expedicion: 2025-02-14 → 2025-02-15
  ✅ 2 fechas corregidas en CertificadoDisponibilidadPresupuestal

🔍 Analizando RegistroPresupuestal...
  ✅ RegistroPresupuestal #45.fecha_inicio_contrato: 2025-01-29 → 2025-01-30
  ✅ RegistroPresupuestal #45.fecha_fin_contrato: 2025-06-29 → 2025-06-30
  ✅ 2 fechas corregidas en RegistroPresupuestal

================================================================================
REPORTE DE MIGRACIÓN DE FECHAS
================================================================================

Registros analizados: 150
Fechas analizadas: 450
Fechas con posible offset detectadas: 8
Fechas corregidas: 8

✅ CORRECCIONES REALIZADAS (8):
  - CertificadoDisponibilidadPresupuestal #123.fecha_expedicion: 2025-01-29 → 2025-01-30
  - CertificadoDisponibilidadPresupuestal #124.fecha_expedicion: 2025-02-14 → 2025-02-15
  ...

================================================================================

✅ Script finalizado
```

### Heurística de Detección

El script usa la siguiente lógica para detectar fechas con offset:

1. Compara `fecha_del_campo` con `created_at` del registro
2. Si `fecha_del_campo` es exactamente **1 día anterior** a `created_at`
3. Y el registro fue creado después de las 5am UTC (12am Colombia)
4. → Muy probablemente es un offset de timezone

**Ejemplo:**
- Registro creado: `2025-01-30 15:00:00 UTC` (10:00am Colombia)
- `fecha_expedicion`: `2025-01-29`
- Detección: ✅ Offset detectado → Corregir a `2025-01-30`

### Módulos Procesados

El script analiza los siguientes módulos:

| Módulo | Modelo | Campos Analizados |
|--------|--------|-------------------|
| `cdp` | CertificadoDisponibilidadPresupuestal | fecha_elaboracion, fecha_expedicion, fecha_vencimiento, fecha_anulacion |
| `rp` | RegistroPresupuestal | fecha_elaboracion, fecha_expedicion, fecha_inicio_contrato, fecha_fin_contrato, fecha_anulacion |
| `op` | ObligacionPresupuestal | fecha_elaboracion, fecha_causacion, fecha_anulacion, documento_fecha |
| `pp` | PagoPresupuestal | fecha_elaboracion, fecha_pago_programada, fecha_pago_real |
| `cronograma` | CronogramaPago | fecha_pago_programada, fecha_pago_real |

### Casos Edge

**Fechas correctas NO serán modificadas:**
- Fechas que coinciden con `created_at`
- Fechas posteriores a `created_at`
- Fechas más de 1 día anteriores a `created_at`
- Registros sin `created_at`

**Fechas que podrían no corregirse automáticamente:**
- Registros muy antiguos sin `created_at`
- Fechas ingresadas manualmente con offset intencional
- Registros importados de otros sistemas

### Validación Post-Migración

Después de correr el script, verificar:

```bash
# 1. Verificar fechas en módulos críticos
python manage.py shell

>>> from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal
>>> from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal

# Ver últimos CDPs creados
>>> cdps = CertificadoDisponibilidadPresupuestal.objects.order_by('-created_at')[:5]
>>> for cdp in cdps:
...     print(f"CDP {cdp.numero_cdp}: elaborado={cdp.fecha_elaboracion}, expedido={cdp.fecha_expedicion}, created={cdp.created_at.date()}")

# Ver últimos RPs creados
>>> rps = RegistroPresupuestal.objects.order_by('-created_at')[:5]
>>> for rp in rps:
...     print(f"RP {rp.numero_rp}: inicio={rp.fecha_inicio_contrato}, fin={rp.fecha_fin_contrato}, created={rp.created_at.date()}")
```

## Rollback

Si algo sale mal después de la migración:

### Opción 1: Restaurar desde Backup

```bash
# PostgreSQL
psql -U postgres -d gesprecon_db < backup_antes_migracion_fechas.sql

# Django JSON
python manage.py flush  # ⚠️ Borra todos los datos
python manage.py loaddata backup_antes_migracion_fechas.json
```

### Opción 2: Revertir Manualmente

El script NO guarda un log de qué se modificó, por eso es crítico:
1. Ejecutar SIEMPRE con `--dry-run` primero
2. Hacer backup ANTES de `--fix`
3. Anotar la salida del script

## Prevención Futura

Las correcciones en el código (serializers + middleware + frontend) previenen que el problema vuelva a ocurrir:

✅ Nuevas fechas se guardarán correctamente
✅ Middleware fuerza timezone de Colombia
✅ `NaiveDateField` evita conversiones automáticas
✅ Frontend usa `toISODateString()` para enviar fechas

## Soporte

Si encuentra problemas:
1. Verificar que el backup existe
2. Revisar los logs del script
3. Ejecutar solo con `--dry-run` y revisar el reporte
4. Probar con un módulo específico primero: `--module=cdp`
5. Contactar al equipo de desarrollo con el reporte completo
