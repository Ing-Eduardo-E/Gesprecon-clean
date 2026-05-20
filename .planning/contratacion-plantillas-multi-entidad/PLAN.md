# Plan — Módulo Contratación multi-entidad (PUBLICA + EICE SPD)

> **Creado:** 2026-04-17
> **Objetivo del proyecto:** Transformar el módulo `apps/contratacion` en un generador de documentación contractual que sirva por igual a entidades territoriales (Alcaldía, Personería, Concejo) y a EICE de servicios públicos domiciliarios de acueducto, alcantarillado y aseo, con IA gratuita asistiendo **solo** en objeto y obligaciones, y con reutilización de procesos recurrentes (ej. contador trimestral) cambiando únicamente fechas y contratista.
> **Alcance del reporte SIA OBSERVA:** El reporte se rendirá manualmente por el usuario en la plataforma SIA. El módulo solo genera los documentos físicos que SIA exige cargar (PDF, max 4MB, 3 días hábiles). **Fuera de scope:** cargue automatizado a SIA.

---

## 1. Estado actual (inventario)

### 1.1 Plantillas HTML (21 archivos, Jinja2 + WeasyPrint)

```
application/templates/
├── base/              (3)  encabezado_pie, documento_generico, base_document
├── estudios_previos/  (4)  consultoria, obra_publica, prestacion_servicios, suministro
├── contratos/         (4)  consultoria, obra_publica, prestacion_servicios, suministro
├── actas/             (5)  inicio, suspension, reinicio, recepcion, liquidacion
├── administrativos/   (2)  acta_adjudicacion, resolucion_adjudicacion
└── modificaciones/    (2)  adicion, prorroga
```

**Problema:** hardcoded con cláusulas de Ley 80/1993, Ley 1150/2007, Decreto 1082/2015. No discriminan por `empresa.tipo` ni `empresa.subtipo_entidad`. EICE SPD contratan por **derecho privado** (Ley 142/1994 art. 31) — las plantillas actuales son inválidas legalmente para ellas.

### 1.2 Modelo `PlantillaProcesoModel`

Ya existe, multi-tenant, guarda objeto, obligaciones (JSON), plazo, forma_pago, 4 tipos de justificación. Indexado por `(empresa, tipo_contratacion, modalidad_seleccion)`.

### 1.3 UCs existentes

- `CrearProcesoDesdePlantillaUseCase` → ya funcional
- `CrearProcesoDesdeCDPUseCase` → crea proceso + estudio desde CDP
- `ClonarProcesoUseCase` → clona proceso anterior con overrides (exactamente el patrón "contador recurrente")

**Problema:** UX del frontend no expone estos flujos con claridad. El usuario no ve "crear desde plantilla" ni "clonar proceso".

### 1.4 `IAEstudioPrevioService`

Integrado con Google Gemini (`google-genai`, `GEMINI_API_KEY` en `.env`). Genera 17 campos del estudio previo. **Prompt cita solo Ley 80/1993, 1150/2007, 1082/2015** — no adapta a EICE SPD.

**Problema adicional:** el usuario quiere IA **enfocada solo en objeto y obligaciones**, no en 17 campos. Endpoint actual es demasiado pesado.

### 1.5 Modelo `Empresa` — ya tiene el dominio cubierto

```python
class SubtipoEntidad(models.TextChoices):
    # Entidades territoriales
    ALCALDIA, PERSONERIA, CONCEJO, GOBERNACION, ...
    # EICE Servicios Públicos Domiciliarios
    EICE_ACUEDUCTO, EICE_ALCANTARILLADO, EICE_ASEO, EICE_GAS,
    EICE_ENERGIA, EICE_MULTIPLE
```

Adicionalmente: `servicios` JSONField (ACUEDUCTO, ALCANTARILLADO, ASEO, …) y `tipo` (PUBLICA | EICE | …).

**Falta:** `regimen_contractual` derivado (ESTATUTO_GENERAL | DERECHO_PRIVADO_SPD | MIXTO) que las plantillas usarán para escoger clausulado y normas.

---

## 2. Objetivos concretos

| # | Objetivo | Medible por |
|---|----------|-------------|
| O1 | Plantillas HTML se adaptan automáticamente al régimen contractual de la empresa | Test: renderizar el mismo estudio previo con `empresa.tipo=PUBLICA` vs `subtipo=EICE_ACUEDUCTO` produce dos clausulados con normas distintas |
| O2 | Catálogo de normas por `(tipo_entidad, tipo_contratacion, modalidad)` editable en BD | UI admin lista normas y permite activar/desactivar |
| O3 | Endpoint IA ligero que sugiere solo **objeto del contrato** y **obligaciones del contratista** | Llamada retorna en <5s con `{objeto, obligaciones_contratista[]}` |
| O4 | Flujo UX "Desde proceso anterior" en el wizard precontractual | Usuario crea proceso nuevo seleccionando uno previo, solo llena fechas + contratista + CDP |
| O5 | Flujo UX "Desde plantilla" en el wizard precontractual | Usuario escoge plantilla de la lista de su empresa y se precarga |
| O6 | Fallback IA gratuita si Gemini agota quota (free tier 15 rpm) | Servicio intenta Groq/Mistral tras error de cuota |

---

## 3. Fases de ejecución

### Fase F — Régimen contractual y catálogo normativo

**F.1** Agregar a `Empresa`:
- Property computada `regimen_contractual` → devuelve `DERECHO_PRIVADO_SPD` si `subtipo_entidad ∈ {EICE_ACUEDUCTO, EICE_ALCANTARILLADO, EICE_ASEO, EICE_GAS, EICE_ENERGIA, EICE_MULTIPLE}`, `ESTATUTO_GENERAL` en otros casos. Sin migración, solo @property.

**F.2** Nuevo modelo `apps/contratacion/infrastructure/models/normativa_contractual_model.py`:
```python
class NormativaContractual(models.Model):
    codigo = CharField(unique=True)           # "LEY_80_1993", "LEY_142_1994_ART_31"
    titulo_corto = CharField                   # "Ley 80 de 1993"
    descripcion = TextField                    # Estatuto General Contratación
    cita_texto = TextField                     # Texto a insertar en plantillas
    regimen_contractual = CharField            # ESTATUTO_GENERAL | DERECHO_PRIVADO_SPD | AMBOS
    tipo_contratacion_aplicable = JSONField    # ["PRESTACION_SERVICIOS", ...] o ["*"]
    modalidad_aplicable = JSONField            # ["LICITACION_PUBLICA", ...] o ["*"]
    vigente = BooleanField
    orden = IntegerField                       # Para jerarquía en plantillas
```

**F.3** Management command `cargar_normativa_contractual`:
- Seed inicial con Ley 80/1993, Ley 1150/2007, Decreto 1082/2015, Ley 142/1994, Ley 689/2001, Ley 1682/2013, Decreto 1082/2015, Constitución Art. 355 (ESAL), Ley 1508/2012 (APP).

**F.4** Service `NormativaAplicableService.obtener(empresa, tipo_contratacion, modalidad) -> List[NormativaContractual]`.

### Fase G — Plantillas HTML adaptativas

**G.1** Nuevo template tag `{% normas_aplicables proceso %}` que consume `NormativaAplicableService` y renderiza bloque de citas.

**G.2** Refactor de los 4 `estudio_previo_*.html` y 4 `contrato_*.html`:
- Sección "Modalidad de selección / Régimen contractual" con bloque condicional `{% if regimen == 'DERECHO_PRIVADO_SPD' %}` cita Ley 142/1994 art. 31, Manual propio.
- Bloque de "Fundamentos legales" reemplazar hardcoded por `{% normas_aplicables %}`.
- Bloque de garantías: PUBLICA exige garantía única (Ley 80 art. 7); DERECHO_PRIVADO_SPD usa las del Manual propio.

**G.3** Context builder `documento_context_builder.py` ya existe — ampliar para exponer `regimen_contractual` + lista de normas aplicables al template.

**G.4** Tests de snapshot: renderizar mismo estudio con dos empresas (PUBLICA vs EICE_ACUEDUCTO), verificar diferencias en normas citadas.

### Fase H — IA focalizada (objeto + obligaciones)

**H.1** Nuevo servicio `IAObjetoObligacionesService.sugerir(empresa, tipo_contratacion, rol_contratista, contexto_breve) -> {objeto: str, obligaciones_contratista: List[str]}`.
- Prompt mínimo (<500 tokens) → respuesta <2k tokens.
- Modelo: `gemini-1.5-flash-latest`.
- Incluye `regimen_contractual` y `subtipo_entidad` en contexto del prompt.

**H.2** Endpoint `POST /api/contratacion/ia/sugerir-objeto-obligaciones`:
```json
{
  "tipo_contratacion": "PRESTACION_SERVICIOS",
  "rol_contratista": "Contador Público",
  "contexto_breve": "Atención mensual de la contabilidad de la EICE, reportes CGN y DIAN"
}
```
Respuesta:
```json
{
  "objeto": "Prestar servicios profesionales como contador público...",
  "obligaciones_contratista": ["...", "...", "..."]
}
```

**H.3** Frontend: botón "Sugerir con IA" junto a los dos campos; retorna al form sin guardar.

**H.4** Fallback provider-agnostic:
- Interfaz `IAProvider` (abstracta).
- `GeminiProvider`, `GroqProvider` (Llama 3 free 30rpm), `MistralProvider` (free).
- Chain-of-responsibility: primer provider disponible gana.
- Variable env `IA_PROVIDER_PRIORITY="gemini,groq,mistral"`.

### Fase I — UX reutilización procesos

**I.1** Frontend wizard precontractual: nuevo paso "Origen del proceso":
- **Desde cero** → flujo actual
- **Desde plantilla** → lista `PlantillaProcesoModel` filtrada por `empresa + activa`
- **Desde proceso anterior** → tabla de procesos recientes de la empresa con filtros

**I.2** Form "Desde proceso anterior" mínimo:
- Campos visibles: `cdp_id` (selector), `contratista_id`, `fecha_inicio`, `fecha_fin`
- Resto (objeto, obligaciones, justificaciones, plazo, forma pago) se hereda del base
- Sobre el submit llama `ClonarProcesoUseCase.execute()` que ya existe

**I.3** Form "Desde plantilla":
- Selector de plantilla + contratista + cdp
- Al cambiar la plantilla, el form pre-llena objeto/obligaciones
- Usuario puede editar antes de submitir
- Llama `CrearProcesoDesdePlantillaUseCase`

**I.4** En la lista de procesos, botón "Clonar" que inicia el flow I.2 pre-seleccionando ese proceso.

### Fase J — Testing + docs

**J.1** Tests integración:
- `test_plantillas_multi_entidad.py` — rendering diferencial PUBLICA vs EICE_ACUEDUCTO
- `test_normativa_aplicable_service.py`
- `test_ia_objeto_obligaciones.py` (con mock de Gemini)
- `test_clonar_proceso_flow.py` (endpoint E2E)

**J.2** Doc `docs/contratacion-multi-entidad.md`:
- Matriz tipos de entidad × régimen × plantillas aplicables
- Guía para agregar nuevas normas al catálogo
- Cómo usar el wizard (capturas)

---

## 4. Dependencias y riesgos

**Dep 1** — Gemini free tier es 15 rpm/1M tokens-día. Suficiente para H.1 pero el fallback H.4 es mitigación para picos.

**Dep 2** — `signals.py` en `apps/contratacion/` genera documentos automáticamente al crear proceso. Verificar que el template selector funcione sin hardcode.

**Riesgo 1** — Plantillas actuales son base legal para procesos ya ejecutados. Cualquier cambio debe mantener backward-compat al renderizar procesos históricos. **Mitigación:** versionar templates con `version` en `ContratoModel` + `documento_generado` guarda `template_usado` para trazabilidad.

**Riesgo 2** — EICE SPD manual propio varía por empresa (cada EICE puede tener su propio manual de contratación). **Mitigación:** catálogo `NormativaContractual` con flag `personalizable=True` permite que cada empresa suba el título de su manual propio.

---

## 5. Orden de ejecución recomendado

```
F.1 → F.2 → F.3 → F.4         (régimen + catálogo)
  └→ G.1 → G.2 → G.3 → G.4    (plantillas adaptativas)
  └→ H.1 → H.2 → H.3 → H.4    (IA focalizada)
  └→ I.1 → I.2 → I.3 → I.4    (UX reutilización)
          └→ J.1 → J.2        (testing + docs)
```

Fases G y H pueden correr en paralelo. I depende de H para el botón IA dentro del form.

---

## 6. Entregables para aceptación

- [ ] Migración para `NormativaContractual` + seed con ≥10 normas
- [ ] Property `Empresa.regimen_contractual` con tests unitarios
- [ ] Template tag `{% normas_aplicables %}` con tests
- [ ] 8 plantillas HTML refactorizadas (4 estudios + 4 contratos) con render diferencial
- [ ] Endpoint IA `/sugerir-objeto-obligaciones` funcional
- [ ] Provider chain con al menos 2 providers (Gemini + Groq)
- [ ] Wizard frontend con 3 orígenes funcionales
- [ ] 4 suites de tests nuevas pasando
- [ ] Doc `docs/contratacion-multi-entidad.md`

---

## 7. Instrucciones para nuevo chat

1. Leer este plan en `.planning/contratacion-plantillas-multi-entidad/PLAN.md`
2. Leer `CLAUDE.md` del proyecto y memoria en `~/.claude/projects/.../memory/`
3. Invocar skill `superpowers:writing-plans` (o `gsd:plan-phase`) para refinar y arrancar Fase F
4. Ejecutar fase por fase con commits atómicos por fase (`feat(contratacion): fase X — ...`)
5. Tras cada fase: `venv/Scripts/python.exe manage.py check` + tests relevantes
