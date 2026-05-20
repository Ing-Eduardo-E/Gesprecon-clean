# Plan de Implementación - Módulo de Contratación SIA OBSERVA
## GESPRECON - Sistema de Gestión Presupuestal y Contractual

**Fecha:** 2026-02-14  
**Versión:** 1.0  
**Fuentes:** Investigación Manus AI + Documentación existente Gesprecon + Normativa colombiana

---

## 1. CONTEXTO Y OBJETIVO

### 1.1 Objetivo Principal
Permitir que cada empresa (sujeto de control) pueda generar **TODOS los documentos** requeridos por el sistema de contratación pública colombiano, tanto para rendición en **SIA OBSERVA** como para publicación en **SECOP I/II**, mediante plantillas personalizables según la **modalidad de selección** y el **tipo de contrato**.

### 1.2 Plataformas a las que debe rendir la empresa
| Plataforma | Administrador | Propósito |
|------------|---------------|-----------|
| **SIA OBSERVA** | Auditoría General de la República | Rendición de cuentas, control fiscal |
| **SECOP I** | Colombia Compra Eficiente | Publicidad de procesos |
| **SECOP II** | Colombia Compra Eficiente | Gestión transaccional de procesos |

### 1.3 Marco Legal
- Ley 80 de 1993 (Estatuto General de Contratación)
- Ley 1150 de 2007 (Modalidades de selección)
- Decreto 1082 de 2015 (Decreto Único Reglamentario)
- Ley 1474 de 2011 (Estatuto Anticorrupción, Art. 77 Parágrafo)
- Decreto 4828 de 2008 (Garantías)
- Resolución 304 de 2021 (Documentos tipo infraestructura)

---

## 2. MODALIDADES DE SELECCIÓN

### 2.1 Modalidades y Submodalidades

| # | Modalidad | Submodalidad | Código Enum |
|---|-----------|--------------|-------------|
| 1 | Licitación Pública | - | `LICITACION_PUBLICA` |
| 2 | Selección Abreviada | Menor Cuantía | `SELECCION_ABREVIADA_MENOR_CUANTIA` |
| 3 | Selección Abreviada | Subasta Inversa | `SELECCION_ABREVIADA_SUBASTA` |
| 4 | Selección Abreviada | Acuerdo Marco de Precios | `SELECCION_ABREVIADA_ACUERDO_MARCO` |
| 5 | Concurso de Méritos | - | `CONCURSO_MERITOS` |
| 6 | Contratación Directa | Servicios Profesionales | `CONTRATACION_DIRECTA_SERVICIOS` |
| 7 | Contratación Directa | Urgencia Manifiesta | `CONTRATACION_DIRECTA_URGENCIA` |
| 8 | Contratación Directa | Conv. Interadministrativos | `CONTRATACION_DIRECTA_INTERADMIN` |
| 9 | Mínima Cuantía | - | `MINIMA_CUANTIA` |

---

## 3. MATRIZ MAESTRA DE DOCUMENTOS POR ETAPA

### 3.1 Etapa PRECONTRACTUAL (Planeación y Selección)

| # | Documento | Código Enum | LP | SA-MC | SA-SI | SA-AMP | CM | CD-SP | CD-UM | CD-IA | MinC |
|---|-----------|-------------|:--:|:-----:|:-----:|:------:|:--:|:-----:|:-----:|:-----:|:----:|
| 1 | Estudios y Documentos Previos | `ESTUDIO_PREVIO` | ✅ | ✅ | ✅ | ✅ | ✅* | ✅ | ❌** | ✅ | ✅ |
| 2 | CDP | `CDP` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 3 | Análisis del Sector | `ANALISIS_SECTOR` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ⚪ |
| 4 | Matriz de Riesgos | `MATRIZ_RIESGOS` | ✅ | ✅ | ✅ | ✅ | ✅ | ⚪ | ❌ | ⚪ | ⚪ |
| 5 | Aviso de Convocatoria | `AVISO_CONVOCATORIA` | ✅ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| 6 | Invitación Pública | `INVITACION_PUBLICA` | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| 7 | Pliego de Condiciones | `PLIEGO_CONDICIONES` | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| 8 | Términos de Referencia | `TERMINOS_REFERENCIA` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| 9 | Solicitud Cotización TVEC | `SOLICITUD_COTIZACION_TVEC` | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| 10 | Cert. Idoneidad | `CERTIFICADO_IDONEIDAD` | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| 11 | Acto Adm. Urgencia | `ACTO_URGENCIA_MANIFIESTA` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ |
| 12 | Informe de Evaluación | `INFORME_EVALUACION` | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| 13 | Acto de Adjudicación | `RESOLUCION_ADJUDICACION` | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ✅ |

**Leyenda:** ✅ = Obligatorio | ⚪ = Opcional/Recomendado | ❌ = No aplica  
\* CM: Estudio previo sin valor estimado  
\** CD-UM: El acto administrativo de urgencia reemplaza el estudio previo

### 3.2 Etapa CONTRACTUAL (Ejecución)

| # | Documento | Código Enum | Todas |
|---|-----------|-------------|:-----:|
| 1 | Contrato / Minuta Firmada | `MINUTA_CONTRATO` | ✅ |
| 2 | Registro Presupuestal (RP) | `REGISTRO_PRESUPUESTAL` | ✅ |
| 3 | Aprobación de Garantías / Pólizas | `POLIZA_GARANTIA` | ✅* |
| 4 | Acta de Inicio | `ACTA_INICIO` | ✅ |
| 5 | Informes de Supervisión | `INFORME_SUPERVISION` | ✅ |
| 6 | Acta de Recepción (Parcial/Final) | `ACTA_RECEPCION` | ⚪ |
| 7 | Acta de Suspensión | `ACTA_SUSPENSION` | ⚪ |
| 8 | Acta de Reinicio | `ACTA_REINICIO` | ⚪ |
| 9 | Adición al Contrato | `ADICION_CONTRATO` | ⚪ |
| 10 | Prórroga al Contrato | `PRORROGA_CONTRATO` | ⚪ |
| 11 | Modificación al Contrato (Otrosí) | `MODIFICACION_CONTRATO` | ⚪ |
| 12 | Cesión del Contrato | `CESION_CONTRATO` | ⚪ |
| 13 | Terminación Anticipada | `TERMINACION_ANTICIPADA` | ⚪ |

\* Urgencia Manifiesta: garantías no obligatorias

### 3.3 Etapa POSTCONTRACTUAL (Liquidación y Cierre)

| # | Documento | Código Enum | Todas |
|---|-----------|-------------|:-----:|
| 1 | Informe Final de Supervisión | `INFORME_FINAL_SUPERVISION` | ✅ |
| 2 | Acta de Liquidación | `ACTA_LIQUIDACION` | ✅ |
| 3 | Paz y Salvo | `PAZ_Y_SALVO` | ✅ |
| 4 | Acta de Cierre Expediente | `ACTA_CIERRE_EXPEDIENTE` | ✅ |

---

## 4. ESTADO ACTUAL DEL MÓDULO EN GESPRECON

### 4.1 Lo que YA existe

#### Backend:
- ✅ 8 Modelos Django (ProcesoContratacion, EstudioPrevio, Contrato, etc.)
- ✅ Enums: TipoContratacion (10), ModalidadSeleccion (5), TipoDocumentoSIA (27), estados
- ✅ API ViewSets (6), Serializers, URLs
- ✅ Use Cases: CrearContratoDesdeRP, GenerarDocumento, ExportarPDF/Word
- ✅ Servicios: DocumentoContextBuilder, TemplateRendererService, PDF/Word generators
- ⚠️ Solo 3 plantillas Jinja2:
  - `estudio_previo_prestacion_servicios.html`
  - `contrato_prestacion_servicios.html`  
  - `acta_inicio.html`

#### Frontend:
- ✅ Lista de contratos, detalle con tabs
- ✅ Wizard RP → Contrato
- ✅ Modal de generación de documentos
- ✅ Exportación HTML/Word/PDF

### 4.2 Lo que FALTA

1. **Actualizar enums** de ModalidadSeleccion (faltan submodalidades)
2. **Actualizar enums** de TipoDocumentoSIA (faltan documentos nuevos)
3. **Crear 24+ plantillas** Jinja2 para documentos restantes
4. **Matriz de documentos requeridos** por modalidad (backend logic)
5. **Sistema de checklist** por proceso
6. **Modelo PlantillaPersonalizada** para que empresas customicen
7. **Dashboard de seguimiento** del proceso contractual completo

---

## 5. PLAN DE IMPLEMENTACIÓN POR FASES

### FASE 1: Enums y Modelos Actualizados (Backend)
**Prioridad: ALTA | Esfuerzo: 2-3 horas**

1. Actualizar `ModalidadSeleccion` con submodalidades
2. Actualizar `TipoDocumentoSIA` con documentos faltantes
3. Crear modelo `MatrizDocumentosRequeridos` (qué documentos por modalidad)
4. Crear modelo `ChecklistProcesoContratacion`
5. Migraciones

### FASE 2: Plantillas de Documentos (24 restantes)
**Prioridad: ALTA | Esfuerzo: 8-12 horas**

Crear plantillas Jinja2 para cada tipo de documento:

#### Fase 2A - Precontractual (Alta prioridad)
- [ ] `analisis_sector.html`
- [ ] `matriz_riesgos.html`
- [ ] `aviso_convocatoria.html`
- [ ] `invitacion_publica.html`
- [ ] `pliego_condiciones.html`
- [ ] `certificado_idoneidad.html`
- [ ] `acto_urgencia_manifiesta.html`
- [ ] `informe_evaluacion.html`
- [ ] `resolucion_adjudicacion.html`

#### Fase 2B - Contractual (Media prioridad)
- [ ] `minuta_contrato_obra.html`
- [ ] `minuta_contrato_consultoria.html`
- [ ] `minuta_contrato_suministro.html`
- [ ] `minuta_convenio_interadministrativo.html`
- [ ] `poliza_garantia.html`
- [ ] `acta_suspension.html`
- [ ] `acta_reinicio.html`
- [ ] `informe_supervision.html`
- [ ] `acta_recepcion.html`
- [ ] `adicion_contrato.html`
- [ ] `prorroga_contrato.html`
- [ ] `modificacion_contrato.html`
- [ ] `cesion_contrato.html`
- [ ] `terminacion_anticipada.html`

#### Fase 2C - Postcontractual
- [ ] `acta_liquidacion.html`
- [ ] `paz_y_salvo.html`
- [ ] `acta_cierre_expediente.html`
- [ ] `informe_final_supervision.html`

### FASE 3: Lógica de Negocio - Matriz de Documentos
**Prioridad: ALTA | Esfuerzo: 4-6 horas**

1. Servicio `MatrizDocumentosService` → Determina qué documentos requiere cada modalidad
2. Use Case `ObtenerDocumentosRequeridos` → Para cada proceso contractual
3. Servicio `ChecklistService` → Estado de cumplimiento documental
4. Alertas de documentos pendientes

### FASE 4: Frontend - Dashboard de Proceso Contractual
**Prioridad: MEDIA | Esfuerzo: 6-8 horas**

1. Vista de proceso con línea de tiempo (Precontractual → Contractual → Postcontractual)
2. Checklist interactivo de documentos requeridos por fase
3. Estado de cumplimiento visual (porcentaje, semáforo)
4. Generación masiva de documentos

### FASE 5: Integración SIA OBSERVA
**Prioridad: MEDIA-BAJA | Esfuerzo: 8-12 horas**

1. Investigar API de SIA OBSERVA
2. Modelo de rendición de cuentas
3. Exportación de información contractual en formato SIA
4. Dashboard de cumplimiento para rendición

### FASE 6: Chatbot Asistente
**Prioridad: BAJA (futura) | Esfuerzo: 20+ horas**

1. Asistente de selección de modalidad
2. Base de conocimiento normativa (RAG)
3. Guía de proceso paso a paso

---

## 6. INFORMACIÓN REQUERIDA EN SIA OBSERVA POR CONTRATO

### Datos Generales
- Número del contrato
- Fecha de suscripción
- Objeto del contrato
- Valor del contrato
- Plazo de ejecución
- Modalidad de selección
- Identificación del contratista

### Vinculación Presupuestal
- CDP asociado
- Registro Presupuestal
- Rubro presupuestal afectado
- Fuente de financiación

### Ejecución
- Fecha de inicio
- Pagos realizados
- Adiciones (si aplica)
- Prórrogas (si aplica)
- Suspensiones (si aplica)
- Estado actual

### Documentos Soporte
- Estudios previos
- Pliego de condiciones o invitación
- Propuesta del contratista
- Acta de inicio
- Informes de supervisión
- Actas de modificación
- Acta de liquidación

---

## 7. PERFILES Y ROLES

| Perfil SIA OBSERVA | Perfil Gesprecon |
|---------------------|------------------|
| Administrador de la Entidad | Administrador |
| Responsable de Presupuesto | Tesorero / Presupuesto |
| Responsable de Contratación | Contratación |
| Consulta Pública | Lectura (externo) |

---

## 8. SIGUIENTE PASO INMEDIATO

**Comenzar con FASE 1:** Actualizar enums y crear el modelo de Matriz de Documentos.
Esto es el fundamento sobre el que se construyen las plantillas y la lógica de negocio.
