# Gestión de Nómina - Estado del Módulo

Este documento detalla el progreso actual del módulo de Nómina en el sistema Gesprecon, las integraciones realizadas y los pasos pendientes para su completitud.

## 1. Avances Realizados ✅

### A. Integración con el Módulo de Beneficiarios
- **Base de Datos Unificada**: Se eliminó la duplicidad de información personal. El sistema ahora utiliza el módulo de **Beneficiarios** como la fuente de verdad única para los datos de las personas.
- **Selector Inteligente**: Se implementó el `SelectorBeneficiario` en el formulario de vinculación laboral, lo que garantiza que solo se puedan arrastrar datos de personas ya registradas en el sistema.
- **Filtros de Seguridad**: Se configuró una restricción para que solo perfiles aptos para nómina (**Empleados, Funcionarios Públicos y Pensionados**) puedan ser seleccionados.

### B. Refactorización del Formulario de Empleados (`EmpleadoForm.tsx`)
- **Migración Tecnológica**: El formulario fue actualizado de Formik a `react-hook-form` y `zod` para validaciones más robustas y mejor rendimiento.
- **Campos Específicos de Nómina**: Se habilitó la captura de datos que no están en el perfil general de beneficiario:
  - Parámetros contractuales (salario, tipo de contrato, jornada).
  - Afiliaciones a Seguridad Social (EPS, Pensión, ARL, Cesantías, Caja).
  - Datos bancarios exclusivos para el pago de haberes.
- **Interfaz de Usuario (UI)**: Uso completo de componentes `shadcn/ui` y `lucide-react`, alineado con la estética premium del proyecto.

---

## 2. Pendientes por Complementar 🚀

### A. Lógica de Negocio (Frontend)
- [ ] **Factores Salariales**: Implementar una interfaz dinámica para agregar/editar factores adicionales (primas técnicas, bonificaciones extralegales) que actualmente están definidos como un objeto genérico en el esquema.
- [ ] **Validaciones de Fechas**: Añadir lógica para evitar que la `fecha_fin_contrato` sea anterior a la `fecha_inicio_contrato`.
- [ ] **Cálculo Automático**: Implementar la pre-visualización del Salario Neto aproximado basado en el Salario Básico y los descuentos de ley (Salud/Pensión).

### B. Funcionalidades del Módulo
- [ ] **Liquidación de Periodos**: Crear la interfaz para la apertura y cierre de periodos de nómina (mensual/quincenal).
- [ ] **Generación de Volantes de Pago**: Implementar la exportación a PDF de los desprendibles para cada empleado.
- [ ] **Integración Presupuestal (RP/OP)**: Finalizar el flujo donde el cierre de una nómina genere automáticamente las Obligaciones Presupuestales (OP) correspondientes para el pago de tesorería.

### C. Backend
- [ ] **Endpoint de Sincronización**: Asegurar que al actualizar un dato en el módulo de Beneficiarios, este se refleje correctamente en la vista de Nómina sin inconsistencias de ID.
- [ ] **Motor de Cálculos**: Validar las fórmulas de provisiones (Cesantías, Intereses, Prima, Vacaciones) en el servidor.

---

## 3. Notas de Arquitectura
El flujo de trabajo actual es:
1. **Registro**: Se crea la persona en `Módulo Beneficiarios`.
2. **Vinculación**: En el `Módulo Nómina`, se busca a la persona y se le asignan los parámetros laborales.
3. **Liquidación**: El motor de nómina toma los parámetros laborales y genera el pago.

---
*Última actualización: 2025-12-20*
