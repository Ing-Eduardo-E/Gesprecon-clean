# Plan Maestro: Flujo Presupuestal Global de Nómina

Este documento fue generado por el subagente experto en presupuestos y arquitectura de software para guiar paso a paso la transición en **Gesprecon** del modelo de "CDP por empleado mensual" al modelo estándar y óptimo de "RP Global de Nómina + OPs Mensuales".

## 🎯 Objetivo General
Modificar la lógica del módulo de nómina para que:
1. No genere automáticamente un CDP y un RP individual cada vez que se aprueba un periodo de nómina mensual.
2. Permita al usuario (al aprobar la nómina) asociar un **Registro Presupuestal (RP) Global** que haya sido creado previamente en el año (Vigencia) y que cuente con saldo presupuestal suficiente.
3. El sistema genere automáticamente una sola **Obligación Presupuestal (OP)** mensual o por periodo, que descuente del saldo de ese RP Global.
4. Generar **Pagos Presupuestales (PPs) y Comprobantes de Egreso** individuales por cada empleado y tercero de seguridad social con base en esa OP mensual.

---

## 🗺️ Mapa de Ejecución Paso a Paso

### Fase 1: Limpieza y Adaptación de la API de Nómina (Backend)
- **Tarea 1.1:** Eliminar la lógica actual en el endpoint/servicio de `aprobar_periodo()` de nómina que genera los documentos CDP y RP forzosamente en estado Borrador.
- **Tarea 1.2:** Modificar el API para que reciba en su Request o DTO un nuevo parámetro: `rp_id` (El ID del Registro Presupuestal Global contra el cual se va a obligar la nómina).
- **Tarea 1.3:** Agregar validaciones críticas en el Backend:
  - Verificar que el `rp_id` exista, corresponda a la `VigenciaActiva` y su estado sea `EXPEDIDO`.
  - Asegurar que el TIPO del RP (`tipo_contrato` o clasificación) contemple 'NÓMINA' o similar.
  - Comprobar que el `saldo_disponible` de ese RP alcance para el `total_liquidado` del Periodo de Nómina completo.

### Fase 2: Lógica de Obligación Presupuestal (OP) y Pagos en Backend
- **Tarea 2.1 - Generación de OP:** 
  Una vez aprobado el periodo de nómina, la señal debe detonar el modelo `op_model.py` (o su servicio de creación) para registrar UNA (1) **Obligación Presupuestal** automática:
  - **Estado:** `ELABORADA` (Y luego evaluar si pasa directo a CAUSADA o requiere otro clic desde Tesorería).
  - **Valor:** El Subtotal Total liquidado.
  - **Concepto:** `Pago Periodo de Nómina (Mes / Año)`.
- **Tarea 2.2 - Relación de Pagos:** Diseñar cómo asociar o crear pre-Liquidaciones de Comprobantes de Egreso (PP). Cada Registro de Nomina (cada empleado) y deducción (PILA) debe generar un pago unitario listado bajo esa. 

### Fase 3: Ajustes Frontend - Interfaz de Aprobación de Nómina
- **Tarea 3.1 - Configuración Interfaz:** 
  Cuando el usuario haga clic en `[Aprobar Nómina]` en el frontend (`FechaExpedicionModal` u otro componente), debemos mostrarle un nuevo campo Dropdown/Selector: **"Seleccionar RP de Nómina Vigente"**.
- **Tarea 3.2 - Integración Select RP:** El Selector deberá consultar por API (`GET /api/presupuestal/rp/?tipo=NOMINA&estado=EXPEDIDO`) los RPs disponibles de la vigencia, listándolos con su `numero_rp` y `saldo_disponible`.
- **Tarea 3.3 - Feedback Visual:** No permitir el envío del formulario si el total de la nómina supera el saldo disponible del RP escogido, mostrando un error de presupuesto en pantalla *(Ej: "El saldo del RP es escaso. Se requiere un RP adicional.")*

### Fase 4: Pruebas Unitarias y Funcionales (Sanity Check)
- **Tarea 4.1:** Crear un periodo de prueba mensual (Ej. Febrero).
- **Tarea 4.2:** Verificar que al aprobar la nómina, NO hay un CDP nuevo, SINO que se vinculó exitosamente un OP al RP global.
- **Tarea 4.3:** En el Dashboard de `Registro Presupuestal` (RP), ver que el `saldo_disponible` de ese RP global efectivamente se redujo.
- **Tarea 4.4:** Visualizar los Comprobantes de Egreso individuales listos para firma en contabilidad / tesorería.

---
## 📦 Herramientas y Skills requeridos
Para asegurar precisión, el Asistente se apoya de:
- **`sequentialthinking`**: Para diseñar y destripar el flujo contable-bancario al deducir deducciones de PILA vs Neto de empleado.
- Búsqueda en Código (`view_file`, `grep_search`): Localizar donde reside actualmente la lógica del modelo `PeriodoNomina` (Django CBB / Serializers) y los Eventos de Presupuesto.
- Control de Versiones: Al cerrar cada Fase, crear un commit explicativo aislando los cambios front/back.
