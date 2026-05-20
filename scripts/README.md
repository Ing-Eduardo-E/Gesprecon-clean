# scripts/

Scripts de utilidad para el monorepo Gesprecon.

| Script | Propósito | Uso |
|--------|-----------|-----|
| `check_openapi.py` | Valida OpenAPI 3.1 de `shared/contracts/*.openapi.yaml` | `python scripts/check_openapi.py` |

Planeados (futuras fases):

| Script | Fase | Propósito |
|--------|------|-----------|
| `cross_fk_audit.py` | F0 | Mapear FKs cross-app en monolito |
| `cross_tenant_audit.py` | F0 | Detectar queries sin filtro `empresa` |
| `event_lint.py` | F1+ | Validar JSON Schemas de `shared/events/` |
| `import_from_monolith.py` | F2.4+ | Migrar datos del monolito al servicio (con dry-run) |
| `parity_check_f2.py` | F2.4 | Comparar counts y muestras entre monolito y servicio |

Plan padre: `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md`.
