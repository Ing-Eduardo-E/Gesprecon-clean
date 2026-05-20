# Resumen de Implementación: Nómina Colombiana 2025

Este documento detalla los cambios realizados para implementar el módulo de nómina ajustado a la normativa 2025 y la optimización de la estructura de datos para evitar redundancias.

## 1. Objetivos Cumplidos
- **Unificación de Datos**: Se eliminó la tabla duplicada `Empleado`. Ahora el módulo de nómina utiliza directamente el modelo `Beneficiario` (tipo `EMPLEADO`), centralizando toda la información personal y financiera.
- **Parámetros Legales 2025**: Actualización de fórmulas y valores base (SMMLV, Auxilio de Transporte, UVT) para el año fiscal 2025.
- **Catálogos Dinámicos**: Implementación de un sistema de catálogos para EPS, Fondos de Pensión, ARL, Cajas de Compensación y Bancos.

## 2. Cambios en el Backend (Django)

### Modelos (`apps/nomina` y `apps/comun`)
- **`CatalogoEntidad` (Nuevo)**: Ubicado en `apps.comun`. Centraliza las entidades de seguridad social y financiera.
- **`ContratoEmpleado` (Actualizado)**:
    - Vinculación directa a `Beneficiario`.
    - Nuevos campos: Clase de riesgo ARL, jornada laboral, centro de costos, categorías, nivel salarial.
    - Campos de liquidación preliminar: Auxilio de transporte y bonificaciones fijas.
- **`LiquidacionEmpleado`**: Ajustado para registrar históricos basados en la nueva estructura de beneficiarios.

### Lógica de Negocio (`domain/services`)
- **`CalculadoraNominaService`**: Implementación de fórmulas 2025 para:
    - Seguridad Social (Salud, Pensión, FSP).
    - Retención en la Fuente (Procedimiento 1 ajustado a nuevas UVT).
    - Provisiones de prestaciones sociales.
- **`LiquidarNominaUseCase`**: Proceso masivo que recorre contratos activos y genera liquidaciones automáticas.

### API y Serialización
- **`EmpleadoSerializer`**: Serializa beneficiarios filtrados por tipo empleado, incluyendo su contrato activo de forma anidada.
- **Endpoints de Catálogos**: Creado `/api/comun/catalogos-entidades/` para alimentar los selectores del frontend.

## 3. Cambios en el Frontend (React)

### Componentes de UI
- **`EmpleadoForm.tsx` (Refactorizado)**:
    - Ahora es totalmente dinámico. No tiene opciones hardcodeadas.
    - Consume el hook `useCatalogosNomina`.
    - Muestra automáticamente las EPS, Fondos y Bancos configurados en el backend.
    - Validación de salario mínimo 2025 ($1.423.500).

### Hooks y Servicios
- **`useCatalogosNomina.ts` (Nuevo)**: Hook dedicado a la carga y organización de entidades de seguridad social.
- **`empleadoService.ts`**: Actualizado para manejar la nueva estructura de datos anidada (Contrato + Beneficiario).

## 4. Base de Datos y Sembrado (Seeding)
Se han aplicado las migraciones en la rama `develop` y se ejecutó el script `seed_nomina.py`.
- **Valores Cargados**:
    - SMMLV 2025: $1.423.500
    - Auxilio Transporte: $200.000
    - UVT 2025: $49.799
    - Entidades: Sura, Sanitas, Nueva EPS, Porvenir, Colpensiones, Bancolombia, Davivienda, etc.

## 5. Cómo Probar la Implementación
1. Acceder al módulo de **Nómina > Empleados**.
2. Crear un nuevo empleado o editar uno existente.
3. Verificar que los selectores de **EPS, Fondo de Pensión, ARL y Banco** contengan los datos precargados.
4. Definir un salario y verificar que la validación de SMMLV ($1.423.500) se active si el valor es menor.
5. Guardar y verificar que la información se persiste correctamente tanto en el perfil del beneficiario como en su contrato.

---
**Fecha de Reporte**: 21 de Diciembre de 2025
**Rama**: `develop`
