# AUDITORÍA F4.5 — Retroactivos de Nómina

> Fecha: 2026  
> Rama: `arquitectura/f4.5-retroactivos`  
> Autor: GitHub Copilot  
> Alcance: `apps/nomina/` — módulo de retroactivos salariales

---

## 1. Resumen ejecutivo

El módulo de retroactivos implementa el flujo completo de simulación, aprobación y
aplicación de incrementos salariales retroactivos para entidades públicas colombianas.
La auditoría cubre cuatro dimensiones: **normativa**, **seguridad**, **rendimiento** y
**mantenibilidad**.

| Dimensión | Estado | Hallazgos críticos |
|-----------|--------|--------------------|
| Normativa | ✅ Cumple (con observaciones) | 2 mejoras recomendadas |
| Seguridad | ⚠️ Atención | 3 hallazgos (ninguno CRITICAL) |
| Rendimiento | ✅ Adecuado | 1 mejora preventiva |
| Mantenibilidad | ⚠️ Atención | Código legado no eliminado |

---

## 2. Cobertura normativa

### 2.1 Retroactivo salarial — Decreto 1042/1978 + Decreto Anual de Ajuste Salarial

| Requisito | Implementación | Veredicto |
|-----------|---------------|-----------|
| Reconocimiento de diferencia mensual desde fecha_vigencia hasta fecha de aplicación | `_calcular_meses_retroactivo()` — cuenta meses completos desde `fecha_desde` hasta `fecha_hasta` inclusive | ✅ |
| Cálculo proporcional si el empleado ingresó después del inicio del período | Se filtra `fecha_ingreso__lte=simulacion.fecha_desde` → empleados sin período completo no se incluyen | ⚠️ No contempla ingreso parcial en el primer mes |
| Soporte para múltiples tipos de aumento | `TipoAumento`: `porcentaje_uniforme`, `aumento_smlmv`, `nivelacion`, `escala_grado`, `tabla_salarial` | ✅ |
| Solo `porcentaje_uniforme` y `aumento_smlmv` ejecutan cálculo | Las demás dejan `diferencia_mensual = 0` (sin lógica aún) | ⚠️ Tipos parcialmente implementados |

### 2.2 Retroactivo de prestaciones sociales — Decreto Ley 1045/1978 + CST Arts. 249, 253

| Requisito | Implementación | Veredicto |
|-----------|---------------|-----------|
| Reliquidación en cascada (doceava → cesantías → intereses) | `calcular_doceavas_prestaciones()` + `calcular_cesantias_proporcional()` + `calcular_intereses_cesantias_proporcional()` encadenados en `EjecutarSimulacionRetroactivoUseCase.ejecutar()` | ✅ |
| `ReajustePrestaciones` para prestaciones ya pagadas | Modelo registra reajuste; `calcular_retroactivo_prestaciones()` recalcula diferencias | ✅ |
| Factor 50% bonificación nivel bajo / 35% nivel alto | `calcular_bonificacion_servicios_proporcional()` — Decreto 473/2022 | ✅ |
| Base cesantías incluye doceavas (Art. 45 DL 1045/1978) | Doceavas de las 4 prestaciones (bonificación, prima servicios, prima vacaciones, prima navidad) se incluyen como base para cesantías | ✅ |
| DAFP Concepto 241371/2023 — reliquidar con último devengado | Documentado en `ReajustePrestaciones.__doc__` | ✅ |

### 2.3 Retroactivo de aportes (IBC ajustado) — Ley 100/1993 + UGPP Circular 103

| Requisito | Implementación | Veredicto |
|-----------|---------------|-----------|
| Aportes empleado: 4% salud + 4% pensión sobre diferencia × meses | Calculado en `ejecutar()` con `Decimal('0.04')` | ✅ |
| FSP solidaridad 1% si salario_nuevo > 4 SMLMV | `_calcular_fsp_retroactivo()` — ratio `float(salario_nuevo) / smlmv > 4` | ✅ |
| FSP subsistencia escalonado 0.2%-1.0% para salarios > 16 SMLMV | Implementado con 5 tramos | ✅ |
| Aportes patronales: 8.5% salud, 12% pensión, ARL, ICBF 3%, SENA 0.5%, ESAP 0.5%, MEN 1% | `calcular_aportes_patronales()` — sector público no exonerado | ✅ |
| IBC retroactivo = diferencia_mensual × meses | Correcto: `ibc_int = int(diferencia_mensual) * meses` | ✅ |

**Hallazgo de seguridad en FSP**: `_calcular_fsp_retroactivo()` usa `float()` para la
división en el cálculo del ratio FSP (`float(salario_nuevo) / smlmv`). Para salarios
dentro del rango de exactitud de `float64` (< 2^53) esto es aceptable, pero técnicamente
debería ser `Decimal` para consistencia con el resto de cálculos financieros.

### 2.4 PILA correctiva tipo N — UGPP Circular 103

| Requisito | Implementación | Veredicto |
|-----------|---------------|-----------|
| Tipo N = corrección de aportes con IBC menor | `_generar_filas_pila_correctiva()` genera una fila por empleado por mes | ✅ |
| Una fila por período mensual retroactivo | Loop `for offset in range(meses)` con cálculo de año/mes correcto | ✅ |
| IBC adicional = diferencia_mensual | `'ibc_adicional': ibc` donde `ibc = int(diferencia_mensual)` | ✅ |
| FSP no incluido en filas PILA correctiva | **Omisión**: Las filas tipo N no incluyen `fsp_solidaridad` ni `fsp_subsistencia` en el dict generado, aunque se calculan en `DetalleRetroactivo` | ⚠️ |

### 2.5 Retención en la fuente — Estatuto Tributario Art. 383

| Requisito | Implementación | Veredicto |
|-----------|---------------|-----------|
| Procedimiento 1: tabla Art. 383 ET | `calcular_retencion_fuente()` implementa Procedimiento 1 correctamente | ✅ |
| Retroactivo de retención | `CalculadoraRetroactivoService.calcular_diferencias()` calcula diferencia de retención, pero está marcado como **LEGADO** y no se usa en el flujo activo | ⚠️ |
| `EjecutarSimulacionRetroactivoUseCase` no recalcula retención | El flujo activo de simulación **no calcula diferencia de retención en la fuente**. Solo calcula diferencia de SS y provisiones. | ⚠️ Brecha funcional |

---

## 3. Hallazgos de seguridad

### H-01: Código legado no eliminado — `CalculadoraRetroactivoService` (SEVERIDAD: BAJA)

**Archivo**: `backend/apps/nomina/domain/services/retroactivo_service.py`  
**Problema**: El servicio está marcado con `# LEGADO — no está conectado al flujo activo`
pero permanece en producción. Contiene lógica de cálculo directamente acoplada a
`LiquidacionEmpleado` (modelo eliminado), lo que puede causar confusión sobre cuál es
el punto de verdad para los cálculos.

**Riesgo**: Mantenedores pueden invocar el servicio equivocado, produciendo cálculos
incorrectos silenciosos.

**Recomendación**: Renombrar a `_legacy_CalculadoraRetroactivoService` o mover a un
archivo `_archive/` claramente documentado.

### H-02: `except Exception` genérico en loop de empleados (SEVERIDAD: MEDIA)

**Archivo**: `retroactivos_use_cases.py` — `EjecutarSimulacionRetroactivoUseCase.ejecutar()`  
**Línea**: Loop `for empleado in empleados:` con `except Exception as e`

```python
except Exception as e:
    errores.append({
        'empleado_id': empleado.id,
        'empleado_nombre': empleado.nombre_completo,
        'error': str(e),
    })
```

**Problema**: El `except` captura `KeyboardInterrupt`, `SystemExit`, errores de BD
inesperados, etc. Los errores se acumulan en `errores` y la simulación queda en estado
`SIMULADO` aunque algunos empleados fallaron silenciosamente.

**Recomendación**: Cambiar a `except (ValueError, InvalidOperation, ValidationError, AttributeError) as e`
y propagar errores críticos (p.ej. `OperationalError` de BD).

### H-03: Sin `select_for_update()` en cambio de estado del repositorio (SEVERIDAD: MEDIA)

**Archivo**: `retroactivo_repository.py` — `cambiar_estado()`  
**Problema**: El método lee la simulación y modifica su estado en dos operaciones
separadas sin bloqueo. En despliegues con múltiples workers, dos peticiones concurrentes
pueden llevar la simulación a un estado inválido (doble aprobación, doble aplicación).

**Código afectado**:
```python
def cambiar_estado(self, simulacion_id, nuevo_estado, usuario_id=None):
    simulacion = self.get_by_id(simulacion_id)  # ← SIN select_for_update
    ...
    simulacion.save()
```

**Recomendación**:
```python
with transaction.atomic():
    simulacion = SimulacionRetroactivo.objects.select_for_update().get(pk=simulacion_id)
```

---

## 4. Hallazgos de rendimiento

### R-01: N+1 latente en `_obtener_empleados()` (SEVERIDAD: BAJA)

**Archivo**: `retroactivos_use_cases.py`  
**Descripción**: `queryset.select_related('beneficiario')` pero dentro del loop se accede
a `empleado.nombre_completo` (que puede usar `beneficiario.primer_nombre`) y a
`empleado.tipo_identificacion`, `empleado.numero_identificacion`. Las FKs de
`subsidio_transporte`, `subsidio_alimentacion`, `auxilio_conectividad`, `salario_base`
son campos directos → sin N+1.

**Estado**: Aceptable para volúmenes normales (<1000 empleados). Monitorear en entidades
grandes.

---

## 5. Hallazgos de mantenibilidad

### M-01: Tipos de aumento parcialmente implementados (SEVERIDAD: MEDIA)

`TipoAumento` define 5 valores pero `_calcular_nuevo_salario()` solo maneja 2:
- `porcentaje_uniforme` ✅
- `aumento_smlmv` ✅
- `nivelacion` → devuelve `salario_actual` sin cambio (silencioso)
- `escala_grado` → devuelve `salario_actual` sin cambio (silencioso)
- `tabla_salarial` → devuelve `salario_actual` sin cambio (silencioso)

**Riesgo**: Un administrador crea una simulación `nivelacion` y obtiene resultados de
0 pesos sin mensaje de error, asumiendo que el sistema calculó correctamente.

**Recomendación**: Agregar validación explícita o `raise NotImplementedError` para tipos
sin implementar.

### M-02: División por cero potencial en `aumento_smlmv` (SEVERIDAD: MEDIA)

```python
if simulacion.tipo_aumento == 'aumento_smlmv':
    smlmv_anterior = params_anuales.salario_minimo_mensual
    if simulacion.nuevo_smlmv and salario_actual <= smlmv_anterior:
        return Decimal(str(simulacion.nuevo_smlmv))
    if simulacion.nuevo_smlmv:
        proporcion = salario_actual / smlmv_anterior   # ← si smlmv_anterior == 0 → ZeroDivisionError
```

**Recomendación**: Validar `smlmv_anterior > 0` antes de dividir.

---

## 6. Estado de cobertura de tests (previo a F4.5)

| Componente | Tests existentes | Cobertura estimada |
|------------|-----------------|-------------------|
| `calcular_retroactivo_prestaciones()` | `test_retroactivo_prestaciones.py` (11 tests) | 90% |
| `_calcular_diferencia_auxilios()` | `test_retroactivo_auxilios.py` (8 tests) | 85% |
| `_calcular_fsp_retroactivo()` | `test_retroactivo_aportes_patronales.py` (6 tests) | 90% |
| `calcular_aportes_patronales()` | `test_retroactivo_aportes_patronales.py` (3 tests) | 70% |
| `_construir_detalles_rubro()` | `test_retroactivo_documentos_tp2.py` (5 tests) | 80% |
| `AplicarRetroactivoUseCase` | `test_aplicar_retroactivo_parametros.py` (5 tests) | 40% |
| `CrearSimulacionRetroactivoUseCase` | **Sin tests** | 0% |
| `EjecutarSimulacionRetroactivoUseCase.ejecutar()` | **Sin tests de integración** | 0% |
| `_calcular_nuevo_salario()` | **Sin tests** | 0% |
| `_generar_filas_pila_correctiva()` | **Sin tests** | 0% |
| `_calcular_meses_retroactivo()` | **Sin tests** | 0% |
| Flujo completo crear→ejecutar→aplicar | **Sin tests** | 0% |
| Multi-tenant aislamiento | **Sin tests** | 0% |

---

## 7. Tests agregados en F4.5

### 7.1 Tests unitarios puros — `test_f45_retroactivos_puros.py`

| # | Clase/Test | Qué verifica |
|---|-----------|-------------|
| 1 | `TestCalcularNuevoSalarioPorcentaje` × 3 | Porcentaje uniforme: positivo, cero, redondeo |
| 2 | `TestCalcularNuevoSalarioSMLMV` × 3 | SMLMV: empleado en mínimo, empleado > mínimo, sin nuevo_smlmv |
| 3 | `TestCalcularMesesRetroactivo` × 4 | Meses: 1 mes, varios meses, mismo mes, año bisiesto |
| 4 | `TestGenerarFilasPilaTipoN` × 4 | PILA: estructura fila, cálculos, loop meses, tipo N |
| 5 | `TestFSPEscalonado` × 5 | FSP: todos los tramos (< 4, = 4, 6, 17, 17.5, > 20 SMLMV) |
| 6 | `TestCrearSimulacionValidaciones` × 3 | Validaciones: porcentaje requerido, tipo SMLMV, fecha futura |
| 7 | `TestCicloEstados` × 3 | Estados: ejecutar borrador ok, ejecutar simulado → error, ciclo completo |
| 8 | `TestDivisionCeroPotencial` × 2 | Seguridad: SMLMV = 0 no rompe |

### 7.2 Tests de integración — `test_f45_retroactivos_integracion.py`

| # | Clase/Test | Qué verifica |
|---|-----------|-------------|
| 1 | `TestEjecutarSimulacionCompleto` × 4 | Flujo completo: detalles creados, salarios calculados, meses correctos, empleado retirado excluido |
| 2 | `TestAplicarSimulacionCompleto` × 3 | Aplicar: salario actualizado en BD, histórico creado, estado APLICADO |
| 3 | `TestMultiTenantAislamiento` × 2 | Multi-tenant: empleado otra empresa no aparece, simulación otra empresa inaccesible |
| 4 | `TestEjecutarSimulacionSMLMV` × 2 | SMLMV: empleado en mínimo sube al nuevo, empleado superior con proporción |

---

## 8. Acciones recomendadas (priorizadas)

| Prioridad | Acción | Esfuerzo |
|-----------|--------|----------|
| ALTA | Agregar `select_for_update()` en `cambiar_estado()` (H-03) | 15 min |
| ALTA | Validar `smlmv_anterior > 0` antes de dividir (M-02) | 5 min |
| MEDIA | Cambiar `except Exception` a excepciones específicas (H-02) | 30 min |
| MEDIA | Agregar `raise NotImplementedError` para tipos sin implementar (M-01) | 15 min |
| BAJA | Mover `CalculadoraRetroactivoService` a archivo legado (H-01) | 10 min |
| BAJA | Incluir FSP en filas PILA tipo N (H-04) | 30 min |

---

*Fin de auditoría F4.5*
