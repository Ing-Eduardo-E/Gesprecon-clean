# procurement-service

Microservicio de Contratación Pública (Ley 80/1993, Ley 1150/2007, Decreto 1082/2015).

- Procesos, Contratos, Estudios Previos (20 secciones).
- Garantías, Modificaciones contractuales, Supervisión, Liquidación.
- Documentos versionados (SHA256), Plantillas Jinja2, Normativa, Checklist.
- IA stub (objeto/obligaciones/estudio) — chain Gemini→Groq→Mistral.
- Consume `iam.tenant.updated.v1`, `core.user.*`, `presupuesto.cdp.creado.v1`,
  `presupuesto.rp.creado.v1`.
- Emite `contratacion.*` vía outbox + Redis Streams.
