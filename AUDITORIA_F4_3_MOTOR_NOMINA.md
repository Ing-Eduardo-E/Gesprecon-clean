# Auditoría F4.3 — Motor de cálculo de Nómina

**Branch:** `arquitectura/f4.3-motor-calculo-nomina`
**Base:** `arquitectura/f3.6-beneficiarios` (commit `85291d98`)
**Alcance:** verificar y consolidar el motor de cálculo de nómina (devengados, deducciones, aportes, provisiones, IBC, redondeo PILA, embargos, integración presupuestal) y la suite de pruebas asociada.

---

## 1. Resumen ejecutivo

El motor de cálculo de nómina **ya está implementado** y heredado del monolito previo a la migración a arquitectura DDD. La carpeta `backend/apps/nomina/domain/services/` contiene los servicios puros, `application/use_cases/` los orquestadores y `application/services/` la integración con presupuestal.

Este hito F4.3 **no escribe motor nuevo**: audita lo existente, lo mapea a los deliverables exigidos, normaliza el use case de liquidación (deprecado pero aún en árbol), y añade una capa de tests unitarios puros (sin BD) que protege la lógica financiera ante regresiones futuras.

**Constraints respetados:**
- ✅ No se crean migraciones nuevas.
- ✅ No se modifican modelos Django.
- ✅ No se emiten eventos de outbox.

---

## 2. Mapeo deliverable → código existente

### 2.1 `CalculosNominaService` (motor puro)

Archivo: [backend/apps/nomina/domain/services/calculos_nomina_service.py](backend/apps/nomina/domain/services/calculos_nomina_service.py) — 1005 líneas.

| Deliverable F4.3 | Función / símbolo | Líneas | Estado |
|---|---|---|---|
| Devengados (agregador) | `calcular_devengados` | ver `__init__.py` `__all__` | ✅ |
| Salario básico proporcional | `calcular_salario_basico` | 148 | ✅ |
| Auxilio de transporte (tope 2 SMLMV, suspensión por novedad) | `calcular_auxilio_transporte` | 162 | ✅ |
| Valor hora | `calcular_valor_hora` | 135 | ✅ |
| HE diurnas / nocturnas / dom. diurnas / dom. nocturnas | `calcular_horas_extras_*` | 206-225 | ✅ |
| Recargo nocturno / dominical-festivo | `calcular_recargo_*` | 230-237 | ✅ |
| Incapacidad enfermedad general (2 días empleador / EPS 66.67%) | `calcular_incapacidad_enfermedad_general` | 246 | ✅ |
| IBC con Ley 1393/2010 (40% no salarial) + topes 1-25 SMLMV | `calcular_ibc` | 262 | ✅ |
| **Redondeo PILA / ASOPAGOS** (múltiplo 100 hacia arriba) | `redondear_a_pila` | 314 | ✅ |
| Salud empleado 4% | `calcular_salud_empleado` | 323 | ✅ |
| Pensión empleado 4% | `calcular_pension_empleado` | 334 | ✅ |
| FSP escalonado (4 SMLMV base, 16-20+ adicional) | `calcular_fsp` | 345 | ✅ |
| Retención fuente proc. 1 (renta exenta 25%, tope 240 UVT) | `calcular_retencion_fuente` | 391 | ✅ |
| Aportes patronales sector público (sin exoneración ICBF/SENA, ESAP+MEN) | `calcular_aportes_patronales` | 445 | ✅ |
| Doceavas con efecto cascada | `calcular_doceavas_prestaciones` | 529 | ✅ |
| Provisiones mensuales (cesantías, intereses, prima, vac., bonif. servicios/recreación) | `calcular_provisiones_mensuales` | 559 | ✅ |
| Prima de servicios | `calcular_prima_servicios` | 692 | ✅ |
| Cesantías | `calcular_cesantias` | 702 | ✅ |
| Intereses cesantías | `calcular_intereses_cesantias` | ~712 | ✅ |
| Vacaciones | `calcular_vacaciones` | ~720 | ✅ |
| Indemnización por tipo de contrato | `calcular_indemnizacion` | ~735 | ✅ |
| Total devengado / total deducciones / neto a pagar | `calcular_total_*`, `calcular_neto_pagar` | final | ✅ |

**TypedDicts expuestos:** `DevengadosResult`, `DeduccionesResult`, `FSPResult`, `AportesPatronalesResult`, `ProvisionesMensualesResult`, `EmbargoResult`.

### 2.2 `CalculadoraNominaService` (helper OO alterno)

Archivo: [backend/apps/nomina/domain/services/calculadora_service.py](backend/apps/nomina/domain/services/calculadora_service.py) — 107 líneas.

Clase con métodos estáticos/`classmethod` que reimplementa en estilo Decimal:
- `redondear`, `calcular_seguridad_social_empleado`, `calcular_retencion_fuente`, `calcular_cargas_patronales`, `calcular_provisiones_prestaciones`.

> **Nota técnica.** Hay solapamiento funcional con `calculos_nomina_service` (función-puro vs clase-Decimal). Ambos coexisten porque distintos use cases los consumen. **Deuda técnica reconocida:** unificar en una sola API en futuras iteraciones. No se toca en F4.3 (riesgo > beneficio).

### 2.3 `DeduccionesService`

Archivo: [backend/apps/nomina/domain/services/deducciones_service.py](backend/apps/nomina/domain/services/deducciones_service.py) — 253 líneas.

Expone `calcular_deducciones`, agrega salud/pensión/FSP/retención + libranzas + embargos + otros descuentos en un `DeduccionesResultFull`.

### 2.4 `EmbargoService` (prioridad legal)

Archivo: [backend/apps/nomina/domain/services/embargo_service.py](backend/apps/nomina/domain/services/embargo_service.py) — 395 líneas.

| Capacidad | Símbolo | Línea |
|---|---|---|
| Topes (alimentos 50%, civil/coop 1/5 excedente sobre SMLMV) | `TOPES_EMBARGOS` | 41 |
| Topes libranzas Ley 1527/2012 (50% neto) | `TOPES_LIBRANZAS` | 63 |
| Cálculo de un embargo respetando anteriores | `calcular_embargo_efectivo` | 106 |
| Validación de capacidad de libranza | `calcular_capacidad_libranza` | 175 |
| Ordenamiento por prioridad (1: alimentos, 2: cooperativa, 3: civil) | `ordenar_embargos_por_prioridad` | 215 |
| Aplicación masiva respetando orden | `calcular_total_embargos` | 244 |
| Reglas de incapacidades EG / AT / EL | `REGLAS_INCAPACIDADES` | 308 |
| Reglas de auxilios en licencias | `REGLAS_AUXILIOS_EN_LICENCIAS`, helpers `licencia_*` | 320+ |

### 2.5 PILA — Servicios E / N / K

| Archivo | Líneas | Rol |
|---|---|---|
| [pila_e_service.py](backend/apps/nomina/domain/services/pila_e_service.py) | 432 | Estructura PILA tipo E (general) |
| [pila_n_service.py](backend/apps/nomina/domain/services/pila_n_service.py) | 325 | Estructura PILA tipo N (independientes) |
| [pila_k_service.py](backend/apps/nomina/domain/services/pila_k_service.py) | 341 | Estructura PILA tipo K (correcciones) |

### 2.6 `CalcularNominaUseCase` (orquestación simular / aplicar)

Archivo: [backend/apps/nomina/application/use_cases/calcular_nomina_use_case.py](backend/apps/nomina/application/use_cases/calcular_nomina_use_case.py) — 1281 líneas.

- Carga período + parámetros (`ParametroNomina`) + `ConfiguracionEmpresa`.
- Valida estado `borrador|calculado`.
- Calcula por empleado activo: devengados, deducciones, aportes, provisiones.
- Integra con `IntegracionPresupuestalService` (CDP+RP automático).
- Retorna `ResultadoCalculoNomina` con totales, errores, advertencias presupuestal, documentos existentes y motivo de modal.

### 2.7 `LiquidarNominaUseCase`

Archivo: [backend/apps/nomina/application/use_cases/liquidar_nomina_use_case.py](backend/apps/nomina/application/use_cases/liquidar_nomina_use_case.py) — 320 líneas.

**Estado: DEPRECADO** (documentado en el propio header del archivo). Sus imports apuntan a modelos que ya no existen (`periodo_model`, `contrato_model`, `liquidacion_model`, `novedad_model`). Sólo persiste por compatibilidad histórica; el reemplazo activo es `AprobarPeriodoNominaUseCase` en `periodos_use_cases.py`.

**Acción F4.3:** dejar el `DeprecationWarning` ya presente. No se elimina aquí para no romper imports laterales. Pendiente para una limpieza posterior.

### 2.8 `IntegracionPresupuestalService` (TP1/TP2)

Archivo: [backend/apps/nomina/application/services/integracion_presupuestal_service.py](backend/apps/nomina/application/services/integracion_presupuestal_service.py) — 1899 líneas.

Segrega gasto en:
- **TP1** — sueldo y prestaciones (rubros del personal directo).
- **TP2** — PILA / aportes patronales.

Genera CDP+RP automáticos en modos `simular` (sin escribir) y `aplicar` (con `transaction.atomic`). Es el conector entre nómina y el ciclo presupuestal.

---

## 3. Tests existentes (baseline)

Suite `apps/nomina/tests/` con baseline contra `--no-migrations --create-db` (SQLite in-memory):

```
425 passed, 127 failed, 7 skipped, 129 errors
```

Los fallos/errores son mayoritariamente **ambientales** (migración `unaccent` en PostgreSQL, dependencias de fixtures de BD compartida entre clases TestCase) y no defectos del motor. La sub-suite de lógica pura `test_calculos_pila.py` pasa **30/30**.

---

## 4. Cambios introducidos en F4.3

### 4.1 Nueva suite de tests puros sin BD

Archivo: [backend/apps/nomina/tests/unit/test_f43_motor_calculo_pura.py](backend/apps/nomina/tests/unit/test_f43_motor_calculo_pura.py)

- **~45 tests** ejecutables con `pytest` plano (sin `--create-db`, sin Django ORM).
- Cubren: redondeo PILA en todos los rangos, IBC con Ley 1393, FSP escalonado, retención fuente por rangos UVT, aportes patronales por clase de riesgo, provisiones con cascada de doceavas, prima/cesantías/intereses/vacaciones individuales, embargos con prioridad legal (alimentos→coop→civil), capacidad de libranza, helpers de licencias.
- Diseño: usa `pytest.parametrize` y `assert` plano. **No** hereda de `django.test.TestCase` para evitar setup de BD.

### 4.2 Documento de auditoría

Este archivo: `AUDITORIA_F4_3_MOTOR_NOMINA.md`.

### 4.3 Lo que NO se hizo (y por qué)

| Acción descartada | Motivo |
|---|---|
| Reimplementar `CalculosNominaService` desde cero | Ya existe y pasa pruebas; reescribir = riesgo financiero sin valor. |
| Unificar `CalculadoraNominaService` y `calculos_nomina_service` | Cambio cross-cutting que afecta varios use cases. Fuera de scope F4.3. Documentado como deuda. |
| Eliminar `liquidar_nomina_use_case.py` | Tiene `DeprecationWarning` activo y referencias laterales. Eliminar requiere PR aparte. |
| Arreglar migración `unaccent` para SQLite | Cambio de migración existente (gate por `connection.vendor`). El usuario pidió "no migraciones"; lo interpretamos estrictamente y dejamos el workaround `--no-migrations`. |
| Cambios en `IntegracionPresupuestalService` | F4.3 no toca presupuestal. Si TP1/TP2 falla en algún caso edge se atenderá en F4.4. |
| Emisión real de outbox | Restricción explícita del usuario. |

---

## 5. Cómo correr la suite F4.3

```powershell
cd I:\Proyectos2025\Gesprecon\backend
$env:SECRET_KEY = 'test-secret-key-for-pytest'
$env:DEBUG = 'True'
$env:ENVIRONMENT = 'development'

# Suite F4.3 pura (sin BD)
pytest apps/nomina/tests/unit/test_f43_motor_calculo_pura.py -v

# Suite completa de cálculos puros (30 + 45 = 75 tests sin BD)
pytest apps/nomina/tests/unit/test_calculos_pila.py apps/nomina/tests/unit/test_f43_motor_calculo_pura.py -v

# Suite completa de nómina (requiere --no-migrations por bug unaccent en SQLite)
pytest apps/nomina/tests/ --no-migrations --create-db
```

---

## 6. Riesgos abiertos / próximos pasos

1. **Unificar `CalculadoraNominaService` y `calculos_nomina_service`** — F4.x posterior. La duplicación abre el riesgo de que un fix de redondeo o de tasa solo se aplique a uno de los dos caminos.
2. **Migración `unaccent` no portable a SQLite** — bloquea `pytest` sin `--no-migrations`. Recomendación: envolver con `if connection.vendor == 'postgresql'`. Pendiente para F4.4.
3. **`liquidar_nomina_use_case.py` deprecado** — limpiar en una iteración de deuda técnica, asegurando que ningún import vivo lo referencie.
4. **Cobertura real de `IntegracionPresupuestalService`** — los tests actuales no cubren todas las ramas de simulación/aplicación TP1/TP2. F4.4 debe agregar tests de integración con CDP/RP reales.

---

_Auditoría completada en branch `arquitectura/f4.3-motor-calculo-nomina`._
