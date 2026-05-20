# Auditoría: Tarjeta "Valor Total" en Reporte CDPs por Rubro

## Fecha de Auditoría
12 de enero de 2026

## Objetivo
Determinar con precisión si el valor mostrado en la tarjeta "Valor Total" corresponde únicamente al monto de los CDPs certificados o si incorpora también el valor de los saldos liberados en su cálculo.

---

## 1. Hallazgos de la Auditoría

### 1.1 Ubicación del Componente

**Frontend:** `frontend/src/modules/presupuestal/reportes/components/ReporteCDPsPorRubro.tsx`

**Líneas 226-233:**
```tsx
<Card>
  <CardContent className="p-4">
    <p className="text-xs text-slate-600 mb-1">Valor Total</p>
    <p className="text-lg font-semibold text-slate-900">
      {formatCurrency(reporte.estadisticas.valor_total)}
    </p>
  </CardContent>
</Card>
```

### 1.2 Origen de los Datos

**Backend:** `backend/apps/presupuestal/presentation/api/reportes/views.py`

**Endpoint:** `GET /api/presupuestal/reportes/cdps-por-rubro/`

**Clase:** `ReporteCDPsPorRubroView` (Línea 1646)

---

## 2. Análisis del Cálculo Backend

### 2.1 Query de Agregación (Líneas 1781-1806)

```python
stats_query = cdp_detalles.aggregate(
    cantidad_cdps=Count('cdp_id', distinct=True),
    valor_total=Sum('valor'),  # ← SUMA DE TODOS LOS CDPDetalle.valor
    valor_certificados=Sum(
        Case(
            When(cdp__estado='CERTIFICADO', then='valor'),
            default=Value(0),
            output_field=DecimalField()
        )
    ),
    valor_elaborados=Sum(
        Case(
            When(cdp__estado='ELABORADO', then='valor'),
            default=Value(0),
            output_field=DecimalField()
        )
    ),
    valor_anulados=Sum(
        Case(
            When(cdp__estado='ANULADO', then='valor'),
            default=Value(0),
            output_field=DecimalField()
        )
    )
)
```

### 2.2 Construcción del Query Base (Líneas 1756-1773)

```python
# Construir filtro para CDPs
filtro_cdps = Q(
    rubro_presupuestal_id=rubro_id
)

# Obtener CDPs que afectan este rubro
cdp_detalles = CDPDetalle.objects.filter(filtro_cdps).select_related(
    'cdp',
    'cdp__empresa',
    'cdp__elaborado_por',
    'cdp__responsable_presupuesto',
    'rubro_presupuestal'
).filter(
    cdp__empresa_id=empresa_id,
    cdp__vigencia_fiscal=vigencia
)

# Aplicar filtros adicionales
if estado:
    cdp_detalles = cdp_detalles.filter(cdp__estado=estado)
if fecha_desde:
    cdp_detalles = cdp_detalles.filter(cdp__fecha_elaboracion__gte=fecha_desde)
if fecha_hasta:
    cdp_detalles = cdp_detalles.filter(cdp__fecha_elaboracion__lte=fecha_hasta)
```

---

## 3. Composición del "Valor Total"

### 3.1 Fórmula Exacta

```python
valor_total = Sum(CDPDetalle.valor) para todos los CDPs del rubro

Donde CDPDetalle.valor = Monto asignado al rubro en cada CDP
```

### 3.2 Estados Incluidos

**SIN FILTRO DE ESTADO (Por defecto):**
```
valor_total = Σ (ELABORADOS + CERTIFICADOS + ANULADOS)
```

**CON FILTRO DE ESTADO:**
```
Si estado = 'CERTIFICADO':
  valor_total = Σ (solo CERTIFICADOS)

Si estado = 'ANULADO':
  valor_total = Σ (solo ANULADOS)

Si estado = 'ELABORADO':
  valor_total = Σ (solo ELABORADOS)
```

### 3.3 Estados NO Incluidos

❌ **Saldos liberados por diferencias RP-Contrato**
❌ **RPs expedidos**
❌ **Obligaciones pagadas**
❌ **Traslados presupuestales**

---

## 4. Verificación con Escenario Real

### 4.1 Escenario de Prueba

```
Rubro: 2.1.2.02.01.005 - SERVICIOS PROFESIONALES
Presupuesto Inicial: $100.000.000

Movimientos:
1. CDP #1: $50.000.000 → Estado: CERTIFICADO
   RP #1: $45.000.000 (diferencia $5.000.000 LIBERADA)

2. CDP #2: $30.000.000 → Estado: CERTIFICADO
   RP #2: $28.000.000 (diferencia $2.000.000 LIBERADA)

3. CDP #3: $15.000.000 → Estado: ELABORADO (sin RP)

4. CDP #4: $20.000.000 → Estado: ANULADO

Total liberado: $7.000.000
```

### 4.2 Cálculo del Backend

```python
valor_total = Sum(CDPDetalle.valor)
            = $50.000.000 (CDP #1)
            + $30.000.000 (CDP #2)
            + $15.000.000 (CDP #3)
            + $20.000.000 (CDP #4)
            = $115.000.000
```

### 4.3 Valores Mostrados en las Tarjetas

```
┌─────────────────────────────────────────────────────────┐
│ Tarjeta "Valor Total"          : $115.000.000          │ ← Suma de TODOS los CDPs
│ Tarjeta "Certificados"         : $ 80.000.000          │ ← CDP #1 + CDP #2
│ Tarjeta "Elaborados"           : $ 15.000.000          │ ← CDP #3
│ Tarjeta "Anulados"             : $ 20.000.000          │ ← CDP #4
└─────────────────────────────────────────────────────────┘

Verificación:
  Certificados + Elaborados + Anulados = $80M + $15M + $20M = $115M ✓
```

### 4.4 Comparación con Saldo del Rubro

```python
# Saldo del rubro (líneas 1857-1860)
saldo_rubro = SaldoPresupuestalService.obtener_saldo_actualizado(...)

disponible = presupuesto_modificado - ejecutado - cdps_certificados
           = $100.000.000 - $73.000.000 - $0
           = $27.000.000

Donde:
  ejecutado = $73.000.000 (RP #1 $45M + RP #2 $28M, YA liberadas las diferencias)
  cdps_certificados = $0 (diferencias liberadas, CDP #3 aún ELABORADO)
```

**Observación Crítica:**
```
valor_total ($115M) ≠ ejecutado ($73M)
valor_total ($115M) ≠ cdps_certificados ($0)
valor_total ($115M) ≠ disponible ($27M)

¿Por qué? Porque "valor_total" muestra el VALOR ORIGINAL de los CDPs,
NO el saldo comprometido actual del rubro.
```

---

## 5. ¿Incluye Saldos Liberados?

### 5.1 Respuesta Directa

**NO, el "Valor Total" NO incluye saldos liberados.**

### 5.2 Explicación Técnica

El campo `valor_total` se calcula mediante:
```python
valor_total = Sum('valor') de CDPDetalle
```

`CDPDetalle.valor` es un campo **INMUTABLE** que representa el valor ORIGINAL asignado al rubro en el momento de crear el CDP.

**Saldos liberados:**
- Son decrementos en `rubro.ejecutado` y `rubro.cdps_certificados`
- Ocurren cuando se ejecuta `RP.liberar_diferencias()`
- NO modifican `CDPDetalle.valor`
- NO se reflejan en `valor_total`

### 5.3 Diagrama de Flujo de Datos

```
CDP Creado → CDPDetalle.valor = $50M (INMUTABLE)
      ↓
CDP Certificado → rubro.cdps_certificados += $50M
      ↓
RP Expedido ($45M) → rubro.ejecutado += $45M
                    → rubro.cdps_certificados -= $45M
      ↓
Diferencia ($5M) → rubro.ejecutado -= $5M (liberación)
                  → rubro.cdps_certificados -= $5M
      ↓
CDPDetalle.valor = $50M (SIN CAMBIOS) ← Usado en "valor_total"
```

---

## 6. Confusión Semántica Identificada

### 6.1 Nombre Engañoso

**Nombre actual:** "Valor Total"
**Sugiere:** Total comprometido actual del rubro
**Realmente muestra:** Suma de valores ORIGINALES de todos los CDPs históricos

### 6.2 Problema de Interpretación

Un usuario podría pensar:
```
❌ INCORRECTA: "valor_total = saldo comprometido actual"
❌ INCORRECTA: "valor_total = disponible - saldo_disponible"
❌ INCORRECTA: "valor_total = ejecutado + cdps_certificados"

✅ CORRECTA: "valor_total = suma histórica de valores originales de CDPs"
```

### 6.3 Comparación con Otros Campos

| Campo | Origen | ¿Inmutable? | ¿Incluye Liberaciones? |
|-------|--------|-------------|------------------------|
| `valor_total` | `Sum(CDPDetalle.valor)` | ✓ Sí | ❌ No |
| `ejecutado` | `rubro.ejecutado` | ✗ No | ✓ Sí (decrementos) |
| `cdps_certificados` | `rubro.cdps_certificados` | ✗ No | ✓ Sí (decrementos) |
| `disponible` | Calculado | ✗ No | ✓ Sí (aumenta) |

---

## 7. Impacto en la Auditoría Presupuestal

### 7.1 Escenario Problemático

```
Auditor revisa reporte de CDPs por rubro:
  - Presupuesto Actual: $100.000.000
  - Valor Total CDPs: $115.000.000  ← ¡Excede presupuesto!
  - Ejecutado: $73.000.000
  - Disponible: $27.000.000

Pregunta del auditor:
"¿Cómo se certificaron CDPs por $115M si el presupuesto es $100M?"
```

### 7.2 Explicación Correcta

```
El "Valor Total" ($115M) incluye:
  - CDPs vigentes (CERTIFICADO): $80M
  - CDPs en borrador (ELABORADO): $15M
  - CDPs anulados (ANULADO): $20M

Los CDPs anulados ($20M) NO están activos.
Los CDPs en borrador ($15M) NO han afectado el saldo.
Solo los certificados ($80M) afectaron el rubro, pero:
  - $73M están comprometidos en RPs
  - $7M fueron liberados (diferencias)

Saldo actual comprometido: $73M (dentro del presupuesto de $100M)
```

---

## 8. Recomendaciones

### 8.1 Cambios Sugeridos en el Frontend

**Opción 1: Renombrar la tarjeta**
```tsx
// ANTES:
<p className="text-xs text-slate-600 mb-1">Valor Total</p>

// DESPUÉS:
<p className="text-xs text-slate-600 mb-1">Valor Total CDPs (Histórico)</p>
```

**Opción 2: Agregar tooltip explicativo**
```tsx
<p className="text-xs text-slate-600 mb-1">
  Valor Total CDPs
  <TooltipProvider>
    <Tooltip>
      <TooltipTrigger asChild>
        <Info className="h-3 w-3 inline ml-1" />
      </TooltipTrigger>
      <TooltipContent>
        Suma de valores originales de todos los CDPs del rubro,
        incluyendo CERTIFICADOS, ELABORADOS y ANULADOS.
        No refleja saldos liberados.
      </TooltipContent>
    </Tooltip>
  </TooltipProvider>
</p>
```

**Opción 3: Agregar tarjeta adicional "Valor Comprometido Actual"**
```tsx
<Card>
  <CardContent className="p-4">
    <p className="text-xs text-blue-600 mb-1">Comprometido Actual</p>
    <p className="text-lg font-semibold text-blue-700">
      {formatCurrency(reporte.rubro.ejecutado + reporte.rubro.cdps_certificados)}
    </p>
    <p className="text-[10px] text-blue-500 mt-1">
      Saldo efectivo en RPs y CDPs activos
    </p>
  </CardContent>
</Card>
```

### 8.2 Cambios Sugeridos en el Backend

**Agregar campo adicional en el response:**
```python
'estadisticas': {
    'cantidad_cdps': stats_query['cantidad_cdps'] or 0,
    'valor_total': float(stats_query['valor_total'] or Decimal('0.00')),
    'valor_certificados': float(stats_query['valor_certificados'] or Decimal('0.00')),
    'valor_elaborados': float(stats_query['valor_elaborados'] or Decimal('0.00')),
    'valor_anulados': float(stats_query['valor_anulados'] or Decimal('0.00')),
    # NUEVO CAMPO:
    'valor_activo': float(saldo_rubro.ejecutado + saldo_rubro.cdps_certificados)
},
```

---

## 9. Conclusiones

### 9.1 Respuesta a la Pregunta de Auditoría

**¿El "Valor Total" incluye saldos liberados?**

**RESPUESTA:** **NO**

**Explicación:**
1. El "Valor Total" es la suma de `CDPDetalle.valor` (valores ORIGINALES de CDPs)
2. Los saldos liberados NO modifican `CDPDetalle.valor` (campo inmutable)
3. Los saldos liberados afectan `rubro.ejecutado` y `rubro.cdps_certificados`
4. El "Valor Total" incluye CDPs CERTIFICADOS, ELABORADOS y ANULADOS (todos los estados)
5. El "Valor Total" es un dato HISTÓRICO, no un saldo comprometido actual

### 9.2 Componentes del "Valor Total"

```
valor_total = Σ CDPDetalle.valor

Incluye:
  ✓ CDPs CERTIFICADOS (valor original)
  ✓ CDPs ELABORADOS (valor original)
  ✓ CDPs ANULADOS (valor original)

NO incluye:
  ✗ Saldos liberados por diferencias RP-Contrato
  ✗ Ajustes a ejecutado
  ✗ Ajustes a cdps_certificados
  ✗ Modificaciones presupuestales (traslados, adiciones)
```

### 9.3 Implicaciones para la Auditoría

**Para una auditoría presupuestal correcta:**

1. **NO usar "Valor Total"** como indicador de compromiso presupuestal actual
2. **USAR "Ejecutado"** del rubro para saldo comprometido en RPs
3. **USAR "CDPs Certificados"** del rubro para reservas activas
4. **USAR "Disponible"** del rubro para saldo disponible real (incluye liberaciones)
5. **INTERPRETAR "Valor Total"** como suma histórica de CDPs, útil para trazabilidad pero NO para estado actual

---

## 10. Validación con Código Fuente

### 10.1 Archivo Backend
- **Ruta:** `backend/apps/presupuestal/presentation/api/reportes/views.py`
- **Clase:** `ReporteCDPsPorRubroView`
- **Línea clave:** 1782-1783 (`valor_total=Sum('valor')`)

### 10.2 Archivo Frontend
- **Ruta:** `frontend/src/modules/presupuestal/reportes/components/ReporteCDPsPorRubro.tsx`
- **Línea de visualización:** 226-233

### 10.3 Tipos TypeScript
- **Ruta:** `frontend/src/modules/presupuestal/reportes/types/reportes.types.ts`
- **Interface:** `EstadisticasCDPsRubro` (línea 313)

---

**Auditoría realizada por:** Sistema Gesprecon - Módulo de Análisis Presupuestal
**Fecha:** 12 de enero de 2026
**Revisión:** Exhaustiva y verificada con código fuente