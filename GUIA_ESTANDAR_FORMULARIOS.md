# 📋 Guía Estándar para Formularios - GESPRECON

## 🎯 Propósito

Este documento establece los estándares obligatorios para **todos los formularios** del sistema GESPRECON, garantizando consistencia visual, accesibilidad y experiencia de usuario uniforme en todos los módulos.

---

## 📚 Tabla de Contenidos

1. [Sistema de Temas](#1-sistema-de-temas)
2. [Sistema de Colores](#2-sistema-de-colores)
3. [Tipografía](#3-tipografía)
4. [Estructura de Formularios](#4-estructura-de-formularios)
5. [Componentes Obligatorios](#5-componentes-obligatorios)
6. [Validación y Manejo de Errores](#6-validación-y-manejo-de-errores)
7. [Patrones de Diseño](#7-patrones-de-diseño)
8. [Accesibilidad](#8-accesibilidad)
9. [Integración con Preferencias de Usuario](#9-integración-con-preferencias-de-usuario)
10. [Checklist de Implementación](#10-checklist-de-implementación)

---

## 1. Sistema de Temas

### 1.1 Soporte Obligatorio

✅ **TODOS los formularios DEBEN soportar**:
- ✓ Tema Claro
- ✓ Tema Oscuro
- ✓ Tema Automático (basado en preferencia del sistema)

### 1.2 Implementación

```tsx
import { cn, gespreconTheme, formComponents } from '@/lib/theme'

// Contenedor principal del formulario — usar variable CSS bg-pres-bg
<div className="min-h-screen bg-pres-bg transition-colors">
  <Card className="bg-pres-bg-card border-pres-border transition-colors">
    {/* Contenido del formulario */}
  </Card>
</div>
```

### 1.3 Variables CSS de Fondo del Módulo Presupuestal

El módulo presupuestal utiliza **variables CSS centralizadas** definidas en `frontend/src/index.css`.
Con solo cambiar el valor de la variable, se actualiza el color en TODOS los componentes.

| Variable CSS | Light | Dark | Clase Tailwind | Uso |
|-------------|-------|------|----------------|-----|
| `--pres-bg` | `#F5F5F0` | `#1A1A1A` | `bg-pres-bg` | Fondo principal de páginas |
| `--pres-bg-card` | `#FFFFFF` | `#0F0F0F` | `bg-pres-bg-card` | Cards y contenedores |
| `--pres-bg-inset` | `#F0F0EB` | `#222222` | `bg-pres-bg-inset` | Filtros, headers de tabla, paneles info |
| `--pres-bg-deep` | `#EBEBEB` | `#0A0A0A` | `bg-pres-bg-deep` | Fondos profundos |
| `--pres-border` | `#D4D4CC` | `#2A2A2A` | `border-pres-border` | Bordes principales |
| `--pres-border-subtle` | `#BFBFB8` | `#3D3D3D` | `border-pres-border-subtle` | Bordes sutiles |
| `--pres-text` | `#1A1A1A` | `#F5F5F0` | `text-pres-text` | Texto principal |
| `--pres-text-secondary` | `#6B6B6B` | `#6B6B6B` | `text-pres-text-secondary` | Texto secundario |
| `--pres-text-muted` | `#94948C` | `#4D4D4D` | `text-pres-text-muted` | Texto tenue |

### 1.4 Clases de Tema Obligatorias

| Elemento | Clase Tailwind (Variable) | ~~Obsoleto (NO usar)~~ |
|----------|--------------------------|------------------------|
| Background principal | `bg-pres-bg` | ~~`bg-slate-50 dark:bg-slate-950`~~ |
| Cards/Contenedores | `bg-pres-bg-card` | ~~`bg-white dark:bg-slate-900`~~ |
| Secciones internas | `bg-pres-bg-inset` | ~~`bg-slate-50 dark:bg-slate-900`~~ |
| Bordes | `border-pres-border` | ~~`border-slate-200 dark:border-slate-700`~~ |
| Texto principal | `text-pres-text` | ~~`text-slate-900 dark:text-white`~~ |
| Texto secundario | `text-pres-text-secondary` | ~~`text-slate-600 dark:text-slate-300`~~ |
| Inputs | `bg-white dark:bg-slate-800` | *(sin cambio — depende de shadcn/ui)* |
| Hover sobre inputs | `hover:bg-slate-50 dark:hover:bg-slate-800/50` | *(sin cambio)* |

**⚠️ IMPORTANTE**: 
- **NUNCA** usar `bg-slate-50 dark:bg-slate-950` para fondos de página — usar `bg-pres-bg`
- **NUNCA** usar `bg-slate-50 dark:bg-slate-900` para secciones internas — usar `bg-pres-bg-inset`
- Siempre agregar `transition-colors` para transiciones suaves entre temas
- Las variables se cambian en UN solo lugar: `frontend/src/index.css` (`:root` y `.dark`)

---

## 2. Sistema de Colores

### 2.1 Uso de Colores Modulares

```tsx
import { getModuleColors } from '@/lib/module-colors'

// Obtener colores del módulo actual
const moduleColors = getModuleColors('presupuestal') // o 'nomina', 'contabilidad', etc.
```

### 2.2 Colores por Módulo

| Módulo | Color Base | Uso |
|--------|------------|-----|
| Presupuestal | Azul (`blue-indigo`) | Formularios de CDP, RP, OP |
| Nómina | Cian (`cyan-blue`) | Formularios de empleados, pagos |
| Contabilidad | Morado (`purple-indigo`) | Asientos contables, conciliaciones |
| Contratación | Verde agua (`teal-cyan`) | Contratos, proveedores |
| Comercial | Rosa (`pink-rose`) | Clientes, ventas |
| Reportes | Esmeralda (`emerald-teal`) | Generación de reportes |

### 2.3 Aplicación en Formularios

```tsx
const moduleColors = getModuleColors('presupuestal')

// Header del formulario
<div className={cn('p-4 rounded-t-lg', `bg-gradient-to-br ${moduleColors.gradient}`)}>
  <div className="flex items-center gap-2 text-white">
    <Icon className="h-6 w-6" />
    <h2 className="text-xl font-bold">Nuevo CDP</h2>
  </div>
</div>

// Badge de estado
<Badge className={moduleColors.badge}>
  En proceso
</Badge>
```

### 2.4 Colores de Estado

```tsx
import { getMetricColors } from '@/lib/module-colors'

const successColors = getMetricColors('success')  // Verde
const warningColors = getMetricColors('warning')  // Ámbar
const dangerColors = getMetricColors('danger')    // Rojo
const infoColors = getMetricColors('info')        // Azul

// Ejemplo: Mensaje de error
<Alert className="bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300">
  <AlertTriangle className="h-4 w-4" />
  <AlertDescription>Error al guardar el formulario</AlertDescription>
</Alert>
```

---

## 3. Tipografía

### 3.1 Fuente del Sistema

**Fuente Principal:** `Space Grotesk` (sans-serif)  
**Fuente Monoespaciada:** `IBM Plex Mono` (códigos y valores)

Configuración en `tailwind.config.js`:

```javascript
fontFamily: {
  sans: ['Inter', 'system-ui', 'sans-serif'],
  // Nota: Se usa Inter como fallback, pero el proyecto carga Space Grotesk via Google Fonts
}
```

**Stack de Fuentes Completo:**

```css
/* Sans-serif (texto general) */
font-family: 'Space Grotesk', Inter, system-ui, -apple-system, BlinkMacSystemFont, 
             'Segoe UI', 'Roboto', 'Oxygen', sans-serif;

/* Monospace (códigos, valores numéricos) */
font-family: 'IBM Plex Mono', ui-monospace, 'Cascadia Code', 'Source Code Pro', 
             Menlo, Monaco, 'Courier New', monospace;
```

### 3.2 Importación de Fuentes

Las fuentes ya están importadas en `index.html`:

```html
<!-- Google Fonts: Space Grotesk + IBM Plex Mono -->
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;700&family=Space+Grotesk:wght@500;700&display=swap" rel="stylesheet" />
```

**Pesos Cargados:**
- **Space Grotesk:** 500 (Medium), 700 (Bold)
- **IBM Plex Mono:** 400 (Regular), 700 (Bold)

⚠️ **Importante:** Si necesitas otros pesos (300, 600, 800, 900), actualiza el link de Google Fonts.

### 3.3 Pesos de Fuente (Font Weights)

| Peso | Nombre | Disponible en Space Grotesk | Uso | Clase Tailwind |
|------|--------|---------------------------|-----|----------------|
| 300 | Light | ❌ No cargado | - | `font-light` |
| 400 | Regular | ✅ Fallback sistema | Texto principal | `font-normal` |
| 500 | Medium | ✅ Cargado | Labels, subtítulos | `font-medium` |
| 600 | Semibold | ❌ No cargado | - | `font-semibold` |
| 700 | Bold | ✅ Cargado | Títulos principales | `font-bold` |
| 800 | Extrabold | ❌ No cargado | - | `font-extrabold` |
| 900 | Black | ❌ No cargado | - | `font-black` |

**Recomendación:** Usar solo `font-medium` (500) y `font-bold` (700) para consistencia.

**Ejemplos de uso:**

```tsx
// Título principal (Space Grotesk Bold) - Usar .pres-value
<h1 className="pres-value text-2xl text-slate-900 dark:text-white transition-colors">
  CREAR CDP
</h1>

// Código del sistema (IBM Plex Mono) - Usar .pres-code
<span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
  [SYSTEM:PRESUPUESTAL]
</span>

// Descripción (IBM Plex Mono) - Usar .pres-description
<p className="pres-description text-slate-600 dark:text-slate-300 transition-colors">
  Certificado de disponibilidad presupuestal para vigencia 2025
</p>

// Título de sección (Space Grotesk Bold) - Usar .pres-title
<h2 className="pres-title text-slate-900 dark:text-white transition-colors">
  INFORMACIÓN DEL CDP
</h2>

// Valor numérico grande - Usar .pres-value-md
<div className="pres-value-md text-blue-600 dark:text-blue-400">
  $125.430.000
</div>
```

### 3.4 Variables CSS para Tamaños

Ubicación: `frontend/src/index.css` (líneas 105-112)

```css
:root {
  --font-size-code: 11px;         /* Códigos [CDP-001] */
  --font-size-title: 14px;        /* Títulos de sección */
  --font-size-subtitle: 13px;     /* Labels de campos */
  --font-size-description: 16px;  /* Texto descriptivo */
  --font-size-value-sm: 28px;     /* Valores pequeños */
  --font-size-value-md: 36px;     /* Valores medianos */
  --font-size-value-lg: 48px;     /* Valores grandes */
}
```

### 3.5 Clases de Tipografía Presupuestales

El sistema define **clases CSS estandarizadas** en `index.css` (líneas 551-602) para mantener consistencia tipográfica:

| Clase | Fuente | Tamaño | Peso | Letter-spacing | Uso |
|-------|--------|--------|------|----------------|-----|
| `.pres-code` | IBM Plex Mono | 11px | 400 | 0.1em | Códigos [CDP-001], [SYSTEM:PRESUPUESTAL] |
| `.pres-title` | Space Grotesk | 14px | 700 | 0.1em | Títulos de sección, headers |
| `.pres-subtitle` | Space Grotesk | 13px | 700 | 0.1em | Subtítulos, labels secundarios |
| `.pres-description` | IBM Plex Mono | 16px | normal | 0.05em | Descripciones, textos explicativos |
| `.pres-value` | Space Grotesk | variable | 700 | normal | Valores destacados (con text-xl, text-2xl, etc.) |
| `.pres-value-sm` | Space Grotesk | 28px | 700 | normal | Valores pequeños |
| `.pres-value-md` | Space Grotesk | 36px | 700 | normal | Valores medianos |
| `.pres-value-lg` | Space Grotesk | 48px | 700 | normal | Valores grandes |

**Ejemplos de uso:**

```tsx
// Código del sistema
<span className="pres-code text-blue-500 dark:text-blue-400">
  [SYSTEM:PRESUPUESTAL]
</span>

// Título principal (combinar con text-3xl)
<h1 className="pres-value text-3xl tracking-wider text-slate-900 dark:text-white">
  EJECUCIÓN PRESUPUESTAL
</h1>

// Descripción
<p className="pres-description text-slate-600 dark:text-slate-300">
  Monitoreo en tiempo real del ciclo presupuestal CDP → RP → OP → PP
</p>

// Título de sección
<h2 className="pres-title text-slate-900 dark:text-white">
  INFORMACIÓN DEL CDP
</h2>

// Subtítulo/Label secundario
<FormLabel className="pres-subtitle text-slate-700 dark:text-slate-300">
  Número de CDP
</FormLabel>

// Valor destacado mediano
<span className="pres-value-md text-blue-600">
  $125.430.000
</span>
```

**⚠️ IMPORTANTE:**
- Siempre combinar clases `.pres-*` con colores de texto apropiados para el tema
- Agregar `transition-colors` para transiciones suaves entre light/dark mode
- Las clases `.pres-code` y `.pres-description` usan IBM Plex Mono automáticamente
- Las clases `.pres-title`, `.pres-subtitle`, `.pres-value*` usan Space Grotesk heredado del body

### 3.6 Estilo de Labels y Transiciones (Obligatorio)

**Labels de Formulario:**
```tsx
// Label estándar (usar .pres-subtitle para consistencia)
<FormLabel className="pres-subtitle text-slate-700 dark:text-slate-300 transition-colors">
  Número de Certificado
</FormLabel>

// Label con formComponents (alternativa)
import { formComponents } from '@/lib/theme'

<FormLabel className={formComponents.label.default}>
  Nombre del Campo
</FormLabel>
```

**⚠️ CRÍTICO - Transiciones de Tema:**
Siempre agregar `transition-colors` a elementos con colores que cambien entre light/dark mode:

```tsx
// ✅ CORRECTO - Con transición suave
<h1 className="pres-value text-3xl text-slate-900 dark:text-white transition-colors">
  TÍTULO
</h1>

// ❌ INCORRECTO - Sin transición (cambio brusco)
<h1 className="pres-value text-3xl text-slate-900 dark:text-white">
  TÍTULO
</h1>
```

### 3.7 Jerarquía Tipográfica

**Escala de Tamaños Tailwind:**

| Tamaño | Clase | Uso | Píxeles | Combinar con |
|--------|-------|-----|---------|-------------|
| Extra pequeño | `text-xs` | Hints, ayudas, códigos | 12px | `.pres-code` |
| Pequeño | `text-sm` | Labels, descripciones | 14px | `.pres-subtitle` o `.pres-description` |
| Base | `text-base` | Texto principal | 16px | `.pres-description` |
| Grande | `text-lg` | Subtítulos destacados | 18px | `.pres-title` |
| Extra grande | `text-xl` | Títulos de sección | 20px | `.pres-value` |
| 2XL | `text-2xl` | Títulos de página | 24px | `.pres-value` |
| 3XL | `text-3xl` | Headers principales | 30px | `.pres-value` |
| 4XL | `text-4xl` | Valores destacados grandes | 36px | Usar `.pres-value-md` |

**Ejemplo de jerarquía completa:**

```tsx
<div className="space-y-4">
  {/* Código del sistema */}
  <span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
    [SYSTEM:PRESUPUESTAL]
  </span>

  {/* Título de página */}
  <h1 className="pres-value text-2xl text-slate-900 dark:text-white transition-colors">
    CERTIFICADOS DE DISPONIBILIDAD
  </h1>
  
  {/* Descripción */}
  <p className="pres-description text-slate-600 dark:text-slate-400 transition-colors">
    Gestión de certificados de disponibilidad presupuestal
  </p>
  
  {/* Título de sección */}
  <h2 className="pres-title text-slate-800 dark:text-slate-200 transition-colors">
    INFORMACIÓN GENERAL
  </h2>
  
  {/* Label de campo */}
  <FormLabel className="pres-subtitle text-slate-700 dark:text-slate-300 transition-colors">
    Número de CDP
  </FormLabel>
  
  {/* Texto de ayuda */}
  <p className="pres-code text-slate-500 dark:text-slate-400 transition-colors">
    El número se genera automáticamente
  </p>
</div>
```

**Reglas de Combinación:**
- `.pres-code` + `text-xs` o sin tamaño (11px por defecto)
- `.pres-title` + `text-sm` o sin tamaño (14px por defecto)
- `.pres-value` + `text-xl`, `text-2xl`, `text-3xl` (tamaño variable)
- `.pres-value-sm/md/lg` ya tienen tamaño fijo (28px/36px/48px)
- **CRÍTICO:** Siempre agregar `transition-colors` para transiciones suaves

---

## 4. Estructura de Formularios

### 4.1 Anatomía de un Formulario

```tsx
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Card, CardHeader, CardContent, CardFooter } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Form, FormField, FormItem, FormLabel, FormControl, FormMessage } from '@/components/ui/form'
import { getModuleColors } from '@/lib/module-colors'

const schema = z.object({
  // Definir schema
})

export function MiFormulario() {
  const moduleColors = getModuleColors('presupuestal')
  
  const form = useForm({
    resolver: zodResolver(schema),
    defaultValues: {}
  })

  const onSubmit = async (data: z.infer<typeof schema>) => {
    // Lógica de guardado
  }

  return (
    <div className="min-h-screen bg-pres-bg p-6 transition-colors">
      <div className="max-w-4xl mx-auto">
        <Card className="bg-pres-bg-card border-pres-border transition-colors">
          {/* Header con color del módulo */}
          <CardHeader className={cn('rounded-t-lg', `bg-gradient-to-br ${moduleColors.gradient}`)}>
            <div className="flex items-center gap-2 text-white">
              <Icon className="h-6 w-6" />
              <div>
                <h2 className="text-xl font-bold">Título del Formulario</h2>
                <p className="text-sm opacity-90">Descripción breve</p>
              </div>
            </div>
          </CardHeader>

          {/* Contenido */}
          <CardContent className="p-6">
            <Form {...form}>
              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
                {/* Campos del formulario */}
              </form>
            </Form>
          </CardContent>

          {/* Footer con botones */}
          <CardFooter className="bg-pres-bg-inset border-t border-pres-border p-4 gap-2 justify-end">
            <Button variant="outline" type="button">
              Cancelar
            </Button>
            <Button 
              type="submit"
              className={cn('text-white', `bg-gradient-to-br ${moduleColors.gradient}`)}
            >
              Guardar
            </Button>
          </CardFooter>
        </Card>
      </div>
    </div>
  )
}
```

### 4.2 Layout Responsive

```tsx
// Grid de 2 columnas en desktop, 1 en mobile
<div className="grid grid-cols-1 md:grid-cols-2 gap-4">
  <FormField {...} />
  <FormField {...} />
</div>

// Grid de 3 columnas
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
  <FormField {...} />
  <FormField {...} />
  <FormField {...} />
</div>
```

---

## 5. Componentes Obligatorios

### 5.1 Input de Texto

```tsx
<FormField
  control={form.control}
  name="campo"
  render={({ field }) => (
    <FormItem>
      <FormLabel className={formComponents.label.default}>
        Nombre del Campo
      </FormLabel>
      <FormControl>
        <Input
          {...field}
          placeholder="Ingrese el valor"
          className="bg-white dark:bg-slate-800 border-pres-border text-slate-900 dark:text-white transition-colors"
        />
      </FormControl>
      <FormMessage />
    </FormItem>
  )}
/>
```

### 5.2 Select/Combobox

```tsx
<FormField
  control={form.control}
  name="rubro"
  render={({ field }) => (
    <FormItem>
      <FormLabel className={formComponents.label.default}>
        Rubro Presupuestal
      </FormLabel>
      <Select onValueChange={field.onChange} value={field.value}>
        <FormControl>
          <SelectTrigger className="bg-white dark:bg-slate-800 border-pres-border">
            <SelectValue placeholder="Seleccione un rubro" />
          </SelectTrigger>
        </FormControl>
        <SelectContent>
          <SelectItem value="rubro1">Rubro 1</SelectItem>
          <SelectItem value="rubro2">Rubro 2</SelectItem>
        </SelectContent>
      </Select>
      <FormMessage />
    </FormItem>
  )}
/>
```

### 5.3 Textarea

```tsx
<FormField
  control={form.control}
  name="observaciones"
  render={({ field }) => (
    <FormItem>
      <FormLabel className={formComponents.label.default}>
        Observaciones
      </FormLabel>
      <FormControl>
        <Textarea
          {...field}
          placeholder="Ingrese observaciones"
          rows={4}
          className="bg-white dark:bg-slate-800 border-pres-border text-slate-900 dark:text-white resize-none transition-colors"
        />
      </FormControl>
      <FormMessage />
    </FormItem>
  )}
/>
```

### 5.4 DatePicker

```tsx
<FormField
  control={form.control}
  name="fecha"
  render={({ field }) => (
    <FormItem className="flex flex-col">
      <FormLabel className={formComponents.label.default}>
        Fecha de Expedición
      </FormLabel>
      <Popover>
        <PopoverTrigger asChild>
          <FormControl>
            <Button
              variant="outline"
              className={cn(
                "w-full justify-start text-left font-normal bg-white dark:bg-slate-800 border-pres-border",
                !field.value && "text-slate-500 dark:text-slate-400"
              )}
            >
              <CalendarIcon className="mr-2 h-4 w-4" />
              {field.value ? format(field.value, "PPP", { locale: es }) : "Seleccione una fecha"}
            </Button>
          </FormControl>
        </PopoverTrigger>
        <PopoverContent className="w-auto p-0 bg-pres-bg-card" align="start">
          <Calendar
            mode="single"
            selected={field.value}
            onSelect={field.onChange}
            disabled={(date) => date > new Date()}
            initialFocus
            locale={es}
          />
        </PopoverContent>
      </Popover>
      <FormMessage />
    </FormItem>
  )}
/>
```

### 5.5 Checkbox

```tsx
<FormField
  control={form.control}
  name="aceptarTerminos"
  render={({ field }) => (
    <FormItem className="flex flex-row items-start space-x-3 space-y-0">
      <FormControl>
        <Checkbox
          checked={field.value}
          onCheckedChange={field.onChange}
        />
      </FormControl>
      <div className="space-y-1 leading-none">
        <FormLabel className="text-sm font-normal text-slate-700 dark:text-slate-300">
          Acepto los términos y condiciones
        </FormLabel>
      </div>
    </FormItem>
  )}
/>
```

### 5.6 Radio Group

```tsx
<FormField
  control={form.control}
  name="tipo"
  render={({ field }) => (
    <FormItem className="space-y-3">
      <FormLabel className={formComponents.label.default}>
        Tipo de Documento
      </FormLabel>
      <FormControl>
        <RadioGroup
          onValueChange={field.onChange}
          value={field.value}
          className="flex flex-col space-y-1"
        >
          <FormItem className="flex items-center space-x-3 space-y-0">
            <FormControl>
              <RadioGroupItem value="cdp" />
            </FormControl>
            <FormLabel className="font-normal">
              CDP - Certificado de Disponibilidad
            </FormLabel>
          </FormItem>
          <FormItem className="flex items-center space-x-3 space-y-0">
            <FormControl>
              <RadioGroupItem value="rp" />
            </FormControl>
            <FormLabel className="font-normal">
              RP - Registro Presupuestal
            </FormLabel>
          </FormItem>
        </RadioGroup>
      </FormControl>
      <FormMessage />
    </FormItem>
  )}
/>
```

### 5.7 Componente de Valor Monetario

```tsx
import { useUserPreferences } from '@/contexts/UserPreferencesContext'

function MoneyInput({ field }: { field: any }) {
  const { formatNumber } = useUserPreferences()

  return (
    <div className="relative">
      <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 dark:text-slate-400">
        $
      </span>
      <Input
        {...field}
        type="number"
        placeholder="0"
        className="pl-7 bg-white dark:bg-slate-800 border-pres-border"
        onChange={(e) => field.onChange(Number(e.target.value))}
      />
      {field.value && (
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
          {formatNumber(field.value)}
        </p>
      )}
    </div>
  )
}

// Uso en formulario
<FormField
  control={form.control}
  name="valor"
  render={({ field }) => (
    <FormItem>
      <FormLabel className={formComponents.label.default}>
        Valor
      </FormLabel>
      <FormControl>
        <MoneyInput field={field} />
      </FormControl>
      <FormMessage />
    </FormItem>
  )}
/>
```

---

## 6. Validación y Manejo de Errores

### 6.1 Schema de Validación (Zod)

```tsx
import { z } from 'zod'

const schema = z.object({
  numero: z.string()
    .min(1, 'El número es requerido')
    .max(20, 'Máximo 20 caracteres'),
  
  fecha: z.date({
    required_error: 'La fecha es requerida',
  }),
  
  valor: z.number()
    .min(1, 'El valor debe ser mayor a 0')
    .max(999999999999, 'Valor demasiado grande'),
  
  rubro: z.string()
    .min(1, 'Debe seleccionar un rubro'),
  
  observaciones: z.string()
    .max(500, 'Máximo 500 caracteres')
    .optional(),
  
  email: z.string()
    .email('Email inválido')
    .optional(),
  
  telefono: z.string()
    .regex(/^\d{10}$/, 'Debe tener 10 dígitos')
    .optional(),
})
```

### 6.2 Mensajes de Error

```tsx
// Error de campo individual (automático con FormMessage)
<FormMessage />

// Error general del formulario
{form.formState.errors.root && (
  <Alert className="bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300 border-red-200 dark:border-red-700">
    <AlertTriangle className="h-4 w-4" />
    <AlertDescription>
      {form.formState.errors.root.message}
    </AlertDescription>
  </Alert>
)}
```

### 6.3 Toast de Confirmación

```tsx
import { useToast } from '@/components/ui/use-toast'

const { toast } = useToast()

const onSubmit = async (data: z.infer<typeof schema>) => {
  try {
    await guardarFormulario(data)
    
    toast({
      title: "✓ Guardado exitoso",
      description: "Los datos se guardaron correctamente",
      className: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300 border-green-200 dark:border-green-700",
    })
  } catch (error) {
    toast({
      title: "✗ Error al guardar",
      description: error.message || "Ocurrió un error inesperado",
      variant: "destructive",
    })
  }
}
```

### 6.4 Estados de Carga

```tsx
const [isLoading, setIsLoading] = useState(false)

const onSubmit = async (data: z.infer<typeof schema>) => {
  setIsLoading(true)
  try {
    await guardarFormulario(data)
  } finally {
    setIsLoading(false)
  }
}

// Botón con loading
<Button 
  type="submit" 
  disabled={isLoading}
  className={cn('text-white', `bg-gradient-to-br ${moduleColors.gradient}`)}
>
  {isLoading ? (
    <>
      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
      Guardando...
    </>
  ) : (
    'Guardar'
  )}
</Button>
```

---

## 7. Patrones de Diseño

### 7.1 Secciones Colapsables

```tsx
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'
import { ChevronDown, ChevronUp } from 'lucide-react'

const [isOpen, setIsOpen] = useState(true)

<Card className="bg-pres-bg-card border-pres-border">
  <Collapsible open={isOpen} onOpenChange={setIsOpen}>
    <CollapsibleTrigger asChild>
      <CardHeader className="cursor-pointer hover:bg-pres-bg-inset transition-colors">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className={cn('p-2 rounded-lg', moduleColors.iconBg)}>
              <Icon className={cn('h-5 w-5', moduleColors.icon)} />
            </div>
            <div>
              <CardTitle className="text-lg text-slate-900 dark:text-white">
                Información Básica
              </CardTitle>
              <CardDescription className="text-slate-600 dark:text-slate-400">
                Datos generales del documento
              </CardDescription>
            </div>
          </div>
          <Button variant="ghost" size="icon">
            {isOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </Button>
        </div>
      </CardHeader>
    </CollapsibleTrigger>
    <CollapsibleContent>
      <CardContent className="pt-0">
        {/* Campos del formulario */}
      </CardContent>
    </CollapsibleContent>
  </Collapsible>
</Card>
```

### 7.2 Wizard/Stepper de Múltiples Pasos

```tsx
const [currentStep, setCurrentStep] = useState(0)

const steps = [
  { label: 'Información Básica', icon: FileText },
  { label: 'Detalles', icon: ListChecks },
  { label: 'Confirmación', icon: CheckCircle2 },
]

// Indicador de pasos
<div className="flex items-center justify-between mb-6">
  {steps.map((step, index) => (
    <div key={index} className="flex items-center">
      <div className={cn(
        'flex items-center justify-center w-10 h-10 rounded-full border-2 transition-colors',
        index === currentStep 
          ? `${moduleColors.badge} border-current` 
          : index < currentStep 
            ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300 border-current'
            : 'bg-slate-100 text-slate-400 dark:bg-slate-800 dark:text-slate-600 border-current'
      )}>
        {index < currentStep ? (
          <CheckCircle2 className="h-5 w-5" />
        ) : (
          <step.icon className="h-5 w-5" />
        )}
      </div>
      {index < steps.length - 1 && (
        <div className={cn(
          'w-24 h-0.5 mx-2',
          index < currentStep ? 'bg-green-500' : 'bg-slate-300 dark:bg-slate-700'
        )} />
      )}
    </div>
  ))}
</div>

// Navegación
<CardFooter className="flex justify-between">
  <Button
    variant="outline"
    onClick={() => setCurrentStep(prev => prev - 1)}
    disabled={currentStep === 0}
  >
    Anterior
  </Button>
  <Button
    onClick={() => setCurrentStep(prev => prev + 1)}
    disabled={currentStep === steps.length - 1}
  >
    Siguiente
  </Button>
</CardFooter>
```

### 7.3 Formularios con Tabs

```tsx
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'

<Tabs defaultValue="general" className="w-full">
  <TabsList className="grid w-full grid-cols-3 bg-slate-100 dark:bg-slate-800">
    <TabsTrigger value="general">General</TabsTrigger>
    <TabsTrigger value="detalles">Detalles</TabsTrigger>
    <TabsTrigger value="adjuntos">Adjuntos</TabsTrigger>
  </TabsList>
  
  <TabsContent value="general" className="space-y-4">
    {/* Campos generales */}
  </TabsContent>
  
  <TabsContent value="detalles" className="space-y-4">
    {/* Campos de detalles */}
  </TabsContent>
  
  <TabsContent value="adjuntos" className="space-y-4">
    {/* Upload de archivos */}
  </TabsContent>
</Tabs>
```

### 7.4 Búsqueda con Combobox

```tsx
import { Combobox } from '@/components/ui/combobox'

<FormField
  control={form.control}
  name="beneficiario"
  render={({ field }) => (
    <FormItem className="flex flex-col">
      <FormLabel className={formComponents.label.default}>
        Beneficiario
      </FormLabel>
      <Combobox
        items={beneficiarios}
        value={field.value}
        onChange={field.onChange}
        placeholder="Buscar beneficiario..."
        searchPlaceholder="Buscar..."
        emptyText="No se encontraron resultados"
      />
      <FormMessage />
    </FormItem>
  )}
/>
```

### 7.5 Tablas Editables en Formularios

```tsx
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'

const [items, setItems] = useState<Item[]>([])

<Table>
  <TableHeader>
    <TableRow className="bg-pres-bg-inset">
      <TableHead>Concepto</TableHead>
      <TableHead>Cantidad</TableHead>
      <TableHead>Valor Unitario</TableHead>
      <TableHead>Total</TableHead>
      <TableHead className="w-[50px]"></TableHead>
    </TableRow>
  </TableHeader>
  <TableBody>
    {items.map((item, index) => (
      <TableRow key={index}>
        <TableCell>
          <Input
            value={item.concepto}
            onChange={(e) => updateItem(index, 'concepto', e.target.value)}
            className="bg-white dark:bg-slate-800"
          />
        </TableCell>
        <TableCell>
          <Input
            type="number"
            value={item.cantidad}
            onChange={(e) => updateItem(index, 'cantidad', Number(e.target.value))}
            className="bg-white dark:bg-slate-800"
          />
        </TableCell>
        <TableCell>
          <Input
            type="number"
            value={item.valorUnitario}
            onChange={(e) => updateItem(index, 'valorUnitario', Number(e.target.value))}
            className="bg-white dark:bg-slate-800"
          />
        </TableCell>
        <TableCell className="font-semibold">
          {formatNumber(item.cantidad * item.valorUnitario)}
        </TableCell>
        <TableCell>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => removeItem(index)}
          >
            <Trash2 className="h-4 w-4 text-red-600" />
          </Button>
        </TableCell>
      </TableRow>
    ))}
  </TableBody>
</Table>

<Button
  variant="outline"
  onClick={addItem}
  className="mt-2"
>
  <Plus className="mr-2 h-4 w-4" />
  Agregar Item
</Button>
```

---

## 8. Accesibilidad

### 8.1 Requisitos Obligatorios

✅ **TODOS los formularios DEBEN**:

1. **Labels explícitos**: Todos los campos deben tener `<FormLabel>`
2. **Mensajes de error claros**: Usar `<FormMessage>` para validación
3. **Navegación por teclado**: Tab order lógico
4. **Focus visible**: Outline en elementos enfocados
5. **Contrast ratio**: Mínimo 4.5:1 para texto normal, 3:1 para texto grande
6. **ARIA labels**: Para iconos y botones sin texto

### 8.2 Implementación

```tsx
// Botón con aria-label
<Button
  variant="ghost"
  size="icon"
  aria-label="Eliminar registro"
>
  <Trash2 className="h-4 w-4" />
</Button>

// Input con descripción
<FormField
  control={form.control}
  name="valor"
  render={({ field }) => (
    <FormItem>
      <FormLabel className={formComponents.label.default}>
        Valor del CDP
      </FormLabel>
      <FormControl>
        <Input {...field} aria-describedby="valor-description" />
      </FormControl>
      <FormDescription id="valor-description">
        Ingrese el valor en pesos colombianos (COP)
      </FormDescription>
      <FormMessage />
    </FormItem>
  )}
/>

// Estados de carga accesibles
<Button disabled={isLoading} aria-busy={isLoading}>
  {isLoading ? (
    <>
      <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
      <span>Guardando...</span>
    </>
  ) : (
    'Guardar'
  )}
</Button>
```

### 8.3 Soporte de Preferencias de Usuario

```tsx
import { useUserPreferences } from '@/contexts/UserPreferencesContext'

const { preferences, formatNumber, formatDate } = useUserPreferences()

// Respetar preferencias de reducción de movimiento
<div className={cn(
  'transition-all',
  preferences.reducedMotion ? 'duration-0' : 'duration-300'
)}>
```

---

## 9. Integración con Preferencias de Usuario

El sistema GESPRECON permite a los usuarios personalizar su experiencia. **Todos los formularios DEBEN respetar estas preferencias**.

### 9.1 Importar el Hook de Preferencias

```tsx
import { useUserPreferences } from '@/contexts/UserPreferencesContext'

function MiFormulario() {
  const {
    preferences,      // Objeto con todas las preferencias
    formatNumber,     // Función para formatear valores monetarios
    formatDate,       // Función para formatear fechas
  } = useUserPreferences()

  // ...
}
```

### 9.2 Preferencias Disponibles

| Preferencia | Tipo | Valores | Uso |
|-------------|------|---------|-----|
| `interfaceScale` | string | `'small'` \| `'normal'` \| `'large'` | Escala de fuentes |
| `contentDensity` | string | `'compact'` \| `'normal'` \| `'spacious'` | Espaciado de elementos |
| `reducedMotion` | boolean | `true` \| `false` | Reducir animaciones |
| `highContrast` | boolean | `true` \| `false` | Aumentar contraste |
| `sidebarBehavior` | string | `'auto'` \| `'expanded'` \| `'collapsed'` | Comportamiento sidebar |
| `numberFormat` | string | `'full'` \| `'thousands'` \| `'millions'` | Formato de valores |
| `dateFormat` | string | `'dd/mm/yyyy'` \| `'yyyy-mm-dd'` \| `'mm/dd/yyyy'` | Formato de fechas |
| `defaultPageSize` | number | `10` \| `25` \| `50` \| `100` | Filas por página |
| `notificationsEnabled` | boolean | `true` \| `false` | Notificaciones |
| `notificationSound` | boolean | `true` \| `false` | Sonidos |

### 9.3 Formateo de Valores Monetarios (OBLIGATORIO)

**SIEMPRE** usar `formatNumber()` para mostrar valores monetarios:

```tsx
const { formatNumber } = useUserPreferences()

// ✅ CORRECTO - Respeta la preferencia del usuario
<span>{formatNumber(125430000)}</span>
// Resultado según preferencia:
// - 'full':      "$125.430.000"
// - 'thousands': "$125.430K"
// - 'millions':  "$125.4M"

// ❌ INCORRECTO - Ignora la preferencia
<span>${value.toLocaleString()}</span>
```

**Componente Reutilizable para Valores Monetarios:**

```tsx
// components/MoneyDisplay.tsx
import { useUserPreferences } from '@/contexts/UserPreferencesContext'

interface MoneyDisplayProps {
  value: number
  className?: string
  showSign?: boolean  // Mostrar + o -
}

export function MoneyDisplay({ value, className, showSign = false }: MoneyDisplayProps) {
  const { formatNumber } = useUserPreferences()

  const formattedValue = formatNumber(Math.abs(value))
  const sign = showSign && value !== 0 ? (value > 0 ? '+' : '-') : ''

  return (
    <span className={cn(
      className,
      value < 0 && 'text-red-600 dark:text-red-400',
      value > 0 && showSign && 'text-green-600 dark:text-green-400'
    )}>
      {sign}{formattedValue}
    </span>
  )
}

// Uso
<MoneyDisplay value={125430000} className="pres-value-md" />
<MoneyDisplay value={-50000} showSign />
```

### 9.4 Formateo de Fechas (OBLIGATORIO)

**SIEMPRE** usar `formatDate()` para mostrar fechas:

```tsx
const { formatDate } = useUserPreferences()

// ✅ CORRECTO - Respeta la preferencia del usuario
<span>{formatDate(new Date())}</span>
// Resultado según preferencia:
// - 'dd/mm/yyyy': "03/02/2026"
// - 'yyyy-mm-dd': "2026-02-03"
// - 'mm/dd/yyyy': "02/03/2026"

// ❌ INCORRECTO - Ignora la preferencia
<span>{format(date, 'dd/MM/yyyy')}</span>
```

**Componente Reutilizable para Fechas:**

```tsx
// components/DateDisplay.tsx
import { useUserPreferences } from '@/contexts/UserPreferencesContext'

interface DateDisplayProps {
  date: Date | string | null
  className?: string
  fallback?: string
}

export function DateDisplay({ date, className, fallback = 'Sin fecha' }: DateDisplayProps) {
  const { formatDate } = useUserPreferences()

  if (!date) {
    return <span className={cn(className, 'text-slate-400 italic')}>{fallback}</span>
  }

  return <span className={className}>{formatDate(date)}</span>
}

// Uso
<DateDisplay date={cdp.fecha_expedicion} />
<DateDisplay date={null} fallback="Pendiente" />
```

### 9.5 Clases CSS de Densidad (OBLIGATORIO)

Para que la **densidad de contenido** funcione, usar estas clases:

```tsx
// Contenedor principal del formulario
<div className="use-density-padding">
  {/* El padding se ajusta según la preferencia */}
</div>

// Grid con gap dinámico
<div className="grid grid-cols-2 use-density-gap">
  {/* El gap se ajusta según la preferencia */}
</div>

// Card con data-slot para que CSS lo detecte
<Card>
  <CardHeader data-slot="card-header">
    {/* Padding ajustado automáticamente */}
  </CardHeader>
  <CardContent data-slot="card-content">
    {/* Padding ajustado automáticamente */}
  </CardContent>
</Card>
```

**Agregar `data-slot` a componentes de shadcn/ui:**

Editar `frontend/src/components/ui/card.tsx`:

```tsx
// Antes
<div className={cn("flex flex-col space-y-1.5 p-6", className)} {...props} />

// Después
<div
  className={cn("flex flex-col space-y-1.5 p-6", className)}
  data-slot="card-header"
  {...props}
/>
```

### 9.6 Respetar Reducción de Movimiento

Para animaciones custom, verificar la preferencia:

```tsx
const { preferences } = useUserPreferences()

// Animación condicional
<div className={cn(
  'transition-all',
  preferences.reducedMotion ? 'duration-0' : 'duration-300'
)}>
  {/* Contenido animado */}
</div>

// O usar la clase CSS global
// La clase 'reduce-motion' se aplica automáticamente al <html>
// y desactiva todas las animaciones
```

### 9.7 Paginación de Tablas (OBLIGATORIO)

Las tablas deben usar `defaultPageSize` como valor inicial:

```tsx
import { useUserPreferences } from '@/contexts/UserPreferencesContext'

function MiTabla() {
  const { preferences } = useUserPreferences()
  const [pageSize, setPageSize] = useState(preferences.defaultPageSize)

  // La preferencia se aplica como valor inicial
  // El usuario puede cambiar el tamaño de página en la tabla

  return (
    <DataTable
      data={data}
      pageSize={pageSize}
      onPageSizeChange={setPageSize}
      pageSizeOptions={[10, 25, 50, 100]}
    />
  )
}
```

### 9.8 Hook Personalizado para Formularios

Crear un hook que combine todas las preferencias:

```tsx
// hooks/useFormPreferences.ts
import { useUserPreferences } from '@/contexts/UserPreferencesContext'
import { useTheme } from '@/contexts/ThemeContext'
import { getModuleColors, ModuleName } from '@/lib/module-colors'

export function useFormPreferences(moduleName: ModuleName) {
  const { preferences, formatNumber, formatDate } = useUserPreferences()
  const { resolvedTheme } = useTheme()
  const moduleColors = getModuleColors(moduleName)

  return {
    // Colores del módulo
    moduleColors,

    // Tema actual
    isDarkMode: resolvedTheme === 'dark',

    // Funciones de formato
    formatNumber,
    formatDate,

    // Preferencias de UI
    isCompact: preferences.contentDensity === 'compact',
    isSpacious: preferences.contentDensity === 'spacious',
    reduceMotion: preferences.reducedMotion,
    highContrast: preferences.highContrast,

    // Clases dinámicas
    transitionClass: preferences.reducedMotion ? 'duration-0' : 'duration-300',

    // Paginación
    defaultPageSize: preferences.defaultPageSize,
  }
}

// Uso en formularios
function MiFormulario() {
  const {
    moduleColors,
    formatNumber,
    formatDate,
    transitionClass,
    defaultPageSize
  } = useFormPreferences('presupuestal')

  // ...
}
```

### 9.9 Ejemplo Completo con Preferencias

```tsx
import { useForm } from 'react-hook-form'
import { useUserPreferences } from '@/contexts/UserPreferencesContext'
import { getModuleColors } from '@/lib/module-colors'

export function FormularioEjemplo() {
  const { preferences, formatNumber, formatDate } = useUserPreferences()
  const moduleColors = getModuleColors('presupuestal')

  const form = useForm({ /* ... */ })

  return (
    <div className={cn(
      "min-h-screen bg-pres-bg p-6",
      // Transiciones respetan la preferencia
      preferences.reducedMotion ? '' : 'transition-colors'
    )}>
      <div className="max-w-4xl mx-auto">
        <Card className="bg-pres-bg-card border-pres-border">

          <CardHeader
            data-slot="card-header"
            className={cn('rounded-t-lg', `bg-gradient-to-br ${moduleColors.gradient}`)}
          >
            <h2 className="text-2xl font-bold text-white">Formulario</h2>
          </CardHeader>

          <CardContent data-slot="card-content" className="use-density-padding">
            <Form {...form}>
              <form className="space-y-6 use-density-gap">

                {/* Campo de valor monetario */}
                <FormField
                  control={form.control}
                  name="valor"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Valor</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          {...field}
                          onChange={e => field.onChange(Number(e.target.value))}
                        />
                      </FormControl>
                      {/* Mostrar valor formateado según preferencia */}
                      {field.value > 0 && (
                        <p className="text-sm text-slate-500 dark:text-slate-400">
                          {formatNumber(field.value)}
                        </p>
                      )}
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Campo de fecha con formato según preferencia */}
                <FormField
                  control={form.control}
                  name="fecha"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Fecha</FormLabel>
                      <FormControl>
                        <Input type="date" {...field} />
                      </FormControl>
                      {/* Mostrar fecha formateada según preferencia */}
                      {field.value && (
                        <p className="text-sm text-slate-500 dark:text-slate-400">
                          Vista previa: {formatDate(field.value)}
                        </p>
                      )}
                      <FormMessage />
                    </FormItem>
                  )}
                />

              </form>
            </Form>
          </CardContent>

          <CardFooter className="use-density-padding border-t border-pres-border">
            <Button className={cn('text-white', `bg-gradient-to-br ${moduleColors.gradient}`)}>
              Guardar
            </Button>
          </CardFooter>

        </Card>
      </div>
    </div>
  )
}
```

---

## 10. Checklist de Implementación

### ✅ Checklist Básico

- [ ] **Importar helpers obligatorios**
  ```tsx
  import { cn, gespreconTheme, formComponents } from '@/lib/theme'
  import { getModuleColors } from '@/lib/module-colors'
  import { useUserPreferences } from '@/contexts/UserPreferencesContext'
  ```

- [ ] **Soporte de temas claro/oscuro**
  - [ ] Background principal con `dark:` variant
  - [ ] Cards con `dark:` variant
  - [ ] Inputs con `dark:` variant
  - [ ] Texto con `dark:` variant
  - [ ] Bordes con `dark:` variant
  - [ ] Agregar `transition-colors` a elementos que cambian

- [ ] **Colores del módulo**
  - [ ] Obtener colores con `getModuleColors(moduleName)`
  - [ ] Aplicar gradiente en header
  - [ ] Usar colores en iconos y badges

- [ ] **Tipografía estandarizada**
  - [ ] Labels con clase `pres-subtitle` o `formComponents.label.default`
  - [ ] Títulos de sección con `pres-title`
  - [ ] Códigos con `pres-code`
  - [ ] Valores con `pres-value-*`

- [ ] **Validación con Zod**
  - [ ] Schema completo definido
  - [ ] Mensajes de error descriptivos
  - [ ] Validación de tipos de datos

- [ ] **Componentes UI**
  - [ ] Usar componentes de `@/components/ui/`
  - [ ] Aplicar clases de tema a todos los componentes
  - [ ] FormField + FormItem + FormLabel + FormControl + FormMessage

- [ ] **Estados de UI**
  - [ ] Loading state con spinner
  - [ ] Disabled state en botones
  - [ ] Toast de confirmación/error
  - [ ] Alert para mensajes importantes

- [ ] **Layout responsive**
  - [ ] Grid adapta columnas: `grid-cols-1 md:grid-cols-2 lg:grid-cols-3`
  - [ ] Padding adecuado en mobile
  - [ ] Max-width en desktop (max-w-4xl o max-w-7xl)

- [ ] **Accesibilidad**
  - [ ] Todos los campos tienen labels
  - [ ] Navegación por teclado funcional
  - [ ] ARIA labels en iconos sin texto
  - [ ] Contrast ratio adecuado

### ✅ Checklist de Preferencias de Usuario (OBLIGATORIO)

- [ ] **Importar hook de preferencias**
  ```tsx
  import { useUserPreferences } from '@/contexts/UserPreferencesContext'
  const { preferences, formatNumber, formatDate } = useUserPreferences()
  ```

- [ ] **Formato de valores monetarios**
  - [ ] Usar `formatNumber()` para TODOS los valores de dinero
  - [ ] Mostrar preview del valor formateado en inputs numéricos
  - [ ] NO usar `toLocaleString()` directamente

- [ ] **Formato de fechas**
  - [ ] Usar `formatDate()` para TODAS las fechas mostradas
  - [ ] Mostrar preview de fecha formateada en date pickers
  - [ ] NO usar `format()` de date-fns directamente para display

- [ ] **Densidad de contenido**
  - [ ] Agregar `data-slot="card-header"` a CardHeader
  - [ ] Agregar `data-slot="card-content"` a CardContent
  - [ ] Usar `use-density-padding` en contenedores principales
  - [ ] Usar `use-density-gap` en grids y flex containers

- [ ] **Reducción de movimiento**
  - [ ] Verificar `preferences.reducedMotion` para animaciones custom
  - [ ] Usar clases de transición condicionales
  - [ ] O confiar en la clase CSS global `.reduce-motion`

- [ ] **Paginación de tablas**
  - [ ] Inicializar pageSize con `preferences.defaultPageSize`
  - [ ] Permitir cambio de tamaño de página en UI

- [ ] **Alto contraste**
  - [ ] Verificar legibilidad con `preferences.highContrast = true`
  - [ ] Bordes de inputs deben ser visibles
  - [ ] Textos secundarios deben tener suficiente contraste

### ✅ Checklist Avanzado

- [ ] **Optimización de rendimiento**
  - [ ] Usar `React.memo()` en componentes pesados
  - [ ] Debounce en búsquedas
  - [ ] Lazy loading de tabs/collapsibles

- [ ] **Manejo de errores robusto**
  - [ ] Try-catch en funciones async
  - [ ] Error boundaries
  - [ ] Fallback UI

- [ ] **Testing**
  - [ ] Unit tests de validación
  - [ ] Integration tests del formulario completo
  - [ ] Accessibility tests

- [ ] **Documentación**
  - [ ] JSDoc en componente principal
  - [ ] Comentarios en lógica compleja
  - [ ] README con ejemplos de uso

---

## 📦 Ejemplo Completo

```tsx
// frontend/src/modules/presupuestal/pages/NuevoCDPForm.tsx

import React, { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate } from 'react-router-dom'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import { 
  FileCheck, 
  Calendar as CalendarIcon, 
  Loader2, 
  AlertTriangle,
  Save,
  X 
} from 'lucide-react'

import { cn, formComponents } from '@/lib/theme'
import { getModuleColors } from '@/lib/module-colors'
import { useUserPreferences } from '@/contexts/UserPreferencesContext'
import { useToast } from '@/components/ui/use-toast'

import { Button } from '@/components/ui/button'
import { Card, CardHeader, CardContent, CardFooter } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Calendar } from '@/components/ui/calendar'
import { 
  Form, 
  FormField, 
  FormItem, 
  FormLabel, 
  FormControl, 
  FormMessage,
  FormDescription 
} from '@/components/ui/form'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import { Alert, AlertDescription } from '@/components/ui/alert'

// Schema de validación
const cdpSchema = z.object({
  numero: z.string()
    .min(1, 'El número de CDP es requerido')
    .max(20, 'Máximo 20 caracteres'),
  
  fecha: z.date({
    required_error: 'La fecha es requerida',
  }),
  
  rubro: z.string()
    .min(1, 'Debe seleccionar un rubro'),
  
  valor: z.number()
    .min(1, 'El valor debe ser mayor a 0')
    .max(999999999999, 'Valor demasiado grande'),
  
  objeto: z.string()
    .min(10, 'El objeto debe tener al menos 10 caracteres')
    .max(500, 'Máximo 500 caracteres'),
  
  observaciones: z.string()
    .max(500, 'Máximo 500 caracteres')
    .optional(),
})

type CDPFormData = z.infer<typeof cdpSchema>

export function NuevoCDPForm() {
  const navigate = useNavigate()
  const { toast } = useToast()
  const { formatNumber } = useUserPreferences()
  const moduleColors = getModuleColors('presupuestal')
  
  const [isLoading, setIsLoading] = useState(false)
  
  // Mock de rubros - reemplazar con API real
  const rubros = [
    { id: '1', nombre: 'Gastos de Personal' },
    { id: '2', nombre: 'Adquisición de Bienes' },
    { id: '3', nombre: 'Servicios Profesionales' },
  ]
  
  const form = useForm<CDPFormData>({
    resolver: zodResolver(cdpSchema),
    defaultValues: {
      numero: '',
      fecha: new Date(),
      rubro: '',
      valor: 0,
      objeto: '',
      observaciones: '',
    },
  })
  
  const onSubmit = async (data: CDPFormData) => {
    setIsLoading(true)
    try {
      // Simular llamada a API
      await new Promise(resolve => setTimeout(resolve, 2000))
      
      console.log('Datos del CDP:', data)
      
      toast({
        title: "✓ CDP creado exitosamente",
        description: `CDP ${data.numero} guardado correctamente`,
        className: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300 border-green-200 dark:border-green-700",
      })
      
      // Redirigir a listado
      navigate('/dashboard/presupuestal/cdps')
      
    } catch (error) {
      toast({
        title: "✗ Error al crear CDP",
        description: error.message || "Ocurrió un error inesperado",
        variant: "destructive",
      })
    } finally {
      setIsLoading(false)
    }
  }
  
  const valorActual = form.watch('valor')
  
  return (
    <div className="min-h-screen bg-pres-bg p-6 transition-colors">
      <div className="max-w-4xl mx-auto">
        <Card className="bg-pres-bg-card border-pres-border transition-colors">
          
          {/* Header con color del módulo */}
          <CardHeader className={cn('rounded-t-lg p-6', `bg-gradient-to-br ${moduleColors.gradient}`)}>
            <div className="flex items-center gap-3 text-white">
              <div className="p-2 rounded-lg bg-white/20 backdrop-blur-sm">
                <FileCheck className="h-6 w-6" />
              </div>
              <div>
                <h2 className="text-2xl font-bold">Nuevo CDP</h2>
                <p className="text-sm opacity-90">
                  Certificado de Disponibilidad Presupuestal
                </p>
              </div>
            </div>
          </CardHeader>
          
          {/* Contenido del Formulario */}
          <CardContent className="p-6">
            
            {/* Alerta informativa */}
            <Alert className="mb-6 bg-blue-50 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300 border-blue-200 dark:border-blue-700">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                Complete todos los campos requeridos. El CDP será sometido a aprobación.
              </AlertDescription>
            </Alert>
            
            <Form {...form}>
              <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
                
                {/* Información Básica */}
                <div className="space-y-4">
                  <h3 className="pres-title text-slate-700 dark:text-slate-300">
                    INFORMACIÓN BÁSICA
                  </h3>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    
                    {/* Número */}
                    <FormField
                      control={form.control}
                      name="numero"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className={formComponents.label.default}>
                            Número de CDP
                          </FormLabel>
                          <FormControl>
                            <Input
                              {...field}
                              placeholder="CDP-2026-001"
                              className="bg-white dark:bg-slate-800 border-pres-border text-slate-900 dark:text-white transition-colors"
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    
                    {/* Fecha */}
                    <FormField
                      control={form.control}
                      name="fecha"
                      render={({ field }) => (
                        <FormItem className="flex flex-col">
                          <FormLabel className={formComponents.label.default}>
                            Fecha de Expedición
                          </FormLabel>
                          <Popover>
                            <PopoverTrigger asChild>
                              <FormControl>
                                <Button
                                  variant="outline"
                                  className={cn(
                                    "w-full justify-start text-left font-normal bg-white dark:bg-slate-800 border-pres-border text-slate-900 dark:text-white",
                                    !field.value && "text-slate-500 dark:text-slate-400"
                                  )}
                                >
                                  <CalendarIcon className="mr-2 h-4 w-4" />
                                  {field.value ? (
                                    format(field.value, "PPP", { locale: es })
                                  ) : (
                                    "Seleccione una fecha"
                                  )}
                                </Button>
                              </FormControl>
                            </PopoverTrigger>
                            <PopoverContent className="w-auto p-0 bg-pres-bg-card" align="start">
                              <Calendar
                                mode="single"
                                selected={field.value}
                                onSelect={field.onChange}
                                disabled={(date) => date > new Date()}
                                initialFocus
                                locale={es}
                              />
                            </PopoverContent>
                          </Popover>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    
                  </div>
                </div>
                
                {/* Datos Presupuestales */}
                <div className="space-y-4">
                  <h3 className="pres-title text-slate-700 dark:text-slate-300">
                    DATOS PRESUPUESTALES
                  </h3>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    
                    {/* Rubro */}
                    <FormField
                      control={form.control}
                      name="rubro"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className={formComponents.label.default}>
                            Rubro Presupuestal
                          </FormLabel>
                          <Select onValueChange={field.onChange} value={field.value}>
                            <FormControl>
                              <SelectTrigger className="bg-white dark:bg-slate-800 border-pres-border text-slate-900 dark:text-white">
                                <SelectValue placeholder="Seleccione un rubro" />
                              </SelectTrigger>
                            </FormControl>
                            <SelectContent>
                              {rubros.map((rubro) => (
                                <SelectItem key={rubro.id} value={rubro.id}>
                                  {rubro.nombre}
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    
                    {/* Valor */}
                    <FormField
                      control={form.control}
                      name="valor"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className={formComponents.label.default}>
                            Valor del CDP
                          </FormLabel>
                          <FormControl>
                            <div className="space-y-1">
                              <div className="relative">
                                <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 dark:text-slate-400 font-medium">
                                  $
                                </span>
                                <Input
                                  {...field}
                                  type="number"
                                  placeholder="0"
                                  className="pl-7 bg-white dark:bg-slate-800 border-pres-border text-slate-900 dark:text-white"
                                  onChange={(e) => field.onChange(Number(e.target.value))}
                                />
                              </div>
                              {valorActual > 0 && (
                                <p className="text-xs text-slate-500 dark:text-slate-400">
                                  {formatNumber(valorActual)}
                                </p>
                              )}
                            </div>
                          </FormControl>
                          <FormDescription>
                            Ingrese el valor en pesos colombianos (COP)
                          </FormDescription>
                          <FormMessage />
                        </FormItem>
                      )}
                    />
                    
                  </div>
                </div>
                
                {/* Descripción */}
                <div className="space-y-4">
                  <h3 className="pres-title text-slate-700 dark:text-slate-300">
                    DESCRIPCIÓN
                  </h3>
                  
                  {/* Objeto */}
                  <FormField
                    control={form.control}
                    name="objeto"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className={formComponents.label.default}>
                          Objeto del CDP
                        </FormLabel>
                        <FormControl>
                          <Textarea
                            {...field}
                            placeholder="Describa el objeto del certificado de disponibilidad presupuestal..."
                            rows={4}
                            className="bg-white dark:bg-slate-800 border-pres-border text-slate-900 dark:text-white resize-none transition-colors"
                          />
                        </FormControl>
                        <FormDescription>
                          Mínimo 10 caracteres, máximo 500
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                  
                  {/* Observaciones */}
                  <FormField
                    control={form.control}
                    name="observaciones"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className={formComponents.label.default}>
                          Observaciones (Opcional)
                        </FormLabel>
                        <FormControl>
                          <Textarea
                            {...field}
                            placeholder="Observaciones adicionales..."
                            rows={3}
                            className="bg-white dark:bg-slate-800 border-pres-border text-slate-900 dark:text-white resize-none transition-colors"
                          />
                        </FormControl>
                        <FormDescription>
                          Máximo 500 caracteres
                        </FormDescription>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
                
              </form>
            </Form>
          </CardContent>
          
          {/* Footer con botones */}
          <CardFooter className="bg-pres-bg-inset border-t border-pres-border p-4 gap-3 justify-end">
            <Button
              variant="outline"
              type="button"
              onClick={() => navigate(-1)}
              disabled={isLoading}
              className="bg-pres-bg-card border-pres-border text-slate-700 dark:text-slate-300"
            >
              <X className="mr-2 h-4 w-4" />
              Cancelar
            </Button>
            <Button
              type="submit"
              onClick={form.handleSubmit(onSubmit)}
              disabled={isLoading}
              className={cn('text-white', `bg-gradient-to-br ${moduleColors.gradient}`)}
            >
              {isLoading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
                  <span>Guardando...</span>
                </>
              ) : (
                <>
                  <Save className="mr-2 h-4 w-4" />
                  Guardar CDP
                </>
              )}
            </Button>
          </CardFooter>
          
        </Card>
      </div>
    </div>
  )
}
```

---

## 📚 Referencias

### Archivos del Sistema

- **Temas**: `frontend/src/lib/theme.ts`
- **Colores**: `frontend/src/lib/module-colors.ts`
- **ThemeContext**: `frontend/src/contexts/ThemeContext.tsx`
- **UserPreferences**: `frontend/src/contexts/UserPreferencesContext.tsx`
- **CSS Global**: `frontend/src/index.css` (variables de tipografía líneas 105-112)

### Documentación

- [ADAPTACION_TEMAS_MODULE_SELECTOR.md](./ADAPTACION_TEMAS_MODULE_SELECTOR.md)
- [ARQUITECTURA_MODULOS_INDEPENDIENTES.md](./ARQUITECTURA_MODULOS_INDEPENDIENTES.md)
- [GUIA_COLORES_MODULARES.md](./GUIA_COLORES_MODULARES.md)
- [IMPLEMENTACION_DASHBOARD_PRESUPUESTAL.md](./IMPLEMENTACION_DASHBOARD_PRESUPUESTAL.md)

### Librerías

- **React Hook Form**: https://react-hook-form.com/
- **Zod**: https://zod.dev/
- **Tailwind CSS**: https://tailwindcss.com/
- **Radix UI**: https://www.radix-ui.com/
- **Lucide Icons**: https://lucide.dev/

---

## 🎯 Resumen de Cumplimiento

Para que un formulario sea **conforme a esta guía**, debe cumplir:

✅ **Obligatorio (Must Have)**:
1. Soporte de temas claro/oscuro con todas las variantes `dark:`
2. Uso de `getModuleColors()` para colores del módulo
3. Aplicación de clases de tipografía (`pres-title`, `pres-subtitle`, etc.)
4. Validación con Zod y react-hook-form
5. FormField + FormItem + FormLabel + FormControl + FormMessage
6. Loading states y toast de confirmación/error
7. Layout responsive (mobile-first)
8. Accesibilidad básica (labels, ARIA, contrast)
9. **Formateo de valores con `formatNumber()` del hook `useUserPreferences`**
10. **Formateo de fechas con `formatDate()` del hook `useUserPreferences`**
11. **Atributos `data-slot` en cards para soporte de densidad**

✅ **Recomendado (Should Have)**:
- Secciones colapsables para formularios largos
- Wizard/Stepper para procesos multi-paso
- Estados vacíos y mensajes descriptivos
- Clases `use-density-padding` y `use-density-gap`
- Verificar `preferences.reducedMotion` para animaciones custom
- Inicializar paginación con `preferences.defaultPageSize`

✅ **Opcional (Nice to Have)**:
- Tabs para organizar información
- Tablas editables inline
- Combobox con búsqueda
- Upload de archivos con preview
- Componentes wrapper como `<MoneyDisplay>` y `<DateDisplay>`

---

**Fecha de Creación**: 3 de Febrero de 2026  
**Versión**: 1.0  
**Autor**: Sistema GESPRECON  
**Aplicable a**: Todos los módulos (Presupuestal, Nómina, Contabilidad, Contratación, Comercial, Reportes)

---

✅ **Esta guía es de cumplimiento obligatorio para todos los formularios nuevos**  
🔄 **Los formularios existentes deben migrar gradualmente a estos estándares**  
📋 **Revisar checklist antes de hacer commit**
