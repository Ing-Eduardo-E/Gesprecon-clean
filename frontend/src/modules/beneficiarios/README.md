# Módulo de Beneficiarios - Frontend

Sistema de gestión de beneficiarios de recursos públicos (proveedores, contratistas, empleados, responsables de documentos).

## 📦 Módulo Independiente

Este módulo está diseñado para ser **independiente y reutilizable** por otros módulos del sistema:

- ✅ **Presupuestal**: Seleccionar responsables de CDPs, RPs, Obligaciones
- ✅ **Contable**: Seleccionar terceros para movimientos contables
- ✅ **Contratación**: Gestionar proveedores y contratistas

## 🚀 Instalación / Importación

Todas las exportaciones están centralizadas en el barrel export principal:

```typescript
import {
  // Types
  Beneficiario,
  BeneficiarioCreate,
  TipoBeneficiario,
  EstadoBeneficiario,

  // Service
  beneficiariosService,

  // Hooks (React Query)
  useListarBeneficiarios,
  useListarResponsables,
  useCrearBeneficiario,

  // Components
  SelectorBeneficiario,
  TarjetaBeneficiario,
  FormularioBeneficiario,
  ListaBeneficiarios
} from '@/modules/beneficiarios'
```

## 📖 Componentes Disponibles

### 1. `SelectorBeneficiario`

Selector/Combobox para seleccionar beneficiarios con búsqueda.

**Props:**
- `value`: Beneficiario seleccionado
- `onChange`: Callback de cambio
- `label`: Etiqueta del campo
- `soloResponsables`: Filtrar solo empleados/funcionarios públicos
- `tiposBeneficiario`: Filtrar por tipos específicos
- `required`: Campo obligatorio
- `disabled`: Deshabilitar selector

**Ejemplo - Seleccionar responsable de CDP:**
```tsx
import { SelectorBeneficiario } from '@/modules/beneficiarios'

function FormularioCDP() {
  const [responsable, setResponsable] = useState<Beneficiario | null>(null)

  return (
    <SelectorBeneficiario
      value={responsable}
      onChange={setResponsable}
      label="Responsable del Presupuesto"
      soloResponsables={true}
      required={true}
    />
  )
}
```

**Ejemplo - Seleccionar proveedor en contratación:**
```tsx
import { SelectorBeneficiario, TipoBeneficiario } from '@/modules/beneficiarios'

function FormularioContrato() {
  const [proveedor, setProveedor] = useState<Beneficiario | null>(null)

  return (
    <SelectorBeneficiario
      value={proveedor}
      onChange={setProveedor}
      label="Proveedor del Contrato"
      tiposBeneficiario={[TipoBeneficiario.PROVEEDOR, TipoBeneficiario.CONTRATISTA]}
      required={true}
    />
  )
}
```

### 2. `TarjetaBeneficiario`

Tarjeta para mostrar información completa de un beneficiario.

**Props:**
- `beneficiario`: Beneficiario a mostrar
- `mostrarAcciones`: Mostrar botones de editar/eliminar
- `onEditar`: Callback para editar
- `onEliminar`: Callback para eliminar
- `onCambiarEstado`: Callback para activar/inactivar
- `modo`: `'completo'` o `'resumido'`

**Ejemplo:**
```tsx
import { TarjetaBeneficiario } from '@/modules/beneficiarios'

function DetalleContrato({ contrato }) {
  return (
    <div>
      <h3>Proveedor del Contrato</h3>
      <TarjetaBeneficiario
        beneficiario={contrato.proveedor}
        modo="resumido"
      />
    </div>
  )
}
```

### 3. `FormularioBeneficiario` (TODO)

Formulario completo para crear/editar beneficiarios con validación Zod.

### 4. `ListaBeneficiarios` (TODO)

Tabla con filtros, búsqueda y paginación para gestionar beneficiarios.

## 🔧 Hooks Disponibles

### Queries (Lectura)

#### `useListarBeneficiarios(filtros?)`

Lista beneficiarios con filtros opcionales.

```typescript
import { useListarBeneficiarios } from '@/modules/beneficiarios'

function ListaProveedores() {
  const { data: proveedores, isLoading, error } = useListarBeneficiarios({
    tipo_beneficiario: TipoBeneficiario.PROVEEDOR,
    estado: EstadoBeneficiario.ACTIVO,
    search: 'Juan'
  })

  if (isLoading) return <div>Cargando...</div>
  if (error) return <div>Error: {error.message}</div>

  return (
    <ul>
      {proveedores?.map(p => (
        <li key={p.id}>{p.nombre_completo}</li>
      ))}
    </ul>
  )
}
```

#### `useListarResponsables()`

Lista solo beneficiarios que pueden ser responsables de documentos (EMPLEADO, FUNCIONARIO_PUBLICO activos).

```typescript
import { useListarResponsables } from '@/modules/beneficiarios'

function SelectorResponsablePresupuesto() {
  const { data: responsables, isLoading } = useListarResponsables()

  return (
    <select>
      {responsables?.map(r => (
        <option key={r.id} value={r.id}>
          {r.nombre_completo} - {r.cargo}
        </option>
      ))}
    </select>
  )
}
```

#### `useObtenerBeneficiario(id, enabled?)`

Obtiene detalles de un beneficiario específico.

```typescript
import { useObtenerBeneficiario } from '@/modules/beneficiarios'

function DetalleBeneficiario({ beneficiarioId }) {
  const { data: beneficiario, isLoading } = useObtenerBeneficiario(beneficiarioId)

  if (isLoading) return <div>Cargando...</div>

  return <TarjetaBeneficiario beneficiario={beneficiario} />
}
```

### Mutations (Escritura)

#### `useCrearBeneficiario()`

Crea un nuevo beneficiario.

```typescript
import { useCrearBeneficiario, TipoBeneficiario, TipoPersona } from '@/modules/beneficiarios'

function FormularioNuevoProveedor() {
  const { mutate: crear, isPending } = useCrearBeneficiario()

  const handleSubmit = (datos) => {
    crear({
      tipo_beneficiario: TipoBeneficiario.PROVEEDOR,
      tipo_persona: TipoPersona.JURIDICA,
      tipo_identificacion: 'NIT',
      numero_identificacion: '900123456-7',
      razon_social: 'ACME Corp',
      direccion: 'Calle 123 #45-67',  // OBLIGATORIO
      email: 'contacto@acme.com',
      telefono: '3001234567'
    })
  }

  return <form onSubmit={handleSubmit}>...</form>
}
```

#### Otros hooks disponibles:

- `useActualizarBeneficiario()` - Actualizar beneficiario (PUT)
- `useActualizarParcialBeneficiario()` - Actualización parcial (PATCH)
- `useEliminarBeneficiario()` - Eliminar beneficiario
- `useActivarBeneficiario()` - Activar beneficiario inactivo
- `useInactivarBeneficiario()` - Inactivar beneficiario

## 🌐 Service API

Si necesitas hacer llamadas directas a la API sin React Query:

```typescript
import { beneficiariosService } from '@/modules/beneficiarios'

// Listar con filtros
const beneficiarios = await beneficiariosService.listar({
  search: 'Juan',
  tipo_beneficiario: TipoBeneficiario.EMPLEADO
})

// Crear nuevo
const nuevo = await beneficiariosService.crear({
  tipo_beneficiario: TipoBeneficiario.PROVEEDOR,
  tipo_persona: TipoPersona.NATURAL,
  tipo_identificacion: 'CC',
  numero_identificacion: '1234567890',
  primer_nombre: 'Juan',
  primer_apellido: 'Pérez',
  direccion: 'Calle 1 #2-3'  // OBLIGATORIO
})

// Actualizar
const actualizado = await beneficiariosService.actualizar(beneficiarioId, {
  telefono: '3001234567'
})
```

## 📚 Types Disponibles

### Enums

```typescript
// Tipos de beneficiario
TipoBeneficiario.PROVEEDOR
TipoBeneficiario.CONTRATISTA
TipoBeneficiario.EMPLEADO
TipoBeneficiario.FUNCIONARIO_PUBLICO
TipoBeneficiario.PENSIONADO
TipoBeneficiario.BENEFICIARIO_SOCIAL
TipoBeneficiario.ENTIDAD
TipoBeneficiario.HONORARIOS
TipoBeneficiario.OTRO

// Tipo de persona
TipoPersona.NATURAL
TipoPersona.JURIDICA

// Tipo de identificación
TipoIdentificacion.CC
TipoIdentificacion.NIT
TipoIdentificacion.CE
TipoIdentificacion.TI
TipoIdentificacion.PAS

// Estados
EstadoBeneficiario.ACTIVO
EstadoBeneficiario.INACTIVO
```

### Labels para UI

```typescript
import { TipoBeneficiarioLabels } from '@/modules/beneficiarios'

TipoBeneficiarioLabels[TipoBeneficiario.PROVEEDOR]  // "Proveedor"
TipoBeneficiarioLabels[TipoBeneficiario.FUNCIONARIO_PUBLICO]  // "Funcionario Público"
```

## ⚠️ Campo Obligatorio: `direccion`

El campo `direccion` es **OBLIGATORIO** en todos los beneficiarios. Validaciones:
- Mínimo 10 caracteres
- No puede estar vacío
- Se convierte automáticamente a MAYÚSCULAS en el backend

## 🎯 Casos de Uso por Módulo

### Módulo Presupuestal

```typescript
// Seleccionar responsable de CDP
import { SelectorBeneficiario } from '@/modules/beneficiarios'

<SelectorBeneficiario
  value={formData.responsable_presupuesto}
  onChange={(b) => updateField('responsable_presupuesto', b)}
  label="Responsable del Presupuesto"
  soloResponsables={true}
  required={true}
/>

// Snapshot de responsable (inmutabilidad histórica)
const snapshot = {
  responsable_presupuesto: beneficiario.nombre_completo,
  cargo_responsable: beneficiario.cargo,
  // FK opcional para trazabilidad
  responsable_presupuesto_beneficiario_id: beneficiario.id
}
```

### Módulo Contable (Futuro)

```typescript
// Seleccionar tercero en movimiento contable
import { SelectorBeneficiario } from '@/modules/beneficiarios'

<SelectorBeneficiario
  value={formData.tercero}
  onChange={(b) => setFormData({...formData, tercero: b})}
  label="Tercero"
  required={true}
/>
```

### Módulo Contratación (Futuro)

```typescript
// Gestionar proveedores
import {
  ListaBeneficiarios,
  FormularioBeneficiario,
  TipoBeneficiario
} from '@/modules/beneficiarios'

<ListaBeneficiarios
  filtrosIniciales={{
    tipo_beneficiario: TipoBeneficiario.PROVEEDOR
  }}
  onCrear={() => setMostrarForm(true)}
  onEditar={(b) => setEditar(b)}
/>
```

## 🔒 Multi-tenant

El módulo respeta automáticamente el tenant (empresa) del usuario autenticado. Todos los endpoints filtran por `empresa_id` del usuario.

## 📞 Soporte

Para dudas o mejoras al módulo, consultar:
- Backend: `backend/apps/beneficiarios/README.md`
- Endpoints: `/api/beneficiarios/`
