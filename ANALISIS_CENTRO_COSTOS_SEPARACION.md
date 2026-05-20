# ANÁLISIS: CENTRO DE COSTOS - ¿MANTENER EN MÓDULO ACTUAL O SEPARAR?

**Fecha:** 2026-02-24
**Objetivo:** Determinar si el Centro de Costos debe mantenerse en su ubicación actual o separarse en un módulo independiente.

---

## 1. UBICACIÓN ACTUAL - MAPEO COMPLETO

### Backend - Duplicación Crítica

| Módulo | Archivo | Definición | Uso |
|---------|---------|-------------|-----|
| **configuracion** | `models.py` | `CentroCostoCatalogo` (catalogo global) | Referenciado por nómina y presupuestal |
| **configuracion** | `models.py` | `DistribucionCentroCostoVigencia` (distribución por vigencia) | API endpoints funcionales |
| **nomina** | `empleados.py` | `CC_CHOICES` inline (ADM, ACU, ALC, ASE) | Campo `Empleado.centro_costo` |
| **nomina** | `configuracion_rubros.py` | `CC_CHOICES` inline (duplicado) | Campo `ConfiguracionRubroNomina.centro_costos` |
| **nomina** | `prorrateo.py` | `ProrrateoCentroCostos` (distribución) | Tabla de porcentajes por empresa |
| **presupuestal** | `tipos_presupuestales.py` | `CentroCostos` (TextChoices) | Usado en `RubroPresupuestal.centro_costos` |
| **presupuestal** | `rubro.py` | CharField con `choices=CentroCostos.choices` | Campo en rubros |
| **presupuestal** | `cdp_detalle_model.py` | CharField max_length=100 (dinámico) | Campo para entidades SGP/SGR |
| **contabilidad** | `centro_costo_model.py` | `CentroCosto` (modelo Django) | FK desde `AsientoContable` |

### Frontend - Duplicación Parcial

| Módulo | Archivo | Propósito |
|---------|---------|-----------|
| **contabilidad** | `services/centro-costo.service.ts` | Servicio API para centros de contabilidad |
| **configuracion** | `services/centrosCostosService.ts` | Servicio para configuración de catálogos |
| **configuracion** | `types/centrosCostos.types.ts` | Tipos TypeScript |
| **configuracion** | `pages/CentrosCostosPage.tsx` | Página de configuración |

---

## 2. DIAGRAMA DE DEPENDENCIAS

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         EMPRESA (comun.Empresa)                        │
│   tipo: PUBLICA | EICE                                                 │
│   vigencias: múltiples                                                   │
└───────────────────────────────┬─────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
    ┌───▼───────┐     ┌───▼───────┐      ┌───▼──────────┐
    │CONTABILIDAD│     │CONFIGURACIÓN│     │PRESUPUESTAL │
    │            │     │            │     │             │
    │CentroCosto│     │CentroCosto│     │CentroCostos │
    │(modelo FK) │     │Catalogo    │     │(enum)      │
    │            │     │Distribucion│     │             │
    │            │     │Vigencia    │     │             │
    └─────┬─────┘     └─────┬─────┘      └─────┬─────────┘
          │                 │                      │
          │                 │     ┌────────────────┴────────┐
          │                 │     │   NOMINA                   │
          │                 │     │                            │
          │                 │     ├── CC_CHOICES (dup)       │
          │                 │     ├── ConfigRubroNomina     │
          │                 │     └── ProrrateoCentroCostos│
          │                 │                            │
          └─────────────────┴────────────────────────────┘
                      ▲
                      │ (referencia a catalogo)
                ┌─────┴────────┐
                │CONFIGURACIÓN│
                │CentroCosto│
                │  Catalogo  │
                └──────────────┘
```

**Problemas identificados:**
1. **Círculo vicioso:** `nomina` → `configuracion.CentroCostoCatalogo` (para choices) pero `configuracion` también tiene distribución que compete con `nomina.ProrrateoCentroCostos`
2. **Dos modelos de prorrateo:** `DistribucionCentroCostoVigencia` y `ProrrateoCentroCostos` que hacen casi lo mismo
3. **Múltiples definiciones de choices:** 4+ lugares diferentes definen los mismos 4 códigos (ADM, ACU, ALC, ASE)
4. **Modelos inconsistentes:**
   - `contabilidad.CentroCosto`: max_length=20, usa modelo propio
   - `presupuestal.CentroCostos`: TextChoices, solo 3 caracteres
   - `configuracion.CentroCostoCatalogo`: max_length=10
   - `nomina` CC_CHOICES: max_length=3

---

## 3. CRITERIOS DE EVALUACIÓN

### 3.1. Responsabilidad Única (SRP)

| Criterio | Estado Actual | Observación |
|----------|--------------|-------------|
| Un solo responsable | ❌ FAIL | Definido en 4 módulos diferentes |
| Fuente única de verdad | ❌ FAIL | Múltiples fuentes duplicadas |
| Cambio centralizado | ❌ FAIL | Cambios requieren actualizaciones múltiples |

### 3.2. Cohesión

| Criterio | Estado Actual | Observación |
|----------|--------------|-------------|
| Elementos relacionados juntos | ⚠️ PARCIAL | Catalogo y distribución en configuración, pero nómina tiene su propio prorrateo |
| Lógica de negocio coherente | ❌ FAIL | Dos modelos de prorrateo con lógica diferente |
| Propósito claro por módulo | ⚠️ PARCIAL | Configuración bien definido, pero contabilidad tiene su propio modelo |

### 3.3. Acoplamiento

| Criterio | Estado Actual | Observación |
|----------|--------------|-------------|
| Dependencias mínimas | ❌ FAIL | Múltulos dependen entre sí |
| Interfaces claras | ❌ FAIL | Uso directo de modelos de otros módulos |
| Facilidad de pruebas | ❌ FAIL | Cambios afectan múltiples módulos |

### 3.4. Reutilización

| Criterio | Estado Actual | Observación |
|----------|--------------|-------------|
| Código compartido | ❌ FAIL | Duplicación masiva de enums y modelos |
| Configuración única | ❌ FAIL | Dos modelos de distribución separados |
| Composición de servicios | ❌ FAIL | No hay composición clara |

### 3.5. Mantenibilidad

| Criterio | Estado Actual | Observación |
|----------|--------------|-------------|
| Fácil localizar bugs | ❌ FAIL | ¿Cuál es la definición oficial? |
| Fácil agregar nuevos tipos | ❌ FAIL | Requiere cambios en 4+ archivos |
| Cambios en cascada | ❌ FAIL | Migraciones complejas |
| Documentación clara | ⚠️ PARCIAL | Documentación dispersa |

### 3.6. Escalabilidad

| Criterio | Estado Actual | Observación |
|----------|--------------|-------------|
| Soporte nuevos tipos de entidad | ⚠️ PARCIAL | Frontend tiene tipos para Alcaldía/Personería pero backend no |
| Multi-empresa multi-vigencia | ✅ PASS | `DistribucionCentroCostoVigencia` soporta esto |
| Agregar atributos | ❌ FAIL | Requiere cambios en múltiples modelos |

---

## 4. ANÁLISIS DE CADA MÓDULO

### 4.1. Módulo CONTABILIDAD

**Modelo: `CentroCosto`**

```python
class CentroCosto(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    codigo = models.CharField(max_length=20)  # ⚠️ Diferente longitud
    nombre = models.CharField(max_length=200)
    activo = models.BooleanField(default=True)
```

**Uso:**
- FK en `AsientoContable.centro_costo`
- API: `CentroCostoViewSet` en módulo contabilidad
- Servicio frontend: `centro-costo.service.ts`

**Problemas:**
1. Código es `CharField(20)` vs `CharField(3)` en otros módulos
2. No usa el catálogo de configuración
3. Crea independencia innecesaria con `configuracion`

**Veredicto:** Este modelo es REDUNDANTE y debería ser eliminado.

---

### 4.2. Módulo CONFIGURACIÓN

**Modelos:**

1. **`CentroCostoCatalogo`** - Catálogo global de tipos:
```python
class CentroCostoCatalogo(models.Model):
    codigo = models.CharField(max_length=10, choices=CodigoCentroCosto.choices)
    nombre = models.CharField(max_length=100)
    es_servicio_publico = models.BooleanField()
    orden = models.IntegerField()
    activo = models.BooleanField(default=True)
```

2. **`DistribucionCentroCostoVigencia`** - Distribución por vigencia:
```python
class DistribucionCentroCostoVigencia(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    vigencia = models.ForeignKey(VigenciaFiscal, on_delete=models.CASCADE)
    centro_costo = models.ForeignKey(CentroCostoCatalogo, ...)
    activo = models.BooleanField()
    porcentaje_aporte = models.DecimalField(...)

    def clean(self):
        # Valida que la suma por vigencia sea 100%
```

**Uso:**
- Catálogo: Referenciado por nómina y presupuestal
- Distribución: API endpoints funcionales
- Copia de distribución entre vigencias

**Fortalezas:**
1. ✅ Catálogo centralizado
2. ✅ Distribución por vigencia soporta multi-empresa
3. ✅ Validación de suma 100%
4. ✅ API completa

**Debilidades:**
1. ⚠️ El módulo "configuración" puede no ser el lugar ideal
2. ⚠️ Compite funcionalmente con `nomina.ProrrateoCentroCostos`

---

### 4.3. Módulo NÓMINA

**Usos:**

1. **`Empleado.centro_costo`** (CharField inline):
```python
centro_costo = models.CharField(
    max_length=3,
    choices=[('ACU', 'Acueducto'), ('ALC', 'Alcantarillado'),
             ('ASE', 'Aseo'), ('ADM', 'Administrativo')],
    null=True, blank=True
)
```

2. **`Empleado.tipo_asignacion_cc`** (TipoAsignacionCC):
```python
class TipoAsignacionCC(models.TextChoices):
    DIRECTA = 'DIRECTA', 'Directo a un servicio (operativo)'
    PRORRATEADA = 'PRORRATEADA', 'Prorrateo entre servicios (administrativo)'
```

3. **`ConfiguracionRubroNomina.centro_costos`**:
```python
centro_costos = models.CharField(
    max_length=3,
    choices=CC_CHOICES,  # Duplicado de Empleado
    null=True, blank=True
)
unique_together = [['empresa', 'vigencia', 'grupo', 'centro_costos']]
```

4. **`ProrrateoCentroCostos`** (DUPLICADO):
```python
class ProrrateoCentroCostos(models.Model):
    empresa = models.OneToOneField(Empresa, on_delete=models.CASCADE)
    porcentaje_acueducto = models.DecimalField(...)
    porcentaje_alcantarillado = models.DecimalField(...)
    porcentaje_aseo = models.DecimalField(...)
    porcentaje_administrativo = models.DecimalField(...)
```

**Problemas:**
1. ❌ Dos definiciones de `CC_CHOICES` (en Empleado y ConfiguracionRubroNomina)
2. ❌ `ProrrateoCentroCostos` duplica funcionalidad de `DistribucionCentroCostoVigencia`
3. ❌ No usa el catálogo global

**Veredicto:** Alta duplicación y competencia interna.

---

### 4.4. Módulo PRESUPUESTAL

**Usos:**

1. **`CentroCostos` (TextChoices en `tipos_presupuestales.py`):**
```python
class CentroCostos(models.TextChoices):
    ACUEDUCTO = 'ACU', 'Acueducto'
    ALCANTARILLADO = 'ALC', 'Alcantarillado'
    ASEO = 'ASE', 'Aseo'
    ADMINISTRATIVO = 'ADM', 'Administrativo'
```

2. **`RubroPresupuestal.centro_costos`**:
```python
centro_costos = models.CharField(
    max_length=3,
    choices=CentroCostos.choices,
    blank=True, null=True,
)
# Validación: solo para cuentas finales tipo C en empresas EICE
```

3. **`CDPDetalle.centro_costos`** (CharField dinámico):
```python
centro_costos = models.CharField(
    max_length=100,  # ⚠️ Más grande para permitir otros tipos
    blank=True, null=True,
    help_text='Centro de costos o fuente de recursos según tipo de entidad'
)
```

**Uso:**
- `CentroCostos.choices`: Usado en `RubroPresupuestal`
- `RubroPresupuestal.centro_costos`: Referenciado por nómina
- `CDPDetalle.centro_costos`: Permite entidades SGP/SGR (no solo EICE)

**Fortalezas:**
1. ✅ Soporta entidades tipo Alcaldía/Personería (via CDPDetalle.max_length=100)
2. ✅ Flexibilidad para diferentes tipos de entidad

**Debilidades:**
1. ⚠️ Definición duplicada con configuración
2. ⚠️ No usa el catálogo global

---

## 5. PROBLEMAS IDENTIFICADOS

### 5.1. Duplicación de Definiciones

| Elemento | Ubicaciones Duplicadas |
|-----------|-------------------------|
| `ADM, ACU, ALC, ASE` | `configuracion.CodigoCentroCosto`, `presupuestal.CentroCostos`, `nomina.empleados.CC_CHOICES`, `nomina.configuracion_rubros.CC_CHOICES` |
| Tabla de distribución | `configuracion.DistribucionCentroCostoVigencia`, `nomina.ProrrateoCentroCostos` |
| Modelos de catálogo | `contabilidad.CentroCosto`, `configuracion.CentroCostoCatalogo` |

### 5.2. Inconsistencias

| Aspecto | Inconsistencia |
|----------|----------------|
| Longitud de código | 3 (presupuestal), 10 (configuracion), 20 (contabilidad) |
| Tipo de campo | CharField en unos, TextChoices en otros |
| Relación | FK a modelo propio en contabilidad, FK a catálogo en configuración |

### 5.3. Violaciones de Principios DDD

1. **Responsabilidad Única:**
   - Centro de Costos está disperso en 4 módulos diferentes
   - No hay un módulo dueño de esta entidad

2. **Dependencia Inversa:**
   - `nomina` depende de `configuracion.CentroCostoCatalogo`
   - Pero `configuracion` también tiene distribución que compite con nómina

3. **Separación de Responsabilidades:**
   - El módulo "configuración" mezla catálogos con lógica de negocio específica

---

## 6. OPCIONES DE SOLUCIÓN

### Opción A: MANTENER ACTUAL (Status Quo)

**Descripción:** No hacer cambios, mantener la duplicación existente.

**Pros:**
- ✅ Funcionalidad ya operativa
- ✅ Sin costo de desarrollo
- ✅ Sin riesgo de romper cosas

**Contras:**
- ❌ Duplicación masiva de código
- ❌ Violación clara de SRP
- ❌ Mantenimiento complejo
- ❌ Inconsistencias permanentes
- ❌ Difícil agregar nuevos tipos de entidad

**Veredicto:** ❌ **NO RECOMENDADA**

---

### Opción B: UNIFICAR EN CONFIGURACIÓN

**Descripción:** Eliminar duplicaciones, usar `configuracion.CentroCostoCatalogo` como fuente única.

**Cambios:**
1. `nomina`: Usar FK a `configuracion.CentroCostoCatalogo`
2. `presupuestal`: Usar FK a `configuracion.CentroCostoCatalogo`
3. `contabilidad`: Usar FK a `configuracion.CentroCostoCatalogo`
4. Eliminar `nomina.ProrrateoCentroCostos`
5. Eliminar `contabilidad.CentroCosto`

**Pros:**
- ✅ Fuente única de verdad
- ✅ Elimina duplicación
- ✅ Menos cambios que opción C
- ✅ Mantiene estructura existente en configuración

**Contras:**
- ⚠️ El módulo "configuración" puede no ser el lugar ideal
- ⚠️ Mezcla catálogos con configuración específica
- ⚠️ El nombre del módulo no refleja su propósito final

**Veredicto:** ⚠️ **ACEPTABLE pero no óptima**

---

### Opción C: CREAR MÓDULO INDEPENDIENTE `centros_costos`

**Descripción:** Crear un nuevo módulo dedicado exclusivamente a Centros de Costos.

**Estructura propuesta:**
```
backend/apps/centros_costos/
├── __init__.py
├── apps.py
├── domain/
│   ├── entities/
│   │   ├── centro_costo_entity.py
│   │   └── distribucion_entity.py
│   ├── value_objects/
│   │   ├── tipo_entidad.py          # EICE, ALCALDIA, PERSONERIA, SGP, SGR
│   │   └── codigo_centro_costo.py    # ADM, ACU, ALC, ASE, ...
│   └── services/
│       └── validacion_distribucion_service.py
├── infrastructure/
│   ├── models/
│   │   ├── centro_costo_model.py        # Catálogo de tipos
│   │   ├── distribucion_model.py        # Distribución x empresa x vigencia
│   │   └── historico_distribucion.py   # Auditoría de cambios
│   ├── repositories/
│   │   ├── centro_costo_repository.py
│   │   └── distribucion_repository.py
│   └── mappers/
│       └── centro_costo_mapper.py
├── application/
│   ├── use_cases/
│   │   ├── obtener_centros_use_case.py
│   │   ├── configurar_distribucion_use_case.py
│   │   ├── copiar_distribucion_vigencia_use_case.py
│   │   └── validar_porcentajes_use_case.py
│   └── dtos/
│       ├── centro_costo_dto.py
│       └── distribucion_dto.py
├── presentation/
│   ├── api/
│   │   ├── urls.py
│   │   └── viewsets/
│   │       ├── centro_costo_viewset.py
│   │       └── distribucion_viewset.py
│   └── serializers/
│       ├── centro_costo_serializer.py
│       └── distribucion_serializer.py
└── tests/
```

**Modelos propuestos:**

```python
# domain/value_objects/tipo_entidad.py
class TipoEntidad(models.TextChoices):
    """Tipo de entidad que determina qué centros de costos aplica"""
    EICE = 'EICE', 'Empresa Industrial y Comercial del Estado'
    ALCALDIA = 'ALCALDIA', 'Alcaldía'
    PERSONERIA = 'PERSONERIA', 'Personería Jurídica'
    SGP_SALUD = 'SGP_SALUD', 'SGP - Sector Salud'
    SGP_EDUCACION = 'SGP_EDU', 'SGP - Educación'
    SGP_AGO = 'SGP_AGO', 'SGP - Agua Potable'
    SGR_MINGENERIO = 'SGR_MING', 'SGR - Minería'
    # ... más tipos SGP/SGR

# domain/value_objects/codigo_centro_costo.py
class CodigoCentroCosto(models.TextChoices):
    """Códigos de centro de costo por tipo de entidad"""
    # EICE - Servicios Públicos
    ACUEDUCTO = 'ACU', 'Acueducto'
    ALCANTARILLADO = 'ALC', 'Alcantarillado'
    ASEO = 'ASE', 'Aseo'
    ADMINISTRATIVO = 'ADM', 'Administrativo (gastos compartidos)'

    # Alcaldías - Fuentes de recursos
    SGP_EDUCACION = 'SGP_EDU', 'SGP - Educación'
    SGP_SALUD = 'SGP_SAL', 'SGP - Salud'
    SGP_AGO = 'SGP_AGO', 'SGP - Agua Potable'
    # ... más según normativa SGP

# infrastructure/models/centro_costo_model.py
class CentroCosto(models.Model):
    """Catálogo de tipos de centro de costo"""
    tipo_entidad = models.ForeignKey(
        TipoEntidad,
        on_delete=models.CASCADE,
        limit_choices_to={'en_uso': True}
    )
    codigo = models.CharField(max_length=10, choices=CodigoCentroCosto.choices)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    orden = models.IntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        unique_together = [['tipo_entidad', 'codigo']]
        ordering = ['tipo_entidad', 'orden', 'codigo']

# infrastructure/models/distribucion_model.py
class DistribucionCentroCostos(models.Model):
    """Distribución de porcentajes por centro para empresa x vigencia"""
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    vigencia = models.ForeignKey(VigenciaFiscal, on_delete=models.CASCADE)
    centro_costo = models.ForeignKey(
        CentroCosto,
        on_delete=models.CASCADE,
        limit_choices_to={'tipo_entidad__en_uso': True}
    )
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        unique_together = [['empresa', 'vigencia', 'centro_costo']]

    def clean(self):
        # Validar suma 100% por vigencia x empresa
        pass
```

**Pros:**
- ✅ Cumple completamente SRP
- ✅ Responsabilidad única clara
- ✅ Alta cohesión
- ✅ Bajo acoplamiento (otros módulos dependen de este)
- ✅ Alta reutilización
- ✅ Fácil mantenimiento
- ✅ Alta escalabilidad (agregar tipos de entidad)
- ✅ Soporta Alcaldías, Personería, SGP, SGR
- ✅ Arquitectura DDD completa

**Contras:**
- ⚠️ Requiere refactorización significativa
- ⚠️ Migraciones complejas
- ⚠️ Cambios en múltiples módulos dependientes
- ⚠️ Tiempo de desarrollo considerable

**Veredicto:** ✅ **RECOMENDADA**

---

## 7. RECOMENDACIÓN FINAL

### ✅ CREAR MÓDULO INDEPENDIENTE `centros_costos`

**Justificación técnica:**

1. **Violación clara de SRP:**
   - El Centro de Costos es una entidad de dominio propia
   - No pertenece naturalmente a contabilidad, nómina, presupuestal o configuración
   - Requiere su propio módulo para cumplir SRP

2. **Duplicación masiva actual:**
   - 4+ definiciones diferentes de los mismos 4 valores básicos
   - 2 modelos de distribución separados
   - 3 modelos de catálogo duplicados

3. **Beneficios a largo plazo:**
   - Un único punto de mantenimiento
   - Facilidad para agregar nuevos tipos de entidad (Alcaldías, Personería, SGP, SGR)
   - API centralizada para todos los módulos
   - Tests centralizados
   - Documentación concentrada

4. **Consistencia con arquitectura existente:**
   - El proyecto ya usa DDD en otros módulos
   - Este cambio alineará todo el proyecto

---

## 8. PLAN DE IMPLEMENTACIÓN

### Fase 1: Preparación (2 días)
1. Diseñar estructura completa del módulo `centros_costos`
2. Documentar value objects y entidades de dominio
3. Diseñar API endpoints
4. Diseñar migraciones

### Fase 2: Creación del módulo (5 días)
1. Crear estructura de directorios
2. Implementar modelos (CentroCosto, DistribucionCentroCostos)
3. Implementar repositorios y mappers
4. Implementar casos de uso
5. Implementar serializers y viewsets
6. Escribir tests unitarios

### Fase 3: Migración de datos (2 días)
1. Migrar `configuracion.CentroCostoCatalogo` → nuevo módulo
2. Migrar `configuracion.DistribucionCentroCostoVigencia` → nuevo módulo
3. Migrar datos de `nomina.ProrrateoCentroCostos` → nuevo módulo
4. Validar integridad de datos migrados

### Fase 4: Actualización de dependientes (5 días)
1. `presupuestal`: Actualizar FK a nuevo módulo
2. `presupuestal`: Eliminar definiciones duplicadas
3. `nomina`: Actualizar FK a nuevo módulo
4. `nomina`: Eliminar definiciones duplicadas
5. `nomina`: Eliminar modelo `ProrrateoCentroCostos`
6. `contabilidad`: Actualizar FK a nuevo módulo
7. `contabilidad`: Eliminar modelo `CentroCosto`

### Fase 5: Frontend (3 días)
1. Unificar servicios de centros
2. Actualizar tipos TypeScript
3. Actualizar componentes
4. Actualizar llamadas a API

### Fase 6: Limpieza (1 día)
1. Eliminar modelos obsoletos
2. Eliminar migraciones de referencia
3. Eliminar archivos no usados
4. Actualizar documentación

**Total estimado:** 18 días de trabajo (aproximadamente 3.5 semanas)

---

## 9. DIAGRAMA FINAL DE ARQUITECTURA

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         EMPRESA (comun.Empresa)                    │
│   tipo: PUBLICA | EICE | ALCALDIA | PERSONERIA | ...                │
└────────────┬─────────────────────────────────────────────────────────────┘
             │
             ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                   MÓDULO CENTROS_COSTOS (nuevo)                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │ DOMAIN                                                  │    │
│  │   ├── entities/                                         │    │
│  │   │   ├── CentroCosto (entidad de dominio)            │    │
│  │   │   └── Distribucion (entidad de dominio)            │    │
│  │   ├── value_objects/                                    │    │
│  │   │   ├── TipoEntidad (EICE, ALCALDIA, SGP...)        │    │
│  │   │   ├── CodigoCentroCosto (ADM, ACU, ALC, ASE...)     │    │
│  │   │   └── ... más VOs                                   │    │
│  │   └── services/                                         │    │
│  │       └── ValidacionDistribucionService                   │    │
│  └──────────────────────────────────────────────────────────────┘    │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │ INFRASTRUCTURE                                         │    │
│  │   ├── models/                                         │    │
│  │   │   ├── CentroCosto (modelo Django)                   │    │
│  │   │   ├── DistribucionCentroCostos (modelo Django)        │    │
│  │   │   └── HistoricoDistribucion (auditoría)             │    │
│  │   ├── repositories/                                     │    │
│  │   │   ├── CentroCostoRepository                         │    │
│  │   │   └── DistribucionRepository                         │    │
│  │   └── mappers/                                         │    │
│  │       └── CentroCostoMapper                            │    │
│  └──────────────────────────────────────────────────────────────┘    │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │ APPLICATION                                            │    │
│  │   ├── use_cases/                                      │    │
│  │   │   ├── ObtenerCentrosUseCase                        │    │
│  │   │   ├── ConfigurarDistribucionUseCase                │    │
│  │   │   ├── CopiarDistribucionVigenciaUseCase           │    │
│  │   │   └── ValidarPorcentajesUseCase                    │    │
│  │   └── dtos/                                           │    │
│  │       ├── CentroCostoDTO                                │    │
│  │       └── DistribucionDTO                               │    │
│  └──────────────────────────────────────────────────────────────┘    │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────────┐    │
│  │ PRESENTATION                                          │    │
│  │   ├── api/                                             │    │
│  │   │   ├── urls.py                                       │    │
│  │   │   └── viewsets/                                     │    │
│  │   │       ├── CentroCostoViewSet                       │    │
│  │   │       └── DistribucionViewSet                       │    │
│  │   └── serializers/                                      │    │
│  │       ├── CentroCostoSerializer                         │    │
│  │       └── DistribucionSerializer                         │    │
│  └──────────────────────────────────────────────────────────────┘    │
│                                                                   │
│  └── tests/                                                 │    │
│      ├── domain/                                             │    │
│      ├── infrastructure/                                      │    │
│      └── presentation/                                      │    │
│                                                                   │
└─────────────────────────────────────────────────────────────────────┘
              │
    ┌─────────┴─────────┐    ┌───────────────┐    ┌──────────────┐
    ▼                   ▼                ▼                ▼
┌─────────┐      ┌─────────┐      ┌─────────┐      ┌─────────┐
│PRESUPUESTAL│      │  NOMINA  │      │CONTABILIDAD│      │OTROS... │
│         │      │         │      │        │      │         │
│ Usa FK  │      │ Usa FK  │      │ Usa FK  │      │ Usa FK  │
│ nuevo    │      │ a nuevo │      │ a nuevo  │      │ a nuevo  │
│ módulo  │      │ módulo  │      │ módulo  │      │ módulo  │
└─────────┘      └─────────┘      └─────────┘      └─────────┘
```

---

## 10. RESUMEN COMPARATIVO

| Criterio | Opción A (Mantener) | Opción B (Configuración) | Opción C (Módulo propio) |
|----------|---------------------|-------------------------|------------------------|
| SRP | ❌ Violación clara | ⚠️ Mezcla de responsabilidades | ✅ Cumple SRP |
| Cohesión | ❌ Fragmentado | ⚠️ Parcial | ✅ Alta |
| Acoplamiento | ❌ Alto | ⚠️ Medio | ✅ Bajo |
| Reutilización | ❌ Duplicado | ⚠️ Media | ✅ Alta |
| Mantenibilidad | ❌ Complejo | ⚠️ Medio | ✅ Simple |
| Escalabilidad | ⚠️ Limitado | ⚠️ Medio | ✅ Alta |
| Costo dev | ✅ Bajo | ⚠️ Medio | ⚠️ Alto |
| Riesgo | ❌ Alto (deuda técnica) | ⚠️ Medio | ✅ Bajo |

---

## 11. CONCLUSIÓN

**El Centro de Costos en GESPRECON está actualmente altamente fragmentado con duplicación masiva de código y definiciones.**

**La recomendación es crear un módulo independiente `centros_costos`** que:

1. Centralice todas las definiciones de centros de costo/servicio
2. Unifique la lógica de distribución porcentual
3. Elimine la duplicación entre módulos
4. Proporcione una API única para todos los módulos dependientes
5. Facilite la adición de nuevos tipos de entidad (Alcaldías, Personería, SGP, SGR)

Este cambio requiere una refactorización significativa (aproximadamente 18 días) pero resultará en un código más mantenible, consistente y escalable a largo plazo.

---

**NOTA IMPORTANTE:**
Si el tiempo de desarrollo es limitado, la **Opción B (unificar en configuración)** puede ser un paso intermedio aceptable que reduce la duplicación sin crear un módulo completamente nuevo. Sin embargo, esto debería considerarse como una solución temporal mientras se planifica la separación completa.

---

## 12. ARCHIVOS PARA ELIMINAR (POST-IMPLEMENTACIÓN)

Una vez implementado el módulo `centros_costos`:

### Backend
- `backend/apps/contabilidad/infrastructure/models/centro_costo_model.py`
- `backend/apps/contabilidad/migrations/*_centro_costo*`
- `backend/apps/configuracion/models.py` (redefinir para solo configuración)
- `backend/apps/nomina/infrastructure/models/prorrateo.py`
- `backend/apps/nomina/infrastructure/models/empleados.py` (actualizar CC_CHOICES)
- `backend/apps/nomina/infrastructure/models/configuracion_rubros.py` (actualizar CC_CHOICES)

### Frontend
- `frontend/src/modules/contabilidad/services/centro-costo.service.ts`
- `frontend/src/modules/configuracion/services/centrosCostosService.ts` (actualizar URL)
