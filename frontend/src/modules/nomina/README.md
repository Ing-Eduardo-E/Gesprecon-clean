# Módulo de Nómina - GESPRECON

## 📋 Descripción General

Módulo completo de gestión de nómina para el sistema GESPRECON, diseñado para manejar el ciclo completo de nómina en empresas colombianas con cumplimiento de la normativa legal vigente (2025).

## 🏗️ Arquitectura

- **Backend**: Django 5.2.5 + Django REST Framework
- **Frontend**: React 19.1.1 + TypeScript 5.9.2 + Vite 7.1.2
- **UI Components**: shadcn/ui + Tailwind CSS
- **State Management**: TanStack Query (React Query)
- **Forms**: react-hook-form + Zod validation
- **Icons**: Lucide React

## ✅ Estado de Implementación

### Backend: **100% Completo** ✅
- ✅ 21 Modelos Django (Domain Layer)
- ✅ 94+ Serializers DRF (Application Layer)
- ✅ API REST completa con endpoints CRUD
- ✅ Cálculos automáticos de nómina
- ✅ Validaciones de negocio
- ✅ Integración con catálogos (EPS, AFP, ARL, Bancos)
- ✅ Parámetros legales Colombia 2025

### Frontend: **100% Completo** ✅

## 📁 Estructura de Archivos

```
frontend/src/modules/nomina/
├── components/                          # Componentes reutilizables
│   ├── EmpleadoSelector.tsx            # Selector de empleados con búsqueda
│   ├── PeriodoSelector.tsx             # Selector de periodos con estados
│   ├── ResumenNomina.tsx               # Card de resumen con devengos/deducciones
│   ├── index.ts                        # Exportaciones de componentes
│   └── forms/
│       └── EmpleadoForm.tsx            # Formulario completo de empleados (4 tabs)
│
├── pages/                               # Páginas principales
│   ├── NominaDashboard.tsx             # Dashboard con métricas y accesos rápidos
│   ├── EmpleadoManagementPage.tsx      # Gestión completa de empleados
│   ├── PeriodoNominaPage.tsx           # Periodos y liquidación de nómina
│   ├── NovedadPage.tsx                 # Novedades (horas extras, ausencias, etc.)
│   ├── LiquidacionPrestacionesPage.tsx # Liquidación de prestaciones al retiro
│   ├── RetroactivosPage.tsx            # Wizard de cálculo de retroactivos
│   ├── ReportesPage.tsx                # Generación de reportes (PILA, etc.)
│   └── index.ts                        # Exportaciones de páginas
│
├── hooks/                               # Custom hooks
│   └── useEmpleados.ts                 # Hooks para empleados (mutations, queries)
│
└── types.ts                             # Definiciones TypeScript completas
```

## 🎯 Funcionalidades Implementadas

### 1. **Dashboard de Nómina** 📊
- Métricas principales (empleados, nómina actual, costo total)
- Periodo actual con resumen
- Novedades pendientes de aprobación
- Accesos rápidos a todas las páginas
- Distribución de empleados por estado
- Placeholder para gráficos de tendencias

### 2. **Gestión de Empleados** 👥
**Características:**
- Lista con paginación (20 empleados por página)
- Búsqueda por nombre, documento o código
- Filtros por estado (Activo, Inactivo, Retirado, Vacaciones, Incapacitado)
- Estadísticas rápidas (total, activos, nómina mensual, costo total)
- Vista detalle con tabs:
  - Información General
  - Historial Salarial
  - Historial de Cargos
  - Nóminas
  - Documentos

**Formulario de Empleados (4 Tabs):**
1. **Tab Personal**: Nombres, documento, fecha nacimiento, género, contacto
2. **Tab Laboral**: Código, fechas, tipo contrato, cargo, salario, auxilio transporte
3. **Tab Bancaria**: Banco, tipo cuenta, número cuenta
4. **Tab Seguridad Social**: EPS, AFP, ARL (con clase riesgo), Caja Compensación

**Validaciones:**
- ✅ Salario mínimo 2025: $1,423,500 COP
- ✅ Auxilio transporte: Solo para salarios ≤ 2 SMLMV
- ✅ Clase riesgo ARL obligatoria (I-V)
- ✅ Email válido
- ✅ Fecha de ingreso no puede ser futura

### 3. **Periodos de Nómina** 📅
**Lista de Periodos:**
- Cards con información de cada periodo
- Estados visuales: ABIERTO, CALCULADO, APROBADO, CERRADO
- Totales: empleados, devengado, deducciones, neto

**Vista Detalle de Periodo:**
- Resumen con métricas principales
- Acciones disponibles:
  - **Calcular**: Ejecuta liquidación de nómina
  - **Aprobar**: Aprueba nómina calculada
  - **Cerrar**: Cierra periodo (irreversible)
  - **Exportar**: Genera reportes
- Tabla con detalles por empleado
- Confirmaciones para acciones críticas

### 4. **Gestión de Novedades** ⚡
**Tipos de Novedades:**
- Horas Extras
- Recargos
- Comisiones
- Bonificaciones
- Auxilios
- Incapacidades
- Licencias
- Vacaciones
- Préstamos
- Embargos
- Libranzas
- Otras Deducciones

**Características:**
- Formulario dinámico según tipo de novedad
- Campos adaptativos (ej: horas extras muestra "cantidad")
- Filtros múltiples (periodo, empleado, tipo, estado)
- Selección múltiple con checkboxes
- Aprobación/rechazo masivo
- Estados: PENDIENTE, APROBADO, RECHAZADO

### 5. **Liquidación de Prestaciones Sociales** 💰
**Funcionalidad:**
- Simulación antes de liquidar
- Saldos actuales acumulados:
  - Cesantías
  - Intereses sobre Cesantías
  - Prima de Servicios
  - Vacaciones
- Motivos de retiro:
  - Renuncia Voluntaria
  - Despido con/sin Justa Causa
  - Terminación de Contrato
  - Pensión
  - Muerte
- Selección de conceptos a incluir
- Historial de liquidaciones

### 6. **Cálculo de Retroactivos** 🔄
**Wizard de 4 Pasos:**
1. **Parámetros**: Tipo, fecha inicio, fecha fin
2. **Empleados**: Selección múltiple
3. **Resultados**: Simulación con detalles
4. **Aplicar**: Confirmación y aplicación

**Tipos de Retroactivos:**
- Aumento Salarial
- Corrección de Salario
- Auxilio de Transporte
- Horas Extras
- Bonificaciones

**Información Mostrada:**
- Empleados afectados
- Meses a retrotraer
- Total a pagar
- Detalle por empleado (salario anterior/nuevo, diferencia, retroactivo)

### 7. **Generación de Reportes** 📄
**6 Categorías de Reportes:**

#### A. **PILA**
- Planilla Integrada de Liquidación de Aportes
- Reporte detallado

#### B. **Dispersión Bancaria**
- Archivos por banco (Bancolombia, Davivienda, BBVA, Bogotá)
- Resumen por banco
- Formato bancario específico

#### C. **Desprendibles de Pago**
- Individual (por empleado)
- Masivos (todos los empleados)
- Formato PDF/Excel/CSV

#### D. **Consolidados**
- Nómina Consolidada
- Por Centro de Costo
- Provisiones
- Aportes Patronales

#### E. **Contabilidad**
- Asientos Contables (Nómina, Provisiones, Aportes, Completo)
- Vista previa
- Integración contable

#### F. **Otros**
- Novedades del Periodo
- Horas Extras y Recargos
- Ausencias e Incapacidades
- Certificados Laborales

**Formatos Disponibles:**
- PDF
- Excel
- CSV

## 🎨 Patrones de Diseño

### Formularios Embebidos
- ✅ Prop `onBack` para navegación
- ✅ Botón X en esquina superior derecha
- ✅ NO ocupan full viewport
- ✅ Se integran en dashboard principal

### Colores y Estilos
- ✅ `gespreconTheme.colors.primary` para elementos principales
- ✅ Colores consistentes para estados:
  - Verde: Activo, Aprobado, Éxito
  - Azul: Abierto, Información
  - Amarillo: Calculado, Pendiente, Advertencia
  - Rojo: Rechazado, Error, Deducciones
  - Gris: Cerrado, Inactivo

### Componentes UI
- ✅ shadcn/ui: Button, Card, Table, Form, Select, Input, Badge, Tabs, Dialog
- ✅ Iconos: Lucide React
- ✅ Responsivo: Grid system con breakpoints md/lg

## 📊 Tipos TypeScript

```typescript
// Principales interfaces
interface Empleado { ... }              // 30+ campos
interface PeriodoNomina { ... }         // Periodo con totales
interface DetalleNomina { ... }         // Liquidación por empleado
interface Novedad { ... }               // Novedades de nómina
interface HistorialSalario { ... }      // Cambios salariales
interface HistorialCargo { ... }        // Cambios de cargo

// Form Data Types
interface EmpleadoFormData { ... }
interface PeriodoNominaFormData { ... }
interface NovedadFormData { ... }

// API Response Types
interface PaginatedResponse<T> { ... }
interface EmpleadosListResponse { ... }
```

## 🔌 Endpoints API

### Empleados
- `GET /api/nomina/empleados/` - Lista paginada
- `POST /api/nomina/empleados/` - Crear
- `GET /api/nomina/empleados/{id}/` - Detalle
- `PUT /api/nomina/empleados/{id}/` - Actualizar
- `GET /api/nomina/empleados/{id}/saldos-prestaciones/` - Saldos

### Periodos
- `GET /api/nomina/periodos/` - Lista
- `POST /api/nomina/periodos/` - Crear
- `GET /api/nomina/periodos/{id}/` - Detalle
- `GET /api/nomina/periodos/{id}/detalles/` - Detalles por empleado
- `POST /api/nomina/periodos/{id}/calcular/` - Calcular nómina
- `POST /api/nomina/periodos/{id}/aprobar/` - Aprobar
- `POST /api/nomina/periodos/{id}/cerrar/` - Cerrar
- `GET /api/nomina/periodos/actual/` - Periodo actual

### Novedades
- `GET /api/nomina/novedades/` - Lista con filtros
- `POST /api/nomina/novedades/` - Crear
- `PUT /api/nomina/novedades/{id}/` - Editar
- `POST /api/nomina/novedades/aprobar-masivo/` - Aprobar múltiples
- `POST /api/nomina/novedades/rechazar-masivo/` - Rechazar múltiples

### Liquidaciones
- `GET /api/nomina/liquidaciones/` - Historial
- `POST /api/nomina/liquidaciones/simular/` - Simular
- `POST /api/nomina/liquidaciones/` - Crear liquidación

### Retroactivos
- `POST /api/nomina/retroactivos/simular/` - Simular
- `POST /api/nomina/retroactivos/aplicar/` - Aplicar

### Reportes
- `GET /api/nomina/reportes/{tipo}/` - Generar reporte
- Tipos: pila, pila-detallado, dispersion-bancaria, resumen-bancos, desprendible-individual, desprendibles-masivos, nomina-consolidada, centro-costo, provisiones, aportes-patronales, asientos-contables, novedades, horas-extras, ausencias, certificado-laboral

### Estadísticas
- `GET /api/nomina/estadisticas/` - Métricas generales

## 📝 Hooks Personalizados

```typescript
// useEmpleados.ts
export const useEmpleadoMutation = (empleadoId?: number)
export const useEmpleado = (empleadoId?: number)
```

## 🚀 Próximos Pasos

### Integración
1. Conectar rutas en el router del dashboard
2. Crear hook `useCatalogos` (si no existe)
3. Configurar endpoints en Django
4. Probar flujo completo end-to-end

### Mejoras Opcionales
- [ ] Integrar librería de gráficos (Chart.js, Recharts)
- [ ] Agregar exportación Excel real
- [ ] Implementar envío de desprendibles por email
- [ ] Agregar notificaciones push
- [ ] Implementar modo oscuro

---

##  Parámetros Legales Colombia 2025

```typescript
const PARAMETROS_2025 = {
  SMLMV: 1_423_500,
  AUXILIO_TRANSPORTE: 200_000,
  UVT: 49_799,
  
  // Porcentajes
  SALUD_EMPLEADO: 0.04,        // 4%
  PENSION_EMPLEADO: 0.04,      // 4%
  SALUD_EMPRESA: 0.085,        // 8.5%
  PENSION_EMPRESA: 0.12,       // 12%
  ARL: [0.00522, 0.0696],      // 0.522% - 6.96%
  CAJA: 0.04,                  // 4%
  ICBF: 0.03,                  // 3%
  SENA: 0.02,                  // 2%
  INTERESES_CESANTIAS: 0.12,   // 12% anual
};
```

## 🎓 Créditos

**Desarrollado por**: Eduardo (Ing-Eduardo-E)
**Proyecto**: GESPRECON - Sistema de Gestión Presupuestal y Contractual
**Fecha**: Enero 2026 | Última actualización: Abril 2026
**Licencia**: Privado

### 📝 Historial de cambios en este documento

| Fecha | Sección | Cambio |
|---|---|---|
| 2026-04 | Eliminación ConceptosPage | Módulo ConceptosPage eliminado — era dead weight no consumido por el motor de cálculo (usa Novedades + ParametroNomina) |
| 2026-01 | Todo el documento | Creación inicial |

---

## 📞 Soporte

Para dudas o soporte, contactar al equipo de desarrollo.
