# contabilidad-service

Microservicio de Contabilidad colombiana — Régimen de Contabilidad Pública (RCP),
NICSP/CGN, libros oficiales, estados financieros y reportes regulatorios.

- Plan de cuentas (CCPET / CGN catálogo público).
- Comprobantes contables, partidas dobles, libros (diario, mayor, balance).
- Cierres mensual / anual, ajustes, depreciaciones (NICSP 13).
- Estados financieros: ESF, ERyG, ECP, EFE, notas.
- Reportes regulatorios: **XBRL R414**, **SUI**, **CHIP** (ICPC, BDME, ECIC), **SIA**.
- Consume: `iam.tenant.updated.v1`, `core.user.*`, `presupuesto.op.*`,
  `presupuesto.pp.*`, `procurement.contrato.*`, `nomina.periodo.*`,
  `comercial.factura.*` (a habilitar progresivamente en F3.5.b → F3.5.k).
- Emite: `contabilidad.comprobante.*`, `contabilidad.cierre.*`,
  `contabilidad.reporte.*` (outbox + Redis Streams).

## Desarrollo

```bash
cd services/contabilidad-service
uv run --package contabilidad-service python manage.py migrate
uv run --package contabilidad-service python manage.py runserver
```

Probes:
- `GET /healthz/` → 200
- `GET /readyz/` → 200/503 con `{postgres, redis}`
- `GET /api/contabilidad/docs/` → Swagger UI

## Eventos emitidos (F3.5.k)

El servicio publica todos los eventos de dominio mediante el patrón **Outbox**
(`cont_outbox.models.Outbox` → worker `process_outbox` → Redis Streams). Cada
fila del outbox tiene la forma:

```jsonc
{
  "id": "uuid",
  "event_type": "contabilidad.comprobante.creado.v1",
  "payload": {
    "tenant_id": "uuid-str",
    "timestamp": "2026-04-29T12:34:56Z",
    "resource_id": "uuid-str",
    "...": "..."
  },
  "dedupe_key": "<event_type>:<tenant_id>:<resource_id>:<...>",
  "created_at": "...",
  "processed_at": null
}
```

El campo `tenant_id` vive **dentro del JSON `payload`** (no como columna). Para
consultar eventos por tenant en queries ORM:

```python
Outbox.objects.filter(
    event_type=EVENT_X,
    payload__tenant_id=str(tenant_id),
)
```

La emisión usa el helper `cont_core.event_emitter.emit(...)`, que se ejecuta
dentro de `transaction.atomic()` y agrega `tenant_id`, `timestamp` y
`resource_id` al payload. Toda emisión es **idempotente** vía `dedupe_key`
(UniqueConstraint parcial).

### Catálogo de eventos

| event_type | Origen | Payload clave | dedupe_key |
|---|---|---|---|
| `contabilidad.comprobante.creado.v1` | `ComprobanteContableViewSet.create` | `comprobante_id, numero, estado, vigencia, mes, total_debito, total_credito` | `<evt>:<tid>:<comprobante_id>` |
| `contabilidad.comprobante.contabilizado.v1` | `ComprobanteContableViewSet.contabilizar` | idem + `fecha_contabilizacion` | `<evt>:<tid>:<comprobante_id>` |
| `contabilidad.comprobante.anulado.v1` | `ComprobanteContableViewSet.anular` | `comprobante_id, motivo` | `<evt>:<tid>:<comprobante_id>` |
| `contabilidad.libro.actualizado.v1` | `cont_core.libros_service` (al contabilizar/anular) | `comprobante_id, vigencia, mes, tipo (NORMAL\|REVERSO)` | `<evt>:<tid>:<comprobante_id>:<tipo>` |
| `contabilidad.estado_financiero.generado.v1` | `eeff_views` (balance/ECPN/EFE) | `tipo (BALANCE\|ECPN\|EFE), vigencia, mes?, hash_sha256` | `<evt>:<tid>:<tipo>:<vigencia>:<mes>:<hash>` |
| `contabilidad.activo.depreciado.v1` | `activos_service.depreciar_periodo` | `activo_id, activo_codigo, vigencia, mes, valor_depreciacion, valor_acumulado, comprobante_id` | `<evt>:<tid>:<activo_id>:<vig>:<mes>` |
| `contabilidad.nomina.egreso_creado.v1` | `nomina_service.contabilizar_periodo` (consumer) | `periodo_nomina_id, fecha_pago, vigencia, mes, total_devengado, total_deducciones, total_aportes_patronales, total_pagar, comprobante_contable_id` | `<evt>:<tid>:<periodo_nomina_id>` |
| `contabilidad.nomina.pila_creada.v1` | `nomina_service.contabilizar_pila` (consumer) | `periodo_nomina_id, fecha_pago, vigencia, mes, total_ibc, total_aportes, comprobante_contable_id` | `<evt>:<tid>:<periodo_nomina_id>` |
| `contabilidad.presupuesto.op_contabilizada.v1` | `presupuesto_service.procesar_op_causada` (consumer) | `comprobante_id, origen_referencia=OP, origen_id, monto, fecha, vigencia, mes` | `<evt>:<tid>:<origen_id>` |
| `contabilidad.presupuesto.pp_contabilizada.v1` | `presupuesto_service.procesar_pp_pagada` (consumer) | idem (origen=PP) | `<evt>:<tid>:<origen_id>` |
| `contabilidad.presupuesto.ingreso_reconocido.v1` | `presupuesto_service.procesar_ingreso_reconocido` (consumer) | idem (origen=INGRESO) | `<evt>:<tid>:<origen_id>` |
| `contabilidad.presupuesto.ingreso_recaudado.v1` | `presupuesto_service.procesar_ingreso_recaudado` (consumer) | idem (origen=INGRESO) | `<evt>:<tid>:<origen_id>` |
| `contabilidad.chip.bdme.generado.v1` | `ReporteGeneradoViewSet.generar` (tipo BDME) | `tipo_reporte, vigencia, mes, hash_contenido, estado` | `<evt>:<tid>:<reporte_id>:<hash>` |
| `contabilidad.chip.ecic.generado.v1` | `ReporteGeneradoViewSet.generar` (tipo ECIC) | idem | idem |
| `contabilidad.chip.cambios.generado.v1` | `ReporteGeneradoViewSet.generar` (tipo CAMBIOS) | idem | idem |
| `contabilidad.sia.f01.generado.v1` | `SIAF01View.get` | `vigencia, mes, hash_sha256` | `<evt>:<tid>:<vig>:<mes>:<hash>` |
| `contabilidad.sia.f03.generado.v1` | `SIAF03View.get` | idem | idem |
| `contabilidad.sia.f06a.generado.v1` | `SIAF06AView.get` | idem | idem |
| `contabilidad.sui.fc01.generado.v1` | `SUIFC01View.get` | `vigencia, mes, hash_sha256` | `<evt>:<tid>:<vig>:<mes>:<hash>` |
| `contabilidad.sui.fc03.generado.v1` | `SUIFC03View.get` | idem | idem |
| `contabilidad.sui.fc04.generado.v1` | `SUIFC04View.get` | idem | idem |
| `contabilidad.sui.fc09.generado.v1` | `SUIFC09View.get` | idem | idem |
| `contabilidad.sui.fc15.generado.v1` | `SUIFC15View.get` | idem | idem |
| `contabilidad.xbrl.r414.generado.v1` | `XBRLGenerarAPIView.post` | `vigencia, trimestre, hash_sha256, estado` | `<evt>:<tid>:<vig>:<trim>:<hash>` |
| `contabilidad.ife.generado.v1` | `IFEGenerarAPIView.post` | `vigencia, trimestre, hash_sha256, estado` | `<evt>:<tid>:<vig>:<trim>:<hash>` |
| `contabilidad.cierre_anual.ejecutado.v1` | `CierreAnualAPIView.post` | `comprobante_id, numero, vigencia, estado` | `<evt>:<tid>:<vigencia>` |
| `contabilidad.apertura.ejecutada.v1` | `AperturaAPIView.post` | `comprobante_id, numero, vigencia_siguiente, estado` | `<evt>:<tid>:<vigencia_siguiente>` |

### Flujo

```
ViewSet / Service
   │  emit(event_type, tenant_id, resource_id, payload, dedupe_key)
   ▼
cont_outbox.Outbox  ◀─ UniqueConstraint(dedupe_key) ⇒ idempotencia
   │
   ▼
worker `process_outbox`  ──▶  Redis Streams  ──▶  consumidores aguas abajo
```

### Tests

La suite `tests/test_eventos_*.py` (36 tests) valida para cada familia de
eventos:

1. Que el evento se inserta en el outbox con el `event_type` y `payload`
   esperados al ejecutar la acción de dominio.
2. Que ejecutar la misma acción dos veces **no duplica** el evento (dedupe).

Ejecutar:

```bash
cd services/contabilidad-service
..\..\.venv\Scripts\python.exe -m pytest -q tests/test_eventos_*.py
```
