# Sistema de Temas Claro/Oscuro - GESPRECON

## Resumen

El sistema de temas de GESPRECON permite a los usuarios elegir entre modo claro, oscuro o automático (basado en preferencia del sistema). Utiliza `ThemeProvider` para gestionar el estado y Tailwind CSS con variantes `dark:` para los estilos.

## Arquitectura

### 1. ThemeProvider

**Archivo**: `frontend/src/contexts/ThemeContext.tsx`

```typescript
type Theme = 'light' | 'dark' | 'system'

interface ThemeContextType {
  theme: Theme
  resolvedTheme: 'light' | 'dark'
  setTheme: (theme: Theme) => void
  toggleTheme: () => void
}
```

**Características:**
- Soporta tres modos: `'light'`, `'dark'`, `'system'`
- Detecta preferencia del sistema mediante `prefers-color-scheme`
- Aplica la clase `'light'` o `'dark'` al `document.documentElement`
- Persistencia en `localStorage` con key `'gesprecon-theme'`
- Sincronización automática cuando el modo es `'system'`

### 2. Sistema de Estilos Centralizado

**Archivo**: `frontend/src/lib/theme.ts`

Exporta objetos con clases CSS predefinidas para mantener consistencia:

```typescript
import { cn, gespreconTheme, formComponents, dashboardComponents } from '@/lib/theme'
```

## Convenciones de Diseño

### Paleta de Colores - Modo Claro

| Elemento | Clase Tailwind |
|----------|----------------|
| Background principal | `bg-slate-50` |
| Cards/Contenedores | `bg-white` |
| Texto principal | `text-slate-900` |
| Texto secundario | `text-slate-600` |
| Texto muted | `text-slate-500` |
| Bordes principales | `border-slate-200` |
| Bordes secundarios | `border-slate-300` |
| Hover sobre cards | `hover:bg-slate-100` |
| Hover sobre items | `hover:bg-slate-50` |

### Paleta de Colores - Modo Oscuro

| Elemento | Clase Tailwind |
|----------|----------------|
| Background principal | `dark:bg-slate-950` |
| Cards/Contenedores | `dark:bg-slate-800` ó `dark:bg-slate-900` |
| Texto principal | `dark:text-white` |
| Texto secundario | `dark:text-slate-300` |
| Texto muted | `dark:text-slate-400` |
| Bordes principales | `dark:border-slate-700` |
| Bordes secundarios | `dark:border-slate-600` |
| Hover sobre cards | `dark:hover:bg-slate-700` |
| Hover sobre items | `dark:hover:bg-slate-800/50` |

### Colores de Acento (por módulo)

```typescript
const MODULE_COLORS = {
  presupuestal: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
  contabilidad: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
  beneficiarios: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300',
  nomina: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300',
  tesoreria: 'bg-teal-100 text-teal-700 dark:bg-teal-900/30 dark:text-teal-300',
  facturacion: 'bg-rose-100 text-rose-700 dark:bg-rose-900/30 dark:text-rose-300',
}
```

### Estados de UI

```typescript
// Success
'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300'

// Warning
'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300'

// Error
'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300'

// Info
'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300'
```

## Componentes Actualizados

### ModuleSelector

**Archivo**: `frontend/src/components/module-selector/ModuleSelector.tsx`

```tsx
// Background Principal
<div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-200 transition-colors">

// Header
<header className="bg-white/90 dark:bg-slate-900/90 backdrop-blur-md border-b border-slate-200 dark:border-slate-800/50 transition-colors">

// Tarjetas de Módulos
<Card className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700/50">
```

### PerfilUsuario

**Archivo**: `frontend/src/shared/components/PerfilUsuario.tsx`

Componente completo con:
- Información personal y de empresa
- Visualización de rol y módulos accesibles
- Formulario de cambio de contraseña
- Sección colapsable interactiva
- Soporte completo de temas
- Modo embebido para dashboards

```tsx
interface PerfilUsuarioProps {
  onClose?: () => void
  embedded?: boolean // Si es true, no muestra fondo completo
}

// Uso embebido en dashboard
<PerfilUsuario embedded onClose={() => setShowProfile(false)} />

// Uso standalone (página completa)
<PerfilUsuario />
```

**Características:**
- Grid responsive de 2 columnas en desktop
- Iconos con fondo coloreado por categoría
- Badges para módulos con colores semánticos
- Collapsible para sección de contraseña
- Validación de contraseña con Zod

### ConfiguracionUsuario

**Archivo**: `frontend/src/shared/components/ConfiguracionUsuario.tsx`

Página completa de configuración de usuario con múltiples secciones:

#### Apariencia
- **Tema**: Claro / Oscuro / Sistema (automático)
- **Escala de Interfaz**: Pequeña / Normal / Grande (ajusta tamaños de fuente)
- **Densidad de Contenido**: Compacta / Normal / Espaciosa (ajusta espaciados)
- **Barra Lateral**: Automático / Expandida / Colapsada

#### Formatos
- **Formato de Valores**: Completo ($125.430.000) / Miles ($125.430K) / Millones ($125.4M)
- **Formato de Fechas**: DD/MM/YYYY (Colombia) / YYYY-MM-DD (ISO) / MM/DD/YYYY (US)
- **Filas por Página**: 10 / 25 / 50 / 100

#### Notificaciones
- **Notificaciones**: Habilitar/Deshabilitar alertas del sistema
- **Sonido de Notificaciones**: Habilitar/Deshabilitar sonidos

#### Accesibilidad
- **Reducir Animaciones**: Minimiza efectos de movimiento
- **Alto Contraste**: Aumenta contraste de colores

### UserPreferencesContext

**Archivo**: `frontend/src/contexts/UserPreferencesContext.tsx`

Context para gestionar todas las preferencias de usuario con persistencia en localStorage.

```typescript
interface UserPreferences {
  // Apariencia
  interfaceScale: 'small' | 'normal' | 'large'
  contentDensity: 'compact' | 'normal' | 'spacious'
  reducedMotion: boolean
  highContrast: boolean

  // Navegación
  sidebarBehavior: 'expanded' | 'collapsed' | 'auto'

  // Formatos
  numberFormat: 'full' | 'thousands' | 'millions'
  dateFormat: 'dd/mm/yyyy' | 'yyyy-mm-dd' | 'mm/dd/yyyy'

  // Notificaciones
  notificationsEnabled: boolean
  notificationSound: boolean

  // Tablas
  defaultPageSize: number
}

// Uso en componentes
const { preferences, updatePreference, formatNumber, formatDate } = useUserPreferences()

// Formatear valores según preferencia del usuario
formatNumber(125430000)  // "$125.430.000" o "$125.4M" según config

// Formatear fechas según preferencia
formatDate(new Date())   // "03/02/2026" o "2026-02-03" según config
```

### LoginForm

**Archivo**: `frontend/src/modules/autenticacion/components/LoginForm.tsx`

Usa el sistema de tema centralizado:

```tsx
import { cn, gespreconTheme } from '@/lib/theme'

<FormLabel className={gespreconTheme.form.label}>
<Input className={gespreconTheme.form.inputWithIcon} />
<Alert className={gespreconTheme.alert.error}>
```

## Patrones de Implementación

### 1. Componentes Embebibles

Para componentes que pueden ser usados como página completa o embebidos en dashboards:

```tsx
interface MiComponenteProps {
  onClose?: () => void
  embedded?: boolean
}

const MiComponente: React.FC<MiComponenteProps> = ({ onClose, embedded = false }) => {
  // Contenedor condicional
  const containerClass = embedded
    ? 'w-full'
    : 'min-h-screen bg-slate-50 dark:bg-slate-950 p-6 transition-colors'

  const innerContainerClass = embedded
    ? 'space-y-6'
    : 'max-w-4xl mx-auto space-y-6'

  return (
    <div className={containerClass}>
      <div className={innerContainerClass}>
        {/* Contenido */}
      </div>
    </div>
  )
}
```

### 2. Cards con Iconos Coloreados

```tsx
<Card className={formComponents.container.card}>
  <CardHeader className="pb-3">
    <div className="flex items-center gap-2">
      <div className="p-2 rounded-lg bg-blue-100 dark:bg-blue-900/30">
        <Icon className="h-5 w-5 text-blue-600 dark:text-blue-400" />
      </div>
      <div>
        <CardTitle className={cn(gespreconTheme.text.title, 'text-lg')}>
          Título
        </CardTitle>
        <CardDescription className={gespreconTheme.text.muted}>
          Descripción
        </CardDescription>
      </div>
    </div>
  </CardHeader>
  <CardContent className="pt-0">
    {/* Contenido */}
  </CardContent>
</Card>
```

### 3. Filas de Información

```tsx
interface InfoRowProps {
  icon: React.ElementType
  label: string
  value: string | React.ReactNode
}

const InfoRow: React.FC<InfoRowProps> = ({ icon: Icon, label, value }) => (
  <div className="flex items-start gap-3 py-2">
    <Icon className="h-5 w-5 text-slate-400 dark:text-slate-500 mt-0.5 flex-shrink-0" />
    <div className="flex-1 min-w-0">
      <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wide">
        {label}
      </p>
      <div className="text-sm font-medium text-slate-900 dark:text-white mt-0.5">
        {value || <span className="text-slate-400 dark:text-slate-500 italic">No especificado</span>}
      </div>
    </div>
  </div>
)
```

### 4. Secciones Colapsables

```tsx
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible'

<Card className={formComponents.container.card}>
  <Collapsible open={isOpen} onOpenChange={setIsOpen}>
    <CollapsibleTrigger asChild>
      <CardHeader className="cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors rounded-t-lg">
        <div className="flex items-center justify-between">
          {/* Contenido del trigger */}
          <Button variant="ghost" size="icon">
            {isOpen ? <ChevronUp /> : <ChevronDown />}
          </Button>
        </div>
      </CardHeader>
    </CollapsibleTrigger>
    <CollapsibleContent>
      <CardContent>
        {/* Contenido expandible */}
      </CardContent>
    </CollapsibleContent>
  </Collapsible>
</Card>
```

### 5. Badges con Colores Semánticos

```tsx
// Estado activo/inactivo
<Badge className={isActive
  ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300'
  : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300'
}>
  {isActive ? 'Activo' : 'Inactivo'}
</Badge>

// Módulos
const ModuleBadge = ({ moduleName }) => {
  const colorClass = MODULE_COLORS[moduleName.toLowerCase()] || MODULE_COLORS.default
  return (
    <div className={cn(
      'inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-medium',
      colorClass
    )}>
      <Icon className="h-3.5 w-3.5" />
      <span className="capitalize">{moduleName}</span>
    </div>
  )
}
```

### 6. Formularios con Validación

```tsx
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'

const schema = z.object({
  field: z.string().min(1, 'Campo requerido')
})

const form = useForm({
  resolver: zodResolver(schema),
  defaultValues: { field: '' }
})

<Form {...form}>
  <form onSubmit={form.handleSubmit(onSubmit)}>
    <FormField
      control={form.control}
      name="field"
      render={({ field }) => (
        <FormItem>
          <FormLabel className={formComponents.label.default}>
            Label
          </FormLabel>
          <FormControl>
            <Input {...field} />
          </FormControl>
          <FormMessage />
        </FormItem>
      )}
    />
  </form>
</Form>
```

## Transiciones

Agregar `transition-colors` a elementos que cambian de color entre temas:

```tsx
<div className="bg-white dark:bg-slate-900 transition-colors">
```

## Testing

Para probar el sistema de temas:

1. Iniciar sesión en la aplicación
2. Ir a "Configuración" desde el menú de usuario
3. Cambiar entre los temas "Claro", "Oscuro" y "Sistema"
4. Verificar:
   - Todos los elementos cambian correctamente
   - No hay texto ilegible en ningún modo
   - Los colores de acento mantienen contraste adecuado
   - Las transiciones son suaves

## Checklist para Nuevos Componentes

- [ ] Usar `formComponents.container.card` para cards
- [ ] Usar `gespreconTheme.text.*` para tipografía
- [ ] Agregar variantes `dark:` a todos los colores
- [ ] Usar `transition-colors` donde aplique
- [ ] Probar en ambos modos antes de commit
- [ ] Si es embebible, agregar prop `embedded`
- [ ] Usar iconos de lucide-react consistentemente
- [ ] Implementar estados vacíos con colores apropiados

## Clases CSS de Preferencias de Usuario

Ubicación: `frontend/src/index.css` (sección "PREFERENCIAS DE USUARIO")

### Densidad de Contenido

```css
/* Variables dinámicas */
:root {
  --content-padding: 1rem;
  --content-gap: 1rem;
}

/* Clases de densidad aplicadas al body */
.density-compact    /* Espaciado reducido */
.density-normal     /* Espaciado estándar */
.density-spacious   /* Espaciado amplio */

/* Utilidades para usar en componentes */
.use-density-padding  /* padding: var(--content-padding) */
.use-density-gap      /* gap: var(--content-gap) */
```

### Reducción de Movimiento

```css
/* Clase aplicada al html cuando el usuario prefiere menos animaciones */
.reduce-motion * {
  animation-duration: 0.01ms !important;
  transition-duration: 0.01ms !important;
}
```

### Alto Contraste

```css
/* Clase aplicada al html para mayor contraste */
.high-contrast {
  /* Aumenta contraste de textos, bordes e inputs */
}

.high-contrast input,
.high-contrast select {
  border-width: 2px;
}

.high-contrast *:focus-visible {
  outline-width: 3px;
}
```

## Archivos de Referencia

- Theme System: `frontend/src/lib/theme.ts`
- Theme Context: `frontend/src/contexts/ThemeContext.tsx`
- User Preferences Context: `frontend/src/contexts/UserPreferencesContext.tsx`
- Perfil Usuario: `frontend/src/shared/components/PerfilUsuario.tsx`
- Configuración: `frontend/src/shared/components/ConfiguracionUsuario.tsx`
- Module Selector: `frontend/src/components/module-selector/ModuleSelector.tsx`
- Login Form: `frontend/src/modules/autenticacion/components/LoginForm.tsx`
- CSS Preferencias: `frontend/src/index.css` (líneas 700+)

---

*Sistema GESPRECON - Personería Municipal de Albán*
*Última actualización: 2025-02*
