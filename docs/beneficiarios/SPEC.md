# Frontend — Especificación del módulo Beneficiarios

> Esta especificación describe los requisitos del frontend React que
> consume la API documentada en [`API.md`](./API.md).
>
> El frontend vive en `frontend/src/modules/beneficiarios/` (React 19 +
> Vite + TypeScript). La estructura actual ya incluye `components/`,
> `pages/`, `services/`, `hooks/`, `types/`, `validators/`, `styles/`
> y `__tests__/`.
>
> Este documento es la **fuente de verdad** de lo que el módulo debe
> hacer en la UI tras F3.6.x. Las funcionalidades no implementadas
> deben crearse como issues y abordarse en una fase posterior
> (`F3.7.x — Frontend Beneficiarios`).

---

## 1. Convenciones técnicas obligatorias

- **TypeScript estricto**: prohibido `any` y `as any`.
- **No `enum`**: usar union types (`'EMPLEADO' | 'PROVEEDOR' | …`).
- **`type` sobre `interface`** salvo estructuras complejas.
- **Logger** centralizado (`@/utils/logger`) en vez de `console.log`.
- **TanStack Query** con factory de keys (`beneficiariosQueryKeys`).
- **React Hook Form + Zod** para todos los formularios.
- **Axios** con `withCredentials: true`. Headers `X-Tenant-ID` y
  `X-Vigencia-Id` los inyecta el interceptor global.
- **No catálogos remotos** para los desplegables de tipos: son
  constantes definidas en `frontend/src/modules/beneficiarios/types/`.

---

## 2. Tipos TypeScript de referencia

```ts
export type TipoBeneficiario =
  | 'EMPLEADO' | 'PENSIONADO' | 'APRENDIZ'
  | 'CONTRATISTA' | 'CONSORCIO_UNION_TEMPORAL' | 'ESAL' | 'INTERVENTOR'
  | 'PROVEEDOR' | 'PERSONA_NATURAL_INDEPENDIENTE'
  | 'ENTIDAD_PUBLICA' | 'ENTIDAD_SEGURIDAD_SOCIAL' | 'ENTIDAD_FINANCIERA'
  | 'BENEFICIARIO_TRANSFERENCIA' | 'TERCERO' | 'OTRO'

export type TipoPersona = 'NATURAL' | 'JURIDICA'
export type TipoIdentificacion = 'CC' | 'NIT' | 'CE' | 'PASAPORTE' | 'TI'
export type EstadoBeneficiario = 'ACTIVO' | 'INACTIVO'

export type Beneficiario = {
  id: number
  tipo_beneficiario: TipoBeneficiario
  tipo_persona: TipoPersona
  tipo_identificacion: TipoIdentificacion
  numero_identificacion: string
  primer_nombre?: string | null
  segundo_nombre?: string | null
  primer_apellido?: string | null
  segundo_apellido?: string | null
  razon_social?: string | null
  direccion: string
  ciudad?: string | null
  departamento?: string | null
  telefono?: string | null
  email?: string | null
  cargo?: string | null
  clase_empleado?: string | null
  fecha_nacimiento?: string | null
  estado: EstadoBeneficiario
  created_at: string
  updated_at: string
  // Derivados del backend (solo lectura):
  nombre_completo: string
  puede_ser_responsable: boolean
  en_nomina: boolean
}

export type ReporteImportacion = {
  total: number
  creados: number
  omitidos: number
  errores: number
  rolled_back: boolean
  detalles: Array<{
    fila: number
    identificacion: string
    status: 'creado' | 'omitido' | 'error'
    mensaje?: string
  }>
}
```

---

## 3. Pantallas requeridas

### 3.1. Lista (`/beneficiarios`)

- Tabla paginada (TanStack Table) con columnas:
  identificación, nombre completo, tipo, persona, ciudad,
  email, teléfono, estado, acciones.
- Barra superior:
  - Botón "Nuevo".
  - Botón "Importar Excel".
  - Botón "Exportar" con menú: Todos / Solo activos / Solo
    responsables.
  - Botón "Descargar plantilla".
- Panel de filtros lateral con: tipo, persona, estado, ciudad,
  departamento, banco, fechas, toggle "Solo responsables".
- Caja de búsqueda global (search).
- Ordenamiento por encabezados de columna.
- Selector de tamaño de página (20/50/100/500).

### 3.2. Detalle / Crear / Editar (`/beneficiarios/[id]`, `/beneficiarios/nuevo`)

- Formulario unificado con React Hook Form + Zod.
- Secciones colapsables:
  1. **Identificación**: tipo de beneficiario, persona, tipo y número
     de identificación.
  2. **Datos personales / Razón social**.
  3. **Contacto**: dirección, ciudad, departamento, teléfono, email.
  4. **Empleo** (solo si EMPLEADO): cargo, clase empleado,
     fecha_nacimiento.
  5. **Datos bancarios** (opcional): banco, tipo cuenta, número.
- Validaciones lado-cliente que reflejen las del backend (NIT con
  DV, dirección ≥ 10 chars, etc.). Las validaciones de servidor
  siguen siendo la fuente de verdad.
- Botones: "Guardar", "Cancelar", y en edición: "Activar /
  Inactivar", "Eliminar".

### 3.3. Importar Excel (modal o `/beneficiarios/importar`)

- Dropzone para `.xlsx`.
- Selector de modo: **Estricto** (default) / **Tolerante**.
- Botón "Importar" → POST a `/importar_excel/?strict=<bool>`.
- Vista de resultado:
  - Tarjetas con totales (Total, Creados, Omitidos, Errores).
  - Banner rojo si `rolled_back=true`.
  - Tabla con `detalles[]` filtrable por status.
  - Botón "Descargar reporte" (genera `.csv` o `.xlsx` local).

### 3.4. Exportar

- Acción dispara `GET /exportar/?<filtros>&solo=<subset>` con
  `responseType: 'blob'` y desencadena descarga del archivo.

---

## 4. Servicios (`services/beneficiariosService.ts`)

```ts
const BASE = '/beneficiarios/beneficiarios/'

export const beneficiariosService = {
  listar(params: ListarParams): Promise<Paginated<Beneficiario>>,
  obtener(id: number): Promise<Beneficiario>,
  crear(dto: BeneficiarioCreate): Promise<Beneficiario>,
  actualizar(id: number, dto: Partial<BeneficiarioCreate>): Promise<Beneficiario>,
  eliminar(id: number): Promise<void>,
  activar(id: number): Promise<Beneficiario>,
  inactivar(id: number): Promise<Beneficiario>,
  activos(): Promise<Beneficiario[]>,
  responsables(): Promise<Beneficiario[]>,
  descargarPlantilla(): Promise<Blob>,
  importarExcel(file: File, strict: boolean): Promise<ReporteImportacion>,
  exportarExcel(params: ExportarParams): Promise<Blob>,
}
```

---

## 5. Hooks (`hooks/`)

Factory de keys obligatoria:

```ts
export const beneficiariosQueryKeys = {
  all: ['beneficiarios'] as const,
  list: (filters: ListarParams) => [...beneficiariosQueryKeys.all, 'list', filters] as const,
  detail: (id: number) => [...beneficiariosQueryKeys.all, 'detail', id] as const,
  responsables: () => [...beneficiariosQueryKeys.all, 'responsables'] as const,
  activos: () => [...beneficiariosQueryKeys.all, 'activos'] as const,
}
```

Hooks mínimos:

- `useListarBeneficiarios(filtros)` — `useQuery`, `staleTime: 5 min`,
  `placeholderData: prev`.
- `useBeneficiario(id)` — `useQuery`.
- `useCrearBeneficiario()` — `useMutation`, invalida `list` y
  `responsables`.
- `useActualizarBeneficiario()` — invalida `detail`, `list`.
- `useEliminarBeneficiario()` — invalida `list`.
- `useActivarBeneficiario()` / `useInactivarBeneficiario()` —
  invalidan `detail`, `list`, `responsables`, `activos`.
- `useResponsables()` — para selects de CDP/RP/OP/PP.
- `useImportarExcel()` — invalida `list` al finalizar.

---

## 6. Reglas de negocio que el frontend debe replicar

| Regla | Implementación cliente |
|-------|------------------------|
| NIT con DV | Validador Zod que calcule DV antes de enviar |
| `direccion ≥ 10` | Schema Zod `min(10)` |
| EMPLEADO requiere clase | Schema condicional |
| Cambio de tipo bloqueado | Capturar 400 y mostrar `relaciones` con counts |
| Eliminación bloqueada | Capturar 400 y listar `relaciones` |

> El cliente NUNCA hace cambios destructivos sin confirmar con el
> usuario (`confirm dialog` para eliminar / inactivar).

---

## 7. Manejo de errores

- Interceptor global de Axios → muestra toast con `error.detail` o
  el primer error de validación.
- En formularios: mapea errores de campo de la respuesta DRF
  (`{campo: [msg, …]}`) a `setError` de React Hook Form.
- 401 → redirige a `/login` (lo hace el interceptor global).
- 403 → toast "No tienes permiso".
- 409 (duplicado) → resaltar el campo `numero_identificacion`.

---

## 8. Estado actual del frontend (F3.6.6)

A la fecha de esta especificación, el módulo
`frontend/src/modules/beneficiarios/` contiene:

```
beneficiarios/
├── __tests__/
├── components/
├── hooks/
├── pages/
├── services/
├── styles/
├── types/
├── validators/
├── index.ts
└── README.md
```

Lo implementado y lo pendiente está fuera del alcance de F3.6.6
backend; se gestionará en la fase **F3.7 — Frontend Beneficiarios**.

> **F3.6.6 backend** solo garantiza que la **API y los contratos**
> documentados aquí son estables y testeados (146+ tests verdes).

---

## 9. Testing recomendado

- **Vitest** para hooks y servicios (mock de Axios).
- **React Testing Library** para componentes.
- **MSW** para mocks de endpoints en pruebas de integración.
- **Playwright** para E2E del flujo completo: crear → editar →
  inactivar → importar → exportar.

Cobertura objetivo (frontend): ≥ 80 % en `services/` y `hooks/`,
≥ 70 % en `components/`.

---

## 10. Definición de listo (DoD) — Frontend Beneficiarios

Una pantalla se considera "lista" cuando:

1. Consume el endpoint correspondiente de [`API.md`](./API.md) sin
   modificaciones al backend.
2. Tiene tipos derivados de los modelos en `types/`.
3. Tiene su test unitario o de integración.
4. Pasa `pnpm lint` y `pnpm build:check` sin warnings.
5. Manejo de errores cubre 400/401/403/404/409/500.
6. Accesibilidad básica: labels, roles ARIA, navegación por teclado.
7. i18n: textos visibles en español.
