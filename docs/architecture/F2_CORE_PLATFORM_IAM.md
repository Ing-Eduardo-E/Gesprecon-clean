# FASE 2 — Extracción `core-platform` + `iam-service`

> **Plan padre:** `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md` (v1.0.0)
> **Fase:** F2 de 10
> **Estado:** 🚧 en curso desde 2026-05-16
> **Duración estimada:** 3 semanas
> **Owner:** Eduardo + IA
> **Precondición:** F1 (bootstrap monorepo, gateway esqueleto, commons lib). Si F1 no existe, se ejecuta como parte de F2.

---

## 1. Objetivo

Extraer del monolito Gesprecon dos servicios que son el **fundamento** del resto del plan:

- **`core-platform`** — dueño de Empresa, Vigencia Fiscal, Festivos, Ubicación, ResponsableSistema, Provisioning.
- **`iam-service`** — dueño de Usuario, Rol, Permiso, JWT issuer, recuperación de password, intentos de login.

Estos servicios deben:
1. Ofrecer APIs REST estables (`/v1/`) consumibles por el monolito y futuros servicios.
2. Emitir eventos clave (`core.tenant.provisioned.v1`, `iam.usuario.creado.v1`, etc.).
3. Quedar listos para que F3+F4 los consuman sin acoplamiento al monolito.

**Al cierre de F2:** el monolito ya no contiene lógica local en `apps/comun/`, `apps/autenticacion/`, `apps/superadmin/`, `apps/gestion_usuarios/`. Esas apps quedan como **stubs** (modelos `managed = False`) hasta cleanup final.

---

## 2. Alcance — qué entra y qué no

### 2.1. Modelos a extraer a `core-platform`

Fuente actual → destino:

| Origen (monolito) | Modelo | Destino |
|-------------------|--------|---------|
| `apps/comun/models/empresa.py` | `Empresa` | `core_platform.tenants.Empresa` |
| `apps/comun/models/tenant.py` | (helpers) | `core_platform.tenants` |
| `apps/comun/models/vigencia_fiscal.py` | `VigenciaFiscal`, `EstadoVigencia` | `core_platform.vigencias.Vigencia` |
| `apps/comun/models/ubicacion.py` | `Departamento`, `Municipio` | `core_platform.ubicaciones` |
| `apps/comun/models/entidad.py` | `CatalogoEntidad` | `core_platform.catalogos` |
| `apps/configuracion/models.py` | `ResponsableSistema`, `FirmanteAutorizado`, `Parametros` | `core_platform.configuracion` |
| `apps/superadmin/models/` | (provisioning helpers) | `core_platform.provisioning` |

### 2.2. Modelos a extraer a `iam-service`

| Origen (monolito) | Modelo | Destino |
|-------------------|--------|---------|
| `apps/autenticacion/models/autenticacion/usuario.py` | `Usuario` | `iam.usuarios.Usuario` |
| `apps/autenticacion/models/autenticacion/rol.py` | `Rol` | `iam.roles.Rol` |
| `apps/autenticacion/models/autenticacion/permiso.py` | `Permiso` | `iam.permisos.Permiso` |
| `apps/autenticacion/models/autenticacion/token_recuperacion.py` | `TokenRecuperacion` | `iam.recuperacion` |
| `apps/autenticacion/models/autenticacion/intento_login.py` | `LogIntentoLogin` | `iam.auditoria` |
| `apps/autenticacion/models/preferencias_usuario.py` | `PreferenciaUsuario` | `iam.usuarios` |
| `apps/gestion_usuarios/models/` | (admin de usuarios) | `iam.usuarios.administracion` |

### 2.3. Lo que NO entra en F2

- Festivos colombianos: la **lógica** (`utils/festivos_colombianos.py`, `utils/dias_laborales.py`, `validators/fecha_habil_validator.py`) se mueve a `shared/gesprecon_commons/` como librería pura. No requiere servicio dedicado.
- Multi-tenant schema-per-tenant: se queda con row-level por `tenant_id` (UUID). Migración a `django-tenants` es F8.
- Reescritura del modelo de permisos (sigue siendo el actual de 15 niveles).

---

## 3. Arquitectura objetivo de F2

```
┌─────────────────────────────────────────────────────────────┐
│                       api-gateway                            │
│  (Traefik o Nginx, F1 — esqueleto mínimo en F2)             │
└──────────────┬──────────────────────────┬───────────────────┘
               │                          │
               ▼                          ▼
        ┌─────────────┐            ┌─────────────┐
        │ iam-service │◄──JWKS────►│core-platform│
        │  (RS256)    │            │             │
        │  Postgres   │            │  Postgres   │
        │  +Redis     │            │  +Redis     │
        └──────┬──────┘            └──────┬──────┘
               │                          │
               │  events (Redis Streams)  │
               ▼                          ▼
        ┌──────────────────────────────────────┐
        │  Monolito Gesprecon (consume vía SDK) │
        │  apps/comun, apps/autenticacion       │
        │  marcados como managed=False (read)   │
        └──────────────────────────────────────┘
```

Flujo de login post-F2:
```
FE shell ──POST /v1/auth/login──► gateway ──► iam-service
                                                 │
                                                 ├─ valida credenciales
                                                 ├─ emite JWT RS256 con claims
                                                 │   {user_id, tenant_id, roles, scopes}
                                                 ├─ set-cookie HttpOnly access_token + refresh_token
                                                 └─ return user profile + tenant info
```

---

## 4. Contratos OpenAPI v1 (resumen)

### 4.1. `core-platform` — endpoints principales

```
GET    /v1/empresas
GET    /v1/empresas/{id}
POST   /v1/empresas                       # provisioning (admin)
PATCH  /v1/empresas/{id}
DELETE /v1/empresas/{id}                  # soft delete

GET    /v1/empresas/{id}/vigencias
GET    /v1/empresas/{id}/vigencias/activa
POST   /v1/empresas/{id}/vigencias
POST   /v1/vigencias/{id}:cerrar
POST   /v1/vigencias/{id}:abrir

GET    /v1/festivos?anio=2026             # lectura desde commons
GET    /v1/festivos:proximo?desde=2026-05-16
POST   /v1/festivos:es-habil              # body: {fecha: '2026-05-16'} → {habil: bool}

GET    /v1/ubicaciones/departamentos
GET    /v1/ubicaciones/municipios?departamento=...

GET    /v1/configuracion/responsables
POST   /v1/configuracion/responsables
PATCH  /v1/configuracion/responsables/{id}

GET    /v1/configuracion/firmantes
POST   /v1/configuracion/firmantes
```

### 4.2. `iam-service` — endpoints principales

```
POST   /v1/auth/login                     # email + password
POST   /v1/auth/refresh                   # refresh cookie
POST   /v1/auth/logout
POST   /v1/auth/recuperacion:solicitar
POST   /v1/auth/recuperacion:confirmar    # token + new password

GET    /v1/usuarios
GET    /v1/usuarios/{id}
POST   /v1/usuarios
PATCH  /v1/usuarios/{id}
DELETE /v1/usuarios/{id}                  # desactivar (soft)
POST   /v1/usuarios/{id}:cambiar-password
GET    /v1/usuarios/{id}/preferencias
PUT    /v1/usuarios/{id}/preferencias

GET    /v1/roles
POST   /v1/roles
PATCH  /v1/roles/{id}
GET    /v1/roles/{id}/permisos
PUT    /v1/roles/{id}/permisos

GET    /v1/permisos
GET    /v1/permisos/grupos

POST   /v1/permisos:check                 # introspección: {user_id, scope} → {allowed: bool}
GET    /v1/usuarios/{id}/permisos:expandidos

GET    /v1/jwks                           # claves públicas para verificar JWT
```

### 4.3. Eventos emitidos en F2

| Evento | Servicio | Cuando |
|--------|----------|--------|
| `core.tenant.provisioned.v1` | core-platform | nueva empresa creada |
| `core.tenant.deprovisioned.v1` | core-platform | empresa soft-deleted |
| `core.tenant.actualizado.v1` | core-platform | datos básicos modificados |
| `core.vigencia.creada.v1` | core-platform | nueva vigencia |
| `core.vigencia.abierta.v1` | core-platform | vigencia pasa a ABIERTA |
| `core.vigencia.cerrada.v1` | core-platform | vigencia pasa a CERRADA |
| `iam.usuario.creado.v1` | iam-service | nuevo usuario |
| `iam.usuario.actualizado.v1` | iam-service | datos modificados |
| `iam.usuario.desactivado.v1` | iam-service | soft delete |
| `iam.password.cambiado.v1` | iam-service | password rotado |
| `iam.rol.modificado.v1` | iam-service | permisos de rol cambiaron |

---

## 5. Estrategia de cutover (Strangler Fig aplicado)

Subdivisión de F2 en 5 sub-fases secuenciales:

### F2.0 — Bootstrap (3-4 días)

Bootstrap monorepo + servicios vacíos + gateway local. Tareas:

- A1. Crear estructura `services/`, `shared/`, `frontends/` en raíz del repo.
- A2. Configurar `pyproject.toml` raíz con `uv` workspaces.
- A3. Crear `docker-compose.yml` con: postgres, redis, gateway (Traefik), core-platform stub, iam-service stub.
- A4. Crear `shared/gesprecon_commons/` con: Decimal helpers, festivos colombianos, fecha_habil_validator, tipos de identificación.
- A5. Crear `shared/contracts/core-platform.openapi.yaml` (esqueleto vacío).
- A6. Crear `shared/contracts/iam-service.openapi.yaml` (esqueleto vacío).
- A7. CI básico: lint + test por servicio.

### F2.1 — `core-platform` MVP (5-7 días)

Versión funcional **sin** ejercicio de cutover todavía.

- B1. Copiar `apps/comun/models/` a `services/core-platform/core_platform/tenants/` (con renombrado de `app_label`).
- B2. Copiar `apps/configuracion/models.py` a `services/core-platform/core_platform/configuracion/`.
- B3. Copiar `apps/comun/services/`, `apps/comun/validators/`, `apps/comun/utils/festivos_colombianos.py` → mover a `shared/gesprecon_commons/`.
- B4. Implementar serializers + viewsets DRF para los endpoints §4.1.
- B5. Configurar JWT validator (consume JWKS de iam-service en memoria local con cache).
- B6. Configurar outbox + dispatcher Redis Streams.
- B7. Emitir eventos §4.3 vía outbox.
- B8. Tests: unit + integración + contract (Pact placeholder).
- B9. Dockerfile + CI verde.

### F2.2 — `iam-service` MVP (5-7 días)

- C1. Copiar `apps/autenticacion/models/` a `services/iam-service/iam/`.
- C2. Copiar `apps/gestion_usuarios/` (admin) a `services/iam-service/iam/administracion/`.
- C3. Copiar servicios de dominio (`AuthService`, `UsuarioService`, `RecuperacionService`).
- C4. **Eliminar dependencia directa a `comun.Empresa`** en `Usuario`. Reemplazar `empresa = FK(...)` por `tenant_id = UUIDField()`.
- C5. Implementar endpoints §4.2.
- C6. Implementar JWT issuer (RS256). Generar par de claves, publicar pública en `/v1/jwks`.
- C7. Implementar rate limiting (`LoginThrottle`, `RecoveryThrottle`).
- C8. Emitir eventos `iam.*`.
- C9. Tests + Dockerfile + CI verde.

### F2.3 — SDK + adapter en monolito (3-4 días)

- D1. Generar SDK Python: `shared/sdk-python/core_platform_sdk/`, `shared/sdk-python/iam_sdk/`.
- D2. Generar SDK TS: `shared/sdk-ts/core-platform-sdk/`, `shared/sdk-ts/iam-sdk/`.
- D3. Instalar SDK Python en `backend/` del monolito.
- D4. Crear adapter en `backend/apps/_adapters/core_platform.py` que envuelva el SDK con interfaz idéntica a los repos actuales (transparente para use cases existentes).
- D5. Idem `backend/apps/_adapters/iam.py`.
- D6. Tests: cada use case del monolito sigue pasando con adapter activado vía feature flag `USE_REMOTE_CORE=false|true`.

### F2.4 — Migración de datos + doble escritura (5-7 días)

- E1. Script: `python services/core-platform/manage.py import_from_monolith --source-db $MONO_DB_URL --dry-run`.
  - Copia: Empresa, VigenciaFiscal, Festivos, Municipios, Departamentos, ResponsableSistema, FirmanteAutorizado.
- E2. Idem para iam: `iam-service/manage.py import_from_monolith --source-db $MONO_DB_URL --dry-run`.
  - Copia: Usuario, Rol, Permiso, TokenRecuperacion, IntentoLogin, PreferenciaUsuario.
- E3. Validar paridad: script `scripts/parity_check_f2.py` compara counts y muestras aleatorias.
- E4. Activar **doble escritura**: monolito sigue escribiendo local + llama SDK del servicio.
- E5. Reconciliador nocturno: cron que detecta drift y reporta a Slack/log.
- E6. 5 días de operación en doble escritura observando drift.

### F2.5 — Read switch + Write switch + Cleanup (3-5 días)

- F1. Feature flag `READ_FROM_REMOTE_CORE=true` por tenant. Migrar tenants gradualmente.
- F2. Feature flag `WRITE_TO_REMOTE_CORE=true`. Monolito deja de escribir local.
- F3. Marcar modelos del monolito como `managed = False`.
- F4. Desactivar `apps/comun/urls.py`, `apps/autenticacion/urls.py`, `apps/superadmin/urls.py`, `apps/gestion_usuarios/urls.py` del routing principal (`config/urls.py`).
- F5. FE: actualizar `services/api.ts` para apuntar al gateway y consumir nuevas rutas.
- F6. Apagar reconciliador (después de 7 días sin drift).
- F7. ADR `docs/adr/0002-extraccion-core-platform-iam.md`.
- F8. Actualizar §14 Bitácora del Plan Maestro: F2 → ✅.

---

## 6. Detalle técnico crítico

### 6.1. Modelo `Empresa` en `core-platform`

```python
# services/core-platform/core_platform/tenants/models.py
import uuid
from django.db import models

class Empresa(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    razon_social = models.CharField(max_length=255)
    nit = models.CharField(max_length=20, unique=True)
    digito_verificacion = models.CharField(max_length=1)
    codigo_dane_municipio = models.CharField(max_length=10)
    subdomain = models.CharField(max_length=63, unique=True)
    schema_name = models.CharField(max_length=63, unique=True)   # listo para F8
    estado = models.CharField(max_length=20, choices=[
        ('PROVISIONING', 'Provisionando'),
        ('ACTIVE', 'Activa'),
        ('SUSPENDED', 'Suspendida'),
        ('DEPROVISIONED', 'Eliminada'),
    ], default='PROVISIONING')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = 'tenants'
        db_table = 'core_empresa'
        indexes = [
            models.Index(fields=['subdomain']),
            models.Index(fields=['estado']),
        ]
```

> Nota: ID pasa de `BigAutoField` (monolito) a `UUIDField`. La migración mapea `BigInt → UUID` mediante un **diccionario de traducción** persistido en `import_from_monolith` para que las FKs de otros servicios puedan resolver IDs históricos.

### 6.2. Modelo `Usuario` en `iam-service`

```python
# services/iam-service/iam/usuarios/models.py
import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

class UsuarioManager(BaseUserManager):
    def create_user(self, email, password, tenant_id, **extra):
        ...

class Usuario(AbstractBaseUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant_id = models.UUIDField()                       # ya no FK
    email = models.EmailField()
    nombre = models.CharField(max_length=255)
    rol_id = models.UUIDField(null=True)
    is_active = models.BooleanField(default=True)
    last_login = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = 'email'
    objects = UsuarioManager()

    class Meta:
        app_label = 'usuarios'
        db_table = 'iam_usuario'
        unique_together = [('tenant_id', 'email')]
```

### 6.3. JWT — claves y claims

```
Algoritmo:  RS256
Issuer:     iam.gesprecon.local
Audience:   gesprecon-api
Access TTL: 15 min
Refresh TTL: 7 días
JWKS URL:   GET /v1/jwks
Claims:
  sub:        usuario.id (uuid)
  tenant_id:  uuid
  email:      str
  rol:        codigo (ej. 'ADMIN_EMPRESA')
  scopes:     ['budget:cdp:read', 'budget:rp:write', ...]
  iat, exp, jti, iss, aud
```

Rotación de claves cada 90 días. JWKS expone clave actual + previa.

### 6.4. Outbox helper compartido

```python
# shared/gesprecon_commons/outbox.py
from django.db import transaction, models
import uuid, json

class OutboxEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    aggregate_id = models.UUIDField()
    event_type = models.CharField(max_length=128)
    payload = models.JSONField()
    occurred_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='PENDING')   # PENDING|PUBLISHED|FAILED
    published_at = models.DateTimeField(null=True)
    retry_count = models.IntegerField(default=0)

    class Meta:
        abstract = True
        indexes = [models.Index(fields=['status', 'occurred_at'])]


def emit(outbox_model_cls, event_type: str, aggregate_id, payload: dict):
    """Llamar dentro de transaction.atomic() del cambio de estado."""
    return outbox_model_cls.objects.create(
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload=payload,
    )
```

Cada servicio crea su propia tabla concreta `<servicio>_outbox_event`. Un worker `outbox_dispatcher` lee `status=PENDING`, publica al broker, marca `PUBLISHED`.

### 6.5. Adapter pattern en monolito

```python
# backend/apps/_adapters/core_platform.py
from django.conf import settings
from gesprecon_sdk.core_platform import CorePlatformClient
from apps.comun.models import Empresa as EmpresaLocal


class EmpresaAdapter:
    """Interfaz idéntica al repo actual; switcheable por flag."""

    def __init__(self):
        self._remote = CorePlatformClient(
            base_url=settings.CORE_PLATFORM_URL,
            service_token=settings.CORE_PLATFORM_TOKEN,
        )

    def get(self, empresa_id):
        if settings.USE_REMOTE_CORE:
            return self._remote.empresas.get(empresa_id)
        return EmpresaLocal.objects.get(pk=empresa_id)
```

### 6.6. Migración de datos — mapping ID monolito ↔ servicio

```python
# scripts/import_from_monolith.py (pseudocódigo)
ID_MAP_TABLE = 'migration_id_map'    # legacy_id (bigint) ↔ new_id (uuid)

def import_empresas(source_conn, target_db):
    for row in source_conn.execute("SELECT * FROM comun_empresa"):
        new_id = uuid.uuid4()
        target_db.empresas.create(id=new_id, ...row...)
        target_db.id_map.create(
            entity='Empresa',
            legacy_id=row.id,
            new_id=new_id,
        )
```

Mapping persiste durante toda la migración para resolver FKs históricas en F3+.

---

## 7. Checklist consolidado F2

### Bootstrap (F2.0)
- [x] **A1** — Crear `services/`, `shared/`, `frontends/` en raíz del repo *(2026-05-16)*
- [x] **A2** — `pyproject.toml` raíz con `uv` workspaces + Python 3.11.15 + 3 miembros instalados *(2026-05-16)*
- [x] **A3** — `docker-compose.yml` con postgres + redis + traefik + mailhog + 2 servicios stub *(2026-05-16, validación runtime pendiente — requiere Docker Desktop)*
- [x] **A4** — `shared/gesprecon_commons/` con 8 módulos + 98 tests (cobertura 88%) *(2026-05-16)*
- [x] **A5** — `shared/contracts/core-platform.openapi.yaml` esqueleto (14 paths, 17 schemas) *(2026-05-16)*
- [x] **A6** — `shared/contracts/iam-service.openapi.yaml` esqueleto (17 paths, 16 schemas) *(2026-05-16)*
- [x] **A7** — CI: 3 workflows GitHub Actions + pre-commit + script validador *(2026-05-16)*

**F2.0 BOOTSTRAP COMPLETO — listo para F2.1 (core-platform Django real)**

### core-platform (F2.1)
- [ ] Copiar modelos Empresa, Vigencia, Ubicacion, Entidad, Configuracion
- [ ] Renombrar `app_label` a `tenants`, `vigencias`, `ubicaciones`, `configuracion`
- [ ] ID `BigAutoField → UUIDField`
- [ ] Serializers + ViewSets DRF para §4.1
- [ ] JWT validator (consume JWKS de iam)
- [ ] Outbox + dispatcher Redis Streams
- [ ] Emitir eventos §4.3 (core.*)
- [ ] Tests unit + integración + contract
- [ ] Dockerfile + CI verde
- [ ] Healthcheck `/healthz`, `/readyz`

### iam-service (F2.2)
- [ ] Copiar Usuario, Rol, Permiso, TokenRecuperacion, IntentoLogin, PreferenciaUsuario
- [ ] Reemplazar FK `empresa` por `tenant_id = UUIDField()`
- [ ] Endpoints §4.2
- [ ] JWT issuer RS256 + endpoint `/v1/jwks`
- [ ] Rate limiting `LoginThrottle`, `RecoveryThrottle`
- [ ] Recuperación de password (token + email)
- [ ] Outbox + emitir eventos iam.*
- [ ] Tests + Dockerfile + CI verde

### SDK + Adapter (F2.3)
- [ ] Generar SDK Python para ambos servicios
- [ ] Generar SDK TS para ambos servicios
- [ ] Instalar SDK Python en `backend/` del monolito
- [ ] Crear `backend/apps/_adapters/core_platform.py`
- [ ] Crear `backend/apps/_adapters/iam.py`
- [ ] Feature flag `USE_REMOTE_CORE`, `USE_REMOTE_IAM`
- [ ] Tests del monolito verdes con flag ON y OFF

### Migración de datos (F2.4)
- [ ] Script `import_from_monolith` para core-platform
- [ ] Script `import_from_monolith` para iam-service
- [ ] Tabla `migration_id_map` poblada
- [ ] Script `parity_check_f2.py` verde
- [ ] Doble escritura activada por flag
- [ ] Reconciliador nocturno con reporte
- [ ] 5 días sin drift

### Cutover (F2.5)
- [ ] Read switch por tenant (gradual)
- [ ] Write switch por tenant (gradual)
- [ ] `apps/comun`, `apps/autenticacion`, `apps/superadmin`, `apps/gestion_usuarios` marcados `managed=False`
- [ ] Routing del monolito limpio (`config/urls.py`)
- [ ] FE apunta a gateway, no a monolito directo
- [ ] Reconciliador apagado tras 7 días sin drift
- [ ] ADR `docs/adr/0002-extraccion-core-platform-iam.md`
- [ ] Bitácora Plan Maestro §14 → F2 ✅

---

## 8. Criterios de finalización F2

Cumplir simultáneamente:

- Todos los checks de §7 marcados
- Tests verdes: monolito + core-platform + iam-service
- Cobertura `domain/` y `application/` ≥ 80% en ambos servicios
- 0 imports `from apps.comun` y `from apps.autenticacion` en código de negocio del monolito
- Login funciona end-to-end vía gateway → iam-service → FE
- Creación de empresa funciona end-to-end vía gateway → core-platform → emite evento `core.tenant.provisioned.v1`
- Verificación: `grep -r "from apps.comun" backend/apps/ | grep -v "_adapters" | wc -l` == 0
- 0 drift en reconciliador por 7 días consecutivos
- Documentación OpenAPI publicada y SDK en uso
- Runbook básico y métricas Prometheus en gateway

---

## 9. Riesgos específicos de F2

| Riesgo | Mitigación |
|--------|------------|
| Hub de FK `comun.Empresa` rompe todo si se mueve mal | Mantener adapter durante todo F2; flags por tenant |
| Cambio de ID BigInt → UUID rompe FKs históricas | `migration_id_map` persistente; FKs siguen siendo BigInt en monolito durante transición |
| Login down si iam-service falla | Mantener login monolito como fallback hasta F2.5; rollback flag instantáneo |
| Permisos rotos por desfase de roles | Reconciliador valida que `rol_id` mapea correctamente |
| JWT verificación falla en servicios futuros | Tests de integración con JWKS desde día 1 |
| Migración 0015 nómina (separado) interfiere | F2 no toca nómina; sigue independiente |
| Tests del monolito asumen `Empresa.objects.create(...)` | Adapter expone misma firma; tests siguen pasando |

---

## 10. Tareas inmediatas (próximos pasos concretos)

Orden estricto. **Cada paso requiere confirmación de Eduardo antes de proceder.**

1. **Confirmar plan F2** (este documento).
2. Decidir si F1 (bootstrap + commons) se hace en repo nuevo o en una carpeta del repo actual.
3. Crear `services/`, `shared/`, `frontends/` en `I:\Proyectos2025\Gesprecon\` (raíz actual).
4. Crear `services/core-platform/` con cookiecutter Django + DRF.
5. Crear `services/iam-service/` igual.
6. Mover festivos colombianos a `shared/gesprecon_commons/`.
7. Continuar con F2.1.

---

## 11. Cómo retomar F2 si se interrumpe

1. Leer §14 del Plan Maestro → confirmar que F2 sigue 🚧.
2. Leer este documento §5 → identificar sub-fase actual (F2.0 / F2.1 / ...).
3. Leer §7 → encontrar primer `[ ]` no marcado.
4. Si hay duda, comparar con el repo:
   ```powershell
   Test-Path services/core-platform
   Test-Path services/iam-service
   Test-Path shared/gesprecon_commons
   ```
5. Actualizar §12 de este documento al cerrar sesión.

---

## 12. Bitácora F2

| Fecha | IA | Acción | Sub-fase |
|-------|----|----|----------|
| 2026-05-16 | Opus 4.7 | Creación plan F2 v1.0 | preparación |
| 2026-05-16 | Opus 4.7 | A1 hecho: creadas `services/{api-gateway,core-platform,iam-service}`, `shared/{contracts,events,gesprecon_commons,sdk-python,sdk-ts}`, `frontends/{shell,mf-core,mf-iam}`, `docs/adr/` con READMEs | F2.0 |
| 2026-05-16 | Opus 4.7 | A2 hecho: `pyproject.toml` raíz con uv workspace virtual + `.python-version=3.11` + pyproject por miembro (core-platform, iam-service, gesprecon-commons). `uv sync --all-packages` OK. 61 packages instalados, Django 5.2.14 + DRF 3.17.1 + cryptography + argon2-cffi + pyjwt. Workspace imports verificados. | F2.0 |
| 2026-05-16 | Opus 4.7 | A3 hecho: `docker-compose.yml` raíz con postgres:15 (2 DBs vía init.sql), redis:7, traefik:v3.5 (entrypoints + middlewares + Docker provider), mailhog. 2 servicios stub (core-platform, iam-service) con Dockerfile + bootstrap_stub.py + healthcheck. Validación YAML OK. Validación runtime pendiente: Docker Desktop no instalado en este equipo. | F2.0 |
| 2026-05-16 | Opus 4.7 | A4 hecho: `shared/gesprecon_commons/` poblado con 8 módulos puros (festivos_colombianos, dias_laborales, fecha_habil, decimal_helpers, identificacion, event_envelope, outbox, tenant_context) + 98 tests pytest (cobertura 88%). Bug detectado y corregido: `to_decimal(None)` retornaba 0.01 en vez de 0.00 (fix: quantize de Decimal('0')). NIT DV: algoritmo DIAN verificado con 5 NITs reales (Ecopetrol 800197268-4, DIAN 860007590-6, ICBF 899999003-1, etc.). | F2.0 |
| 2026-05-16 | Opus 4.7 | A5+A6 hecho: OpenAPI 3.1 esqueletos validados con `openapi-spec-validator`. **core-platform**: 14 paths (empresas CRUD, vigencias + cerrar/abrir, festivos + es-habil, ubicaciones DANE, configuración responsables/firmantes, healthz/readyz), 17 schemas, 6 tags, security bearerAuth+cookieAuth. **iam-service**: 17 paths (auth login/refresh/logout/recuperación, usuarios CRUD + preferencias, roles + permisos sync, permisos catálogo + check + expandidos, jwks, healthz), 16 schemas, 6 tags. Fix YAML flow-mapping: descripción con coma debe ser quoted. | F2.0 |
| 2026-05-16 | Opus 4.7 | A7 hecho: 3 workflows GitHub Actions (`ci-commons.yml` con cov-fail-under=85, `ci-services.yml` matriz core-platform+iam con postgres+redis service containers, `contracts-lint.yml` openapi-spec-validator + Redocly) + `.pre-commit-config.yaml` (ruff fix+format + check-yaml/toml + openapi local hook) + `scripts/check_openapi.py`. Auto-fix ruff aplicado (93 fixes: typing modernizado a `dict`/`list`/`X \| None` en lugar de `Dict`/`List`/`Optional`). All checks passed: ruff lint clean, ruff format clean, 98/98 tests passing. **F2.0 BOOTSTRAP COMPLETO**. | F2.0 |

---

**FIN PLAN F2 v1.0**
