# core-platform

Servicio de plataforma: dueño del catálogo de tenants, vigencias fiscales, festivos colombianos, ubicaciones (DANE), responsables de sistema, firmantes y parámetros globales.

**Fase:** F2.1 — Plan: `docs/architecture/F2_CORE_PLATFORM_IAM.md`
**Estado:** 🚧 placeholder (estructura pendiente A2-A4)
**Stack:** Django 5.2 + DRF + PostgreSQL + Redis Streams (outbox)
**Multi-tenant:** row-level por `tenant_id = UUIDField()` hasta F8

## Bounded context

| Subcarpeta planeada | Modelos | Origen monolito |
|--------------------|---------|-----------------|
| `tenants/` | Empresa | `apps/comun/models/empresa.py` |
| `vigencias/` | Vigencia, EstadoVigencia | `apps/comun/models/vigencia_fiscal.py` |
| `ubicaciones/` | Departamento, Municipio | `apps/comun/models/ubicacion.py` |
| `catalogos/` | CatalogoEntidad | `apps/comun/models/entidad.py` |
| `configuracion/` | ResponsableSistema, FirmanteAutorizado, Parametros | `apps/configuracion/models.py` |
| `provisioning/` | helpers de provisioning | `apps/superadmin/` |

## API v1 (resumen)

Ver `shared/contracts/core-platform.openapi.yaml`.

## Eventos emitidos

- `core.tenant.provisioned.v1`
- `core.tenant.deprovisioned.v1`
- `core.tenant.actualizado.v1`
- `core.vigencia.creada.v1`
- `core.vigencia.abierta.v1`
- `core.vigencia.cerrada.v1`

## Próximos pasos (orden estricto)

1. A2 — `pyproject.toml` con uv
2. A3 — `docker-compose` con postgres + redis
3. B1 — Copiar modelos desde monolito
4. B2 — Renombrar `app_label`
5. Resto: ver §5 F2.1 del plan F2.
