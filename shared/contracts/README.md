# shared/contracts

Fuente de verdad de las APIs entre servicios.

## Convención

- OpenAPI 3.1 (REST) → `<servicio>.openapi.yaml`
- AsyncAPI 2.6+ (eventos) → `<servicio>.asyncapi.yaml`
- Versionado: SemVer en el campo `info.version` del propio archivo
- Cambios breaking → bump `major` + bump versión URL `/v1/` → `/v2/`

## Inventario

| Archivo | Servicio | Versión | Estado |
|---------|----------|---------|--------|
| `core-platform.openapi.yaml` | core-platform | 0.1.0 | 🚧 esqueleto |
| `core-platform.asyncapi.yaml` | core-platform | 0.1.0 | 🚧 esqueleto |
| `iam-service.openapi.yaml` | iam-service | 0.1.0 | 🚧 esqueleto |
| `iam-service.asyncapi.yaml` | iam-service | 0.1.0 | 🚧 esqueleto |
| `partners-service.openapi.yaml` | partners-service | — | ⏳ F3 |
| `budget-service.openapi.yaml` | budget-service | — | ⏳ F4 |
| ... | ... | ... | ⏳ |

## Validación

```powershell
# Lint OpenAPI
pnpm exec @redocly/cli lint shared/contracts/core-platform.openapi.yaml

# Lint AsyncAPI
pnpm exec @asyncapi/cli validate shared/contracts/core-platform.asyncapi.yaml
```

Script de CI: `scripts/check_contracts.py` (valida que el código de cada servicio cumple su OpenAPI).
