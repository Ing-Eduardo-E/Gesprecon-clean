# AUDITORÍA F4.9 — Eventos nómina.*.v1 (outbox + integración)

**Rama:** `arquitectura/f4.9-eventos-nomina`  
**Fecha:** 2026-06-14  
**Módulo auditado:** `apps/nomina/domain/services/eventos_nomina.py`  
**Referencia de infraestructura:** `apps/comun/services/outbox.py` + `apps/comun/models/outbox.py`  

---

## Resumen ejecutivo

La capa de eventos de nómina estaba implementada como **stubs** (funciones vacías que solo hacían `return False` o `return None`). Esta auditoría identificó y corrigió 5 hallazgos, añadió 3 topics y funciones faltantes, y creó la cobertura de tests completa.

---

## Hallazgos

### H-01 — Stubs sin implementación real (6 funciones)
**Criticidad:** Alta  
**Estado:** ✅ CORREGIDO en F4.9

**Descripción:**  
Las funciones `emitir_empleado_creado`, `emitir_empleado_actualizado`, `emitir_empleado_retirado`, `emitir_empleado_reactivado`, `emitir_empleado_salario_cambiado` y `emitir_empleado_cargo_cambiado` eran stubs que nunca llamaban a `emit_outbox_event`. El código tenía el comentario `# TODO: implementar`.

**Impacto antes de corregir:**  
Ningún evento de nómina era emitido al outbox, por lo que ningún consumidor downstream recibía notificaciones sobre cambios en empleados.

**Corrección aplicada:**  
Cada función fue reescrita para llamar a `emit_outbox_event(topic=..., payload={...}, tenant_id=..., dedupe_key=build_dedupe_key(...))` usando import diferido (`from apps.comun.services.outbox import ...` dentro de la función) para respetar el patrón establecido.

---

### H-02 — Topics y emitters faltantes para periodo y DIAN
**Criticidad:** Media  
**Estado:** ✅ CORREGIDO en F4.9

**Descripción:**  
Los eventos del ciclo de vida de periodos de nómina (`liquidado`, `pagado`) y de documentos DIAN (`emitido`) no tenían topic ni función definidos. Siendo la nómina electrónica DIAN un flujo crítico, su ausencia en el bus de eventos es una brecha.

**Topics añadidos:**
- `TOPIC_PERIODO_LIQUIDADO = "nomina.periodo.liquidado.v1"`
- `TOPIC_PERIODO_PAGADO = "nomina.periodo.pagado.v1"`
- `TOPIC_DIAN_DOCUMENTO_EMITIDO = "nomina.dian.documento_emitido.v1"`

**Funciones añadidas:**
```python
emitir_periodo_liquidado(*, empresa_id, periodo_id, anio, mes, tipo_periodo) -> None
emitir_periodo_pagado(*, empresa_id, periodo_id, anio, mes, tipo_periodo) -> None
emitir_dian_documento_emitido(*, empresa_id, documento_id, cune, tipo_documento, numero) -> None
```

Estas funciones usan parámetros `keyword-only` (`*`) porque no dependen de un objeto ORM: reciben datos ya serializables para mantener el dominio limpio.

---

### H-03 — Emisión de eventos en capa de presentación
**Criticidad:** Media  
**Estado:** ⚠️ DETECTADO — pendiente refactor (no se corrige en F4.9)

**Descripción:**  
En `apps/nomina/presentation/api/nomina_views.py`, algunos ViewSets llaman directamente a los emitters de `eventos_nomina.py` desde la capa de presentación. Según el patrón DDD del proyecto, los eventos de dominio deben emitirse desde la capa de aplicación (Use Cases) o desde servicios de dominio, nunca desde Views/ViewSets.

**Riesgo:**  
Si en el futuro se crea un use case que también emite el mismo evento, habría doble emisión. Además, los tests de los ViewSets necesitan mockear los emitters, acoplando los tests de presentación con la infraestructura de eventos.

**Acción recomendada:**  
Mover las llamadas a emitters a los Use Cases correspondientes (p.ej. `CrearEmpleadoUseCase`, `ActualizarEmpleadoUseCase`).

---

### H-04 — `emitir_empleado_retirado` no está cableado desde ningún servicio
**Criticidad:** Baja  
**Estado:** ⚠️ DETECTADO — pendiente cableado

**Descripción:**  
La función `emitir_empleado_retirado` está correctamente implementada, pero no se invoca desde ningún Use Case, ViewSet ni servicio de dominio. Un retiro de empleado no genera evento en el outbox.

**Localización esperada:**  
Debería llamarse desde el servicio o use case que cambia el estado del empleado a `'retirado'` y establece la `fecha_retiro`.

**Acción recomendada:**  
Identificar el servicio responsable del retiro y agregar `emitir_empleado_retirado(empleado, motivo=motivo)` después de la operación de escritura, dentro del mismo bloque `transaction.atomic()`.

---

### H-05 — Tests F4.1 incompatibles con la implementación real
**Criticidad:** Media  
**Estado:** ✅ CORREGIDO en F4.9

**Descripción:**  
La clase `TestEventosNominaStub` en `test_f41_empleado_integracion.py` era una clase pytest pura (sin herencia de `TestCase` ni fixture `@pytest.mark.django_db`). Con los stubs reemplazados por llamadas reales a `emit_outbox_event()` → `transaction.on_commit()`, los tests fallaban con:

```
Failed: Database access not allowed, use the "django_db" mark, or the "db" fixture.
```

**Corrección aplicada:**  
`class TestEventosNominaStub:` → `class TestEventosNominaStub(TestCase):`

**Por qué funciona:**  
En `django.test.TestCase`, los tests se envuelven en una transacción de base de datos con rollback automático. Los callbacks registrados con `transaction.on_commit()` **nunca se ejecutan** porque la transacción nunca hace commit real. Esto garantiza que:
1. Los tests de F4.1 siguen verificando solo "no lanza excepción".
2. No se persisten eventos en `OutboxEvent` durante esos tests.
3. El comportamiento deseado (sin efectos secundarios) se mantiene.

---

## Cambios aplicados

| Archivo | Tipo de cambio | Descripción |
|---------|---------------|-------------|
| `apps/nomina/domain/services/eventos_nomina.py` | Modificación | Stubs → implementación real. 3 topics y 3 funciones añadidos. `__all__` actualizado. |
| `apps/nomina/tests/unit/test_f41_empleado_integracion.py` | Corrección | `TestEventosNominaStub:` → `TestEventosNominaStub(TestCase):` |
| `apps/nomina/tests/unit/test_f49_eventos_puros.py` | Nuevo | 36 tests unitarios puros (sin BD). Mocking de `emit_outbox_event`. |
| `apps/nomina/tests/integration/test_f49_eventos_integracion.py` | Nuevo | 20 tests de integración con PostgreSQL real (`TransactionTestCase`). |

---

## Cobertura de tests

### Tests unitarios puros (`test_f49_eventos_puros.py`) — 36 tests

| Clase | Tests | Descripción |
|-------|-------|-------------|
| `TestTopicConstantes` | 9 | Verifica el valor string de cada topic. |
| `TestSnapshotDiffObservables` | 5 | `snapshot_observables_empleado`, `diff_observables_empleado`. |
| `TestEmitirEmpleado` | 10 | Cada emitter de empleado: topic, payload, retorno. Mocking de `emit_outbox_event`. |
| `TestEmitirPeriodo` | 3 | `emitir_periodo_liquidado`, `emitir_periodo_pagado`, dedupe determinista. |
| `TestEmitirDian` | 2 | `emitir_dian_documento_emitido` con y sin CUNE. |
| `TestDedupeKeyYSerializacion` | 7 | `build_dedupe_key` determinista, `serialize_for_payload` (Decimal, date, None, dict). |

### Tests de integración (`test_f49_eventos_integracion.py`) — 20 tests

| Clase | Tests | Descripción |
|-------|-------|-------------|
| `TestEmpleadoCreadoIntegracion` | 6 | Persistencia, payload, tenant_id, dedupe, rollback. |
| `TestEmpleadoActualizadoIntegracion` | 3 | Sin cambios no persiste, con cambios persiste, payload. |
| `TestEmpleadoRetiradoReactivadoIntegracion` | 2 | `emitir_empleado_retirado` y `emitir_empleado_reactivado`. |
| `TestSalarioYCargoCambiadoIntegracion` | 2 | `emitir_empleado_salario_cambiado` y `emitir_empleado_cargo_cambiado`. |
| `TestMultiTenantIntegracion` | 1 | Dos empresas → 2 eventos, tenant_id distintos. |
| `TestPeriodoLiquidadoPagadoIntegracion` | 3 | Liquidado y pagado persisten, dedupe idempotente. |
| `TestDianDocumentoEmitidoIntegracion` | 3 | Con CUNE, sin CUNE, dedupe. |

---

## Patrones de diseño aplicados

### Import diferido de outbox
Cada emitter hace `from apps.comun.services.outbox import emit_outbox_event, build_dedupe_key` dentro de la función, no en el top-level. Esto:
- Evita imports circulares.
- Permite mockear con `@patch('apps.comun.services.outbox.emit_outbox_event')` en tests.

### Funciones de periodo/DIAN con keyword-only args
```python
def emitir_periodo_liquidado(*, empresa_id, periodo_id, anio, mes, tipo_periodo) -> None:
```
No dependen de un objeto ORM → reciben datos primitivos ya serializables → dominio limpio sin acoplamiento al modelo Django.

### Rollback garantizado por `on_commit`
Gracias al patrón `emit_outbox_event` → `transaction.on_commit(_persistir)`:
- Si la transacción hace rollback, el callback nunca se ejecuta.
- El `OutboxEvent` **nunca** se persiste si el negocio falla.
- Verificado en `test_rollback_no_persiste`.

---

## Pendientes post-F4.9

1. **Cableado de `emitir_empleado_retirado`** desde el use case/servicio de retiro (H-04).
2. **Refactor de emisión en views** → mover al use case correspondiente (H-03).
3. **Processor del outbox**: implementar un worker/management command que lea `OutboxEvent` y reenvíe a la cola (Redis Streams, Kafka, etc.) — actualmente el outbox solo persiste pero no envía.
