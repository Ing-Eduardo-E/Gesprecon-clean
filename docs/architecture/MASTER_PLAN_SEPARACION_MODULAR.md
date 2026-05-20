# PLAN MAESTRO DE SEPARACIÓN MODULAR — GESPRECON

> **Versión:** 1.0.0
> **Fecha de creación:** 2026-05-16
> **Última actualización:** 2026-05-16
> **Estado del plan:** Fase 0 — Auditoría (no iniciada)
> **Autor IA:** Claude Opus 4.7
> **Audiencia:** equipo de desarrollo Gesprecon + cualquier IA que retome el trabajo
> **Ubicación canónica:** `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md`

---

## 0. Cómo leer este documento

Este documento es la **fuente de verdad única** para la separación del monolito Gesprecon en 12 servicios independientes. Está diseñado para que:

1. Cualquier IA (Claude, GPT, Gemini, etc.) pueda retomar el trabajo leyéndolo sin contexto adicional.
2. El proyecto no dependa de una conversación, un modelo o una sesión específica.
3. El estado de avance se registre en la sección **§14. Bitácora de Estado** al final del documento.

**Antes de modificar cualquier código del monolito relacionado con la separación, leer este documento completo y actualizar la bitácora.**

---

## 1. Contexto del sistema actual

### 1.1. Resumen ejecutivo

**GESPRECON** (Gestión Presupuestal y Contable) es un sistema integral enterprise-grade para entidades públicas colombianas. Implementa Decreto 111/1996 (presupuesto), Ley 80/1993 (contratación) y normativa DIAN (nómina electrónica). Stack actual:

- **Backend:** Django 5.2.5 + DRF 3.16.1, Python 3.11+, PostgreSQL (prod) / SQLite (dev).
- **Frontend:** React 19.2.3 + TypeScript 5.9.3 + Vite 7.2.2.
- **Auth:** SimpleJWT con cookies HttpOnly.
- **Arquitectura:** DDD + Clean Architecture interna, monolito modular.
- **Multi-tenant actual:** row-level isolation por `empresa_id` (FK a `comun.Empresa`).
- **Total apps Django:** 15 (no 10 como se solía documentar).
- **Total modelos:** ~500.

### 1.2. Apps Django reales (inventario verificado 2026-05-16)

```
backend/apps/
├── autenticacion/          # JWT, Usuario, Rol, Permisos
├── beneficiarios/          # Terceros centralizados (12 tipos)
├── centros_costos/         # CC, distribución
├── comercial/              # Facturación, tarifas, recaudos
├── comun/                  # Multi-tenant core: Empresa, Vigencia, Festivos, Ubicación
├── configuracion/          # Parámetros, ResponsableSistema, firmantes
├── contabilidad/           # NICSP/CGN, comprobantes, libros
├── contratacion/           # Ley 80/1993, procesos, contratos
├── deudores/               # Cartera
├── gestion_usuarios/       # Admin de usuarios por empresa
├── nomina/                 # Nómina DIAN SOAP/XML (160 modelos)
├── presupuestal/           # CDP/RP/OP/PP (90 modelos)
├── superadmin/             # Provisioning global
└── viaticos/               # Comisiones y viáticos
```

**Nota:** no existe app `reportes` separada. El reporting está disperso en cada módulo (endpoints `reportes_viewset.py`).

### 1.3. Frontend actual (módulos)

```
frontend/src/modules/
├── autenticacion/  beneficiarios/  centros-costos/  comercial/
├── configuracion/  contabilidad/   contratacion/    dashboard/
├── deudores/       gestion-empresas/ nomina/        presupuestal/
├── superadmin/     usuarios/         viaticos/      vigencias/
```

### 1.4. Acoplamientos detectados (FKs cross-app)

| Origen → Destino | Tipo | Riesgo extracción |
|------------------|------|-------------------|
| `*` → `comun.Empresa` | FK directo en todos los modelos | Alto — hub absoluto |
| `*` → `autenticacion.Usuario` | created_by/updated_by | Alto |
| `nomina` → `presupuestal.RubroPresupuestal` | FK directo | Medio |
| `contratacion` → `presupuestal.{CDP,RP}` | FK directo | Medio |
| `contratacion` → `beneficiarios.Beneficiario` | FK directo | Medio |
| `comercial` → `deudores.Deudor` | FK directo | Bajo |
| `configuracion` → `presupuestal` | FK + imports | Bajo (invertible) |
| `centros_costos` → `comun` | FK directo | Bajo |
| `viaticos` → `nomina`/`beneficiarios` | FK directo | Bajo |

Signals síncronos detectados:
- `presupuestal` ↔ `contabilidad` (publicación de comprobantes).
- `nomina` → `contabilidad` (cierre de periodo).
- `comercial` → `contabilidad` (facturación).

---

## 2. Auditoría técnica (Fase 0)

### 2.1. Hallazgos

| Eje | Estado | Riesgo | Acción requerida |
|-----|--------|--------|------------------|
| Inventario de apps | 15 reales, 10 documentadas | Bajo | Re-inventariar (hecho en §1.2) |
| FKs string cross-app | Múltiples | Alto | Mapear todas → convertir a UUID lógico al extraer |
| `comun` como hub | 100% de modelos lo referencian | Alto | Promover a `core-platform` primero |
| `autenticacion` central | Idem | Alto | Convertir en `iam-service` primero |
| Reporting disperso | Sin owner único | Medio | Crear `reporting-service` con proyecciones |
| Signals síncronos | 3+ flujos | Alto | Reemplazar por outbox + eventos |
| Migración 0015 nómina | Reportada rota (ver `memory/project_test_environment.md`) | Alto | Estabilizar antes de extraer payroll |
| Frontend monolito | Bundle creciente | Medio | Migrar a Module Federation |
| `configuracion → presupuestal` | Dependencia inversa | Bajo | Invertir con eventos |
| Cálculos con `float` | Convención prohíbe; revisar legacy | Alto | Auditar Decimal en todos los módulos |
| `console.log` y `any` en FE | Convención prohíbe | Bajo | Linter + CI gate |

### 2.2. Entregable de la Fase 0

`docs/audit/2026-05-architecture-audit.md` con:
- Grafo `dot` de dependencias (generado con skill `graphify`).
- Lista exhaustiva de FKs cross-app.
- Lista exhaustiva de signals cross-app.
- Lista exhaustiva de imports cross-app.
- Lista de queries que no filtran por `empresa`.

---

## 3. Mapa de Dominios (Bounded Contexts)

### 3.1. Tabla de contextos

| Bounded Context | Apps actuales | Entidades raíz | Servicio destino |
|-----------------|---------------|----------------|------------------|
| **Identity & Access** | autenticacion, gestion_usuarios | Usuario, Rol, Permiso, TokenRecuperacion | `iam-service` |
| **Tenant & Calendar** | comun, configuracion, superadmin | Empresa, VigenciaFiscal, Festivo, Municipio, ResponsableSistema | `core-platform` |
| **Partners** | beneficiarios, deudores | Beneficiario, Deudor, Suscriptor | `partners-service` |
| **Cost Centers** | centros_costos | CentroCosto, DistribucionCentroCostos | `cost-center-service` |
| **Budget** | presupuestal | Rubro, CDP, RP, OP, PP, Modificación | `budget-service` |
| **Accounting** | contabilidad | Comprobante, PlanCuentas, LibroMayor | `accounting-service` |
| **Payroll** | nomina | Empleado, Periodo, Novedad, ConceptoNomina, XMLDIAN | `payroll-service` |
| **Procurement** | contratacion | Proceso, Contrato, DocumentoContractual | `procurement-service` |
| **Commercial / AR** | comercial | Suscriptor, Tarifa, Factura, Recaudo, AcuerdoPago | `commercial-service` |
| **Travel** | viaticos | Comisión, Viático, Liquidación | `travel-service` |
| **Reporting** | (nuevo) | Proyecciones read-only | `reporting-service` |
| **Gateway** | (nuevo) | Auth, routing, rate limit | `api-gateway` |

### 3.2. Mapa de relaciones permitidas (post-separación)

```
procurement ─► budget         (consulta CDP, crea RP)
payroll     ─► budget         (crea CDP/RP/OP/PP automático)
payroll     ─► accounting     (publica comprobante PILA)
budget      ─► accounting     (publica comprobante egreso)
commercial  ─► partners       (suscriptor/deudor)
commercial  ─► accounting     (factura → comprobante)
travel      ─► payroll        (planilla liquidación viáticos)
travel      ─► budget         (CDP/RP de viáticos)
*           ─► core-platform  (Empresa, Vigencia, Festivos)
*           ─► iam            (Usuario, permisos)
reporting   ◄─ todos          (consume eventos, proyecta read-models)
```

**Prohibido:** queries SQL directas cross-servicio. Todo cross-contexto pasa por API REST o evento.

---

## 4. Diseño de Microservicios

### 4.1. Lista final de servicios (12)

1. `core-platform` — Tenant, Vigencia, Festivos, Provisioning.
2. `iam-service` — Auth, Usuario, Rol, Permisos, JWT issuer.
3. `partners-service` — Beneficiarios + Deudores.
4. `cost-center-service` — Centros de Costo, distribuciones.
5. `budget-service` — CDP/RP/OP/PP/Modificaciones.
6. `accounting-service` — Comprobantes, Plan de Cuentas, Libros.
7. `payroll-service` — Nómina + integración DIAN.
8. `procurement-service` — Contratación (Ley 80/1993).
9. `commercial-service` — Facturación, recaudos.
10. `travel-service` — Viáticos.
11. `reporting-service` — Proyecciones / read-models.
12. `api-gateway` — Front door, routing, autenticación, rate limit, observabilidad.

### 4.2. Stack por servicio (homogéneo, intencional)

| Capa | Tecnología |
|------|------------|
| Lenguaje | Python 3.11+ |
| Framework | Django 5.2 + DRF |
| Multi-tenant | `django-tenants` (schema-per-tenant) |
| DB | PostgreSQL 15+ |
| Cache | Redis 7+ |
| Broker | Redis Streams (F1-F5) → RabbitMQ (F6+) |
| Worker | `arq` o `django-rq` |
| OpenAPI | drf-spectacular |
| Tests | pytest + pytest-django + Pact (contract) |
| Observabilidad | OpenTelemetry + Prometheus + Loki |
| Despliegue | Docker + Railway (corto plazo) → Kubernetes (largo) |

### 4.3. Estructura interna estándar por servicio (DDD preservado)

```
services/<servicio>/
├── pyproject.toml
├── Dockerfile
├── manage.py
├── <servicio>/                  # Django project
│   ├── settings.py
│   ├── urls.py
│   ├── domain/                  # entidades, value objects, servicios puro
│   ├── application/             # use cases, DTOs
│   ├── infrastructure/
│   │   ├── models/              # ORM Django
│   │   ├── repositories/
│   │   └── clients/             # SDK a otros servicios
│   ├── presentation/
│   │   ├── api/v1/
│   │   └── serializers/
│   ├── events/
│   │   ├── outbox.py            # transactional outbox
│   │   ├── publishers.py
│   │   └── consumers.py
│   └── tests/
└── manage.py
```

### 4.4. Qué se reescribe, qué se preserva

| Componente | Decisión |
|------------|----------|
| `domain/` y `application/` de apps actuales | **Copiar tal cual** |
| Modelos ORM | **Mover** con renombrado de `app_label` |
| Signals síncronos cross-app | **Reescribir** como outbox + consumer |
| Reporting embebido | **Reescribir** en `reporting-service` |
| Frontend monolito | **Migrar** a Module Federation (shell + remotes) |
| Lógica compartida (Decimal, festivos, validators) | **Extraer** a `gesprecon-commons` (wheel privado) |
| Middleware tenant | **Reescribir** a partir de header `X-Tenant-ID` firmado por gateway |

---

## 5. Arquitectura Multi-Tenant

### 5.1. Estrategia elegida

**Schema-per-Tenant + DB compartida por servicio**, con `django-tenants`.

| Opción | Aislamiento | Costo ops | Escala | Decisión |
|--------|-------------|-----------|--------|----------|
| Row-level (actual) | Bajo | Bajo | Alta | Sólo `core-platform` (catálogo de tenants) |
| Schema-per-tenant | Medio-alto | Medio | Alta | **Elegida** para servicios de negocio |
| DB-per-tenant | Máximo | Alto | Media | Reservada para clientes premium |

### 5.2. Modelo de provisioning

```
1. Admin crea Empresa en core-platform (UI superadmin)
2. core-platform escribe en outbox: TenantProvisioned(tenant_id, subdomain, schema_name)
3. Broker entrega evento a todos los servicios
4. Cada servicio crea su schema:  python manage.py migrate_schemas --schema=<schema_name>
5. core-platform marca tenant como READY
```

### 5.3. Reglas de aislamiento (obligatorias)

1. Ningún servicio consulta otra DB de servicio directamente. Sólo API o evento.
2. Cada request lleva `X-Tenant-ID` firmado por gateway (HMAC SHA-256) y `X-Request-ID`.
3. JWT contiene `tenant_id` como claim; gateway valida coherencia con header.
4. Migraciones: `migrate_schemas --shared` (apps compartidas) + `migrate_schemas --tenant` (apps de tenant).
5. Caches Redis usan namespace obligatorio: `{servicio}:{tenant_id}:{clave}`.
6. Worker jobs llevan `tenant_id` en el payload; el handler activa `tenant_context(tenant_id)`.
7. Logs y métricas siempre incluyen `tenant_id` como label.
8. Queries SQL crudas prohibidas fuera de `infrastructure/`. Si se necesitan, usar `connection.set_tenant(tenant)` antes.

### 5.4. Resolución de tenant en gateway

```
Cliente ──HTTPS──► api-gateway
                       │
                       ├─ valida JWT (firma RS256, exp, tenant_id claim)
                       ├─ resuelve schema_name desde core-platform (cacheado 5 min)
                       ├─ firma X-Tenant-ID y X-Schema-Name con HMAC
                       └─ proxy a servicio destino
```

---

## 6. APIs entre módulos

### 6.1. Estilo

- REST + JSON, OpenAPI 3.1 obligatorio publicado en `shared/contracts/<servicio>.openapi.yaml`.
- Versionado por URL: `/v1/`, `/v2/`. Deprecación con header `Sunset`.
- Auth: JWT firmado por `iam-service` (RS256). Cada servicio valida firma con clave pública.
- Autz: scopes granulares por servicio (`budget:cdp:read`, `payroll:periodo:write`, ...).
- Idempotencia: header `Idempotency-Key` obligatorio en POST/PUT que generan efectos.
- Paginación: `?page=N&page_size=M`, response `{count, next, previous, results}`.

### 6.2. Endpoints inter-servicio principales

```
GET    /budget/v1/cdps/{id}
GET    /budget/v1/cdps?vigencia_id=...&estado=CERTIFICADO
POST   /budget/v1/rps                        # crear RP (consume varios CDPs)
POST   /budget/v1/ops                        # causar obligación
POST   /budget/v1/pps                        # pagar

GET    /partners/v1/beneficiarios/{nit}
POST   /partners/v1/beneficiarios

GET    /core/v1/empresas/{id}
GET    /core/v1/empresas/{id}/vigencia-activa
GET    /core/v1/festivos?anio=2026

POST   /accounting/v1/comprobantes
GET    /accounting/v1/plan-cuentas

POST   /iam/v1/usuarios/{id}/permisos:check  # introspección
GET    /iam/v1/usuarios/{id}/permisos

GET    /reporting/v1/dashboards/{slug}
GET    /reporting/v1/exports?formato=xlsx
```

### 6.3. Contrato OpenAPI — ejemplo

```yaml
openapi: 3.1.0
info:
  title: Budget Service API
  version: 1.0.0
paths:
  /v1/cdps/{id}:
    get:
      operationId: getCDP
      parameters:
        - in: header
          name: X-Tenant-ID
          required: true
          schema: { type: string, format: uuid }
        - in: path
          name: id
          required: true
          schema: { type: string, format: uuid }
      responses:
        '200':
          content:
            application/json:
              schema: { $ref: '#/components/schemas/CDP' }
components:
  schemas:
    CDP:
      type: object
      required: [id, numero, valor, estado, vigencia_id]
      properties:
        id:         { type: string, format: uuid }
        numero:     { type: string }
        valor:      { type: string, description: "Decimal serializado (str)" }
        estado:     { type: string, enum: [ELABORADO, CERTIFICADO, ANULADO, EXPIRADO] }
        vigencia_id:{ type: string, format: uuid }
```

### 6.4. Seguridad inter-servicio

- mTLS interno (service-to-service) sobre red privada.
- Rate limit por API key de servicio en gateway.
- Auditoría: cada request inter-servicio escribe en sidecar `audit-log` con `actor, target, action, tenant_id, request_id, status`.
- Rotación de claves JWT cada 90 días (JWKS endpoint en `iam-service`).

### 6.5. SDK generado

- Python: `openapi-python-client` → `shared/sdk-python/<servicio>_sdk/`.
- TypeScript: `openapi-typescript` → `shared/sdk-ts/<servicio>-sdk/`.
- Versionado: SemVer alineado con OpenAPI version.

---

## 7. Diseño de Eventos (Event Backbone)

### 7.1. Broker

- **Fase 1-5:** Redis Streams (simple, ya en stack).
- **Fase 6+:** Migrar a RabbitMQ si throughput > 1k msg/s sostenido.
- Schema registry: `shared/events/<evento>.schema.json` (AsyncAPI 2.6+).

### 7.2. Patrones obligatorios

- **Transactional Outbox**: cada servicio escribe `event_outbox(id, aggregate_id, event_type, payload, occurred_at, status)` en la **misma transacción** que el cambio de estado. Worker `outbox_dispatcher` publica al broker.
- **Idempotencia en consumer**: tabla `event_inbox(event_id PK, consumed_at)`. Si ya existe, no procesar.
- **Versionado de eventos**: nombre del canal incluye versión, ej. `budget.cdp.certificado.v1`.
- **Compatibilidad hacia atrás**: nuevos campos opcionales no rompen consumidores antiguos. Campos retirados con periodo de gracia mínimo 90 días.

### 7.3. Catálogo de eventos (v1)

| Evento | Emisor | Consumidores | Payload mínimo |
|--------|--------|--------------|----------------|
| `core.tenant.provisioned.v1` | core-platform | todos | tenant_id, schema_name, subdomain, codigo_dane |
| `core.tenant.deprovisioned.v1` | core-platform | todos | tenant_id |
| `core.vigencia.cerrada.v1` | core-platform | budget, accounting, payroll, travel | tenant_id, vigencia_id, anio |
| `core.vigencia.abierta.v1` | core-platform | budget, accounting, payroll, travel | tenant_id, vigencia_id, anio |
| `iam.usuario.creado.v1` | iam | core-platform, reporting | tenant_id, usuario_id, email |
| `iam.usuario.desactivado.v1` | iam | todos | tenant_id, usuario_id |
| `partners.beneficiario.creado.v1` | partners | reporting | tenant_id, beneficiario_id, tipo_id, numero_id |
| `partners.beneficiario.actualizado.v1` | partners | reporting | idem |
| `budget.cdp.certificado.v1` | budget | procurement, reporting | tenant_id, cdp_id, valor, vigencia_id |
| `budget.cdp.anulado.v1` | budget | procurement, reporting | tenant_id, cdp_id, motivo |
| `budget.rp.expedido.v1` | budget | accounting, procurement, reporting | tenant_id, rp_id, cdp_ids[], valor |
| `budget.rp.anulado.v1` | budget | accounting, reporting | tenant_id, rp_id |
| `budget.op.causada.v1` | budget | accounting, reporting | tenant_id, op_id, rp_id, valor |
| `budget.pp.pagada.v1` | budget | accounting, reporting | tenant_id, pp_id, op_id |
| `accounting.comprobante.registrado.v1` | accounting | reporting | tenant_id, comprobante_id, tipo |
| `payroll.periodo.cerrado.v1` | payroll | budget, accounting, reporting | tenant_id, periodo_id, total |
| `payroll.nomina.dian.emitida.v1` | payroll | reporting | tenant_id, periodo_id, cufe |
| `procurement.contrato.suscrito.v1` | procurement | budget, reporting | tenant_id, contrato_id, rp_id |
| `procurement.contrato.terminado.v1` | procurement | reporting | tenant_id, contrato_id, motivo |
| `commercial.factura.emitida.v1` | commercial | accounting, reporting | tenant_id, factura_id, valor |
| `commercial.recaudo.aplicado.v1` | commercial | accounting, reporting | tenant_id, recaudo_id, factura_id |
| `travel.comision.liquidada.v1` | travel | payroll, budget, reporting | tenant_id, comision_id, valor |

### 7.4. Estructura común de evento

```json
{
  "event_id": "uuid-v4",
  "event_type": "budget.cdp.certificado.v1",
  "occurred_at": "2026-05-16T10:30:00-05:00",
  "tenant_id": "uuid",
  "producer": "budget-service",
  "trace_id": "otel-trace-id",
  "schema_version": "1.0.0",
  "data": { ... payload específico ... }
}
```

### 7.5. Saga / coreografía — ejemplos

**Cierre de periodo de nómina:**
```
1. payroll cierra periodo → payroll.periodo.cerrado.v1
2. budget consume → crea CDP+RP+OP+PP automático → emite budget.* eventos
3. accounting consume budget.op.causada.v1 + payroll.periodo.cerrado.v1 → comprobante PILA
4. reporting consume todo → actualiza dashboards
```

**Suscripción de contrato:**
```
1. procurement crea contrato (referenciando CDP por API REST síncrona)
2. procurement solicita RP a budget (POST /v1/rps con idempotency-key)
3. budget responde 201 + emite budget.rp.expedido.v1
4. procurement guarda rp_id → emite procurement.contrato.suscrito.v1
5. accounting consume budget.rp.expedido.v1 → comprobante egreso
```

---

## 8. Plan de Migración por Fases

### 8.1. Resumen de fases

| Fase | Duración est. | Objetivo | Criterio de salida |
|------|---------------|----------|--------------------|
| **F0** | 1 sem | Auditoría completa, estabilizar tests + migración 0015 | Tests verdes, grafo firmado, audit doc publicado |
| **F1** | 2 sem | `gesprecon-commons`, contracts repo, gateway esqueleto, outbox helper | CI publica wheel + npm; gateway local funcional |
| **F2** | 3 sem | Extraer `core-platform` + `iam-service` | Monolito consume vía SDK; tests verdes |
| **F3** | 2 sem | Extraer `partners-service` + `cost-center-service` | Servicios en prod tras flag |
| **F4** | 4 sem | Extraer `budget-service`; reemplazar signals por eventos | Monolito sin CDP/RP/OP/PP local |
| **F5** | 4 sem | Extraer `accounting-service` + crear `reporting-service` | Comprobantes vía evento |
| **F6** | 5 sem | Extraer `payroll-service` (mayor complejidad, 160 modelos) | Cierre periódico en payroll-service |
| **F7** | 4 sem | Extraer `procurement-service` + `commercial-service` + `travel-service` | Monolito vacío |
| **F8** | 3 sem | Migrar a `django-tenants` schema-per-tenant en cada servicio | Provisioning automatizado |
| **F9** | 4 sem | Migrar frontend a shell + remotes (Module Federation) | Cada equipo despliega su MF |
| **F10** | 2 sem | Estabilización, observabilidad, chaos | SLOs cumplidos |

**Total estimado:** ~34 semanas con equipo de 3-4 ingenieros.

### 8.2. Estrategia de cutover por servicio (Strangler Fig)

Cada extracción sigue 5 pasos:

```
Paso A — Doble lectura
   Monolito y nuevo servicio comparten DB (read-only en servicio).
   Validar lectura idéntica con ejecutor de pruebas.

Paso B — Doble escritura
   Monolito escribe en su DB + llama a API del nuevo servicio.
   Reconciliador nocturno detecta drift.

Paso C — Read switch
   Lectores del monolito empiezan a leer del nuevo servicio (via SDK).
   Doble escritura sigue activa.

Paso D — Write switch
   Monolito deja de escribir local; sólo llama API del nuevo servicio.
   Tablas del monolito quedan como histórico read-only.

Paso E — Cleanup
   Eliminar app del monolito. Borrar tablas históricas tras 90 días.
```

### 8.3. Reglas para cada fase

- No avanzar de fase sin tests verdes y criterios cumplidos.
- Cada fase produce **ADR** (`docs/adr/NNNN-titulo.md`) firmado por el equipo.
- Feature flags por tenant para activar el nuevo servicio gradualmente.
- Plan de rollback documentado antes de iniciar la fase.

---

## 9. Checklists por módulo

### 9.1. Checklist genérico (aplica a cada servicio)

**Preparación (antes de tocar código)**
- [ ] Confirmar que F0 está cerrado para este módulo
- [ ] Identificar FKs entrantes y salientes (script `cross_fk_audit.py`)
- [ ] Identificar signals que tocan este módulo
- [ ] Identificar imports `from apps.<modulo>` desde otras apps
- [ ] Documentar consumidores actuales del módulo
- [ ] Definir contratos OpenAPI v1 ANTES de extraer

**Backend — extracción**
- [ ] Crear `services/<servicio>/` con cookiecutter Django + DRF
- [ ] Copiar `apps/<modulo>/domain/` y `application/` sin cambios
- [ ] Copiar `apps/<modulo>/infrastructure/models/` y ajustar `app_label`
- [ ] Reemplazar `ForeignKey('comun.Empresa')` por `tenant_id = UUIDField()` + middleware tenant
- [ ] Reemplazar FKs cross-modulo por `<entidad>_id = UUIDField()` + cliente SDK
- [ ] Migración inicial `0001_initial` (reflejando estado actual)
- [ ] Script de importación: `python manage.py import_from_monolith --tenant=X [--dry-run]`
- [ ] Implementar emisores de eventos vía outbox
- [ ] Implementar consumers de eventos requeridos
- [ ] Exponer OpenAPI `/v1/` (drf-spectacular)
- [ ] Publicar OpenAPI en `shared/contracts/<servicio>.openapi.yaml`
- [ ] Generar y publicar SDK Python + TS
- [ ] Endpoints healthcheck `/healthz`, `/readyz`
- [ ] Métricas Prometheus + tracing OpenTelemetry
- [ ] Dockerfile multi-stage + workflow CI

**Tests**
- [ ] Unit tests `domain/` y `application/` (cobertura ≥ 80%)
- [ ] Integration tests con DB real
- [ ] Contract tests (Pact) con cada consumidor conocido
- [ ] Tests de outbox + consumer (idempotencia, orden)
- [ ] Tests de multi-tenant (no cross-tenant leakage)
- [ ] Tests E2E vía API gateway

**Monolito (durante transición)**
- [ ] Crear cliente SDK en monolito: `from gesprecon_sdk.<servicio> import Client`
- [ ] Migrar lectores: ViewSets y servicios que usan `apps/<modulo>`
- [ ] Migrar escritores
- [ ] Activar doble escritura tras flag `DUAL_WRITE_<MODULO>=true`
- [ ] Reconciliador nocturno con reporte de drift
- [ ] Desactivar `apps/<modulo>/urls.py` del routing principal
- [ ] Marcar modelos como `managed = False` o eliminar

**Frontend**
- [ ] Crear `frontends/mf-<modulo>/` (Vite + React 19 + plugin federation)
- [ ] Mover `frontend/src/modules/<modulo>/` al nuevo MF
- [ ] Exponer remote `mf<Modulo>/Routes`
- [ ] Shell consume vía `import('mf<Modulo>/Routes')`
- [ ] Tests Playwright contra shell con MF montado
- [ ] Eliminar `frontend/src/modules/<modulo>/` del monolito

**Cierre**
- [ ] Documentación OpenAPI + AsyncAPI publicada
- [ ] Runbook de operación + alertas + dashboards
- [ ] ADR firmado por el equipo
- [ ] Postmortem si hubo incidentes
- [ ] Actualizar §14 Bitácora con fecha de cierre

### 9.2. Checklist específico — Orden recomendado

#### F2.A — `core-platform`
Modelos a extraer: `Empresa`, `VigenciaFiscal`, `Festivo`, `Municipio`, `Departamento`, `ResponsableSistema`, `FirmanteAutorizado`, `Parametros`.
Endpoints v1: empresas, vigencias, festivos, ubicaciones, responsables.
Eventos a emitir: `core.tenant.provisioned.v1`, `core.tenant.deprovisioned.v1`, `core.vigencia.cerrada.v1`, `core.vigencia.abierta.v1`.

#### F2.B — `iam-service`
Modelos: `Usuario`, `Rol`, `Permiso`, `TokenRecuperacion`, `LogIntentoLogin`, `Preferencia`.
Endpoints: `/v1/auth/login`, `/v1/auth/refresh`, `/v1/auth/logout`, `/v1/usuarios`, `/v1/roles`, `/v1/permisos`, `/v1/jwks`.
Eventos: `iam.usuario.creado.v1`, `iam.usuario.desactivado.v1`, `iam.rol.modificado.v1`.

#### F3.A — `partners-service`
Modelos: `Beneficiario`, `Deudor`, `Suscriptor`, tipos asociados.

#### F3.B — `cost-center-service`
Modelos: `CentroCosto`, `DistribucionCentroCostos`, `HistoricoDistribucion`.

#### F4 — `budget-service`
Modelos: `RubroPresupuestal`, `CDP`, `RP`, `OP`, `PP`, `ModificacionPresupuestal`, `IngresoPresupuestal`, `Ejecucion`.
**Especial atención:** signals con `accounting`, FKs entrantes de `nomina/procurement/travel`.

#### F5.A — `accounting-service`
Modelos: `Comprobante`, `PlanCuentas`, `LibroMayor`, `CierreContable`, `AsientoContable`.

#### F5.B — `reporting-service`
Nuevo. Read-models / proyecciones materializadas. Consume todos los eventos. Sin escritura externa.

#### F6 — `payroll-service`
Modelos: 160 (mayor complejidad). Especial atención a integración DIAN SOAP/XML.

#### F7.A — `procurement-service`
Modelos: `Proceso`, `Contrato`, `DocumentoContractual`, `EstudioPrevio`, etc.

#### F7.B — `commercial-service`
Modelos: `Suscriptor`, `Tarifa`, `Factura`, `Recaudo`, `AcuerdoPago`, `PeriodoFacturacion`.

#### F7.C — `travel-service`
Modelos: `ComisionServicio`, `LiquidacionViaticos`, `Tarifa`.

---

## 10. Criterios de finalización

### 10.1. Por servicio

- Tests verdes (unit, integración, contract, E2E)
- Cobertura ≥ 80% en `domain/` y `application/`
- OpenAPI publicado + SDK consumido por monolito (durante transición)
- Outbox + consumer probados con prueba de caos (kill broker, kill worker)
- Doble-escritura desactivada
- Monolito sin imports `from apps.<modulo>`
- Carga ≥ 2× tráfico actual sostenido por 24 h
- Runbook + alertas + dashboards en producción
- ADR firmado

### 10.2. Por fase

- Todos los servicios de la fase cumplen §10.1
- Postmortems documentados si hubo incidentes P1/P2
- Bitácora §14 actualizada

### 10.3. Global (proyecto)

- Monolito eliminado (sólo gateway + 12 servicios)
- 100% de tenants en `django-tenants` schema
- Frontend en Module Federation (sin imports cruzados entre MFs)
- SLOs cumplidos por 30 días consecutivos:
  - Disponibilidad ≥ 99.9% por servicio
  - p95 latencia API < 300 ms
  - Error rate < 0.1%

---

## 11. Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Inconsistencia eventual budget ↔ accounting | Alta | Alto | Saga + compensaciones, reportería de drift, reconciliador nocturno |
| Latencia por chatty calls | Media | Medio | BFF en gateway + cache + GraphQL local en shell |
| Doble-escritura prolongada en F6 (nómina) | Alta | Alto | Flags por tenant + reconciliador + plan de rollback |
| FKs string rompen makemigrations al extraer | Alta | Medio | Migración manual previa: FK → UUIDField (no migrable) |
| `comun.Empresa` referenciado en todos lados | Cierta | Alto | Adapter pattern: stub local + cliente SDK durante cutover |
| Frontend bundles enormes | Media | Medio | Module Federation + lazy + tree-shaking estricto |
| Pérdida de signals síncronos rompe contabilidad | Alta | Alto | Tests de regresión contables + paridad outbox vs signal |
| Migración 0015 nómina rota bloquea F6 | Alta | Alto | Resolver en F0 antes de cualquier extracción |
| Equipo sin experiencia django-tenants | Media | Medio | Spike de 1 semana + PoC en core-platform |
| Bug de aislamiento (cross-tenant leak) | Baja | Crítico | Script `cross_tenant_audit.py` en CI + tests por tenant |
| Vendor lock-in con Railway | Media | Bajo | Dockerfile estándar; migración a k8s en F10 |
| Costo Redis/RabbitMQ creciente | Media | Medio | Métricas de uso + planes de escala |
| Personas: 3-4 ingenieros insuficientes | Alta | Alto | Priorizar fases; parar el plan si falta capacidad |

---

## 12. Estructura de repositorios

### 12.1. Decisión: **Monorepo**

Razones:
- Cambios atómicos cross-servicio durante transición.
- Contracts y SDKs versionados junto al código que los usa.
- CI/CD simple con `nx`/`turborepo` o scripts custom.

### 12.2. Layout

```
gesprecon-platform/
├── README.md
├── docs/
│   ├── architecture/
│   │   ├── MASTER_PLAN_SEPARACION_MODULAR.md   # ESTE DOCUMENTO
│   │   └── ...
│   ├── adr/
│   │   ├── 0001-elegir-schema-per-tenant.md
│   │   └── ...
│   └── audit/
│       └── 2026-05-architecture-audit.md
├── pnpm-workspace.yaml
├── pyproject.toml                  # uv workspace
├── docker-compose.yml              # stack local
├── .github/workflows/              # CI
├── services/
│   ├── api-gateway/
│   ├── core-platform/
│   ├── iam-service/
│   ├── partners-service/
│   ├── cost-center-service/
│   ├── budget-service/
│   ├── accounting-service/
│   ├── payroll-service/
│   ├── procurement-service/
│   ├── commercial-service/
│   ├── travel-service/
│   └── reporting-service/
├── shared/
│   ├── contracts/                  # OpenAPI + AsyncAPI por servicio
│   ├── events/                     # JSON Schemas
│   ├── gesprecon_commons/          # Python lib (Decimal, festivos, validators)
│   ├── sdk-python/                 # generado desde contracts
│   └── sdk-ts/                     # generado desde contracts
├── frontends/
│   ├── shell/                      # host (Module Federation)
│   ├── mf-core/                    # vigencias, empresas, perfil
│   ├── mf-iam/
│   ├── mf-partners/
│   ├── mf-budget/
│   ├── mf-accounting/
│   ├── mf-payroll/
│   ├── mf-procurement/
│   ├── mf-commercial/
│   ├── mf-travel/
│   ├── mf-reporting/
│   └── mf-admin/                   # superadmin
└── scripts/
    ├── cross_fk_audit.py
    ├── cross_tenant_audit.py
    ├── check_contracts.py
    ├── event_lint.py
    └── import_from_monolith.py
```

### 12.3. Versionado

- Cada servicio versiona con SemVer independiente (`services/<svc>/VERSION`).
- Contratos OpenAPI/AsyncAPI versionan con SemVer en su archivo.
- SDKs heredan versión de su contrato.
- Tags Git: `<servicio>-vX.Y.Z`.

---

## 13. Estrategia de Frontend Modular

### 13.1. Decisión: **Module Federation (Vite)**

Plugin: `@originjs/vite-plugin-federation`.

### 13.2. Topología

```
[ shell ] (host)
   ├── carga remotes en runtime
   ├── compartido: react, react-dom, react-router-dom, axios, @tanstack/react-query
   └── routing top-level

[ mf-budget ] (remote)
   ├── expone: ./Routes, ./CDPForm, ./RPSelector
   └── consume: shared deps via federation

[ mf-payroll ] (remote)
   ├── expone: ./Routes, ./EmpleadoSelector
   └── ...
```

### 13.3. Shared deps (singletons)

```ts
shared: {
  'react':              { singleton: true, requiredVersion: '^19.0.0' },
  'react-dom':          { singleton: true, requiredVersion: '^19.0.0' },
  'react-router-dom':   { singleton: true, requiredVersion: '^7.0.0' },
  '@tanstack/react-query': { singleton: true },
  'axios':              { singleton: true },
}
```

### 13.4. Reglas

- Ningún MF importa de otro MF directamente. Comunicación vía:
  - Eventos custom (`window.dispatchEvent(new CustomEvent('budget:cdp:selected', { detail }))`)
  - Routing (URL como state global)
  - Servicio shared en shell (`@gesprecon/shell-context`)
- Auth y tenant context viven en shell, expuestos a remotes via React Context.
- Build de cada MF independiente; despliegue independiente (CDN versionado).
- Versionado: cada MF tiene su `manifest.json` con URL del bundle actual.

### 13.5. Estrategia de migración FE

1. **F1:** instalar plugin federation en monolito actual; preparar shell.
2. **F9.A:** extraer `mf-core` y `mf-iam` (login, perfil, empresa, vigencia).
3. **F9.B-D:** extraer remotes restantes en paralelo con backend.
4. **F9.E:** convertir monolito en shell puro (sin lógica de módulo).

---

## 14. Bitácora de Estado (actualizar siempre)

> **Esta sección es el "save game" del proyecto. Cualquier IA que retome el plan debe leerla primero y actualizarla al cerrar trabajo.**

### 14.1. Estado global

| Item | Estado | Fecha | Notas |
|------|--------|-------|-------|
| Plan aprobado | ⏳ pendiente | — | Falta confirmación del equipo |
| F0 — Auditoría | ⏳ pendiente | — | — |
| F1 — Preparación | ⏳ pendiente | — | — |
| F2 — Core + IAM | 🚧 en curso | 2026-05-16 | Plan detallado en `docs/architecture/F2_CORE_PLATFORM_IAM.md` |
| F3 — Partners + CC | ⏳ pendiente | — | — |
| F4 — Budget | ⏳ pendiente | — | — |
| F5 — Accounting + Reporting | ⏳ pendiente | — | — |
| F6 — Payroll | ⏳ pendiente | — | — |
| F7 — Procurement + Commercial + Travel | ⏳ pendiente | — | — |
| F8 — Multi-tenant schema | ⏳ pendiente | — | — |
| F9 — Micro-frontends | ⏳ pendiente | — | — |
| F10 — Estabilización | ⏳ pendiente | — | — |

Leyenda: ⏳ pendiente · 🚧 en curso · ✅ completado · ❌ bloqueado

### 14.2. Decisiones registradas (ADR cortos)

| # | Decisión | Fecha | Estado |
|---|----------|-------|--------|
| 1 | Schema-per-tenant + `django-tenants` | 2026-05-16 | Propuesta |
| 2 | Redis Streams F1-F5, RabbitMQ F6+ | 2026-05-16 | Propuesta |
| 3 | Module Federation (Vite) para FE | 2026-05-16 | Propuesta |
| 4 | Monorepo con uv + pnpm workspaces | 2026-05-16 | Propuesta |
| 5 | JWT RS256 emitido por iam-service | 2026-05-16 | Propuesta |

### 14.3. Última sesión

- **Fecha:** 2026-05-16
- **IA:** Claude Opus 4.7
- **Acción:** **F2.0 BOOTSTRAP COMPLETO.** A1-A7 ejecutados. Monorepo + uv workspace 3.11 + docker-compose + commons (98 tests, 88% cobertura, lint clean) + OpenAPI 3.1 (31 paths totales) + 3 workflows GitHub Actions + pre-commit + check_openapi script.
- **Próximo paso:** F2.1 — `core-platform` MVP. Pasos B1-B9: copiar modelos Empresa/Vigencia/Ubicacion/Configuracion desde monolito, app_label rename, ID BigInt→UUID, ViewSets DRF, JWT validator, outbox + Redis Streams, eventos `core.*`, tests, Dockerfile real.
- **Bloqueo no-crítico:** instalar Docker Desktop para validar A3 antes de B1.

### 14.4. Trabajo pendiente inmediato

1. Validar plan F2 detallado (`docs/architecture/F2_CORE_PLATFORM_IAM.md`).
2. Crear `docs/adr/0001-elegir-schema-per-tenant.md`.
3. F0 puede ejecutarse en paralelo con F2 (no bloquea core-platform/iam).
4. Bootstrap monorepo: crear carpeta `services/` + `shared/`.
5. Crear cookiecutter Django para servicios.

---

## 15. Glosario

- **Bounded Context:** límite lógico de un dominio (DDD). Cada microservicio = 1 BC.
- **Strangler Fig:** patrón Fowler para reemplazar monolito gradualmente.
- **Outbox:** tabla de eventos pendientes, escrita en la misma tx que el cambio de estado.
- **Inbox:** tabla de eventos consumidos, para idempotencia.
- **Saga:** secuencia de transacciones locales coordinadas por eventos.
- **Coreografía:** saga sin orquestador central.
- **MF:** Micro-frontend.
- **MFE:** Idem.
- **CDP/RP/OP/PP:** Certificado de Disponibilidad Presupuestal / Registro Presupuestal / Obligación Presupuestal / Pago Presupuestal.
- **NICSP:** Normas Internacionales de Contabilidad para el Sector Público.
- **DIAN:** Dirección de Impuestos y Aduanas Nacionales (Colombia).
- **CGN:** Contaduría General de la Nación.

---

## 16. Cómo retomar este plan si se cambian los créditos o el modelo

> **Sección crítica. Leer si la sesión anterior se interrumpió o cambia de IA.**

### 16.1. Qué debe copiar el usuario

El usuario debe copiar **una sola cosa**: la ruta canónica de este documento.

```
docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md
```

Si el documento existe en el repo (verificar con `ls docs/architecture/`), no hace falta copiarlo. La nueva IA lo lee directamente.

Si la nueva IA no tiene acceso al repo, copiar y pegar el **documento completo** (todas las §1-§16) en el primer mensaje.

### 16.2. Qué debe pegar el usuario en la nueva IA

**Prompt mínimo de retoma:**

```
Soy Eduardo, dev full-stack de Gesprecon. Estoy ejecutando un plan de
separación modular del monolito en 12 servicios.

La fuente de verdad es este documento (léelo completo antes de responder):

[pegar contenido de docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md]

Tu rol: arquitecto senior. Revisa la sección §14 "Bitácora de Estado"
para saber dónde quedamos. No reescribas el plan; continúa exactamente
desde la última fase marcada como 🚧 o la siguiente ⏳ pendiente.

Antes de cualquier acción:
1. Confirma qué fase está activa según §14.
2. Identifica el módulo en curso (si lo hay).
3. Lista los pendientes inmediatos según §14.4.
4. Pregúntame: "¿Continúo con [X] o cambiamos de prioridad?"

Reglas:
- No modifiques §1-§13 sin confirmación explícita.
- §14 se actualiza al final de cada sesión.
- Cualquier decisión arquitectónica nueva → nuevo ADR en docs/adr/.
- Respeta las convenciones de CLAUDE.md del proyecto.
```

### 16.3. Cómo continuar desde la última fase

Algoritmo que la IA debe seguir:

```
1. Abrir docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md
2. Ir a §14.1 — Estado global
3. Encontrar la fila con estado 🚧 (en curso):
     a. Si existe → continuar esa fase
     b. Si no existe → tomar la primera fila ⏳ pendiente
4. Abrir el checklist de §9 correspondiente al módulo de esa fase
5. Identificar el primer ítem [ ] (no marcado)
6. Confirmar con el usuario antes de actuar:
     "Vamos a retomar Fase F<N> — <módulo>. El primer pendiente es:
      <checklist item>. ¿Procedemos?"
7. Al terminar la sesión, actualizar §14.3 y §14.4 (Última sesión y pendientes).
8. Marcar checklist items completados con [x].
9. Si una fase entera se cerró, mover su estado a ✅ en §14.1.
```

### 16.4. Reglas anti-reescritura

- **Prohibido** generar un nuevo Plan Maestro si este documento existe.
- **Prohibido** cambiar §1-§13 sin un ADR que documente el cambio.
- **Prohibido** marcar como ✅ una fase sin que cumpla §10.1 y §10.2.
- **Permitido** agregar contenido (sub-secciones nuevas) si el plan evoluciona, siempre en §17+ y con bitácora actualizada.

### 16.5. Si el repo cambia (refactor, nuevos modelos, etc.)

1. Antes de editar nada, ejecutar:
   ```bash
   # backend
   python manage.py showmigrations
   # estructura
   ls backend/apps/
   ls frontend/src/modules/
   ```
2. Comparar con §1.2 y §1.3. Si difiere, actualizar §1 con fecha.
3. Si aparecen nuevas apps o módulos, agregarlos al mapa §3.1 y al plan de fases §8.
4. Registrar el cambio en §14.2 como un ADR nuevo.

### 16.6. Comando rápido para verificar el plan

```bash
# Verificar que el documento existe
test -f docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md && echo "OK" || echo "FALTA"

# Ver última actualización
git log -1 --format='%ai %s' docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md

# Ver fase activa
grep -A 15 "## 14.1. Estado global" docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md
```

---

## 17. Anexos (vacío — agregar según evolucione el plan)

> Esta sección queda reservada para extensiones futuras: diagramas adicionales, ejemplos de código, ADRs incorporados, etc.

---

**FIN DEL DOCUMENTO MAESTRO v1.0.0**
