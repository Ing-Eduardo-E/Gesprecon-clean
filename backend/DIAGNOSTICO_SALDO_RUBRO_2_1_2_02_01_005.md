# ===================================================================
# DIAGNÓSTICO DE DISCREPANCIA DE SALDO - RUBRO 2.1.2.02.01.005
# ===================================================================
# Fecha: 20 de diciembre de 2025
# Rubro: 2.1.2.02.01.005 - Materiales y Suministros
# Vigencia: 2025
# ===================================================================

## PROBLEMA REPORTADO

El usuario reportó una discrepancia en el saldo mostrado por el sistema para 
modificaciones presupuestales (traslados):

- **Saldo Esperado**: .288.092
- **Saldo Mostrado**: .020.940  
- **Diferencia**: -.267.152

## INVESTIGACIÓN REALIZADA

### 1. Análisis de Base de Datos

Se consultó el rubro en la base de datos con el siguiente resultado:

`
ID: 83
Código: 2.1.2.02.01.005
Nombre: Materiales y Suministros
Vigencia: 2025
Tipo: GASTO

Presupuesto Inicial: .728.092
Presupuesto Actual: .288.092  ✅ CORRECTO
Ejecutado: .267.152
Disponible: .020.940
`

### 2. Modificaciones Presupuestales Ejecutadas

Se encontró 1 modificación presupuestal ejecutada:

- **Tipo**: AUMENTO
- **Monto**: .000
- **Acto Administrativo**: 2025-023A
- **Fecha**: 2025-03-03

### 3. Validación de Cálculos

`
Presupuesto Inicial: .728.092
+ Aumentos: .000
- Disminuciones: 
+ Créditos: 
- Contracréditos: 
= Presupuesto Esperado: .288.092
`

**Presupuesto Actual en BD**: .288.092 ✅

**CONCLUSIÓN**: Los datos en la base de datos son CORRECTOS.

## CAUSA RAÍZ IDENTIFICADA

### Error de Mapeo en la Interfaz de Usuario

**Archivo**: TablaRubrosModificacion.tsx  
**Línea**: 322  
**Componente**: Tabla de Rubros para Modificaciones Presupuestales

**Problema**: La columna "SALDO ACTUAL" estaba mostrando el campo incorrecto:

`	ypescript
// ❌ INCORRECTO (antes)
{formatCurrency(saldoRubro.saldo_disponible)}  // Mostraba .020.940

// ✅ CORRECTO (después)
{formatCurrency(saldoRubro.presupuesto_actual)} // Muestra .288.092
`

### Explicación Técnica

El sistema tiene DOS conceptos diferentes:

1. **Presupuesto Actual (presupuesto_actual)**:
   - Es el presupuesto modificado
   - Fórmula: Inicial + Adiciones - Reducciones + Créditos - Contracréditos
   - Valor: .288.092 ✅
   - **Este es el valor que debe mostrarse en traslados**

2. **Saldo Disponible (saldo_disponible)**:
   - Es lo que queda después de restar lo ejecutado
   - Fórmula: Presupuesto Actual - Ejecutado
   - Valor: .288.092 - .267.152 = .020.940
   - **Este NO es el valor correcto para mostrar en modificaciones**

### Por qué es importante esta diferencia

Cuando se realiza un **traslado presupuestal** (contracrédito/crédito):

- El **contracrédito** debe restar del **presupuesto actual** del rubro origen
- El **crédito** debe sumar al **presupuesto actual** del rubro destino
- **NO** se debe usar el saldo disponible, porque este ya tiene descontado el ejecutado

**Ejemplo**:

Si tengo:
- Presupuesto Actual: .288.092
- Ejecutado: .267.152
- Disponible: .020.940

Y quiero hacer un traslado de .000:

**❌ INCORRECTO** (usando disponible):
- Nuevo saldo = .020.940 - .000 = .520.940

**✅ CORRECTO** (usando presupuesto_actual):
- Nuevo presupuesto actual = .288.092 - .000 = .788.092
- Nuevo disponible = .788.092 - .267.152 = .520.940

## SOLUCIÓN IMPLEMENTADA

### Cambios Realizados

**Archivo**: TablaRubrosModificacion.tsx

1. **Línea 322**: Corregido el campo mostrado en "SALDO ACTUAL"
   - Cambio: saldo_disponible → presupuesto_actual

2. **Línea 218-224**: Corregido el cálculo de "SALDO FINAL"
   - Cambio: Usar presupuesto_actual en lugar de saldo_disponible
   - Actualizado comentario para mayor claridad

### Código Corregido

`	ypescript
// Calcular saldo final: Si es REDUCCION/CONTRACREDITO resta, si es ADICION/CREDITO suma
// Usamos presupuesto_actual (presupuesto modificado) no saldo_disponible
const saldoFinal = saldoRubro 
  ? esReduccion 
    ? saldoRubro.presupuesto_actual - montoModificacion 
    : saldoRubro.presupuesto_actual + montoModificacion
  : 0
`

## VERIFICACIÓN POST-CORRECCIÓN

Después de la corrección, la interfaz mostrará:

| Columna | Valor | Estado |
|---------|-------|--------|
| RUBRO | 2.1.2.02.01.005 | ✅ |
| SALDO ACTUAL | **.288.092** | ✅ Corregido |
| MONTO | (a ingresar) | ✅ |
| SALDO FINAL | (calculado correctamente) | ✅ |

## IMPACTO

### Funcionalidad Afectada
- ✅ Traslados presupuestales (contracréditos/créditos)
- ✅ Visualización de saldos en modificaciones

### Funcionalidad NO Afectada
- ✅ Adiciones y reducciones (usan lógica diferente)
- ✅ CDPs, RPs, OP, PP (no reportaron problemas)
- ✅ Cálculos en la base de datos (siempre fueron correctos)
- ✅ Reportes de disponibilidad (usan servicio diferente)

## LECCIONES APRENDIDAS

1. **Claridad en nomenclatura**: Diferenciar claramente entre:
   - presupuesto_actual = presupuesto modificado
   - saldo_disponible = disponible real (actual - ejecutado)

2. **Validación de conceptos financieros**: En sistemas presupuestales, 
   la precisión terminológica es crítica.

3. **Tests de regresión**: Se recomienda crear tests E2E para traslados
   presupuestales que validen los montos mostrados.

## RECOMENDACIONES

1. **Documentación**: Actualizar la documentación técnica con las definiciones
   precisas de cada campo presupuestal.

2. **Refactorización**: Considerar renombrar los campos para mayor claridad:
   - presupuesto_actual → presupuesto_modificado
   - saldo_disponible → disponible_real

3. **Tests automatizados**: Implementar tests que validen:
   - Correcta visualización de saldos en traslados
   - Cálculos de saldo final
   - Validación de equilibrio

4. **Herramienta de diagnóstico**: El script nalizar_rubro_2_1_2_02_01_005.py
   puede convertirse en una herramienta de diagnóstico general:
   `ash
   python diagnosticar_saldo_rubro.py <codigo_rubro> <vigencia>
   `

## CONCLUSIÓN

**El problema NO era un error de cálculo en la base de datos**, sino un error
de mapeo en la interfaz de usuario. Los datos siempre fueron correctos (.288.092),
pero se mostraba el campo equivocado (.020.940 - saldo disponible).

La corrección es simple pero crítica: mostrar presupuesto_actual en lugar de
saldo_disponible en la columna "SALDO ACTUAL" de la tabla de traslados.

**Estado**: ✅ **RESUELTO**

---
Analista: GitHub Copilot (Claude Sonnet 4.5)
Fecha: 20 de diciembre de 2025
