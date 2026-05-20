# api-gateway

Front door del ecosistema Gesprecon. Routing, autenticación JWT, rate limit, observabilidad.

**Fase:** F2.0 — esqueleto mínimo. Endurecimiento en F10.
**Estado:** 🚧 placeholder
**Stack tentativo:** Traefik v3 (o Nginx con scripts Lua si requiere lógica custom)

## Responsabilidades

1. TLS termination
2. Validar JWT firmado por `iam-service` (verifica con JWKS público)
3. Resolver `tenant_id` desde JWT → firmar header `X-Tenant-ID` con HMAC SHA-256
4. Inyectar `X-Request-ID` (trazabilidad)
5. Rate limiting por endpoint
6. Routing a servicios:
   - `/api/iam/*`     → iam-service
   - `/api/core/*`    → core-platform
   - `/api/partners/*` → partners-service (F3+)
   - `/api/budget/*`  → budget-service (F4+)
   - ...
7. Métricas Prometheus + traces OpenTelemetry
8. Audit log a sidecar `audit-log`

## Reglas

- mTLS interno (gateway ↔ servicio).
- Gateway nunca habla con DB directamente.
- Cualquier servicio que reciba request **debe** validar `X-Tenant-ID` y compararlo con claim `tenant_id` del JWT.

## Endpoints públicos (placeholder)

| Path externo | Servicio destino | Auth |
|--------------|------------------|------|
| `POST /api/iam/v1/auth/login` | iam-service | público |
| `POST /api/iam/v1/auth/refresh` | iam-service | refresh cookie |
| `GET  /api/iam/v1/jwks` | iam-service | público |
| `GET  /api/core/v1/empresas/*` | core-platform | JWT |
| `*` | servicio según prefijo | JWT |
| `GET /healthz` | gateway | público |

## Próximos pasos

1. A3 — `docker-compose.yml` con Traefik
2. Configurar routes mínimas a core-platform + iam-service
3. Validador JWT con cache JWKS
4. Endurecimiento en F10.
