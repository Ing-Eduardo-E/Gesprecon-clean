# Análisis Normativo vs. Implementación — Módulo Nómina Gesprecon
**Fecha:** Junio 2025  
**Fuente normativa:** NotebookLM — Nómina y RR.HH. Sector Público Colombia 2026  
**Alcance:** Cruce de hallazgos normativos con el código en `backend/apps/nomina/`

---

## Resumen Ejecutivo

| # | Área | Estado | Riesgo |
|---|------|--------|--------|
| 1 | Período y ciclo de nómina | ✅ Conforme | Bajo |
| 2 | Seguridad social (PILA) — tasas | ✅ Conforme | Bajo |
| 3 | Factores salariales y IBC | ⚠️ Brecha parcial | Medio |
| 4 | Novedades — clasificación | ✅ Conforme | Bajo |
| 5 | Novedades — efecto en IBC/prestaciones | ⚠️ Brecha parcial | Medio |
| 6 | Prestaciones sociales — doceavas cascada | ✅ Conforme | Bajo |
| 7 | Retroactivo — `calcular_diferencias()` | ❌ Brecha crítica | Alto |
| 8 | Retroactivo — cascada doceavas en diferencias | ❌ Brecha crítica | Alto |
| 9 | Retroactivo — PILA correctiva | ⚠️ No implementado | Alto |
| 10 | Retroactivo — CDP/RP de diferencias | ⚠️ No verificado | Medio |

---

## 1. Período y Ciclo de Nómina

### Normativa
- **Ciclo:** mensual (pagos pueden ejecutarse quincenalmente).
- **Plazos novedades:** primeros 10 días calendario. Diciembre: primera semana. HE: primeros 7 días. Incapacidades/licencias: día hábil siguiente.
- **6 pasos:** Recepción novedades → Sistema/pre-nómina → Deducciones → CDP → Revisión/aprobación → PILA + DISFON.

### Código
No existe modelo de "período" con validación de plazos en el dominio. La restricción es operativa (UI).

### Veredicto
✅ Sin brecha de cálculo. La validación de plazos es responsabilidad del proceso operativo.

---

## 2. Seguridad Social — Tasas y Exoneración

### Normativa
| Concepto | Empleador | Empleado | Total |
|----------|-----------|----------|-------|
| Salud | 8.5% | 4% | 12.5% |
| Pensión | 12% | 4% | 16% |
| FSP | variable | 0% | +1% a +2% (>4 SMLMV) |
| ARL | 100% emp. | 0% | Riesgo I: 0.522% / V: 6.960% |
| CCF | 4% | 0% | **NUNCA exonerado** |

**Exoneración Ley 1607/2012:** personas jurídicas + naturales ≥2 trabajadores → exoneradas de salud/pensión empleador para trabajadores **< 10 SMLMV**. CCF 4%: sin exoneración posible.

**IBC:** incluye asignación básica, gastos de representación, prima técnica, prima antigüedad, bonificación servicios, HE/recargos.  
**Excluido del IBC para SS:** auxilio transporte (Ley 344/1996 Art. 17).  
**Incluido en base prestaciones sociales:** auxilio transporte (Ley 1ª/1963).

### Código — `calculadora_service.py`
```python
# Salud: empleado 4%, empleador 8.5% ✅
# Pensión: empleado 4%, empleador 12% ✅
# FSP escalado por tramos ✅
# IBC = total_devengado - auxilio_transporte - viaticos_no_const ✅
```

### Veredicto
✅ Tasas correctas. Exclusión auxilio transporte del IBC correcta.

---

## 3. Factores Salariales — Municipios

### Normativa (Q3)
- Competencia salarial: **exclusiva del Gobierno Nacional**. Los municipios no pueden crear factores adicionales.
- Factores válidos: asignación básica, gastos representación (SOLO alcaldes/gobernadores), prima técnica, HE/recargos, auxilio alimentación/transporte, prima servicios/vacaciones, bonificación servicios, viáticos (>180 días/año), incrementos antigüedad pre-Decreto 710/1978.
- **Bonificación Dirección Alcaldes 5ª/6ª categoría:** 8× salario mensual, 3 cuotas/año — **NO es factor salarial** para el cálculo de otras prestaciones.

### Código
No se encontró tratamiento especial de la Bonificación Dirección en `calculos_prestaciones.py` ni en `calculadora_service.py`. Si una entidad de 5ª/6ª categoría la registra como "otros factores salariales", entrará incorrectamente a la base de doceavas.

### Brecha ⚠️
El sistema no tiene un tipo de concepto marcado como "NO factor salarial" (similar a cómo el auxilio transporte se excluye del IBC). Si la Bonificación de Dirección se categoriza incorrectamente, inflará las bases de prestaciones.

**Recomendación:** agregar una categoría de concepto `BONIFICACION_DIRECCION` que se devenga pero se excluya de `otros_factores_salariales` en `calcular_doceavas_prestaciones()`.

---

## 4. Novedades — Clasificación y Registro

### Normativa (Q4)
| Tipo | Impacto Salario | Impacto IBC | Impacto Prestaciones |
|------|-----------------|-------------|----------------------|
| Incapacidad EG (días 1-3) | 100% empleador | Sin cambio | Computa como servicio |
| Incapacidad EG (día 4-90) | 2/3 IBC mes anterior | Reducido | Computa como servicio |
| Incapacidad EG (días 91-180) | 1/2 IBC | Reducido | Computa como servicio |
| Incapacidad AT/EL | 100% IBC día 1-180 | Sin cambio | Computa como servicio |
| Licencia maternidad/paternidad | 100% salario | Sin cambio | Computa como servicio |
| Vacaciones | Salario íntegro (anticipado) | Incluye parafiscales | No interrumpe |
| Licencia no remunerada | 0 | 0 | Descuenta proporcional |
| Suspensión | 0 | 0 | Descuenta proporcional + pierde aux. transporte |
| Embargo/libranza | Sin cambio | Sin cambio | Sin cambio |
| HE/recargos | Incrementa | Incrementa | Incrementa (cesantías, primas) |
| Encargo | Salario cargo temporal | Incrementa | Proporcional por período |

### Código — `novedades_types.py`
El archivo define la taxonomía de tipos de novedad. La clasificación es correcta en estructura.

### Veredicto
✅ Taxonomía adecuada.

### Brecha ⚠️ — Encargos
Durante el encargo **no se devenga prima de antigüedad** (confirmado normativamente). Verificar que el sistema no aplique prima de antigüedad al salario del cargo en encargo.

---

## 5. Prestaciones Sociales — Doceavas con Efecto Cascada

### Normativa (Q5)
Orden de cascada (Decreto Ley 1045/1978):

```
Bonificación Servicios  →  doceava_bonif = (asig_básica + gastos_rep) × 50% / 12
Prima Servicios         →  doceava_ps   = (base + doceava_bonif) × 15d / 12
Prima Vacaciones        →  doceava_pv   = (base + doceava_bonif + doceava_ps) × 15d / 12
Prima Navidad           →  doceava_pn   = (base + doceava_bonif + doceava_ps + doceava_pv) / 12
Cesantías               →  base_ces     = base + doceava_bonif + doceava_ps + doceava_pv + doceava_pn
```

Puntos normativos clave:
- **Prima servicios:** pago **anual**, causa 1 jul → 30 jun siguiente, se paga primeros 15 días de julio. (No semestral como en el privado.)
- **Prima vacaciones:** pagada mínimo 5 días antes del inicio del descanso.
- **Bonificación recreación:** SOLO base = asignación básica (sin otros factores).
- **Bonificación servicios:** 50% si ≤ tope (hasta 2 SMLMV o umbral Decreto 620/2025) / 35% si supera tope.
- **Cesantías:** régimen anualizado, corte 31 dic, consignación fondo antes del 15 feb.
- **Intereses cesantías:** 12% anual, solo régimen anualizado.

### Código — `calculos_prestaciones.py`
```python
# calcular_doceavas_prestaciones() — cascada correcta ✅
# Bonificación servicios: 50%/35% con umbral_bonificacion_servicios ✅
# Prima servicios: 15 días ✅
# Prima vacaciones: 15 días, incluye doceava_bonif + doceava_ps ✅
# Prima navidad: 30 días, base completa ✅
# Cesantías: base incluye doceava_pn ✅
# Bonificación recreación: base = solo asig_básica (via base_prima_vacaciones) — verificar ✅
```

### Veredicto
✅ La cascada de doceavas está correctamente implementada como motor único.

### Brecha ⚠️ — Prima servicios (fecha)
El código calcula correctamente la prima, pero si la UI o el proceso permite generarla en diciembre (confundiendo con el privado), sería error operativo. Verificar que la generación colectiva restrinja la prima de servicios a julio.

---

## 6. BRECHA CRÍTICA: `retroactivo_service.py` — `calcular_diferencias()`

### Normativa (Q6)
Cuando se expide un decreto de aumento salarial retroactivo:
1. **Sí se debe reliquidar** la diferencia de todas las prestaciones ya pagadas.
2. La diferencia se liquida en el mes en que se cancela el retroactivo.
3. El **efecto cascada de las doceavas aplica sobre la diferencia**: si sube la asig. básica → sube 1/12 prima navidad → sube la base de cesantías de diferencia.
4. Se requiere **nuevo CDP** para cada rubro (sueldos, primas, cesantías).
5. **PILA:** el IBC aumenta → se recalcula SS en el mismo ciclo del mes del retroactivo.

### Código actual — Brecha identificada

```python
# retroactivo_service.py L20-26
# ❌ otros_devengados se mantiene FIJO (HE, viáticos const., prima técnica, etc.)
teorico_dev = teorico_sueldo + teorico_aux_trans + liquidacion_original.otros_devengados

# ❌ prov_teorica usa CalculadoraNominaService.calcular_provisiones_prestaciones()
# que NO usa el motor de cascada de calculos_prestaciones.py
prov_teorica = CalculadoraNominaService.calcular_provisiones_prestaciones(teorico_dev, teorico_sueldo)
```

**Gap 1 — `otros_devengados` fijo:**  
HE, viáticos constitutivos y prima técnica están dentro de `otros_devengados`. Permanecen con el valor original aunque el decreto cambie la base de liquidación. Si hay novedades variables (HE en meses retroactivos), la diferencia calculada es incorrecta por omisión.

> *Mitigación posible:* documentar explícitamente que el servicio asume que los devengados variables no cambian. Aceptable si el decreto solo modifica la asignación básica. Debe quedar explícito en el código.

**Gap 2 — Motor de provisiones no usa cascada:**  
`calcular_provisiones_prestaciones()` en `calculadora_service.py` calcula provisiones proporcionales mensuales. Al usarse para diferencias retroactivas anualizadas, la base de cesantías NO incluirá la doceava de prima de navidad incrementada (efecto cascada sobre la diferencia).

**Gap 3 — PILA correctiva:**  
El servicio calcula `diferencia_ibc` y `diferencia_salud_empleado`/`diferencia_pension_empleado`, pero no existe lógica que genere un archivo plano PILA tipo N (corrección) para los meses retroactivos. La diferencia queda registrada en el sistema pero no se instruye la generación de planilla correctiva.

**Gap 4 — CDP/RP de diferencias:**  
El servicio retorna un dict de diferencias monetarias pero no existe integración con el módulo presupuestal para solicitar CDP de las diferencias calculadas. El operador debe hacer esto manualmente.

### Impacto económico del Gap 2 (ejemplo)

Suponer: asig. básica original = $4.000.000, aumento retroactivo = 5% ($200.000).

| Concepto | Cálculo correcto | Cálculo actual (sin cascada) | Diferencia |
|----------|-----------------|------------------------------|------------|
| Δ Bonif. servicios | $200.000 × 50% = $100.000/año → $8.333/mes | $0 (no calculado) | −$8.333 |
| Δ Prima servicios | base+Δbonif × 15d | base × 15d | Subestimado |
| Δ Prima navidad | cascada completa | simplificada | Subestimado |
| Δ Cesantías | incluye Δpn/12 | no incluye | Subestimado |

---

## 7. BRECHA CRÍTICA: Cascada Doceavas sobre Diferencias Retroactivas

### Normativa
La norma ordena reliquidar las primas ya pagadas con el nuevo salario. Por tanto, el 1/12 de prima navidad que entra en la base de cesantías también aumenta proporcionalmente.

### Código
`calcular_diferencias()` en `retroactivo_service.py` calcula:
```python
prov_teorica = CalculadoraNominaService.calcular_provisiones_prestaciones(teorico_dev, teorico_sueldo)
```
Este método calcula la provisión mensual (1/12 de la prestación anual), pero **no desagrega** si la variación en `teorico_sueldo` dispara la cascada completa sobre el total acumulado del período retroactivo.

### Corrección requerida
Para retroactivos multiperiodo (ej. enero–mayo = 5 meses), la diferencia de cesantías debe calcularse:

```python
# Correcto — para N meses retroactivos:
doceavas_nuevas = calcular_doceavas_prestaciones(
    salario_base=nuevo_salario,
    auxilio_transporte=nuevo_aux_trans,
    otros_factores_salariales=...,
    smlmv=smmlv,
)
# Base cesantías mes = salario + aux_trans + doceavas_nuevas (todos los 1/12)
base_cesantias_nueva = nuevo_salario + nuevo_aux_trans + sum(doceavas_nuevas.values())
diferencia_cesantias_mes = (base_cesantias_nueva - base_cesantias_original) / 30 * dias
diferencia_cesantias_total = diferencia_cesantias_mes * N_meses_retroactivos
```

---

## 8. Estado Implementación PILA Tipo K (Estudiantes)

### Normativa (Q2 — gap del notebook)
El notebook no contiene documentación sobre tipos PILA E, N, K, A.

### Código — `pila_k_service.py` (exploración previa)
- Tipo K: estudiantes en práctica.
- ARL única contribución, IBC = SMLMV, tipo cotizante 23.
- Correcto según la norma general, pero sin respaldo del notebook de referencia.

---

## 9. Resumen de Brechas y Plan de Acción

### Brechas CRÍTICAS (Alto riesgo legal y económico)

#### B1 — Retroactivo sin cascada doceavas
**Archivo:** `retroactivo_service.py` L34  
**Problema:** `calcular_provisiones_prestaciones()` no aplica cascada completa sobre diferencias.  
**Corrección:** Reemplazar por llamada a `calcular_doceavas_prestaciones()` de `calculos_prestaciones.py` y recalcular base de cesantías con todas las doceavas incrementadas.

#### B2 — Retroactivo sin PILA correctiva
**Archivo:** `retroactivo_service.py`  
**Problema:** Se calcula `diferencia_ibc` pero no se genera instrucción de planilla PILA correctiva (tipo N).  
**Corrección:** Agregar campo `requiere_pila_correctiva: bool` y lista de períodos afectados en el resultado de `calcular_diferencias()`.

#### B3 — Retroactivo sin integración presupuestal
**Problema:** Las diferencias calculadas no disparan solicitud de CDP/RP.  
**Corrección:** Integrar `retroactivo_service.py` con el módulo presupuestal al aprobar el retroactivo.

### Brechas MEDIAS (Riesgo operativo/legal)

#### B4 — Bonificación Dirección (municipios 5ª/6ª) sin exclusión de base
**Archivo:** `calculos_prestaciones.py` — `calcular_doceavas_prestaciones()`  
**Corrección:** Agregar tipo de concepto `BONIFICACION_DIRECCION` excluido de `otros_factores_salariales`.

#### B5 — Prima de antigüedad durante encargo
**Archivo:** lógica de encargos (no localizada).  
**Corrección:** Verificar que al liquidar encargo se excluya prima antigüedad del salario del cargo temporal.

#### B6 — `otros_devengados` fijo en retroactivo
**Archivo:** `retroactivo_service.py` L26  
**Corrección:** Al menos documentar el supuesto. Si el decreto también afecta viáticos/HE, agregar parámetro `recalcular_variables: bool`.

---

## 10. Hallazgos Positivos (Confirmados por Normativa)

| Elemento | Código | Normativa | Estado |
|----------|--------|-----------|--------|
| Exclusión auxilio transporte del IBC | `teorico_ibc = teorico_dev - teorico_aux_trans - viaticos_no_const` | Ley 344/1996 Art. 17 | ✅ |
| Inclusión auxilio transporte en base cesantías | `calcular_doceavas_prestaciones(auxilio_transporte=...)` | Ley 1ª/1963 | ✅ |
| Tasas SS (salud 12.5%, pensión 16%) | `calculadora_service.py` | Confirmado Q2 | ✅ |
| FSP escalado por tramos | `calculadora_service.py` | Confirmado Q2 | ✅ |
| Cascada doceavas (4 niveles) | `calculos_prestaciones.py` — motor único | Decreto Ley 1045/1978 | ✅ |
| Bonificación servicios 50%/35% | `calcular_doceavas_prestaciones()` | Decreto 473/2022 | ✅ |
| Bonificación recreación — solo asig. básica | Excluye otros factores | Decreto 330/2018 | ✅ |
| Competencia salarial exclusiva Gobierno Nacional | Sin lógica de creación de factores adicionales | Confirmado Q3 | ✅ |
| CCF 4% nunca exonerado | `calculadora_service.py` | Confirmado Q2 | ✅ |
| Prima servicios es anual (no semestral) | `calculos_prestaciones.py` | Confirmado Q5 | ✅ |

---

## 11. Próximos Pasos Recomendados

1. **Inmediato:** Corregir `retroactivo_service.py` para usar `calcular_doceavas_prestaciones()` al calcular diferencias de prestaciones (B1).
2. **Corto plazo:** Agregar campo `periodos_afectados` y `diferencia_ibc_por_periodo` en el resultado de `calcular_diferencias()` para orientar la generación de planillas PILA correctivas (B2).
3. **Medio plazo:** Integrar flujo de retroactivo con módulo presupuestal para solicitar CDP automáticamente (B3).
4. **Revisar:** Categorización de conceptos salariales para Bonificación de Dirección en entidades de 5ª/6ª categoría (B4).
5. **Documentar:** Supuesto de `otros_devengados` fijo en `retroactivo_service.py` con comentario explícito (B6).
