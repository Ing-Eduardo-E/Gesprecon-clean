# Módulo de Contratación - GESPRECON

Sistema completo de gestión de contratación pública para Colombia, cumpliendo con Ley 80/1993, Ley 1150/2007 y estándares de SIA OBSERVA (Contraloría General de la Nación).

## Estado del Proyecto

**Versión**: 1.1.0
**Estado**: Backend + Frontend Completados (Fases 1-7) ✅
**Última Actualización**: 2026-04-05

### Fases Completadas

- ✅ **Fase 1**: Infraestructura Base (Modelos ORM, Repositorios, Mappers)
- ✅ **Fase 2**: API REST (ViewSets, Serializers, URLs)
- ✅ **Fase 3**: Sistema de Generación de Plantillas (Jinja2, Context Builder)
- ✅ **Fase 4**: Exportación Multi-formato (PDF + Word)
- ✅ **Fase 5**: Integración con Módulo Presupuestal (RP → Contrato)
- ✅ **Fase 6**: Frontend React + TypeScript (módulo completo)
- ✅ **Fase 7**: Plantillas Jinja2 completas (13 tipos principales)

### Fases Pendientes

- ⏳ **Fase 8**: Validaciones y Refinamiento (SECOP II, notificaciones, reportes)

---

## Arquitectura

### Clean Architecture + DDD

```
apps/contratacion/
├── domain/                          # Capa de Dominio (reglas de negocio)
│   ├── entities/                   # Entidades de dominio (puras)
│   ├── enums/                      # Enumeraciones (8 enums)
│   │   ├── tipo_contratacion.py   # 10 tipos según Ley 80/1993
│   │   ├── modalidad_seleccion.py # 5 modalidades Ley 1150/2007
│   │   ├── tipo_documento_sia.py  # 27+ tipos SIA OBSERVA
│   │   └── estados.py             # EstadoProceso, EstadoContrato, etc.
│   └── validators/                 # Validadores de negocio
│
├── application/                     # Capa de Aplicación (casos de uso)
│   ├── use_cases/                  # Use Cases (4 principales)
│   │   ├── generar_documento_use_case.py
│   │   ├── exportar_pdf_use_case.py
│   │   ├── exportar_word_use_case.py
│   │   └── crear_contrato_desde_rp_use_case.py
│   ├── services/                   # Servicios de aplicación (4 servicios)
│   │   ├── documento_context_builder.py
│   │   ├── template_renderer_service.py
│   │   ├── pdf_generator_service.py
│   │   └── word_generator_service.py
│   └── templates/                  # Plantillas Jinja2 (13 tipos implementados)
│       ├── base/
│       │   ├── base_document.html
│       │   └── encabezado_pie.html
│       ├── estudios_previos/
│       │   ├── estudio_previo_prestacion_servicios.html
│       │   ├── estudio_previo_obra_publica.html
│       │   ├── estudio_previo_consultoria.html
│       │   └── estudio_previo_suministro.html
│       ├── contratos/
│       │   ├── contrato_prestacion_servicios.html
│       │   ├── contrato_obra_publica.html
│       │   ├── contrato_consultoria.html
│       │   └── contrato_suministro.html
│       ├── actas/
│       │   ├── acta_inicio.html
│       │   ├── acta_suspension.html
│       │   ├── acta_reinicio.html
│       │   └── acta_recepcion.html
│       ├── administrativos/
│       │   ├── resolucion_adjudicacion.html
│       │   └── acta_adjudicacion.html
│       └── modificaciones/
│           ├── adicion_contrato.html
│           └── prorroga_contrato.html
│
├── infrastructure/                  # Capa de Infraestructura (persistencia)
│   ├── models/                     # Modelos ORM Django (8 modelos)
│   │   ├── proceso_contratacion_model.py
│   │   ├── contrato_model.py
│   │   ├── garantia_model.py
│   │   ├── modificacion_contrato_model.py
│   │   ├── estudio_previo_model.py
│   │   ├── documento_contractual_model.py
│   │   ├── supervision_model.py
│   │   └── liquidacion_model.py
│   ├── repositories/               # Implementación de repositorios
│   └── mappers/                    # Mappers Entity ↔ Model
│
└── presentation/                    # Capa de Presentación (API)
    ├── api/
    │   ├── views/                  # ViewSets (6 ViewSets)
    │   │   ├── proceso_contratacion_viewset.py
    │   │   ├── contrato_viewset.py
    │   │   ├── garantia_viewset.py
    │   │   ├── modificacion_viewset.py
    │   │   ├── estudio_previo_viewset.py
    │   │   └── documento_contractual_viewset.py
    │   └── urls.py                 # Configuración de rutas
    └── serializers/                # Serializers DRF (7 serializers)
```

---

## Modelos de Datos

### 1. ProcesoContratacionModel
Proceso de contratación completo según modalidad de selección.

**Campos principales:**
- `numero_proceso` (unique per empresa)
- `tipo_contratacion` (TipoContratacion enum)
- `modalidad_seleccion` (ModalidadSeleccion enum)
- `estado` (EstadoProceso: EN_ESTRUCTURACION, EN_EVALUACION, etc.)
- `valor_estimado`, `plazo_estimado`

### 2. EstudioPrevioModel
Estudio previo de conveniencia y oportunidad.

**Campos principales:**
- `numero_estudio`, `objeto_estudio`
- `descripcion_necesidad`, `justificacion_tecnica/legal/economica`
- `valor_estimado`, `plazo_dias`
- `criterios_evaluacion`, `analisis_riesgos` (JSONField)
- FK: `proceso_contratacion`, `registro_presupuestal`

### 3. ContratoModel
Contrato firmado con todas las cláusulas.

**Campos principales:**
- `numero_contrato`, `objeto_contractual`
- `contratista` (FK Beneficiario), `supervisor` (FK Usuario)
- `valor_total`, `valor_adiciones`, `valor_final`
- `plazo_dias`, `fecha_suscripcion/inicio/terminacion`
- `lugar_ejecucion`, `forma_pago`
- Relaciones: `garantias`, `modificaciones`, `documentos`

### 4. DocumentoContractualModel
Documentos generados (estudios, contratos, actas).

**Campos principales:**
- `tipo_documento` (TipoDocumentoSIA: 27+ tipos)
- `numero_documento`, `nombre_documento`
- `contenido_json` (contexto de plantilla)
- `contenido_html` (HTML renderizado)
- `plantilla_usada` (path de template Jinja2)
- `version`, `es_version_actual` (versionamiento)
- `ruta_archivo` (PDF), `ruta_archivo_word` (DOCX)
- `hash_archivo` (SHA256), `publicado_sec`

### 5. GarantiaModel, ModificacionContratoModel, SupervisionModel, LiquidacionModel
Modelos complementarios para gestión contractual completa.

---

## API REST Endpoints

### Procesos de Contratación
```
GET    /api/contratacion/procesos/
POST   /api/contratacion/procesos/
GET    /api/contratacion/procesos/{id}/
PUT    /api/contratacion/procesos/{id}/
DELETE /api/contratacion/procesos/{id}/
```

### Contratos
```
GET    /api/contratacion/contratos/
POST   /api/contratacion/contratos/
GET    /api/contratacion/contratos/{id}/
PUT    /api/contratacion/contratos/{id}/
DELETE /api/contratacion/contratos/{id}/

# Acciones custom
POST   /api/contratacion/contratos/crear_desde_rp/     # Crear desde RP
GET    /api/contratacion/contratos/{id}/documentos/    # Listar documentos
```

### Estudios Previos
```
GET    /api/contratacion/estudios-previos/
POST   /api/contratacion/estudios-previos/
GET    /api/contratacion/estudios-previos/{id}/
PUT    /api/contratacion/estudios-previos/{id}/
DELETE /api/contratacion/estudios-previos/{id}/
```

### Documentos Contractuales
```
GET    /api/contratacion/documentos/
POST   /api/contratacion/documentos/
GET    /api/contratacion/documentos/{id}/
PUT    /api/contratacion/documentos/{id}/
DELETE /api/contratacion/documentos/{id}/

# Acciones custom
POST   /api/contratacion/documentos/generar/              # Generar documento
POST   /api/contratacion/documentos/{id}/exportar_pdf/    # Exportar PDF
POST   /api/contratacion/documentos/{id}/exportar_word/   # Exportar Word
GET    /api/contratacion/documentos/{id}/preview/         # Vista previa HTML
POST   /api/contratacion/documentos/{id}/nueva_version/   # Nueva versión
POST   /api/contratacion/documentos/{id}/publicar_sec/    # Publicar SEC (futuro)
```

### Garantías, Modificaciones
```
GET    /api/contratacion/garantias/
POST   /api/contratacion/garantias/
GET    /api/contratacion/modificaciones/
POST   /api/contratacion/modificaciones/
```

---

## Uso de API

### 1. Crear Contrato desde RP (Flujo Automático)

```bash
POST /api/contratacion/contratos/crear_desde_rp/
Content-Type: application/json
Authorization: Bearer {token}

{
  "rp_id": 123,
  "supervisor_id": 456,
  "datos_adicionales": {
    "plazo_dias": 180,
    "plazo_meses": 6,
    "lugar_ejecucion": "Bogotá D.C.",
    "descripcion_necesidad": "Se requiere contratar...",
    "justificacion_tecnica": "Técnicamente es necesario...",
    "justificacion_legal": "Según Ley 80/1993...",
    "justificacion_economica": "El valor es razonable..."
  },
  "generar_documentos": true
}
```

**Respuesta:**
```json
{
  "success": true,
  "message": "Contrato creado exitosamente desde RP",
  "data": {
    "contrato": {
      "id": 789,
      "numero_contrato": "CON-2025-0123",
      "estado": "BORRADOR",
      "valor_total": "4200000.00",
      ...
    },
    "proceso": {
      "id": 1,
      "numero_proceso": "PROC-2025-RP-001"
    },
    "estudio": {
      "id": 1,
      "numero_estudio": "EP-2025-RP-001"
    },
    "documentos_generados": [
      {"id": 1, "tipo": "ESTUDIO_PREVIO", "numero": "EP-2025-001"},
      {"id": 2, "tipo": "MINUTA_CONTRATO", "numero": "MIN-2025-001"}
    ]
  }
}
```

### 2. Generar Documento Específico

```bash
POST /api/contratacion/documentos/generar/
Content-Type: application/json
Authorization: Bearer {token}

{
  "tipo_documento": "ACTA_INICIO",
  "contrato_id": 789,
  "datos_adicionales": {
    "fecha_acta": "2025-12-27",
    "hora_suscripcion": "10:00 AM",
    "lugar_suscripcion": "Bogotá D.C.",
    "acuerdos_especiales": "Sin acuerdos adicionales",
    "observaciones": "Ninguna"
  }
}
```

### 3. Exportar a PDF con Marca de Agua

```bash
POST /api/contratacion/documentos/{id}/exportar_pdf/
Content-Type: application/json
Authorization: Bearer {token}

{
  "watermark": "BORRADOR",
  "save_to_storage": true
}
```

**Descarga:** `CON-2025-0123.pdf` (archivo binario)

### 4. Exportar a Word (Editable)

```bash
POST /api/contratacion/documentos/{id}/exportar_word/
Content-Type: application/json
Authorization: Bearer {token}

{
  "save_to_storage": true,
  "use_context": false
}
```

**Descarga:** `CON-2025-0123.docx` (archivo binario editable)

### 5. Vista Previa HTML

```bash
GET /api/contratacion/documentos/{id}/preview/
Authorization: Bearer {token}
```

**Respuesta:** HTML renderizado para mostrar en navegador

---

## Tipos de Documentos Soportados

### Implementados (13 tipos)

**Estudios Previos (4):**
1. `ESTUDIO_PREVIO` + Prestación de Servicios (genérico)
2. `ESTUDIO_PREVIO` + Obra Pública (Art. 32 Num. 1 Ley 80/1993, NSR-10, INVIAS)
3. `ESTUDIO_PREVIO` + Consultoría (Art. 32 Num. 2, Concurso de Méritos)
4. `ESTUDIO_PREVIO` + Suministro (Art. 32 Num. 4, Subasta Inversa / TVEC)

**Contratos (4):**
5. `CONTRATO_FIRMADO/MINUTA_CONTRATO` + Prestación de Servicios
6. `CONTRATO_FIRMADO/MINUTA_CONTRATO` + Obra Pública (anticipo, interventoría, responsabilidad integral)
7. `CONTRATO_FIRMADO/MINUTA_CONTRATO` + Consultoría (propiedad intelectual Ley 23/1982)
8. `CONTRATO_FIRMADO/MINUTA_CONTRATO` + Suministro (protocolo de aceptación, garantía técnica)

**Actas (4):**
9. `ACTA_INICIO` — Requisitos de perfeccionamiento, cronograma, garantías
10. `ACTA_SUSPENSION` — Causales, avance, términos de suspensión
11. `ACTA_REINICIO` — Antecedentes, nuevas fechas, verificación garantías
12. `ACTA_RECEPCION` — Verificación de cumplimiento, balance financiero, declaración

**Administrativos y Modificaciones (4):**
13. `RESOLUCION_ADJUDICACION` — Considerandos, parte resolutiva, cuadro comparativo
14. `ACTA_ADJUDICACION` — Comité evaluador, tabla de calificación, decisión
15. `ADICION_CONTRATO` (Otrosí) — Verificación límite 50% Art. 40, nuevo valor total
16. `PRORROGA_CONTRATO` (Otrosí) — Estado de ejecución, nuevas fechas, ampliación garantías

### Pendientes (11+ tipos)
- Acta de Liquidación
- Pliegos de Condiciones: Licitación Pública, Concurso de Méritos, Selección Abreviada
- Invitaciones para Mínima Cuantía
- Certificaciones de Supervisión
- Informes de Interventoría

---

## Dependencias

### Producción
```
Django==5.2.5
djangorestframework==3.16.1
Jinja2==3.1.3
weasyprint==61.2
python-docx==1.1.2
num2words==0.5.13
lxml==5.1.0
```

### Desarrollo
```
django-debug-toolbar==6.1.0
django-extensions==4.1
```

---

## Configuración

### Settings Django

```python
INSTALLED_APPS = [
    # ...
    'apps.contratacion',
]

# Media files (para PDFs y DOCX generados)
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = '/media/'
```

### URLs Raíz

```python
urlpatterns = [
    # ...
    path('api/contratacion/', include('apps.contratacion.presentation.api.urls')),
]
```

---

## Testing

### Ejecutar Tests
```bash
# Todos los tests del módulo
python manage.py test apps.contratacion

# Tests específicos
python manage.py test apps.contratacion.tests.test_contrato_model
python manage.py test apps.contratacion.tests.test_generar_documento
```

### Tests Requeridos
- ✅ Models: Validaciones, unique constraints, relaciones
- ✅ Use Cases: Lógica de negocio, transaccionalidad
- ⏳ API: Endpoints, permisos, multi-tenant
- ⏳ Templates: Renderización correcta
- ⏳ Export: PDF y Word generación

---

## Próximos Pasos

### ~~Fase 6: Frontend (React + TypeScript)~~ ✅ Completada
El módulo frontend `src/modules/contratacion/` está implementado con:
- Componentes: ListaContratos, DetalleContrato, GeneradorDocumento, VisorDocumento
- Servicios: `contratoService.ts`, `documentoService.ts`
- Hooks: `useContratos`, `useDocumentos`

### ~~Fase 7: Plantillas Adicionales~~ ✅ Completada (13 tipos)
Ver sección "Tipos de Documentos Soportados" arriba.

### Fase 8: Validaciones y Refinamiento
1. Validaciones avanzadas de negocio
2. Integración con SECOP II (Colombia Compra Eficiente)
3. Notificaciones y alertas
4. Reportes y estadísticas
5. Optimización de performance

---

## Soporte y Documentación

### Enlaces Útiles
- **Ley 80 de 1993**: Estatuto General de Contratación
- **Ley 1150 de 2007**: Modificaciones al Estatuto
- **Decreto 1082 de 2015**: Decreto Único Reglamentario
- **SIA OBSERVA**: https://www.contraloria.gov.co/

### Contacto
Para consultas técnicas o reportar issues, contactar al equipo de desarrollo.

---

**Última actualización:** 2026-04-05
**Versión:** 1.1.0
**Estado:** Backend + Frontend + Plantillas Completados ✅
