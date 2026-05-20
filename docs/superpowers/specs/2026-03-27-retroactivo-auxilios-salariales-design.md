# Spec: Ajuste de Auxilios y Subsidios en Simulación Retroactiva

**Fecha:** 2026-03-27
**Módulo:** Nómina — Retroactivos
**Estado:** Aprobado por usuario

---

## Problema

La simulación de retroactivos actualmente solo calcula la diferencia sobre el **salario base**. Los empleados que reciben beneficios adicionales (subsidio de alimentación, auxilio de transporte, auxilio de conectividad digital) no ven reflejados esos componentes en el retroactivo, aunque dichos valores también pueden haberse incrementado por decreto.

---

## Solución

Extender `SimulacionRetroactivo` para soportar ajuste opcional de cada componente auxiliar, calculado automáticamente solo para los empleados que tienen ese beneficio activo en su perfil.

---

## Comportamiento esperado

1. El usuario crea/edita una simulación retroactiva
2. En el Step 1 (Parámetros), aparece una nueva sección **"Ajuste a Auxilios y Subsidios"**
3. Cada componente muestra:
   - Su valor actual (leído de `ParametrosAnuales` en BD)
   - Toggle para activar/desactivar ajuste
   - Si activo: opción "Mismo % del salario" | "% específico" + input
4. Al ejecutar la simulación, el backend:
   - Lee los flags del empleado (`subsidio_transporte`, `subsidio_alimentacion`, `auxilio_conectividad`)
   - Aplica el ajuste **solo a empleados con el flag en True**
   - Calcula `diferencia_mensual_componente = valor_actual * porcentaje * meses`
   - Acumula en `total_retroactivo` del detalle
5. Step 2 muestra desglose por componente en la tabla de resultados

**Flujo de usuario para agregar un componente nuevo a un empleado:**
1. Editar empleado → activar checkbox correspondiente → guardar
2. Crear simulación retroactiva → el componente aparece incluido automáticamente para ese empleado

---

## Cambios de backend

### Modelo `SimulacionRetroactivo`
Tres campos nuevos (nullable = no ajustar):
```python
porcentaje_auxilio_transporte      = DecimalField(max_digits=7, decimal_places=4, null=True, blank=True)
porcentaje_subsidio_alimentacion   = DecimalField(max_digits=7, decimal_places=4, null=True, blank=True)
porcentaje_auxilio_conectividad    = DecimalField(max_digits=7, decimal_places=4, null=True, blank=True)
```

### Modelo `DetalleRetroactivo`
Tres campos de desglose (default 0):
```python
diferencia_auxilio_transporte     = DecimalField(max_digits=15, decimal_places=2, default=0)
diferencia_subsidio_alimentacion  = DecimalField(max_digits=15, decimal_places=2, default=0)
diferencia_auxilio_conectividad   = DecimalField(max_digits=15, decimal_places=2, default=0)
```

### `EjecutarSimulacionRetroactivoUseCase`
Por cada empleado, después del cálculo de salario base:
```python
params = ParametrosAnuales.objects.filter(empresa=empresa, anio=año).first()

for (flag, porcentaje_sim, campo_detalle, valor_params) in [
    (empleado.subsidio_transporte,   sim.porcentaje_auxilio_transporte,    'diferencia_auxilio_transporte',    params.auxilio_transporte),
    (empleado.subsidio_alimentacion, sim.porcentaje_subsidio_alimentacion, 'diferencia_subsidio_alimentacion', params.subsidio_alimentacion),
    (empleado.auxilio_conectividad,  sim.porcentaje_auxilio_conectividad,  'diferencia_auxilio_conectividad',  params.auxilio_conectividad_digital),
]:
    if flag and porcentaje_sim and valor_params > 0:
        nuevo_valor = valor_params * (1 + porcentaje_sim)
        diferencia  = (nuevo_valor - valor_params) * meses
        setattr(detalle, campo_detalle, round(diferencia))
        detalle.total_retroactivo += diferencia
```

### Serializers
- `SimulacionRetroactivoCreateSerializer`: aceptar 3 nuevos campos `porcentaje_*` (optional, allow_null)
- `SimulacionRetroactivoDetailSerializer`: incluir los 3 campos nuevos
- `DetalleSimulacionRetroactivoSerializer`: incluir `diferencia_auxilio_transporte`, `diferencia_subsidio_alimentacion`, `diferencia_auxilio_conectividad`

### Migración
Una migración simple que agrega 6 campos (3 en cada modelo).

---

## Cambios de frontend

### `RetroactivosPage.tsx` — Step 1
Nueva sección después del bloque de porcentaje/SMLMV:

```
┌─ AJUSTE A AUXILIOS Y SUBSIDIOS ──────────────────────────────────┐
│  Valor actual tomado de Parámetros Legales vigentes              │
│                                                                   │
│  [ ] Auxilio de Transporte          Valor actual: $200,000       │
│      ○ Mismo % del salario  ○ % específico: [____]%              │
│                                                                   │
│  [✓] Subsidio de Alimentación       Valor actual: $93,332        │
│      ○ Mismo % del salario  ○ % específico: [____]%              │
│      (Aplica solo a empleados con este beneficio activo)         │
│                                                                   │
│  [ ] Auxilio Conectividad Digital   Valor actual: $0             │
└───────────────────────────────────────────────────────────────────┘
```

- Usar `useParametrosAnualesQuery()` para obtener valores actuales
- Si valor del componente es 0, mostrar campo deshabilitado con tooltip explicativo
- Estado local: `ajusteAuxilios: { transporte, alimentacion, conectividad }` con `{ activo, usarMismoPorcentaje, porcentajeEspecifico }`

### `RetroactivosPage.tsx` — Step 2 (Simulación)
Expandir tabla con columnas por componente o sección colapsable de desglose.

### Tipos TypeScript
```typescript
// SimulacionRetroactivo — agregar:
porcentaje_auxilio_transporte?: number
porcentaje_subsidio_alimentacion?: number
porcentaje_auxilio_conectividad?: number

// DetalleSimulacionRetroactivo — agregar:
diferencia_auxilio_transporte: number
diferencia_subsidio_alimentacion: number
diferencia_auxilio_conectividad: number
```

---

## Archivos a modificar

| Archivo | Cambio |
|---------|--------|
| `backend/apps/nomina/infrastructure/models/retroactivos.py` | +6 campos |
| `backend/apps/nomina/infrastructure/migrations/XXXX_*.py` | Nueva migración |
| `backend/apps/nomina/domain/services/retroactivo_service.py` | Lógica por componente |
| `backend/apps/nomina/application/use_cases/retroactivos_use_cases.py` | Leer flags empleado + params anuales |
| `backend/apps/nomina/presentation/serializers/retroactivo_serializers.py` | +6 campos en serializers |
| `frontend/src/modules/nomina/pages/RetroactivosPage.tsx` | Sección Ajuste Auxilios Step 1 + tabla Step 2 |
| `frontend/src/modules/nomina/types/prestaciones.types.ts` | +6 campos en tipos |

---

## Tests

- Backend: test unitario del use case con empleado que tiene `subsidio_alimentacion=True` y uno que no
- Backend: test de que `porcentaje_auxilio_transporte=null` no genera diferencia
- Backend: test de integración del endpoint `/simular/`
- Frontend: verificar que la sección aparece y envía los campos correctos

---

## Fuera de alcance

- Retroactivos de novedades permanentes (PERMANENTE en modelo Novedad)
- Componentes variables (bonificaciones, horas extra)
- Modificación retroactiva de parámetros anuales históricos
