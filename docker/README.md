# docker/

Configuración del stack local de desarrollo para el monorepo Gesprecon.

**Archivos:**
- `postgres/init.sql` — crea `core_platform_db` + `iam_db` con extensión `uuid-ossp`
- `traefik/traefik.yml` — config estática (entrypoints, providers, dashboard dev)
- `traefik/dynamic.yml` — middlewares compartidos (rate limit, security headers)

El `docker-compose.yml` vive en la raíz del repo.

## Pre-requisitos

- Docker Desktop para Windows (4.30+) o Docker Engine + Compose v2 en Linux/Mac.
- Verificar: `docker --version && docker compose version`.

## Hosts locales

Agregar a `C:\Windows\System32\drivers\etc\hosts`:

```
127.0.0.1 core.gesprecon.localhost iam.gesprecon.localhost gw.gesprecon.localhost
```

(o usar `*.localhost` que en Windows 11 modernos resuelve a 127.0.0.1 automáticamente)

## Levantar el stack

```powershell
# Desde la raíz del repo
docker compose up -d

# Ver estado
docker compose ps

# Logs en vivo
docker compose logs -f core-platform iam-service

# Bajar (preserva datos)
docker compose down

# Bajar y borrar datos (CUIDADO)
docker compose down -v
```

## Endpoints de verificación

| URL | Esperado |
|-----|----------|
| `http://core.gesprecon.localhost/healthz` | `{"service":"core-platform","status":"stub","endpoint":"/healthz"}` |
| `http://iam.gesprecon.localhost/healthz` | `{"service":"iam-service","status":"stub","endpoint":"/healthz"}` |
| `http://localhost:8080/` | Traefik dashboard (dev only) |
| `http://localhost:8025/` | Mailhog UI |
| `psql postgresql://gesprecon:dev_password_change_me@localhost:5432/core_platform_db` | conexión OK |
| `redis-cli -h localhost ping` | `PONG` |

## Servicios

| Servicio | Puerto host | Puerto interno | Propósito |
|----------|-------------|----------------|-----------|
| traefik | 80, 8080 | 80, 8080 | Gateway + dashboard |
| postgres | 5432 | 5432 | DB compartida |
| redis | 6379 | 6379 | Cache + Streams |
| mailhog | 1025 (SMTP), 8025 (UI) | 1025, 8025 | SMTP dev + visor |
| core-platform | (vía Traefik) | 8000 | Stub HTTP |
| iam-service | (vía Traefik) | 8000 | Stub HTTP |

## Credenciales dev

`POSTGRES_USER=gesprecon`, `POSTGRES_PASSWORD=dev_password_change_me`.

**Cambiar antes de cualquier despliegue.** En producción usar secrets manager.

## Endurecimiento (F10)

- TLS obligatorio (Traefik con certs)
- Dashboard Traefik con auth o desactivado
- mTLS interno gateway ↔ servicios
- Plugin JWT validator de Traefik con JWKS de iam-service
- Rate limits realistas
- Logs estructurados a Loki
- Métricas Prometheus + traces OpenTelemetry
