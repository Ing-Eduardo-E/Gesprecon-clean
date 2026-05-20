# Integración del Módulo OP (Obligaciones Presupuestales) - Frontend

## 📋 Componentes Completados

### ✅ Formularios Embebidos (100%)
Todos los formularios siguen el patrón GESPRECON:
- Embebidos en Dashboard (sin rutas nuevas)
- Prop `onBack` obligatoria para navegación
- Botón cerrar (X) en el header
- Validación con react-hook-form + Zod
- Máximo 400 líneas por archivo

1. **CrearOPForm.tsx** (379 líneas)
   - Crear nueva Obligación Presupuestal
   - Selección de RP con información heredada
   - Documento soporte obligatorio
   - Validación de beneficiario automática

2. **EditarOPForm.tsx** (383 líneas)
   - Editar OP en estado ELABORADA
   - Validación de estado antes de editar
   - Campos editables: documento, objeto, valor, observaciones

3. **CausarOPForm.tsx** (199 líneas)
   - Transición: ELABORADA → CAUSADA
   - Fecha de causación obligatoria
   - Advertencia sobre irreversibilidad

4. **AnularOPForm.tsx** (256 líneas)
   - Anular OP con motivo obligatorio (min 10 caracteres)
   - Doble confirmación requerida
   - Advertencia crítica sobre irreversibilidad

### ✅ Componentes de Visualización (100%)

1. **DetalleOP.tsx** (341 líneas)
   - Vista completa de toda la información de una OP
   - RP origen y beneficiario
   - Documento soporte
   - Fechas y responsables
   - Motivo de anulación (si aplica)
   - Información de auditoría

2. **TablaOPs.tsx** (Ya existente)
   - Tabla paginada con filtros
   - Acciones por estado
   - Badges de estado
   - Búsqueda y ordenamiento

3. **OPModuleWrapper.tsx** (218 líneas)
   - Ejemplo completo de integración
   - Gestión de vistas sin rutas
   - Patrón de navegación GESPRECON

### ✅ Hooks (100%)
1. **useCrearOP.ts** ✅ (Ya existía)
2. **useCausarOP.ts** ✅ (Ya existía)
3. **useAnularOP.ts** ✅ (Ya existía)
4. **useEditarOP.ts** ✅ (Creado - 53 líneas)
5. **useOPs.ts** ✅ (Ya existía)
6. **useRPDisponibles.ts** ✅ (Ya existía)

### ✅ Tipos y DTOs (100%)
Archivo `types/op.types.ts` actualizado con:
- `CrearOPDTO`
- `EditarOPDTO`
- `CausarOPDTO`
- `AnularOPDTO`
- `ObligacionPresupuestal`
- `FiltrosOP`
- `OPListResponse`
- `OPResponse`
- `ResumenOP`

---

## 🚀 Integración en Dashboard

### Opción 1: Usando OPModuleWrapper (Recomendado)

El componente `OPModuleWrapper.tsx` encapsula toda la lógica de navegación entre formularios.

```tsx
// En DashboardLayout.tsx
import { OPModuleWrapper } from '@/modules/presupuestal/obligaciones/components/OPModuleWrapper'

// En tu switch de vistas:
case 'obligaciones':
  return <OPModuleWrapper />
```

### Opción 2: Integración Directa

Para mayor control, puedes integrar los formularios directamente:

```tsx
// En DashboardLayout.tsx
import { 
  CrearOPForm, 
  EditarOPForm, 
  CausarOPForm, 
  AnularOPForm,
  DetalleOP,
  TablaOPs 
} from '@/modules/presupuestal/obligaciones/components'

const [vistaOP, setVistaOP] = useState<string>('lista')
const [opSeleccionada, setOpSeleccionada] = useState<ObligacionPresupuestal | null>(null)

const handleVolver = () => {
  setVistaOP('lista')
  setOpSeleccionada(null)
}

// En tu switch principal:
switch (currentView) {
  case 'op-lista':
    return (
      <TablaOPs
        ops={ops}
        onVerDetalle={(op) => {
          setOpSeleccionada(op)
          setCurrentView('op-detalle')
        }}
        onCausar={(op) => {
          setOpSeleccionada(op)
          setCurrentView('op-causar')
        }}
        // ... más handlers
      />
    )
  
  case 'op-crear':
    return <CrearOPForm onBack={handleVolver} onSuccess={handleVolver} />
  
  case 'op-editar':
    return opSeleccionada && (
      <EditarOPForm 
        op={opSeleccionada} 
        onBack={handleVolver} 
        onSuccess={handleVolver} 
      />
    )
  
  case 'op-causar':
    return opSeleccionada && (
      <CausarOPForm 
        op={opSeleccionada} 
        onBack={handleVolver} 
        onSuccess={handleVolver} 
      />
    )
  
  case 'op-anular':
    return opSeleccionada && (
      <AnularOPForm 
        op={opSeleccionada} 
        onBack={handleVolver} 
        onSuccess={handleVolver} 
      />
    )
  
  case 'op-detalle':
    return opSeleccionada && (
      <DetalleOP 
        op={opSeleccionada} 
        onBack={handleVolver} 
      />
    )
}
```

### Agregar al Sidebar

```tsx
// En DashboardSidebar.tsx o similar
{
  id: 'obligaciones',
  label: 'Obligaciones Presupuestales',
  icon: 'Receipt',
  path: '/dashboard/obligaciones',
  badge: 'Nuevo',
  onClick: () => setCurrentView('obligaciones'),
  children: [
    {
      id: 'obligaciones-listar',
      label: 'Ver Obligaciones',
      icon: 'FileText',
      onClick: () => setCurrentView('op-lista')
    },
    {
      id: 'obligaciones-crear',
      label: 'Nueva Obligación',
      icon: 'Plus',
      onClick: () => setCurrentView('op-crear')
    }
  ]
}
```

---

## 📊 Flujo de Estados

```
ELABORADA → CAUSADA → PAGADA
    ↓           ↓
  ANULADA   ANULADA
```

### Reglas de Negocio
- Solo OPs en estado **ELABORADA** pueden editarse
- OPs en estado **ELABORADA** o **CAUSADA** pueden anularse
- Solo OPs en estado **ELABORADA** pueden causarse
- La anulación es irreversible
- El valor de la OP no puede exceder el saldo del RP

---

## 🎨 Sistema de Diseño

### Colores por Estado
- **ELABORADA**: `bg-blue-100 text-blue-800` (Azul)
- **CAUSADA**: `bg-green-100 text-green-800` (Verde)
- **PAGADA**: `bg-purple-100 text-purple-800` (Púrpura)
- **ANULADA**: `bg-red-100 text-red-800` (Rojo)

### Iconos
- **CrearOPForm**: `FileText` (Rojo)
- **EditarOPForm**: `Edit` (Ámbar)
- **CausarOPForm**: `Check` (Verde)
- **AnularOPForm**: `Ban` (Rojo)
- **DetalleOP**: `Receipt` (Rojo)

### Clases CSS Estándar
- Cards: `gesprecon-card-transparent border-0`
- Iconos: `w-10 h-10 rounded-full bg-[color]-500/20 flex items-center justify-center`
- Títulos: `gespreconTheme.text.title`
- Descripciones: `gespreconTheme.text.description`

---

## 🔧 Validaciones Implementadas

### CrearOPForm
- RP obligatorio (select de RPs disponibles)
- Documento soporte: tipo, número, fecha, valor, concepto
- Objeto de obligación: min 10 caracteres, max 500
- Valor total > 0
- Beneficiario heredado del RP (solo lectura)

### EditarOPForm
- Solo permite editar si estado = ELABORADA
- Validación de estado antes de mostrar form
- Todos los campos opcionales (edición parcial permitida)

### CausarOPForm
- Fecha de causación obligatoria (no futura)
- Observaciones opcionales (max 1000 caracteres)

### AnularOPForm
- Motivo obligatorio (min 10 caracteres, max 1000)
- Checkbox de confirmación obligatorio
- Advertencia crítica sobre irreversibilidad

---

## 📦 Archivos Creados/Modificados

### Nuevos Archivos (9)
```
components/forms/
├── CrearOPForm.tsx       (379 líneas)
├── EditarOPForm.tsx      (383 líneas)
├── CausarOPForm.tsx      (199 líneas)
├── AnularOPForm.tsx      (256 líneas)
└── index.ts              (exportaciones)

components/
├── DetalleOP.tsx         (341 líneas)
└── OPModuleWrapper.tsx   (218 líneas)

hooks/
└── useEditarOP.ts        (53 líneas)

docs/
└── INTEGRACION_OP.md     (este archivo)
```

### Archivos Modificados (2)
```
types/op.types.ts         (agregados DTOs completos)
components/index.ts       (agregadas exportaciones)
```

---

## ✅ Checklist de Implementación

### Formularios
- [x] CrearOPForm.tsx
- [x] EditarOPForm.tsx
- [x] CausarOPForm.tsx
- [x] AnularOPForm.tsx

### Componentes
- [x] DetalleOP.tsx
- [x] TablaOPs.tsx (ya existía)
- [x] OPModuleWrapper.tsx (ejemplo de integración)

### Hooks
- [x] useCrearOP.ts (ya existía)
- [x] useCausarOP.ts (ya existía)
- [x] useAnularOP.ts (ya existía)
- [x] useEditarOP.ts (nuevo)
- [x] useOPs.ts (ya existía)

### Tipos
- [x] DTOs completos en op.types.ts

### Documentación
- [x] Guía de integración
- [x] Ejemplos de código
- [x] Instrucciones paso a paso

---

## 🧪 Testing Sugerido

### Pruebas Manuales
1. **Crear OP**: Seleccionar RP, llenar documento soporte, verificar beneficiario heredado
2. **Editar OP**: Solo debe permitir si está en ELABORADA
3. **Causar OP**: Verificar transición de estado y fecha obligatoria
4. **Anular OP**: Verificar motivo obligatorio y confirmación
5. **Detalle OP**: Verificar que muestre toda la información

### Casos de Borde
- Intentar editar OP en estado CAUSADA (debe mostrar advertencia)
- Intentar anular OP sin motivo (debe validar)
- Verificar que el valor de OP no exceda saldo del RP
- Verificar navegación con botón cerrar (X)

---

## 📞 Soporte y Referencias

### Documentación Relacionada
- **Backend**: `backend/apps/presupuestal/application/dtos/op_dto.py`
- **API**: `backend/apps/presupuestal/presentation/api/op/`
- **Reglas**: `REGLAS_PROYECTO.md`
- **Plan Backend**: `docs/PLAN_MODULO_OBLIGACIONES_PRESUPUESTALES.md`

### Endpoints Backend
```
GET    /api/presupuestal/obligaciones-presupuestales/
POST   /api/presupuestal/obligaciones-presupuestales/
GET    /api/presupuestal/obligaciones-presupuestales/{id}/
POST   /api/presupuestal/obligaciones-presupuestales/{id}/causar/
POST   /api/presupuestal/obligaciones-presupuestales/{id}/anular/
PATCH  /api/presupuestal/obligaciones-presupuestales/{id}/
DELETE /api/presupuestal/obligaciones-presupuestales/{id}/
```

---

## 🎯 Estado del Módulo

### Completitud
- **Backend**: 100% ✅
- **Frontend - Tipos y Servicios**: 100% ✅
- **Frontend - Hooks**: 100% ✅
- **Frontend - Formularios**: 100% ✅
- **Frontend - Visualización**: 100% ✅
- **Frontend - Integración**: 90% ⏳ (falta configurar en dashboard específico)

### Próximos Pasos
1. Integrar OPModuleWrapper en DashboardLayout
2. Agregar menú en sidebar
3. Configurar rutas de navegación (opcional)
4. Pruebas de integración end-to-end
5. Ajustes de UX según feedback

---

**Última actualización**: 06 Noviembre 2025  
**Estado**: Listo para integración en Dashboard  
**Responsable**: Sistema GESPRECON
