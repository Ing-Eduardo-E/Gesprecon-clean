# AUDITORÍA F4.4 — Prestaciones Sociales (Módulo Nómina)

> Rama: `arquitectura/f4.4-prestaciones-sociales`
> Fecha: 2026-05-18
> Hito: F4.4 del roadmap de arquitectura del módulo de nómina
> Decretos aplicables: 1045/1978, 1042/1978, 330/2018, 473/2022, 620/2025; Ley 50/1990 Art. 99

## 1. Resumen ejecutivo

El cálculo de prestaciones sociales **ya está implementado** en
[backend/apps/nomina/domain/calculos_prestaciones.py](backend/apps/nomina/domain/calculos_prestaciones.py)
(1 399 líneas, motor único de prestaciones del sistema), con persistencia y
orquestación en
[backend/apps/nomina/application/use_cases/prestaciones_use_cases.py](backend/apps/nomina/application/use_cases/prestaciones_use_cases.py)
(1 227 líneas) y modelos relacionales en
[backend/apps/nomina/infrastructure/models/prestaciones.py](backend/apps/nomina/infrastructure/models/prestaciones.py).

Igual que en F4.3, el alcance de este hito es **auditar + proteger** mediante
una suite de tests, sin reescribir el motor ni emitir eventos nuevos.

## 2. Mapeo deliverable F4.4 → código existente

### 2.1 Motor de cálculo (capa de dominio)

| Concepto | Función | Decreto |
|----------|---------|---------|
| Doceavas con cascada | `calcular_doceavas_prestaciones` (L82-L168) | 1045/1978 Arts. 17, 33, 45 |
| Bonificación servicios proporcional | `calcular_bonificacion_servicios_proporcional` (L174-L184) | 473/2022 + 620/2025 |
| Bonificación recreación proporcional | `calcular_bonificacion_recreacion_proporcional` (L186-L195) | 330/2018 Art. 16 |
| Prima vacaciones proporcional | `calcular_prima_vacaciones_proporcional` (L197-L213) | 1045/1978 Arts. 25-34 |
| Prima navidad proporcional | `calcular_prima_navidad_proporcional` (L216-L235) | 330/2018 |
| Prima servicios proporcional | `calcular_prima_servicios_proporcional` (L238-L256) | 1042/1978 Art. 59 |
| Cesantías proporcional (con doceavas) | `calcular_cesantias_proporcional` (L259-L280) | 1045/1978 Art. 45 |
| Intereses cesantías proporcional | `calcular_intereses_cesantias_proporcional` (L283-L291) | Ley 50/1990 Art. 99 |
| Días entre fechas (año 360 / mes 30) | `calcular_dias_periodo` (L298-L319) | Práctica laboral CO |
| Salario promedio ponderado | `calcular_salario_promedio` (L322-L353) | — |
| Cesantías definitivas (pago completo) | `calcular_cesantias_definitivas` (L356-L401) | 1045/1978 Art. 45 |
| Intereses cesantías (pago completo) | `calcular_intereses_cesantias` (L404-L437) | Ley 50/1990 Art. 99 |
| Período prima servicios sector público | `calcular_periodo_prima_servicios_publico` (L440-L482) | 1042/1978 Art. 59 + 2278/2018 |
| Prima de servicios (pago completo) | `calcular_prima_servicios` (L485-L548) | 1042/1978 Art. 59 |
| Prima de navidad (pago completo) | `calcular_prima_navidad` (L551-L596) | 330/2018 |
| Prima de vacaciones (pago completo) | `calcular_prima_vacaciones` (L599-L643) | 1045/1978 Arts. 25-34 |
| Bonificación servicios (pago completo) | `calcular_bonificacion_servicios` (L646-L713) | 473/2022 + 620/2025 |
| Bonificación recreación (pago completo) | `calcular_bonificacion_recreacion` (L716-L755) | 330/2018 Art. 16 |
| Vacaciones (disfrute/compensación) | `calcular_vacaciones` (L758-L783) | 1045/1978 Arts. 8-31 |
| Indemnización vacaciones (sector público) | `calcular_indemnizacion_vacaciones_publica` (L786-L841) | 1045/1978 + práctica DAFP |
| Días de vacaciones pendientes | `calcular_dias_vacaciones_pendientes` (L844-L872) | 1045/1978 |
| **Liquidación definitiva por retiro** | `calcular_liquidacion_definitiva` (L875-L1019) | Todos los anteriores |
| Anticipo de cesantías | `calcular_anticipo_cesantias` (L1022-L1058) | Ley 1071/2006 |
| Retroactivo salarial (cesantías/prima) | `calcular_retroactivo_salarial` (L1061-L1112) | — |
| Retroactivo de prestaciones individuales | `calcular_retroactivo_prestaciones` (L1115-L1398) | — |

> El motor es **puro y testeable sin DB**. Todos los cálculos están en
> `Decimal` con `redondear_al_100` (múltiplo de 100, redondeo bancario),
> salvo donde la fórmula usa `quantize(Decimal('1'))` (entero exacto).

### 2.2 Modelos (capa de infraestructura)

| Modelo | Tabla | Responsabilidad |
|--------|-------|-----------------|
| `PrestacionesSociales` | `nomina_prestaciones_sociales` | Acumulados anuales por empleado: cesantías, intereses, prima junio/diciembre, vacaciones, bonificación servicios/recreación, prima servicios |
| `Prestacion` | `nomina_prestaciones` | Catálogo de tipos de prestación |
| `FactorSalarial` / `PrestacionFactor` | `nomina_factores_salariales` / `nomina_prestacion_factores` | Configuración de factores incluidos en cada prestación |
| `CalculoPrestacion` | `nomina_calculos_prestaciones` | Cálculo individual realizado (provisión, pago o liquidación) con estado |
| `DetalleCalculoPrestacion` | `nomina_detalles_calculo_prestaciones` | Desglose de factores aplicados al cálculo |
| `HistorialFondoCesantias` | `nomina_historial_fondos_cesantias` | Movimientos hacia/desde el fondo (consignación, retiro parcial/total, traslado) |
| `CompensacionVacaciones` | `nomina_compensaciones_vacaciones` | Compensación de vacaciones en dinero (parcial / total / liquidación) |
| `LiquidacionPrestaciones` | `nomina_liquidaciones_prestaciones` | Liquidación parcial, definitiva, por retiro o por período activo, con `desglose_calculo` JSONB inmutable |
| `SolicitudVacaciones` / `ControlVacaciones` | `nomina_solicitudes_vacaciones` / `nomina_control_vacaciones` | Disfrute de vacaciones |

### 2.3 Use cases (capa de aplicación)

Definidos en
[backend/apps/nomina/application/use_cases/prestaciones_use_cases.py](backend/apps/nomina/application/use_cases/prestaciones_use_cases.py):

- `CalcularVacacionesUseCase`
- `CalcularPrimaNavidadUseCase`
- `CalcularPrimaServiciosUseCase`
- `CalcularCesantiasUseCase`
- `GuardarCalculoPrestacionUseCase`
- `ObtenerCalculosPrestacionesUseCase`
- `ConsignarCesantiasUseCase` ← escribe `HistorialFondoCesantias`
- `LiquidarPrestacionesIndividualesUseCase` ← genera `LiquidacionPrestaciones`
- `ReliquidarPrestacionesPorRetroactivoUseCase`

## 3. Entregables de este hito

Sin migraciones, sin cambios de modelos, sin nuevos eventos de outbox.

1. **`AUDITORIA_F4_4_PRESTACIONES.md`** (este archivo).
2. **`backend/apps/nomina/tests/unit/test_f44_prestaciones_puras.py`** —
   suite pytest puro (sin DB) que cubre cada función del motor de
   `calculos_prestaciones.py`.
3. **`backend/apps/nomina/tests/integration/test_f44_prestaciones_integracion.py`** —
   suite con DB que valida:
   - Creación de `LiquidacionPrestaciones` por retiro con totales coherentes.
   - Ciclo de estados de `CompensacionVacaciones`
     (`SOLICITADA → APROBADA → PAGADA`).
   - Movimientos de `HistorialFondoCesantias` (consignación / retiro parcial /
     retiro total) y consistencia de saldos en `PrestacionesSociales`.

### Ejecución

```powershell
# Tests puros (sin DB)
pytest apps/nomina/tests/unit/test_f44_prestaciones_puras.py -v

# Tests de integración (DB)
pytest apps/nomina/tests/integration/test_f44_prestaciones_integracion.py --no-migrations --create-db -v
```

> `--no-migrations` es obligatorio mientras siga la migración
> `comun/0007_install_unaccent_extension` no portable a SQLite
> (deuda técnica documentada en F4.3).

## 4. Reglas legales auditadas

### 4.1 Cesantías

- **Base** = salario + auxilio transporte + otros factores +
  doceava bonificación + doceava prima servicios + doceava prima vacaciones +
  doceava prima navidad (Decreto 1045/1978 Art. 45).
- **Fórmula**: `(base × días) / 360`.
- **Consignación**: a más tardar el 15 de febrero del año siguiente
  (Ley 50/1990 Art. 99, Decreto 1072/2015 Art. 2.2.1.3.4). Por eso al
  liquidarse en diciembre se genera CDP/RP/OP pero **no** PP ni comprobante.

### 4.2 Intereses a las cesantías

- **Tasa**: 12 % anual (Ley 50/1990 Art. 99).
- **Fórmula**: `(cesantías × días × 0.12) / 360`.

### 4.3 Prima de servicios (sector público)

- Único pago al año, primeros 15 días de julio.
- Período: 1-jul (año anterior) → 30-jun (año en curso) — Decreto 1042/1978
  Art. 59 + Decreto 2278/2018.
- 15 días de salario por el período completo de 360 días.
- Decreto 1011/2019: proporcional desde el primer día (sin requisito de 6 meses).
- **Base** incluye doceava de bonificación por servicios.

### 4.4 Prima de navidad

- 30 días de salario por año (Decreto 330/2018).
- **Base** incluye doceavas de bonificación, prima servicios y prima vacaciones.

### 4.5 Bonificación de servicios prestados (Decreto 473/2022)

- Umbral configurable (Decreto 620/2025 → $2 774 076 COP para 2025).
- Si `(asignación + gastos representación) ≤ umbral` → 50 %.
- Si supera el umbral → 35 %.

### 4.6 Bonificación especial de recreación (Decreto 330/2018 Art. 16)

- 2 días por año, base = base de prima de vacaciones.

### 4.7 Prima de vacaciones (Decreto 1045/1978 Arts. 25-34)

- 15 días por año.
- Base = salario + auxilio + doceava bonificación + doceava prima servicios.

### 4.8 Vacaciones

- 15 días hábiles por año trabajado (Decreto 1045/1978 Arts. 8-31).
- Modalidad: **disfrute** (descanso pagado) o **compensación** (dinero).
- Sector público: cuando el empleado no puede disfrutar, se reconocen días
  **calendario** entre inicio de vacaciones y fecha de aniversario
  (≥ 15, regla especial DAFP).

### 4.9 Liquidación definitiva por retiro

- Orquesta los 8 conceptos anteriores con efecto cascada vía `calcular_doceavas_prestaciones`.
- Para salario integral: solo vacaciones compensadas.

## 5. Deuda técnica documentada (no resuelta en F4.4)

Lo siguiente queda explícitamente fuera del alcance de F4.4 (sería F4.5 o
posterior):

1. **Migración `comun/0007_install_unaccent_extension`** ejecuta `CREATE EXTENSION`
   incondicional → impide `pytest --create-db` en SQLite. Workaround actual:
   `--no-migrations`. Solución correcta: gatear por `connection.vendor == 'postgresql'`.
2. **Duplicación de motor**: `domain/services/calculos_nomina_service.py` tiene
   sus propias `calcular_prima_servicios`, `calcular_cesantias`, etc. (versión
   simplificada) coexistiendo con el motor único `calculos_prestaciones.py`.
   Riesgo medio de divergencia de resultados. F4.5 debería consolidar.
3. **Use case `liquidar_nomina_use_case`**: deprecado, pendiente de eliminación
   (heredado de F4.3).
4. **Outbox events para prestaciones**: ninguna emisión actual. Cuando se
   extraiga el módulo a microservicio, se deberá emitir
   `prestaciones.liquidacion_aprobada`, `prestaciones.cesantias_consignadas`,
   `prestaciones.vacaciones_compensadas`. Fuera del alcance F4.4 por la
   restricción explícita.

## 6. Próximos pasos sugeridos

- **F4.5**: nómina electrónica DIAN (XML firmado + SOAP). El motor de
  prestaciones ya alimenta los devengados que se reportan.
- **F4.6**: emisión de eventos de outbox para integraciones (contabilidad
  causa el comprobante, presupuestal libera CDP, AFC recibe consignación).
- **Consolidación**: eliminar la duplicación entre `calculos_nomina_service` y
  `calculos_prestaciones` dejando uno como fuente única.

---

_Auditoría redactada como parte del hito F4.4 — sin cambios funcionales sobre
el motor existente. Ver tests en
`backend/apps/nomina/tests/unit/test_f44_prestaciones_puras.py` y
`backend/apps/nomina/tests/integration/test_f44_prestaciones_integracion.py`._
