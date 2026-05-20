# Auditoría F4.7 — Integración Nómina → Contabilidad

**Fecha:** 2026-05-30  
**Rama:** `arquitectura/f4.7-contabilidad`  
**Auditor:** GitHub Copilot  
**Módulos analizados:**
- `apps/nomina/application/services/integracion_presupuestal_service.py` (métodos `orquestar_post_aprobacion`, `_generar_comprobante_egreso`, `_generar_comprobantes_egreso_colectivos`)
- `apps/contabilidad/domain/services/motor_contabilidad.py` (`generar_asiento_nomina`, `generar_asiento_presupuestal`)
- `apps/contabilidad/domain/services/generador_comprobante_pila.py`
- `apps/contabilidad/infrastructure/models/comprobante_egreso_nomina_model.py`
- `apps/contabilidad/infrastructure/models/comprobante_pila_model.py`
- `apps/contabilidad/infrastructure/models/comprobante_model.py` (`ComprobanteContable`, `AsientoContable`)
- `apps/contabilidad/infrastructure/models/configuracion_model.py` (`ConfiguracionContable`)
- `apps/nomina/infrastructure/models/punto_integracion_contable.py`
- `apps/contabilidad/signals.py`

---

## Resumen ejecutivo

La integración nómina → contabilidad está **parcialmente implementada**. Existen tres flujos de generación activos:

1. **Signal `NOMINA_PERIODO`** (al aprobar período): genera `ComprobanteContable` tipo NO via `MotorContabilidad.generar_asiento_nomina`.
2. **`_generar_comprobante_egreso` / `_generar_comprobantes_egreso_colectivos`** (post-aprobación): generan `ComprobanteEgresoNomina` + `DetalleEgresoNomina`.
3. **`GeneradorComprobantePILA.generar`** (post-aprobación): genera `ComprobantePagoPILA` + `DetalleEmpleadoPILA`.

Los hallazgos más críticos son: asiento contable de nómina **incompleto** (no incluye aportes patronales), y **race condition** en consecutivos de comprobantes.

---

## Hallazgos

### 🔴 H-01 — ALTO: Asiento contable de nómina incompleto (aportes patronales ausentes)

**Archivo:** `motor_contabilidad.py`, método `generar_asiento_nomina` (línea ~430)

**Descripción:** El asiento que genera el `MotorContabilidad` para la causación de nómina **no incluye los aportes patronales** a seguridad social y parafiscales. Según la normativa NICSP/CGN, la causación completa de la nómina requiere:

```
ASIENTO CORRECTO (causación completa):
  DB 5101  Gastos Personal – Sueldos           total_devengados
  DB 5115  Gastos SS Patronal – Salud           aporte_salud_patronal (8.5%)
  DB 5115  Gastos SS Patronal – Pensión         aporte_pension_patronal (12%)
  DB 5115  Gastos SS Patronal – ARL             aporte_arl
  DB 5112  Gastos Parafiscales – SENA           aporte_sena
  DB 5112  Gastos Parafiscales – ICBF           aporte_icbf
  DB 5112  Gastos Parafiscales – Caja           aporte_caja_compensacion
  CR 2424  Retenciones SS – Salud emp.          deduccion_salud (4%)
  CR 2424  Retenciones SS – Pensión emp.        deduccion_pension (4%)
  CR 2424  CxP SS Patronal – Salud             aporte_salud_patronal
  CR 2424  CxP SS Patronal – Pensión           aporte_pension_patronal
  CR 2424  CxP ARL / Parafiscales              aporte_arl + parafiscales
  CR 2511  Salarios por pagar                  neto_pagar
```

**Código actual** (solo registra devengados del empleado y sus deducciones):
```python
asientos_data = [
    (cuenta_sueldos, total_devengados, 'debito', "Gastos de Personal - Nómina"),
    (cuenta_salud, total_salud_emp, 'credito', "Retenciones Salud Empleados"),
    (cuenta_pension, total_pension_emp, 'credito', "Retenciones Pensión Empleados"),
    # ← aportes patronales AUSENTES
    (cuenta_nomina, total_neto, 'credito', "Sueldos y Salarios por Pagar"),
]
```

**Impacto:** Los estados financieros de la entidad subregistran el gasto de personal (omiten ~25-30% del costo laboral total). Incumple la Circular CGN 007/2018.

**Corrección propuesta:** Agregar cuentas de gasto y pasivo para aportes patronales en `ConfiguracionContable` y sumarlos en el asiento.

---

### 🔴 H-02 — ALTO: Asiento puede quedar desbalanceado sin error

**Archivo:** `motor_contabilidad.py`, `generar_asiento_nomina` (línea ~490)

**Descripción:** Si una cuenta contable no existe en el catálogo (`CatalogoContable.DoesNotExist` en `_resolver`), el asiento se omite silenciosamente:

```python
for cuenta, valor, lado, detalle in asientos_data:
    if not cuenta or not valor:  # ← salta el asiento sin advertencia
        continue
    AsientoContable.objects.create(...)
```

No hay validación posterior de que `total_debito == total_credito`. El `ComprobanteContable` queda en estado `CONTABILIZADO` con un asiento desbalanceado.

**Impacto:** Error contable silencioso. El libro diario queda descuadrado. No se detecta hasta la conciliación manual.

**Corrección propuesta:** 
```python
# Post-creación: verificar balance
diferencia = comprobante.total_debito - comprobante.total_credito
if diferencia != Decimal('0.00'):
    raise ValueError(
        f'Asiento desbalanceado para NOMINA_PERIODO {periodo.id}: '
        f'débito={comprobante.total_debito}, crédito={comprobante.total_credito}'
    )
```

---

### 🟡 H-03 — MEDIO: Race condition en consecutivos de comprobantes

**Archivos:** 
- `motor_contabilidad.py` línea ~403: `tipo_no.consecutivo_actual += 1; tipo_no.save()`
- `integracion_presupuestal_service.py` línea ~862: `numero = (ultimo or 0) + 1`
- `integracion_presupuestal_service.py` línea ~1021: `siguiente_numero = (ultimo or 0) + 1`

**Descripción:** Los consecutivos se calculan con read-modify-write sin bloqueo:

```python
# En MotorContabilidad:
tipo_no.consecutivo_actual += 1
tipo_no.save()  # ← race condition si dos transacciones paralelas

# En _generar_comprobante_egreso:
ultimo = ComprobanteEgresoNomina.objects.filter(...).order_by('-numero').values_list('numero', flat=True).first()
numero = (ultimo or 0) + 1  # ← gap si hay concurrencia
```

**Corrección propuesta:**
```python
# Para TipoComprobante:
TipoComprobante.objects.filter(pk=tipo_no.pk).update(
    consecutivo_actual=models.F('consecutivo_actual') + 1
)
tipo_no.refresh_from_db()

# Para ComprobanteEgresoNomina (dentro de atomic):
ultimo_qs = ComprobanteEgresoNomina.objects.select_for_update().filter(
    empresa=empresa
).order_by('-numero')
```

---

### 🟡 H-04 — MEDIO: `PuntoIntegracionContable` nunca se procesa

**Archivo:** `apps/nomina/infrastructure/models/punto_integracion_contable.py`

**Descripción:** El modelo `PuntoIntegracionContable` fue creado en migración y tiene métodos `marcar_generado` y `marcar_error`, pero **ningún servicio crea registros en esta tabla** ni existe un procesador que lea los `PENDIENTE` y los convierta en comprobantes. El TODO del código indica "Q3 2026".

```python
# TODO: Integrar con módulo contable cuando esté disponible (Q3 2026)
```

**Estado actual:** `ce_generado` siempre `False`, `estado` siempre `PENDIENTE` para cualquier registro hipotético. La tabla está vacía.

**Impacto bajo:** No afecta funcionalidad actual, pero el modelo es dead code hasta que se implemente el procesador.

**Acción requerida:** Documentar explícitamente en `CLAUDE.md` que F4.7 no implementa el procesamiento de `PuntoIntegracionContable` (postergado a Q3 2026).

---

### 🟡 H-05 — MEDIO: Signal usa string literal en lugar de enum

**Archivo:** `apps/contabilidad/signals.py` línea ~84

**Descripción:**
```python
if instance.estado == 'aprobado':  # ← string literal, no enum
```

Si el valor del estado `APROBADO` en `PeriodoNomina` cambia (refactoring), el signal dejará de dispararse silenciosamente.

**Corrección propuesta:**
```python
from apps.nomina.infrastructure.models import PeriodoNomina

ESTADO_APROBADO = 'aprobado'  # constante en un solo lugar, o usar:
if instance.estado == PeriodoNomina.EstadoPeriodo.APROBADO:
```

(Requiere verificar que `PeriodoNomina` tenga definido `EstadoPeriodo` como `TextChoices`.)

---

### 🟡 H-06 — MEDIO: Multi-tenant check explícito ausente en `_generar_comprobante_egreso`

**Archivo:** `integracion_presupuestal_service.py` línea ~870

**Descripción:** El filtro de idempotencia no agrega `empresa` explícitamente:

```python
existente = ComprobanteEgresoNomina.objects.filter(
    periodo_nomina=periodo,  # ← empresa implícita via periodo.empresa
).exclude(estado=EstadoEgresoNomina.ANULADO).first()
```

Aunque `periodo.empresa` implica el tenant, el patrón CLAUDE.md requiere filtrar explícitamente por `empresa` en todos los querysets de objetos financieros.

**Corrección propuesta:**
```python
existente = ComprobanteEgresoNomina.objects.filter(
    empresa=empresa,
    periodo_nomina=periodo,
).exclude(estado=EstadoEgresoNomina.ANULADO).first()
```

---

### 🟡 H-07 — MEDIO: Signal de nómina no captura excepciones del motor contable

**Archivo:** `apps/contabilidad/signals.py` línea ~85

**Descripción:** Si `MotorContabilidad.generar_asiento_nomina` lanza una excepción (cuenta no existe, error de BD), la excepción se propaga al signal y podría interrumpir el flujo de aprobación del período. Las OPs que se generan en la misma transacción podrían quedar en estado inconsistente.

```python
@receiver(post_save, sender=PeriodoNomina)
def procesar_contabilizacion_nomina(sender, instance, created, **kwargs):
    if instance.estado == 'aprobado':
        # ← SIN try/except — falla silenciosa imposible; falla explosiva probable
        MotorContabilidad.generar_asiento_nomina(...)
```

**Corrección propuesta:** Envolver en try/except y loguear:
```python
try:
    MotorContabilidad.generar_asiento_nomina(...)
except Exception as exc:
    logger.error('Error generando asiento NOMINA_PERIODO %s: %s', instance.id, exc, exc_info=True)
    # No re-lanzar — el flujo de aprobación no debe fallar por error contable
```

---

### 🔵 P-01 — RENDIMIENTO: N+1 en `generar_asiento_nomina`

**Archivo:** `motor_contabilidad.py` línea ~450

**Descripción:** El parámetro `liquidaciones` llega como queryset de `NominaEmpleado`. Se accede a `l.total_devengados`, `l.deduccion_salud`, etc. — campos directos del modelo, no FKs — así que no hay N+1. Sin embargo, el queryset no usa `.only()` y carga todos los campos del modelo (160 campos en `NominaEmpleado`).

**Severidad baja:** Solo afecta al aprobar un período. No es crítico para la carga actual.

---

### 🔵 P-02 — RENDIMIENTO: `ConfiguracionContable` cargada sin cache por signal

**Archivo:** `motor_contabilidad.py` línea ~435

**Descripción:** Cada vez que se aprueba un período, el signal carga `ConfiguracionContable` con `select_related`. Si múltiples períodos se aprueban en batch, se repite la query sin cache.

**Severidad baja:** Impacto mínimo en carga actual.

---

### 🔵 M-01 — MANTENIBILIDAD: `MotorContabilidad` y `GeneradorComprobantePILA` son clases de métodos estáticos sin DI

**Descripción:** Toda la lógica está en `@staticmethod`. Esto hace que los tests de integración requieran base de datos real o mocks complejos de los modelos.

**No es bloqueante** para la funcionalidad actual, pero dificulta escribir tests puros.

---

### 🔵 N-01 — NORMATIVA: OPs de nómina no generan asiento PRESUPUESTO_OP (correcto pero no documentado)

**Archivo:** `apps/contabilidad/signals.py` línea ~11

**Descripción:** El signal retorna early para OPs de nómina:
```python
if getattr(instance, 'documento_tipo', None) == 'NOMINA':
    return  # ← correcto: asiento contable ya está en NOMINA_PERIODO
```

Esto es **normativamente correcto** (el asiento de causación se hace cuando se aprueba el período, no cuando se causan las OPs individuales). Sin embargo, no está documentado explícitamente en el código ni en `CLAUDE.md`.

**Acción:** Agregar comentario de bloque en el signal explicando el flujo doble: presupuestal (OP/PP) vs. contable (NOMINA_PERIODO).

---

## Gap analysis — ¿Qué falta implementar?

| Componente | Estado | Descripción |
|------------|--------|-------------|
| `MotorContabilidad.generar_asiento_nomina` | ⚠️ Incompleto | Falta aportes patronales (H-01) |
| `ComprobanteContable` balance check | ❌ Falta | No valida débito == crédito (H-02) |
| `PuntoIntegracionContable` procesador | ❌ Pendiente Q3 2026 | Dead code sin procesador (H-04) |
| `GeneradorComprobantePILA.generar` | ✅ Funcional | Genera comprobante PILA OK |
| `_generar_comprobante_egreso` | ✅ Funcional | Genera CE por período OK |
| `_generar_comprobantes_egreso_colectivos` | ✅ Funcional | Genera CE por empleado OK |
| Signal `procesar_contabilizacion_nomina` | ⚠️ Frágil | Sin try/except (H-07); string literal (H-05) |
| `ConfiguracionContable` cuentas nómina | ⚠️ Parcial | Faltan cuentas de aportes patronales |

---

## Inventario de código existente

### Modelos contables de nómina

| Modelo | Tabla | Propósito |
|--------|-------|-----------|
| `ComprobanteEgresoNomina` | `contabilidad_egreso_nomina` | Cabecera CE por período/empleado |
| `DetalleEgresoNomina` | (FK a anterior) | Detalle por empleado (devengados/deducciones/aportes) |
| `FirmanteComprobanteEgreso` | (FK a anterior) | Firmantes del CE (inmutables post-generado) |
| `ComprobantePagoPILA` | `contabilidad_pago_pila` | Cabecera planilla PILA por período |
| `DetalleEmpleadoPILA` | (FK a anterior) | Detalle por empleado (salud+pensión+ARL+parafiscales) |
| `ComprobanteContable` | `contabilidad_comprobante` | Cabecera asientos contables (tipo NO, CE, CP...) |
| `AsientoContable` | `contabilidad_asiento` | Líneas de débito/crédito (partida doble) |
| `ConfiguracionContable` | OneToOne con Empresa | Cuentas configurables por empresa |
| `PuntoIntegracionContable` | `nomina_punto_integracion_contable` | Cola de documentos pendientes (dead code) |

### Flujo de generación al aprobar período

```
PeriodoNomina.save(estado='aprobado')
    │
    ├─ [Signal] procesar_contabilizacion_nomina
    │      → MotorContabilidad.generar_asiento_nomina()
    │             → ComprobanteContable (NOMINA_PERIODO) + AsientoContable
    │
    └─ orquestar_post_aprobacion()
           │
           ├─ generar_op_y_pp()
           │     └─ OP.causar() → [Signal] → asiento PRESUPUESTO_OP (omitido para NOMINA)
           │
           ├─ _generar_comprobante_egreso()  ← o _generar_comprobantes_egreso_colectivos()
           │     → ComprobanteEgresoNomina + DetalleEgresoNomina
           │     → vincula ComprobanteContable (NOMINA_PERIODO) ya creado
           │
           └─ GeneradorComprobantePILA.generar()
                 → ComprobantePagoPILA + DetalleEmpleadoPILA
```

---

## Prioridad de corrección

| # | Hallazgo | Prioridad | Esfuerzo |
|---|----------|-----------|---------|
| H-01 | Aportes patronales ausentes en asiento | ALTA | Alto |
| H-02 | Asiento desbalanceado sin error | ALTA | Bajo |
| H-03 | Race condition consecutivos | MEDIA | Medio |
| H-07 | Signal sin try/except | MEDIA | Bajo |
| H-05 | String literal en signal | MEDIA | Bajo |
| H-06 | Multi-tenant explícito | BAJA | Bajo |
| H-04 | PuntoIntegracionContable dead code | BAJA | Alto (Q3 2026) |

---

*Generado automáticamente por auditoría F4.7. Ver también: `AUDITORIA_MODULO_PRESUPUESTAL.md`, `AUDITORIA_F4_6_PRESUPUESTO.md`*
