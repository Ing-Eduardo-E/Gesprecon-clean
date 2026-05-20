# AUDITORIA_F4_6_PRESUPUESTO.md
## F4.6 — Integración Nómina → Presupuestal

**Rama:** `arquitectura/f4.6-presupuesto`  
**Fecha:** 2026-06-05  
**Archivo auditado:**
- `backend/apps/nomina/application/services/integracion_presupuestal_service.py`

**Restricción:** Sin migraciones, sin cambios en modelos, sin emisión de eventos.

---

## 1. Inventario de funcionalidad

### Constantes / Mapeos

| Símbolo | Descripción |
|---------|-------------|
| `CAMPO_A_GRUPO` | Mapeo campo `NominaEmpleado` → `GrupoGasto`. 21 campos totales. |
| `GRUPOS_SERVICIOS_PERSONALES` | Grupos que van a CDP TP1 + RP NOMINA (12 valores). |
| `GRUPOS_CONTRIBUCIONES_PILA` | Grupos que van a CDP TP2 + RP SEGURIDAD_SOCIAL (10 valores). |
| `_PARES_CONCEPTO` | 2 pares `(grupos_set, TipoOperacionCDP, TipoContratoRP, etiqueta)`. |

### Clase `IntegracionPresupuestalNominaService`

| Método | Estado | Descripción |
|--------|--------|-------------|
| `generar_cdp_y_rp(periodo, usuario)` | ✅ Implementado | PASO 1. Genera o actualiza CDP+RP en ELABORADO/BORRADOR. |
| `_actualizar_cdp_y_rp(periodo, usuario)` | ✅ Implementado | Recalcula docs editables existentes. |
| `_actualizar_cdp(cdp, valor, detalles, periodo)` | ✅ Implementado | Actualiza CDP en ELABORADO. |
| `_actualizar_rp(rp, cdp, valor, detalles, periodo)` | ✅ Implementado | Actualiza RP en BORRADOR. |
| `generar_op_y_pp(periodo, usuario, ...)` | ✅ Implementado | PASO 2. Genera OP+PP por RP, causar OP automáticamente. |
| `orquestar_post_aprobacion(periodo, usuario, ...)` | ✅ Implementado | Orquesta OP+PP + Comprobante Egreso + Comprobante PILA. |
| `certificar_documentos_nomina(periodo, usuario)` | ✅ Implementado | ELABORADO→CERTIFICADO, BORRADOR→EXPEDIDO. Idempotente. |
| `anular_documentos(periodo, usuario, motivo)` | ✅ Implementado | Anula PP→OP→RP→CDP (orden inverso). |
| `generar_presupuesto_liquidacion_individual(liq, ...)` | ✅ Implementado | CDP+RP+OP para liquidación individual de prestaciones. |
| `_distribuir_nomina_por_centro(periodo, empresa)` | ✅ Implementado | Distribuye valores por centro para PUBLICA/EICE. |
| `_acumular_nomina_en_centro(resultado, centro_id, nomina)` | ✅ Implementado | Acumula campo→grupo en el dict de resultado. |
| `_prorratear_en_centros(resultado, nomina, prorrateos)` | ✅ Implementado | Distribuye porcentualmente en múltiples centros. |
| `_crear_cdp(...)` | ✅ Implementado | Crea CDP con detalles en ELABORADO. |
| `_crear_rp(...)` | ✅ Implementado | Crea RP con detalles en BORRADOR. |
| `_cargar_configuraciones(empresa, vigencia)` | ✅ Implementado | Carga `ConfiguracionRubroNomina` activos. |
| `_cargar_prorrateos(empresa, vigencia_anio)` | ✅ Implementado | Carga porcentajes de distribución. |
| `_get_centro_obj(centro_id)` | ✅ Implementado | Obtiene objeto `CentroCostoModel`. |
| `_generar_numero_op(empresa, vigencia)` | ✅ Implementado | Formato `OP-YYYY-NNNN`. |
| `_generar_numero_pp(empresa, vigencia)` | ✅ Implementado | Formato `PP-YYYY-NNNN`. |
| `_generar_comprobante_egreso(periodo, usuario, pps)` | ✅ Implementado | Comprobante consolidado de egreso. |
| `_generar_comprobantes_egreso_colectivos(...)` | ✅ Implementado | Un comprobante por empleado (prestaciones colectivas). |

---

## 2. Hallazgos de Seguridad

### H-01 — Verificación de disponibilidad sin `select_for_update()` (Riesgo: MEDIO)

**Archivo:** `integracion_presupuestal_service.py`, bloque de verificación en `generar_cdp_y_rp` (~líneas 230-250)

**Problema:**  
El cálculo de disponibilidad presupuestal:
```python
disponible = config.rubro.presupuesto_actual - config.rubro.ejecutado - config.rubro.cdps_certificados
```
se realiza sobre datos cargados previamente en `_cargar_configuraciones()` mediante `select_related('rubro')`.
Esta lectura NO usa `select_for_update()`, por lo que en condiciones de concurrencia (dos períodos de nómina
ejecutados simultáneamente sobre el mismo rubro), ambas transacciones podrían leer el mismo saldo disponible
y las dos generar CDPs a partir de él sin advertencia.

**Contexto:** Actualmente la verificación solo emite una *advertencia* (no bloqueo), así que el impacto
concreto se produce al certificar el CDP (cuando sí hay bloqueo en la lógica del modelo). Sin embargo,
la advertencia previa sería incorrecta (indicaría saldo suficiente cuando no lo hay), lo que puede generar
confusión al usuario.

**Recomendación:** No aplica corrección en F4.6 (sin cambio de modelos). Documentar el comportamiento
y asegurar cobertura de test que demuestre la advertencia cuando el saldo es insuficiente.

---

### H-02 — `except (ValidationError, Exception)` demasiado amplio (Riesgo: BAJO)

**Archivo:** `generar_op_y_pp` (~línea 660) y `generar_presupuesto_liquidacion_individual` (~línea 1879)

**Problema:**
```python
try:
    op.causar(usuario)
except (ValidationError, Exception) as exc:
    advertencias.append(...)
```
`except Exception` captura absolutamente todo: errores de programación (`AttributeError`, `TypeError`),
fallos de BD (`OperationalError`), etc. Viola la convención del proyecto que exige captura específica.
Si `op.causar()` tiene un bug interno, el error queda silenciado como advertencia y la OP queda en
estado incorrecto.

**Recomendación (sin cambio de modelo):**
```python
except (ValidationError, ValueError) as exc:
    advertencias.append(...)
```
Ticket de seguimiento abierto — corrección en sprint posterior.

---

### H-03 — `except Exception` genérico en `orquestar_post_aprobacion` (Riesgo: BAJO)

**Archivo:** `orquestar_post_aprobacion` (~líneas 775-810)

**Problema:**  
Los bloques para `_generar_comprobante_egreso` y `GeneradorComprobantePILA.generar()` usan
`except Exception as exc`, lo cual es aceptable *sólo si* son operaciones opcionales que no deben tumbar
el flujo principal. En este caso los comprobantes son documentos obligatorios contables, por lo que
silenciarlos como advertencia puede generar inconsistencias contables.

**Recomendación:** Agregar logging con `exc_info=True` (ya existe) y alertas de monitoreo cuando
este bloque se dispara. Ticket de seguimiento.

---

### H-04 — Sin validación de vigencia CERRADA en `generar_cdp_y_rp` (Riesgo: ALTO)

**Archivo:** `generar_cdp_y_rp`

**Problema:**  
El servicio no verifica si la `VigenciaFiscal` del período está en estado `CERRADA`.
Según la regla normativa del proyecto (CLAUDE.md, sección "Vigencia fiscal"):
> "Antes de crear cualquier documento financiero... se debe validar que `vigencia.estado != EstadoVigencia.CERRADA`"

Actualmente, si se intenta generar CDPs/RPs para una vigencia cerrada, la operación puede completarse
sin error en `generar_cdp_y_rp` (el CDP queda en ELABORADO), pero fallará al intentar certificar el CDP
(la validación existe en el modelo). Este comportamiento es confuso: el usuario crea documentos
presupuestales que luego no puede certificar por una razón que no se detectó al inicio.

**Recomendación:** Agregar al inicio de `generar_cdp_y_rp`:
```python
from apps.comun.models import EstadoVigencia
vigencia_obj = VigenciaFiscal.objects.filter(empresa=empresa, anio=vigencia).first()
if vigencia_obj and vigencia_obj.estado == EstadoVigencia.CERRADA:
    raise ValueError(
        f'No se pueden generar documentos de nómina en la vigencia {vigencia} (CERRADA).'
    )
```
**Estado:** Corrección recomendada en sprint siguiente. F4.6 documenta el gap con test que verifica el
comportamiento actual.

---

### H-05 — Multi-tenant: filtro implícito en `anular_documentos` (Riesgo: BAJO)

**Archivo:** `anular_documentos`

**Problema:**  
Los querysets de PPs y OPs usan:
```python
PagoPresupuestal.objects.filter(op__rp__periodo_nomina=periodo).exclude(...)
ObligacionPresupuestal.objects.filter(rp__periodo_nomina=periodo).exclude(...)
```
El filtro por `periodo` es suficiente dado que un `PeriodoNomina` solo pertenece a una empresa (row-level
isolation). Sin embargo, añadir `empresa=periodo.empresa` explícitamente sería más defensivo y consistente
con el patrón anti-IDOR del proyecto.

**Recomendación:** Agregar `empresa=periodo.empresa` en todos los querysets de `anular_documentos`.

---

## 3. Hallazgos de Rendimiento

### P-01 — N+1 en `anular_documentos` al cargar CDPs (Riesgo: BAJO)

**Problema:**
```python
for rp in RegistroPresupuestal.objects.filter(periodo_nomina=periodo):
    for detcdp in rp.cdps.all():  # ← N queries: una por RP
        cdp_ids.add(detcdp.cdp_id)
```

**Corrección:**
```python
RegistroPresupuestal.objects.filter(periodo_nomina=periodo).prefetch_related('cdps')
```

---

### P-02 — N+1 en `_generar_comprobantes_egreso_colectivos` (Riesgo: MEDIO)

**Problema:**  
Dentro del loop `for nom in nominas:` se hace:
```python
existente = ComprobanteEgresoNomina.objects.filter(
    periodo_nomina=periodo,
    detalles__nomina_empleado=nom,
).exclude(estado=EstadoEgresoNomina.ANULADO).first()
```
Esto genera una query adicional **por cada empleado** para verificar si ya existe comprobante.  
Para un período con 100 empleados → 100 queries adicionales.

**Corrección recomendada:** Pre-cargar los comprobantes existentes antes del loop:
```python
# Pre-cargar IDs de nominas_empleado ya con comprobante
nominas_con_comprobante = set(
    DetalleEgresoNomina.objects.filter(
        egreso__periodo_nomina=periodo,
    ).exclude(
        egreso__estado=EstadoEgresoNomina.ANULADO,
    ).values_list('nomina_empleado_id', flat=True)
)
# En el loop:
if nom.id in nominas_con_comprobante:
    continue
```

---

## 4. Hallazgos de Mantenibilidad

### M-01 — Porcentaje calculado con `float` en 5 lugares (Riesgo: BAJO-MEDIO)

**Problema:**  
La convención del proyecto exige usar `Decimal` para todos los cálculos relacionados con dinero.
Sin embargo, el cálculo de porcentaje en `CDPDetalle` y `RPDetalleRubro` usa:
```python
porcentaje=Decimal(str(round(float(det['valor']) / float(valor_total) * 100, 2))),
```
Este patrón aparece en: `_crear_cdp`, `_crear_rp`, `_actualizar_cdp`, `_actualizar_rp` y
`generar_presupuesto_liquidacion_individual` (5 duplicaciones).

El porcentaje no es un valor monetario crítico (no afecta saldos), pero la conversión a `float`
puede producir redondeo binario impreciso. La multiplicación `* 100` con floats puede dar
`99.99999` en lugar de `100.0`.

**Corrección recomendada:**
```python
def _calcular_porcentaje(valor: Decimal, total: Decimal) -> Decimal:
    if total == 0:
        return Decimal('0.00')
    return (valor / total * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
```

**Impacto:** Bajo (no afecta saldos presupuestales). Ticket de seguimiento.

---

### M-02 — Lógica de porcentaje duplicada en 5 lugares

Ver M-01. La corrección del helper `_calcular_porcentaje` elimina la duplicación.

---

### M-03 — `_generar_numero_op` / `_generar_numero_pp` sin `select_for_update`

**Problema:**  
Ambos métodos buscan el último número con `.order_by('-id').first()` sin bloqueo de escritura.
Bajo concurrencia (dos usuarios aprueban nómina simultáneamente), podrían generarse OPs con el mismo número.

**Contexto:** `@transaction.atomic` en `generar_op_y_pp` reduce el riesgo, pero no lo elimina si
Django no serializa las lecturas dentro de la transacción.

**Recomendación:** Usar `select_for_update()` o una secuencia de BD para garantizar unicidad.

---

## 5. Hallazgos Normativos

### N-01 — Cumplimiento Decreto 111/1996: CORRECTO

El flujo CDP(ELABORADO) → certificar → RP(BORRADOR) → expedir → OP → PP sigue correctamente el
ciclo presupuestal. Los saldos de rubros solo se afectan al certificar/expedir, no al crear en ELABORADO.

### N-02 — Ausencia de validación de vigencia CERRADA (ver H-04)

Ver hallazgo H-04. El modelo del CDP puede tener la validación, pero el servicio no lanza error
preventivo antes de crear el CDP en ELABORADO.

### N-03 — Cesantías como cuenta por pagar: CORRECTO

`TIPOS_CUENTA_POR_PAGAR = frozenset({'cesantias'})` → solo cesantías omiten PP.
El comportamiento es correcto: cesantías se acumulan durante el año y se pagan en enero del siguiente.

### N-04 — Prestaciones colectivas con PP auto-confirmado: CORRECTO

`TIPOS_PRESTACIONES_COLECTIVAS` → prima servicios, prima navidad, intereses cesantías, vacaciones
reciben PP confirmado automáticamente. Correcto para flujos de pago inmediato.

---

## 6. Resumen de Hallazgos

| ID | Dimensión | Severidad | Estado |
|----|-----------|-----------|--------|
| H-01 | Seguridad/Concurrencia | MEDIO | Documentado — corrección en modelo |
| H-02 | Seguridad/Manejo errores | BAJO | Ticket seguimiento |
| H-03 | Seguridad/Manejo errores | BAJO | Ticket seguimiento |
| H-04 | Seguridad/Normativa | ALTO | Documentado — corrección recomendada |
| H-05 | Seguridad/Multi-tenant | BAJO | Ticket seguimiento |
| P-01 | Rendimiento | BAJO | Ticket seguimiento |
| P-02 | Rendimiento | MEDIO | Ticket seguimiento |
| M-01 | Mantenibilidad | BAJO | Ticket seguimiento |
| M-02 | Mantenibilidad | BAJO | Mismo que M-01 |
| M-03 | Mantenibilidad | BAJO | Ticket seguimiento |
| N-01 | Normativa | — | ✅ CORRECTO |
| N-02 | Normativa | ALTO | Mismo que H-04 |
| N-03 | Normativa | — | ✅ CORRECTO |
| N-04 | Normativa | — | ✅ CORRECTO |

**Hallazgos bloqueantes (requieren corrección antes de producción):** H-04 (vigencia cerrada).  
**Resto:** Tickets de mejora continua.

---

## 7. Cobertura de Tests F4.6

### Tests Puros (`test_f46_presupuesto_puros.py`)

- Mapeo CAMPO_A_GRUPO: claves esperadas y asignación a grupo correcto
- Grupos TP1 y TP2 son disjuntos
- Todo campo de CAMPO_A_GRUPO pertenece a TP1 o TP2 (sin huérfanos)
- `_PARES_CONCEPTO` tiene exactamente 2 pares con tipos correctos
- `TIPOS_CUENTA_POR_PAGAR` solo contiene 'cesantias'
- `TIPOS_PRESTACIONES_COLECTIVAS` tiene los 4 tipos correctos
- Lógica de `_acumular_nomina_en_centro` (mock)
- Lógica de `_prorratear_en_centros` (mock)
- Formato de número OP/PP: `OP-YYYY-NNNN`
- Cálculo de porcentaje: documenta el uso actual de `float`

### Tests de Integración (`test_f46_presupuesto_integracion.py`)

- `certificar_documentos_nomina`: ELABORADO→CERTIFICADO, BORRADOR→EXPEDIDO
- `certificar_documentos_nomina` idempotente (segunda llamada no falla)
- Aislamiento multi-tenant: empresa A no ve CDPs/RPs de empresa B
- Advertencia cuando rubro sin saldo suficiente
- Periodo 'cesantias' genera OP sin PP
- Numeración única: múltiples OPs en mismo periodo tienen números distintos
- Gap H-04: generar_cdp_y_rp no valida vigencia CERRADA (test documental)
