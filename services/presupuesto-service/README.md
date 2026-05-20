# presupuesto-service

Microservicio del dominio presupuestal colombiano (Decreto 111/1996).

- Rubros + Clasificadores
- Ingresos + Gastos
- Flujo CDP → RP → OP → PP
- Modificaciones (adición, reducción, traslado)
- Multi-tenant por `tenant_id` (UUID libre, fuente: iam-service).
- JWT RS256 validado contra JWKS de iam-service.
- Outbox + Redis Streams para eventos `presupuesto.*`.
- Consumer cross-servicio (`iam.tenant.updated.v1`, `core.user.updated.v1`, `core.user.deleted.v1`).

## Comandos

```bash
uv sync --package presupuesto-service
uv run --package presupuesto-service python manage.py migrate
uv run --package presupuesto-service python -m pytest tests
```
