# Módulo de Gestión de Empresas

Sistema GESPRECON - Clean Architecture

## 📋 Descripción

Módulo para gestionar la información de empresas en el sistema GESPRECON. Permite visualizar, actualizar y gestionar datos empresariales siguiendo principios de Clean Architecture y SOLID.

## 🏗️ Arquitectura

Este módulo sigue **Clean Architecture** con separación clara de capas:

```
gestion-empresas/
├── types/              # Contratos e interfaces (Type Layer)
├── domain/             # Lógica de negocio (Domain Layer)
│   ├── entities/       # Entidades de dominio
│   ├── validators/     # Validaciones de negocio
│   └── mappers/        # Transformaciones entre capas
├── services/           # Comunicación con API (Infrastructure Layer)
├── hooks/              # Hooks de React (Application Layer)
├── context/            # Estado global (Application Layer)
├── components/         # Componentes reutilizables (Presentation Layer)
└── pages/              # Páginas principales (Presentation Layer)
```

## 📊 Capas y Responsabilidades

### 1. Types Layer (`types/`)
**Responsabilidad**: Definir contratos e interfaces del módulo.

- `empresa.types.ts`: Interfaces, enums, DTOs y type guards

**Principio**: Interface Segregation (interfaces específicas por caso de uso)

### 2. Domain Layer (`domain/`)
**Responsabilidad**: Lógica de negocio pura, independiente de frameworks.

#### Entities (`domain/entities/`)
- `Empresa.entity.ts`: Entidad de dominio con métodos de negocio
  - `isActive()`, `canBeEdited()`, `getDisplayName()`, etc.
  - Inmutabilidad y encapsulación

#### Validators (`domain/validators/`)
- `empresa.validators.ts`: Validaciones con Zod
  - **Strategy Pattern**: Validaciones diferenciadas por tipo (Pública/Privada)
  - Reglas de negocio específicas (ej: emails .gov.co para entidades públicas)

#### Mappers (`domain/mappers/`)
- `empresa.mapper.ts`: Transformaciones entre capas
  - API ↔ Domain
  - Domain ↔ Forms
  - Sanitización de datos

**Principios**: Single Responsibility, Open/Closed, Strategy Pattern

### 3. Infrastructure Layer (`services/`)
**Responsabilidad**: Comunicación con servicios externos (API).

- `empresa.service.ts`: Cliente HTTP para API de empresas
  - Implementa `IEmpresaService`
  - Manejo robusto de errores (401, 403, empresa inactiva)
  - Autenticación con JWT

**Principio**: Dependency Inversion (implementa abstracciones)

### 4. Application Layer (`hooks/`, `context/`)
**Responsabilidad**: Orquestar casos de uso y gestionar estado.

#### Hooks
- `useEmpresa.ts`: Hook principal para obtener datos
  - Auto-carga, revalidación, caching
  - Estados de loading/error

#### Context
- `EmpresaContext.tsx`: Estado global del módulo
  - Provee datos y acciones a componentes
  - Evita prop drilling

**Principios**: Single Responsibility, Separation of Concerns

### 5. Presentation Layer (`components/`, `pages/`)
**Responsabilidad**: Interfaz de usuario y presentación.

#### Components
- `EmpresaCard.tsx`: Tarjeta visual de empresa
  - Presentational component
  - Muestra logo, badges, información de contacto

#### Pages
- `EmpresaManagement.tsx`: Página principal del módulo
  - Container component
  - Orquesta componentes hijos

**Principio**: Single Responsibility, Composition

## 🎯 Principios SOLID Aplicados

### S - Single Responsibility
Cada archivo/clase tiene una única razón de cambio:
- `useEmpresa`: Solo obtener datos
- `empresa.service`: Solo comunicación API
- `empresa.validators`: Solo validaciones

### O - Open/Closed
Extensible sin modificar código:
- `ValidationStrategyFactory`: Agregar nuevos tipos sin modificar existentes
- Interfaces permiten nuevas implementaciones

### L - Liskov Substitution
Implementaciones intercambiables:
- `IEmpresaService` puede ser `EmpresaApiService` o `EmpresaMockService`
- Útil para testing

### I - Interface Segregation
Interfaces específicas por caso de uso:
- `IEmpresaReader`: Solo lectura
- `IEmpresaWriter`: Solo escritura
- `IEmpresaService`: Combina ambas

### D - Dependency Inversion
Dependencias de abstracciones, no implementaciones:
- Hooks reciben servicios como parámetros (inyección)
- Permite testing y flexibilidad

## 🔧 Uso

### Caso de Uso 1: Mostrar información de empresa

```tsx
import { EmpresaProvider, EmpresaCard, useEmpresaContext } from '@/modules/gestion-empresas'

function MyPage() {
  return (
    <EmpresaProvider>
      <EmpresaContent />
    </EmpresaProvider>
  )
}

function EmpresaContent() {
  const { empresa, loading, error } = useEmpresaContext()

  if (loading) return <Loading />
  if (error) return <Error message={error} />
  if (!empresa) return null

  return <EmpresaCard empresa={empresa} detailed={true} />
}
```

### Caso de Uso 2: Actualizar empresa

```tsx
function EditEmpresa() {
  const { updateEmpresa, empresa } = useEmpresaContext()

  const handleUpdate = async (data) => {
    try {
      await updateEmpresa({
        nombre: data.nombre,
        email: data.email
      })
      toast.success('Empresa actualizada')
    } catch (error) {
      toast.error(error.message)
    }
  }

  return <Form onSubmit={handleUpdate} />
}
```

### Caso de Uso 3: Validación con Strategy Pattern

```tsx
import { ValidationStrategyFactory, validateCreateEmpresa } from '@/modules/gestion-empresas'

function MyForm() {
  const handleSubmit = (data) => {
    // Validación automática según tipo de empresa
    const result = validateCreateEmpresa(data)

    if (!result.isValid) {
      console.error(result.errors)
      return
    }

    // Procesar datos válidos
  }
}
```

## 📁 Estructura de Archivos

```
gestion-empresas/
├── components/
│   └── EmpresaCard.tsx                    # 180 líneas
├── context/
│   └── EmpresaContext.tsx                 # 195 líneas
├── domain/
│   ├── entities/
│   │   └── Empresa.entity.ts              # 270 líneas
│   ├── mappers/
│   │   └── empresa.mapper.ts              # 250 líneas
│   └── validators/
│       └── empresa.validators.ts          # 380 líneas
├── hooks/
│   └── useEmpresa.ts                      # 190 líneas
├── pages/
│   └── EmpresaManagement.tsx              # 240 líneas
├── services/
│   └── empresa.service.ts                 # 280 líneas
├── types/
│   └── empresa.types.ts                   # 240 líneas
├── index.ts                                # 90 líneas
└── README.md                               # Este archivo
```

**Total**: ~2,300 líneas en 10 archivos
**Promedio**: ~230 líneas por archivo (cumple <400 líneas)

## 🚀 Integración con Dashboard

El módulo se integra con el Dashboard mediante:

1. **Navegación**: `DashboardSidebar` → Configuración → Empresa
2. **Vista**: `setCurrentView('gestion-empresa')`
3. **Renderizado**: `DashboardLayout` renderiza `<EmpresaManagement />`

## 🧪 Testing

Ejemplos de testing por capa:

### Domain Layer
```typescript
describe('EmpresaEntity', () => {
  it('debe identificar empresa pública', () => {
    const empresa = EmpresaEntity.fromPlainObject({ tipo: 'PUBLICA', ... })
    expect(empresa.isPublica()).toBe(true)
  })
})
```

### Validators
```typescript
describe('ValidationStrategy', () => {
  it('debe validar email .gov.co para entidades públicas', () => {
    const result = validateCreateEmpresa({
      tipo: 'PUBLICA',
      email: 'contacto@ejemplo.com'
    })
    expect(result.isValid).toBe(false)
  })
})
```

### Services (con mock)
```typescript
describe('EmpresaService', () => {
  it('debe obtener empresa desde API', async () => {
    const mockService = new EmpresaMockService()
    const empresa = await mockService.getEmpresa()
    expect(empresa).toBeDefined()
  })
})
```

## 📝 Próximas Fases

- **Fase 5**: Formularios de edición
  - `useEmpresaForm.ts`
  - `EmpresaForm.tsx`

- **Fase 6**: Features avanzadas
  - `useLogoUpload.ts` + `LogoUploader.tsx`
  - `useEmpresaStats.ts` + `EmpresaStats.tsx`

## 🎨 Patrones de Diseño

1. **Strategy Pattern**: Validaciones diferenciadas
2. **Factory Pattern**: Creación de estrategias de validación
3. **Provider Pattern**: Context para estado global
4. **Repository Pattern**: Servicios de API
5. **Mapper Pattern**: Transformaciones entre capas

## 📚 Referencias

- [Clean Architecture - Robert C. Martin](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
- [SOLID Principles](https://en.wikipedia.org/wiki/SOLID)
- [React Hooks Best Practices](https://react.dev/reference/react)
- [Zod - TypeScript-first schema validation](https://zod.dev/)

---

**Sistema GESPRECON** - Gestión Presupuestal Confiable
Módulo desarrollado siguiendo Clean Architecture y principios SOLID
