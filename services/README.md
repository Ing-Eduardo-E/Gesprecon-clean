# services/

Microservicios independientes de Gesprecon (F2+).

Cada subcarpeta es un servicio Django + DRF autocontenido (proyecto, Dockerfile, pyproject.toml, tests).

## Inventario

| Servicio | Bounded Context | Fase | Estado |
|----------|-----------------|------|--------|
| `api-gateway` | Front door, routing, auth, rate limit | F2.0 | 🚧 |
| `core-platform` | Tenant, Vigencia, Festivos, Provisioning | F2.1 | 🚧 |
| `iam-service` | Usuario, Rol, Permisos, JWT issuer | F2.2 | 🚧 |
| `partners-service` | Beneficiarios + Deudores | F3 | ⏳ |
| `cost-center-service` | Centros de costo | F3 | ⏳ |
| `budget-service` | CDP/RP/OP/PP | F4 | ⏳ |
| `accounting-service` | Comprobantes, libros | F5 | ⏳ |
| `reporting-service` | Read-models / proyecciones | F5 | ⏳ |
| `payroll-service` | Nómina + DIAN | F6 | ⏳ |
| `procurement-service` | Contratación | F7 | ⏳ |
| `commercial-service` | Facturación, recaudos | F7 | ⏳ |
| `travel-service` | Viáticos | F7 | ⏳ |

## Reglas

- Ningún servicio consulta otra DB de servicio directamente. Sólo API REST o evento.
- Multi-tenant: header `X-Tenant-ID` firmado por gateway.
- Auth: JWT RS256 emitido por `iam-service`, verificado por JWKS público.
- Eventos: outbox pattern + Redis Streams (F1-F5) → RabbitMQ (F6+).
- Plan padre: `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md`.
- Plan F2: `docs/architecture/F2_CORE_PLATFORM_IAM.md`.
