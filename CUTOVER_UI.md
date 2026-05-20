# CUTOVER_UI.md — F-Frontend Cutover Strategy

> **Versión:** 1.0.0  
> **Referencia:** `docs/F_FRONTEND_ARQUITECTURA.md` §7, §17, §18  
> **Archivos modificados/creados en este cutover:**
> - `docker/traefik/dynamic.yml` — middlewares + redirects legacy
> - `docker-compose.ui.yml` — stack 5 SPAs
> - `docker/scripts/rollback.sh` — rollback automatizado
> - `docs/postmortems/` — carpeta de postmortems (creada por el script)

---

## 1. Resumen

Extraemos **5 módulos** del frontend monolítico (`frontend/`) a SPAs independientes
siguiendo el patrón **Strangler Fig** (§7.1). Cada SPA:

- Tiene su propio dominio: `<módulo>.<tenant>.gesprecon.local`
- Comparte la red Docker `gesprecon_net` con los backends existentes
- Expone `/health` → `200 "ok\n"` (nginx, sin logs)
- Recibe los headers de observabilidad sin filtrado por parte de Traefik

El **monolito residual** (`app.<tenant>.gesprecon.local`) sigue sirviendo los módulos
que aún no se han extraído: contratación, reportes, auditoría, configuración,
vigencias, beneficiarios, etc.

---

## 2. Módulos extraídos

| Módulo | F-Frontend | SPA | Status |
|--------|-----------|-----|--------|
| Comercial (facturación) | F-Frontend.1 | `comercial-ui` | ✅ completo |
| DIAN nómina electrónica | F-Frontend.2 | `dian-ui` | ✅ completo |
| Contabilidad | F-Frontend.3 | `contabilidad-ui` | ✅ completo |
| Presupuestal | F-Frontend.4 | `presupuesto-ui` | ✅ completo |
| Nómina | F-Frontend.5 | `nomina-ui` | ✅ completo |

---

## 3. Tabla de dominios

| SPA | Dev local | Producción (wildcard tenant) |
|-----|-----------|------------------------------|
| comercial-ui | `comercial.gesprecon.localhost` | `comercial.<tenant>.gesprecon.local` |
| presupuesto-ui | `presupuesto.gesprecon.localhost` | `presupuesto.<tenant>.gesprecon.local` |
| nomina-ui | `nomina.gesprecon.localhost` | `nomina.<tenant>.gesprecon.local` |
| contabilidad-ui | `contabilidad.gesprecon.localhost` | `contabilidad.<tenant>.gesprecon.local` |
| dian-ui | `dian.gesprecon.localhost` | `dian.<tenant>.gesprecon.local` |
| Monolito residual | `app.gesprecon.localhost` | `app.<tenant>.gesprecon.local` |
| Backend API | `core.gesprecon.localhost` | `core.<tenant>.gesprecon.local` |
| IAM | `iam.gesprecon.localhost` | `iam.<tenant>.gesprecon.local` |

---

## 4. Traefik — arquitectura de routing

```
Internet
    │
 Traefik (entrypoint :80)
    │
    ├─ HostRegexp(`comercial\.[^.]+\.gesprecon\.local`)  → comercial-ui:80
    ├─ HostRegexp(`presupuesto\.[^.]+\.gesprecon\.local`) → presupuesto-ui:80
    ├─ HostRegexp(`nomina\.[^.]+\.gesprecon\.local`)      → nomina-ui:80
    ├─ HostRegexp(`contabilidad\.[^.]+\.gesprecon\.local`)→ contabilidad-ui:80
    ├─ HostRegexp(`dian\.[^.]+\.gesprecon\.local`)        → dian-ui:80
    │
    ├─ [priority 200] HostRegexp(app.*) + PathPrefix(/comercial)   → 301 comercial.*
    ├─ [priority 200] HostRegexp(app.*) + PathPrefix(/presupuesto) → 301 presupuesto.*
    ├─ [priority 200] HostRegexp(app.*) + PathPrefix(/nomina)      → 301 nomina.*
    ├─ [priority 200] HostRegexp(app.*) + PathPrefix(/contabilidad)→ 301 contabilidad.*
    ├─ [priority 200] HostRegexp(app.*) + PathPrefix(/dian)        → 301 dian.*
    │
    └─ app.* (resto)  → monolito (contratacion, reportes, auditoria, configuracion…)
```

**Middlewares por SPA** (todos en `@file`, definidos en `dynamic.yml`):
- `security-headers-spa` — DENY framing, nosniff, referrer policy, Permissions-Policy
- `propagate-observability-headers` — preserva `X-Correlation-ID`, `traceparent`
- `rate-limit-dev` — 1 000 req/s, burst 200 (aflojar en prod)

---

## 5. Health checks

| SPA | Endpoint | Comando Docker | Intervalo |
|-----|----------|----------------|-----------|
| comercial-ui | `GET /health` | `wget -qO- http://localhost/health` | 10 s |
| presupuesto-ui | `GET /health` | `wget -qO- http://localhost/health` | 10 s |
| nomina-ui | `GET /health` | `wget -qO- http://localhost/health` | 10 s |
| contabilidad-ui | `GET /health` | `wget -qO- http://localhost/health` | 10 s |
| dian-ui | `GET /health` | `wget -qO- http://localhost/health` | 10 s |

Traefik también aplica `loadbalancer.healthcheck.path: /health` — si el health falla,
Traefik saca la instancia de la rotación antes de declarar el servicio degradado.

---

## 6. Redirects legacy (monolito → SPAs)

Válidos **90 días** post-cutover (§7.11.1). Desactivar pasado ese plazo comentando
los middlewares y routers en `docker/traefik/dynamic.yml`.

| Origen (monolito) | Destino (SPA) | Tipo |
|-------------------|---------------|------|
| `app.<tenant>/comercial[/…]` | `comercial.<tenant>[/…]` | 301 permanente |
| `app.<tenant>/presupuesto[/…]` | `presupuesto.<tenant>[/…]` | 301 permanente |
| `app.<tenant>/nomina[/…]` | `nomina.<tenant>[/…]` | 301 permanente |
| `app.<tenant>/contabilidad[/…]` | `contabilidad.<tenant>[/…]` | 301 permanente |
| `app.<tenant>/dian[/…]` | `dian.<tenant>[/…]` | 301 permanente |

**Módulos que permanecen en el monolito** (sin redirect, no tocar):
`/contratacion`, `/reportes`, `/auditoria`, `/configuracion`, `/vigencias`,
`/beneficiarios`, `/centros-costos`, `/deudores`, `/gestion-usuarios`

---

## 7. Observabilidad — headers propagados

| Header | Dirección | Generado por | Propósito |
|--------|-----------|--------------|-----------|
| `X-Tenant-ID` | Request → Backend | Interceptor Axios | Identificación de tenant |
| `X-Correlation-ID` | Request → Backend | Interceptor Axios / SPA | Correlación de trazas |
| `traceparent` | Request → Backend | Interceptor Axios (W3C) | Distributed tracing |
| `X-Request-ID` | Request → Backend | Middleware Traefik | Trazabilidad por hop |

Traefik NO filtra estos headers (`propagate-observability-headers` los preserva
incluso si llegan vacíos). El backend es responsable de propagarlos en sus logs.

---

## 8. Arranque del stack

### Dev local (primera vez)
```bash
# 1. Asegurar que la red existe
docker network create gesprecon_net 2>/dev/null || true

# 2. Arrancar todo
docker compose -f docker-compose.yml \
               -f docker-compose.override.yml \
               -f docker-compose.ui.yml \
               up -d

# 3. Verificar health de las SPAs
docker compose -f docker-compose.yml -f docker-compose.ui.yml ps
```

### Solo SPAs (si el stack base ya está corriendo)
```bash
docker compose -f docker-compose.ui.yml up -d
```

### Verificación de routing Traefik
```bash
# Dashboard (dev)
open http://localhost:8080/dashboard/

# Smoke test en dev
curl -I http://comercial.gesprecon.localhost/health
curl -I http://presupuesto.gesprecon.localhost/health
curl -I http://nomina.gesprecon.localhost/health
curl -I http://contabilidad.gesprecon.localhost/health
curl -I http://dian.gesprecon.localhost/health
```

---

## 9. Dual-deploy con pesos (rollout gradual) — §7.12

Para un rollout controlado, declarar el servicio `weighted` en `dynamic.yml`:

```yaml
# Ejemplo para contabilidad-ui (reemplazar en cada paso de lanzamiento)
http:
  services:
    contabilidad-bridge:
      weighted:
        services:
          - name: monolito-contabilidad@docker
            weight: 90          # reducir: 90→75→50→20→0
          - name: contabilidad-ui@docker
            weight: 10          # aumentar: 10→25→50→80→100
```

**Calendario recomendado (1 día por paso):**

| Día | Peso SPA | Peso monolito | Trigger parada |
|-----|----------|---------------|----------------|
| D+0 | 10% | 90% | cualquier alerta |
| D+1 | 25% | 75% | error rate > 0.5% |
| D+2 | 50% | 50% | smoke E2E 2× fallo |
| D+3 | 80% | 20% | LCP > +50% baseline |
| D+4 | 100% | 0% | — |

Aplicar el cambio de peso con:
```bash
# Editar el weight en docker/traefik/dynamic.yml
# (Traefik lo recarga en caliente al ser `watch: true`)
docker compose up -d traefik   # solo si el reload no se aplica solo
```

---

## 10. Canary por header (alternativa al dual-deploy) — §7.13

Agregar en `dynamic.yml` un router de mayor prioridad que sirva la SPA solo
cuando llega el header `X-Canary`:

```yaml
http:
  routers:
    contabilidad-ui-canary:
      rule: "HostRegexp(`app\\.[^.]+\\.gesprecon\\.local`) && PathPrefix(`/contabilidad`) && Headers(`X-Canary`, `gesprecon-test`)"
      priority: 300             # > 200 (redirect legacy) > 50 (SPA stable)
      middlewares: [security-headers-spa@file, propagate-observability-headers@file]
      service: contabilidad-ui
      entryPoints: [web]
```

Luego probar con:
```bash
curl -H "X-Canary: gesprecon-test" http://app.acme.gesprecon.local/contabilidad/
```

---

## 11. Rollback

### 11.1 Rollback parcial (un módulo) — objetivo < 5 min

```bash
# Opción A: script automatizado
./docker/scripts/rollback.sh \
  --service nomina-ui \
  --to v2.3.1 \
  --reason "p1-bug-calculo-horas-extras"

# Opción B: manual
# 1. Editar docker/traefik/dynamic.yml — comentar el router legacy-<módulo>
# 2. docker compose restart traefik
# 3. Verificar: curl -I http://app.acme.gesprecon.local/nomina/
```

### 11.2 Rollback total (todos los módulos) — objetivo < 15 min

```bash
# 1. Detener todas las SPAs
docker compose -f docker-compose.ui.yml down

# 2. Comentar TODOS los routers legacy-* en docker/traefik/dynamic.yml:
#    legacy-comercial, legacy-presupuesto, legacy-nomina,
#    legacy-contabilidad, legacy-dian

# 3. Recargar Traefik
docker compose up -d traefik

# 4. Validar que el monolito vuelve a servir los módulos
curl -I http://app.acme.gesprecon.local/comercial/
curl -I http://app.acme.gesprecon.local/nomina/
```

### 11.3 Auto-rollback triggers (§18.6)

El sistema de monitoreo debe disparar rollback automático si:

| Condición | Umbral | Ventana |
|-----------|--------|---------|
| Tasa de error HTTP 5xx | > 0.5% | 5 min |
| Smoke E2E consecutivos | 2× fallo | — |
| CSP violations | > 10/min | 3 min |
| LCP degradación | > +50% baseline | 15 min |
| Saldo delta presupuestal | ≠ 0 (cualquier discrepancia) | 1 evento |
| Cross-tenant session | 1 evento | inmediato |

---

## 12. Rutas que permanecen en el monolito (no tocar)

```
/contratacion/**
/reportes/**
/auditoria/**
/configuracion/**
/vigencias/**
/beneficiarios/**
/centros-costos/**
/deudores/**
/gestion-usuarios/**
/superadmin/**
/api/**               → core-platform (backend)
/iam/**               → iam-service (backend)
```

---

## 13. Checklist de go/no-go antes de activar en producción

- [ ] `pnpm build:check` sin errores en las 5 SPAs
- [ ] `pnpm test:run` ≥ 90% pass rate
- [ ] `pnpm test:e2e` flujos críticos OK
- [ ] `docker compose ... up -d` sin errores
- [ ] Todos los `/health` responden 200
- [ ] Traefik dashboard muestra los 5 routers activos
- [ ] Smoke test de redirects legacy: `curl -L http://app.<tenant>/comercial/`
- [ ] X-Tenant-ID propagado: `curl -H 'X-Tenant-ID: acme' … | grep -i x-tenant`
- [ ] LCP baseline capturado (Web Vitals antes del cutover)
- [ ] Rollback script probado en staging

---

_Generado en: cutover F-Frontend v1.0.0 — commit feat(cutover)_
