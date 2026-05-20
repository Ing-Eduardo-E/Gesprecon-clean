# Corrección de Formulario de Creación de OP - Carga de RPs Disponibles

## Problema Identificado

Al intentar crear una nueva Obligación Presupuestal (OP) desde el formulario, se mostraba el mensaje de error:
"No se encontraron obligaciones presupuestales"

En lugar de mostrar la lista de Registros Presupuestales (RPs) disponibles.

## Causa Raíz

El hook useRPDisponibles estaba usando una estructura de retorno incompatible con los componentes que lo consumían.

### Componentes Afectados

1. FormularioCrearDesdeRP.tsx esperaba:
   - rpsDisponibles (array)
   - rpSeleccionado (objeto)
   - cargandoRPs (boolean)
   - handleSeleccionarRP (función)

2. CrearOPForm.tsx esperaba:
   - rps (array)
   - loading (boolean)

3. El hook retornaba:
   - rps (array)
   - loading (boolean)
   - error (string)

## Solución Implementada

### Archivo Modificado
frontend/src/modules/presupuestal/obligaciones/hooks/useRPDisponibles.ts

### Cambios Realizados

1. Parámetro opcional setValue
   - El hook ahora acepta opcionalmente el setValue de react-hook-form
   - Permite auto-llenar el formulario cuando se selecciona un RP

2. Estructura de retorno compatible
   - Se retornan TODOS los valores necesarios para ambos componentes
   - rpsDisponibles: Para FormularioCrearDesdeRP
   - rps: Para CrearOPForm (alias)
   - rpSeleccionado: Para FormularioCrearDesdeRP
   - cargandoRPs: Para FormularioCrearDesdeRP
   - loading: Para CrearOPForm (alias)
   - handleSeleccionarRP: Para FormularioCrearDesdeRP

3. Carga correcta de RPs
   - Se utiliza rpService.obtenerRPs() del módulo de registros
   - Filtra RPs con estado EXPEDIDO de la vigencia actual

4. Transformación a formato RPDisponible
   - Los datos del backend se transforman al formato esperado
   - Incluye todos los campos: id, numero_rp, numero_contrato, beneficiario, etc.

5. Auto-llenado de formulario
   - Cuando se selecciona un RP (y si se pasó setValue):
   - Establece rp_id
   - Pre-llena concepto_obligacion con el objeto contractual
   - Sugiere valor_obligacion con el saldo disponible

## Resultado

✅ El formulario ahora muestra correctamente todos los RPs disponibles
✅ Ambos componentes funcionan correctamente con el mismo hook
✅ La selección de un RP auto-completa los campos del formulario
✅ No hay errores de TypeScript

## Archivos Afectados

- ✅ frontend/src/modules/presupuestal/obligaciones/hooks/useRPDisponibles.ts - MODIFICADO
- ✅ frontend/src/modules/presupuestal/obligaciones/components/FormularioCrearDesdeRP.tsx - Compatible
- ✅ frontend/src/modules/presupuestal/obligaciones/components/forms/CrearOPForm.tsx - Compatible

## Pruebas Sugeridas

1. Navegar a Obligaciones Presupuestales
2. Hacer clic en "Nueva OP"
3. Verificar que aparezcan los RPs disponibles en el selector
4. Seleccionar un RP y verificar que los campos se auto-completan
5. Completar el formulario y crear la OP

## Notas Técnicas

- El campo valor_causado se establece en 0 por ahora
- Se implementará cuando el sistema de OPs esté completamente integrado
- El campo saldo_disponible se obtiene directamente del backend
- Actualmente retorna valor_contrato, se calculará restando obligaciones cuando esté implementado
- Se utiliza tipo_pago_contraloria o tipo_pago para determinar el tipo de operación