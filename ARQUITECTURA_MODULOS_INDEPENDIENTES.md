# 🏗️ Arquitectura de Módulos Independientes - GESPRECON

## 📋 Resumen

Cada módulo en GESPRECON tiene su propio dashboard independiente con layout personalizado. Solo el **encabezado (header)** es compartido entre todos los módulos para mantener consistencia en la información de empresa y usuario.

## 🎯 Principios de Diseño

### ✅ Componentes Compartidos
- **SharedHeader**: Encabezado único que muestra:
  - Datos de la empresa autenticada
  - Información del usuario (nombre, avatar, iniciales)
  - Selector de vigencia
  - Notificaciones
  - Menú de usuario (perfil, configuración, cerrar sesión)
  - Botón para volver al selector de módulos

- **Componentes de Dashboard** (MetricCard, MetricsGrid, ChartCard, ActivityList):
  - Componentes reutilizables de UI para construir dashboards
  - Los estilos y diseños se replican en todos los módulos
  - Ubicados en `frontend/src/shared/components/dashboard/`

### ❌ Componentes Independientes por Módulo
- **Sidebar**: Cada módulo tiene su propio sidebar con opciones únicas
- **Dashboard Page**: Cada módulo tiene su página de dashboard personalizada
- **Layout**: Cada módulo tiene su propio layout que compone Header + Sidebar + Contenido

## 📁 Estructura de Archivos

```
frontend/src/
├── shared/
│   └── components/
│       ├── layout/
│       │   └── SharedHeader.tsx          # ✅ Encabezado compartido
│       └── dashboard/
│           ├── MetricCard.tsx            # ✅ Componente reutilizable
│           ├── MetricsGrid.tsx           # ✅ Componente reutilizable
│           ├── ChartCard.tsx             # ✅ Componente reutilizable
│           ├── ActivityList.tsx          # ✅ Componente reutilizable
│           └── index.ts                  # Barrel export
│
└── modules/
    ├── presupuestal/
    │   ├── components/
    │   │   └── layout/
    │   │       ├── PresupuestalLayout.tsx    # ❌ Layout único del módulo
    │   │       └── PresupuestalSidebar.tsx   # ❌ Sidebar único del módulo
    │   └── pages/
    │       └── PresupuestalDashboardPage.tsx # ❌ Dashboard único del módulo
    │
    ├── nomina/
    │   ├── components/
    │   │   └── layout/
    │   │       ├── NominaLayout.tsx          # ❌ Layout único del módulo
    │   │       └── NominaSidebar.tsx         # ❌ Sidebar único del módulo
    │   └── pages/
    │       └── NominaDashboardPage.tsx       # ❌ Dashboard único del módulo
    │
    └── [otros módulos siguiendo la misma estructura]
```

## 🔧 Implementación de un Nuevo Módulo

### 1. Crear el Layout del Módulo

```typescript
// frontend/src/modules/[modulo]/components/layout/[Modulo]Layout.tsx

import React, { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { [ModuloIcon] } from 'lucide-react'
import { SharedHeader } from '@/shared/components/layout/SharedHeader'
import { [Modulo]Sidebar } from './[Modulo]Sidebar'
import { getModuleColors } from '@/lib/module-colors'

export const [Modulo]Layout: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const moduleColors = getModuleColors('[modulo]') // 'presupuestal', 'nomina', etc.

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      {/* Header Compartido */}
      <SharedHeader 
        onMenuToggle={() => setSidebarOpen(!sidebarOpen)}
        moduleName="[Nombre del Módulo]"
        moduleIcon={[ModuloIcon]}
        moduleGradient={moduleColors.gradient}
      />

      {/* Layout con Sidebar y Contenido */}
      <div className="flex h-[calc(100vh-4rem)]">
        {/* Sidebar Único del Módulo */}
        <[Modulo]Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

        {/* Main Content */}
        <main className="flex-1 overflow-auto bg-white dark:bg-slate-900">
          <div className="container max-w-[1800px] mx-auto p-6">
            {children || <Outlet />}
          </div>
        </main>
      </div>
    </div>
  )
}
```

### 2. Crear el Sidebar del Módulo

Crea un sidebar personalizado con las opciones específicas del módulo:

```typescript
// frontend/src/modules/[modulo]/components/layout/[Modulo]Sidebar.tsx

import React from 'react'
import { NavLink } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { 
  Icon1, 
  Icon2, 
  Icon3,
  // ... iconos específicos del módulo
} from 'lucide-react'

interface [Modulo]SidebarProps {
  isOpen: boolean
  onClose: () => void
}

export const [Modulo]Sidebar: React.FC<[Modulo]SidebarProps> = ({ isOpen, onClose }) => {
  const menuItems = [
    {
      label: 'Dashboard',
      icon: Icon1,
      path: '/dashboard/[modulo]'
    },
    {
      label: 'Opción 2',
      icon: Icon2,
      path: '/dashboard/[modulo]/opcion2'
    },
    // ... más opciones del módulo
  ]

  return (
    <aside className={/* estilos del sidebar */}>
      {/* Renderizar menuItems */}
    </aside>
  )
}
```

### 3. Crear el Dashboard Page

```typescript
// frontend/src/modules/[modulo]/pages/[Modulo]DashboardPage.tsx

import { MetricCard } from '@/shared/components/dashboard/MetricCard'
import { MetricsGrid } from '@/shared/components/dashboard/MetricsGrid'
import { ChartCard } from '@/shared/components/dashboard/ChartCard'
import { ActivityList } from '@/shared/components/dashboard/ActivityList'
import { getModuleColors, getMetricColors } from '@/lib/module-colors'

export const [Modulo]DashboardPage = () => {
  const moduleColors = getModuleColors('[modulo]')
  const metricColors = getMetricColors()

  return (
    <div className="space-y-6">
      <h1>Dashboard de [Módulo]</h1>
      
      <MetricsGrid columns={4}>
        <MetricCard
          title="Métrica 1"
          value="$1,234,567"
          icon={Icon}
          color={metricColors.primary.gradient}
          bgColor={metricColors.primary.cardBg}
        />
        {/* Más métricas */}
      </MetricsGrid>

      <ChartCard title="Gráfico">
        {/* Contenido del gráfico */}
      </ChartCard>

      <ActivityList
        title="Actividades Recientes"
        activities={[/* ... */]}
      />
    </div>
  )
}
```

### 4. Configurar las Rutas

```typescript
// frontend/src/App.tsx

<Route path="/dashboard/[modulo]" element={<[Modulo]Layout />}>
  <Route index element={<[Modulo]DashboardPage />} />
  <Route path="opcion1" element={<Opcion1Page />} />
  {/* ... más rutas del módulo */}
</Route>
```

## 🎨 Sistema de Colores

El sistema de colores está centralizado en `frontend/src/lib/module-colors.ts`:

```typescript
// Obtener colores del módulo
const moduleColors = getModuleColors('presupuestal')
// moduleColors.gradient -> 'from-blue-500 to-indigo-600'
// moduleColors.cardBg -> 'bg-blue-50 dark:bg-blue-900/10'
// moduleColors.text -> 'text-blue-700 dark:text-blue-300'

// Obtener colores para métricas
const metricColors = getMetricColors()
// metricColors.primary, success, warning, danger, info

// Obtener colores para workflow
const workflowColors = getWorkflowColors('cdp')
// workflowColors.gradient, cardBg, text, badge
```

## ✅ Ventajas de esta Arquitectura

1. **Independencia**: Cada módulo es autónomo y puede evolucionar sin afectar otros
2. **Consistencia**: El header compartido mantiene la experiencia de usuario uniforme
3. **Reutilización**: Los componentes de dashboard se pueden usar en todos los módulos
4. **Escalabilidad**: Fácil agregar nuevos módulos siguiendo el mismo patrón
5. **Mantenibilidad**: Cambios en un módulo no rompen otros módulos
6. **Flexibilidad**: Cada módulo puede tener su propio sidebar personalizado

## 📝 Notas Importantes

- ❌ **NO existe** un módulo `frontend/src/modules/dashboard/` compartido
- ✅ Solo existe `frontend/src/shared/components/` para componentes reutilizables
- ✅ Cada módulo tiene su carpeta completa: `components/layout/`, `pages/`, etc.
- ✅ Los estilos y diseños se replican pero cada módulo es independiente

## 🔄 Migración de Módulos Existentes

Para migrar un módulo existente a esta arquitectura:

1. Crear `[Modulo]Layout.tsx` usando `SharedHeader`
2. Crear `[Modulo]Sidebar.tsx` con las opciones del módulo
3. Actualizar imports de dashboard a usar `@/shared/components/dashboard/`
4. Eliminar dependencias del antiguo `modules/dashboard/`
5. Actualizar rutas en `App.tsx`

---

**Fecha de Implementación**: 1 de Febrero de 2026  
**Versión**: 1.0  
**Módulos Implementados**: Presupuestal (✅)
