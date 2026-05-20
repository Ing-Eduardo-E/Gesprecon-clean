# Spec: Actualización Automática de Parámetros Legales al Liquidar Retroactivo

**Fecha:** 2026-03-27
**Módulo:** Nómina — Retroactivos
**Estado:** Aprobado por usuario

---

## Problema

Cuando se liquida un retroactivo salarial, `AplicarRetroactivoUseCase` actualiza `Empleado.salario_base` para todos los empleados afectados, pero **no actualiza** los valores de auxilios y subsidios en `ParametrosAnuales`. Esto provoca que la siguiente nómina liquide con valores desactualizados:

- `ParametrosAnuales.auxilio_transporte` → sigue con el valor anterior al decreto
- `ParametrosAnuales.subsidio_alimentacion` → sigue con el valor anterior al decreto
- `ParametrosAnuales.auxilio_conectividad_digital` → sigue con el valor anterior al decreto

Para entidades públicas colombianas el ciclo es: decreto de gobierno a principios de año → retroactivo de los meses ya pagados con salario viejo → a partir de ahí, todos los factores salariales deben usar los nuevos valores.

---

## Solución

Agregar un método privado `_actualizar_parametros_anuales(simulacion)` en `AplicarRetroactivoUseCase` que se ejecuta automáticamente al final de `ejecutar()`, dentro de la misma transacción atómica. Actualiza únicamente los campos de `ParametrosAnuales` para los que la simulación tiene un porcentaje configurado (no-null), o un valor explícito (caso `aumento_smlmv`).

---

## Comportamiento esperado

1. El usuario liquida un retroactivo (Step 4 del wizard)
2. El sistema actualiza `Empleado.salario_base` para todos los empleados (comportamiento existente)
3. **Nuevo:** El sistema detecta qué auxilios/subsidios tenían porcentaje configurado en la simulación
4. **Nuevo:** Calcula y escribe los nuevos valores en `ParametrosAnuales` del año correspondiente
5. **Nuevo:** La respuesta incluye `parametros_actualizados` con los valores anteriores y nuevos
6. **Nuevo:** Step 4 muestra una sección informativa con los parámetros actualizados

---

## Reglas de actualización

### Para `porcentaje_uniforme` y `nivelacion`

| Campo ParametrosAnuales | Condición | Valor nuevo |
|-------------------------|-----------|-------------|
| `auxilio_transporte` | `simulacion.porcentaje_auxilio_transporte` no es null | `valor_actual × (1 + porcentaje_auxilio_transporte)` redondeado a entero |
| `subsidio_alimentacion` | `simulacion.porcentaje_subsidio_alimentacion` no es null | `valor_actual × (1 + porcentaje_subsidio_alimentacion)` redondeado a entero |
| `auxilio_conectividad_digital` | `simulacion.porcentaje_auxilio_conectividad` no es null | `valor_actual × (1 + porcentaje_auxilio_conectividad)` redondeado a entero |

### Para `aumento_smlmv`

| Campo ParametrosAnuales | Condición | Valor nuevo |
|-------------------------|-----------|-------------|
| `auxilio_transporte` | `simulacion.nuevo_auxilio_transporte` no es null | `simulacion.nuevo_auxilio_transporte` directo |
| `smlmv` | `simulacion.nuevo_smlmv` no es null | `simulacion.nuevo_smlmv` directo |
| `subsidio_alimentacion` | `simulacion.porcentaje_subsidio_alimentacion` no es null | `valor_actual × (1 + porcentaje)` |
| `auxilio_conectividad_digital` | `simulacion.porcentaje_auxilio_conectividad` no es null | `valor_actual × (1 + porcentaje)` |

### Casos especiales

- Si `ParametrosAnuales` del año de `simulacion.fecha_desde` no existe → registrar advertencia en log, NO lanzar excepción (la liquidación no falla)
- Si ningún campo aplica → el método retorna `{}` sin modificar nada
- El año se toma de `simulacion.fecha_desde.year`

---

## Cambios de backend

### `retroactivos_use_cases.py`

**Agregar método en `AplicarRetroactivoUseCase`:**

```python
def _actualizar_parametros_anuales(self, simulacion) -> dict:
    """
    Actualiza ParametrosAnuales con los nuevos valores de auxilios/subsidios.
    Retorna dict con {campo: {anterior, nuevo}} para auditoría.
    Solo actualiza campos con porcentaje/valor explícito en la simulación.
    """
    import logging
    logger = logging.getLogger(__name__)

    anio = simulacion.fecha_desde.year
    try:
        params = ParametrosAnuales.objects.get(anio=anio)
    except ParametrosAnuales.DoesNotExist:
        logger.warning(
            f"⚠️ No existe ParametrosAnuales para {anio}. "
            f"No se actualizan factores salariales del retroactivo {simulacion.id}."
        )
        return {}

    actualizaciones = {}
    campos_a_actualizar = []

    # Caso aumento_smlmv: valores explícitos
    if simulacion.tipo_aumento == 'aumento_smlmv':
        if simulacion.nuevo_smlmv:
            actualizaciones['smlmv'] = {
                'anterior': float(params.smlmv),
                'nuevo': float(simulacion.nuevo_smlmv),
            }
            params.smlmv = simulacion.nuevo_smlmv
            campos_a_actualizar.append('smlmv')
        if simulacion.nuevo_auxilio_transporte:
            actualizaciones['auxilio_transporte'] = {
                'anterior': float(params.auxilio_transporte),
                'nuevo': float(simulacion.nuevo_auxilio_transporte),
            }
            params.auxilio_transporte = simulacion.nuevo_auxilio_transporte
            campos_a_actualizar.append('auxilio_transporte')

    # Porcentajes opcionales (aplican para cualquier tipo_aumento)
    componentes_porcentaje = [
        ('auxilio_transporte',       simulacion.porcentaje_auxilio_transporte,    'auxilio_transporte'),
        ('subsidio_alimentacion',    simulacion.porcentaje_subsidio_alimentacion, 'subsidio_alimentacion'),
        ('auxilio_conectividad_digital', simulacion.porcentaje_auxilio_conectividad, 'auxilio_conectividad_digital'),
    ]
    for campo_params, porcentaje, label in componentes_porcentaje:
        # No recalcular si ya fue seteado por nuevo_auxilio_transporte arriba
        if porcentaje is not None and campo_params not in campos_a_actualizar:
            valor_actual = getattr(params, campo_params)
            nuevo_valor = round(float(valor_actual) * (1 + float(porcentaje)))
            actualizaciones[campo_params] = {
                'anterior': float(valor_actual),
                'nuevo': nuevo_valor,
            }
            setattr(params, campo_params, nuevo_valor)
            campos_a_actualizar.append(campo_params)

    if campos_a_actualizar:
        params.save(update_fields=campos_a_actualizar)
        logger.info(
            f"✅ ParametrosAnuales {anio} actualizado por retroactivo {simulacion.id}: "
            f"{actualizaciones}"
        )

    return actualizaciones
```

**Modificar `ejecutar()` — añadir llamada y resultado:**

```python
# Después del loop de empleados, antes de cambiar estado a APLICADO:
parametros_actualizados = self._actualizar_parametros_anuales(simulacion)

simulacion.estado = EstadoSimulacion.APLICADO
simulacion.fecha_aplicacion = timezone.now()
simulacion.periodo_aplicacion = periodo
simulacion.save()

return {
    'simulacion_id': simulacion.id,
    'periodo_id': periodo.id,
    'empleados_actualizados': empleados_actualizados,
    'total_retroactivo': float(simulacion.total_retroactivo),
    'estado': simulacion.estado,
    'parametros_actualizados': parametros_actualizados,  # NUEVO
}
```

### `nomina_views.py`

Incluir `parametros_actualizados` en la respuesta del endpoint `/liquidar/`:

```python
return Response({
    'mensaje': 'Retroactivo liquidado exitosamente',
    'simulacion_id': simulacion.id,
    'estado': simulacion.estado,
    'resultado_aplicacion': resultado_aplicacion,
    'parametros_actualizados': resultado_aplicacion.get('parametros_actualizados', {}),  # NUEVO
    'documentos_presupuestales': { ... },
    'advertencias': resultado_presupuestal.get('advertencias', []),
})
```

---

## Cambios de frontend

### `LiquidarRetroactivoResponse` (tipo TypeScript)

Agregar campo:
```typescript
parametros_actualizados?: Record<string, { anterior: number; nuevo: number }>;
```

### `RetroactivosPage.tsx` — Step 4

Si `resultadoLiquidacion.parametros_actualizados` tiene entradas, mostrar sección informativa:

```
┌─ Parámetros Legales actualizados automáticamente ────────────────┐
│  ✓ Auxilio de Transporte:          $200.000  →  $218.160         │
│  ✓ Subsidio de Alimentación:        $93.332  →  $101.731         │
└──────────────────────────────────────────────────────────────────┘
```

Nombres legibles por campo:
- `auxilio_transporte` → "Auxilio de Transporte"
- `subsidio_alimentacion` → "Subsidio de Alimentación"
- `auxilio_conectividad_digital` → "Auxilio de Conectividad Digital"
- `smlmv` → "SMLMV"

---

## Tests

### `backend/apps/nomina/tests/unit/test_aplicar_retroactivo_parametros.py`

1. **`test_liquidar_actualiza_subsidio_alimentacion`** — simulación con `porcentaje_subsidio_alimentacion=0.09` → `ParametrosAnuales.subsidio_alimentacion` pasa de 93332 a 101732
2. **`test_liquidar_aumento_smlmv_actualiza_auxilio_transporte`** — simulación `tipo='aumento_smlmv'`, `nuevo_auxilio_transporte=218000` → `ParametrosAnuales.auxilio_transporte` = 218000
3. **`test_liquidar_sin_porcentajes_no_modifica_parametros`** — simulación sin ningún porcentaje de auxilio → `ParametrosAnuales` sin cambios
4. **`test_liquidar_sin_parametros_anuales_no_falla`** — no existe `ParametrosAnuales` para el año → `AplicarRetroactivoUseCase` completa sin excepción, retorna `parametros_actualizados: {}`

---

## Archivos a modificar

| Archivo | Cambio |
|---------|--------|
| `backend/apps/nomina/application/use_cases/retroactivos_use_cases.py` | Agregar `_actualizar_parametros_anuales()` + llamarlo en `ejecutar()` |
| `backend/apps/nomina/presentation/api/nomina_views.py` | Incluir `parametros_actualizados` en respuesta de `/liquidar/` |
| `backend/apps/nomina/tests/unit/test_aplicar_retroactivo_parametros.py` | Crear con 4 tests |
| `frontend/src/modules/nomina/types/prestaciones.types.ts` | Agregar campo a `LiquidarRetroactivoResponse` |
| `frontend/src/modules/nomina/pages/RetroactivosPage.tsx` | Sección informativa en Step 4 |

**Sin migraciones** — no hay campos nuevos en BD.

---

## Fuera de alcance

- Actualizar `tope_auxilio_transporte` (se actualiza manualmente en Parámetros Legales)
- Historial de cambios de `ParametrosAnuales`
- Actualización retroactiva de períodos de nómina ya cerrados
