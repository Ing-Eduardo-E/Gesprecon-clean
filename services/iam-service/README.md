# iam-service

Identity & Access Management. JWT issuer (RS256), gestión de usuarios, roles, permisos, recuperación de password.

**Fase:** F2.2 — Plan: `docs/architecture/F2_CORE_PLATFORM_IAM.md`
**Estado:** 🚧 placeholder
**Stack:** Django 5.2 + DRF + PostgreSQL + Redis (rate limit + outbox)
**Multi-tenant:** `tenant_id = UUIDField()` (no FK a core)

## Bounded context

| Subcarpeta planeada | Modelos | Origen monolito |
|--------------------|---------|-----------------|
| `usuarios/` | Usuario, PreferenciaUsuario | `apps/autenticacion/models/autenticacion/usuario.py` + `apps/autenticacion/models/preferencias_usuario.py` |
| `roles/` | Rol | `apps/autenticacion/models/autenticacion/rol.py` |
| `permisos/` | Permiso | `apps/autenticacion/models/autenticacion/permiso.py` |
| `recuperacion/` | TokenRecuperacion | `apps/autenticacion/models/autenticacion/token_recuperacion.py` |
| `auditoria/` | LogIntentoLogin | `apps/autenticacion/models/autenticacion/intento_login.py` |
| `administracion/` | helpers admin | `apps/gestion_usuarios/` |

## API v1

Ver `shared/contracts/iam-service.openapi.yaml`.

Endpoints clave:
- `POST /v1/auth/login`
- `POST /v1/auth/refresh`
- `POST /v1/auth/logout`
- `GET  /v1/jwks` (claves públicas RS256)
- `POST /v1/permisos:check` (introspección)

## JWT

```
alg:       RS256
issuer:    iam.gesprecon.local
audience:  gesprecon-api
access:    15 min
refresh:   7 días
claims:    sub, tenant_id, email, rol, scopes, iat, exp, jti, iss, aud
rotación:  90 días (JWKS expone clave actual + previa)
```

## Eventos emitidos

- `iam.usuario.creado.v1`
- `iam.usuario.actualizado.v1`
- `iam.usuario.desactivado.v1`
- `iam.password.cambiado.v1`
- `iam.rol.modificado.v1`

## Próximos pasos

1. A2 — `pyproject.toml`
2. A3 — `docker-compose`
3. C1-C4 — Copiar modelos + reemplazar FK empresa → tenant_id UUID
4. Resto: §5 F2.2 del plan F2.
