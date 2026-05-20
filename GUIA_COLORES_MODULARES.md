# 🎨 Sistema de Colores y Tipografía Modulares - Guía de Uso

## 📍 Ubicación
```
frontend/src/lib/module-colors.ts  (Colores)
frontend/src/index.css             (Variables CSS y tipografía)
```

## 🎯 Propósito

Sistema centralizado de variables de color y tipografía para todos los dashboards de módulos, con soporte completo de temas **claro/oscuro/automático**.

## 🔧 Características

- ✅ **Colores consistentes** en todos los módulos
- ✅ **Tipografía ajustable** con variables CSS globales
- ✅ **Variables CSS de fondo** centralizadas para el módulo presupuestal
- ✅ **Fácil mantenimiento** de paletas de color y tamaños
- ✅ **Soporte automático** de temas claro/oscuro
- ✅ **Type-safe** con TypeScript
- ✅ **Reutilizable** en cualquier dashboard

---

## 🔤 Variables de Tipografía

### Ubicación
`frontend/src/index.css` líneas 105-112

### Variables Disponibles

```css
:root {
  /* Tamaños de fuente ajustables para TODOS los dashboards */
  --font-size-code: 11px;         /* Códigos monoespaciados [STAT:001] */
  --font-size-title: 14px;        /* Títulos de sección */
  --font-size-subtitle: 13px;     /* Subtítulos y labels */
  --font-size-description: 16px;  /* Texto descriptivo */
  --font-size-value-sm: 28px;     /* Valores pequeños */
  --font-size-value-md: 36px;     /* Valores medianos (contadores) */
  --font-size-value-lg: 48px;     /* Valores grandes (KPIs principales) */
}
```

### Clases CSS de Tipografía

#### `.pres-code`
- **Tamaño**: `var(--font-size-code)` (11px por defecto)
- **Fuente**: Monoespaciada
- **Uso**: Códigos como `[STAT:001]`, `[FLOW:CDP]`, timestamps
- **Ejemplo**: `<span className="pres-code">[STAT:001]</span>`

#### `.pres-title`
- **Tamaño**: `var(--font-size-title)` (14px por defecto)
- **Peso**: 700 (bold)
- **Uso**: Títulos de secciones dentro de paneles/tarjetas
- **Ejemplo**: `<span className="pres-title">EJECUCIÓN MENSUAL</span>`

#### `.pres-subtitle`
- **Tamaño**: `var(--font-size-subtitle)` (13px por defecto)
- **Peso**: 700 (bold)
- **Uso**: Subtítulos, labels de campos, nombres de tarjetas
- **Ejemplo**: `<span className="pres-subtitle">PRESUPUESTO APROBADO</span>`

#### `.pres-description`
- **Tamaño**: `var(--font-size-description)` (16px por defecto)
- **Fuente**: Monoespaciada
- **Uso**: Texto descriptivo, explicaciones
- **Ejemplo**: `<p className="pres-description">Monitoreo en tiempo real</p>`

#### `.pres-value-sm`
- **Tamaño**: `var(--font-size-value-sm)` (28px por defecto)
- **Peso**: 700 (bold)
- **Uso**: Valores numéricos pequeños, badges
- **Ejemplo**: `<span className="pres-value-sm">$2.5M</span>`

#### `.pres-value-md`
- **Tamaño**: `var(--font-size-value-md)` (36px por defecto)
- **Peso**: 700 (bold)
- **Uso**: Contadores en tarjetas (CDPs: 45, RPs: 38)
- **Ejemplo**: `<span className="pres-value-md">45</span>`

#### `.pres-value-lg`
- **Tamaño**: `var(--font-size-value-lg)` (48px por defecto)
- **Peso**: 700 (bold)
- **Uso**: Valores KPI principales en tarjetas grandes
- **Ejemplo**: `<span className="pres-value-lg">$12.543M</span>`

### Cómo Ajustar Tamaños

Para cambiar tamaños globalmente:

1. **Editar variables** en `frontend/src/index.css` línea 105:
   ```css
   :root {
     --font-size-code: 12px;         /* aumentado de 11px */
     --font-size-description: 18px;  /* aumentado de 16px */
     --font-size-value-lg: 52px;     /* aumentado de 48px */
   }
   ```

2. **Guardar el archivo**

3. **Recargar navegador** (Ctrl+Shift+R)

4. **Los cambios aplicarán automáticamente** a todos los dashboards

### Ejemplo Completo

```tsx
export function MetricCard({ code, title, value }: Props) {
  return (
    <div className="pres-card p-6">
      <span className="pres-code">{code}</span>           {/* 11px */}
      <span className="pres-subtitle">{title}</span>      {/* 13px */}
      <span className="pres-value-lg">{value}</span>      {/* 48px */}
      <p className="pres-description">Descripción</p>     {/* 16px */}
    </div>
  )
}
```

---

## �️ Variables CSS de Fondo — Módulo Presupuestal

### Ubicación
`frontend/src/index.css` — `:root` (línea ~115) y `.dark` (línea ~169)

### Propósito

El módulo presupuestal utiliza **variables CSS centralizadas** para fondos, bordes y texto.  
Cambiar el valor de UNA sola variable actualiza el color en **TODAS las páginas y componentes** del módulo.

### Variables Disponibles

| Variable CSS | Light | Dark | Clase Tailwind | Uso |
|-------------|-------|------|----------------|-----|
| `--pres-bg` | `#F5F5F0` | `#1A1A1A` | `bg-pres-bg` | Fondo principal de páginas |
| `--pres-bg-card` | `#FFFFFF` | `#0F0F0F` | `bg-pres-bg-card` | Cards y contenedores |
| `--pres-bg-inset` | `#F0F0EB` | `#222222` | `bg-pres-bg-inset` | Filtros, headers de tabla, paneles info, footers |
| `--pres-bg-deep` | `#EBEBEB` | `#0A0A0A` | `bg-pres-bg-deep` | Fondos profundos |
| `--pres-border` | `#D4D4CC` | `#2A2A2A` | `border-pres-border` | Bordes principales |
| `--pres-border-subtle` | `#BFBFB8` | `#3D3D3D` | `border-pres-border-subtle` | Bordes sutiles |
| `--pres-text` | `#1A1A1A` | `#F5F5F0` | `text-pres-text` | Texto principal |
| `--pres-text-secondary` | `#6B6B6B` | `#6B6B6B` | `text-pres-text-secondary` | Texto secundario |
| `--pres-text-muted` | `#94948C` | `#4D4D4D` | `text-pres-text-muted` | Texto tenue |

### Mapeo Tailwind

Las variables se conectan a Tailwind mediante `--color-pres-*` en las primeras líneas de `index.css`:

```css
@theme inline {
  --color-pres-bg: var(--pres-bg);
  --color-pres-bg-card: var(--pres-bg-card);
  --color-pres-bg-inset: var(--pres-bg-inset);
  --color-pres-bg-deep: var(--pres-bg-deep);
  --color-pres-border: var(--pres-border);
  --color-pres-border-subtle: var(--pres-border-subtle);
  --color-pres-text: var(--pres-text);
  --color-pres-text-secondary: var(--pres-text-secondary);
  --color-pres-text-muted: var(--pres-text-muted);
}
```

### Ejemplo de Uso

```tsx
// ✓ CORRECTO — usar variables CSS
<div className="min-h-screen bg-pres-bg p-6 transition-colors">
  <Card className="bg-pres-bg-card border-pres-border">
    <CardHeader className={cn('rounded-t-lg', `bg-gradient-to-br ${moduleColors.gradient}`)}>
      ...
    </CardHeader>
    <CardContent>...</CardContent>
    <CardFooter className="bg-pres-bg-inset border-t border-pres-border">
      ...
    </CardFooter>
  </Card>
</div>

// ✗ OBSOLETO — NUNCA usar clases hardcodeadas
<div className="bg-slate-50 dark:bg-slate-950">      {/* ← MAL */}
<Card className="bg-white dark:bg-slate-900">         {/* ← MAL */}
<CardFooter className="bg-slate-50 dark:bg-slate-800/50"> {/* ← MAL */}
```

### Referencia Rápida: Migración de Clases

| Antes (Obsoleto) | Después (Usar) |
|-------------------|----------------|
| `bg-slate-50 dark:bg-slate-950` | `bg-pres-bg` |
| `bg-white dark:bg-slate-900` | `bg-pres-bg-card` |
| `bg-slate-50 dark:bg-slate-900` | `bg-pres-bg-inset` |
| `bg-slate-50 dark:bg-slate-800/50` | `bg-pres-bg-inset` |
| `border-slate-200 dark:border-slate-700` | `border-pres-border` |

---

## �📦 Colores Disponibles

### 1. **moduleColors** - Colores por Módulo

Paletas de color para cada módulo del sistema:

```typescript
// Módulos disponibles
- presupuestal  // Azul (blue-indigo)
- nomina        // Cian (cyan-blue)
- contabilidad  // Morado (purple-indigo)
- contratacion  // Verde agua (teal-cyan)
- comercial     // Rosa (pink-rose)
- reportes      // Esmeralda (emerald-teal)
- beneficiarios  // Naranja/Dorado (orange-amber)
```

Cada módulo incluye:
- `icon`: Color del icono (light + dark)
- `iconBg`: Fondo del icono (light + dark)
- `text`: Color de texto principal (light + dark)
- `border`: Color de borde (light + dark)
- `cardBg`: Fondo de tarjeta (light + dark)
- `badge`: Color de badge (light + dark)
- `gradient`: Gradiente (único para ambos temas)

### 2. **metricColors** - Colores para Métricas

Colores semánticos para métricas y KPIs:

```typescript
- success   // Verde (green)
- warning   // Ámbar (amber)
- danger    // Rojo (red)
- info      // Azul (blue)
```

Cada tipo incluye:
- `icon`: Color del icono
- `iconBg`: Fondo del icono
- `badge`: Color de badge

### 3. **workflowColors** - Colores para Flujo Presupuestal

Colores específicos para cada paso del flujo:

```typescript
- rubros    // Azul
- aprobar   // Esmeralda
- cdp       // Violeta
- rp        // Ámbar
- op        // Rosa
- pago      // Verde agua
```

Cada paso incluye:
- `icon`: Color del icono
- `iconBg`: Fondo del icono
- `text`: Color de texto
- `cardBg`: Fondo de card
- `gradient`: Gradiente

## 🚀 Uso Básico

### Importar

```typescript
import {
  getModuleColors,
  getMetricColors,
  getWorkflowColors,
  getBeneficiarioTypeColors,
  type ModuleName,
  type MetricType,
  type WorkflowStep,
  type BeneficiarioType
} from '@/lib/module-colors'
```

### Obtener Colores de un Módulo

```typescript
// Dentro del componente
const moduleColors = getModuleColors('presupuestal')

// Usar en JSX
<div className={moduleColors.icon}>
  <TrendingUp className="h-5 w-5" />
</div>

<div className={moduleColors.iconBg}>
  {/* Contenido */}
</div>

<div className={cn('p-2 rounded-lg', `bg-gradient-to-br ${moduleColors.gradient}`)}>
  <Icon className="h-5 w-5 text-white" />
</div>
```

### Obtener Colores de Métricas

```typescript
const successColors = getMetricColors('success')
const warningColors = getMetricColors('warning')

<MetricCard
  icon={CheckCircle2}
  iconColor={successColors.icon}
  iconBgColor={successColors.iconBg}
  badge={{ label: 'Activo' }}
/>
```

### Obtener Colores de Workflow

```typescript
const cdpColors = getWorkflowColors('cdp')
const rpColors = getWorkflowColors('rp')

<Card className={cdpColors.cardBg}>
  <div className={cdpColors.icon}>CDP</div>
  <div className={cdpColors.text}>Certificado</div>
</Card>
```

## 💡 Ejemplos Completos

### Ejemplo 1: Dashboard de Módulo

```typescript
import { getModuleColors } from '@/lib/module-colors'

export function NominaDashboard() {
  const moduleColors = getModuleColors('nomina')
  
  return (
    <div>
      {/* Header con gradiente del módulo */}
      <div className={cn('p-2 rounded-lg', `bg-gradient-to-br ${moduleColors.gradient}`)}>
        <Users className="h-5 w-5 text-white" />
      </div>
      
      {/* Card con colores del módulo */}
      <Card className={moduleColors.cardBg}>
        <div className={moduleColors.icon}>
          <Icon className="h-5 w-5" />
        </div>
        <p className={moduleColors.text}>Contenido</p>
      </Card>
    </div>
  )
}
```

### Ejemplo 2: Métricas con MetricCard

```typescript
import { getMetricColors, getModuleColors } from '@/lib/module-colors'
import { MetricCard } from '../components/dashboard/MetricCard'

export function MetricasPresupuesto() {
  const moduleColors = getModuleColors('presupuestal')
  const successColors = getMetricColors('success')
  const warningColors = getMetricColors('warning')
  
  return (
    <MetricsGrid columns={4}>
      <MetricCard
        title="Presupuesto Aprobado"
        value="$125.430.000"
        icon={TrendingUp}
        iconColor={moduleColors.icon}
        iconBgColor={moduleColors.iconBg}
        badge={{ label: 'Aprobado', variant: 'outline' }}
      />
      
      <MetricCard
        title="Ejecutado"
        value="$78.250.000"
        icon={CheckCircle2}
        iconColor={successColors.icon}
        iconBgColor={successColors.iconBg}
        badge={{ label: '62%', variant: 'outline' }}
      />
      
      <MetricCard
        title="Pagos Pendientes"
        value={8}
        icon={AlertTriangle}
        iconColor={warningColors.icon}
        iconBgColor={warningColors.iconBg}
        badge={{ label: 'Pendiente', variant: 'outline' }}
      />
    </MetricsGrid>
  )
}
```

### Ejemplo 3: ActivityList con Workflow Colors

```typescript
import { getWorkflowColors } from '@/lib/module-colors'
import { ActivityList } from '../components/dashboard/ActivityList'

export function ActividadesRecientes() {
  const cdpColors = getWorkflowColors('cdp')
  const rpColors = getWorkflowColors('rp')
  const opColors = getWorkflowColors('op')
  
  const activities = [
    {
      id: '1',
      title: 'CDP #125 Aprobado',
      description: 'Certificado de disponibilidad',
      timestamp: 'Hace 2 horas',
      icon: FileCheck,
      iconColor: cdpColors.icon,
      iconBgColor: cdpColors.iconBg
    },
    {
      id: '2',
      title: 'RP #089 Registrado',
      description: 'Registro presupuestal',
      timestamp: 'Hace 5 horas',
      icon: Stamp,
      iconColor: rpColors.icon,
      iconBgColor: rpColors.iconBg
    },
    {
      id: '3',
      title: 'OP #054 Generada',
      description: 'Obligación presupuestal',
      timestamp: 'Hace 1 día',
      icon: FileText,
      iconColor: opColors.icon,
      iconBgColor: opColors.iconBg
    }
  ]

  return <ActivityList activities={activities} />
}
```

### Ejemplo 4: Dashboard de Beneficiarios con Tipos

```typescript
import { getModuleColors, getBeneficiarioTypeColors } from '@/lib/module-colors'
import { getBeneficiarioEstadoClasses } from '@/modules/beneficiarios/styles/beneficiarios-classes'
import { cn } from '@/lib/utils'

export function BeneficiariosDashboard() {
  const moduleColors = getModuleColors('beneficiarios')
  const empleadosColors = getBeneficiarioTypeColors('empleados')
  const contratistasColors = getBeneficiarioTypeColors('contratistas')
  const proveedoresColors = getBeneficiarioTypeColors('proveedores')

  return (
    <div className="min-h-screen bg-benef-bg transition-colors">
      {/* Header con gradiente del módulo */}
      <div className={cn('p-6', `bg-gradient-to-br ${moduleColors.gradient}`)}>
        <h1 className="text-white text-2xl font-bold">GESTIÓN DE TERCEROS</h1>
      </div>

      {/* Stats por tipo con colores específicos */}
      <div className="grid grid-cols-3 gap-4 p-6">
        <Card className={empleadosColors.cardBg}>
          <CardContent className="p-6">
            <div className={cn('p-2 rounded-lg', empleadosColors.iconBg)}>
              <Users className={empleadosColors.icon} />
            </div>
            <h3 className="mt-4 text-2xl font-bold text-benef-text">
              {empleadosCount}
            </h3>
            <p className="text-benef-text-secondary">Empleados</p>
          </CardContent>
        </Card>

        <Card className={contratistasColors.cardBg}>
          <CardContent className="p-6">
            <div className={cn('p-2 rounded-lg', contratistasColors.iconBg)}>
              <Briefcase className={contratistasColors.icon} />
            </div>
            <h3 className="mt-4 text-2xl font-bold text-benef-text">
              {contratistasCount}
            </h3>
            <p className="text-benef-text-secondary">Contratistas</p>
          </CardContent>
        </Card>

        <Card className={proveedoresColors.cardBg}>
          <CardContent className="p-6">
            <div className={cn('p-2 rounded-lg', proveedoresColors.iconBg)}>
              <ShoppingBag className={proveedoresColors.icon} />
            </div>
            <h3 className="mt-4 text-2xl font-bold text-benef-text">
              {proveedoresCount}
            </h3>
            <p className="text-benef-text-secondary">Proveedores</p>
          </CardContent>
        </Card>
      </div>

      {/* Lista con badges de estado */}
      <div className="px-6 pb-6">
        {beneficiarios.map((b) => (
          <Card key={b.id} className="bg-benef-bg-card border-benef-border">
            <CardContent className="flex items-center justify-between p-4">
              <div>
                <h4 className="text-benef-text">{b.nombre}</h4>
                <p className="text-benef-text-secondary">{b.tipo}</p>
              </div>
              <span className={cn('px-2 py-1 rounded text-xs font-semibold', getBeneficiarioEstadoClasses(b.estado))}>
                {b.estado}
              </span>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
```

### Ejemplo 5: Uso de beneficiarios-classes (Estilos Específicos)

```typescript
import {
  beneficiariosColors,
  getBeneficiariosChartColor,
  getTipoBeneficiarioColors
} from '@/modules/beneficiarios/styles/beneficiarios-classes'

export function BeneficiariosCharts() {
  const isDark = document.documentElement.classList.contains('dark')

  return (
    <div>
      {/* Usar colores de gráfico con tema */}
      <PieChart
        data={data}
        colors={[
          getBeneficiariosChartColor('empleados', isDark),
          getBeneficiariosChartColor('contratistas', isDark),
          getBeneficiariosChartColor('proveedores', isDark),
        ]}
      />

      {/* Usar clases predefinidas de tarjetas */}
      <div className="grid grid-cols-2 gap-4">
        <StatCard
          title="Empleados Activos"
          value={124}
          classes={beneficiariosColors.empleados}
        />
        <StatCard
          title="Proveedores Registrados"
          value={89}
          classes={beneficiariosColors.proveedores}
        />
      </div>
    </div>
  )
}
```

## 📋 Paleta de Colores Completa

### Presupuestal (Azul)
```css
Light: bg-blue-50, text-blue-600, border-blue-200
Dark:  bg-blue-900/30, text-blue-400, border-blue-700/50
Gradient: from-blue-500 to-indigo-600
```

### Nómina (Cian)
```css
Light: bg-cyan-50, text-cyan-600, border-cyan-200
Dark:  bg-cyan-900/30, text-cyan-400, border-cyan-700/50
Gradient: from-cyan-500 to-blue-600
```

### Contabilidad (Morado)
```css
Light: bg-purple-50, text-purple-600, border-purple-200
Dark:  bg-purple-900/30, text-purple-400, border-purple-700/50
Gradient: from-purple-500 to-indigo-600
```

### Contratación (Verde agua)
```css
Light: bg-teal-50, text-teal-600, border-teal-200
Dark:  bg-teal-900/30, text-teal-400, border-teal-700/50
Gradient: from-teal-500 to-cyan-600
```

### Comercial (Rosa)
```css
Light: bg-pink-50, text-pink-600, border-pink-200
Dark:  bg-pink-900/30, text-pink-400, border-pink-700/50
Gradient: from-pink-500 to-rose-600
```

### Reportes (Esmeralda)
```css
Light: bg-emerald-50, text-emerald-600, border-emerald-200
Dark:  bg-emerald-900/30, text-emerald-400, border-emerald-700/50
Gradient: from-emerald-500 to-teal-600
```

### Beneficiarios (Naranja)
```css
Light: bg-orange-50, text-orange-600, border-orange-200
Dark:  bg-orange-900/30, text-orange-400, border-orange-700/50
Gradient: from-orange-500 to-amber-600
```

#### Colores por Tipo de Beneficiario
```typescript
// Usar getBeneficiarioTypeColors(tipo)
getBeneficiarioTypeColors('empleados')    // Azul (blue)
getBeneficiarioTypeColors('contratistas') // Ámbar (amber)
getBeneficiarioTypeColors('proveedores')   // Esmeralda (emerald)
getBeneficiarioTypeColors('entidades')    // Violeta (violet)
getBeneficiarioTypeColors('pensionados')   // Rosa (rose)
getBeneficiarioTypeColors('otros')        // Gris (slate)
```

#### Colores por Estado de Beneficiario
```typescript
// Clases predefinidas en beneficiarios-classes.ts
estados: {
  activo:    'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
  inactivo:  'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
  bloqueado:  'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400',
  pendiente: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400',
}
```

### 4. **beneficiarioTypeColors** - Colores por Tipo de Beneficiario

Colores específicos para cada tipo de beneficiario:

```typescript
- empleados     // Azul (blue)
- contratistas  // Ámbar (amber)
- proveedores   // Esmeralda (emerald)
- entidades     // Violeta (violet)
- pensionados   // Rosa (rose)
- otros         // Gris (slate)
```

Cada tipo incluye:
- `icon`: Color del icono
- `iconBg`: Fondo del icono
- `text`: Color de texto
- `border`: Color de borde
- `cardBg`: Fondo de card
- `badge`: Color de badge
- `gradient`: Gradiente

## 🔥 Best Practices

### ✅ DO (Hacer)

```typescript
// ✓ Usar helpers de colores
const colors = getModuleColors('presupuestal')

// ✓ Aplicar colores con className
<div className={colors.icon}>

// ✓ Combinar con cn() para clases adicionales
<div className={cn('p-4 rounded-lg', colors.cardBg)}>

// ✓ Usar gradientes con interpolación
<div className={`bg-gradient-to-br ${colors.gradient}`}>
```

### ❌ DON'T (No hacer)

```typescript
// ✗ No hardcodear colores de módulo
<div className="bg-blue-100 dark:bg-blue-900/40">

// ✗ No usar clases de fondo hardcodeadas para páginas
<div className="bg-slate-50 dark:bg-slate-950">  // Usar bg-pres-bg

// ✗ No usar clases de fondo hardcodeadas para cards
<Card className="bg-white dark:bg-slate-900">  // Usar bg-pres-bg-card

// ✗ No usar bordes hardcodeados
<Input className="border-slate-200 dark:border-slate-700">  // Usar border-pres-border

// ✗ No concatenar strings para colores dinámicos
<div className={`text-${color}-600`}>  // Tailwind no reconoce esto

// ✗ No crear paletas duplicadas
const myBlue = { light: 'text-blue-600', dark: 'text-blue-400' }  // Usa moduleColors
```

## 🎨 Agregar Nuevo Módulo

Para agregar colores de un nuevo módulo:

1. Editar `frontend/src/lib/module-colors.ts`

2. Agregar al objeto `moduleColors`:

```typescript
export const moduleColors = {
  // ... módulos existentes
  
  nuevoModulo: {
    icon: { light: 'text-orange-600', dark: 'text-orange-400' },
    iconBg: { light: 'bg-orange-100', dark: 'bg-orange-900/40' },
    text: { light: 'text-orange-700', dark: 'text-orange-300' },
    border: { light: 'border-orange-200', dark: 'border-orange-700/50' },
    cardBg: { light: 'bg-orange-50', dark: 'bg-orange-900/30' },
    badge: { 
      light: 'bg-orange-50 text-orange-600 border-orange-200', 
      dark: 'bg-orange-900/30 text-orange-400 border-orange-700/50' 
    },
    gradient: 'from-orange-500 to-red-600'
  }
} as const
```

3. Usar en el dashboard:

```typescript
const moduleColors = getModuleColors('nuevoModulo')
```

## 🔧 TypeScript

El sistema es completamente type-safe:

```typescript
type ModuleName = 'presupuestal' | 'nomina' | 'contabilidad' | 'contratacion' | 'comercial' | 'reportes'
type MetricType = 'success' | 'warning' | 'danger' | 'info'
type WorkflowStep = 'rubros' | 'aprobar' | 'cdp' | 'rp' | 'op' | 'pago'

// Autocompletado en VS Code
getModuleColors('presupuestal')  // ✓
getModuleColors('invalido')      // ✗ Error de TypeScript
```

## 📚 Referencias

- Archivo de colores: [frontend/src/lib/module-colors.ts](../../frontend/src/lib/module-colors.ts)
- Variables CSS (fondos, tipografía): [frontend/src/index.css](../../frontend/src/index.css) — `:root` ~línea 115, `.dark` ~línea 169
- Guía de formularios: [GUIA_ESTANDAR_FORMULARIOS.md](./GUIA_ESTANDAR_FORMULARIOS.md) — sección 1.3/1.4
- Ejemplo: [PresupuestalDashboardPage.tsx](../../frontend/src/modules/presupuestal/pages/PresupuestalDashboardPage.tsx)
- Componentes: [MetricCard](../../frontend/src/modules/presupuestal/components/dashboard/MetricCard.tsx), [ActivityList](../../frontend/src/modules/presupuestal/components/dashboard/ActivityList.tsx)
- Estilos de Beneficiarios: [beneficiarios-classes.ts](../../frontend/src/modules/beneficiarios/styles/beneficiarios-classes.ts)
- CSS de Dashboard Beneficiarios: [BeneficiariosDashboardPage.css](../../frontend/src/modules/beneficiarios/pages/BeneficiariosDashboardPage.css)

---

✅ **Sistema implementado y probado**
🎨 **Soporte completo de temas claro/oscuro**
📦 **Listo para usar en cualquier módulo**
🎭 **Módulo Beneficiarios incluido con paleta Naranja/Dorado**
