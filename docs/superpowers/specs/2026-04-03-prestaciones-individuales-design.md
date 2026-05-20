# Spec 1 — Prestaciones Individuales: Pago por Período y Retiro

**Fecha:** 2026-04-03  
**Rama:** `nomina`  
**Autor:** Eduardo (Ing. rekin)  
**Estado:** Aprobado para implementación  

---

## 1. Contexto y motivación

GESPRECON actualmente tiene una página `LiquidacionPrestacionesPage.tsx` orientada exclusivamente al retiro de empleados (`fecha_retiro` + `motivo_retiro`). Sin embargo, en el sector público colombiano las prestaciones individuales se pagan también **durante la vinculación activa** del empleado cuando este cumple un período de trabajo, sin necesidad de que se retire.

**Ejemplo real (personero municipal):**
- **28-02-2023:** Pago individual por cumplimiento de período → prima de vacaciones, bonificación por servicios, bonificación de recreación, indemnización de vacaciones (no tomó vacaciones).
- **Julio 2023:** Prima de servicios → flujo colectivo de período de nómina (sin cambios).
- **Diciembre 2023:** Prima de navidad + intereses de cesantías → flujo colectivo (sin cambios).
- **Febrero 2024:** Cesantías → flujo colectivo (sin cambios).
- **28-02-2024 (retiro):** Liquidación definitiva → prima vacaciones + bonificaciones + indemnización proporcionales al período pendiente + prima servicios proporcional + cesantías + intereses proporcionales.

Las **prestaciones colectivas** (prima de servicios, prima de navidad, cesantías, intereses de cesantías) se mantienen en el flujo de **Crear Período de Nómina** sin cambios.

Este spec cubre únicamente las **prestaciones individuales por empleado**.

---

## 2. Alcance

### Incluido en este spec

| Prestación | Activo (período) | Retiro |
|---|---|---|
| Prima de vacaciones | ✅ | ✅ proporcional |
| Bonificación por servicios prestados | ✅ | ✅ proporcional |
| Bonificación especial de recreación | ✅ | ✅ proporcional |
| Vacaciones (días disfrutados) | ✅ | ✅ proporcional |
| Indemnización de vacaciones | ✅ (si no tomó) | ✅ proporcional |
| Prima de servicios | ❌ solo colectiva | ✅ proporcional en retiro |
| Prima de navidad | ❌ solo colectiva | ✅ proporcional en retiro |
| Cesantías | ❌ solo colectiva | ✅ proporcional en retiro |
| Intereses cesantías | ❌ solo colectiva | ✅ proporcional en retiro |

### Excluido de este spec (Spec 2)
- Retroactivo de prestaciones: reliquidar prestaciones ya pagadas tras aumento salarial.

---

## 3. Tipos de liquidación individual

```
tipo_liquidacion
├── por_periodo_activo  → Empleado vinculado, cumple aniversario laboral
│   Prestaciones:  prima_vacaciones, bonificacion_servicios,
│                  bonificacion_recreacion, vacaciones | indemnizacion_vacaciones
│   Campos requeridos: empleado, fecha_corte (fecha de corte del período)
│   Sin motivo de retiro.
│
└── definitiva          → Empleado se desvincula (cualquier motivo)
    Prestaciones:  Todas las anteriores (proporcionales al período pendiente) +
                   prima_servicios, prima_navidad, cesantias, intereses_cesantias
    Campos requeridos: empleado, fecha_retiro, motivo_retiro
```

---

## 4. Cambios backend

### 4.1 Modelo `PrestacionesSociales` — 6 campos nuevos + migración

```python
# infrastructure/models/prestaciones.py
prima_servicios_acumulada = models.DecimalField(
    max_digits=15, decimal_places=2, default=0,
    verbose_name='Prima de servicios acumulada'
)
bonificacion_servicios_acumulada = models.DecimalField(
    max_digits=15, decimal_places=2, default=0,
    verbose_name='Bonificación por servicios acumulada'
)
bonificacion_recreacion_acumulada = models.DecimalField(
    max_digits=15, decimal_places=2, default=0,
    verbose_name='Bonificación especial de recreación acumulada'
)
fecha_ultimo_pago_prima_servicios = models.DateField(null=True, blank=True)
fecha_ultimo_pago_bonificacion_servicios = models.DateField(null=True, blank=True)
fecha_ultimo_pago_bonificacion_recreacion = models.DateField(null=True, blank=True)
```

Migración: `makemigrations nomina` + `migrate`.

### 4.2 Enum `Prestacion.TipoPrestacion`

Agregar el valor faltante:

```python
BONIFICACION_SERVICIOS = 'bonificacion_servicios', 'Bonificación por Servicios'
```

### 4.3 Modelo `LiquidacionPrestaciones` — campo `tipo`

El campo existente `tipo` tiene valores `['parcial', 'definitiva', 'retiro']`. Agregar:

```python
POR_PERIODO_ACTIVO = 'por_periodo_activo', 'Por Período Activo'
```

Los valores `retiro` y `definitiva` se unifican: el valor canónico es `definitiva`. Se agrega una migración de datos `RunPython` que actualiza los registros existentes con `tipo='retiro'` a `tipo='definitiva'`. La UI mostrará "Liquidación Definitiva (Retiro)" para ambos valores históricos.

### 4.4 Nuevo use case `LiquidarPrestacionesUseCase`

Archivo: `application/use_cases/prestaciones_use_cases.py`

```python
class LiquidarPrestacionesUseCase:
    """
    Liquida prestaciones individuales para un empleado.
    
    Tipos:
    - por_periodo_activo: empleado vinculado, paga prima_vacaciones,
      bonificacion_servicios, bonificacion_recreacion y vacaciones/indemnizacion.
    - definitiva: empleado se retira, incluye proporcional de todas las
      colectivas (prima_servicios, prima_navidad, cesantias, intereses).
    
    Flujo:
    1. Obtener empleado + PrestacionesSociales del año en curso.
    2. Calcular período efectivo: desde último pago de cada tipo hasta fecha_corte.
    3. Invocar use cases de cálculo ya existentes:
       - CalcularVacacionesUseCase (para vacaciones / indemnización)
       - CalcularPrimaServiciosUseCase (solo en definitiva, proporcional)
       - CalcularPrimaNavidadUseCase (solo en definitiva, proporcional)
       - CalcularCesantiasUseCase (solo en definitiva)
       - Calcular bonificacion_servicios y bonificacion_recreacion
         usando fórmulas de calculos_nomina.py
    4. Crear LiquidacionPrestaciones con todos los montos.
    5. Actualizar PrestacionesSociales: fechas de último pago por tipo.
    6. Generar documentos presupuestales via IntegracionPresupuestalService.
    """
```

**Método `simular()`:** Retorna los montos calculados sin persistir nada (para preview en UI).  
**Método `ejecutar()`:** Persiste y genera documentos presupuestales.

### 4.5 Conectar `LiquidacionPrestacionesViewSet`

El endpoint `POST /nomina/liquidaciones-prestaciones/calcular/` actualmente llama a una función que no existe. Conectar con el nuevo `LiquidarPrestacionesUseCase.simular()`.

El endpoint `POST /nomina/liquidaciones-prestaciones/` conectar con `LiquidarPrestacionesUseCase.ejecutar()`.

Agregar endpoint: `GET /nomina/empleados/{id}/saldos-prestaciones/` — retorna acumulados y fechas de último pago por tipo (ya existe parcialmente, completar con los nuevos campos).

### 4.6 Documentos presupuestales

La liquidación individual genera:
- **CDP → RP → OP → PP** con tipo de gasto de prestaciones sociales.
- Rubro presupuestal: el configurado para prestaciones en `ConfiguracionRubros`.
- Comprobante de egreso contable.

Reutilizar `IntegracionPresupuestalService` ya existente, pasando `tipo_gasto='prestaciones'`.

---

## 5. Cambios frontend

### 5.1 `PrestacionesPage.tsx` — hub principal

Convertir la página actual (solo listado) en un hub con:
- **Header:** título + botón "Nueva Liquidación Individual".
- **Tarjetas de resumen:** total pagado por tipo en la vigencia (reemplazar las actuales estáticas).
- **Tabla historial:** todas las liquidaciones individuales con columnas: empleado, tipo de liquidación, fecha corte/retiro, prestaciones incluidas, total, estado, acciones (ver detalle, anular).
- **Filtros:** empleado, tipo de liquidación, estado, año.

### 5.2 `LiquidacionPrestacionesPage.tsx` — refactorizar completamente

La página pasa a ser el formulario de nueva liquidación, invocado desde `PrestacionesPage.tsx`. Flujo en 3 secciones colapsadas (no wizard multi-paso, sino un formulario en scroll con secciones expandibles):

#### Sección 1 — Tipo y empleado

```
Tipo de liquidación: ◉ Por Período Activo   ○ Definitiva (Retiro)

Empleado: [EmpleadoSelector]

[si por_periodo_activo]
  Fecha de corte del período: [FechaHabilPicker, soloHabiles=false]

[si definitiva]
  Fecha de retiro:  [FechaHabilPicker, soloHabiles=false]
  Motivo de retiro: [Select con MOTIVOS_RETIRO]

──────────── Datos calculados automáticamente (readonly) ────────────
Fecha de ingreso:           01/03/2020
Período a liquidar:         01/03/2023 → 28/02/2024
Días en el período:         366 días
Último pago prima vac.:     28/02/2023
Último pago bon. servicios: 28/02/2023
```

#### Sección 2 — Prestaciones a incluir

Checkboxes con valor calculado al lado. Los valores se calculan automáticamente cuando Sección 1 está completa (empleado + fecha seleccionados). Se usa debounce de 500ms. Mientras calcula muestra skeleton loaders en los valores.

```
[si por_periodo_activo]
  ✅ Prima de vacaciones           $1.234.567
  ✅ Bonificación por servicios    $2.456.789
  ✅ Bonificación de recreación      $234.567
  ── Tratamiento de vacaciones ──
  ◉ Días disfrutados   ○ Indemnización en dinero
  ✅ Vacaciones (15 días)          $1.100.000

[si definitiva — agrega las colectivas proporcionales]
  ✅ Prima de servicios (proporcional)  $456.789
  ✅ Prima de navidad (proporcional)    $678.901
  ✅ Cesantías (pendientes)           $2.345.678
  ✅ Intereses cesantías                $281.481
```

Cada checkbox muestra tooltip con el período de cómputo y la fórmula aplicada.

#### Sección 3 — Resumen y confirmación

```
Total bruto:         $8.788.782
Deducciones:           $700.000   (retención en fuente si aplica)
Neto a pagar:        $8.088.782

Observaciones: [Textarea opcional]

[Cancelar]   [Simular]   [Confirmar liquidación →]
```

"Simular" actualiza los valores sin persistir.  
"Confirmar" llama al endpoint de creación, genera documentos presupuestales y redirige al historial.

### 5.3 Tipos TypeScript nuevos

En `types/prestaciones.types.ts`:

```typescript
export type TipoLiquidacionIndividual = 'por_periodo_activo' | 'definitiva';

export interface SaldosPrestacionesEmpleado {
  fecha_ingreso: string;
  // Por tipo: valor acumulado + fecha último pago
  prima_vacaciones: { acumulado: number; ultimo_pago: string | null };
  bonificacion_servicios: { acumulado: number; ultimo_pago: string | null };
  bonificacion_recreacion: { acumulado: number; ultimo_pago: string | null };
  vacaciones: { dias_pendientes: number; ultimo_pago: string | null };
  // Solo en definitiva:
  prima_servicios?: { acumulado: number; ultimo_pago: string | null };
  prima_navidad?: { acumulado: number; ultimo_pago: string | null };
  cesantias?: { acumulado: number; ultimo_pago: string | null };
  intereses_cesantias?: { acumulado: number; ultimo_pago: string | null };
}

export interface LiquidacionIndividualCreateData {
  empleado_id: number;
  tipo_liquidacion: TipoLiquidacionIndividual;
  fecha_corte?: string;          // si por_periodo_activo
  fecha_retiro?: string;         // si definitiva
  motivo_retiro?: string;        // si definitiva
  incluir_prima_vacaciones: boolean;
  incluir_bonificacion_servicios: boolean;
  incluir_bonificacion_recreacion: boolean;
  incluir_vacaciones: boolean;
  indemnizar_vacaciones: boolean; // true = dinero, false = días disfrutados
  // Solo en definitiva:
  incluir_prima_servicios?: boolean;
  incluir_prima_navidad?: boolean;
  incluir_cesantias?: boolean;
  incluir_intereses_cesantias?: boolean;
  observaciones?: string;
}
```

### 5.4 Servicio `prestacionesService.ts`

Agregar / corregir métodos:

```typescript
// Obtener saldos y acumulados por empleado
obtenerSaldos: async (empleadoId: number): Promise<SaldosPrestacionesEmpleado>

// Simular (sin persistir)
simular: async (data: LiquidacionIndividualCreateData): Promise<LiquidacionPrestaciones>

// Crear (persistir + documentos presupuestales)
crear: async (data: LiquidacionIndividualCreateData): Promise<LiquidacionPrestaciones>
```

### 5.5 Hooks TanStack Query

```typescript
// keys
prestacionesQueryKeys = {
  saldos: (empleadoId) => ['prestaciones', 'saldos', empleadoId],
  historial: (filtros)  => ['prestaciones', 'historial', filtros],
}

// hooks
useSaldosPrestaciones(empleadoId)  → useQuery
useHistorialLiquidaciones(filtros) → useQuery
useSimularLiquidacion()            → useMutation
useCrearLiquidacion()              → useMutation + invalidate historial
```

---

## 6. Flujo de datos completo

```
Usuario llena Sección 1
  → debounce 500ms → POST /calcular/ → LiquidarPrestacionesUseCase.simular()
  → retorna montos por prestación → rellena Sección 2

Usuario ajusta checkboxes / cambia tipo vacaciones
  → re-llama /calcular/ → actualiza totales

Usuario confirma
  → POST /liquidaciones-prestaciones/ → LiquidarPrestacionesUseCase.ejecutar()
  → Crea LiquidacionPrestaciones (estado: aprobada)
  → Actualiza PrestacionesSociales (fechas último pago)
  → IntegracionPresupuestalService → CDP → RP → OP → PP
  → Retorna liquidación creada → redirect a historial
```

---

## 7. Manejo de errores

| Situación | Error |
|---|---|
| Empleado sin vínculo activo (por_periodo_activo) | 400: "El empleado no tiene vínculo laboral activo" |
| Período menor a 30 días | 400: "El período de liquidación es menor al mínimo requerido (30 días)" |
| Ya existe liquidación para el mismo período y tipo | 400: "Ya existe una liquidación para este empleado en el período indicado" |
| Sin saldo disponible para prestación | 200 con valor 0 (no bloquear, permitir deschequear) |
| Sin rubro presupuestal configurado | 400: "No hay rubro presupuestal configurado para prestaciones sociales" |

---

## 8. Normativa aplicada

| Prestación | Decreto / Norma | Fórmula clave |
|---|---|---|
| Prima de vacaciones | D.L. 1045/1978 Art. 25 | (salario + aux. + doc.bon. + doc.prima_srv) × 15 / 30, proporcional |
| Bonificación por servicios | Decreto 473/2022 | (salario + otros) × 35% ó 50%, proporcional a días |
| Bonificación de recreación | Decreto 330/2018 Art. 16 | (base prima vacaciones × 2) / 30, proporcional |
| Vacaciones | D.L. 1045/1978 | 15 días hábiles / año, salario / 24 por día |
| Indemnización vacaciones | CST Art. 186 párr. 3 | Misma base, en dinero |
| Prima de servicios | D.L. 1042/1978 Art. 59 | 15 días / año, proporcional a período |
| Prima de navidad | Decreto 330/2018 | 1 mes / año, proporcional a días |
| Cesantías | D.L. 1045/1978 | (base × días) / 360 |
| Intereses cesantías | Ley 50/1990 | (cesantías × días × 12%) / 360 |

---

## 9. Testing

- **Backend:** Test unitario por cada tipo de liquidación (por_periodo_activo, definitiva) con empleado de datos conocidos. Verificar que `PrestacionesSociales.fecha_ultimo_pago_*` se actualiza correctamente.
- **Frontend:** Test de formulario con Vitest: cambio de tipo dispara recálculo, checkboxes deshabilitan prestaciones, "Simular" no persiste.
- **E2E (Playwright):** Flujo completo: crear liquidación por período → verificar historial → crear liquidación definitiva → verificar documentos presupuestales generados.

---

## 10. Archivos a crear/modificar

### Backend
| Archivo | Acción |
|---|---|
| `infrastructure/models/prestaciones.py` | Agregar 6 campos a `PrestacionesSociales` + `BONIFICACION_SERVICIOS` en enum |
| `infrastructure/models/prestaciones.py` | Agregar `POR_PERIODO_ACTIVO` a `LiquidacionPrestaciones.tipo` choices |
| `migrations/XXXX_prestaciones_campos_nuevos.py` | Nueva migración |
| `application/use_cases/prestaciones_use_cases.py` | Agregar `LiquidarPrestacionesUseCase` con `simular()` y `ejecutar()` |
| `presentation/api/nomina_views.py` | Conectar `LiquidacionPrestacionesViewSet` con `LiquidarPrestacionesUseCase` |
| `presentation/serializers/prestacion_serializers.py` | Actualizar serializer con nuevos campos y tipo |

### Frontend
| Archivo | Acción |
|---|---|
| `types/prestaciones.types.ts` | Agregar `TipoLiquidacionIndividual`, `SaldosPrestacionesEmpleado`, `LiquidacionIndividualCreateData` |
| `services/prestacionesService.ts` | Agregar/corregir `obtenerSaldos`, `simular`, `crear` |
| `hooks/usePrestaciones.ts` | Nuevo archivo: hooks TanStack Query |
| `pages/PrestacionesPage.tsx` | Refactorizar como hub con historial + botón nueva liquidación |
| `pages/LiquidacionPrestacionesPage.tsx` | Refactorizar completamente: quitar retiro-only, agregar dos tipos, secciones auto-calculadas |
| `pages/LiquidacionHelpers.tsx` | Actualizar schemas Zod + constantes `MOTIVOS_RETIRO` |

---

## 11. Dependencias y orden de implementación

```
1. Backend primero (no depende de frontend):
   a. Migración + campos modelo
   b. LiquidarPrestacionesUseCase (simular + ejecutar)
   c. Conectar ViewSet

2. Frontend (depende de endpoints funcionales):
   a. Tipos TypeScript + servicio
   b. Hooks
   c. LiquidacionPrestacionesPage (formulario)
   d. PrestacionesPage (hub + historial)
```

---

_Spec 2 (Retroactivo de Prestaciones) a definir por separado._
