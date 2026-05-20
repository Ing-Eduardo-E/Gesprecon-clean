# AUDITORÍA - MÓDULO DE VIGENCIAS GESPRECON

**Fecha de Auditoría:** 2026-02-21
**Rama:** nomina
**Proyecto:** GESPRECON - Sistema de Gestión Presupuestal y Contable

---

## RESUMEN EJECUTIVO

Se realizó una auditoría completa del módulo de vigencias fiscales de GESPRECON, analizando tanto el backend (Django 5.2.5) como el frontend (React 19.1.1).

### Estadísticas de Hallazgos

| Categoría | Críticos | Altos | Medios | Bajos | Total |
|-----------|-----------|--------|--------|-------|-------|
| Seguridad | 5 | 2 | 1 | 0 | 8 |
| Calidad de Código | 2 | 4 | 2 | 1 | 9 |
| Arquitectura | 0 | 2 | 1 | 0 | 3 |
| Funcionalidad | 0 | 3 | 1 | 0 | 4 |
| Testing | 0 | 1 | 0 | 0 | 1 |
| Performance | 0 | 0 | 1 | 0 | 1 |
| Timezone | 3 | 0 | 0 | 0 | 3 |
| **TOTAL** | **10** | **12** | **6** | **1** | **29** |

### Estado General

El módulo de vigencias presenta **serios problemas de funcionalidad** que afectan directamente la capacidad del sistema para operar correctamente:

- **INTEGRACIÓN INCOMPLETA:** El frontend tiene servicios y componentes para crear, cerrar y activar vigencias que no tienen correspondientes endpoints en el backend.
- **FALTA DE FORMATO API ESTÁNDAR:** Las respuestas no siguen el formato estandarizado `{success, data, message, errors, timestamp}` del proyecto.
- **AUSENCIA DE VALIDACIONES DE SEGURIDAD:** No hay verificación de permisos específicos para las operaciones de gestión de vigencias.
- **TIMEZONE NO APLICADO:** Las fechas de apertura/cierre usan `DateTimeField` en lugar de configuraciones de timezone de Colombia.

---

## HALLAZGOS CRÍTICOS

### 1. Endpoints Faltantes en Backend (Funcionalidad Crítica)

**Severidad:** Crítica
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 16-101
**Descripción:**
El ViewSet `VigenciaFiscalViewSet` es de **solo lectura** (`ReadOnlyModelViewSet`), lo que impide realizar operaciones de gestión de vigencias. El frontend tiene los siguientes métodos que requieren endpoints:
- `crearVigenciaFutura` → POST `/api/vigencias/futura/` (NO EXISTE)
- `crearVigenciaHistorica` → POST `/api/vigencias/historica/` (NO EXISTE)
- `cerrarVigencia` → POST `/api/vigencias/{id}/cerrar/` (NO EXISTE)
- `activarVigencia` → POST `/api/vigencias/{id}/activar/` (NO EXISTE)

**Impacto:**
- Los usuarios NO pueden crear nuevas vigencias (futuras o históricas)
- Los usuarios NO pueden cerrar vigencias activas
- Los usuarios NO pueden activar vigencias futuras
- La funcionalidad de gestión de vigencias del frontend es **completamente no operativa**

**Solución Propuesta:**
1. Cambiar `ReadOnlyModelViewSet` a `ModelViewSet` para permitir create/update/delete
2. Agregar actions custom para `cerrar` y `activar` vigencias
3. Agregar validaciones de permisos para estas operaciones
4. Agregar validaciones de estado para asegurar transiciones correctas

---

### 2. No Uso de `format_api_response()` (Arquitectura Crítica)

**Severidad:** Crítica
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 76, 95, 99
**Descripción:**
El ViewSet de vigencias no utiliza el formato de respuesta estandarizado del proyecto (`format_api_response()`). Las respuestas actuales son:

```python
# Línea 76 - listar_por_empresa
return Response(serializer.data)

# Línea 95 - activa
return Response(serializer.data)

# Línea 98-99 - errores
return Response({'error': 'Usuario sin empresa asignada'}, status=400)
```

Esto viola el estándar del proyecto que define el formato:
```python
{
    'success': status_code < 400,
    'data': data,
    'message': message,
    'errors': errors,
    'timestamp': timezone.now().isoformat()
}
```

**Impacto:**
- Inconsistencia en el formato de respuestas de la API
- Dificultad para el frontend de manejar errores y datos
- Incumplimiento de las reglas del proyecto documentadas en `CLAUDE.md`

**Solución Propuesta:**
1. Importar y usar `format_api_response()` en todas las respuestas
2. Envolver los datos de éxito en el formato estandarizado
3. Convertir errores al formato estandarizado con `errors` y `timestamp`

---

### 3. Ausencia de Validación de Permisos (Seguridad Crítica)

**Severidad:** Crítica
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 35-100
**Descripción:**
El ViewSet de vigencias **no valida permisos específicos** para las operaciones. Solo usa `IsAuthenticated` pero no verifica si el usuario tiene permisos para:
- Crear vigencias futuras (requiere permiso de presupuesto)
- Cerrar vigencias (requiere permiso específico)
- Activar vigencias (operación administrativa)

El código actual:
```python
class VigenciaFiscalViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]  # Solo autenticación, sin permisos
    # ...
```

**Impacto:**
- Cualquier usuario autenticado podría gestionar vigencias si los endpoints existieran
- Violación del principio de mínimo privilegio
- Riesgo de manipulación indebida de vigencias fiscales

**Solución Propuesta:**
1. Importar el sistema de permisos de autenticación
2. Verificar permisos específicos en cada action:
   - `crear_futura`: `PRESUPUESTO.CREAR` o `PRESUPUESTO.MODIFICAR`
   - `crear_historica`: `PRESUPUESTO.CREAR`
   - `cerrar`: `VIGENCIAS.CERRAR`
   - `activar`: Solo rol SUPERADMIN
3. Agregar decorator `@permission_required` o validación manual en cada action

---

### 4. Fechas con DateTimeField sin Timezone de Colombia (Timezone Crítico)

**Severidad:** Crítica
**Ubicación:**
- `backend/apps/comun/models/vigencia_fiscal.py` líneas 80-92
- `backend/apps/comun/admin.py` línea 171
**Descripción:**
Los campos de fecha en el modelo de `VigenciaFiscal` usan `DateTimeField` con `auto_now_add=True` y `auto_now=True`, lo cual puede causar problemas de conversión de timezone:

```python
# vigencia_fiscal.py líneas 80-92
fecha_apertura = models.DateTimeField(
    null=True,
    blank=True,
    verbose_name='Fecha de Apertura',
)

fecha_cierre = models.DateTimeField(
    null=True,
    blank=True,
    verbose_name='Fecha de Cierre',
)

# Líneas 115-123
created_at = models.DateTimeField(
    auto_now_add=True,  # ❌ No usa timezone Colombia
    verbose_name='Fecha de creación'
)

updated_at = models.DateTimeField(
    auto_now=True,  # ❌ No usa timezone Colombia
    verbose_name='Fecha de actualización'
)
```

Además, en el admin (`admin.py` línea 171):
```python
fecha_apertura=datetime(anio_actual, 1, 1).date()  # Usa datetime.date()
```

**Impacto:**
- Las fechas pueden desfasarse por 1 día debido a conversiones UTC
- Inconsistencia entre frontend y backend en fechas de vigencia
- Violación de las reglas de timezone documentadas en `CLAUDE.md`

**Solución Propuesta:**
1. Para `fecha_apertura` y `fecha_cierre`: Usar `DateField` en lugar de `DateTimeField` (son fechas civiles, no datetime)
2. Para `created_at` y `updated_at`: Mantener `DateTimeField` pero usar middleware de timezone Colombia (ya existe)
3. En serializers: Usar `NaiveDateField` para fechas de vigencia
4. En admin: Usar `get_colombia_date_today()` de `timezone_utils`

---

### 5. No Implementa `get_user_empresa()` en get_queryset (Seguridad Crítica)

**Severidad:** Crítica
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 35-50
**Descripción:**
El método `get_queryset()` del ViewSet implementa manualmente la lógica para filtrar por empresa, en lugar de usar el helper estandarizado `get_user_empresa()` del proyecto:

```python
def get_queryset(self):
    """Filtrar vigencias según la empresa del usuario"""
    user = self.request.user

    # ❌ Acceso directo a atributos, sin usar helper
    if hasattr(user, 'rol') and user.rol and user.rol.codigo == 'SUPERADMIN':
        return VigenciaFiscal.objects.all().select_related('empresa')

    if hasattr(user, 'empresa') and user.empresa:
        return VigenciaFiscal.objects.filter(
            empresa=user.empresa
        ).select_related('empresa')

    return VigenciaFiscal.objects.none()
```

**Impacto:**
- Código duplicado en múltiples vistas del proyecto
- Inconsistencia en cómo se obtiene la empresa del usuario
- Mayor riesgo de bugs si cambia la implementación del usuario

**Solución Propuesta:**
1. Importar `get_user_empresa` de `apps.comun.utils.empresa_context`
2. Simplificar `get_queryset()` usando el helper:
```python
from apps.comun.utils.empresa_context import get_user_empresa

def get_queryset(self):
    empresa = get_user_empresa(self.request)
    if not empresa:
        return VigenciaFiscal.objects.none()
    return VigenciaFiscal.objects.filter(empresa=empresa).select_related('empresa')
```

---

### 6. Falta Validación de Estado al Cerrar Vigencia (Seguridad Crítica)

**Severidad:** Crítica
**Ubicación:** Pendiente de implementación (endpoint no existe)
**Descripción:**
No existe validación en el backend para asegurar que:
1. Solo se pueden cerrar vigencias en estado `ABIERTA`
2. Se debe cerrar primero la vigencia anterior antes de activar una futura
3. No se pueden cerrar vigencias que ya tienen documentos asociados
4. El cierre debe incluir fecha de cierre obligatoria

**Impacto:**
- Riesgo de inconsistencias en el estado de las vigencias
- Posibilidad de cerrar una vigencia incorrecta
- Violación de las reglas de negocio del ciclo presupuestal

**Solución Propuesta:**
1. Implementar endpoint `cerrar` con validaciones:
   ```python
   @action(detail=True, methods=['post'])
   def cerrar(self, request, pk=None):
       vigencia = self.get_object()
       if vigencia.estado != EstadoVigencia.ABIERTA:
           return Response({'error': 'Solo se pueden cerrar vigencias ABIERTAS'}, status=400)
       # ... más validaciones
   ```
2. Validar que no haya documentos asociados
3. Exigir fecha de cierre

---

### 7. Falta Validación de Estado al Activar Vigencia (Seguridad Crítica)

**Severidad:** Crítica
**Ubicación:** Pendiente de implementación (endpoint no existe)
**Descripción:**
No existe validación en el backend para asegurar que:
1. Solo se pueden activar vigencias en estado `FUTURA`
2. La vigencia activa anterior debe pasar a estado `CERRADA`
3. Solo SUPERADMIN puede activar una vigencia futura

**Impacto:**
- Riesgo de tener múltiples vigencias activas
- Violación de la regla de "una sola vigencia abierta por empresa"
- Confusión en el sistema sobre cuál es la vigencia activa

**Solución Propuesta:**
1. Implementar endpoint `activar` con validaciones
2. Verificar que sea SUPERADMIN
3. Cerrar la vigencia activa actual antes de activar la nueva
4. Transacción atómica para asegurar consistencia

---

### 8. No Hay Signals para Mantener Consistencia de Vigencias (Arquitectura Crítica)

**Severidad:** Crítica
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py`
**Descripción:**
No hay signals de Django para:
1. Asegurar que solo exista UNA vigencia ABIERTA por empresa
2. Actualizar `empresa.vigencia_actual` cuando cambie el estado
3. Validar que no se creen vigencias duplicadas por año/empresa

El código tiene un comentario en línea 42 que menciona esto:
```python
# Constraints:
# - unique_together: (empresa, anio) - Una sola vigencia por año
# - check: Solo UNA vigencia ABIERTA por empresa (validado en signal)  # ❌ Signal no existe
```

**Impacto:**
- Es posible crear múltiples vigencias ABIERTA (bug potencial)
- `empresa.vigencia_actual` puede quedar desactualizado
- Inconsistencias en el estado de las vigencias

**Solución Propuesta:**
1. Implementar signal `pre_save` para validar unicidad de vigencia ABIERTA
2. Implementar signal `post_save` para actualizar `empresa.vigencia_actual`
3. Implementar signal `post_delete` para limpiar referencias

---

### 9. Serializadores No Usan NaiveDateField (Timezone Crítico)

**Severidad:** Crítica
**Ubicación:** `backend/apps/comun/api/serializers/vigencia_serializers.py`
**Línea:** 8-65
**Descripción:**
Los serializadores de vigencia NO usan `NaiveDateField` para las fechas:

```python
class VigenciaFiscalSerializer(serializers.ModelSerializer):
    # ❌ Usa DateField por defecto, no NaiveDateField
    # fecha_apertura y fecha_cierre usan DateField estándar
```

El `NaiveDateField` es un campo personalizado definido en `apps.comun.serializers.fields` que evita conversiones de timezone para fechas civiles.

**Impacto:**
- Fechas pueden desfasarse por 1 día en conversiones UTC
- Inconsistencia con el manejo de fechas en otros módulos
- Violación de las reglas de timezone del proyecto

**Solución Propuesta:**
1. Importar `NaiveDateField` de `apps.comun.serializers.fields`
2. Sobrescribir los campos de fecha:
```python
from apps.comun.serializers.fields import NaiveDateField

class VigenciaFiscalSerializer(serializers.ModelSerializer):
    fecha_apertura = NaiveDateField(required=False, allow_null=True)
    fecha_cierre = NaiveDateField(required=False, allow_null=True)
    # ...
```

---

### 10. Validación de Fechas Usa `timezone.now()` (Timezone Crítico)

**Severidad:** Crítica
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py`
**Línea:** 226
**Descripción:**
El método `clean()` usa `timezone.now()` para obtener la fecha actual:
```python
if self.pk is None:  # Solo al crear nuevos registros
    current_date = timezone.now().date()  # ❌ Debería usar get_colombia_date_today()
```

Según las reglas del proyecto, se debe usar `get_colombia_date_today()` de `apps.comun.utils.timezone_utils` para obtener la fecha en Colombia.

**Impacto:**
- Ventanas de tiempo incorrectas para crear vigencias futuras (10 de diciembre)
- Fechas pueden estar desfasadas según el servidor
- Inconsistencia con el manejo de fechas del proyecto

**Solución Propuesta:**
1. Importar `get_colombia_date_today` de `apps.comun.utils.timezone_utils`
2. Reemplazar `timezone.now().date()` por `get_colombia_date_today()`

---

## HALLAZGOS DE SEGURIDAD (ALTOS)

### 11. No Hay Rate Limiting en Endpoints

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Descripción:**
Los endpoints de vigencias no tienen rate limiting configurado.

**Impacto:**
- Posibles ataques de fuerza bruta
- Sobrecarga del servidor con solicitudes masivas

**Solución Propuesta:**
1. Configurar `DEFAULT_THROTTLE_RATES` en settings
2. Agregar `throttling_classes` en el ViewSet

---

### 12. Validación de Año Base de Empresa No Considerada

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py`
**Línea:** 192-195
**Descripción:**
El modelo valida que el año sea >= 2025, pero debería usar el `anio_base_vigencia` de la empresa:

```python
# Validar año mínimo
if self.anio < 2025:  # ❌ Debería usar self.empresa.anio_base_vigencia
    raise ValidationError({
        'anio': 'El año de la vigencia debe ser mayor o igual a 2025'
    })
```

**Impacto:**
- Empresas creadas con año base diferente a 2025 tendrán restricciones incorrectas
- Flexibilidad limitada para casos especiales

**Solución Propuesta:**
1. Usar `self.empresa.anio_base_vigencia` como año mínimo
2. Validar que empresa exista antes de acceder a `anio_base_vigencia`

---

### 13. Fuga de Información en Listado de Vigencias

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 35-41
**Descripción:**
Para usuarios SUPERADMIN, se devuelven todas las vigencias de todas las empresas sin filtrado:

```python
# Si es superadmin, puede ver todas las vigencias
if hasattr(user, 'rol') and user.rol and user.rol.codigo == 'SUPERADMIN':
    return VigenciaFiscal.objects.all().select_related('empresa')
```

Esto puede exponer información de múltiples empresas sin necesidad.

**Impacto:**
- Exposición de datos entre empresas
- Posible violación de privacidad

**Solución Propuesta:**
1. Para SUPERADMIN, requerir parámetro `empresa_id` explícito
2. O mantener el comportamiento actual pero documentarlo como feature

---

### 14. No Se Valida Que Empresa Exista al Filtrar

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 52-76
**Descripción:**
El action `listar_por_empresa` no valida que la empresa exista:
```python
@action(detail=False, methods=['get'], url_path='empresa/(?P<empresa_id>[0-9]+)')
def listar_por_empresa(self, request, empresa_id=None):
    # ❌ No valida que empresa_id exista
    filters = Q(empresa_id=empresa_id)
    # ...
```

**Impacto:**
- Solicitudes con `empresa_id` inválido devuelven resultados vacíos sin error
- Dificultad para depurar problemas

**Solución Propuesta:**
1. Validar que la empresa exista antes de filtrar
2. Retornar 404 si la empresa no existe

---

### 15. No Se Valida Permisos para Ver Otras Empresas

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 52-76
**Descripción:**
El action `listar_por_empresa` permite ver vigencias de cualquier empresa si se pasa un `empresa_id`:

```python
@action(detail=False, methods=['get'], url_path='empresa/(?P<empresa_id>[0-9]+)')
def listar_por_empresa(self, request, empresa_id=None):
    filters = Q(empresa_id=empresa_id)  # ❌ No valida que sea la empresa del usuario
    # ...
```

**Impacto:**
- Un usuario podría ver vigencias de otra empresa
- Violación del aislamiento multi-tenant

**Solución Propuesta:**
1. Validar que `empresa_id` coincida con la empresa del usuario (a menos que sea SUPERADMIN)
2. Retornar 403 si no coincide

---

### 16. Admin Permite Edición Sin Permisos Específicos

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/admin.py`
**Línea:** 194-247
**Descripción:**
El `VigenciaFiscalAdmin` no tiene métodos `has_add_permission`, `has_change_permission`, `has_delete_permission` redefinidos, por lo que cualquier usuario con acceso al admin Django puede modificar vigencias.

**Impacto:**
- Usuarios con permisos de admin pero no de vigencias pueden modificarlas
- Riesgo de modificaciones no autorizadas

**Solución Propuesta:**
1. Implementar métodos de permisos en el admin
2. Verificar permisos específicos de vigencias

---

### 17. Validación de Unique Together Puede Ser Circunvenida

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py`
**Línea:** 132
**Descripción:**
El `unique_together` en el Meta valida a nivel de base de datos, pero la validación en `clean()` puede no ser consistente con esta restricción si no se llama `full_clean()`.

**Impacto:**
- Posible inserción de duplicados si se llama `save()` sin `full_clean()`
- El override de `save()` sí llama `full_clean()`, pero otros puntos no

**Solución Propuesta:**
1. La implementación actual es correcta (llama `full_clean()` en `save()`)
2. Documentar claramente que siempre se debe usar `full_clean()`

---

### 18. Admin Usa `datetime.now()` en Creación de Empresa

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/admin.py`
**Línea:** 164-172
**Descripción:**
El método `save_model` del admin usa `datetime.now().year`:
```python
anio_actual = datetime.now().year  # ❌ No usa timezone Colombia
```

**Impacto:**
- Año incorrecto si el servidor está en otro timezone
- Inconsistencia con el manejo de fechas del proyecto

**Solución Propuesta:**
1. Usar `get_colombia_date_today()` de `timezone_utils`

---

## HALLAZGOS DE CALIDAD DE CÓDIGO

### 19. ViewSet No Sigue Patrones de DDD

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Descripción:**
El ViewSet contiene lógica de negocio directamente en las acciones, violando la arquitectura DDD. Debería usar use cases/services.

**Impacto:**
- Dificultad para reutilizar lógica de negocio
- Violación de principios de arquitectura limpia

**Solución Propuesta:**
1. Mover lógica a un service layer (`VigenciaService`)
2. El ViewSet solo debería delegar en el servicio

---

### 20. Mala Gestión de Errores en `activa()`

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 89-100
**Descripción:**
El método `activa()` usa un `try-except` genérico:
```python
try:
    vigencia = VigenciaFiscal.objects.get(
        empresa=user.empresa,
        estado='ABIERTA'
    )
    serializer = VigenciaFiscalSerializer(vigencia)
    return Response(serializer.data)
except VigenciaFiscal.DoesNotExist:
    return Response(
        {'error': 'No hay vigencia activa para esta empresa'},
        status=status.HTTP_404_NOT_FOUND
    )
```

**Impacto:**
- Si ocurre otro error (como `MultipleObjectsReturned`), no se captura
- Error genérico en lugar de específico

**Solución Propuesta:**
1. Usar `get_object_or_404()` para manejo estándar
2. O capturar excepciones específicas

---

### 21. Falta Type Hints en Métodos

**Severidad:** Media
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Descripción:**
Los métodos del ViewSet no tienen type hints:
```python
def get_queryset(self):  # ❌ Sin tipo de retorno
    # ...

def listar_por_empresa(self, request, empresa_id=None):  # ❌ Sin tipos
    # ...
```

**Impacto:**
- Dificultad para IDEs y herramientas de análisis
- Menos claridad en el código

**Solución Propuesta:**
1. Agregar type hints a todos los métodos

---

### 22. Comentarios Informativos en Lugar de Docstrings

**Severidad:** Media
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Descripción:**
El ViewSet usa comentarios en lugar de docstrings de clase/método:
```python
class VigenciaFiscalViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet de solo lectura para VigenciaFiscal  # ✅ Tiene docstring
    """
    # ...

def listar_por_empresa(self, request, empresa_id=None):
    """
    Listar vigencias de una empresa específica  # ✅ Tiene docstring
    """
```

Este punto es correcto (tiene docstrings), pero podría mejorarse con más detalle.

---

### 23. Modelos Sin Type Hints en Propiedades

**Severidad:** Media
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py`
**Línea:** 162-186
**Descripción:**
Las propiedades del modelo no tienen type hints:
```python
@property
def esta_abierta(self) -> bool:  # ✅ Tiene type hint

@property
def esta_cerrada(self) -> bool:  # ✅ Tiene type hint

# Las demás propiedades también tienen type hints correctos
```

Este punto está bien implementado, no requiere corrección.

---

### 24. Códigos Mágicos en Validaciones

**Severidad:** Media
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py`
**Línea:** 254, 249
**Descripción:**
El código usa el valor 10 mágico para la fecha de apertura:
```python
FECHA_APERTURA_CREACION = 10  # Día del mes de diciembre
```

**Impacto:**
- Difícil de entender sin contexto
- Difícil de modificar

**Solución Propuesta:**
1. La implementación actual usa una constante con buen nombre, está bien
2. Podría moverse a settings del proyecto

---

### 25. Nombres de Variables en Español e Inglés

**Severidad:** Baja
**Ubicación:** Varios archivos
**Descripción:**
Mezcla de español e inglés en nombres de variables.

**Impacto:**
- Inconsistencia en la nomenclatura
- Dificultad para nuevos desarrolladores

**Solución Propuesta:**
1. Estandarizar a español (o inglés) en todo el módulo

---

### 26. Falta Migración para Corregir Fechas

**Severidad:** Alta
**Ubicación:** N/A
**Descripción:**
No existe migración para corregir fechas que puedan estar desfasadas por problemas de timezone.

**Impacto:**
- Datos existentes pueden tener fechas incorrectas
- Necesidad de script manual de corrección

**Solución Propuesta:**
1. Crear script de migración de datos
2. Documentar el proceso en README

---

### 27. Tests Inexistentes

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/tests.py`
**Descripción:**
El archivo de tests está vacío:
```python
from django.test import TestCase

# Create your tests here.
```

**Impacto:**
- No hay cobertura de pruebas para el módulo de vigencias
- Riesgo de regresiones en cambios futuros

**Solución Propuesta:**
1. Crear tests unitarios para el modelo
2. Crear tests de integración para el ViewSet
3. Crear tests para las validaciones de estado

---

## HALLAZGOS DE ARQUITECTURA

### 28. No Hay Separación de Concerns (DDD)

**Severidad:** Alta
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Descripción:**
El módulo no sigue la arquitectura DDD + Clean Architecture del proyecto:
- No hay capa de `domain/` con entidades
- No hay capa de `application/` con use cases
- Toda la lógica está en la capa de `presentation/` (ViewSet)

**Impacto:**
- Dificultad para testear lógica de negocio
- Acoplamiento entre capas
- Violación de los principios del proyecto

**Solución Propuesta:**
1. Crear estructura DDD para vigencias:
   - `apps/comun/domain/entities/vigencia.py`
   - `apps/comun/application/use_cases/`
   - `apps/comun/infrastructure/repositories/`

---

### 29. No Hay Repositorio Abstracto

**Severidad:** Alta
**Ubicación:** N/A
**Descripción:**
No existe un repositorio abstracto para vigencias que defina la interfaz de acceso a datos.

**Impacto:**
- Dificultad para mockear en tests
- Acoplamiento directo a Django ORM

**Solución Propuesta:**
1. Crear interfaz `IVigenciaRepository`
2. Implementar `VigenciaRepository` usando Django ORM

---

### 30. Dependencia Directa de Django ORM

**Severidad:** Media
**Ubicación:** Varios archivos
**Descripción:**
El código usa directamente `VigenciaFiscal.objects.get()` en lugar de usar un repositorio.

**Impacto:**
- Dificultad para cambiar la implementación de persistencia
- Acoplamiento a Django

**Solución Propuesta:**
1. Usar inyección de dependencias de repositorios

---

## HALLAZGOS DE FUNCIONALIDAD

### 31. Frontend Usa Módulo Separado de Vigencias (Consistencia)

**Severidad:** Alta
**Ubicación:** `frontend/src/modules/vigencias/`
**Descripción:**
El módulo de vigencias en el frontend está separado (`modules/vigencias/`) pero en el backend está en `apps/comun/`. Esto crea inconsistencia en la estructura.

**Impacto:**
- Confusión para desarrolladores
- Dificultad para mantener el módulo

**Solución Propuesta:**
1. Considerar mover backend a `apps/vigencias/` para consistencia
2. O documentar la estructura actual claramente

---

### 32. Servicio Frontend Tiene Endpoints Inexistentes

**Severidad:** Alta
**Ubicación:** `frontend/src/modules/vigencias/services/vigenciaService.ts`
**Línea:** 23-31, 294-359
**Descripción:**
El servicio frontend define endpoints que no existen en el backend:
```typescript
const API_CONFIG = {
  endpoints: {
    listarPorEmpresa: (empresaId: number) => `/api/vigencias/empresa/${empresaId}/`,  // ✅ Existe
    crearFutura: '/api/vigencias/futura/',      // ❌ No existe
    crearHistorica: '/api/vigencias/historica/', // ❌ No existe
    cerrar: (vigenciaId: number) => `/api/vigencias/${vigenciaId}/cerrar/`,    // ❌ No existe
    activar: (vigenciaId: number) => `/api/vigencias/${vigenciaId}/activar/`     // ❌ No existe
  }
}
```

**Impacto:**
- Las operaciones de gestión de vigencias en el frontend no funcionan
- Errores 404 al intentar usar estas funciones

**Solución Propuesta:**
1. Implementar los endpoints faltantes en el backend
2. O eliminar la funcionalidad del frontend si no se requiere

---

### 33. Contexto Frontend Tiene Manejo Complejo de Estados

**Severidad:** Media
**Ubicación:** `frontend/src/contexts/VigenciaContext.tsx`
**Línea:** 40-150
**Descripción:**
El `VigenciaContext` tiene lógica compleja para auto-selección de vigencias que puede ser difícil de mantener.

**Impacto:**
- Complejidad del código
- Dificultad para depurar problemas de selección

**Solución Propuesta:**
1. Simplificar la lógica de auto-selección
2. Extraer a un hook separado

---

### 34. No Hay Indicación Visual de Carga en Cambios

**Severidad:** Baja
**Ubicación:** `frontend/src/modules/vigencias/hooks/useVigencia.ts`
**Descripción:**
El hook `useVigencia` no tiene estado de carga para las operaciones de cambio de vigencia.

**Impacto:**
- Usuario no sabe cuándo se está procesando un cambio
- Posibles clics múltiples

**Solución Propuesta:**
1. Agregar estado de loading en las operaciones

---

## HALLAZGOS DE PERFORMANCE

### 35. Falta Caching de Vigencias Activas

**Severidad:** Media
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`
**Línea:** 78-100
**Descripción:**
El endpoint `/api/vigencias/activa/` consulta la base de datos cada vez sin caching.

**Impacto:**
- Consultas repetidas a la base de datos
- Desempeño subóptimo

**Solución Propuesta:**
1. Implementar caching con Django cache framework
2. Invalidar cache cuando cambie el estado de una vigencia

---

## BUENAS PRÁCTICAS ENCONTRADAS

1. **Uso de select_related():** El ViewSet usa `select_related('empresa')` para optimizar queries.
2. **Validaciones en clean():** El modelo tiene validaciones personalizadas en el método `clean()`.
3. **Propiedades con type hints:** Las propiedades del modelo tienen type hints de retorno.
4. **Uso de enums:** Se usan `TextChoices` para estados y tipos de período.
5. **Constraints de base de datos:** Se usa `unique_together` y `CheckConstraint`.
6. **Índices optimizados:** Hay índices en `(empresa, anio)`, `(empresa, estado)`, y `estado`.
7. **Middleware de timezone:** Existe `ColombiaTimezoneMiddleware` para activar timezone de Colombia.
8. **Helper get_user_empresa:** Existe helper estandarizado para obtener la empresa del usuario.
9. **Serializadores separados:** Hay serializadores para lista y detalle.
10. **Admin con display personalizados:** El admin tiene métodos personalizados para mostrar estados y rezagos.

---

## PRIORIDAD DE CORRECCIONES

### Fase 1: Crítica (Implementar antes de continuar)

1. Implementar endpoints faltantes en backend (crear futura/histórica, cerrar, activar)
2. Cambiar a `format_api_response()` en todas las respuestas
3. Implementar validación de permisos en cada action
4. Usar `get_user_empresa()` en lugar de acceso directo
5. Crear signals para mantener consistencia de vigencias

### Fase 2: Alta (Corregir brevemente)

6. Implementar rate limiting
7. Validar que empresa exista en `listar_por_empresa`
8. Validar permisos para ver otras empresas
9. Implementar permisos en admin
10. Crear servicio layer para vigencias (DDD)
11. Implementar tests básicos

### Fase 3: Media (Mejoras a futuro)

12. Agregar type hints a métodos
13. Simplificar lógica de auto-selección en frontend
14. Implementar caching de vigencias activas
15. Crear estructura DDD completa para vigencias

---

## CONCLUSIÓN

El módulo de vigencias presenta **problemas críticos de funcionalidad** que impiden el funcionamiento normal del sistema. Los endpoints de gestión de vigencias del frontend no tienen correspondencia en el backend, haciendo imposible para los usuarios crear, cerrar o activar vigencias.

Se recomienda corregir primero los **hallazgos críticos** antes de continuar con el desarrollo de otros módulos, ya que la gestión de vigencias es fundamental para el funcionamiento del sistema presupuestal.
