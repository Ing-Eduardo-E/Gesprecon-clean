# shared/

Código compartido entre servicios y monolito durante la transición.

## Subcarpetas

| Carpeta | Propósito |
|---------|-----------|
| `contracts/` | OpenAPI + AsyncAPI por servicio (fuente de verdad de las APIs) |
| `events/` | JSON Schemas de eventos del catálogo (`<evento>.schema.json`) |
| `gesprecon_commons/` | Librería Python: Decimal helpers, festivos colombianos, fecha_habil_validator, tipos de identificación |
| `sdk-python/` | SDKs Python generados desde OpenAPI (`openapi-python-client`) |
| `sdk-ts/` | SDKs TypeScript generados desde OpenAPI (`openapi-typescript`) |

## Versionado

- Cada contrato OpenAPI/AsyncAPI versionado en su archivo (SemVer).
- SDKs heredan versión del contrato.
- `gesprecon_commons` versionado con SemVer en su `pyproject.toml`.

## Generación de SDKs

```powershell
# Python
uv run openapi-python-client generate `
    --path shared/contracts/core-platform.openapi.yaml `
    --output-path shared/sdk-python/core_platform_sdk

# TypeScript
pnpm exec openapi-typescript shared/contracts/core-platform.openapi.yaml `
    -o shared/sdk-ts/core-platform-sdk/index.ts
```

Plan: `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md` §12.
