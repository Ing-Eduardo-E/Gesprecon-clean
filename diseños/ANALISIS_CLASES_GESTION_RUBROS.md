# 📊 Análisis de Uso de Clases CSS Reutilizables en GestionRubrosForm

## 🎯 Estado Actual

El formulario **GestionRubrosForm.tsx** actualmente hace un **uso parcial** de las clases CSS predefinidas `.pres-*`.

---

## ✅ Clases `.pres-*` Disponibles en `index.css`

Según las guías de diseño, tenemos estas clases reutilizables:

| Clase | Fuente | Uso | Definida en index.css |
|-------|--------|-----|----------------------|
| `.pres-code` | IBM Plex Mono (11px) | Códigos [SYSTEM:*], etiquetas peque ñas | ✅ Línea 551-557 |
| `.pres-title` | Space Grotesk (14px bold) | Títulos de sección | ✅ Línea 560-565 |
| `.pres-subtitle` | Space Grotesk (13px bold) | Subtítulos, labels | ✅ Línea 568-573 |
| `.pres-description` | IBM Plex Mono (16px) | Descripciones, textos informativos | ✅ Línea 576-581 |
| `.pres-value` | Space Grotesk (bold) | Valores destacados (combinar con text-*) | ✅ Línea 584-587 |
| `.pres-value-sm` | Space Grotesk (28px bold) | Valores pequeños | ✅ Línea 590-594 |
| `.pres-value-md` | Space Grotesk (36px bold) | Valores medianos | ✅ Línea 596-600 |
| `.pres-value-lg` | Space Grotesk (48px bold) | Valores grandes | ✅ Línea 602-606 |

---

## 🔍 Análisis del Formulario Actual

### **Uso Actual de Clases `.pres-*`**:

```typescript
// ✅ USO CORRECTO en línea 140
<span className="pres-code text-xs text-amber-900 dark:text-amber-300">
  Bloqueado
</span>
```

### **Lugares donde NO se usan clases `.pres-*` pero DEBERÍAN**:

#### 1. **Código del Sistema** (Línea ~119):
```typescript
// ❌ ACTUAL (usa inline styles implícitos en pres-code):
<span className="pres-code text-blue-600 dark:text-blue-400 transition-colors">
  [SYSTEM:PRESUPUESTAL]
</span>

// ✅ CORRECTO (sí está usando .pres-code):
// Ya está correcto, solo necesita colores
```

#### 2. **Título Principal** (Línea ~157):
```typescript
// ❌ ACTUAL:
<h1 className="text-lg font-bold text-slate-900 dark:text-white" style={{ fontFamily: 'Space Grotesk' }}>
  GESTIÓN DE RUBROS PRESUPUESTALES
</h1>

// ✅ DEBERÍA SER:
<h1 className="pres-value text-lg text-slate-900 dark:text-white transition-colors">
  GESTIÓN DE RUBROS PRESUPUESTALES
</h1>
```

#### 3. **Descripción/Subtítulo** (Línea ~160):
```typescript
// ❌ ACTUAL:
<p className="text-xs text-slate-600 dark:text-slate-400" style={{ fontFamily: 'IBM Plex Mono' }}>
  Administración de rubros de ingresos y gastos según clasificación CCPET
</p>

// ✅ DEBERÍA SER:
<p className="pres-description text-xs text-slate-600 dark:text-slate-400 transition-colors">
  Administración de rubros de ingresos y gastos según clasificación CCPET
</p>
```

#### 4. **Labels de Stats** (Total Ingresos, Total Gastos, etc.):
```typescript
// ❌ ACTUAL (ejemplo línea ~193):
<span className="pres-code text-xs text-green-600 dark:text-green-400 transition-colors">
  TOTAL INGRESOS
</span>

// ✅ YA ESTÁ USANDO .pres-code - Correcto!
```

#### 5. **Valores de Stats** (Montos):
```typescript
// ❌ ACTUAL (ejemplo línea ~197):
<div className="text-2xl font-bold text-green-600 dark:text-green-400 transition-colors" style={{ fontFamily: 'Space Grotesk' }}>
  ${formatNumber(resumenData.ingresos.total / 1_000_000, 3)}M
</div>

// ✅ DEBERÍA SER:
<div className="pres-value-sm text-green-600 dark:text-green-400 transition-colors">
  ${formatNumber(resumenData.ingresos.total / 1_000_000, 3)}M
</div>
```

#### 6. **Título de Formulario Inline** (Nuevo Rubro):
```typescript
// ❌ ACTUAL (línea ~309):
<h3 className="text-sm font-bold text-slate-900 dark:text-white" style={{ fontFamily: 'Space Grotesk' }}>
  NUEVO RUBRO DE {esIngreso ? 'INGRESO' : 'GASTO'}
</h3>

// ✅ DEBERÍA SER:
<h3 className="pres-title text-slate-900 dark:text-white transition-colors">
  NUEVO RUBRO DE {esIngreso ? 'INGRESO' : 'GASTO'}
</h3>
```

#### 7. **Título de Tabla** (Rubros Configurados):
```typescript
// ❌ ACTUAL (línea ~371):
<h3 className="text-sm font-bold text-slate-900 dark:text-white" style={{ fontFamily: 'Space Grotesk' }}>
  RUBROS CONFIGURADOS
</h3>

// ✅ DEBERÍA SER:
<h3 className="pres-title text-slate-900 dark:text-white transition-colors">
  RUBROS CONFIGURADOS
</h3>
```

---

## 📊 Resumen de Cambios Necesarios

### **Elementos a Refactorizar**:

| Elemento | Línea Aprox | Clase Actual | Clase Correcta | Prioridad |
|----------|-------------|--------------|----------------|-----------|
| Título principal | ~157 | `font-bold` + inline font | `.pres-value` | 🔴 Alta |
| Descripción | ~160 | `text-xs` + inline font | `.pres-description` | 🔴 Alta |
| Valores de stats | ~197, ~212, ~226 | `text-2xl font-bold` + inline | `.pres-value-sm` | 🔴 Alta |
| Título formulario inline | ~309 | `text-sm font-bold` + inline | `.pres-title` | 🟡 Media |
| Título tabla | ~371 | `text-sm font-bold` + inline | `.pres-title` | 🟡 Media |
| Vigencia fiscal | ~245 | `text-4xl font-bold` + inline | `.pres-value-md` | 🟡 Media |

---

## 🎯 Beneficios de Usar Clases `.pres-*`

### **1. Consistencia de Diseño**:
- ✅ Misma fuente en todos los módulos
- ✅ Mismo tamaño en elementos similares
- ✅ Mismo letter-spacing

### **2. Mantenibilidad**:
```typescript
// ❌ ANTES (difícil de mantener)
<h1 style={{ fontFamily: 'Space Grotesk' }} className="text-lg font-bold">
  
// ✅ DESPUÉS (cambios centralizados)
<h1 className="pres-value text-lg">
```

### **3. Reducción de Código**:
```typescript
// ❌ ANTES: 80 caracteres
className="text-lg font-bold text-slate-900 dark:text-white" style={{ fontFamily: 'Space Grotesk' }}

// ✅ DESPUÉS: 57 caracteres
className="pres-value text-lg text-slate-900 dark:text-white"
```

### **4. Cumplimiento de Guías**:
- ✅ GUIA_ESTANDAR_FORMULARIOS.md especifica usar `.pres-*`
- ✅ GUIA_COLORES_MODULARES.md requiere consistencia
- ✅ Todos los formularios deben seguir el mismo patrón

---

## 🔧 Plan de Acción Sugerido

### **Fase 1: Refactorizar Tipografía** (5-10 min):
1. Reemplazar títulos con `.pres-value` + tamaño
2. Reemplazar descripciones con `.pres-description`
3. Reemplazar valores numéricos con `.pres-value-sm/md/lg`
4. Reemplazar títulos de sección con `.pres-title`
5. Eliminar todos los `style={{ fontFamily: '...' }}`

### **Fase 2: Verificar Colores** (2-3 min):
1. Confirmar que se usan variables modulares
2. Agregar `transition-colors` donde falte

### **Fase 3: Testing** (3-5 min):
1. Verificar en tema claro
2. Verificar en tema oscuro
3. Confirmar que las fuentes se ven correctas

---

## 📝 Ejemplo de Refactorización

### **ANTES**:
```typescript
<div className="space-y-4">
  <h1 className="text-lg font-bold text-slate-900 dark:text-white" 
      style={{ fontFamily: 'Space Grotesk' }}>
    GESTIÓN DE RUBROS
  </h1>
  
  <p className="text-xs text-slate-600 dark:text-slate-400" 
     style={{ fontFamily: 'IBM Plex Mono' }}>
    Administración de rubros presupuestales
  </p>
  
  <div className="text-2xl font-bold text-blue-600" 
       style={{ fontFamily: 'Space Grotesk' }}>
    $1.250M
  </div>
</div>
```

### **DESPUÉS**:
```typescript
<div className="space-y-4">
  <h1 className="pres-value text-lg text-slate-900 dark:text-white transition-colors">
    GESTIÓN DE RUBROS
  </h1>
  
  <p className="pres-description text-xs text-slate-600 dark:text-slate-400 transition-colors">
    Administración de rubros presupuestales
  </p>
  
  <div className="pres-value-sm text-blue-600 dark:text-blue-400 transition-colors">
    $1.250M
  </div>
</div>
```

---

## ✅ Estado Final Deseado

### **Todas las instancias de tipografía deben usar**:
- ✅ `.pres-code` para códigos
- ✅ `.pres-title` para títulos de sección
- ✅ `.pres-subtitle` para subtítulos/labels
- ✅ `.pres-description` para descripciones
- ✅ `.pres-value` o `.pres-value-*` para valores destacados
- ✅ **NUNCA** `style={{ fontFamily: ... }}`
- ✅ **SIEMPRE** `transition-colors` en elementos con dark mode

---

## 🚀 ¿Proceder con la Refactorización?

**Tiempo estimado**: 15-20 minutos  
**Riesgo**: Bajo (solo cambios de clases CSS)  
**Beneficio**: Alto (consistencia total con las guías)

**¿Deseas que proceda con estos cambios?**

---

**Documento generado**: 2026-02-04  
**Versión**: 1.0  
**Archivo analizado**: GestionRubrosForm.tsx
