# gesprecon-commons

Librería Python compartida entre servicios y monolito. Sin dependencias a Django (solo `decimal`, `datetime`, `pydantic`).

**Versionado:** SemVer. Publicada como wheel privado (`pyproject.toml` con `build-backend = "hatchling.build"`).

## Contenido planeado

| Módulo | Origen monolito | Propósito |
|--------|-----------------|-----------|
| `decimal_helpers.py` | dispersa | Conversión segura `str↔Decimal`, `quantize` ROUND_HALF_UP, `CENTAVO = Decimal('0.01')` |
| `festivos_colombianos.py` | `apps/comun/utils/festivos_colombianos.py` | 18 festivos: 6 fijos + 7 trasladables (Ley 51/1983) + 5 móviles (Pascua Computus) |
| `dias_laborales.py` | `apps/comun/utils/dias_laborales.py` | Cálculo de días hábiles, próximo día hábil |
| `fecha_habil_validator.py` | `apps/comun/validators/fecha_habil_validator.py` | Validador puro (DRF lo envuelve en su servicio) |
| `identificacion.py` | `apps/comun/utils/` | Tipos de identificación colombianos (CC, TI, NIT con DV, etc.) |
| `outbox.py` | nuevo | Base abstracta `OutboxEvent` + helper `emit()` para transactional outbox |
| `tenant_context.py` | `apps/comun/middleware/tenant_middleware.py` | `tenant_context(tenant_id)` context manager para activar tenant en workers |
| `event_envelope.py` | nuevo | Sobre estándar de eventos (event_id, occurred_at, tenant_id, producer, trace_id, schema_version) |

## Reglas

- Sin imports de Django excepto en módulos marcados `_django.py` (opcionales).
- Tests exhaustivos: festivos colombianos cubre 100+ casos históricos.
- Sin lógica de presentación (formateo de pesos en frontend usa esto sólo como base numérica).

## Uso desde servicio

```python
from gesprecon_commons.festivos_colombianos import es_festivo, festivos_anio
from gesprecon_commons.decimal_helpers import CENTAVO, to_decimal, redondear

if es_festivo(fecha):
    ...

valor = redondear(to_decimal(payload['valor']))
```

## Próximos pasos

1. A4 — Mover código desde monolito.
2. `pyproject.toml` + tests + CI.
3. Publicar en wheel local (mismo pypi privado que servicios).
