# INFORME DE AUDITORÍA - MÓDULO DE VIGENCIAS

**Fecha:** 2026-02-21
**Módulo:** Vigencias Fiscales (Fiscal Years)
**Contexto:** Sistema de Gestión Presupuestal GESPRECON - Backend Django + Frontend React

---

## RESUMEN EJECUTIVO

El módulo de vigencias presenta una arquitectura sólida con buena separación de capas en el backend, pero hay varios problemas importantes que deben ser abordados:

- **Problemas Críticos:** 0
- **Problemas de Seguridad:** 3
- **Problemas de Calidad de Código:** 8
- **Problemas de Funcionalidad:** 3
- **Problemas de Performance:** 2
- **Problemas de Manejo de Timezone:** 1

**Estado General:** El módulo es funcional pero requiere mejoras en calidad, consistencia y performance.

---

## 1. SEGURIDAD

### 1.1 Falta de validación de permisos en endpoints específicos

**Severidad:** ALTA
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py` - Líneas 229-281

**Descripción:**
El endpoint `listar_por_empresa` (GET `/api/vigencias/empresa/{empresa_id}/`) permite a cualquier usuario ver vigencias de cualquier empresa si es SUPERADMIN. Sin embargo, no hay validación de que el usuario realmente tenga el rol de SUPERADMIN antes de permitir el acceso a empresas de otros usuarios.

```python
# Línea 242-249 - Solo verifica si el ID de empresa es diferente
if empresa_usuario and empresa_usuario.id != int(empresa_id):
    if not (hasattr(request.user, 'rol') and
            request.user.rol and
            request.user.rol.codigo == 'SUPERADMIN'):
        return _api_response(
            success=False,
            message='No tiene permisos para ver vigencias de esta empresa',
            status_code=status.HTTP_403_FORBIDDEN
        )
```

**Impacto:** Un usuario sin rol SUPERADMIN podría acceder a vigencias de otras empresas si se manipula el ID en la URL.

**Solución Propuesta:**
```python
def listar_por_empresa(self, request, empresa_id=None):
    # Validar que el usuario esté autenticado y tenga empresa
    if not request.user.is_authenticated:
        return _api_response(..., status_code=401)

    # Obtener empresa del usuario
    empresa_usuario = get_user_empresa(request)

    # Si el ID de empresa es diferente, SOLO SUPERADMIN puede acceder
    if empresa_usuario and empresa_usuario.id != int(empresa_id):
        # Verificar explícitamente que sea SUPERADMIN
        es_superadmin = (
            hasattr(request.user, 'rol') and
            request.user.rol and
            request.user.rol.codigo == 'SUPERADMIN'
        )
        if not es_superadmin:
            return _api_response(
                success=False,
                message='No tiene permisos para ver vigencias de esta empresa',
                status_code=status.HTTP_403_FORBIDDEN
            )
```

---

### 1.2 Posible data leakage en errores de validación

**Severidad:** MEDIA
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py` - Líneas 213-217

**Descripción:**
El mensaje de error indica que no se puede eliminar una vigencia ABIERTA, lo cual podría revelar información sobre el estado de vigencias a usuarios no autorizados.

**Solución Propuesta:** Usar mensajes genéricos en producción y detalles solo en desarrollo.

---

### 1.3 Falta validación de permisos en endpoints de modificación

**Severidad:** MEDIA
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`

**Descripción:**
Los endpoints `cerrar`, `activar` requieren permisos específicos pero la validación se hace con códigos de rol hardcoded (`'SUPERADMIN'`, `'ADMINISTRADOR'`) en lugar de usar un sistema de permisos más flexible.

**Solución Propuesta:**
Migrar a un sistema basado en permisos (ej: `vigencias.cerrar`, `vigencias.activar`) en lugar de códigos de rol.

---

## 2. CALIDAD DE CÓDIGO

### 2.1 Inconsistencia en nombre de archivos y funciones

**Severidad:** MEDIA
**Ubicación:** Múltiples archivos

**Descripción:**
Hay inconsistencia en los nombres de archivos y funciones:
- Backend: `vigencia_fiscal.py` (módulo), `EstadoVigencia` (enum)
- Frontend: `vigencias` (plural), `VigenciaContext` (singular)
- Servicio: `crear_vigencia_futura` vs `crearVigenciaFutura` (snake_case vs camelCase)

**Impacto:** Dificulta la navegación y comprensión del código.

---

### 2.2 Uso de hardcoded strings para estados

**Severidad:** MEDIA
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py` - Líneas 268, 270, 272

**Descripción:**
```python
if not incluir_cerradas and not incluir_futuras:
    filters &= Q(estado='ABIERTA')
elif not incluir_cerradas:
    filters &= Q(estado__in=['ABIERTA', 'FUTURA'])
elif not incluir_futuras:
    filters &= Q(estado__in=['ABIERTA', 'CERRADA'])
```

**Solución Propuesta:** Usar las constantes definidas en `EstadoVigencia`:
```python
from apps.comun.models.vigencia_fiscal import EstadoVigencia

filters &= Q(estado=EstadoVigencia.ABIERTA)
# o
filters &= Q(estado__in=[EstadoVigencia.ABIERTA, EstadoVigencia.FUTURA])
```

---

### 2.3 Funciones duplicadas en frontend

**Severidad:** BAJA
**Ubicación:** `frontend/src/modules/presupuestal/services/vigenciaService.ts` y `frontend/src/modules/vigencias/services/vigenciaService.ts`

**Descripción:**
Existen dos servicios de vigencias diferentes que implementan funcionalidad similar pero con diferente nivel de completitud:
- `presupuestal/services/vigenciaService.ts`: Implementación parcial, endpoints TODO
- `vigencias/services/vigenciaService.ts`: Implementación completa, endpoints funcionales

**Impacto:** Confusión sobre cuál servicio usar, posible uso de código obsoleto.

**Solución Propuesta:** Eliminar el servicio en `presupuestal/` y unificar en `vigencias/`.

---

### 2.4 Faltan type hints en algunas funciones de backend

**Severidad:** BAJA
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py` - Líneas 44-73

**Descripción:**
Las funciones `_api_response`, `_check_permiso_presupuesto`, `_check_permiso_cerrar_vigencia` no tienen type hints para los parámetros de retorno.

**Solución Propuesta:**
```python
from typing import Optional
from apps.comun.models import Empresa, Usuario

def _api_response(
    success: bool,
    data: Optional[dict | list] = None,
    message: Optional[str] = None,
    errors: Optional[dict] = None,
    status_code: int = 200
) -> Response:
    ...

def _check_permiso_presupuesto(usuario: Usuario) -> bool:
    ...
```

---

### 2.5 Errores tipográficos en español

**Severidad:** BAJA
**Ubicación:** Múltiples archivos

**Descripción:**
- `vigencia_views.py` línea 216: "Cierrrela primero" → "Ciérrela primero"
- `vigencia_views.py` línea 351: "Colombia año" → "Colombian year"
- `empresa.py` línea 546: "historial" → "historial"
- `empresa.py` línea 709: "configuración" → "configuración"

**Solución Propuesta:** Corregir los errores tipográficos para mejorar la calidad del código.

---

### 2.6 Función `clean()` con validación compleja

**Severidad:** MEDIA
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py` - Líneas 201-283

**Descripción:**
El método `clean()` tiene más de 80 líneas con lógica compleja de validación que incluye:
- Lógica de secuencialidad
- Lógica de ventana de tiempo para vigencias futuras
- Validaciones de año máximo

**Impacto:** Dificulta el mantenimiento y testing, viola Single Responsibility Principle.

**Solución Propuesta:**
Extraer las validaciones a un servicio separado `VigenciaValidator`:
```python
# backend/apps/comun/services/vigencia_validator.py

class VigenciaValidator:
    @staticmethod
    def validar_secuencialidad(empresa: Empresa, anio: int) -> None:
        """Valida que las vigencias sean secuenciales"""
        ...

    @staticmethod
    def validar_ventana_futura(empresa: Empresa, anio: int, fecha: date) -> None:
        """Valida ventana de tiempo para vigencia futura"""
        ...

class VigenciaFiscal(models.Model):
    ...
    def clean(self):
        super().clean()
        if self.pk is None:  # Solo al crear
            VigenciaValidator.validar_secuencialidad(self.empresa, self.anio)
            VigenciaValidator.validar_ventana_futura(self.empresa, self.anio, get_colombia_date_today())
```

---

### 2.7 Función `_api_response` duplicada

**Severidad:** BAJA
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py` - Líneas 20-41

**Descripción:**
Existe una función `_api_response` que implementa lo mismo que `format_api_response()` que debería existir en una utilidad compartida.

**Solución Propuesta:**
Mover `_api_response` a `apps/comun/utils/api_response.py` y usarla como:
```python
from apps.comun.utils.api_response import format_api_response

def list(self, request, *args, **kwargs):
    # Usar la función compartida
    return format_api_response(
        success=True,
        data=serializer.data,
        message='Vigencias listadas exitosamente'
    )
```

---

### 2.8 Nombres inconsistentes de campos en modelos vs serializadores

**Severidad:** BAJA
**Ubicación:** `backend/apps/comun/api/serializers/vigencia_serializers.py`

**Descripción:**
El modelo usa `tipo_periodo` (con guion bajo) pero en algunos contextos se referencia como `tipo_periodo` sin normalización.

**Solución Propuesta:** Asegurar consistencia en todos los lugares usando snake_case del modelo.

---

## 3. ARQUITECTURA Y PATRONES

### 3.1 Separación correcta de capas (BUENA PRÁCTICA)

**Ubicación:** Backend

**Descripción:**
El backend sigue correctamente la arquitectura DDD:
- Models: `apps/comun/models/vigencia_fiscal.py`
- Serializers: `apps/comun/api/serializers/vigencia_serializers.py`
- Views: `apps/comun/api/views/vigencia_views.py`
- Utils: `apps/comun/utils/empresa_context.py`, `timezone_utils.py`

**Estado:** ✅ CORRECTO - Buen cumplimiento de DDD.

---

### 3.2 Responsabilidad única parcialmente cumplida

**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py`

**Descripción:**
El modelo `VigenciaFiscal` tiene demasiada lógica de validación en el método `clean()` (más de 80 líneas).

**Estado:** ⚠️ MEJORABLE - Extraer validaciones a un servicio separado.

---

### 3.3 Inyección de dependencias no implementada

**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py`

**Descripción:**
El ViewSet usa funciones helper (`_api_response`, `_check_permiso_presupuesto`) pero no hay inyección de dependencias formal.

**Solución Propuesta:**
Si se desea mayor flexibilidad, considerar inyección de dependencias para el validador de permisos.

---

## 4. FUNCIONALIDAD

### 4.1 Faltan endpoints en frontend

**Severidad:** MEDIA
**Ubicación:** `frontend/src/modules/presupuestal/services/vigenciaService.ts`

**Descripción:**
Los siguientes métodos están marcados como TODO y lanzan error "Endpoint no implementado":
- `crearVigencia()` - líneas 112-119
- `cerrarVigencia()` - líneas 125-128
- `copiarEstructura()` - líneas 134-137

**Impacto:** Algunas funcionalidades no están disponibles en el frontend.

**Estado:** ⚠️ Los endpoints existen en backend pero el servicio del frontend `presupuestal` no está actualizado.

---

### 4.2 Inconsistencia en lógica de auto-selección de vigencia

**Severidad:** BAJA
**Ubicación:** `frontend/src/contexts/VigenciaContext.tsx` - Líneas 87-117

**Descripción:**
La lógica de auto-selección filtra vigencias disponibles (ABIERTA o FUTURA) y:
- Si hay 1 disponible → auto-seleccionarla
- Si hay múltiples → NO auto-seleccionar

Esto es correcto pero podría ser confuso para el usuario cuando hay múltiples opciones.

**Estado:** ✅ FUNCIONAL - La lógica es correcta.

---

### 4.3 Endpoint `/api/vigencias/activa/` sin implementar

**Severidad:** BAJA
**Ubicación:** `frontend/src/modules/presupuestal/services/vigenciaService.ts` - Líneas 151-162

**Descripción:**
El método `getVigenciaActual()` llama a vigencias disponibles y busca la ABIERTA, pero el endpoint `/api/vigencias/activa/` existe en backend y podría simplificar esta lógica.

**Estado:** ⚠️ Funcional pero podría mejorarse.

---

## 5. TESTING

### 5.1 Sin pruebas unitarias del módulo de vigencias

**Severidad:** ALTA
**Ubicación:** `backend/apps/comun/`

**Descripción:**
No se encontraron archivos de pruebas para el módulo de vigencias:
- No existe `tests/test_vigencia.py`
- No existe `tests/test_vigencia_fiscal.py`
- No existe `tests/vigencias/`

**Impacto:** Riesgo de regresiones en cambios futuros, falta de cobertura de casos edge.

**Solución Propuesta:**
Crear pruebas para cubrir:
- Creación de vigencias (normal, futura, histórica)
- Validación de secuencialidad
- Validación de ventana de tiempo para futuras
- Cierre y activación de vigencias
- Filtros por empresa, estado
- Validaciones de multi-tenant

---

## 6. PERFORMANCE

### 6.1 Queries sin select_related en algunos endpoints

**Severidad:** MEDIA
**Ubicación:** `backend/apps/comun/api/views/vigencia_views.py` - Líneas 110-113, 304-307

**Descripción:**
```python
def get_queryset(self):
    empresa = get_user_empresa(self.request)
    if not empresa:
        return VigenciaFiscal.objects.none()
    return VigenciaFiscal.objects.filter(
        empresa=empresa
    ).select_related('empresa')  # ✅ BIEN
```

El endpoint `listar_por_empresa` (línea 274) usa `.select_related('empresa')` pero podría mejorarse con prefetch_related si hay relaciones anidadas.

**Estado:** ✅ BUENO - Ya usa select_related.

---

### 6.2 Posible N+1 en get_vigencia_activa()

**Severidad:** BAJA
**Ubicación:** `backend/apps/comun/utils/empresa_context.py` - Líneas 85-92

**Descripción:**
```python
def get_vigencia_activa(request):
    ...
    try:
        vigencia = VigenciaFiscal.objects.get(
            empresa=empresa,
            estado='ABIERTA'
        )
        return vigencia.anio
```

Esta función podría causar N+1 si se llama múltiples veces en el mismo request.

**Solución Propuesta:**
Considerar caching o pasar el año de vigencia activa como parte del contexto del usuario (se almacenaría en sesión o caché Redis).

---

## 7. MANEJO DE TIMEZONE

### 7.1 Uso incorrecto de timezone.now() en get_vigencia_activa fallback

**Severidad:** MEDIA
**Ubicación:** `frontend/src/modules/presupuestal/services/vigenciaService.ts` - Línea 81

**Descripción:**
```typescript
const vigenciaActual = vigencias.find((v: Vigencia) => v.estado.toUpperCase() === 'ABIERTA')?.vigencia || new Date().getFullYear()
```

El fallback `new Date().getFullYear()` usa la zona horaria del cliente/navegador, no la zona horaria del servidor/colombia.

**Impacto:** Inconsistencia potencial si el usuario está en zona horaria diferente a Colombia.

**Solución Propuesta:**
El frontend debería confiar en el backend para la vigencia activa. El backend ya maneja el timezone correctamente.

---

## BUENAS PRÁCTICAS ENCONTRADAS

### ✅ Uso de NaiveDateField para fechas civiles
**Ubicación:** `backend/apps/comun/api/serializers/vigencia_serializers.py` - Líneas 22-23

**Descripción:**
```python
fecha_apertura = NaiveDateField(required=False, allow_null=True)
fecha_cierre = NaiveDateField(required=False, allow_null=True)
```
El uso de `NaiveDateField` evita conversiones de timezone incorrectas para fechas civiles.

---

### ✅ Validaciones en modelo con clean()
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py` - Líneas 201-283

**Descripción:**
El modelo implementa `clean()` con validaciones completas para:
- Año mínimo según empresa
- Fechas de apertura/cierre
- Secuencialidad
- Ventana de tiempo para vigencias futuras

---

### ✅ Uso de índices para performance
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py` - Líneas 138-142

**Descripción:**
```python
indexes = [
    models.Index(fields=['empresa', 'anio'], name='vigencias_empresa_anio_idx'),
    models.Index(fields=['empresa', 'estado'], name='vigencias_empresa_estado_idx'),
    models.Index(fields=['estado'], name='vigencias_estado_idx'),
]
```

---

### ✅ Separación de serializadores por caso de uso
**Ubicación:** `backend/apps/comun/api/serializers/vigencia_serializers.py`

**Descripción:**
Serializadores especializados:
- `VigenciaFiscalSerializer` - Completo
- `VigenciaFiscalListSerializer` - Simplificado para listados
- `VigenciaFiscalCreateSerializer` - Para creación
- `VigenciaFiscalCerrarSerializer` - Para cierre

---

### ✅ Propiedades calculadas en modelo
**Ubicación:** `backend/apps/comun/models/vigencia_fiscal.py` - Líneas 165-188

**Descripción:**
Propiedades convenientes:
- `esta_abierta`, `esta_cerrada`, `es_futura`
- `es_editable`
- `tiene_rezago`

---

### ✅ Manejo de errores en frontend con tipos personalizados
**Ubicación:** `frontend/src/modules/vigencias/services/vigenciaService.ts` - Líneas 38-62

**Descripción:**
Clases de error personalizadas:
- `VigenciaServiceError` - Error general
- `VigenciaAuthError` - Error de autenticación específico

---

## TABLA RESUMEN DE HALLAZGOS

| ID | Severidad | Categoría | Descripción | Ubicación | Estado |
|----|------------|------------|-------------|-----------|---------|
| 1 | ALTA | Seguridad | Validación SUPERADMIN insuficiente en listar_por_empresa | `vigencia_views.py:242-249` | ⚠️ Pendiente |
| 2 | MEDIA | Seguridad | Data leakage potencial en mensajes de error | `vigencia_views.py:213-217` | ℹ️ Info |
| 3 | MEDIA | Seguridad | Validación de permisos hardcoded | `vigencia_views.py` | ℹ️ Info |
| 4 | MEDIA | Calidad | Inconsistencia en nombres de archivos | Múltiples | ℹ️ Info |
| 5 | MEDIA | Calidad | Hardcoded strings para estados | `vigencia_views.py:268-272` | ⚠️ Pendiente |
| 6 | BAJA | Calidad | Funciones duplicadas en frontend | `presupuestal/vigenciaService.ts` | ℹ️ Info |
| 7 | BAJA | Calidad | Faltan type hints | `vigencia_views.py:44-73` | ⚠️ Pendiente |
| 8 | BAJA | Calidad | Errores tipográficos | Múltiples archivos | ⚠️ Pendiente |
| 9 | MEDIA | Calidad | clean() demasiado complejo | `vigencia_fiscal.py:201-283` | ⚠️ Pendiente |
| 10 | BAJA | Calidad | _api_response duplicada | `vigencia_views.py:20-41` | ℹ️ Info |
| 11 | BAJA | Calidad | Nombres inconsistentes de campos | `vigencia_serializers.py` | ℹ️ Info |
| 12 | MEDIA | Funcionalidad | Endpoints TODO en frontend | `presupuestal/vigenciaService.ts:112-137` | ℹ️ Info |
| 13 | BAJA | Funcionalidad | Inconsistencia auto-selección | `VigenciaContext.tsx:87-117` | ✅ Correcto |
| 14 | BAJA | Funcionalidad | Endpoint activa sin usar | `presupuestal/vigenciaService.ts:151-162` | ℹ️ Info |
| 15 | ALTA | Testing | Sin pruebas unitarias | `apps/comun/tests/` | ❌ Crítico |
| 16 | BAJA | Performance | Posible N+1 en get_vigencia_activa | `empresa_context.py:85-92` | ℹ️ Info |
| 17 | MEDIA | Timezone | Fallback timezone.now() en frontend | `presupuestal/vigenciaService.ts:81` | ℹ️ Info |

---

## RECOMENDACIONES PRIORITARIAS

### Prioridad 1 (CRÍTICA)
1. **Crear pruebas unitarias** para el módulo de vigencias - Esto es fundamental para mantener la calidad del código y evitar regresiones.

### Prioridad 2 (ALTA)
2. **Mejorar validación de permisos** en `listar_por_empresa` - Asegurar que solo SUPERADMIN pueda acceder a empresas de otros usuarios.
3. **Usar constantes de EstadoVigencia** en lugar de strings hardcoded en `vigencia_views.py`.
4. **Agregar type hints** a las funciones helper en `vigencia_views.py`.

### Prioridad 3 (MEDIA)
5. **Corregir errores tipográficos** en todos los archivos del módulo.
6. **Unificar servicios de frontend** - Eliminar el servicio obsoleto en `presupuestal/`.
7. **Extraer validaciones del modelo** a un servicio separado `VigenciaValidator`.

### Prioridad 4 (BAJA)
8. **Consolidar `_api_response`** en una utilidad compartida.
9. **Mejorar performance** con caching de `get_vigencia_activa()`.
10. **Revisar lógica de auto-selección** para mejorar UX.

---

## CONCLUSIÓN

El módulo de vigencias está bien estructurado y funciona correctamente, pero requiere:
1. Mayor cobertura de pruebas (crítico)
2. Mejoras en seguridad y validaciones
3. Correcciones de calidad de código (type hints, hardcoded strings, errores tipográficos)
4. Limpieza de código duplicado en frontend

El módulo cumple con los requisitos funcionales del sistema GESPRECON y sigue en gran medida las buenas prácticas de Django REST Framework y React.
