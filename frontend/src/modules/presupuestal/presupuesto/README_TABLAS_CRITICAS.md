# 📊 DOCUMENTACIÓN DE TABLAS CRÍTICAS - MÓDULO PRESUPUESTOS

## 🚨 **IMPORTANTE: NO MODIFICAR SIN REVISAR ESTA DOCUMENTACIÓN**

Este documento preserva información crítica sobre las tablas más importantes del módulo presupuestos que contienen lógica compleja y deben ser tratadas con extremo cuidado.

---

## 📋 **TABLAS CRÍTICAS IDENTIFICADAS**

### 1. **TablaPresupuestoDisponibilidad.tsx** (415 líneas)
- **Función**: Tabla principal reutilizable para mostrar presupuesto con disponibilidad
- **Criticidad**: ALTA - Contiene cálculos jerárquicos complejos
- **Reutilización**: Usada por FormularioPresupuestoGastos y FormularioPresupuestoIngresos
- **Características especiales**:
  - Cálculos jerárquicos para todas las columnas
  - Lógica de niveles de rubros (8, 7, 6, ...)
  - Integración con DisponibilidadService
  - Manejo de CDPs elaborados

### 2. **TablaRubros.tsx** (521 líneas)
- **Función**: Tabla base para rubros presupuestales
- **Criticidad**: ALTA - Base para otras tablas
- **Características especiales**:
  - Diseño visual estándar
  - Filtros jerárquicos
  - Paginación
  - Ordenamiento por códigos

### 3. **TablaRubrosGastos.tsx** (145 líneas)
- **Función**: Tabla especializada para gastos
- **Criticidad**: MEDIA - Componente extraído correctamente
- **Estado**: ✅ YA CUMPLE REGLAS - No modificar

---

## 🔧 **FUNCIONES CRÍTICAS A PRESERVAR**

### **Cálculos Jerárquicos**
```typescript
// FUNCIÓN CRÍTICA: calcularTotalesJerarquicos
// Ubicación: TablaPresupuestoDisponibilidad.tsx líneas ~52-110
// NO MODIFICAR - Lógica compleja que calcula totales por niveles
const calcularTotalesJerarquicos = (rubros: RubroDisponibilidad[]): RubroDisponibilidad[]
```

### **Ordenamiento Jerárquico**
```typescript
// FUNCIÓN CRÍTICA: ordenarJerarquicamente
// Patrón usado en múltiples tablas
// NO MODIFICAR - Mantiene estructura de árbol de rubros
const ordenarJerarquicamente = (rubros) => rubros.sort((a, b) => a.codigo_completo.localeCompare(b.codigo_completo))
```

### **Formateo de Moneda Colombiana**
```typescript
// FUNCIÓN REUTILIZABLE: formatCurrency
// Patrón estándar en todas las tablas
const formatCurrency = (value: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value)
}
```

---

## ⚠️ **REGLAS DE MODIFICACIÓN**

### **PROHIBIDO**
- ❌ Modificar lógica de cálculos jerárquicos sin testing exhaustivo
- ❌ Cambiar la estructura de `RubroDisponibilidad` interface
- ❌ Alterar el ordenamiento por `codigo_completo`
- ❌ Modificar la lógica de niveles (nivel + 1, nivel - 1)

### **PERMITIDO**
- ✅ Extraer funciones a utils/ para reutilización
- ✅ Crear hooks personalizados para lógica de estado
- ✅ Mejorar el diseño visual sin afectar funcionalidad
- ✅ Añadir botones de cierre siguiendo patrón CLAUDE.md

### **RECOMENDADO**
- 🔄 Extraer hooks: `useCalculosJerarquicos()`, `useRubrosDisponibilidad()`
- 🔄 Crear utils: `formatearMoneda()`, `ordenarRubrosJerarquicamente()`
- 🔄 Separar componentes: Header, Filtros, TablaRubrosBody

---

## 🎯 **PLAN DE OPTIMIZACIÓN SEGURA**

### **Fase 1: Extraer utilidades comunes**
1. Crear `src/modules/presupuestal/presupuestos/utils/formatters.ts`
2. Crear `src/modules/presupuestal/presupuestos/utils/calculosJerarquicos.ts`
3. Crear `src/modules/presupuestal/presupuestos/hooks/useRubrosDisponibilidad.ts`

### **Fase 2: Dividir componentes grandes**
1. **TablaPresupuestoDisponibilidad.tsx** → Separar en:
   - `TablaPresupuestoHeader.tsx` (~50 líneas)
   - `TablaPresupuestoBody.tsx` (~200 líneas)
   - `TablaPresupuestoFilters.tsx` (~80 líneas)
   - `TablaPresupuestoDisponibilidad.tsx` (~100 líneas)

### **Fase 3: Crear hooks reutilizables**
1. `useCalculosJerarquicos()` - Lógica de cálculos
2. `useRubrosDisponibilidad()` - Estado y carga de datos
3. `useTablaPresupuesto()` - Lógica común de tabla

---

## 📊 **INTERFACES CRÍTICAS**

### **RubroDisponibilidad**
```typescript
// INTERFACE CRÍTICA - NO MODIFICAR CAMPOS EXISTENTES
interface RubroDisponibilidad {
  id: number
  codigo_completo: string  // ← CRÍTICO: Usado para ordenamiento jerárquico
  nombre_cuenta: string
  tipo: 'A' | 'C'         // ← CRÍTICO: A=Auxiliar, C=Cuenta final
  nivel: number           // ← CRÍTICO: Usado para cálculos jerárquicos
  presupuesto_inicial: number
  presupuesto_actual: number
  valor_comprometido: number
  valor_cdps_elaborados: number
  disponible: number
  error?: string
  // Campos calculados jerárquicamente - PRESERVAR
  presupuesto_inicial_calculado?: number
  valor_comprometido_calculado?: number
  valor_cdps_elaborados_calculado?: number
  disponible_calculado?: number
}
```

---

## 🧪 **TESTING REQUERIDO**

### **Tests Obligatorios antes de cualquier cambio:**
1. **Test de cálculos jerárquicos**: Verificar que los totales se calculan correctamente
2. **Test de ordenamiento**: Asegurar que los rubros mantienen estructura jerárquica
3. **Test de filtros**: Validar que los filtros no rompen la jerarquía
4. **Test de formato de moneda**: Verificar formato colombiano correcto

### **Comando de testing:**
```bash
# Ejecutar antes y después de cualquier cambio a tablas críticas
npm run test -- --testPathPattern=presupuestos/tablas
```

---

## 📞 **CONTACTO Y ESCALACIÓN**

Si necesitas modificar alguna tabla crítica:
1. **Revisar esta documentación** completamente
2. **Crear backup** del archivo original
3. **Hacer testing exhaustivo** con datos reales
4. **Documentar cambios** en este archivo

**Recuerda**: Estas tablas manejan millones de pesos. Un error puede afectar el presupuesto de entidades públicas colombianas.