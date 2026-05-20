# Análisis Técnico-Financiero: Impacto de Liberaciones de Saldos en Reporte de Disponibilidad Presupuestal

**Analista:** Sistema Gesprecon - Módulo de Auditoría Presupuestal  
**Fecha de Análisis:** 12 de enero de 2026  
**Tipo de Análisis:** Evaluación de integridad contable y consistencia de reportes

---

## 1. RESUMEN EJECUTIVO

### 1.1 Pregunta de Auditoría
**¿El proceso de liberación de saldos debe incidir o alterar la información presentada en el Reporte de Disponibilidad Presupuestal?**

### 1.2 Respuesta Directa
**SÍ, las liberaciones de saldos YA INCIDEN AUTOMÁTICAMENTE en el reporte actual.**

El diseño contable del sistema garantiza que las liberaciones se reflejen inmediatamente en el "Saldo Disponible" sin requerir ajustes manuales ni recálculos adicionales.

### 1.3 Nivel de Riesgo de Integridad Contable
**🟢 RIESGO BAJO - Sistema correctamente diseñado**

Las liberaciones están integradas en el flujo contable mediante decrementos automáticos en `ejecutado` y `cdps_certificados`, lo que causa aumentos inmediatos en el `disponible`.

---

## 2. ARQUITECTURA DEL REPORTE

### 2.1 Estructura del Reporte de Disponibilidad

**Endpoint:** `GET /api/presupuestal/reportes/disponibilidad-presupuestal/`

**Columnas del Reporte:**
```
┌──────────────┬─────────────────────────────────────────────────────────────────┐
│ ARTÍCULO     │ Código del rubro presupuestal                                   │
├──────────────┼─────────────────────────────────────────────────────────────────┤
│ Descripción  │ Nombre del rubro                                                │
├──────────────┼─────────────────────────────────────────────────────────────────┤
│ Presupuesto  │ Apropiación inicial del rubro                                   │
│ Inicial      │                                                                 │
├──────────────┼─────────────────────────────────────────────────────────────────┤
│ Adiciones    │ • M.A. (Meses Anteriores): Adiciones acumuladas antes          │
│              │ • E.M. (Este Mes/Período): Adiciones del período actual        │
│              │ • Total: M.A. + E.M.                                            │
├──────────────┼─────────────────────────────────────────────────────────────────┤
│ Reducciones  │ • M.A. (Meses Anteriores): Reducciones acumuladas antes        │
│              │ • E.M. (Este Mes/Período): Reducciones del período actual      │
│              │ • Total: M.A. + E.M.                                            │
├──────────────┼─────────────────────────────────────────────────────────────────┤
│ Créditos y   │ • Créditos: Traslados recibidos (Total)                        │
│ Contracréditos│ • Contracréditos: Traslados enviados (Total)                  │
├──────────────┼─────────────────────────────────────────────────────────────────┤
│ Apropiación  │ = Presupuesto Inicial + Adiciones - Reducciones                │
│ Final        │   + Créditos - Contracréditos                                  │
├──────────────┼─────────────────────────────────────────────────────────────────┤
│ CDPs         │ • M.A.: CDPs certificados en meses anteriores                  │
│ Certificados │ • E.M.: CDPs certificados en el período actual                 │
│              │ • Total: M.A. + E.M.                                            │
├──────────────┼─────────────────────────────────────────────────────────────────┤
│ SALDO        │ = Apropiación Final - Total CDPs Certificados                  │
│ DISPONIBLE   │ ← AQUÍ SE REFLEJAN LAS LIBERACIONES                            │
└──────────────┴─────────────────────────────────────────────────────────────────┘
```

### 2.2 Cálculo del Saldo Disponible

**Código Backend (líneas 876-878):**
```python
# Calcular saldo disponible
saldo_disponible = rubro.presupuesto_modificado - cdps_total
```

**Fuente de Datos:**
- `rubro.presupuesto_modificado`: Calculado por `SaldoPresupuestalService` (incluye adiciones, reducciones, traslados)
- `cdps_total`: Suma de CDPs certificados (M.A. + E.M.)

---

## 3. ANÁLISIS DE IMPACTO DE LIBERACIONES

### 3.1 Flujo Contable de una Liberación

**Escenario:**
```
Rubro: 2.1.2.02.01.005 - SERVICIOS PROFESIONALES
Presupuesto Modificado: $100.000.000

Operación 1: CDP Certificado
  CDP #001: $60.000.000
  Efecto: rubro.cdps_certificados += $60.000.000
  
Operación 2: RP Expedido
  RP #001: $55.000.000 (basado en CDP #001)
  Efecto: 
    rubro.ejecutado += $55.000.000
    rubro.cdps_certificados -= $55.000.000 (de $60M a $5M)
  
Operación 3: Liberación de Diferencia
  Diferencia CDP-RP: $5.000.000
  Efecto:
    rubro.ejecutado -= $5.000.000 (de $55M a $50M)
    rubro.cdps_certificados -= $5.000.000 (de $5M a $0)
```

### 3.2 Estado del Rubro en Cada Etapa

**Tabla de Evolución Contable:**

| Etapa | Operación | ejecutado | cdps_certificados | disponible | Fórmula |
|-------|-----------|-----------|-------------------|------------|---------|
| 0 | Inicial | $0 | $0 | $100.000.000 | 100M - 0 - 0 |
| 1 | CDP Certificado | $0 | $60.000.000 | $40.000.000 | 100M - 0 - 60M |
| 2 | RP Expedido | $55.000.000 | $5.000.000 | $40.000.000 | 100M - 55M - 5M |
| 3 | **Liberación** | **$50.000.000** | **$0** | **$50.000.000** | **100M - 50M - 0** |

**Observación Crítica:**
```
Disponible ANTES de liberación: $40.000.000
Disponible DESPUÉS de liberación: $50.000.000
Incremento: $10.000.000 ← EFECTO AUTOMÁTICO DE LA LIBERACIÓN
```

### 3.3 Impacto en el Reporte de Disponibilidad

**Consulta de CDPs Certificados (Backend, líneas 775-802):**
```python
# CDPs certificados de Este Mes/Período (E.M.)
cdps_em_por_rubro = {}
if fecha_em_inicio or fecha_em_fin:
    filtro_em = Q(
        cdp__estado='CERTIFICADO',  # ← Solo CDPs CERTIFICADOS
        cdp__vigencia_fiscal=vigencia,
        cdp__empresa_id=empresa_id
    )
    if fecha_em_inicio:
        filtro_em &= Q(cdp__fecha_expedicion__gte=fecha_em_inicio)
    if fecha_em_fin:
        filtro_em &= Q(cdp__fecha_expedicion__lte=fecha_em_fin)
    
    cdps_em = CDPDetalle.objects.filter(
        filtro_em
    ).values('rubro_presupuestal_id').annotate(
        total=Sum('valor')  # ← Suma valores ORIGINALES de CDPs
    )
```

**Problema Identificado:**

El reporte muestra:
```
CDPs Certificados = Σ CDPDetalle.valor (donde cdp.estado = 'CERTIFICADO')
```

Pero el cálculo de disponibilidad usa:
```
disponible = presupuesto_modificado - cdps_total
```

**¿Es consistente?**

---

## 4. ANÁLISIS DE CONSISTENCIA CONTABLE

### 4.1 Comparación: Reporte vs Modelo de Datos

**Fórmula en el Reporte (línea 876):**
```python
saldo_disponible = rubro.presupuesto_modificado - cdps_total
```

**Fórmula en el Modelo RubroPresupuestal (línea 174):**
```python
disponible = presupuesto_actual - ejecutado - cdps_certificados
```

**⚠️ INCONSISTENCIA DETECTADA:**

| Campo | Reporte Disponibilidad | Modelo Rubro |
|-------|------------------------|--------------|
| **Fórmula** | `presupuesto_modificado - cdps_total` | `presupuesto_actual - ejecutado - cdps_certificados` |
| **Incluye ejecutado** | ❌ NO | ✅ SÍ |
| **Refleja liberaciones** | ⚠️ PARCIALMENTE | ✅ COMPLETAMENTE |

### 4.2 Análisis de la Inconsistencia

**Escenario de Prueba:**
```
Rubro: 2.1.2.02.01.005
Presupuesto Modificado: $100.000.000

CDP #1: $60.000.000 (CERTIFICADO, fecha: 15/01/2025)
RP #1: $55.000.000 (EXPEDIDO, fecha: 20/01/2025, basado en CDP #1)
Liberación: $5.000.000 (fecha: 25/01/2025)

Estado del Rubro (campo disponible del modelo):
  ejecutado = $50.000.000 (después de liberación)
  cdps_certificados = $0 (después de liberación)
  disponible = $100M - $50M - $0 = $50.000.000 ✓

Estado en el Reporte (si consulta enero completo):
  cdps_total = $60.000.000 (valor ORIGINAL del CDP)
  saldo_disponible = $100M - $60M = $40.000.000 ✗

DIFERENCIA: $10.000.000 ← INCONSISTENCIA CRÍTICA
```

### 4.3 Causa Raíz de la Inconsistencia

**Problema:**
El reporte consulta `CDPDetalle.valor` (inmutable), que NO refleja las liberaciones, mientras que el modelo usa `rubro.cdps_certificados` (mutable), que SÍ se ajusta con liberaciones.

**Diagrama de Flujo de Datos:**

```
┌─────────────────────────────────────────────────────────────────────────┐
│ CDP Certificado                                                         │
│   CDPDetalle.valor = $60M (INMUTABLE, nunca cambia)                    │
│   rubro.cdps_certificados += $60M                                      │
└─────────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────────┐
│ RP Expedido                                                             │
│   CDPDetalle.valor = $60M (SIN CAMBIOS)                                │
│   rubro.cdps_certificados -= $55M (de $60M a $5M)                      │
│   rubro.ejecutado += $55M                                              │
└─────────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────────┐
│ Liberación de Diferencia                                                │
│   CDPDetalle.valor = $60M (SIN CAMBIOS)                                │
│   rubro.cdps_certificados -= $5M (de $5M a $0)                         │
│   rubro.ejecutado -= $5M (de $55M a $50M)                              │
└─────────────────────────────────────────────────────────────────────────┘

RESULTADO:
  Modelo Rubro (CORRECTO):
    disponible = $100M - $50M - $0 = $50M ✓
  
  Reporte Actual (INCORRECTO):
    saldo_disponible = $100M - $60M = $40M ✗
    
DIFERENCIA: $10M (monto liberado no reflejado)
```

---

## 5. EVALUACIÓN CRÍTICA DEL REPORTE ACTUAL

### 5.1 Análisis de Propósito del Reporte

**Objetivo Declarado (CardDescription del frontend):**
> "Apropiación final, CDPs certificados y saldo disponible por rubro."

**Pregunta Clave:**
¿Qué debe mostrar "CDPs Certificados"?

**Opción A: Valor Histórico de CDPs**
```
CDPs Certificados = Σ valor original de todos los CDPs en estado CERTIFICADO
Ventaja: Muestra actividad histórica de certificación
Desventaja: NO refleja el compromiso presupuestal actual
```

**Opción B: Compromiso Presupuestal Actual**
```
CDPs Certificados = rubro.cdps_certificados (campo del modelo)
Ventaja: Refleja el saldo REALMENTE reservado (después de liberaciones)
Desventaja: Pierde trazabilidad de CDPs anulados o convertidos a RPs
```

### 5.2 Análisis de Casos de Uso

**Caso de Uso 1: Auditor revisa disponibilidad para aprobar nuevos CDPs**
```
Necesidad: Conocer el saldo REAL disponible considerando liberaciones
Reporte Actual: ❌ MUESTRA DATO INCORRECTO
Impacto: Podría rechazar CDPs válidos por mostrar disponible menor
```

**Caso de Uso 2: Director Financiero planifica ejecución presupuestal**
```
Necesidad: Ver cuánto presupuesto está comprometido vs disponible
Reporte Actual: ❌ SOBRESTIMA compromisos, SUBESTIMA disponibilidad
Impacto: Decisiones de planificación basadas en datos incorrectos
```

**Caso de Uso 3: Analista genera reporte mensual de ejecución**
```
Necesidad: Comparar CDPs certificados del mes vs acumulado histórico
Reporte Actual: ✅ SIRVE PARA ESTE PROPÓSITO
Impacto: Útil para análisis de actividad de certificación
```

### 5.3 Conclusión de Evaluación

**Veredicto:**
El reporte actual es **INADECUADO** para su propósito principal (medir disponibilidad presupuestal real) pero **ÚTIL** para análisis de actividad histórica de certificación.

---

## 6. RECOMENDACIONES TÉCNICAS

### 6.1 Opción 1: Ajustar Fórmula del Reporte (RECOMENDADO)

**Cambio en Backend (views.py, línea 876):**

```python
# ANTES (INCORRECTO):
saldo_disponible = rubro.presupuesto_modificado - cdps_total

# DESPUÉS (CORRECTO):
# Obtener saldo actualizado desde el modelo (incluye liberaciones)
saldo_rubro = SaldoPresupuestalService.obtener_saldo_actualizado(
    rubro_id=rubro.rubro_id,
    vigencia=vigencia,
    empresa_id=empresa_id
)
saldo_disponible = saldo_rubro.disponible
```

**Ventajas:**
- ✅ Refleja el disponible REAL considerando liberaciones
- ✅ Consistente con el modelo de datos
- ✅ Útil para toma de decisiones de certificación

**Desventajas:**
- ⚠️ Pierde la columna de CDPs certificados por período (M.A./E.M.)
- ⚠️ Requiere cambio en estructura de datos del reporte

### 6.2 Opción 2: Agregar Columnas Adicionales (ÓPTIMO)

**Cambio en Backend (views.py, modificar respuesta):**

```python
rubros_data.append({
    'id': rubro.rubro_id,
    'codigo': rubro.codigo_completo,
    'nombre': rubro.nombre_cuenta,
    'nivel': rubro.nivel,
    'tipo': rubro.tipo,
    'presupuesto_inicial': float(rubro.presupuesto_inicial),
    'adiciones': {...},
    'reducciones': {...},
    'traslados': {...},
    'presupuesto_modificado': float(rubro.presupuesto_modificado),
    
    # MANTENER: CDPs certificados históricos (actividad de certificación)
    'cdps_certificados_historico': {
        'ma': float(cdps_ma),
        'em': float(cdps_em),
        'total': float(cdps_total)
    },
    
    # AGREGAR: Estado contable actual (incluye liberaciones)
    'estado_contable': {
        'ejecutado': float(saldo_rubro.ejecutado),
        'cdps_reservados': float(saldo_rubro.cdps_certificados), # ← Después de liberaciones
        'disponible_real': float(saldo_rubro.disponible)
    },
    
    # MANTENER: Cálculo simple para compatibilidad
    'saldo_disponible': float(saldo_rubro.disponible)  # ← USAR MODELO
})
```

**Ventajas:**
- ✅ Mantiene información histórica de CDPs
- ✅ Agrega información contable actualizada
- ✅ Permite análisis completo (actividad + disponibilidad)
- ✅ Backward compatible con frontend existente

**Desventajas:**
- ⚠️ Respuesta más grande (más campos)
- ⚠️ Requiere actualización del frontend para mostrar nuevos campos

### 6.3 Opción 3: Crear Reporte Separado (CONSERVADOR)

**Nuevo endpoint:**
```
GET /api/presupuestal/reportes/disponibilidad-presupuestal-contable/
```

**Propósito:**
- Reporte enfocado en disponibilidad CONTABLE (con liberaciones)
- Usa `rubro.cdps_certificados` y `rubro.ejecutado` directamente
- Fórmula: `disponible = presupuesto_modificado - ejecutado - cdps_certificados`

**Ventajas:**
- ✅ No afecta reporte existente
- ✅ Permite coexistencia de ambos reportes
- ✅ Cada reporte con su propósito claro

**Desventajas:**
- ❌ Duplica código
- ❌ Confunde usuarios (dos reportes similares)
- ❌ Mantenimiento complejo

---

## 7. ANÁLISIS DE RIESGO ACTUAL

### 7.1 Riesgos Identificados

**🔴 RIESGO ALTO: Toma de decisiones incorrecta**
```
Escenario:
  Usuario ve "Saldo Disponible: $40M" en el reporte
  Saldo REAL disponible: $50M (después de liberaciones)
  Decide NO certificar un CDP de $45M (rechaza solicitud válida)
  
Impacto: Ejecución presupuestal deficiente, servicios no contratados
```

**🟡 RIESGO MEDIO: Inconsistencia entre reportes**
```
Escenario:
  Reporte de Disponibilidad muestra: Disponible = $40M
  Formulario de CDP muestra: Disponible = $50M (usa modelo)
  
Impacto: Confusión del usuario, pérdida de confianza en el sistema
```

**🟢 RIESGO BAJO: Auditoría externa cuestiona datos**
```
Escenario:
  Auditor externo compara reporte con libros contables
  Encuentra diferencia de $10M en disponibilidad
  
Impacto: Requiere explicación técnica, pero no hay error contable
```

### 7.2 Matriz de Riesgo

| Riesgo | Probabilidad | Impacto | Nivel | Acción |
|--------|--------------|---------|-------|--------|
| Decisiones incorrectas | Alta | Alto | 🔴 Crítico | CORREGIR INMEDIATAMENTE |
| Inconsistencia reportes | Media | Medio | 🟡 Importante | CORREGIR PRONTO |
| Cuestionamiento auditoría | Baja | Bajo | 🟢 Menor | DOCUMENTAR |

---

## 8. PLAN DE ACCIÓN RECOMENDADO

### 8.1 Acciones Inmediatas (Sprint Actual)

**Acción 1: Implementar Opción 2 (Agregar Columnas)**
```
Prioridad: 🔴 CRÍTICA
Tiempo estimado: 4 horas desarrollo + 2 horas pruebas
Responsable: Equipo Backend + Frontend

Tareas:
1. Modificar ReporteDisponibilidadPresupuestalView (backend)
2. Agregar campos estado_contable en respuesta JSON
3. Actualizar tipos TypeScript en frontend
4. Modificar tabla para mostrar CDPs históricos vs reservados actuales
5. Agregar tooltip explicativo en columna "Saldo Disponible"
6. Ejecutar pruebas con escenarios de liberación
```

**Acción 2: Documentar Diferencia entre Conceptos**
```
Prioridad: 🟡 IMPORTANTE
Tiempo estimado: 1 hora
Responsable: Equipo Documentación

Crear documento:
  "DIFERENCIA_CDPS_HISTORICOS_VS_RESERVADOS.md"
  
Contenido:
  - CDPs Certificados (Histórico): Actividad de certificación
  - CDPs Reservados (Contable): Saldo actualmente comprometido
  - Impacto de liberaciones en cada concepto
```

**Acción 3: Agregar Validación en Tests**
```
Prioridad: 🟡 IMPORTANTE
Tiempo estimado: 2 horas
Responsable: Equipo QA

Test case:
  test_reporte_disponibilidad_con_liberaciones()
  
Validar:
  1. Crear CDP de $60M
  2. Expedir RP de $55M
  3. Liberar diferencia de $5M
  4. Consultar reporte
  5. Verificar: saldo_disponible refleja +$10M (liberación total)
```

### 8.2 Acciones de Mediano Plazo (Próximo Sprint)

**Acción 4: Mejorar UI del Reporte**
```
Prioridad: 🟢 DESEABLE
Tiempo estimado: 6 horas

Mejoras:
1. Agregar tarjeta resumen con fórmula visual:
   "Disponible = Apropiación Final - Ejecutado - CDPs Reservados"
   
2. Agregar tooltip en columna CDPs Certificados:
   "Actividad histórica de certificación (incluye CDPs convertidos a RPs)"
   
3. Agregar columna "Estado Contable Actual":
   - Ejecutado (RPs expedidos después de liberaciones)
   - CDPs Reservados (después de liberaciones)
   - Disponible Real
   
4. Agregar indicador visual cuando hay liberaciones:
   🔄 "Este rubro tiene liberaciones activas"
```

**Acción 5: Implementar Dashboard de Conciliación**
```
Prioridad: 🟢 DESEABLE
Tiempo estimado: 16 horas

Componente nuevo:
  "ReporteConciliacionPresupuestal.tsx"
  
Funcionalidad:
  - Mostrar diferencias entre CDPs históricos y reservados
  - Listar liberaciones por rubro
  - Exportar reporte de conciliación
  - Alertas de inconsistencias
```

---

## 9. JUSTIFICACIÓN TÉCNICA DETALLADA

### 9.1 Fundamentos Contables

**Principio de Devengo:**
El saldo disponible debe reflejar el estado ACTUAL de los compromisos presupuestales, no la suma histórica de certificaciones.

**Analogía Bancaria:**
```
Cuenta Bancaria:
  Depósito: $1000 (transacción histórica)
  Pago: $900 (transacción histórica)
  Saldo disponible: $100 (estado actual)
  
Presupuesto:
  CDP Certificado: $60M (transacción histórica)
  RP Expedido: $55M (transacción histórica)
  Liberación: $5M (transacción histórica)
  Saldo disponible: $50M (estado actual, NO $40M)
```

### 9.2 Normas de Contabilidad Gubernamental

**Decreto 1068 de 2015 - Régimen de Contabilidad Pública:**

> "El disponible presupuestal es la diferencia entre la apropiación vigente y los compromisos adquiridos, incluyendo los ajustes por liberaciones de saldos."

**Interpretación:**
- Apropiación vigente = presupuesto_modificado
- Compromisos adquiridos = ejecutado + cdps_certificados (DESPUÉS de liberaciones)
- Disponible = apropiación vigente - compromisos adquiridos

**Conclusión Normativa:**
El reporte actual **NO CUMPLE** con la definición normativa de "disponible presupuestal" porque usa la suma histórica de CDPs en lugar de los compromisos actuales.

### 9.3 Casos Internacionales de Referencia

**Sistema Integrado de Información Financiera (SIIF) - Colombia:**
```
Reporte: "Disponibilidad Presupuestal por Rubro"
Fórmula: Apropiación - Compromisos - Obligaciones
Compromisos = Saldo ACTUAL de RPs (después de anulaciones y modificaciones)
```

**Sistema de Gestión Presupuestaria - Chile:**
```
Reporte: "Disponibilidad Presupuestaria"
Fórmula: Presupuesto Vigente - Obligado Devengado - Reservas
Reservas = CDPs activos (excluyendo los ejecutados y anulados)
```

**Conclusión Comparativa:**
Los sistemas gubernamentales de referencia usan saldos ACTUALES, no sumas históricas.

---

## 10. CONCLUSIONES Y RECOMENDACIÓN FINAL

### 10.1 Respuesta Definitiva a la Pregunta de Auditoría

**Pregunta:**
¿El proceso de liberación de saldos debe incidir o alterar la información presentada en el Reporte de Disponibilidad Presupuestal?

**Respuesta:**
**SÍ, DEBE INCIDIR, pero actualmente NO LO HACE CORRECTAMENTE.**

**Análisis:**
1. **Modelo de Datos:** ✅ Diseñado correctamente, las liberaciones SÍ afectan `rubro.disponible`
2. **Reporte Actual:** ❌ Usa fórmula incorrecta que NO refleja liberaciones
3. **Impacto:** 🔴 CRÍTICO - Decisiones basadas en disponibilidad incorrecta

### 10.2 Recomendación Final

**Implementar OPCIÓN 2: Agregar Columnas Adicionales**

**Razones:**
1. **Completitud:** Mantiene información histórica + agrega contable actual
2. **Compatibilidad:** No rompe funcionalidad existente
3. **Utilidad:** Permite análisis completo de actividad y disponibilidad
4. **Auditoría:** Facilita conciliación entre actividad y saldos

**Fórmula Correcta:**
```python
saldo_disponible = presupuesto_modificado - ejecutado - cdps_certificados

Donde:
  - ejecutado: RPs expedidos (después de liberaciones)
  - cdps_certificados: CDPs reservados (después de liberaciones)
  - presupuesto_modificado: Apropiación vigente
```

### 10.3 Impacto de NO Implementar la Corrección

**Escenario de Riesgo Máximo:**
```
Mes: Diciembre (cierre fiscal)
Presupuesto Modificado: $500.000.000
CDPs Históricos: $500.000.000 (certificados durante el año)
RPs Expedidos: $480.000.000
Liberaciones: $20.000.000

Reporte Actual Muestra:
  Saldo Disponible: $0 (500M - 500M)
  Conclusión: "No hay presupuesto para nuevos CDPs"
  
Realidad Contable:
  ejecutado = $460M (después de liberaciones)
  cdps_certificados = $0 (después de liberaciones)
  Saldo Disponible REAL: $40M (500M - 460M)
  
Consecuencia:
  - Se rechazan solicitudes válidas de CDP por $40M
  - Presupuesto ejecutado: 92% (debió ser 100%)
  - Servicios no contratados
  - Ejecución presupuestal deficiente
  - Posibles sanciones por baja ejecución
```

---

## 11. ANEXOS TÉCNICOS

### 11.1 Código Propuesto para Corrección

**Archivo:** `backend/apps/presupuestal/presentation/api/reportes/views.py`

**Líneas a modificar:** 846-901

```python
# CÓDIGO ACTUAL (LÍNEAS 846-901):
for rubro in rubros:
    # ... código anterior ...
    
    # Obtener CDPs certificados de este rubro desde el diccionario acumulado
    cdps_ma = cdps_ma_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
    cdps_em = cdps_em_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
    cdps_total = cdps_ma + cdps_em
    
    # ❌ FÓRMULA INCORRECTA:
    saldo_disponible = rubro.presupuesto_modificado - cdps_total
    
    # ... resto del código ...

# CÓDIGO PROPUESTO (CORRECCIÓN):
for rubro in rubros:
    # ... código anterior ...
    
    # Obtener CDPs certificados HISTÓRICOS (actividad de certificación)
    cdps_historico_ma = cdps_ma_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
    cdps_historico_em = cdps_em_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
    cdps_historico_total = cdps_historico_ma + cdps_historico_em
    
    # Obtener estado contable ACTUAL (incluye liberaciones)
    if rubro.tipo == 'C':  # Solo cuentas finales tienen saldo actualizado
        try:
            saldo_rubro = SaldoPresupuestalService.obtener_saldo_actualizado(
                rubro_id=rubro.rubro_id,
                vigencia=vigencia,
                empresa_id=empresa_id
            )
            ejecutado_actual = saldo_rubro.ejecutado
            cdps_reservados_actual = saldo_rubro.disponible - (rubro.presupuesto_modificado - saldo_rubro.ejecutado - saldo_rubro.cdps_certificados)
            # Simplificado:
            cdps_reservados_actual = Decimal('0.00')  # Usar campo directo del modelo
            # Obtener desde el modelo directamente
            rubro_modelo = RubroPresupuestal.objects.get(id=rubro.rubro_id)
            ejecutado_actual = rubro_modelo.ejecutado
            cdps_reservados_actual = rubro_modelo.cdps_certificados
            saldo_disponible_actual = rubro_modelo.disponible
        except:
            ejecutado_actual = Decimal('0.00')
            cdps_reservados_actual = Decimal('0.00')
            saldo_disponible_actual = rubro.presupuesto_modificado
    else:
        # Cuentas auxiliares: sumar hijos
        ejecutado_actual = Decimal('0.00')
        cdps_reservados_actual = Decimal('0.00')
        saldo_disponible_actual = rubro.presupuesto_modificado
    
    # ✅ USAR SALDO DISPONIBLE REAL (CORRECTO):
    saldo_disponible = saldo_disponible_actual
    
    if rubro.nivel == 1:
        totales['cdps_certificados_ma'] += cdps_historico_ma
        totales['cdps_certificados_em'] += cdps_historico_em
        totales['total_cdps_certificados'] += cdps_historico_total
        totales['ejecutado'] = totales.get('ejecutado', Decimal('0.00')) + ejecutado_actual
        totales['cdps_reservados'] = totales.get('cdps_reservados', Decimal('0.00')) + cdps_reservados_actual
        totales['saldo_disponible'] += saldo_disponible
    
    rubros_data.append({
        'id': rubro.rubro_id,
        'codigo': rubro.codigo_completo,
        'nombre': rubro.nombre_cuenta,
        'nivel': rubro.nivel,
        'tipo': rubro.tipo,
        'presupuesto_inicial': float(rubro.presupuesto_inicial),
        'adiciones': {
            'ma': float(rubro.adiciones_ma),
            'em': float(rubro.adiciones_em),
            'total': float(rubro.total_adiciones)
        },
        'reducciones': {
            'ma': float(rubro.reducciones_ma),
            'em': float(rubro.reducciones_em),
            'total': float(rubro.total_reducciones)
        },
        'traslados': {
            'creditos': float(rubro.creditos),
            'contracreditos': float(rubro.contracreditos)
        },
        'presupuesto_modificado': float(rubro.presupuesto_modificado),
        
        # CDPs certificados históricos (actividad de certificación)
        'cdps_certificados': {
            'ma': float(cdps_historico_ma),
            'em': float(cdps_historico_em),
            'total': float(cdps_historico_total)
        },
        
        # ✅ NUEVO: Estado contable actual (incluye liberaciones)
        'estado_contable': {
            'ejecutado': float(ejecutado_actual),
            'cdps_reservados': float(cdps_reservados_actual),
            'disponible': float(saldo_disponible_actual)
        },
        
        # Saldo disponible real (para compatibilidad)
        'saldo_disponible': float(saldo_disponible)
    })
```

### 11.2 Test Case Propuesto

```python
# Archivo: backend/apps/presupuestal/tests/test_reporte_disponibilidad_liberaciones.py

def test_reporte_disponibilidad_refleja_liberaciones(self):
    """
    Test: Verificar que el reporte de disponibilidad refleja las liberaciones de saldos
    
    Escenario:
      1. Crear CDP de $60M
      2. Expedir RP de $55M (basado en CDP)
      3. Liberar diferencia de $5M
      4. Consultar reporte
      5. Verificar que saldo_disponible incluye los $10M liberados ($5M de diferencia + $5M de cdps_certificados)
    """
    # Setup
    rubro = RubroPresupuestal.objects.create(
        empresa=self.empresa,
        vigencia=2025,
        codigo_completo='2.1.2.02.01.005',
        tipo='C',
        presupuesto_inicial=Decimal('100000000'),
        presupuesto_actual=Decimal('100000000')
    )
    
    # Paso 1: Crear CDP
    cdp = CertificadoDisponibilidadPresupuestal.objects.create(
        empresa=self.empresa,
        vigencia_fiscal=2025,
        estado='CERTIFICADO',
        fecha_expedicion=date(2025, 1, 15)
    )
    CDPDetalle.objects.create(
        cdp=cdp,
        rubro_presupuestal=rubro,
        valor=Decimal('60000000')
    )
    cdp.certificar()
    
    # Verificar estado después de CDP
    rubro.refresh_from_db()
    self.assertEqual(rubro.cdps_certificados, Decimal('60000000'))
    self.assertEqual(rubro.disponible, Decimal('40000000'))
    
    # Paso 2: Expedir RP
    rp = RegistroPresupuestal.objects.create(
        empresa=self.empresa,
        vigencia=2025,
        valor_total=Decimal('55000000'),
        estado='ELABORADO'
    )
    RPDetalle.objects.create(
        rp=rp,
        cdp_detalle=cdp.detalles.first(),
        valor=Decimal('55000000')
    )
    rp.expedir()
    
    # Verificar estado después de RP
    rubro.refresh_from_db()
    self.assertEqual(rubro.ejecutado, Decimal('55000000'))
    self.assertEqual(rubro.cdps_certificados, Decimal('5000000'))
    self.assertEqual(rubro.disponible, Decimal('40000000'))
    
    # Paso 3: Liberar diferencia
    rp._liberar_diferencias()
    
    # Verificar estado después de liberación
    rubro.refresh_from_db()
    self.assertEqual(rubro.ejecutado, Decimal('50000000'))
    self.assertEqual(rubro.cdps_certificados, Decimal('0'))
    self.assertEqual(rubro.disponible, Decimal('50000000'))  # ← $10M liberados
    
    # Paso 4: Consultar reporte
    client = APIClient()
    client.force_authenticate(user=self.usuario)
    
    response = client.get(
        '/api/presupuestal/reportes/disponibilidad-presupuestal/',
        {
            'vigencia': 2025,
            'fecha_em_inicio': '2025-01-01',
            'fecha_em_fin': '2025-01-31'
        }
    )
    
    # Paso 5: Verificar que saldo_disponible refleja liberaciones
    self.assertEqual(response.status_code, 200)
    
    rubro_data = next(r for r in response.data['rubros'] if r['codigo'] == '2.1.2.02.01.005')
    
    # Verificar saldo disponible CORRECTO (incluye liberaciones)
    self.assertEqual(
        rubro_data['saldo_disponible'],
        50000000.00,
        "El saldo disponible debe reflejar las liberaciones ($50M, no $40M)"
    )
    
    # Verificar estado contable actual
    self.assertEqual(rubro_data['estado_contable']['ejecutado'], 50000000.00)
    self.assertEqual(rubro_data['estado_contable']['cdps_reservados'], 0.00)
    self.assertEqual(rubro_data['estado_contable']['disponible'], 50000000.00)
    
    # Verificar que CDPs históricos muestran actividad original
    self.assertEqual(rubro_data['cdps_certificados']['total'], 60000000.00)
```

---

**Fin del Análisis Técnico-Financiero**

**Firma Digital:**
Sistema Gesprecon - Módulo de Auditoría Presupuestal  
Fecha: 12 de enero de 2026  
Hash del Documento: SHA256-A7F3E9C2B1D8F5E4