# FASE F2.1 — `core-platform` MVP (Django + DRF + django-tenants)

> **Plan padre:** `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md` (v1.0.0)
> **Plan F2:** `docs/architecture/F2_CORE_PLATFORM_IAM.md`
> **Sub-fase:** F2.1 de F2 (Bootstrap F2.0 ya cerrado en commit `b5e6cfd3`)
> **Estado:** 🚧 planificado — esperando confirmación para B1
> **Duración estimada:** 7-10 días (incluye adelanto parcial de F8 a F2.1)
> **Branch destino:** `arquitectura/f2.1-core-platform` (a crear desde `nomina` HEAD)

---

## 0. Decisión arquitectónica registrada

**Decisión:** adelantar F8 (schema-per-tenant) a F2.1 usando `django-tenants`.

- Plan original Master §5.1: row-level por `tenant_id` UUID hasta F8.
- Cambio: usar `django-tenants` desde día 1 en core-platform.
- Impacto: F2.1 toma ~3 días extra; F8 desaparece (queda como milestone alcanzado).
- Razón: evitar doble migración; multi-tenant real desde el primer servicio extraído.

ADR a crear: `docs/adr/0002-django-tenants-desde-f2.1.md`. Reemplaza decisión `0001-elegir-schema-per-tenant.md` (que sigue válida, solo cambia el timing).

---

## 1. Estructura final del servicio (árbol objetivo)

```
services/core-platform/
├── README.md
├── Dockerfile
├── pyproject.toml
├── manage.py                          ← B1
├── conftest.py                        ← B8
├── pytest.ini
├── .env.example                       ← B9
├── bootstrap_stub.py                  (se elimina al final de B9)
├── core_platform/                     ← project Django (settings + urls + asgi/wsgi)
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py                    ← B1
│   │   ├── dev.py
│   │   ├── test.py
│   │   └── prod.py
│   ├── urls.py                        ← B4
│   ├── asgi.py                        ← B9
│   ├── wsgi.py                        ← B9
│   ├── celery_or_arq.py               ← B6 (worker outbox dispatcher)
│   └── routers.py                     ← B5 (database/tenant routing)
├── common/                            ← código común al servicio (no confundir con gesprecon_commons)
│   ├── __init__.py
│   ├── apps.py                        ← app_label='common', SHARED
│   ├── auth/
│   │   ├── jwt_validator.py           ← B5
│   │   ├── jwks_cache.py              ← B5
│   │   └── permissions.py             ← B5
│   ├── middleware/
│   │   ├── tenant_resolver.py         ← B5
│   │   └── request_id.py
│   ├── outbox/
│   │   ├── models.py                  ← B6 (OutboxEvent concreto)
│   │   ├── dispatcher.py              ← B6 (Redis Streams)
│   │   └── admin.py
│   ├── id_map/
│   │   ├── models.py                  ← B3 (MigrationIdMap)
│   │   └── services.py
│   ├── exceptions.py
│   └── pagination.py
├── tenants/                           ← Empresa
│   ├── apps.py                        ← app_label='tenants', SHARED
│   ├── models.py                      ← B1-B3
│   ├── serializers.py                 ← B4
│   ├── views.py                       ← B4
│   ├── urls.py
│   ├── events.py                      ← B7
│   ├── signals.py                     ← B7
│   ├── admin.py
│   └── tests/
├── vigencias/                         ← VigenciaFiscal, EstadoVigencia
│   ├── apps.py                        ← app_label='vigencias', TENANT
│   ├── models.py                      ← B1-B3
│   ├── serializers.py                 ← B4
│   ├── views.py                       ← B4
│   ├── urls.py
│   ├── events.py                      ← B7
│   ├── services.py                    ← lógica cerrar/abrir
│   └── tests/
├── ubicaciones/                       ← Departamento, Municipio (DANE)
│   ├── apps.py                        ← app_label='ubicaciones', SHARED (catálogo público)
│   ├── models.py                      ← B1-B3
│   ├── serializers.py                 ← B4
│   ├── views.py                       ← B4
│   ├── urls.py
│   └── tests/
├── catalogos/                         ← CatalogoEntidad y futuros catálogos shared
│   ├── apps.py                        ← app_label='catalogos', SHARED
│   ├── models.py                      ← B1-B3
│   ├── serializers.py                 ← B4
│   ├── views.py                       ← B4
│   └── tests/
└── configuracion/                     ← ResponsableSistema, FirmanteAutorizado, Parametros, FestivoEmpresa
    ├── apps.py                        ← app_label='configuracion', TENANT
    ├── models.py                      ← B1-B3
    ├── serializers.py                 ← B4
    ├── views.py                       ← B4
    ├── urls.py
    ├── services.py                    ← festivo_empresa_lookup
    └── tests/
```

**Distribución SHARED vs TENANT (django-tenants):**

| App | Tipo | Razón |
|-----|------|-------|
| `common` | SHARED | Outbox, id_map, JWT validator no son tenant-data |
| `tenants` | SHARED | `Empresa` define los tenants — debe vivir en `public` |
| `ubicaciones` | SHARED | Catálogo DANE público (no tenant-data) |
| `catalogos` | SHARED | Idem catálogos genéricos |
| `vigencias` | TENANT | Cada empresa tiene sus vigencias propias |
| `configuracion` | TENANT | ResponsableSistema, Firmantes, Festivos por empresa |

---

## 2. B1 — Copiar modelos desde el monolito

**Objetivo:** modelos Django operativos en `services/core-platform/` con `app_label` correctos, sin importar nada de `apps.*` del monolito.

### B1.1. Crear branch + Django project skeleton

```powershell
git checkout -b arquitectura/f2.1-core-platform

# Generar manage.py + project usando uv run django-admin
cd services/core-platform
uv run django-admin startproject core_platform .
# Reorganizar: mover settings.py → settings/base.py
```

### B1.2. Modelos a copiar

Fuente → destino (renombrando `app_label` en `Meta`):

| Fuente monolito | Destino | Notas |
|-----------------|---------|-------|
| `backend/apps/comun/models/empresa.py` | `services/core-platform/tenants/models.py` | + nuevos campos: `schema_name`, `subdomain`, estado UUID |
| `backend/apps/comun/models/vigencia_fiscal.py` | `services/core-platform/vigencias/models.py` | `EstadoVigencia` mantiene enum |
| `backend/apps/comun/models/ubicacion.py` | `services/core-platform/ubicaciones/models.py` | `Departamento`, `Municipio` |
| `backend/apps/comun/models/entidad.py` | `services/core-platform/catalogos/models.py` | `CatalogoEntidad` |
| `backend/apps/configuracion/models.py` | `services/core-platform/configuracion/models.py` | `ResponsableSistema`, `FirmanteAutorizado`, `Parametros`, `FestivoEmpresa` |
| `backend/apps/comun/models/tenant.py` | NO se copia — django-tenants lo reemplaza |

### B1.3. Reemplazo de FKs cross-app

Toda FK a `'autenticacion.Usuario'` (created_by, updated_by) se reemplaza por:
```python
created_by_id = models.UUIDField(null=True, blank=True)
updated_by_id = models.UUIDField(null=True, blank=True)
```

El nombre real del usuario se obtiene vía cliente SDK a `iam-service` (cache). En F2.1 sólo guardamos el UUID.

### B1.4. Adopción de `django-tenants`

- Agregar `django-tenants>=3.7` a `pyproject.toml`.
- `tenants.models.Empresa` hereda de `django_tenants.models.TenantMixin`:
  ```python
  from django_tenants.models import TenantMixin, DomainMixin

  class Empresa(TenantMixin):
      ...
      # auto_create_schema = True (default) — al guardar empresa crea schema
      auto_create_schema = True
      auto_drop_schema = False  # no borrar schema en desarrollo accidentalmente

  class EmpresaDomain(DomainMixin):
      pass
  ```
- Configurar `DATABASES['default']['ENGINE'] = 'django_tenants.postgresql_backend'`.
- `DATABASE_ROUTERS = ('django_tenants.routers.TenantSyncRouter',)`.

### B1.5. Validación B1

- [ ] `uv run python manage.py check` sin errores
- [ ] `uv run python manage.py makemigrations --dry-run` muestra los modelos esperados
- [ ] No hay imports `from apps.*` en código nuevo

---

## 3. B2 — Renombrar `app_label`

**Esperar confirmación del usuario antes de proceder a este paso.**

Configurar `app_label` explícito en cada `apps.py`:

```python
# tenants/apps.py
class TenantsConfig(AppConfig):
    name = 'tenants'
    label = 'tenants'
    verbose_name = 'Tenants (Empresas)'
```

Idem para `vigencias`, `ubicaciones`, `catalogos`, `configuracion`, `common`.

Configurar en `settings/base.py`:

```python
SHARED_APPS = (
    'django_tenants',
    'tenants',
    'django.contrib.contenttypes',
    'django.contrib.auth',
    'rest_framework',
    'drf_spectacular',
    'common',
    'ubicaciones',
    'catalogos',
)

TENANT_APPS = (
    'django.contrib.contenttypes',
    'vigencias',
    'configuracion',
)

INSTALLED_APPS = list(SHARED_APPS) + [a for a in TENANT_APPS if a not in SHARED_APPS]

TENANT_MODEL = "tenants.Empresa"
TENANT_DOMAIN_MODEL = "tenants.EmpresaDomain"
```

### Validación B2
- [ ] `python manage.py migrate_schemas --shared` ejecuta sin errores en una BD vacía
- [ ] `python manage.py shell` permite importar todos los modelos
- [ ] `Empresa._meta.app_label == 'tenants'`

---

## 4. B3 — `BigAutoField` → `UUIDField` + `migration_id_map`

### B3.1. Nuevos defaults

Por modelo: PK = `UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`.
Eliminar `id = models.BigAutoField(...)` heredado.

### B3.2. Modelo `MigrationIdMap`

```python
# common/id_map/models.py
import uuid
from django.db import models

class MigrationIdMap(models.Model):
    """Mapeo histórico BigInt(monolito) → UUID(servicio) para resolver FKs durante migración."""
    entity = models.CharField(max_length=64)   # 'Empresa', 'Vigencia', 'Departamento', etc.
    legacy_id = models.BigIntegerField()
    new_id = models.UUIDField(default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = 'common'
        unique_together = [('entity', 'legacy_id')]
        indexes = [
            models.Index(fields=['entity', 'legacy_id']),
            models.Index(fields=['entity', 'new_id']),
        ]
```

### B3.3. Helper de traducción

```python
# common/id_map/services.py
from typing import Optional
import uuid

def legacy_to_uuid(entity: str, legacy_id: int) -> Optional[uuid.UUID]: ...
def uuid_to_legacy(entity: str, new_id: uuid.UUID) -> Optional[int]: ...
def register(entity: str, legacy_id: int, new_id: uuid.UUID) -> None: ...
```

### B3.4. Validación B3
- [ ] Todas las PKs son UUID (`Empresa._meta.pk.__class__.__name__ == 'UUIDField'`)
- [ ] `MigrationIdMap` tiene índices únicos por (entity, legacy_id)
- [ ] Test: `register + legacy_to_uuid` retornan el mismo UUID

---

## 5. B4 — Serializers + ViewSets DRF

Implementar endpoints declarados en `shared/contracts/core-platform.openapi.yaml` (14 paths).

### B4.1. ViewSets por app

| App | ViewSets | Path |
|-----|----------|------|
| `tenants` | `EmpresaViewSet` | `/v1/empresas` |
| `vigencias` | `VigenciaViewSet` | `/v1/empresas/{id}/vigencias`, `/v1/vigencias/{id}:cerrar`, `:abrir` |
| `configuracion` | `FestivoView`, `ResponsableSistemaViewSet`, `FirmanteAutorizadoViewSet` | `/v1/festivos`, `/v1/festivos:es-habil`, `/v1/configuracion/*` |
| `ubicaciones` | `DepartamentoViewSet`, `MunicipioViewSet` | `/v1/ubicaciones/*` |

### B4.2. Paginación + filtros

- `common.pagination.FlexiblePageNumberPagination` (basada en la del monolito).
- `django-filter` para queryparams comunes.
- Búsqueda por queryparam `q` (Django search) cuando aplique.

### B4.3. `drf-spectacular` config

```python
SPECTACULAR_SETTINGS = {
    'TITLE': 'core-platform API',
    'VERSION': '0.1.0',
    'SERVE_INCLUDE_SCHEMA': False,
}
```

Comparar schema generado contra `shared/contracts/core-platform.openapi.yaml` con script:
```python
# scripts/diff_openapi_core.py
```

### B4.4. Validación B4
- [ ] Cada path del OpenAPI tiene su ViewSet/handler
- [ ] Schemas generados por drf-spectacular son ⊆ del schema declarado en `shared/contracts/`
- [ ] Tests E2E: GET/POST básicos retornan 200/201 con shape esperado

---

## 6. B5 — Validador JWT (consume JWKS de iam-service)

### B5.1. JWKS cache

```python
# common/auth/jwks_cache.py
import time
from typing import Dict, Any
import httpx
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from jwt.algorithms import RSAAlgorithm

class JWKSCache:
    def __init__(self, jwks_url: str, ttl_seconds: int = 300): ...
    def get_key(self, kid: str) -> RSAPublicKey: ...
    def refresh(self) -> None: ...
```

- TTL 5 min default.
- En error de fetch, sirve cache anterior + log warning.
- `requests/httpx`: usar `httpx` (compatible async).

### B5.2. JWT validator

```python
# common/auth/jwt_validator.py
import jwt
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.conf import settings

class RemoteJWTAuthentication(BaseAuthentication):
    """Valida JWT firmado por iam-service. Bearer Authorization o cookie 'access_token'."""

    def authenticate(self, request):
        token = self._extract_token(request)
        if not token:
            return None
        try:
            unverified = jwt.get_unverified_header(token)
            key = settings.JWKS_CACHE.get_key(unverified['kid'])
            payload = jwt.decode(
                token, key,
                algorithms=['RS256'],
                audience=settings.JWT_AUDIENCE,
                issuer=settings.JWT_ISSUER,
            )
        except jwt.PyJWTError as exc:
            raise AuthenticationFailed(str(exc)) from exc

        return (RemoteUser(payload), payload)
```

`RemoteUser`: clase ligera con `id`, `tenant_id`, `scopes` (no es Django User, es lazy stub).

### B5.3. Permisos por scope

```python
# common/auth/permissions.py
class HasScope(BasePermission):
    required_scope: str = ''
    def has_permission(self, request, view):
        return self.required_scope in getattr(request.user, 'scopes', [])
```

### B5.4. Middleware tenant resolver

```python
# common/middleware/tenant_resolver.py
class TenantFromJWTMiddleware:
    """Compatibiliza django-tenants con header X-Tenant-ID + JWT claim.

    1. Si subdomain en hostname → django-tenants lo resuelve automático.
    2. Si Authorization Bearer → tenant_id del JWT debe coincidir con el del header X-Tenant-ID.
    3. Si discrepancia → 403.
    """
```

### B5.5. Validación B5
- [ ] Test: JWT firmado con clave privada de prueba pasa validación
- [ ] Test: JWT con `kid` inexistente → 401
- [ ] Test: JWT expirado → 401
- [ ] Test: tenant_id del JWT discrepa con header → 403
- [ ] Test: JWKS cache se refresca tras TTL

---

## 7. B6 — Outbox + Redis Streams dispatcher

### B6.1. Modelo concreto

```python
# common/outbox/models.py
import uuid
from django.db import models
from gesprecon_commons.outbox import OUTBOX_PENDING, OUTBOX_STATUSES

class CoreOutboxEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(max_length=128)
    tenant_id = models.UUIDField(null=True, blank=True)   # null para core.* (cross-tenant)
    payload = models.JSONField()
    occurred_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=[(s, s) for s in OUTBOX_STATUSES],
        default=OUTBOX_PENDING,
    )
    published_at = models.DateTimeField(null=True, blank=True)
    retry_count = models.IntegerField(default=0)
    last_error = models.TextField(blank=True, default='')

    class Meta:
        app_label = 'common'
        db_table = 'common_outbox_event'
        indexes = [models.Index(fields=['status', 'occurred_at'])]
```

### B6.2. Dispatcher

```python
# common/outbox/dispatcher.py
import json
import redis
from django.conf import settings
from django.utils import timezone
from .models import CoreOutboxEvent
from gesprecon_commons.outbox import OUTBOX_PENDING, OUTBOX_PUBLISHED, OUTBOX_FAILED

class OutboxDispatcher:
    """Lee batch de eventos PENDING + publica en Redis Streams + marca PUBLISHED.

    Stream: `events.{event_type}` (un stream por tipo).
    Trim: MAXLEN ~10000 por stream (ajustable en settings).
    """

    def __init__(self, redis_client: redis.Redis, batch_size: int = 100):
        self.redis = redis_client
        self.batch_size = batch_size

    def dispatch_once(self) -> int:
        with transaction.atomic():
            events = (
                CoreOutboxEvent.objects
                .select_for_update(skip_locked=True)
                .filter(status=OUTBOX_PENDING)
                .order_by('occurred_at')[:self.batch_size]
            )
            published = 0
            for ev in events:
                try:
                    self.redis.xadd(
                        f'events.{ev.event_type}',
                        {'payload': json.dumps(ev.payload)},
                        maxlen=settings.OUTBOX_STREAM_MAXLEN,
                        approximate=True,
                    )
                    ev.status = OUTBOX_PUBLISHED
                    ev.published_at = timezone.now()
                except Exception as exc:
                    ev.status = OUTBOX_FAILED
                    ev.retry_count += 1
                    ev.last_error = str(exc)[:1000]
                ev.save(update_fields=['status', 'published_at', 'retry_count', 'last_error'])
                published += 1
            return published
```

### B6.3. Worker

Comando management custom:
```python
# common/management/commands/run_outbox_dispatcher.py
```

Loop con `sleep(1s)`, backoff exponencial en error. Heartbeat a Redis (`outbox:dispatcher:heartbeat`).

Alternativa async con `arq` (deferred — sólo si latencia importa).

### B6.4. Validación B6
- [ ] Test integración: crear OutboxEvent + dispatch_once + leer del Stream
- [ ] Test: error en redis → status FAILED + retry_count++
- [ ] Test: tx rollback no publica eventos (transactional outbox)
- [ ] Test: `select_for_update skip_locked` permite N workers en paralelo

---

## 8. B7 — Emisores de eventos

### B7.1. Eventos a emitir

| Evento | App | Disparo |
|--------|-----|---------|
| `core.tenant.provisioned.v1` | tenants | Post-save Empresa con estado=ACTIVE primera vez |
| `core.tenant.deprovisioned.v1` | tenants | Soft-delete Empresa |
| `core.tenant.actualizado.v1` | tenants | Update Empresa con cambios materiales |
| `core.vigencia.creada.v1` | vigencias | Post-save Vigencia |
| `core.vigencia.abierta.v1` | vigencias | Cambio estado → ABIERTA |
| `core.vigencia.cerrada.v1` | vigencias | Cambio estado → CERRADA |

### B7.2. Patrón emisor

```python
# tenants/events.py
from django.db import transaction
from gesprecon_commons.outbox import build_event
from common.outbox.models import CoreOutboxEvent

def emit_tenant_provisioned(empresa) -> None:
    envelope = build_event(
        event_type='core.tenant.provisioned.v1',
        tenant_id=empresa.id,
        producer='core-platform',
        data={
            'empresa_id': str(empresa.id),
            'subdomain': empresa.subdomain,
            'schema_name': empresa.schema_name,
            'codigo_dane_municipio': empresa.codigo_dane_municipio,
        },
    )
    # Debe llamarse DENTRO de transaction.atomic() de la creación de Empresa
    CoreOutboxEvent.objects.create(
        id=envelope.event_id,
        event_type=envelope.event_type,
        tenant_id=envelope.tenant_id,
        payload=envelope.to_broker_dict(),
    )
```

### B7.3. Wiring con signals (alternativa: explícito en service)

Preferir **emisión explícita en use-case/service** (no signals). Más fácil de testear y razonar.

### B7.4. JSON Schemas

Crear en `shared/events/`:
- `core.tenant.provisioned.v1.schema.json`
- `core.tenant.deprovisioned.v1.schema.json`
- `core.tenant.actualizado.v1.schema.json`
- `core.vigencia.creada.v1.schema.json`
- `core.vigencia.abierta.v1.schema.json`
- `core.vigencia.cerrada.v1.schema.json`

### B7.5. Validación B7
- [ ] Test: provisioning Empresa → 1 evento `core.tenant.provisioned.v1` en outbox
- [ ] Test: cerrar Vigencia → 1 evento `core.vigencia.cerrada.v1`
- [ ] Test: rollback de tx → 0 eventos
- [ ] Test: payload pasa JSON Schema validation

---

## 9. B8 — Tests

### B8.1. Tipos

| Tipo | Path | Herramienta | Cobertura mínima |
|------|------|-------------|------------------|
| Unit | `<app>/tests/test_<unidad>.py` | pytest | 80% domain/services |
| Integration | `<app>/tests/test_integration_*.py` | pytest + postgres real | 70% views |
| Multi-tenant isolation | `tenants/tests/test_isolation.py` | django-tenants test mixin | 100% |
| Contract (Pact placeholder) | `tests/contract/test_pact_*.py` | `pact-python` (placeholder) | — |

### B8.2. Conftest

```python
# conftest.py
import pytest
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

@pytest.fixture
def tenant_demo(db):
    from tenants.models import Empresa, EmpresaDomain
    empresa = Empresa.objects.create(
        razon_social='Demo',
        nit='900000001',
        digito_verificacion='1',
        codigo_dane_municipio='11001',
        schema_name='demo',
        subdomain='demo',
    )
    EmpresaDomain.objects.create(domain='demo.test.localhost', tenant=empresa, is_primary=True)
    return empresa

@pytest.fixture
def tenant_client(tenant_demo):
    return TenantClient(tenant_demo)
```

### B8.3. Tests críticos

- `test_isolation.py`: crear datos en tenant A, queriarlos desde tenant B → vacío.
- `test_jwt_validation.py`: JWT firmado con clave de prueba, validar contra JWKS fake.
- `test_outbox_transactional.py`: outbox NO publica si tx rollback.
- `test_provisioning_empresa.py`: crear Empresa → schema creado + evento emitido.

### B8.4. Validación B8
- [ ] `pytest services/core-platform -v` verde
- [ ] Cobertura ≥ 80% por app
- [ ] Sin warnings de Django

---

## 10. B9 — Dockerfile real + CI

### B9.1. Dockerfile

```dockerfile
# syntax=docker/dockerfile:1.7
FROM python:3.11-slim AS builder
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv

COPY pyproject.toml ./
COPY ../../shared/gesprecon_commons /shared/gesprecon_commons
RUN uv sync --no-dev --frozen

COPY . /app/

# ----- runtime -----
FROM python:3.11-slim AS runtime
ENV PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 curl \
 && rm -rf /var/lib/apt/lists/*
COPY --from=builder /app /app
COPY --from=builder /shared /shared
WORKDIR /app

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/healthz/ || exit 1

CMD ["gunicorn", "core_platform.asgi:application", \
     "-k", "uvicorn.workers.UvicornWorker", \
     "-w", "4", "-b", "0.0.0.0:8000", "--access-logfile", "-"]
```

Nota: el build context del Dockerfile en `docker-compose.yml` debe ser la raíz del repo (`context: .`) para acceder a `shared/gesprecon_commons`. Ajustar.

### B9.2. ASGI/WSGI

```python
# core_platform/asgi.py
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core_platform.settings.prod')
application = get_asgi_application()
```

### B9.3. Endpoints `/healthz` y `/readyz`

```python
# common/views.py
def healthz(request):
    return JsonResponse({'service': 'core-platform', 'status': 'ok'})

def readyz(request):
    # check DB + Redis
    ...
```

### B9.4. CI

`ci-services.yml` ya existe (F2.0/A7). Actualizar:
- Quitar `continue-on-error: true` de pyright (B5 introduce código tipado real).
- Ejecutar `migrate_schemas --shared` antes de tests.

### B9.5. Validación B9
- [ ] `docker build -t gesprecon/core-platform:dev services/core-platform/` OK
- [ ] `docker compose up -d core-platform` healthcheck verde
- [ ] CI verde en push de la branch

---

## 11. Cierre F2.1

Criterios de finalización (todos):

- [ ] Branch `arquitectura/f2.1-core-platform` mergeable a `nomina` sin conflictos
- [ ] B1-B9 todos marcados ✓
- [ ] Tests verdes (unit + integration + isolation multi-tenant)
- [ ] Cobertura ≥ 80% por app del servicio
- [ ] Healthcheck `/healthz` y `/readyz` funcionando
- [ ] OpenAPI generado por drf-spectacular ⊆ contrato declarado
- [ ] ADR `0002-django-tenants-desde-f2.1.md` firmado
- [ ] Bitácora F2 + Master actualizadas
- [ ] Docker image construye y corre

Próximo: F2.2 — `iam-service` MVP.

---

## 12. Bitácora F2.1

| Fecha | Sub-paso | Estado | Notas |
|-------|----------|--------|-------|
| 2026-05-16 | Plan creado | ✅ | Decisión django-tenants desde F2.1 (adelanta F8) |
| 2026-05-16 | Branch `arquitectura/f2.1-core-platform` creada | ✅ | Desde nomina HEAD `b5e6cfd3` |
| 2026-05-16 | **B1 — Copiar modelos** | ✅ | Django project + 6 apps + modelos + django-tenants config. `manage.py check` OK. Modelos importables. `pyproject.toml` actualizado: +django-tenants, +django-environ, +httpx, +uvicorn[standard] |
| 2026-05-16 | **B2 — `app_label` + migrate_schemas** | ✅ | `app_label` explícito en Meta de los 10 modelos. Migrations iniciales generadas (5 archivos `0001_initial.py`). `migrate_schemas --shared` aplicado en public (5 tablas SHARED + Django built-ins). Tenant `demo` provisionado con `auto_create_schema=True` → schema `demo` creado con 5 tablas TENANT. Aislamiento verificado por inspección directa de `pg_tables`. |
| 2026-05-16 | **B3 — UUIDField + MigrationIdMap** | ✅ | PKs de los 10 modelos cambiadas a `UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`. `MigrationIdMap` creado en `common` con índices únicos (model, old_id) y (model, new_id). **Approach:** squash de `0001_initial` (servicio greenfield sin datos productivos). El patrón de 3-pasos (uuid_tmp → swap → cleanup) queda documentado para futuras migraciones con datos reales — ver §X-B3-Anexo. DB recreada limpia → `migrate_schemas --shared` OK (6 tablas SHARED con UUID + Django built-ins). Tenant `demo` reprovisionado: UUID real, mapping registrado en `migration_id_map(tenants.Empresa, 1 → 6c160000-...)`. FKs cross-model migradas auto a UUID (empresa_id, responsable_id, beneficiario_id). Tests gesprecon-commons 98/98 verdes. |
| 2026-05-16 | **B4 — Serializers + ViewSets DRF** | ✅ | 10 serializers + 10 ViewSets + 5 url routers + drf-spectacular tags. 22 paths OpenAPI generados (10 CRUD + 2 acciones :cerrar/:abrir + 8 detalle + schema/docs/healthz/readyz). 57 schemas componentes generados. Filtros django-filter por app. Paginación `StandardPagination` (20/200). Bug encontrado y corregido: `ALLOWED_HOSTS=['*.localhost']` no es sintaxis Django válida → cambiado a `'.localhost'` (leading dot wildcard). Smoke tests via `TenantClient(demo)`: GET 11 endpoints → 200; POST departamento/municipio/vigencia/festivo → 201; POST `/api/vigencias/{id}/cerrar/` → 200 con estado=CERRADA. `manage.py check` OK. `makemigrations --check` sin cambios. |
| 2026-05-16 | **B5 — JWT RS256 + JWKS cache + middleware tenant resolver** | ✅ | `core_platform/auth/`: `JWKSCache` (httpx + django cache 5min TTL + thread-safe + fallback a copia previa), `JWTAuthentication` (header Authorization Bearer + cookie HttpOnly access_token + verifica firma RS256 + claims iss/aud/exp/iat + kid obligatorio), `RemoteUser` dataclass (id, tenant_id, email, rol, scopes, sin DB), `IsAuthenticatedJWT` + `IsAuthenticatedJWTOrReadOnly` + `HasScope`. `core_platform/middleware/tenant_resolver.py`: TenantResolverMiddleware antes de TenantMainMiddleware — 404 JSON `{"detail":"Tenant not found","host":...}` para hosts desconocidos; paths exentos (`/healthz`, `/readyz`, `/admin`, `/api/schema`, `/api/docs`); hosts públicos exentos (localhost, 127.0.0.1, testserver). DRF settings: `JWTAuthentication` + `SessionAuthentication` (admin) + `IsAuthenticatedJWT`. Viewsets actualizados. JWKS_URL = `http://iam-service:8002/.well-known/jwks.json`. `OpenApiAuthenticationExtension` registra `jwtBearer` + `jwtAccessCookie` en OpenAPI. **11 smoke tests E2E pasaron**: healthz/readyz exentos, host desconocido→404 JSON, sin auth→401, JWT válido→200, expirado→401, audience/issuer/kid inválidos→401, read-only catálogos sin auth, /api/schema y /api/docs exentos, cookie auth funcional. Tests gesprecon-commons 98/98 sin regresión. |
| 2026-05-16 | **B6 — Outbox transaccional + Redis Streams dispatcher** | ✅ | `common.Outbox` modelo (id UUID, event_type, payload JSONField, created_at, processed_at, attempts, last_error) + índice parcial `WHERE processed_at IS NULL` para el dispatcher. Migración `common/0002_outbox.py` aplicada. `common/outbox.py:enqueue_event()` helper transaccional (warning si no está en `transaction.atomic()`). `common/event_envelope.py:EventEnvelope` wrapper sobre `gesprecon_commons.EventEnvelope` con `producer="core-platform"` automático + `to_json()`. `core_platform/worker/dispatcher.py:OutboxDispatcher`: `SELECT FOR UPDATE SKIP LOCKED` batch, `XADD events.<event_type>` con `MAXLEN ~10000`, marca processed_at o incrementa attempts+last_error en fallo, reconexión Redis con backoff exponencial (1s→30s cap), graceful shutdown SIGINT/SIGTERM, paralelo-safe. Management command `python manage.py outbox_dispatcher` (loop forever + `--once` + `--batch-size` + `--idle-seconds`). **Smoke E2E con fakeredis:** 3 eventos encolados en tx, rollback de tx no persiste evento (transactional outbox verificado), dispatcher publica 3→Redis Streams (un stream por event_type, envelope con producer/tenant_id/data correctos), idempotencia (re-ejecutar 0 events), failed publish incrementa attempts + persiste last_error sin marcar processed. Tests gesprecon-commons 98/98 sin regresión. |
| pendiente | B7 — Emisores eventos core.* + JSON Schemas | ⏳ | Esperando confirmación |

---

## 13. Cómo retomar F2.1 si se interrumpe

1. Verificar branch: `git branch --show-current` debe ser `arquitectura/f2.1-core-platform`.
2. Si no existe la branch: crearla desde `nomina` HEAD.
3. Leer `§12 Bitácora F2.1` para identificar último paso completado.
4. Continuar con el siguiente B-paso. **No avanzar de paso sin marcar el anterior `✅`.**
5. Cada B-paso tiene su sección §2-§10 con checklist de validación.

---

**FIN PLAN F2.1 v1.0**
