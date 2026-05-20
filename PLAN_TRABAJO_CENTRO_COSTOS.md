# PLAN DE TRABAJO: CREACIÓN DEL MÓDULO CENTROS_COSTOS

**Fecha:** 2026-02-24
**Objetivo:** Crear módulo independiente `centros_costos` con DDD y conectarlo con módulo presupuestal para CDPs.

---

## RESUMEN

Se creará un módulo independiente `centros_costos` siguiendo la arquitectura DDD del proyecto. Este módulo centralizará todas las definiciones de centros de costo/servicio y eliminará la duplicación actual entre `configuracion`, `nomina`, `presupuestal` y `contabilidad`.

**Resultado esperado:**
- Un único punto de definición para tipos de centro de costo
- API centralizada para todos los módulos
- Módulo presupuestal conectado para determinar centro de costo al crear CDPs

---

## ESTRUCTURA DEL NUEVO MÓDULO

```
backend/apps/centros_costos/
├── __init__.py
├── apps.py
├── domain/
│   ├── __init__.py
│   ├── entities/
│   │   ├── __init__.py
│   │   ├── centro_costo_entity.py
│   │   └── distribucion_entity.py
│   ├── value_objects/
│   │   ├── __init__.py
│   │   ├── tipo_entidad.py
│   │   └── codigo_centro_costo.py
│   └── services/
│       ├── __init__.py
│       └── validacion_distribucion_service.py
├── infrastructure/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── centro_costo_model.py
│   │   ├── distribucion_model.py
│   │   └── historico_distribucion.py
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── centro_costo_repository.py
│   │   └── distribucion_repository.py
│   └── mappers/
│       ├── __init__.py
│       └── centro_costo_mapper.py
├── application/
│   ├── __init__.py
│   ├── use_cases/
│   │   ├── __init__.py
│   │   ├── obtener_centros_por_tipo_use_case.py
│   │   ├── obtener_servicios_activos_use_case.py
│   │   ├── configurar_distribucion_use_case.py
│   │   ├── copiar_distribucion_vigencia_use_case.py
│   │   └── validar_porcentajes_use_case.py
│   └── dtos/
│       ├── __init__.py
│       ├── centro_costo_dto.py
│       └── distribucion_dto.py
├── presentation/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── urls.py
│   ├── viewsets/
│   │   ├── __init__.py
│   │   ├── centro_costo_viewset.py
│   │   └── distribucion_viewset.py
│   └── serializers/
│       ├── __init__.py
│       ├── centro_costo_serializer.py
│       └── distribucion_serializer.py
└── tests/
    ├── __init__.py
    ├── domain/
    ├── infrastructure/
    └── presentation/
```

---

## PLAN DE IMPLEMENTACIÓN

### FASE 1: Creación de estructura del módulo (1 día)

**Tareas:**
1. Crear directorio `backend/apps/centros_costos/`
2. Crear archivo `apps.py` para registro en Django
3. Crear estructura de carpetas DDD
4. Actualizar `backend/settings.py` para incluir `centros_costos`

**Archivos a crear:**
- `backend/apps/centros_costos/__init__.py`
- `backend/apps/centros_costos/apps.py`
- `backend/apps/centros_costos/domain/__init__.py`
- `backend/apps/centros_costos/domain/value_objects/__init__.py`
- `backend/apps/centros_costos/domain/value_objects/tipo_entidad.py`
- `backend/apps/centros_costos/domain/value_objects/codigo_centro_costo.py`
- `backend/apps/centros_costos/domain/entities/__init__.py`
- `backend/apps/centros_costos/domain/entities/centro_costo_entity.py`
- `backend/apps/centros_costos/domain/entities/distribucion_entity.py`
- `backend/apps/centros_costos/infrastructure/__init__.py`
- `backend/apps/centros_costos/infrastructure/models/__init__.py`
- `backend/apps/centros_costos/infrastructure/models/centro_costo_model.py`

**Criterio de completado:**
- Estructura de carpetas creada
- Módulo registrado en Django
- Value Objects definidos (TipoEntidad, CodigoCentroCosto)

---

### FASE 2: Modelos de infraestructura (1 día)

**Tareas:**
1. Implementar `CentroCosto` model
2. Implementar `DistribucionCentroCostos` model
3. Implementar `HistoricoDistribucion` model
4. Crear migración inicial

**Archivos a crear/modificar:**
- `backend/apps/centros_costos/infrastructure/models/centro_costo_model.py`
- `backend/apps/centros_costos/infrastructure/models/distribucion_model.py`
- `backend/apps/centros_costos/infrastructure/models/historico_distribucion.py`
- `backend/apps/centros_costos/migrations/0001_initial.py`

**Criterio de completado:**
- Modelos Django creados
- Migración generada y aplicada
- Tablas en base de datos

---

### FASE 3: Repositorios y Mappers (1 día)

**Tareas:**
1. Implementar `CentroCostoRepository`
2. Implementar `DistribucionRepository`
3. Implementar `CentroCostoMapper`

**Archivos a crear:**
- `backend/apps/centros_costos/infrastructure/repositories/centro_costo_repository.py`
- `backend/apps/centros_costos/infrastructure/repositories/distribucion_repository.py`
- `backend/apps/centros_costos/infrastructure/mappers/centro_costo_mapper.py`

**Criterio de completado:**
- Repositorios implementados
- Mappers implementados
- Tests de repositorios pasando

---

### FASE 4: Casos de uso y DTOs (1 día)

**Tareas:**
1. Crear DTOs
2. Implementar casos de uso
3. Implementar servicio de validación

**Archivos a crear:**
- `backend/apps/centros_costos/application/dtos/centro_costo_dto.py`
- `backend/apps/centros_costos/application/dtos/distribucion_dto.py`
- `backend/apps/centros_costos/application/use_cases/obtener_centros_por_tipo_use_case.py`
- `backend/apps/centros_costos/application/use_cases/obtener_servicios_activos_use_case.py`
- `backend/apps/centros_costos/application/use_cases/configurar_distribucion_use_case.py`
- `backend/apps/centros_costos/application/use_cases/copiar_distribucion_vigencia_use_case.py`
- `backend/apps/centros_costos/application/use_cases/validar_porcentajes_use_case.py`

**Criterio de completado:**
- DTOs definidos
- Casos de uso implementados
- Validación de suma 100% funcionando

---

### FASE 5: Presentación - Viewsets y Serializers (1 día)

**Tareas:**
1. Implementar serializers
2. Implementar viewsets
3. Crear URLs

**Archivos a crear:**
- `backend/apps/centros_costos/presentation/serializers/centro_costo_serializer.py`
- `backend/apps/centros_costos/presentation/serializers/distribucion_serializer.py`
- `backend/apps/centros_costos/presentation/viewsets/centro_costo_viewset.py`
- `backend/apps/centros_costos/presentation/viewsets/distribucion_viewset.py`
- `backend/apps/centros_costos/presentation/api/urls.py`

**Criterio de completado:**
- Serializers implementados
- Viewsets implementados
- URLs configuradas
- API accesible vía Swagger

---

### FASE 6: Migración de datos (2 días)

**Tareas:**
1. Crear migración desde `configuracion.CentroCostoCatalogo`
2. Crear migración desde `configuracion.DistribucionCentroCostoVigencia`
3. Migrar datos de `nomina.ProrrateoCentroCostos`
4. Validar integridad de datos migrados

**Archivos a crear:**
- `backend/apps/centros_costos/migrations/0002_migrar_catalogo.py`
- `backend/apps/centros_costos/migrations/0003_migrar_distribuciones.py`

**Criterio de completado:**
- Datos migrados correctamente
- Códigos EICE (ACU, ALC, ASE, ADM) creados
- Distribuciones por empresa migradas

---

### FASE 7: Conexión con módulo PRESUPUESTAL (2 días)

**Tareas:**
1. **CRÍTICO:** Actualizar `RubroPresupuestal.centro_costos` para usar FK al nuevo módulo
2. Actualizar `CDPDetalle.centro_costos` para usar nuevo módulo
3. Eliminar definiciones duplicadas en `presupuestal.domain.value_objects.tipos_presupuestales.py`
4. Actualizar serializers que usan centro de costos
5. Actualizar casos de uso de CDP que asignan centro de costos

**Archivos a modificar:**
- `backend/apps/presupuestal/infrastructure/models/rubro.py` - CAMBIAR A FK
- `backend/apps/presupuestal/infrastructure/models/cdp/cdp_detalle_model.py` - ACTUALIZAR
- `backend/apps/presupuestal/domain/value_objects/tipos_presupuestales.py` - ELIMINAR DUPLICADOS
- `backend/apps/presupuestal/presentation/serializers/rubro_serializer.py` - ACTUALIZAR
- `backend/apps/presupuestal/presentation/serializers/cdp/cdp_serializers.py` - ACTUALIZAR
- `backend/apps/presupuestal/application/use_cases/crear_cdp_use_case.py` - ACTUALIZAR

**Criterio de completado:**
- `RubroPresupuestal.centro_costos` es ForeignKey a `centros_costos.CentroCosto`
- `CDPDetalle.centro_costos` usa código del nuevo módulo
- Definiciones duplicadas eliminadas
- API de CDP asigna correctamente el centro de costo

---

### FASE 8: Conexión con módulo NÓMINA (2 días)

**Tareas:**
1. Actualizar `Empleado.centro_costo` para usar FK al nuevo módulo
2. Actualizar `ConfiguracionRubroNomina.centro_costos` para usar FK
3. Actualizar casos de uso de nómina que usan centros
4. Eliminar modelo `ProrrateoCentroCostos`
5. Actualizar `calcular_nomina_use_case.py` para usar nuevos servicios

**Archivos a modificar:**
- `backend/apps/nomina/infrastructure/models/empleados.py` - CAMBIAR A FK
- `backend/apps/nomina/infrastructure/models/configuracion_rubros.py` - CAMBIAR A FK
- `backend/apps/nomina/infrastructure/models/prorrateo.py` - ELIMINAR
- `backend/apps/nomina/presentation/serializers/empleado_serializers.py` - ACTUALIZAR
- `backend/apps/nomina/presentation/serializers/configuracion_serializers.py` - ACTUALIZAR
- `backend/apps/nomina/application/use_cases/calcular_nomina_use_case.py` - ACTUALIZAR
- `backend/apps/nomina/application/use_cases/crear_documentos_presupuestales_use_case.py` - ACTUALIZAR

**Criterio de completado:**
- Empleado usa FK al nuevo módulo
- ConfiguracionRubroNomina usa FK al nuevo módulo
- Modelo ProrrateoCentroCostos eliminado
- Cálculo de nómina usa servicios del nuevo módulo

---

### FASE 9: Conexión con módulo CONTABILIDAD (1 día)

**Tareas:**
1. Actualizar `AsientoContable.centro_costo` para usar FK al nuevo módulo
2. Eliminar modelo `CentroCosto` duplicado en contabilidad
3. Actualizar serializers de contabilidad

**Archivos a modificar:**
- `backend/apps/contabilidad/infrastructure/models/comprobante_model.py` - ACTUALIZAR FK
- `backend/apps/contabilidad/infrastructure/models/centro_costo_model.py` - ELIMINAR
- `backend/apps/contability/presentation/serializers/comprobante_serializer.py` - ACTUALIZAR

**Criterio de completado:**
- AsientoContable usa FK al nuevo módulo
- Modelo duplicado eliminado
- Serializers actualizados

---

### FASE 10: Frontend - Servicio unificado (1 día)

**Tareas:**
1. Crear servicio unificado de centros de costos
2. Actualizar tipos TypeScript
3. Eliminar servicios duplicados

**Archivos a crear:**
- `frontend/src/modules/centros-costos/services/centroCosto.service.ts` (nuevo)
- `frontend/src/modules/centros-costos/types/centroCosto.types.ts` (nuevo)

**Archivos a modificar:**
- `frontend/src/modules/configuracion/services/centrosCostosService.ts` - ACTUALIZAR URL
- `frontend/src/modules/contabilidad/services/centro-costo.service.ts` - ELIMINAR

**Criterio de completado:**
- Servicio unificado creado
- Tipos TypeScript unificados
- Servicios duplicados eliminados o redirigidos

---

### FASE 11: Frontend - Página de configuración (1 día)

**Tareas:**
1. Mover página `CentrosCostosPage` a módulo nuevo
2. Actualizar rutas
3. Actualizar navegación

**Archivos a crear:**
- `frontend/src/modules/centros-costos/pages/CentrosCostosPage.tsx`

**Archivos a modificar:**
- `frontend/src/routes/index.tsx` - ACTUALIZAR RUTAS
- `frontend/src/modules/configuracion/pages/CentrosCostosPage.tsx` - MANTENER COMO ALIAS

**Criterio de completado:**
- Página funciona en nuevo módulo
- Rutas actualizadas
- Navegación correcta

---

### FASE 12: Limpieza final (1 día)

**Tareas:**
1. Eliminar definiciones duplicadas en `configuracion.models`
2. Crear migraciones para eliminar tablas obsoletas
3. Actualizar documentación
4. Crear README del módulo

**Archivos a modificar:**
- `backend/apps/configuracion/models.py` - LIMPIAR
- `backend/apps/centros_costos/migrations/*_clean_obsolete.py` (nueva)
- `backend/apps/centros_costos/README.md` (nuevo)

**Archivos a eliminar:**
- `backend/apps/contabilidad/infrastructure/models/centro_costo_model.py`
- `backend/apps/nomina/infrastructure/models/prorrateo.py`
- `frontend/src/modules/contabilidad/services/centro-costo.service.ts`

**Criterio de completado:**
- Tablas obsoletas eliminadas
- Documentación actualizada
- README del módulo creado

---

## CONEXIÓN PRESUPUESTAL - DETALLE

### Requerimiento: Módulo presupuestal debe determinar centro de costo al crear CDPs

**Implementación en `crear_cdp_use_case.py`:**

```python
from apps.centros_costos.application.use_cases.obtener_centros_por_tipo_use_case import (
    ObtenerCentrosPorTipoUseCase
)
from apps.centros_costos.domain.value_objects.tipo_entidad import TipoEntidad

class CrearCDPUseCase:
    def ejecutar(self, crear_cdp_dto):
        # ... código existente ...

        # NUEVO: Determinar centros de costos según tipo de empresa
        tipo_entidad = crear_cdp_dto.empresa.tipo
        centros_disponibles = obtener_centros_use_case.ejecutar(tipo_entidad)

        # Para EICE: Asignar centros a detalles del CDP
        if tipo_entidad == TipoEntidad.EICE:
            for detalle_dto in crear_cdp_dto.detalles:
                rubro = detalle_dto.rubro
                # El rubro ya tiene centro_costos, lo usamos
                if rubro.centro_costos:
                    # Validar que el centro esté disponible para la empresa
                    if rubro.centro_costos not in centros_disponibles:
                        raise ValidationError(
                            f"Centro de costo {rubro.centro_costos} "
                            f"no está disponible para {tipo_entidad}"
                        )

        # Para PÚBLICA: Centro único
        else:
            # No asignar centro específico, o asignar uno por defecto
            pass
```

**Modificación en `RubroPresupuestal` model:**

```python
# ANTES:
centro_costos = models.CharField(
    max_length=3,
    choices=CentroCostos.choices,
    blank=True, null=True,
)

# DESPUÉS:
centro_costos = models.ForeignKey(
    'centros_costos.CentroCosto',
    on_delete=models.PROTECT,
    null=True,
    blank=True,
    verbose_name='Centro de Costos',
    related_name='rubros_presupuestales',
    limit_choices_to={'activo': True},
)
```

---

## MATRIZ DE RESPONSABILIDAD

| Fase | Responsable | Tiempo estimado |
|-------|-------------|-----------------|
| 1. Estructura del módulo | Backend Developer | 1 día |
| 2. Modelos de infraestructura | Backend Developer | 1 día |
| 3. Repositorios y Mappers | Backend Developer | 1 día |
| 4. Casos de uso y DTOs | Backend Developer | 1 día |
| 5. Viewsets y Serializers | Backend Developer | 1 día |
| 6. Migración de datos | Backend Developer | 2 días |
| 7. Conexión PRESUPUESTAL | Backend Developer | 2 días |
| 8. Conexión NÓMINA | Backend Developer | 2 días |
| 9. Conexión CONTABILIDAD | Backend Developer | 1 día |
| 10. Frontend - Servicio | Frontend Developer | 1 día |
| 11. Frontend - Página | Frontend Developer | 1 día |
| 12. Limpieza final | Backend Developer | 1 día |
| **TOTAL** | | **15 días** |

---

## CRITERIOS DE ACEPTACIÓN

### Backend
- [ ] Módulo `centros_costos` creado con estructura DDD
- [ ] Value Objects `TipoEntidad` y `CodigoCentroCosto` definidos
- [ ] Modelo `CentroCosto` con FK a `TipoEntidad`
- [ ] Modelo `DistribucionCentroCostos` con validación suma 100%
- [ ] API endpoints funcionando (Swagger disponible)
- [ ] Datos migrados desde módulos antiguos
- [ ] `presupuestal.RubroPresupuestal.centro_costos` usa FK
- [ ] `presupuestal.CDPDetalle.centro_costos` usa códigos
- [ ] `nomina.Empleado.centro_costo` usa FK
- [ ] `nomina.ConfiguracionRubroNomina.centro_costos` usa FK
- [ ] `nomina.ProrrateoCentroCostos` eliminado
- [ ] `contabilidad.AsientoContable.centro_costo` usa FK
- [ ] `contabilidad.CentroCosto` eliminado
- [ ] Todas las migraciones aplicadas sin errores

### Frontend
- [ ] Servicio unificado `centroCosto.service.ts` creado
- [ ] Tipos TypeScript unificados
- [ ] Página `CentrosCostosPage` funciona
- [ ] Conexión con nueva API funcionando

### Integración
- [ ] CDP se puede crear con asignación correcta de centro de costo
- [ ] Nómina usa el servicio de centros del nuevo módulo
- [ ] Contabilidad usa el servicio de centros del nuevo módulo

---

## RIESGOS Y MITIGACIÓN

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|-----------|------------|
| Pérdida de datos en migración | Media | Alto | Crear migración reversible con backup |
| Breaking changes en APIs existentes | Alta | Alto | Mantener compatibilidad, deprecación gradual |
| Problemas de rendimiento con FKs | Baja | Medio | Usar select_related y prefetch_related |
| Tiempo mayor al estimado | Media | Medio | Priorizar funcionalidad crítica |

---

## RECURSOS REQUERIDOS

- Backend Developer (1 FTE x 15 días)
- Frontend Developer (0.5 FTE x 2 días)
- Acceso a base de datos de desarrollo
- Acceso a repositorio Git
- Entorno de pruebas (Staging)

---

## PRÓXIMOS PASOS

1. Revisar y aprobar este plan
2. Iniciar FASE 1: Creación de estructura del módulo
3. Validar criterios de aceptación tras cada fase
4. Deploy a staging tras fase 7 (migración de datos)
5. Testing de integración tras fase 9
6. Deploy a producción tras fase 12
