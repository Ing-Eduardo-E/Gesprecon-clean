# Corrección de Bug: Fecha de Expedición en Importación de CDPs

## Problema Identificado

### Descripción
Al importar Certificados de Disponibilidad Presupuestal (CDPs) desde un archivo Excel/CSV, el campo **Fecha de Expedición** no estaba capturando el valor del archivo de origen, sino que registraba la fecha de importación o certificación del documento.

### Impacto
- **Integridad de datos**: Las fechas de expedición históricas se perdían durante la importación
- **Trazabilidad**: Imposibilidad de mantener el registro histórico correcto de los CDPs
- **Auditoría**: Dificultad para auditorías que requieren fechas precisas de expedición

## Análisis Técnico

### Flujo del Problema
1. Usuario importa archivo Excel/CSV con CDPs que contienen fechas de expedición
2. El código de importación **lee correctamente** la fecha del archivo
3. El CDP se crea con la fecha correcta en estado ELABORADO
4. Al certificar el CDP (cambiar a estado CERTIFICADO), el método certificar() **SOBRESCRIBE** la fecha con la fecha actual

### Ubicación del Bug
**Archivo**: backend/apps/presupuestal/infrastructure/models/cdp/cdp_model.py
**Método**: certificar()
**Línea original**: 358

## Solución Implementada

Se modificó el método certificar() para preservar la fecha de expedición existente:

- Solo asigna fecha_expedicion si NO tiene una asignada previamente
- Esto preserva las fechas de expedición provenientes de importaciones
- Mantiene comportamiento automático para CDPs creados manualmente

## Archivos Modificados

1. **backend/apps/presupuestal/infrastructure/models/cdp/cdp_model.py**
   - Método: certificar()
   - Cambio: Verificación condicional antes de asignar fecha_expedicion

## Estado

✅ IMPLEMENTADO
Fecha de corrección: 18/12/2025
Prioridad: CRÍTICA - Integridad de Datos Financieros
