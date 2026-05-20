# CLAUDE.md — Gesprecon

> Actualizado con auditoría multi-rol el 2026-04-29 (seguridad + lógica + rendimiento + mantenibilidad).
> Ejecutar `/init enriquecido` para actualizar cuando cambien módulos principales.

## Resumen ejecutivo

**GESPRECON** (Gestión Presupuestal y Contable) es un sistema integral enterprise-grade para entidades públicas colombianas. Implementa normativas del Ministerio de Hacienda (Decreto 111/1996), Ley 80/1993 (contratación) y normativa DIAN (nómina electrónica) en un stack moderno Django + React.

- **Multi-tenant** por `empresa_id` (row-level isolation)
- **Ciclo presupuestal completo**: CDP → RP → OP → PP
- **389 modelos** distribuidos en 13 apps Django
- **14 módulos frontend** correspondientes a cada app backend
- **Nómina electrónica DIAN** con SOAP/XML firmado

---

## Stack técnico

### Backend
- **Framework**: Django 5.2.5 + Django REST Framework 3.16.1
- **Base de datos**: PostgreSQL (producción) / SQLite (desarrollo)
- **Python**: 3.11+ (pyrightconfig: 3.13)
- **Autenticación**: djangorestframework-simplejwt 5.5.1 con HttpOnly cookies
- **Arquitectura**: DDD (Domain Driven Design) + Clean Architecture

**Dependencias backend clave:**

| Categoría | Paquete | Versión |
|-----------|---------|---------|
| Auth | djangorestframework-simplejwt | 5.5.1 |
| CORS | django-cors-headers | 4.7.0 |
| Filtros | django-filter | 25.1 |
| API Docs | drf-spectacular | 0.28.0 |
| PostgreSQL | psycopg2-binary | 2.9.11 |
| Cache | django-redis + redis | 6.0.0 + 7.1.0 |
| PDF | weasyprint + pdfkit | 67.0 + 1.0.0 |
| Excel | openpyxl + pandas | 3.1.5 + 2.3.2 |
| SOAP/DIAN | zeep + signxml | 4.3.2 + 4.4.0 |
| AI | google-genai | >=1.66,<2.0 |
| Server | gunicorn + whitenoise | 23.0.0 + 6.11.0 |

### Frontend
- **Framework**: React 19.2.3 + TypeScript 5.9.3
- **Build**: Vite 7.2.2
- **Routing**: React Router DOM 7.9.6
- **UI**: TailwindCSS 4.1.17 + Radix UI (20+ paquetes) / shadcn/ui
- **Estado servidor**: TanStack Query 5.90.10
- **Tablas**: TanStack Table 8.21.3
- **Formularios**: React Hook Form 7.66.1 + Zod 4.1.12
- **HTTP**: Axios 1.13.2 (con interceptores de cookies/tenant/vigencia)
- **Iconos**: lucide-react 0.542.0
- **Gráficas**: recharts 3.5.0
- **Testing**: Vitest 4.0.10 + Playwright 1.56.1

---

## Estructura del proyecto

```
Gesprecon/
├── backend/
│   ├── config/
│   │   ├── settings.py              # Configuración principal Django
│   │   ├── settings_test.py         # Settings para tests
│   │   ├── urls.py                  # URL routing principal
│   │   ├── exception_handler.py     # Custom exception handling
│   │   └── pagination.py            # FlexiblePageNumberPagination
│   │
│   ├── apps/
│   │   ├── autenticacion/           # JWT, roles, 15 niveles de permisos
│   │   ├── comun/                   # Multi-tenant core, festivos, días hábiles
│   │   │   ├── models/empresa.py    # ← tenant principal (empresa_id)
│   │   │   ├── middleware/tenant_middleware.py
│   │   │   ├── utils/festivos_colombianos.py   # Ley 51/1983
│   │   │   ├── utils/dias_laborales.py
│   │   │   └── validators/fecha_habil_validator.py
│   │   ├── presupuestal/            # CDP→RP→OP→PP (90 modelos)
│   │   ├── nomina/                  # Nómina DIAN SOAP/XML (160 modelos)
│   │   ├── contabilidad/            # NICSP/CGN (83 modelos)
│   │   ├── contratacion/            # Ley 80/1993, 27+ docs (26 modelos)
│   │   ├── comercial/               # Facturación y recaudos (55 modelos)
│   │   ├── beneficiarios/           # Terceros centralizados (6 modelos)
│   │   ├── centros_costos/          # Centros de costo (11 modelos)
│   │   ├── deudores/                # Gestión de cartera (7 modelos)
│   │   ├── gestion_usuarios/        # Admin de usuarios (3 modelos)
│   │   ├── configuracion/           # Parámetros del sistema (11 modelos)
│   │   └── superadmin/              # Superadministrador
│   │
│   ├── manage.py
│   ├── requirements.txt             # 139 dependencias
│   └── Dockerfile                   # Multi-stage: Node 22 + Python 3.13 slim
│
└── frontend/
    └── src/
        ├── components/              # UI compartido (shadcn/ui)
        │   ├── ui/                  # Componentes base (Button, Input, etc.)
        │   ├── layout/              # Layout, sidebar, nav
        │   └── shared/              # Selectores, filtros, paginación
        ├── modules/                 # Un módulo por app backend
        │   ├── presupuestal/
        │   ├── nomina/
        │   ├── contabilidad/
        │   ├── contratacion/
        │   ├── comercial/
        │   ├── beneficiarios/
        │   ├── centros-costos/
        │   ├── configuracion/
        │   ├── autenticacion/
        │   ├── usuarios/
        │   ├── gestion-empresas/
        │   ├── superadmin/
        │   ├── deudores/
        │   └── vigencias/
        ├── services/                # API global (api.ts + axios interceptors)
        ├── hooks/                   # Hooks globales
        ├── contexts/                # React contexts (auth, tenant, vigencia)
        ├── types/                   # Tipos TypeScript globales
        └── lib/                     # utils, permissions
```

Cada módulo en `apps/*/` sigue la estructura DDD:
```
apps/<modulo>/
├── domain/            # Entidades, value objects, interfaces, servicios puro
├── application/       # Use cases, DTOs
├── infrastructure/    # Modelos Django ORM, repositorios, mappers
├── presentation/      # ViewSets DRF, serializers
├── management/commands/
├── tests/
└── urls/
```

---

## Multi-tenancy

**Tipo**: Row-Level Isolation por FK `empresa_id`.

- Cada modelo incluye `empresa = ForeignKey('comun.Empresa')`.
- `TenantMiddleware` expone `request.empresa = request.user.empresa`.
- **Regla estricta**: Todo queryset filtra por `empresa=request.user.empresa`. Nunca mezclar datos entre tenants.
- Header opcional: `X-Tenant-ID` para identificar tenant desde el frontend.
- Header de vigencia fiscal: `X-Vigencia-Id` inyectado por el interceptor de Axios.

```python
# Patrón estándar en ViewSets
def get_queryset(self):
    return MiModelo.objects.filter(empresa=self.request.user.empresa)
```

---

## Autenticación y seguridad

- **JWT** con `access_token` (15 min) y `refresh_token` (7 días).
- Tokens en **HttpOnly cookies** (no localStorage) — clase `CookieJWTAuthentication`.
- Rotación automática de tokens + blacklist.
- **Rate limiting** en endpoints sensibles: LoginThrottle (3/min), RecoveryThrottle (3/5min).
- Auditoría de intentos de login con IP y user-agent.
- **HTTPS forzado** en producción con HSTS (1 año).

---

## Arquitectura DDD — patrones del código

### Backend

**Servicios de dominio** (`domain/services/`):
```python
class AuthService:
    @staticmethod
    def login(email: str, password: str, ...) -> Dict[str, Any]:
        # Lógica pura, sin Django views
```

**Repositorios** (`infrastructure/repositories/`):
```python
class RubroPresupuestalRepository:
    def _to_entity(self, model: RubroPresupuestal) -> RubroPresupuestalEntity:
        return RubroPresupuestalEntity(id=model.id, ...)
```

**ViewSets inyectan Use Cases** (`presentation/api/*/views.py`):
```python
class RubroPresupuestalViewSet(viewsets.ModelViewSet):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.repository = RubroPresupuestalRepository()
        self.crear_use_case = CrearRubroUseCase(self.repository)

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated(), HasPermiso('presupuesto.ver')]
```

**Reglas de arquitectura backend:**
- Modelos Django solo en `infrastructure/models/` (no lógica de negocio)
- Repositorios traducen modelo ↔ entidad de dominio
- Use Cases orquestan servicios de dominio
- ViewSets: solo serialización, permisos y delegación a Use Cases
- Logging con emojis en desarrollo (`logger.info(f"💾 REPOSITORY...")`) — controlar con log levels

### Frontend

**Servicios API** (`src/modules/*/services/` y `src/services/api.ts`):
```typescript
export const cdpCrudService = {
  async listarCDPs(params: ListarCDPsParams): Promise<PaginatedResponse<CDP>> {
    const response = await api.get('presupuestal/disponibilidades/', { params })
    return response.data
  }
}
```

**Hooks TanStack Query** con factory de keys:
```typescript
export const cdpQueryKeys = {
  all: ['cdps'] as const,
  list: (filters) => [...cdpQueryKeys.all, 'list', filters] as const,
}

export function useListarCDPs(filtros = {}) {
  return useQuery({
    queryKey: cdpQueryKeys.list(filtros),
    queryFn: () => cdpCrudService.listarCDPs(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}
```

**Reglas de arquitectura frontend:**
- Sin llamadas fetch directas en componentes — siempre via hooks
- Sin lógica de negocio en componentes — usar servicios y hooks
- Axios interceptors inyectan automáticamente `X-Tenant-ID` y `X-Vigencia-Id`
- `withCredentials: true` en Axios (cookies HttpOnly)
- No usar `console.log` en producción

---

## Convenciones de código

### Backend (Python)
- **PEP 8** + type hints
- Archivos: `snake_case` (`cdp_service.py`, `rp_views.py`)
- Clases: `PascalCase` (`CertificadoDisponibilidadPresupuestal`)
- Constantes: `UPPER_SNAKE_CASE`
- Enums: valores `UPPER_SNAKE_CASE` (`EstadoCDP.CERTIFICADO`)
- No mezclar lógica en `views.py`

### Frontend (TypeScript)
- Preferir `type` sobre `interface` para tipos simples
- **Nunca usar `enum`** — usar union types: `'ELABORADO' | 'CERTIFICADO' | 'ANULADO'`
- Usar `interface` solo para estructuras complejas/expandibles
- Componentes: `PascalCase`, un componente por archivo
- Hooks: `camelCase` con prefijo `use` (`useListarCDPs`)
- Servicios: `camelCase` (`cdpCrudService.ts`)
- Tipos: `PascalCase` (`PaginatedResponse<T>`)
- Query keys: factory pattern con `as const`
- Zod schemas para validación de formularios
- React Hook Form + Zod (no validación manual)

---

## Comandos de desarrollo

### Backend

```bash
cd backend

# Activar entorno virtual
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux/Mac

# Instalar dependencias
pip install -r requirements.txt

# Migraciones
python manage.py makemigrations
python manage.py migrate

# Servidor de desarrollo (http://localhost:8000)
python manage.py runserver

# API Docs: http://localhost:8000/api/schema/swagger-ui/

# Testing
python manage.py test
pytest
python run_tests_nomina.py   # Tests específicos de nómina

# Comandos de setup inicial
python manage.py crear_roles_sistema
python manage.py crear_superadmin
python manage.py crear_permisos_sistema

# Catálogos (correr una vez)
python manage.py importar_catalogos_presupuestales
python manage.py importar_catalogos_contables
python manage.py importar_catalogos_ccpet
python manage.py cargar_conceptos               # Conceptos de nómina
python manage.py cargar_entidades_seguridad_social

# Utilidades
python manage.py recalcular_presupuesto_actual
python manage.py actualizar_libro_mayor
python manage.py seed_nomina_2025
python manage.py setup_initial_data
```

### Frontend

```bash
cd frontend

# Instalar dependencias
pnpm install

# Desarrollo (http://localhost:5173)
pnpm dev

# Build
pnpm build
pnpm build:check    # TypeScript check + build

# Linting y Formato
pnpm lint
pnpm lint:fix
pnpm format
pnpm format:check

# Testing
pnpm test               # Vitest watch mode
pnpm test:run           # Una sola ejecución
pnpm test:ui            # Vitest UI interactivo
pnpm test:coverage      # Con cobertura
pnpm test:e2e           # Playwright E2E
pnpm test:e2e:ui        # Playwright UI
pnpm test:e2e:headed    # Con navegador visible
pnpm test:e2e:debug     # Debug mode
pnpm test:e2e:report    # Ver reporte HTML
```

### Quick start completo

```bash
# Terminal 1 — Backend
cd backend && venv\Scripts\activate
cp .env.example .env   # Editar con credenciales locales
python manage.py migrate
python manage.py crear_roles_sistema
python manage.py crear_superadmin
python manage.py runserver

# Terminal 2 — Frontend
cd frontend && pnpm install && pnpm dev
```

---

## Variables de entorno

### Backend (`backend/.env`)
```env
ENVIRONMENT=development
SECRET_KEY=django-insecure-...
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Base de datos
DATABASE_URL=postgresql://user:password@localhost:5432/gesprecon_dev
# O variables individuales:
DB_NAME=gesprecon_db
DB_USER=postgres
DB_PASSWORD=root123
DB_HOST=localhost
DB_PORT=5432

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
FRONTEND_URL=http://localhost:5173

# Email (SMTP)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=tu-email@gmail.com
EMAIL_HOST_PASSWORD=tu-app-password

# JWT (opcional)
JWT_ACCESS_TOKEN_LIFETIME=60   # minutos

# Google Gemini AI (opcional)
GEMINI_API_KEY=
GEMINI_MODEL=gemini-1.5-flash
```

### Frontend (`frontend/.env`)
```env
VITE_API_URL=http://localhost:8000/api
VITE_APP_NAME=GESPRECON
VITE_APP_VERSION=1.0.0
```

---

## Dominio de negocio

### Ciclo presupuestal (flujo principal)

```
RUBRO PRESUPUESTAL
  ↓ (saldo disponible)
CDP — Certificado Disponibilidad Presupuestal (Decreto 111/1996 Art. 71)
  ↓ (vincula uno o más CDPs)
RP  — Registro Presupuestal (Decreto 111/1996 Arts. 76-80)
  ↓ (diferencia CDP-RP se libera automáticamente)
OP  — Obligación Presupuestal (causación)
  ↓
PP  — Pago Presupuestal (desembolso)
  ↓
COMPROBANTE CONTABLE (NICSP/CGN)
```

**Estados:**
- CDP: `ELABORADO` → `CERTIFICADO` → `ANULADO/EXPIRADO`
- RP: `BORRADOR` → `EXPEDIDO` → `EJECUTADO/ANULADO`
- OP: `ELABORADA` → `CAUSADA` → `PAGADA/ANULADA`
- PP: `BORRADOR` → `PAGADA` → `ANULADA`

**Reglas críticas:**
1. Valor RP ≤ Suma de CDPs vinculados
2. Diferencia (CDP - RP) se libera automáticamente al disponible
3. `Disponible = Presupuesto Actual - Ejecutado`
4. Solo estado BORRADOR es editable
5. No se pueden crear CDPs en vigencia cerrada
6. Solo rubros tipo "C" (cuentas finales) tienen saldo

### Módulos y sus responsabilidades

| App | Modelos | Normativa | Descripción |
|-----|---------|-----------|-------------|
| autenticacion | 16 | - | JWT, roles, 15 niveles permisos, recuperación |
| comun | 21 | Ley 51/1983 | Multi-tenant, festivos, días hábiles |
| presupuestal | 90 | Decreto 111/1996 | CDP→RP→OP→PP + Ingresos |
| nomina | 160 | DIAN/Resolución | Nómina electrónica SOAP/XML |
| contabilidad | 83 | NICSP/CGN | Comprobantes, libros, cierres |
| contratacion | 26 | Ley 80/1993 | Procesos, contratos, 27+ docs |
| comercial | 55 | - | Facturación, tarifas, recaudos |
| beneficiarios | 6 | - | Terceros centralizados (12 tipos) |
| centros_costos | 11 | - | Centros de costo, distribución |
| deudores | 7 | - | Gestión de cartera |
| gestion_usuarios | 3 | - | Admin de usuarios por empresa |
| configuracion | 11 | - | Parámetros del sistema |
| superadmin | 0 | - | Superadministrador |

### Nómina electrónica DIAN

- SOAP via `zeep` + XML firmado con `signxml`
- Ambientes: PRUEBAS / PRODUCCION
- Documentos: Nómina XML, Planilla PILA, Dispersión Bancaria
- Conceptos: catálogo nacional (800+) con tipos DEVENGO, DEDUCCION, APORTE_PATRONAL, PROVISION
- Integración contable: Comprobante Egreso Nómina + Comprobante PILA
- Periodo: Mensual, Quincenal, Prima, Cesantías, Liquidación, Vacaciones

### Contratación pública (Ley 80/1993)

- 10 tipos de contrato (Obra, Consultoría, Servicios, Suministro, etc.)
- 8 modalidades de selección (Ley 1150/2007)
- Estudio previo con 20 secciones según Decreto 1082/2015
- 27+ tipos de documentos generados con Jinja2 + pdfkit/weasyprint
- Versionamiento con hash SHA256 y marca de agua PDF

### Dominio colombiano específico

**Festivos colombianos** (`apps/comun/utils/festivos_colombianos.py`):
- 18 festivos anuales implementados
- Ley Emiliani (Ley 51/1983): festivos trasladables al lunes siguiente
- Cálculo de Pascua: algoritmo Computus gregoriano (Gauss/Meeus)
- Festivos fijos (6): Año Nuevo, Día Trabajo, 20 Julio, 7 Agosto, 8 Dic, Navidad
- Festivos trasladables (7): Reyes, San José, San Pedro, Asunción, Día Raza, Todos Santos, Cartagena
- Festivos móviles (5): Jueves/Viernes Santo, Ascensión, Corpus, Sagrado Corazón

**Validación de fechas hábiles:**
```python
from apps.comun.validators.fecha_habil_validator import FechaHabilValidator

class CDPSerializer(serializers.ModelSerializer):
    fecha_expedicion = serializers.DateField(
        validators=[FechaHabilValidator(
            mensaje="La fecha del CDP debe ser día hábil"
        )]
    )
```

**DANE**: Código de municipio (ej: 11001 = Bogotá) en `Empresa.codigo_dane_municipio`

**Seguridad social obligatoria** en nómina: EPS (4%+8.5%), AFP (4%+12%), ARL, SENA, ICBF, Caja Compensación.

**Tipos de identificación**: CC, TI, PAS, CE, DNI, RUT, NIT (formato `123456789-1`), OTRO.

---

## Integración entre módulos

```
Contratación → (requiere CDP) → Presupuestal
Presupuestal → (RP expedido) → Contabilidad (Comprobante Egreso)
Nómina → (periodo pagado) → Presupuestal (CDP+RP automático)
Nómina → (periodo cerrado) → Contabilidad (Comprobante PILA)
Todos → Beneficiarios (contratistas, empleados, proveedores)
```

---

## Configuración Claude Code

**Archivos:** `.claude/instructions.md`, `.claude/settings.local.json`

**Deployment:** Railway (PostgreSQL automático, `VITE_API_URL` en build)

**Docker:** Multi-stage — Node 22 Alpine (build frontend) + Python 3.13 slim (backend)

---

## Development Workflow

1. Hacer cambios
2. Ejecutar typecheck: `npx tsc --noEmit` (frontend) / `pyright` (backend)
3. Ejecutar tests relevantes
4. Linting: `pnpm lint:fix` + `pnpm format`
5. Antes de commit: `pnpm build:check`

---

## Convenciones de seguridad y correctitud (auditoría 2026-04-29)

Estas reglas son **obligatorias** y se derivan de hallazgos reales corregidos en el codebase. Cualquier código nuevo o refactor debe cumplirlas.

### ⚡ Cache (Redis con fallback LocMem)

**Regla:** El backend usa `CACHES['default']` configurado en `backend/config/settings.py`. Si la variable de entorno `REDIS_URL` está definida, se usa `django_redis.cache.RedisCache` con `IGNORE_EXCEPTIONS=True` y `KEY_PREFIX='gesprecon'`. Si no, fallback a `LocMemCache` (solo válido para desarrollo de un proceso).

```python
# Uso recomendado en código de aplicación:
from django.core.cache import cache

clave = f'rubro:{empresa_id}:{rubro_id}:saldo'
saldo = cache.get(clave)
if saldo is None:
    saldo = calcular_saldo_rubro(rubro_id)
    cache.set(clave, saldo, timeout=300)  # 5 min
```

- **Invalidar** cache cuando cambien CDP/RP/OP/PP/Modificaciones que toquen el rubro.
- **Nunca** cachear datos cross-tenant con la misma clave: incluir `empresa_id` siempre.
- `IGNORE_EXCEPTIONS=True` significa que un fallo de Redis NO tumba la app (se calcula en vivo).

### 🚀 Optimización N+1 — `select_related` y `prefetch_related`

**Regla:** Cualquier ViewSet cuyo serializer acceda a FK o relaciones inversas en `SerializerMethodField` o vía `source='fk.campo'` DEBE precargar esas relaciones en `get_queryset()`.

✅ Correcto (RegistroPresupuestalViewSet):
```python
def get_queryset(self):
    return RegistroPresupuestal.objects.filter(
        empresa=self.request.user.empresa
    ).select_related(
        'empresa', 'beneficiario', 'centro_costos', 'vigencia_fiscal', 'elaborado_por',
    ).prefetch_related(
        'cdps__cdp',                        # acceso a obj.cdps.first().cdp
        'detalles_rubro__rubro_presupuestal',
        'cronograma_pagos',
    )
```

✅ Correcto (PeriodoNominaViewSet):
```python
queryset = queryset.select_related(
    'empresa', 'rp_global', 'op_nomina', 'pp_nomina',
)
```

❌ Incorrecto: `obj.cdps.first()` o `obj.rp_global.numero_rp` en serializer sin precarga → 1 query por fila.

### 🧹 Frontend — logger centralizado en lugar de `console.log`

**Regla:** No usar `console.log/info/debug` directamente. Usar el logger en [`frontend/src/utils/logger.ts`](frontend/src/utils/logger.ts), que silencia debug/info/log en producción y mantiene `warn`/`error` siempre visibles.

```ts
import { logger } from '@/utils/logger'

logger.debug('payload de creación de RP:', dto)   // solo DEV
logger.warn('respuesta inesperada:', response)    // siempre
logger.error('falla de red al guardar:', err)     // siempre
```

Si por alguna razón se necesita `console.*` directamente, envolver en `if (import.meta.env.DEV) { ... }` y agregar comentario `// eslint-disable-next-line no-console`.

**Nunca** loguear emails, tokens, contraseñas ni números de documento, ni en DEV.

### 🔠 Frontend — eliminar `any` y `as any`

**Regla:** Está prohibido usar `any` y `as any`. Si el tipo no se conoce, usar `unknown` y narrow con type guards o casts a tipos concretos / `Record<string, unknown>`.

✅ Correcto:
```ts
const info = (rp as unknown as Record<string, unknown>).beneficiario_info as
  | Record<string, unknown>
  | undefined

setEstado(v as EstadoDeudorType | 'todos')

// Errores axios — type guard explícito
const axiosData = (error as { response?: { data?: { error?: string; detail?: string } } } | null)
  ?.response?.data

// react-hook-form con paths dinámicos
import type { FieldPath } from 'react-hook-form'
const fieldPath = (suffix: string) =>
  `${basePath}.${index}.${suffix}` as FieldPath<FormularioModificacion>

// Componentes dinámicos
const Element = element as React.ElementType
```

❌ Incorrecto: `(rp as any).beneficiario_info`, `setEstado(v as any)`, `name={path as any}`, `Element = tag as any`.

### ⚡ Frontend — Lazy loading de rutas pesadas

**Regla:** Los módulos de páginas grandes (>100KB en bundle) deben cargarse con `React.lazy()` + `<Suspense>` para reducir el bundle inicial. Aplicar a módulos enteros (contabilidad, nómina, contratación) en `routes/DashboardRoutes.tsx`.

✅ Correcto:
```tsx
const PlanCuentasPage = React.lazy(() =>
  import('@/modules/contabilidad').then(m => ({ default: m.PlanCuentasPage }))
)

<Route path="plan-cuentas" element={
  <React.Suspense fallback={<LoadingFallback text="Cargando Plan de Cuentas..." />}>
    <PlanCuentasPage />
  </React.Suspense>
} />
```

❌ Incorrecto: `import { PlanCuentasPage } from '@/modules/contabilidad'` directo en routing principal cuando el módulo agrega varios MB al bundle inicial.

### 🔐 Multi-tenant — patrón anti-IDOR

**Regla:** Nunca leer un objeto por ID antes de verificar el tenant. Filtrar SIEMPRE por `empresa` en el queryset, no a posteriori.

✅ Correcto:
```python
usuario_qs = Usuario.objects.all()
if getattr(request.user.rol, 'codigo', '') != 'SUPERADMIN':
    usuario_qs = usuario_qs.filter(empresa=request.user.empresa)
try:
    usuario = usuario_qs.get(id=usuario_id)
except Usuario.DoesNotExist:
    return Response({'error': 'Usuario no encontrado'}, status=404)
```

❌ Incorrecto (vulnerable a IDOR):
```python
usuario = Usuario.objects.get(id=usuario_id)         # ← lee SIN filtrar empresa
if usuario.empresa != request.user.empresa:          # ← validación tardía
    return Response({'error': '...'}, status=403)    # ← ya cargó datos del otro tenant
```

Los serializers que validan IDs deben recibir `context={'request': request}` y filtrar dentro de `validate_*`.

### 💵 Cálculos monetarios — solo `Decimal`

**Regla:** Está prohibido usar `float` en cálculos de dinero. Toda operación contable usa `Decimal` con `quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)` al cierre.

✅ Correcto:
```python
from decimal import Decimal, ROUND_HALF_UP

CENTAVO = Decimal('0.01')

valor = (Decimal(str(dias)) / Decimal('30') * Decimal(str(salario))).quantize(
    CENTAVO, rounding=ROUND_HALF_UP
)
```

❌ Incorrecto:
```python
valor = float(dias / 30) * salario   # ← pérdida de centavos por float binario
```

Aplica a: nómina, presupuestal, contabilidad, contratación, viáticos, comercial.

### 📅 Vigencia fiscal — bloqueo de vigencia CERRADA

**Regla:** Antes de crear cualquier documento financiero (CDP, RP, OP, PP, modificación, comprobante, periodo de nómina) se debe validar que `vigencia.estado != EstadoVigencia.CERRADA`. Decreto 111/1996, Art. 84.

```python
from apps.comun.models import EstadoVigencia

if vigencia_actual.estado == EstadoVigencia.CERRADA:
    raise serializers.ValidationError(
        f'No se pueden crear CDPs en la vigencia {vigencia_actual.anio} (CERRADA).'
    )
```

### 🔄 Concurrencia — `select_for_update` en saldos

**Regla:** Toda operación que lea-modifique-escriba saldos de un rubro (expedir/anular CDP/RP/OP/PP, modificaciones presupuestales) debe ejecutarse dentro de `transaction.atomic()` y cargar el rubro con `select_for_update()` para evitar lost-updates.

```python
with transaction.atomic():
    for detalle in self.detalles_rubro.select_related('rubro_presupuestal'):
        rubro = (
            RubroPresupuestal.objects
            .select_for_update()
            .get(pk=detalle.rubro_presupuestal_id)
        )
        rubro.ejecutado += detalle.valor
        rubro.disponible = rubro.presupuesto_actual - rubro.ejecutado - rubro.cdps_certificados
        rubro.save(update_fields=['ejecutado', 'disponible', 'updated_at'])
```

### 🧬 XML / SOAP — construir y parsear con `lxml.etree`

**Regla:** Está prohibido construir XML/SOAP por interpolación de strings. Construir con `etree.Element` (escape automático) y parsear con un parser endurecido contra XXE.

```python
# Construcción
envelope = etree.Element('{%s}Envelope' % SOAP_NS, nsmap={'soap': SOAP_NS, 'wcf': WCF_NS})
body = etree.SubElement(envelope, '{%s}Body' % SOAP_NS)
param = etree.SubElement(body, '{%s}contentFile' % WCF_NS)
param.text = str(value)   # lxml escapa <, >, &

# Parsing seguro (XXE / billion-laughs)
secure_parser = etree.XMLParser(
    resolve_entities=False, no_network=True, huge_tree=False, load_dtd=False,
)
root = etree.fromstring(response.content, parser=secure_parser)
```

### 🔑 Configuración de Django — fail-safe por defecto

- `DEBUG` por defecto **`False`**. Solo se activa con `DEBUG=True` explícito.
- `SECRET_KEY` requerida en `production`/`staging`. Si no está, `ImproperlyConfigured`. Solo desarrollo local genera clave efímera.
- `ENVIRONMENT` (`development` / `staging` / `production`) controla validaciones extra.
- Nunca dejar SECRET_KEY hardcodeada como default.

### 🚨 Manejo de errores — sin `except:` desnudos

❌ Prohibido:
```python
try:
    ...
except:                # ← traga TODO, oculta bugs financieros
    fallback()
```

✅ Correcto:
```python
try:
    ...
except (AttributeError, ValueError, IndexError, InvalidOperation) as e:
    logger.error(f"Error al generar número de documento: {e}", exc_info=True)
    fallback()
```

### 📦 Logging seguro

- No loguear emails, passwords, tokens, números de documento ni payloads completos en INFO.
- Preferir `user.id` sobre `user.email`. Para diagnóstico, usar `logger.debug(...)` y filtrar PII.
- En producción, configurar `RotatingFileHandler` y nivel mínimo `WARNING` para archivos.

### 🧪 Frontend — sin `console.log` ni `any`

- Wrap obligatorio si se necesita diagnóstico:
  ```ts
  if (import.meta.env.DEV) console.debug(...)
  ```
- Eliminar `any` y `as any`. Si un tipo es desconocido, definirlo (`type` con union strings o `interface`).
- Catálogos en TanStack Query: `staleTime: Infinity` o tiempo razonable; `refetchOnWindowFocus: false`.

---

## Cosas que Claude NO debe hacer

- No usar `any` ni `as any` en TypeScript (sin aprobación explícita)
- No usar `enum` en TypeScript — usar union types
- No usar `interface` cuando `type` es suficiente
- No usar `console.log` en producción (envolver con `import.meta.env.DEV`)
- No usar `float` en cálculos monetarios — siempre `Decimal` con `quantize`
- No usar `except:` ni `except Exception: pass` desnudos en flujos financieros
- No leer un objeto por ID y luego validar el tenant — filtrar `empresa` en el queryset
- No construir XML/SOAP con f-strings ni interpolación — usar `lxml.etree`
- No parsear XML sin parser endurecido contra XXE
- No actualizar saldos sin `transaction.atomic()` + `select_for_update()`
- No crear documentos financieros en vigencia `CERRADA`
- No omitir manejo de errores en el backend
- No hacer cambios en API sin actualizar el frontend correspondiente
- No modificar el esquema de BD sin crear migraciones
- No hacer commits sin ejecutar los tests relevantes
- No mezclar lógica de negocio en componentes React ni en `views.py` ni en modelos Django (DDD)
- No hardcodear credenciales ni `SECRET_KEY` — usar variables de entorno
- No hacer cambios breaking en endpoints existentes sin discusión previa
- No mezclar datos entre tenants (filtrar siempre por `empresa`)
- No crear CDPs, RPs u otros documentos sin validar que la fecha es hábil

---

## Convención de commits (Conventional Commits)

```
feat(presupuestal): agregar anulación masiva de CDPs
fix(nomina): corregir cálculo de horas extras nocturnas
refactor(contratacion): extraer generador de documentos
docs(claude): actualizar dominio de negocio
test(beneficiarios): agregar tests de tipo CONSORCIO
chore(deps): actualizar django a 5.2.5
```

---

## Patrones de nombres de archivos

- **Python**: `snake_case` (`cdp_service.py`, `rp_repository.py`)
- **TypeScript/React**: `kebab-case` para componentes (`vista-preview-rp.tsx`), `camelCase` para servicios y hooks
- **Variables**: descriptivas, código en inglés, mensajes al usuario en español

---

_Actualizar este archivo tras cada corrección o nuevo módulo. Cada error de Claude es una oportunidad de aprendizaje._
