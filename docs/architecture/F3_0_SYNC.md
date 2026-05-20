# F3.0 — Sincronización core-platform ↔ iam-service

Estado: vigente desde 2026-05-17 (F3.0).

Este documento describe cómo los dos servicios del ecosistema Gesprecon
(`core-platform` y `iam-service`) se mantienen coherentes vía eventos
asíncronos sobre Redis Streams, sin acoplar bases de datos.

---

## 1. Principios

1. **Cada servicio es dueño de su escritura.** No hay tablas compartidas.
   Cuando un servicio necesita datos del otro, mantiene una **proyección**
   (read-model) construida desde eventos.
2. **Eventos versionados.** El nombre canónico es
   `<bounded-context>.<aggregate>.<verb>.<version>` (ej. `iam.tenant.created.v1`).
   Romper compatibilidad obliga a una nueva versión (`v2`) — los `v1` se
   mantienen hasta que todos los consumers migren.
3. **Outbox + dispatcher**. El servicio productor escribe el evento en su
   tabla `Outbox` dentro de la misma transacción que el cambio de dominio;
   un proceso aparte lo publica en el stream (`events.<event_type>`).
4. **Consumer idempotente + checkpoint**. Cada servicio consumidor persiste
   el último `xread id` por stream en `ConsumerCheckpoint`. Si el handler
   levanta, el cursor no avanza — el evento se reentrega en la siguiente
   ronda.

---

## 2. Responsabilidades por servicio

| Bounded context | Dueño / source-of-truth | Proyectado en |
|---|---|---|
| Usuarios IAM (`User`)                              | iam-service   | core-platform (proyección read-only) |
| Roles + scopes + asignaciones                      | iam-service   | — |
| Refresh tokens + JWKSKey                           | iam-service   | core-platform consume `/.well-known/jwks.json` |
| Tenants / Organizations                            | iam-service   | core-platform (tabla `Empresa`) |
| Membership usuario↔organización                    | iam-service   | core-platform (si requiere reportes) |
| Ciclo presupuestal (CDP/RP/OP/PP, vigencias)       | core-platform | — |
| Catálogos colombianos (festivos, días hábiles)     | core-platform | — |
| Auditoría de login                                 | iam-service   | — |
| Eventos de dominio del negocio                     | core-platform | iam-service (solo placeholders por ahora) |

---

## 3. Catálogo de eventos

### Producidos por iam-service

| event_type                 | trigger                                 | data |
|----------------------------|-----------------------------------------|------|
| `iam.tenant.created.v1`    | `POST /api/iam/organizations/`           | `tenant_id, schema_name, domain, nombre, nit` |
| `iam.tenant.updated.v1`    | `PATCH/PUT /api/iam/organizations/{id}/` | `+ changed_fields[]` |
| `iam.tenant.deleted.v1`    | `DELETE /api/iam/organizations/{id}/`    | `tenant_id, schema_name, deleted_at` |

Schemas: `shared/events/iam/tenant_*.schema.json`.

### Producidos por core-platform

| event_type                 | trigger                                  | data |
|----------------------------|------------------------------------------|------|
| `core.tenant.created.v1`   | (legado — se mantiene pero F3.0 lo deja de usar; el alta de tenant es responsabilidad de iam) | `empresa_id, schema_name, nombre, nit, tenant_id` |
| `core.tenant.updated.v1`   | actualizaciones internas de Empresa que el iam debe conocer                                   | `tenant_id, nombre, nit, changed_fields[]` |
| `core.user.updated.v1`     | actualización de un usuario local proxy (B+: lo migrará iam)                                  | `user_id, tenant_id, email, nombre` |
| `core.user.deleted.v1`     | baja de usuario local                                                                          | `user_id, tenant_id, reason` |
| `core.vigencia.opened.v1`  | apertura de vigencia                                                                          | `vigencia_id, anio, tenant_id` |
| `core.vigencia.closed.v1`  | cierre de vigencia                                                                            | `vigencia_id, anio, tenant_id, closed_at` |

Schemas: `shared/events/core/*.schema.json`.

> **F3.x:** una vez core-platform deje de gestionar usuarios localmente, los
> eventos `core.user.*` desaparecerán y la fuente única será `iam.user.*`.

---

## 4. Tabla de proyecciones

Una **proyección** es una tabla local mantenida por un consumer a partir de
eventos publicados por otro servicio. Es read-only desde el código de
dominio (solo el handler la escribe). Existe para reportes/joins; la fuente
de verdad sigue siendo el otro servicio.

| Proyección                  | Dueño consumer | Fuente de eventos     | Columnas mínimas |
|------------------------------|----------------|-----------------------|------------------|
| `core.Empresa` (read-model) | core-platform  | `iam.tenant.*`         | id, schema_name, domain, nombre, nit, is_active, deleted_at |
| `iam.organizations.Organization` (autoritativa) | iam-service | — | (fuente de verdad) |
| `iam.users.User`             | iam-service    | — (autoritativa)       | (fuente de verdad) |
| `iam.organizations.OrganizationUser` | iam-service | (futuro: core puede emitir membership) | user, organization, status |

> En F3.0 sólo activamos la proyección `core.Empresa ← iam.tenant.*`. Las
> demás permanecen documentadas; los handlers en iam-service para
> `core.user.*` siguen siendo placeholders hasta que core empiece a
> publicarlos en F3.x.

---

## 5. Streams Redis

Convención: `events.<event_type>`. Ej.: `events.iam.tenant.created.v1`.

| Stream                                | Producer       | Consumer       |
|---------------------------------------|----------------|----------------|
| `events.iam.tenant.created.v1`        | iam-service    | core-platform  |
| `events.iam.tenant.updated.v1`        | iam-service    | core-platform  |
| `events.iam.tenant.deleted.v1`        | iam-service    | core-platform  |
| `events.core.user.updated.v1`         | core-platform  | iam-service    |
| `events.core.user.deleted.v1`         | core-platform  | iam-service    |
| `events.core.tenant.updated.v1`       | core-platform  | iam-service    |

Configurados vía variables de entorno:
- core-platform: `CORE_CONSUMER_STREAMS`
- iam-service:   `IAM_CONSUMER_STREAMS`

---

## 6. Bootstrap del ecosistema

Comando autoritativo: **`python manage.py bootstrap_ecosystem`** en
**iam-service**. Idempotente.

Operaciones (en orden):

1. **JWKSKey activa.** Si no hay `is_active=True`, ejecuta
   `rotate_active_key()` → primera clave RSA 2048.
2. **Organization root.** `schema_name="public"`, `domain` y `nit` configurables
   por env (`ROOT_DOMAIN`, `ROOT_NIT`, `ROOT_NOMBRE`). `is_system=True` futuro
   — F3.0 lo marca como `is_active=True` normal.
3. **Usuario root.** `email=ROOT_EMAIL` (default `root@gesprecon.local`),
   `password=ROOT_PASSWORD` (env obligatoria en prod), `is_system=True`,
   `is_staff=True`, `tenant_id` = id de la Organization root.
4. **Rol `iam.admin`.** `Role(code="iam.admin", is_system=True)` + scopes
   `iam.admin` e `iam.read`. Asigna el rol al usuario root.
5. **Membership.** `OrganizationUser(root_user, root_org, ACTIVE)`.
6. **Evento `iam.tenant.created.v1`.** Sólo si el bootstrap acaba de crear
   la organization (no en re-ejecuciones).

Core-platform NO tiene `bootstrap_ecosystem` propio. Levanta su consumer
(`python manage.py core_consumer`) y se sincroniza al recibir el evento.

---

## 7. Procedimiento de despliegue desde cero

```bash
# 1. Postgres + Redis up
docker compose up -d postgres redis

# 2. iam-service
docker compose run --rm iam-service python manage.py migrate
docker compose run --rm iam-service python manage.py bootstrap_ecosystem
docker compose up -d iam-service
docker compose run --rm iam-service python manage.py iam_consumer  # opcional

# 3. core-platform
docker compose run --rm core-platform python manage.py migrate
docker compose up -d core-platform
docker compose exec core-platform python manage.py core_consumer   # opcional
```

Tras el paso 2 el iam emite `iam.tenant.created.v1`. El paso 3 levanta el
consumer de core-platform, que lo aplica y crea la fila `Empresa` con el
mismo `tenant_id`.

---

## 8. Reconstrucción del read-model

Para reproyectar una tabla desde cero (ej. tras un schema change o pérdida
del read-model):

1. `DELETE FROM core_empresa;` (o equivalente).
2. `UPDATE core_consumer_checkpoint SET last_id='0-0' WHERE stream_name LIKE 'events.iam.tenant.%';`
3. Reiniciar `python manage.py core_consumer`.

El consumer relee todos los eventos persistidos en el stream y reconstruye
la proyección. Esto funciona mientras los streams retengan suficiente
historia (`MAXLEN ~10000` por default — ajustar `OUTBOX_STREAM_MAXLEN` si
se requiere replay extendido).

---

## 9. Estado actual (F3.0)

- ✅ `core_consumer` implementado.
- ✅ Handlers `iam.tenant.*` aplicados a `Empresa`.
- ✅ Handlers `core.*` en iam-service: real upsert (placeholders B7 reemplazados).
- ✅ `bootstrap_ecosystem` idempotente.
- ⏳ F3.x migrará módulos del monolito; los eventos `core.user.*` desaparecen
  cuando iam asuma el 100 % del dominio de identidad.
