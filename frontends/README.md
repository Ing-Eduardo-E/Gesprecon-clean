# frontends/

Micro-frontends de Gesprecon (Module Federation con Vite).

Plugin: `@originjs/vite-plugin-federation`.

## Topología

- `shell/` — host (carga remotes en runtime, expone auth context, routing top-level)
- `mf-*/` — remotes (un módulo de negocio por MF)

## Inventario

| MF | Bounded Context | Fase | Estado |
|----|-----------------|------|--------|
| `shell` | Host, layout, routing | F2 / F9 | 🚧 (placeholder) |
| `mf-core` | Empresas, vigencias, perfil | F2 / F9 | 🚧 |
| `mf-iam` | Login, usuarios, roles | F2 / F9 | 🚧 |
| `mf-partners` | Beneficiarios, deudores | F9 | ⏳ |
| `mf-budget` | CDP/RP/OP/PP | F9 | ⏳ |
| `mf-accounting` | Comprobantes, plan de cuentas | F9 | ⏳ |
| `mf-payroll` | Nómina | F9 | ⏳ |
| `mf-procurement` | Contratación | F9 | ⏳ |
| `mf-commercial` | Facturación, recaudos | F9 | ⏳ |
| `mf-travel` | Viáticos | F9 | ⏳ |
| `mf-reporting` | Dashboards | F9 | ⏳ |
| `mf-admin` | Superadmin | F9 | ⏳ |

## Reglas

- Ningún MF importa otro MF directo. Comunicación: eventos custom, routing, contexto shell.
- Shared singletons: `react`, `react-dom`, `react-router-dom`, `@tanstack/react-query`, `axios`.
- Auth/tenant context vive en shell.
- Build/despliegue independiente por MF (CDN versionado + manifest.json).

Plan: `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md` §13.
