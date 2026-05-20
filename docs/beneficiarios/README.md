# Módulo Beneficiarios — Documentación técnica

> Modernización F3.6.1 → F3.6.6 — Gesprecon (Django 5 + DRF + PostgreSQL).
> Esta documentación cubre arquitectura, validaciones, integraciones,
> eventos, importación/exportación Excel y sincronización con nómina.

---

## 1. Arquitectura general

El módulo sigue una **arquitectura hexagonal ligera** dentro de la
aplicación `apps.beneficiarios/`:

```
apps/beneficiarios/
├── domain/
│   ├── rules/                      # Reglas puras (sin BD, sin Django)
│   │   ├── validador_beneficiario.py
│   │   ├── validador_nit.py        # DV NIT colombiano
│   │   ├── validador_cuenta.py
│   │   ├── validador_email.py
│   │   └── integraciones.py        # F3.6.3 — qué tipos son válidos en cada módulo
│   └── services/                   # Orquestación de dominio
│       ├── normalizadores.py
│       ├── sync_nomina.py          # F3.6.3 D — Beneficiario ↔ Empleado
│       ├── eventos.py              # F3.6.5 — emisión al outbox
│       └── excel/                  # F3.6.4 — plantilla, importer, exporter
├── application/
│   └── use_cases/                  # Casos de uso (transacciones)
│       ├── crear_beneficiario.py
│       ├── validar_cambio_tipo.py  # F3.6.3 C
│       └── verificar_eliminacion.py
├── infrastructure/                 # ORM, repositorios
├── presentation/
│   └── api/                        # filters, pagination
├── serializers/
├── views/
├── tests/
└── models/
```

**Principios:**
- `domain/` no importa Django ORM (excepto referencias indirectas a
  modelos a través de cadenas o `apps.get_model`).
- `application/` orquesta validación + persistencia.
- `presentation/` y `views/` no contienen lógica de negocio.
- `infrastructure/` aísla detalles de Django.

---

## 2. Multi-tenant

Cada `Beneficiario` pertenece a una `Empresa` (FK).
- `empresa = FK(Empresa)` — discriminador físico.
- `beneficiario.tenant_id` — **property** que devuelve `empresa_id`.
  Usada por outbox, serializers y validaciones cross-app sin acoplarse
  al esquema multi-tenant subyacente.

El queryset del `BeneficiarioViewSet.get_queryset()` filtra siempre por
`empresa=user.empresa`, garantizando aislamiento.

---

## 3. Flujo de validaciones

### 3.1. Modelo (BD)
- `Beneficiario.full_clean()` ejecuta los validators del dominio:
  - `validar_beneficiario(snapshot)` → reglas globales.
  - `validar_dv_nit(numero)` → DV colombiano si tipo_identificacion=NIT.
  - `validar_numero_cuenta()`, `validar_email()`.
- Normalización vía `aplicar_normalizacion()` antes de `save()`.

### 3.2. Serializer
`BeneficiarioCreateUpdateSerializer.validate()`:
1. Normaliza nombres/apellidos en NATURAL (vacía si JURIDICA y viceversa).
2. Aplica reglas transversales por tipo (F3.6.3 B):
   - `validar_empleado_requiere_clase`
   - `validar_consorcio_requiere_razon_social`
3. Bloquea cambio de tipo si hay vínculo activo con nómina (lógica clásica).

### 3.3. ViewSet
`BeneficiarioViewSet` además aplica:
- `_bloqueo_cambio_tipo` (F3.6.3 C) — 400 si nuevo tipo no es válido
  para vínculos activos en otros módulos.
- `_snapshot_sincronizables` + `_sincronizar_post_update` (F3.6.3 D) —
  replica datos bancarios al Empleado de nómina vinculado.
- `_emitir_actualizado_si_cambios` (F3.6.5) — emite evento solo si hay
  cambios reales en `CAMPOS_OBSERVABLES`.

### 3.4. Eliminación protegida
`destroy()` invoca `verificar_relaciones(beneficiario)` que inspecciona
`_meta.related_objects` dinámicamente. Si cualquier accessor inverso
tiene datos vivos → 400 con `{error, detalle, relaciones}`.

---

## 4. Integraciones cross-módulo

`domain/rules/integraciones.py` centraliza qué tipos de beneficiario son
válidos en cada módulo. Importar las constantes evita strings hardcoded.

| Constante | Tipos válidos |
|-----------|---------------|
| `TIPOS_NOMINA` | EMPLEADO, PENSIONADO, APRENDIZ, ENTIDAD_SEGURIDAD_SOCIAL, ENTIDAD_FINANCIERA |
| `TIPOS_CONTRATISTA` | CONTRATISTA, CONSORCIO_UNION_TEMPORAL, ESAL, INTERVENTOR, PERSONA_NATURAL_INDEPENDIENTE, PROVEEDOR, ENTIDAD_PUBLICA |
| `TIPOS_SUPERVISOR` | EMPLEADO |
| `TIPOS_RESPONSABLE_PRESUPUESTAL` | EMPLEADO |
| `TIPOS_TERCERO_CONTABLE` | todos los anteriores excepto BENEFICIARIO_TRANSFERENCIA y OTRO |

### 4.1. Sincronización con Nómina

`domain/services/sync_nomina.py` replica al `apps.nomina.Empleado`
vinculado únicamente los campos materiales:
- `tipo_cuenta`
- `numero_cuenta`

Campos personales (nombres, apellidos, identificación) viven como
`@property` en Empleado — se leen desde Beneficiario y se ignoran.

Campos contractuales (cargo, salario_base, tipo_contrato, fecha_ingreso,
EPS, ARL, fondo_pension/cesantias, caja_compensacion, centro_costo)
**NUNCA** se tocan.

`banco` queda excluido porque Beneficiario apunta a `CatalogoEntidad` y
Empleado a `nomina.Banco` (catálogos distintos).

---

## 5. Eventos emitidos (F3.6.5)

| Topic | Trigger | Idempotencia |
|-------|---------|--------------|
| `beneficiarios.creado.v1` | POST /beneficiarios/ | dedupe por (tenant, beneficiario_id) |
| `beneficiarios.actualizado.v1` | PATCH/PUT con cambios reales | dedupe por (tenant, id, campos_cambiados, timestamp) |
| `beneficiarios.eliminado.v1` | DELETE exitoso | dedupe por (tenant, id) |
| `beneficiarios.activado.v1` | action `activar` con transición real | dedupe por (tenant, id, timestamp) |
| `beneficiarios.inactivado.v1` | action `inactivar` con transición real | dedupe por (tenant, id, timestamp) |
| `beneficiarios.importacion_masiva.v1` | action `importar_excel` | dedupe por (tenant, timestamp, creados, errores) |

**Payload base:**

```json
{
  "beneficiario_id": 42,
  "tenant_id": 7,
  "timestamp": "2026-05-18T10:30:00-05:00",
  "cambios": {
    "telefono": ["3001234567", "3019998877"]
  }
}
```

Para `creado` y `eliminado` se incluye `snapshot` con los campos
observables del beneficiario.

---

## 6. Outbox centralizado (apps.comun)

Tabla `comun_outbox_event` con columnas:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| topic | CharField(200) | Ej. `beneficiarios.creado.v1` |
| dedupe_key | CharField(300) UNIQUE | Idempotencia |
| payload | JSONField | Datos del evento |
| tenant_id | Integer (nullable) | Empresa.pk o null para eventos globales |
| created_at | datetime | Inserción |
| available_at | datetime | Cuándo puede procesarse (reintentos) |
| processed_at | datetime nullable | Marcado por el consumer |
| attempts | int | Counter de reintentos |

**Garantías:**
- La inserción ocurre dentro de `transaction.on_commit`. Si el negocio
  hace rollback → no se persiste el evento.
- `dedupe_key` `UNIQUE` → reintentos idempotentes (IntegrityError
  silenciado).
- `serialize_for_payload()` convierte `Decimal`/`date`/`datetime` a
  primitivos JSON-safe.

**API pública** (`apps.comun.services.outbox`):

```python
from apps.comun.services.outbox import (
    emit_outbox_event,
    build_dedupe_key,
    serialize_for_payload,
)

emit_outbox_event(
    topic="mi_modulo.evento.v1",
    payload={"x": 1},
    tenant_id=empresa.pk,
    dedupe_key=build_dedupe_key("mi_modulo.evento.v1", empresa.pk, obj.pk),
)
```

---

## 7. Importación / Exportación Excel (F3.6.4)

Ver [`EXCEL.md`](./EXCEL.md) para detalles.

Resumen:
- Plantilla profesional con 3 hojas y DataValidations.
- Importador transaccional (`strict_atomic` por default).
- Exportador reimportable (mismos encabezados).
- Reporte detallado por fila.

---

## 8. Convenciones y reglas obligatorias

1. **Multi-tenant siempre:** todo queryset filtra por `empresa`.
2. **`empresa_id` no se expone como tenant_id en la BD**, pero sí como
   property para outbox / eventos.
3. **No emitir eventos fuera de `on_commit`.**
4. **No duplicar lógica Excel** en views; usar `domain/services/excel/`.
5. **No tocar campos contractuales** desde Beneficiarios al sincronizar
   con Nómina.
6. **No modificar modelos de otros módulos** desde Beneficiarios.
7. **No introducir migraciones por módulo** para el outbox — usar el de
   `apps.comun`.

---

## 9. Métricas de cobertura

| Fase | Tests | Acumulado |
|------|------:|----------:|
| F3.6.1 | 33 | 33 |
| F3.6.2 | 20 | 53 |
| F3.6.3 A | 37 | 90 |
| F3.6.3 B | 6 | 96 |
| F3.6.3 C | 10 | 106 |
| F3.6.3 D | 13 | 119 (~112 ejecutables) |
| F3.6.4 | 16 | 128 |
| F3.6.5 | 18 | 146 |

> `test_fecha_nacimiento.py` queda excluido (7 fallos preexistentes a
> F3.6.3 — sin relación con los bloques actuales).

---

## 10. Documentos relacionados

- [`API.md`](./API.md) — endpoints REST con ejemplos.
- [`EXCEL.md`](./EXCEL.md) — plantilla y reglas de importación.
- [`USUARIO.md`](./USUARIO.md) — guía para usuarios finales.
- [`SPEC.md`](./SPEC.md) — requerimientos para el frontend externo.
