# Resumen de Cambios - Optimización Búsqueda de Cuotas Disponibles

## Problema Identificado
El endpoint `/api/v1/registros-presupuestales/{id}/cuotas-disponibles/` no retornaba cuotas porque:
- Filtraba por `estado="PENDIENTE"` 
- Las cuotas en la base de datos tienen `estado="PLANIFICADO"` (estado legacy)
- Resultado: 0 cuotas retornadas

## Solución Implementada

### 1. Actualización del Filtro de Estado
**Antes:**
```python
cuotas_pendientes = rp.cronograma_pagos.filter(
    estado="PENDIENTE",
    obligacion__isnull=True
).order_by("numero_cuota")
```

**Después:**
```python
cuotas_pendientes = rp.cronograma_pagos.filter(
    obligacion_id__isnull=True,
    estado__in=["PENDIENTE", "PLANIFICADO"]
).order_by("numero_cuota")
```

### 2. Optimización de la Consulta
- Cambio de `obligacion__isnull=True` a `obligacion_id__isnull=True`
- Más directo y eficiente (consulta directa al campo FK en lugar de JOIN)
- Reduce el número de queries necesarias

### 3. Compatibilidad con Estados Legacy
- Mantiene soporte para estado `PLANIFICADO` (legacy)
- Agrega soporte para estado `PENDIENTE` (nuevo)
- Garantiza compatibilidad hacia adelante

## Resultados

### Antes del Cambio
- RP-2025-0001: **0 cuotas disponibles**
- Selector vacío en el frontend
- No se podía crear OP desde cronograma

### Después del Cambio
- RP-2025-0001: **12 cuotas disponibles**
- Todas las cuotas con `estado=PLANIFICADO` y sin OP asociada
- SQL generado: 1 query optimizada
- Frontend ahora puede mostrar selector con las 12 cuotas

## Cuotas Encontradas (RP-2025-0001)
- Total: 12 cuotas mensuales
- Valor por cuota: $1,600,000
- Fechas: Enero 2025 - Diciembre 2025
- Estado: PLANIFICADO
- Sin OP asociada: ✓

## Commit
```
c29580d - fix: Simplificar búsqueda de cuotas disponibles y agregar soporte para estado PLANIFICADO
```

## Pruebas Realizadas
✅ Consulta ORM retorna 12 cuotas
✅ SQL optimizado (1 query)
✅ Servidor Django corriendo sin errores
✅ Lógica del endpoint verificada

## Próximo Paso
Verificar en el frontend que el selector de cuotas ahora muestre las 12 cuotas del cronograma.
