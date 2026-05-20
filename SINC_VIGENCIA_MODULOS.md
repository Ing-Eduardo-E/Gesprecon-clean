# Prompt: Sincronización de módulos con VigenciaContext (GESPRECON)

## Contexto del sistema
GESPRECON es un sistema multi-tenant de gestión presupuestal y contable para entidades públicas colombianas. 
La aplicación tiene un sistema de **vigencias fiscales** (años contables: 2024, 2025, 2026...) gestionado 
globalmente por `VigenciaContext`. TODOS los módulos deben estar **anclados** a esta vigencia activa.

## Regla fundamental de sincronización

> **Todo módulo que maneje datos por año DEBE obtener el año exclusivamente desde `VigenciaContext`.  
> Ningún módulo puede permitir que el usuario navegue libremente entre años.**

---

## API del VigenciaContext

`	sx
// frontend/src/contexts/VigenciaContext.tsx
const { 
  vigenciaActual,  // Vigencia | null — la vigencia fiscal seleccionada globalmente
  vigencias,       // Vigencia[] — todas las vigencias de la empresa
  modoConsulta,    // boolean — true cuando el usuario consulta una vigencia distinta a la activa
  cambiarVigencia, // (vigenciaId: number) => void
} = useVigenciaContext();

// Tipo Vigencia:
interface Vigencia {
  id: number;
  anio: number;             // El año de la vigencia: 2025, 2026, etc.
  estado: 'ABIERTA' | 'FUTURA' | 'CERRADA';
  es_actual: boolean;       // La vigencia oficial activa de la empresa
}
`

---

## Patrón obligatorio para módulos con datos por año

### 1. Año activo — SIEMPRE desde vigenciaActual

`	sx
// ✅ CORRECTO — El año lo controla la vigencia global
const { vigenciaActual, modoConsulta } = useVigenciaContext();
const activeAnio = vigenciaActual?.anio ?? null;
const selected = dataList.find((item) => item.anio === activeAnio);

// ❌ INCORRECTO — No usar estado local para navegar entre años
const [selectedAnio, setSelectedAnio] = useState<number | null>(null); // PROHIBIDO
const activeAnio = selectedAnio ?? vigenciaActual?.anio; // PROHIBIDO
`

### 2. Visualización del año activo — Badge, NO selector

`	sx
// ✅ CORRECTO — Mostrar indicador, no selector interactivo
<div className="flex items-center gap-2">
  <span className="px-3 py-1 rounded-full text-sm font-medium bg-blue-600 text-white">
    {activeAnio}
  </span>
  {modoConsulta && (
    <span className="text-xs text-amber-700 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded-full">
      Solo lectura
    </span>
  )}
</div>

// ❌ INCORRECTO — Botones que permiten cambiar de año
{dataList.map((item) => (
  <button onClick={() => setSelectedAnio(item.anio)}>  {/* PROHIBIDO */}
    {item.anio}
  </button>
))}
`

### 3. Edición — Solo en vigencia activa

`	sx
// ✅ CORRECTO — Guard de modoConsulta antes de mostrar controles de edición
{selected && !editMode && !modoConsulta && (
  <Button onClick={() => handleEdit(selected)}>
    Editar valores
  </Button>
)}

// Si es modoConsulta, mostrar indicador visual
{modoConsulta && <Badge>Solo lectura (vigencia histórica)</Badge>}
`

### 4. Tabla histórica — Solo consulta, rows NO clickeables

`	sx
// ✅ CORRECTO — Filas informativas, sin navegación
{dataList.map((item) => (
  <TableRow 
    key={item.anio}
    className={item.anio === activeAnio ? 'bg-blue-50/60' : ''}
    // Sin onClick, sin cursor-pointer
  >
    <TableCell>{item.anio}</TableCell>
    ...
  </TableRow>
))}

// ❌ INCORRECTO — Filas que cambian el año activo
<TableRow onClick={() => setSelectedAnio(item.anio)} className="cursor-pointer"> {/* PROHIBIDO */}
`

### 5. Creación de datos del año siguiente — Con guards

`	sx
// ✅ CORRECTO — Múltiples condiciones de seguridad
const nextAnio = (vigenciaActual?.anio ?? new Date().getFullYear()) + 1;
const nextAnioExiste = dataList.some((item) => item.anio === nextAnio);
const esDiciembre = new Date().getMonth() === 11;
const vigenciaNextAnioExiste = vigencias.some((v) => v.anio === nextAnio);

// Solo crear si:
// 1. No estamos en modoConsulta (vigencia histórica)
// 2. Es diciembre (preparación del ejercicio siguiente)
// 3. La vigencia fiscal del año siguiente ya fue creada por el admin
// 4. Los datos del año siguiente aún no existen
const puedeCrear = !modoConsulta && esDiciembre && vigenciaNextAnioExiste && !nextAnioExiste;
`

---

## Checklist de sincronización vigencia para nuevos módulos

Al implementar un módulo con datos organizados por año:

- [ ] Importar `useVigenciaContext` y destructurar `vigenciaActual`, `modoConsulta`, `vigencias`
- [ ] `activeAnio = vigenciaActual?.anio ?? null` — sin fallbacks a otros estados locales
- [ ] No crear estado `selectedAnio` — el año lo controla la vigencia global
- [ ] Selector de año → reemplazar por Badge indicador (no interactivo)
- [ ] Botón editar/guardar → envuelto en `!modoConsulta`
- [ ] Tabla histórica → rows sin `onClick`, sin `cursor-pointer`
- [ ] Creación año siguiente → verificar `!modoConsulta && esDiciembre && vigenciaNextAnioExiste`
- [ ] Estado vacío → cuando `vigenciaActual` existe pero no hay datos para ese año, mostrar mensaje explicativo

---

## Módulos que ya implementan este patrón

| Módulo | Archivo | Estado |
|--------|---------|--------|
| Nómina → Parámetros Legales | `ConfiguracionNominaPage.tsx > ParametrosLegalesTab` | ✅ Sincronizado |

---

## Referencias de código

- `VigenciaContext`: `frontend/src/contexts/VigenciaContext.tsx`
- `useVigenciaContext()`: hook exportado del mismo contexto
- Tipo `Vigencia`: `frontend/src/contexts/VigenciaContext.tsx`
