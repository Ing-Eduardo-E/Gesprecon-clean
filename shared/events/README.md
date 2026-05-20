# shared/events

JSON Schemas de eventos del catálogo Gesprecon.

## Convención

- Un archivo por evento: `<bounded-context>.<aggregate>.<verb>.<version>.schema.json`
- Ejemplos:
  - `core.tenant.provisioned.v1.schema.json`
  - `budget.cdp.certificado.v1.schema.json`
  - `iam.usuario.creado.v1.schema.json`

## Sobre estándar (envelope)

Todo evento publicado lleva la siguiente estructura:

```json
{
  "event_id":       "uuid-v4",
  "event_type":     "<bounded-context>.<aggregate>.<verb>.<version>",
  "occurred_at":    "ISO-8601 con zona horaria",
  "tenant_id":      "uuid",
  "producer":       "<servicio-emisor>",
  "trace_id":       "OpenTelemetry trace id",
  "schema_version": "SemVer",
  "data": { ... payload específico ... }
}
```

El schema JSON de cada evento describe **sólo** la forma de `data`. El sobre se valida con `envelope.schema.json` (compartido).

## Catálogo (F2 emite ya)

| Evento | Emisor | Versión |
|--------|--------|---------|
| `core.tenant.provisioned` | core-platform | v1 |
| `core.tenant.deprovisioned` | core-platform | v1 |
| `core.tenant.actualizado` | core-platform | v1 |
| `core.vigencia.creada` | core-platform | v1 |
| `core.vigencia.abierta` | core-platform | v1 |
| `core.vigencia.cerrada` | core-platform | v1 |
| `iam.usuario.creado` | iam-service | v1 |
| `iam.usuario.actualizado` | iam-service | v1 |
| `iam.usuario.desactivado` | iam-service | v1 |
| `iam.password.cambiado` | iam-service | v1 |
| `iam.rol.modificado` | iam-service | v1 |

Resto del catálogo: §7.3 del plan maestro.

## Compatibilidad

- Nuevos campos opcionales en `data` → minor bump (`v1.0` → `v1.1`)
- Campos retirados o renombrados → major bump (`v1` → `v2`) + 90 días de gracia
- Consumers deben tolerar campos desconocidos (forward-compat)

## Validación

```powershell
# Lint
pnpm exec ajv compile -s shared/events/<archivo>.schema.json
```

Script CI: `scripts/event_lint.py`.
