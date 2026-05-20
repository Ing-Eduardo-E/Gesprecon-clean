# RESUMEN INTEGRACIÓN FASE 1 — Nómina ↔ Presupuestal ↔ Contabilidad

## Brechas Implementadas

### Brecha #1: Auto-causación de OPs al aprobar período de nómina
**Archivo**: `backend/apps/nomina/application/services/integracion_presupuestal_service.py`
**Cambio**: Después de crear cada OP en `generar_op_y_pp()`, se invoca `op.causar(usuario)` automáticamente.
- Si la causación falla (saldo insuficiente, estado inválido), se captura en `try/except` y se agrega a `advertencias`.
- Al causar, el signal `procesar_contabilizacion_op` en `contabilidad/signals.py` genera automáticamente el asiento presupuestal.
- **Flujo**: OP creada ELABORADA → `causar()` → CAUSADA → signal → ComprobanteContable tipo OP.

### Brecha #2: Modelo ComprobanteEgresoNomina
**Archivo nuevo**: `backend/apps/contabilidad/infrastructure/models/comprobante_egreso_nomina_model.py`
**Modelos creados**:
- `ComprobanteEgresoNomina`: Cabecera del comprobante de egreso de nómina por período.
  - FKs a: `PeriodoNomina`, `ComprobanteContable`, `PagoPresupuestal` (todos opcionales excepto periodo)
  - Estados: BORRADOR → APROBADO → PAGADO → ANULADO
  - Totales: devengados, deducciones, neto
- `DetalleEgresoNomina`: Línea por empleado/concepto dentro del egreso.
  - FK a: `NominaEmpleado`, `Beneficiario`
  - Tipos: DEVENGADO, DEDUCCION, APORTE_PATRONAL
- **Registrado en**: `__init__.py`, `admin.py`, serializers, views, urls (ruta: `egresos-nomina/`)

### Brecha #5: Cuentas contables configurables para nómina
**Archivos modificados**:
1. `backend/apps/contabilidad/infrastructure/models/configuracion_model.py`:
   - Nuevos campos: `cuenta_gasto_auxilio_transporte`, `cuenta_pasivo_salud`, `cuenta_pasivo_pension`
2. `backend/apps/contabilidad/domain/services/motor_contabilidad.py`:
   - `generar_asiento_nomina()` refactorizado para leer de `ConfiguracionContable`
   - Fallback: si no hay configuración o un campo es null, usa código hardcodeado por defecto
   - Ya no hardcodea `tipo_entidad='EICE'`; usa `empresa.tipo_empresa`
3. `backend/apps/contabilidad/admin.py`:
   - Admin de ConfiguracionContable actualizado con los 3 nuevos campos

## Migración Generada
- `contabilidad/migrations/0011_add_nomina_accounts_and_egreso_model.py`
  - 3 nuevos campos en ConfiguracionContable
  - 2 nuevos modelos (ComprobanteEgresoNomina + DetalleEgresoNomina)

## Validación
- `python manage.py check`: 0 issues
- 37 tests de integración nómina-presupuestal: **35 passed, 2 failed (preexistentes - encoding)**
- Los 2 fallos preexistentes son `test_error_sin_rps_previos` y `test_error_ops_duplicadas` por encoding de caracteres en mensajes de error (ñ, í, ú).

## Archivos Modificados
| Archivo | Tipo de cambio |
|---------|---------------|
| `nomina/application/services/integracion_presupuestal_service.py` | +15 líneas (auto-causar OP) |
| `contabilidad/infrastructure/models/configuracion_model.py` | +24 líneas (3 FK nuevas) |
| `contabilidad/domain/services/motor_contabilidad.py` | Refactorizado generar_asiento_nomina() |
| `contabilidad/infrastructure/models/comprobante_egreso_nomina_model.py` | **NUEVO** (~130 líneas) |
| `contabilidad/infrastructure/models/__init__.py` | +5 líneas exports |
| `contabilidad/admin.py` | +17 líneas (nuevo admin + campos config) |
| `contabilidad/presentation/api/serializers/contabilidad_serializers.py` | +30 líneas |
| `contabilidad/presentation/api/views/contabilidad_views.py` | +20 líneas |
| `contabilidad/urls.py` | +2 líneas (import + ruta) |

## Brechas Pendientes (Fase 2)
- **Brecha #3**: Flujo PP ELABORADO → PAGADO (auto-pagar al aprobar período cerrado)
- **Brecha #4**: Comprobante de egreso por entidad PILA (aportes patronales)
- **Brecha #6**: Activar PuntoIntegracionContable para signals nómina→contabilidad
