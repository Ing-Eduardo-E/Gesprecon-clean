# Reporte de Movimientos y Saldos Mensuales

## Descripción

Componente para generar y visualizar reportes detallados de movimientos y saldos presupuestales, desglosados mes a mes para cada rubro seleccionado.

## Características

### 🎯 Funcionalidades Principales

1. **Filtros Avanzados**
   - Rango de fechas configurable (fecha inicio y fin obligatorias)
   - Selector múltiple de rubros con opción "Seleccionar todos"
   - Validación de fechas en tiempo real

2. **Tabla Dinámica**
   - Columnas: Rubro, Saldo Inicial
   - Por cada mes del rango: Movimientos y Saldo Final
   - Totales automáticos al pie de cada columna numérica
   - Ordenamiento por cualquier columna (ascendente/descendente)

3. **Exportación**
   - **Excel**: Descarga completa con formato
   - **PDF**: Versión imprimible optimizada
   - Impresión directa desde navegador

4. **UX Optimizada**
   - Indicadores de carga
   - Validación de formularios
   - Mensajes de error claros
   - Responsive design

## Uso

### Importación

```typescript
import ReporteMovimientosMensuales from '@/modules/presupuestal/reportes/components/ReporteMovimientosMensuales'
// o desde el index
import { ReporteMovimientosMensuales } from '@/modules/presupuestal/reportes/components'
```

### Implementación Básica

```tsx
export default function MiPagina() {
  return (
    <div className="container mx-auto py-6">
      <ReporteMovimientosMensuales />
    </div>
  )
}
```

## Estructura de Datos

### Tipos TypeScript

```typescript
interface MovimientoMensual {
  mes: number // 1-12
  nombre_mes: string // "Enero", "Febrero", etc.
  movimientos: number // Total movimientos del mes
  saldo_final: number // Saldo al final del mes
}

interface RubroMovimientosMensuales {
  id: number
  codigo: string
  nombre: string
  nivel: number
  tipo: 'A' | 'C'
  saldo_inicial: number
  movimientos_por_mes: MovimientoMensual[]
  saldo_final_periodo: number
}

interface ReporteMovimientosMensuales {
  titulo: string
  subtitulo: string
  fecha_inicio: string
  fecha_fin: string
  vigencia: number
  rubros: RubroMovimientosMensuales[]
  totales: TotalesMovimientosMensuales
}
```

## API Backend

### Endpoint Principal

```
GET /api/presupuestal/reportes/movimientos-mensuales/
```

**Parámetros:**
- `vigencia` (requerido): Año fiscal
- `fecha_inicio` (requerido): YYYY-MM-DD
- `fecha_fin` (requerido): YYYY-MM-DD
- `rubros` (opcional): IDs de rubros separados por coma (ej: "1,5,8")

**Respuesta:**
```json
{
  "titulo": "Reporte de Movimientos y Saldos Mensuales",
  "vigencia": 2025,
  "fecha_inicio": "2025-01-01",
  "fecha_fin": "2025-06-30",
  "rubros": [...],
  "totales": {...}
}
```

### Endpoints de Exportación

```
GET /api/presupuestal/reportes/movimientos-mensuales/exportar-excel/
GET /api/presupuestal/reportes/movimientos-mensuales/exportar-pdf/
```

Mismos parámetros que el endpoint principal.

## Componentes UI Utilizados

- `Card`, `CardContent`, `CardHeader`, `CardTitle`, `CardDescription` - Contenedores
- `Button` - Acciones (generar, exportar, ordenar)
- `Input` - Campos de fecha
- `Checkbox` - Selector de rubros
- Iconos de `lucide-react`: Calendar, Filter, RefreshCw, etc.

## Estilos y Diseño

### Paleta de Colores

- **Encabezados**: slate-700 (fondo), white (texto)
- **Movimientos**: blue-50 (fondo), blue-700 (positivos)
- **Saldos**: green-50 (fondo), green-700 (positivos), red-700 (negativos)
- **Totales**: slate-100 (fondo)
- **Saldo Final**: indigo-50 (fondo), indigo-700 (texto)

### Tamaños de Fuente

- Tabla principal: `text-[11px]`
- Impresión: `text-[9px]` (modo print)
- Sub-encabezados: `text-[9px]`

## Funciones de Formato

```typescript
formatCurrency(value: number): string
// Ejemplo: 1500000 → "$1.500.000,00"

formatCurrencyCompact(value: number): string
// Ejemplo: 1500000 → "1.500.000,00"
```

## Estados del Componente

| Estado | Tipo | Descripción |
|--------|------|-------------|
| `reporte` | `ReporteMovimientosMensuales \| null` | Datos del reporte |
| `rubrosDisponibles` | `RubroPresupuestal[]` | Lista de rubros para filtrar |
| `cargando` | `boolean` | Indicador de carga |
| `cargandoRubros` | `boolean` | Indicador de carga de rubros |
| `error` | `string \| null` | Mensaje de error |
| `exportando` | `'csv' \| 'pdf' \| null` | Estado de exportación |
| `fechaInicio` | `string` | Fecha inicio (YYYY-MM-DD) |
| `fechaFin` | `string` | Fecha fin (YYYY-MM-DD) |
| `rubrosSeleccionados` | `number[]` | IDs de rubros seleccionados |
| `todosMarcados` | `boolean` | Estado de "seleccionar todos" |
| `columnaOrden` | `OrdenColumna` | Columna actualmente ordenada |
| `direccionOrden` | `'asc' \| 'desc'` | Dirección del ordenamiento |

## Eventos y Acciones

### Filtros
- `cargarRubrosDisponibles()`: Carga lista de rubros de la BD
- `toggleTodosRubros()`: Selecciona/deselecciona todos
- `toggleRubro(id)`: Toggle individual de rubro
- `cargarReporte()`: Genera el reporte con filtros aplicados

### Ordenamiento
- `cambiarOrden(columna)`: Cambia ordenamiento de tabla
- `rubrosOrdenados` (computed): Lista ordenada según criterios

### Exportación
- `exportarExcel()`: Descarga archivo Excel
- `exportarPDF()`: Descarga archivo PDF
- `window.print()`: Impresión directa

## Validaciones

### Validación de Filtros

```typescript
const filtrosValidos = useMemo(() => {
  if (!fechaInicio || !fechaFin) return false
  if (new Date(fechaInicio) > new Date(fechaFin)) return false
  return true
}, [fechaInicio, fechaFin])
```

### Mensajes de Error

- "Por favor complete los filtros correctamente"
- "Error al cargar rubros disponibles"
- "Error al cargar el reporte"
- "Error al exportar a Excel/PDF"

## Responsive Design

- Grid de filtros: `md:grid-cols-2` (2 columnas en pantallas medianas+)
- Scroll horizontal en tabla: `overflow-x-auto`
- Altura máxima del selector de rubros: `max-h-48`
- Impresión: Modo landscape con márgenes reducidos

## Integración con Contexto

```typescript
const { vigenciaActual } = useVigenciaContext()
```

El componente obtiene automáticamente la vigencia fiscal actual del contexto global de la aplicación.

## Mejores Prácticas

1. **Performance**: Usa `useMemo` para cálculos costosos (ordenamiento, validaciones)
2. **Accesibilidad**: Labels claros, indicadores visuales de estado
3. **UX**: Feedback inmediato en todas las acciones
4. **Manejo de Errores**: Try-catch en todas las operaciones asíncronas
5. **Estado**: Minimiza re-renders innecesarios
6. **Código Limpio**: Funciones pequeñas y bien nombradas

## Dependencias

```json
{
  "react": "^18.x",
  "lucide-react": "^0.x",
  "sonner": "^1.x"
}
```

## Roadmap / Mejoras Futuras

- [ ] Agregar gráficos de línea para visualizar tendencias
- [ ] Exportación a CSV adicional
- [ ] Filtro por tipo de movimiento (adiciones/reducciones)
- [ ] Comparación entre períodos
- [ ] Búsqueda rápida de rubros
- [ ] Guardado de filtros favoritos
- [ ] Modo oscuro

## Soporte

Para problemas o preguntas, contacta al equipo de desarrollo o revisa la documentación completa del sistema.

---

**Versión**: 1.0.0  
**Última actualización**: Diciembre 2025  
**Autor**: Sistema Gesprecon
