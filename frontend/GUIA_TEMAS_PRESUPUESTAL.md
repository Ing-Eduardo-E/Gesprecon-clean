# Guía de Temas y Colores — Módulo Presupuestal

Sistema de diseño theme-aware para GESPRECON. Todos los colores base cambian automáticamente entre modo claro y oscuro via CSS custom properties.

---

## 1. Arquitectura del sistema de temas

```
ThemeContext (toggle light/dark/system)
    ↓
<html class="dark"> o <html class="light">
    ↓
:root { --pres-bg: #F5F5F0; ... }        ← valores light
.dark { --pres-bg: #1A1A1A; ... }         ← valores dark
    ↓
@theme inline { --color-pres-bg: var(--pres-bg); }  ← registra en Tailwind
    ↓
Componentes usan: bg-pres-bg, text-pres-text, etc.  ← clases Tailwind
                  .pres-card, .pres-panel, etc.      ← clases utilitarias CSS
```

El toggle está en `ConfiguracionUsuario.tsx` → `useTheme().setTheme('light' | 'dark' | 'system')`.

---

## 2. Variables CSS — Referencia completa

### 2.1 Fondos

| Variable CSS | Tailwind class | Light | Dark | Uso |
|---|---|---|---|---|
| `--pres-bg` | `bg-pres-bg` | `#F5F5F0` | `#1A1A1A` | Fondo principal de página |
| `--pres-bg-card` | `bg-pres-bg-card` | `#FFFFFF` | `#0F0F0F` | Fondo de tarjetas y paneles |
| `--pres-bg-deep` | `bg-pres-bg-deep` | `#EBEBEB` | `#0A0A0A` | Cajas hundidas (saldos) |
| `--pres-bg-inset` | `bg-pres-bg-inset` | `#F0F0EB` | `#1A1A1A` | Elementos anidados dentro de tarjetas |

**Jerarquía visual de profundidad:**

```
Light:  bg-deep (#EBEBEB) → bg-bg (#F5F5F0) → bg-inset (#F0F0EB) → bg-card (#FFFFFF)
Dark:   bg-deep (#0A0A0A) → bg-card (#0F0F0F) → bg-bg/inset (#1A1A1A)
```

### 2.2 Bordes

| Variable CSS | Tailwind class | Light | Dark | Uso |
|---|---|---|---|---|
| `--pres-border` | `border-pres-border` | `#D4D4CC` | `#2A2A2A` | Bordes principales (tarjetas, paneles) |
| `--pres-border-subtle` | `border-pres-border-subtle` | `#BFBFB8` | `#3D3D3D` | Bordes secundarios, flechas → |

### 2.3 Textos

| Variable CSS | Tailwind class | Light | Dark | Uso |
|---|---|---|---|---|
| `--pres-text` | `text-pres-text` | `#1A1A1A` | `#F5F5F0` | Texto principal (títulos, valores) |
| `--pres-text-secondary` | `text-pres-text-secondary` | `#6B6B6B` | `#6B6B6B` | Códigos, labels, descripciones |
| `--pres-text-muted` | `text-pres-text-muted` | `#94948C` | `#4D4D4D` | Texto muy tenue |

### 2.4 Sidebar

| Variable CSS | Tailwind class | Light | Dark | Uso |
|---|---|---|---|---|
| `--pres-sidebar-bg` | `bg-pres-sidebar-bg` | `#FAFAF8` | `#0F0F0F` | Fondo sidebar |
| `--pres-sidebar-text` | `text-pres-sidebar-text` | `#6B6B6B` | `#6B6B6B` | Texto nav items |
| `--pres-sidebar-text-active` | `text-pres-sidebar-text-active` | `#1A1A1A` | `#F5F5F0` | Item activo |
| `--pres-sidebar-text-muted` | `text-pres-sidebar-text-muted` | `#94948C` | `#4D4D4D` | Títulos de sección |
| `--pres-sidebar-divider` | `border-pres-sidebar-divider` | `#E5E5E0` | `#2A2A2A` | Líneas divisoras |
| `--pres-sidebar-hover` | `bg-pres-sidebar-hover` | `#F0F0EB` | `#1A1A1A` | Hover nav items |
| `--pres-sidebar-account` | `bg-pres-sidebar-account` | `#F0F0EB` | `#0A0A0A` | Caja de cuenta inferior |

### 2.5 Colores accent (fijos — NO cambian con tema)

Estos son colores de marca/documento que se mantienen iguales en ambos temas.

| Variable Tailwind | Hex | Uso |
|---|---|---|
| `text-pres-accent-yellow` / `bg-pres-accent-yellow` | `#FFD600` | CDP, presupuesto, vigencia |
| `text-pres-accent-orange` / `bg-pres-accent-orange` | `#FF6B35` | RP, alertas urgentes, cartera vencida |
| `text-pres-accent-green` / `bg-pres-accent-green` | `#4ADE80` | OP, ingresos, estados OK |
| `text-pres-accent-purple` / `bg-pres-accent-purple` | `#A78BFA` | PP, pagos |
| `text-pres-accent-blue` / `bg-pres-accent-blue` | `#38BDF8` | Reconocimientos, info |
| `text-pres-accent-red` / `bg-pres-accent-red` | `#EF4444` | Errores, riesgo alto |

---

## 3. Clases CSS utilitarias

### 3.1 Contenedores

#### `.pres-card`
Tarjeta base con fondo, borde 3px y border-radius.

```html
<div class="pres-card p-6">
  Contenido
</div>
```

Equivale a: `bg-pres-bg-card` + `border: 3px solid var(--pres-border)` + `border-radius: 4px`

Para override de borde por color accent:
```tsx
<div className="pres-card p-6" style={{ borderColor: '#FFD600' }}>
```

#### `.pres-panel`
Panel completo (chart, alertas, pipeline). Incluye `display: flex; flex-direction: column; height: 100%`.

```html
<div class="pres-panel">
  <div class="pres-panel-header">...</div>
  <div class="flex-1 p-6">Cuerpo</div>
</div>
```

#### `.pres-panel-header`
Cabecera dentro de un panel con padding y borde inferior.

```html
<div class="pres-panel-header">
  <span class="pres-code">[ID:001]</span>
  <span class="pres-title">TÍTULO</span>
</div>
```

Equivale a: `flex items-center px-6 py-3` + `border-bottom: 2px solid var(--pres-border)`

#### `.pres-inset`
Fondo para elementos anidados dentro de tarjetas (items de alertas, steps de pipeline).

```html
<div class="pres-inset px-4 py-3">
  Item dentro de un panel
</div>
```

#### `.pres-deep`
Caja más hundida con borde (saldos, totales).

```html
<div class="pres-deep p-4">
  <span class="pres-code">SALDO</span>
  <span class="pres-value text-xl">$1.234M</span>
</div>
```

#### `.pres-divider`
Línea horizontal divisora.

```html
<div class="pres-divider my-2"></div>
<!-- Con márgenes laterales: -->
<div class="pres-divider mx-5 my-2"></div>
```

#### `.pres-progress-track`
Track (fondo) de barras de progreso.

```html
<div class="pres-progress-track">
  <div class="h-full rounded-sm" style="width: 62%; background-color: #FFD600;"></div>
</div>
```

### 3.2 Tipografía

#### `.pres-code`
Texto monoespaciado para códigos/identificadores: `[STAT:001]`, `[FLOW:ING]`, labels.

```
font-family: monospace | font-size: 10px | letter-spacing: 0.1em | color: var(--pres-text-secondary)
```

#### `.pres-title`
Título bold dentro de tarjetas/paneles.

```
font-size: 12px | font-weight: 700 | letter-spacing: 0.1em | color: var(--pres-text)
```

#### `.pres-subtitle`
Label secundario (nombre de KPI, categoría).

```
font-size: 11px | font-weight: 700 | letter-spacing: 0.1em | color: var(--pres-text-secondary)
```

#### `.pres-description`
Texto descriptivo monoespaciado.

```
font-family: monospace | font-size: 13px | letter-spacing: 0.05em | color: var(--pres-text-secondary)
```

#### `.pres-value`
Valores grandes (KPIs, totales). Solo define `font-weight: 700` y `color: var(--pres-text)`. El tamaño se agrega por separado.

```html
<span class="pres-value text-4xl">$12.543M</span>
<span class="pres-value text-xl">$1.234M</span>
```

### 3.3 Interacción

#### `.pres-sidebar`
Contenedor del sidebar. Aplica `background-color: var(--pres-sidebar-bg)`.

#### `.pres-sidebar-nav-item`
Item de navegación. Color hereda de `--pres-sidebar-text`, hover usa `--pres-sidebar-hover`. Agregar clase `.active` para estado activo.

```html
<button class="pres-sidebar-nav-item active">Item activo</button>
<button class="pres-sidebar-nav-item">Item normal</button>
```

#### `.pres-btn-outline`
Botón outline estilo presupuestal.

```html
<button class="pres-btn-outline h-10 px-5">EXPORTAR</button>
```

```
border: 3px solid var(--pres-border-subtle) | color: var(--pres-text) | font-size: 11px | font-weight: 700
```

---

## 4. Uso de `var()` directo en inline styles

Para componentes de terceros (Recharts, etc.) que no soportan clases CSS, usar variables directamente:

```tsx
// Recharts XAxis
tick={{ fill: 'var(--pres-text-secondary)', fontSize: 10 }}

// Recharts Tooltip
contentStyle={{
  backgroundColor: 'var(--pres-bg-inset)',
  border: '1px solid var(--pres-border)',
  color: 'var(--pres-text)',
}}

// Gradientes
style={{
  background: 'linear-gradient(90deg, #FFD600 0%, var(--pres-border) 50%, #4ADE80 100%)',
}}
```

---

## 5. Patrones completos — Copiar y adaptar

### 5.1 Tarjeta KPI

```tsx
<div className="pres-card p-6" style={borderColor ? { borderColor } : undefined}>
  <span className="pres-code">[STAT:001]</span>
  <span className="pres-subtitle">PRESUPUESTO APROBADO</span>
  <span className="pres-value text-4xl">$12.543M</span>
  <div className="pres-progress-track">
    <div className="h-full rounded-sm" style={{ width: '62%', backgroundColor: '#FFD600' }} />
  </div>
  <div className="flex items-center gap-2">
    <span className="inline-block h-2 w-2 rounded-sm" style={{ backgroundColor: '#FFD600' }} />
    <span className="pres-code font-bold" style={{ color: '#FFD600' }}>62.4% EJECUTADO</span>
  </div>
</div>
```

### 5.2 Panel con header (Chart, Alertas, Aging)

```tsx
<div className="pres-panel">
  <div className="pres-panel-header justify-between">
    <div className="flex items-center gap-4">
      <span className="pres-code">[CHART:001]</span>
      <span className="pres-title">EJECUCIÓN MENSUAL</span>
    </div>
    <div>{/* Leyenda, acciones, etc. */}</div>
  </div>
  <div className="flex-1 p-6">
    {/* Contenido: gráfico, lista, etc. */}
  </div>
</div>
```

### 5.3 Lista de items con borde lateral (Alertas, Aging)

```tsx
<div className="pres-panel">
  <div className="pres-panel-header">
    <span className="pres-code" style={{ color: '#FF6B35' }}>[!ALERTAS]</span>
    <span className="pres-title">ATENCIÓN REQUERIDA</span>
  </div>
  <div className="flex flex-1 flex-col gap-2 p-4">
    {items.map((item) => (
      <div
        key={item.title}
        className="pres-inset flex items-center gap-3 px-4 py-3"
        style={{ borderLeft: `4px solid ${item.borderColor}` }}
      >
        <div className="flex flex-1 flex-col gap-1">
          <span className="pres-subtitle text-pres-text">{item.title}</span>
          <span className="pres-code text-[9px]">{item.description}</span>
        </div>
        {item.badge && (
          <span
            className="px-2.5 py-1 font-mono text-[8px] font-bold tracking-widest text-[#1A1A1A]"
            style={{ backgroundColor: item.badge.bgColor }}
          >
            {item.badge.label}
          </span>
        )}
      </div>
    ))}
  </div>
</div>
```

### 5.4 Pipeline / flujo horizontal

```tsx
<div className="pres-card p-6">
  <div className="flex items-center gap-4 mb-5">
    <span className="pres-code">[FLOW:001]</span>
    <span className="pres-title">FLUJO DE EJECUCIÓN</span>
    <span className="font-mono text-[11px] tracking-widest text-pres-accent-yellow ml-auto">
      VER DETALLE &gt;
    </span>
  </div>
  <div className="flex flex-wrap items-center gap-2 lg:flex-nowrap">
    {steps.map((step, i) => (
      <div key={step.tag} className="flex items-center gap-2 min-w-0 flex-1">
        <div
          className="pres-inset flex w-full flex-col items-center gap-2 rounded p-5"
          style={{ border: `2px solid ${step.borderColor}` }}
        >
          <span className="text-xl font-bold" style={{ color: step.tagColor }}>{step.tag}</span>
          <span className="pres-value text-lg">{step.value}</span>
          <span className="pres-code text-[9px]">{step.label}</span>
        </div>
        {i < steps.length - 1 && (
          <span className="hidden text-2xl font-bold text-pres-border-subtle lg:inline">→</span>
        )}
      </div>
    ))}
  </div>
</div>
```

### 5.5 Sección de página con header

```tsx
<div className="min-h-screen bg-pres-bg">
  <div className="px-6 pb-6 pt-8 lg:px-10">
    <span className="pres-code text-pres-accent-yellow">[SYSTEM:MODULO]</span>
    <h1 className="pres-value mt-2 text-3xl tracking-wider">TÍTULO DE SECCIÓN</h1>
    <p className="pres-description mt-2">Descripción del módulo o sección</p>
  </div>
  <div className="flex flex-col gap-8 px-6 pb-10 lg:px-10">
    {/* Grids de tarjetas, paneles, etc. */}
  </div>
</div>
```

### 5.6 Botones de acción

```tsx
{/* Outline — para acciones secundarias */}
<button className="pres-btn-outline h-10 px-5">EXPORTAR</button>

{/* Filled accent — para acciones primarias */}
<button className="h-10 bg-pres-accent-green px-5 text-[11px] font-bold tracking-widest text-[#1A1A1A]">
  + NUEVO REGISTRO
</button>

{/* Accent yellow */}
<button className="h-10 bg-pres-accent-yellow px-5 text-[11px] font-bold tracking-widest text-[#1A1A1A]">
  CREAR CDP
</button>
```

### 5.7 Sidebar navigation

```tsx
<aside className="pres-sidebar w-[260px]">
  <nav className="flex flex-col py-4">
    <div className="flex h-9 items-center gap-2 px-5">
      <span className="inline-block h-2 w-2" style={{ backgroundColor: '#FFD600' }} />
      <span className="font-mono text-[9px] font-bold tracking-[1.5px]" style={{ color: '#FFD600' }}>
        SECCIÓN
      </span>
    </div>
    <button className="pres-sidebar-nav-item active h-9 px-5">Item activo</button>
    <button className="pres-sidebar-nav-item h-9 px-5">Item normal</button>
    <div className="pres-divider mx-5 my-2" />
  </nav>
</aside>
```

---

## 6. Cómo aplicar a formularios existentes

### 6.1 Formulario tipo CRUD (crear/editar CDP, RP, etc.)

Reemplazar los colores slate/gray hardcodeados por las variables presupuestales:

```tsx
{/* ANTES — no respeta tema */}
<div className="bg-white border border-gray-200 rounded-lg p-6">
  <h2 className="text-lg font-bold text-gray-900">Crear CDP</h2>
  <p className="text-sm text-gray-500">Complete los campos</p>
  <label className="text-sm font-medium text-gray-700">Rubro</label>
  <input className="border border-gray-300 rounded px-3 py-2" />
</div>

{/* DESPUÉS — respeta tema */}
<div className="pres-card p-6">
  <h2 className="pres-title text-lg">Crear CDP</h2>
  <p className="pres-description text-sm">Complete los campos</p>
  <label className="pres-subtitle">Rubro</label>
  <input className="bg-pres-bg-inset border border-pres-border text-pres-text rounded px-3 py-2
                     focus:border-pres-accent-yellow focus:outline-none" />
</div>
```

### 6.2 Tabla de datos

```tsx
{/* ANTES */}
<table className="w-full">
  <thead className="bg-gray-50">
    <tr><th className="text-gray-600 text-xs">CÓDIGO</th></tr>
  </thead>
  <tbody>
    <tr className="border-b border-gray-100 hover:bg-gray-50">
      <td className="text-gray-900">CDP-001</td>
    </tr>
  </tbody>
</table>

{/* DESPUÉS */}
<table className="w-full">
  <thead className="bg-pres-bg-deep">
    <tr><th className="pres-code py-3 px-4 text-left">CÓDIGO</th></tr>
  </thead>
  <tbody>
    <tr className="border-b border-pres-border hover:bg-pres-bg-inset transition-colors">
      <td className="text-pres-text py-3 px-4">CDP-001</td>
    </tr>
  </tbody>
</table>
```

### 6.3 Diálogos/modales

```tsx
{/* Envolver el contenido del modal */}
<DialogContent className="bg-pres-bg-card border-pres-border text-pres-text">
  <DialogHeader>
    <DialogTitle className="pres-title text-base">Confirmar acción</DialogTitle>
    <DialogDescription className="pres-description text-sm">
      ¿Está seguro de que desea anular este documento?
    </DialogDescription>
  </DialogHeader>
  <div className="flex gap-3 justify-end mt-4">
    <button className="pres-btn-outline h-9 px-4">CANCELAR</button>
    <button className="h-9 bg-pres-accent-red px-4 text-[11px] font-bold tracking-widest text-white">
      ANULAR
    </button>
  </div>
</DialogContent>
```

### 6.4 Badges de estado

```tsx
{/* Usar colores accent fijos */}
<span className="px-2 py-0.5 text-[9px] font-bold tracking-widest bg-pres-accent-yellow text-[#1A1A1A]">
  EXPEDIDO
</span>
<span className="px-2 py-0.5 text-[9px] font-bold tracking-widest bg-pres-accent-green text-[#1A1A1A]">
  CAUSADO
</span>
<span className="px-2 py-0.5 text-[9px] font-bold tracking-widest bg-pres-accent-red text-white">
  ANULADO
</span>
```

---

## 7. Reglas de diseño

### Qué cambia con el tema
- Fondos de página, tarjetas, paneles
- Colores de borde
- Colores de texto principal, secundario, muted
- Fondo y textos del sidebar

### Qué NO cambia con el tema
- Colores accent (amarillo, naranja, verde, púrpura, azul, rojo)
- Colores dentro de barras de progreso
- Colores de iconos de documento (letra sobre fondo accent)
- Border-color cuando es accent (ej: borde amarillo en tarjeta "DISPONIBLE")

### Principios
1. **Nunca usar hex directos** para fondos base, bordes o textos. Usar variables `pres-*`.
2. **Sí usar hex directos** para colores accent de marca/documento.
3. **Preferir clases utilitarias** (`.pres-card`, `.pres-panel`) sobre combinar múltiples Tailwind classes para el mismo efecto.
4. **Para inline styles** en librerías externas, usar `var(--pres-*)` directamente.
5. **Transiciones**: todas las variables incluyen `transition` de 0.2s para cambio suave de tema.

---

## 8. Archivos de referencia

| Archivo | Descripción |
|---|---|
| `frontend/src/index.css` | Variables CSS, @theme inline, clases utilitarias |
| `frontend/src/contexts/ThemeContext.tsx` | Provider y hooks `useTheme()` |
| `frontend/src/shared/components/ConfiguracionUsuario.tsx` | Toggle de tema (UI) |
| `frontend/src/modules/presupuestal/components/dashboard/` | Componentes ejemplo |
| `frontend/src/modules/presupuestal/pages/PresupuestalDashboardPage.tsx` | Página completa ejemplo |
| `frontend/src/modules/presupuestal/components/layout/PresupuestalSidebar.tsx` | Sidebar ejemplo |

---

## 9. Extensión a otros módulos

Para crear variables para otro módulo (ej: contabilidad, nómina), seguir el mismo patrón:

```css
/* En @theme inline */
--color-mod-bg: var(--mod-bg);
--color-mod-bg-card: var(--mod-bg-card);
/* ... */

/* En :root */
--mod-bg: #F5F5F0;
--mod-bg-card: #FFFFFF;
/* ... */

/* En .dark */
--mod-bg: #1A1A1A;
--mod-bg-card: #0F0F0F;
/* ... */
```

Cada módulo puede tener sus propios colores accent si lo necesita, o reutilizar los `pres-accent-*` existentes.
