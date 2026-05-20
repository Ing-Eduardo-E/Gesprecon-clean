# Architectural Decision Records (ADRs)

Decisiones de arquitectura registradas. Formato: [MADR](https://adr.github.io/madr/) corto.

## Convención

- Archivo: `NNNN-titulo-en-kebab-case.md`
- Numeración secuencial, no se reusa.
- Estados: `Propuesto`, `Aceptado`, `Rechazado`, `Reemplazado por NNNN`, `Deprecado`.
- Cada ADR se firma con fecha + autor.

## Plantilla

```markdown
# NNNN — Título corto

- **Estado:** Propuesto
- **Fecha:** YYYY-MM-DD
- **Autor:** Eduardo + IA Claude Opus 4.7
- **Contexto:** ...
- **Decisión:** ...
- **Consecuencias:** ...
- **Alternativas consideradas:** ...
- **Referencias:** ...
```

## Índice

| # | Título | Estado | Fecha |
|---|--------|--------|-------|
| 0001 | Schema-per-tenant con django-tenants | Propuesto | 2026-05-16 |
| 0002 | Extracción core-platform + iam-service | Propuesto | 2026-05-16 |
| ... | ... | ... | ... |

## Cuándo escribir un ADR

- Elección de tecnología (broker, framework, DB).
- Cambio en límites de bounded context.
- Cambio en contrato público (API o evento) breaking.
- Cambio en estrategia multi-tenant.
- Decisión que será costosa de revertir (≥ 1 sprint).
