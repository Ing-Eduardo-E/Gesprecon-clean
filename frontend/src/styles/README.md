# Sistema de Colores GESPRECON

Este documento describe el sistema unificado de colores y estilos para la aplicación GESPRECON.

## Estructura del Sistema

### Archivos Principales

- **`colors.ts`** - Definición de paletas de colores y utilidades
- **`theme.ts`** - Presets de componentes y utilidades del tema
- **`index.css`** - Variables CSS y clases personalizadas
- **`tailwind.config.js`** - Configuración extendida de Tailwind CSS

## Paleta de Colores Principal

### Primario (Azul)
- **gesprecon-primary-400** (`#60a5fa`) - Usado en branding y texto de marca
- **gesprecon-primary-600** (`#2563eb`) - Botones principales y elementos interactivos
- **gesprecon-primary-700** (`#1d4ed8`) - Estados hover de botones

### Neutro (Slate)
- **gesprecon-neutral-50** (`#f8fafc`) - Fondos suaves
- **gesprecon-neutral-200** (`#e2e8f0`) - Bordes principales
- **gesprecon-neutral-400** (`#94a3b8`) - Iconos y texto secundario
- **gesprecon-neutral-600** (`#475569`) - Texto secundario
- **gesprecon-neutral-700** (`#334155`) - Etiquetas y labels
- **gesprecon-neutral-800** (`#1e293b`) - Panel branding y títulos principales

### Estados
- **Verde** - Éxito y validaciones positivas
- **Rojo** - Errores y validaciones negativas
- **Amarillo** - Advertencias
- **Azul** - Información

## Uso del Sistema

### Importación

```typescript
import { cn, gespreconTheme, getStatusClasses } from '@/lib/theme'
```

### Ejemplos de Uso

#### Botones
```tsx
// Botón principal
<Button className={gespreconTheme.button.primary}>
  Acción Principal
</Button>

// Botón secundario
<Button className={gespreconTheme.button.secondary}>
  Acción Secundaria
</Button>

// Botón fantasma
<Button className={gespreconTheme.button.ghost}>
  Enlace
</Button>
```

#### Inputs
```tsx
// Input normal
<Input className={gespreconTheme.form.input} />

// Input con iconos
<Input className={gespreconTheme.form.inputWithIcon} />

// Label
<FormLabel className={gespreconTheme.form.label}>
  Etiqueta
</FormLabel>
```

#### Textos
```tsx
// Título principal
<h1 className={gespreconTheme.text.title}>Título</h1>

// Texto secundario
<p className={gespreconTheme.text.subtitle}>Descripción</p>

// Enlace
<Link className={gespreconTheme.text.link}>Enlace</Link>

// Texto de marca
<span className={gespreconTheme.text.brand}>GESPRECON</span>
```

#### Alertas
```tsx
// Alerta de éxito
<Alert className={gespreconTheme.alert.success}>
  <AlertCircle className={cn(gespreconTheme.icon.success, gespreconTheme.icon.small)} />
  <AlertDescription>Operación exitosa</AlertDescription>
</Alert>

// Alerta de error
<Alert className={gespreconTheme.alert.error}>
  <AlertCircle className={cn(gespreconTheme.icon.error, gespreconTheme.icon.small)} />
  <AlertDescription>Error en la operación</AlertDescription>
</Alert>
```

#### Iconos
```tsx
// Icono principal
<Mail className={gespreconTheme.icon.primary} />

// Icono de marca
<Shield className={gespreconTheme.icon.brand} />

// Icono de éxito
<CheckCircle className={gespreconTheme.icon.success} />

// Icono grande
<Key className={cn(gespreconTheme.icon.brand, gespreconTheme.icon.large)} />
```

### Combinando Clases

```tsx
// Usar cn() para combinar clases del tema con clases adicionales
<div className={cn(gespreconTheme.layout.card, "max-w-lg")}>
  Contenido
</div>

// Usar withTheme() para mayor legibilidad
<Button className={withTheme(gespreconTheme.button.primary, "w-full mt-6")}>
  Botón Completo
</Button>
```

### Estados Dinámicos

```tsx
const MyComponent = ({ status }: { status: 'success' | 'error' | 'warning' | 'info' }) => {
  const statusClasses = getStatusClasses(status)
  
  return (
    <Alert className={statusClasses.alert}>
      <AlertCircle className={statusClasses.icon} />
      <AlertDescription>Mensaje de estado</AlertDescription>
    </Alert>
  )
}
```

## Clases CSS Personalizadas

Además de los presets de JavaScript, tienes acceso a clases CSS personalizadas:

### Utilidades de Layout
- `.gesprecon-gradient-bg` - Fondo degradado de la aplicación
- `.gesprecon-brand-panel` - Panel de branding lateral
- `.gesprecon-card-elevated` - Card con sombra elevada

### Utilidades de Formulario
- `.gesprecon-input` - Estilo base de inputs
- `.gesprecon-input-error` - Input en estado de error

### Utilidades de Botones
- `.gesprecon-btn-primary` - Botón principal
- `.gesprecon-btn-secondary` - Botón secundario
- `.gesprecon-btn-ghost` - Botón fantasma

### Utilidades de Texto
- `.gesprecon-text-primary` - Texto principal
- `.gesprecon-text-secondary` - Texto secundario
- `.gesprecon-text-muted` - Texto suave
- `.gesprecon-text-brand` - Texto de marca
- `.gesprecon-link` - Enlaces

### Utilidades de Estado
- `.gesprecon-alert-success` - Alerta de éxito
- `.gesprecon-alert-error` - Alerta de error
- `.gesprecon-alert-info` - Alerta de información

### Animaciones
- `.gesprecon-fade-in` - Animación de aparición
- `.gesprecon-slide-in` - Animación de deslizamiento

## Mejores Prácticas

1. **Consistencia**: Usa siempre los presets del tema antes de crear clases personalizadas
2. **Combinación**: Usa `cn()` para combinar clases de manera segura
3. **Semántica**: Prefiere clases semánticas sobre colores específicos
4. **Estados**: Usa `getStatusClasses()` para manejar estados dinámicos
5. **Accesibilidad**: Los colores incluyen suficiente contraste para cumplir WCAG 2.1

## Extensión del Sistema

Para agregar nuevos presets al tema:

```typescript
// En lib/theme.ts
export const gespreconTheme = {
  // ... presets existentes
  
  // Nuevo preset
  myComponent: {
    primary: 'bg-blue-600 text-white rounded-lg',
    secondary: 'bg-slate-100 text-slate-800 rounded-lg'
  }
}
```

## Migración

Para migrar componentes existentes:

1. Identifica las clases de color actuales
2. Busca el preset equivalente en `gespreconTheme`
3. Reemplaza las clases manuales con los presets
4. Prueba la funcionalidad y apariencia

Ejemplo:

```tsx
// Antes
<Button className="bg-blue-600 hover:bg-blue-700 text-white rounded-lg h-12">

// Después
<Button className={gespreconTheme.button.primary}>