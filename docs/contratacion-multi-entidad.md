# Contratación Multi-Entidad — Guía Técnica

> **Rama:** `nomina` · **Implementado:** 2026-04-17

## 1. Resumen

El módulo de contratación soporta dos regímenes contractuales:

| Tipo de entidad | Subtipo | Régimen | Norma base |
|----------------|---------|---------|------------|
| Entidad territorial | ALCALDIA, PERSONERIA, CONCEJO, GOBERNACION … | `ESTATUTO_GENERAL` | Ley 80/1993 + Ley 1150/2007 |
| EICE SPD | EICE_ACUEDUCTO, EICE_ALCANTARILLADO, EICE_ASEO, EICE_GAS, EICE_ENERGIA, EICE_MULTIPLE | `DERECHO_PRIVADO_SPD` | Ley 142/1994 art. 31 |

La propiedad `Empresa.regimen_contractual` determina el régimen automáticamente sin campo adicional en BD.

---

## 2. Matriz tipos de entidad × régimen × plantillas

### Plantillas adaptativas (Jinja2)

Todas las plantillas HTML usan bloques condicionales `{% if empresa.regimen_contractual == 'DERECHO_PRIVADO_SPD' %}`:

| Plantilla | Secciones adaptadas |
|-----------|-------------------|
| `estudio_previo_prestacion_servicios.html` | Numerales I, IV, VIII, X, XIV, XV, XVI, XIX |
| `estudio_previo_consultoria.html` | Encabezado, modalidad, clase contrato, fundamentos jurídicos |
| `estudio_previo_obra_publica.html` | Encabezado, modalidad, clase contrato, fundamentos jurídicos |
| `estudio_previo_suministro.html` | Encabezado, modalidad, clase contrato, fundamentos jurídicos |
| `contrato_prestacion_servicios.html` | Cláusula Décima Sexta (Régimen Legal, jurisdicción) |
| `contrato_consultoria.html` | Cláusula Décima Séptima |
| `contrato_obra_publica.html` | Cláusula Décima Novena |
| `contrato_suministro.html` | Cláusula Décima Séptima |

### Diferencias clave en el clausulado

**ESTATUTO_GENERAL (Ley 80):**
```
Marco legal: Ley 80 de 1993, Ley 1150 de 2007, Decreto 1082 de 2015
Controversias: Jurisdicción de lo Contencioso Administrativo
```

**DERECHO_PRIVADO_SPD (Ley 142):**
```
Marco legal: Ley 142 de 1994 art. 31, Manual de Contratación de la empresa
Controversias: Juez civil del circuito / árbitros (derecho privado)
```

---

## 3. Catálogo de normas (`NormativaContractual`)

### Estructura del modelo

```python
class NormativaContractual(models.Model):
    codigo = models.CharField(max_length=60, unique=True)
    titulo_corto = models.CharField(max_length=120)
    descripcion = models.TextField()
    cita_texto = models.TextField()
    regimen_contractual = models.CharField(choices=RegimenContractual.choices)
    tipo_contratacion_aplicable = models.JSONField()  # ["*"] o ["OBRA", "SUMINISTRO"]
    modalidad_aplicable = models.JSONField()           # ["*"] o ["LICITACION_PUBLICA"]
    personalizable = models.BooleanField(default=False)
    vigente = models.BooleanField(default=True)
    orden = models.IntegerField(default=10)
```

### Normas precargadas

| Código | Régimen | Descripción |
|--------|---------|-------------|
| `LEY_80_1993` | ESTATUTO_GENERAL | Ley 80/1993 — Estatuto General de Contratación |
| `LEY_1150_2007` | ESTATUTO_GENERAL | Ley 1150/2007 — Modalidades de selección |
| `DECRETO_1082_2015` | ESTATUTO_GENERAL | Decreto Único Reglamentario |
| `LEY_1508_2012` | ESTATUTO_GENERAL | APP — Proyectos de infraestructura |
| `LEY_1682_2013` | ESTATUTO_GENERAL | Infraestructura de transporte |
| `CONSTITUCION_ART_355` | ESTATUTO_GENERAL | Prohibición auxilios o donaciones |
| `LEY_142_1994_ART_31` | DERECHO_PRIVADO_SPD | Contratos EICE bajo derecho privado |
| `LEY_689_2001` | DERECHO_PRIVADO_SPD | Modifica Ley 142 servicios públicos |
| `MANUAL_CONTRATACION_EICE` | DERECHO_PRIVADO_SPD | Manual interno de contratación EICE |
| `LEY_80_1993_PRINCIPIOS` | AMBOS | Principios (economía, transparencia, responsabilidad) |
| `LEY_594_2000_GESTION_DOC` | AMBOS | Gestión documental — aplica a todos |

### Cómo agregar una nueva norma

**Opción 1 — Seed management command:**
```python
# En cargar_normativa_contractual.py, agregar a NORMAS_INICIALES:
{
    'codigo': 'MI_NUEVA_NORMA',
    'titulo_corto': 'Ley X de YYYY',
    'descripcion': 'Descripción breve',
    'cita_texto': 'Artículo N°...',
    'regimen_contractual': 'ESTATUTO_GENERAL',  # o DERECHO_PRIVADO_SPD o AMBOS
    'tipo_contratacion_aplicable': ['*'],  # o lista específica
    'modalidad_aplicable': ['*'],
    'personalizable': False,
    'vigente': True,
    'orden': 15,
},
```
Luego ejecutar: `python manage.py cargar_normativa_contractual --actualizar`

**Opción 2 — Django Admin:** Crear directamente en `/admin/contratacion/normativacontractual/`.

### Cómo desactivar una norma sin eliminarla
```python
NormativaContractual.objects.filter(codigo='LEY_1508_2012').update(vigente=False)
```

---

## 4. IA — Sugerencia de objeto y obligaciones

### Endpoint

```
POST /api/contratacion/ia/sugerir-objeto-obligaciones/
Authorization: Bearer <token>

Body:
{
  "tipo_contratacion": "PRESTACION_SERVICIOS",
  "rol_contratista": "Contador Público",
  "contexto_breve": "Llevar contabilidad del primer trimestre"
}

Response 200:
{
  "objeto": "Prestar servicios profesionales como Contador Público...",
  "obligaciones_contratista": ["Entregar informes mensuales", ...],
  "provider": "gemini"
}
```

### Cadena de providers

Orden configurable via `IA_PROVIDER_PRIORITY` en `.env` (default: `gemini,groq,mistral`):

| Provider | Variable env | Modelo | Rate limit |
|----------|-------------|--------|------------|
| Google Gemini | `GEMINI_API_KEY` | `gemini-1.5-flash` | 15 rpm (free) |
| Groq | `GROQ_API_KEY` | `llama3-8b-8192` | 30 rpm (free) |
| Mistral | `MISTRAL_API_KEY` | `mistral-small-latest` | Ver plan |

El servicio intenta los providers en orden hasta que uno responde exitosamente. Si todos fallan, retorna HTTP 503.

### Prompt adaptativo

El prompt incluye el régimen contractual de la empresa:
- **ESTATUTO_GENERAL:** "Marco legal: Ley 80 de 1993 — Estatuto General de Contratación Pública colombiana"
- **DERECHO_PRIVADO_SPD:** "Marco legal: Ley 142 de 1994 (art. 31) — derecho privado, empresa de servicios públicos domiciliarios"

---

## 5. Wizard precontractual — Flujos de creación

El wizard (`AsistentePrecontractual`) tiene 3 orígenes en el paso 0:

### Flujo 1: Desde cero
1. Paso 0: Seleccionar "Nuevo proceso desde cero"
2. Paso 1: Llenar tipo, modalidad, rol contratista, objeto
   - Botón "Sugerir con IA" disponible si tipo y rol están llenos
3. Paso 2: Checklist documental (referencia, no bloquea)
4. Paso 3: Confirmación → `crearDesdeCDP()`

### Flujo 2: Desde plantilla
1. Paso 0: Seleccionar "Usar plantilla guardada" + elegir plantilla
2. Paso 1: Campos pre-llenados, editables
3. Paso 2: Checklist documental
4. Paso 3: Confirmación → `crearDesdePlantilla()`

### Flujo 3: Clonar proceso anterior
1. Paso 0: Seleccionar "Clonar proceso anterior" + elegir proceso base de la lista
2. Paso 1: Opcional — modificar objeto del contrato
3. *Paso 2 se omite (no aplica para clonaciones)*
4. Paso 3: Confirmación → `clonarProceso(procesoBaseId, cdpId, overrides)`

Adicionalmente, el botón "Clonar proceso" en el menú de acciones de la tabla de procesos abre `ClonarProcesoModal` directamente.

---

## 6. Verificación

### Probar regimen_contractual
```bash
cd backend
python manage.py shell -c "
from apps.comun.models import Empresa
e1 = Empresa(subtipo_entidad='EICE_ACUEDUCTO')
e2 = Empresa(subtipo_entidad='ALCALDIA')
e3 = Empresa(subtipo_entidad=None)
print(e1.regimen_contractual)  # DERECHO_PRIVADO_SPD
print(e2.regimen_contractual)  # ESTATUTO_GENERAL
print(e3.regimen_contractual)  # ESTATUTO_GENERAL
"
```

### Verificar normas cargadas
```bash
python manage.py cargar_normativa_contractual
# Esperado: "11 nuevas, 0 actualizadas" (o "0 nuevas, 11 actualizadas" si ya existen)
```

### Ejecutar tests de la fase
```bash
python manage.py test apps.contratacion.tests.application.use_cases.test_normativa_aplicable_service \
  apps.contratacion.tests.application.use_cases.test_plantillas_multi_entidad \
  apps.contratacion.tests.application.use_cases.test_ia_objeto_obligaciones \
  apps.contratacion.tests.application.use_cases.test_clonar_proceso_flow
# Esperado: 27 tests, 0 failures
```

### Probar endpoint IA
```bash
curl -X POST http://localhost:8000/api/contratacion/ia/sugerir-objeto-obligaciones/ \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"tipo_contratacion":"PRESTACION_SERVICIOS","rol_contratista":"Contador Público","contexto_breve":"contabilidad mensual"}'
```

---

## 7. Riesgos conocidos

| Riesgo | Mitigación |
|--------|------------|
| Gemini free tier (15 rpm) | Fallback automático a Groq/Mistral vía `IA_PROVIDER_PRIORITY` |
| EICE manual interno varía por empresa | `NormativaContractual.personalizable=True` permite que cada empresa use título propio |
| Procesos históricos con Ley 80 para una EICE que migra a SPD | El campo `version` en `ContratoModel` + `template_usado` en documentos permiten trazabilidad histórica |
| Plantilla renderizada en contexto sin normas cargadas | Fallback hardcoded en `{% elif %}` dentro de las plantillas HTML |
