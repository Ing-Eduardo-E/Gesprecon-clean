# SMOKE TESTS E2E — Gesprecon

> **Fecha de ejecución**: 2026-05-20  
> **Rama**: `arquitectura/f4.9-eventos`  
> **Entorno**: Preview local (`vite preview`) sin backend Django  
> **Objetivo**: Detección de fallos — **NO se corrigió nada**

---

## Resumen ejecutivo

| SPA | Puerto | Build TS | Servidor | Rutas | Estado global |
|-----|--------|----------|----------|-------|---------------|
| `presupuesto-ui` | 5176 | ✅ | ✅ | ✅/⚠️ | PARCIAL |
| `nomina-ui` | 5177 | ✅ | ✅ | ✅/⚠️ | PARCIAL |
| `contabilidad-ui` | 5175 | ✅ | ✅ | ✅/⚠️ | PARCIAL |
| `dian-ui` | 5178 | ✅ | ✅ | ✅/🔴 | FAIL (bug código) |
| `comercial-ui` | — | 🔴 | 🔴 | — | CRÍTICO |

**comercial-ui no pudo ser probado**: la build TypeScript falla con 11 errores. No existe `dist/`, no se puede levantar servidor preview.

---

## Tabla maestra de flujos

| # | SPA | Flujo | Ruta(s) probada(s) | Estado | Notas |
|---|-----|-------|--------------------|--------|-------|
| 1 | comercial-ui | Listar facturas/clientes | — | 🔴 FAIL | Build TS falla — no se puede ejecutar |
| 2 | comercial-ui | Ver detalle | — | 🔴 FAIL | Idem |
| 3 | comercial-ui | Crear factura | — | 🔴 FAIL | Idem |
| 4 | comercial-ui | Editar | — | 🔴 FAIL | Idem |
| 5 | comercial-ui | Eliminar | — | 🔴 FAIL | Idem |
| 6 | presupuesto-ui | Dashboard | `/dashboard` | ✅ OK | Carga sin errores JS |
| 7 | presupuesto-ui | Listar CDPs | `/disponibilidades` | ⚠️ WARN | UI renderiza; API devuelve 500 (en lugar de 404 como los demás) |
| 8 | presupuesto-ui | Crear CDP | `/disponibilidades/crear` | ✅ OK | Formulario renderiza correctamente |
| 9 | presupuesto-ui | Listar RPs | `/registros` | ✅ OK | UI renderiza; API 404 esperado |
| 10 | presupuesto-ui | Listar OPs | `/obligaciones` | ✅ OK | UI renderiza; API 404 esperado |
| 11 | presupuesto-ui | Listar PPs | `/pagos` | ✅ OK | UI renderiza; API 404 esperado |
| 12 | presupuesto-ui | Reportes | `/reportes` | ⚠️ STUB | Página muestra "Módulo en construcción" |
| 13 | nomina-ui | Dashboard | `/dashboard` | ⚠️ WARN | UI carga; API KPIs falla (esperado) |
| 14 | nomina-ui | Períodos / Liquidación | `/liquidacion` | ✅ OK | UI renderiza; ruta nombrada `/liquidacion` en lugar de `/periodos` |
| 15 | nomina-ui | Empleados | `/empleados` | ✅ OK | UI renderiza; API 404 esperado |
| 16 | nomina-ui | Simulador | `/simulador` | ✅ OK | Funciona sin backend (cálculo cliente-side) |
| 17 | contabilidad-ui | Tablero | `/dashboard` | ✅ OK | Carga sin errores JS |
| 18 | contabilidad-ui | Plan de Cuentas | `/plan-cuentas` | ✅ OK | UI renderiza; API 404 esperado |
| 19 | contabilidad-ui | Asientos Contables | `/asientos` | ✅ OK | UI renderiza; API 404 esperado |
| 20 | contabilidad-ui | Libro Diario | `/libro-diario` | ⚠️ STUB | Redirige silenciosamente a `/libro-mayor` |
| 21 | contabilidad-ui | Homologación | `/homologacion` | ⚠️ STUB | Redirige silenciosamente a `/dashboard` |
| 22 | contabilidad-ui | Estados Financieros | `/estados-financieros` | ✅ OK | UI renderiza; API 404 esperado |
| 23 | dian-ui | Dashboard | `/dashboard` | ✅ OK | UI carga; API métricas falla (esperado) |
| 24 | dian-ui | Listar Nómina Electrónica | `/nomina-electronica` | 🔴 FAIL | URL de API contiene funciones Zustand serializadas |
| 25 | dian-ui | Ver detalle Nómina | `/nomina-electronica/:id` | ⬛ SKIP | No se probó — sin datos |
| 26 | dian-ui | Enviar / Reintentar | acción en detalle | ⬛ SKIP | No se probó — requiere datos + backend |
| 27 | dian-ui | Ver estado DIAN | `/tracking` | 🔴 FAIL | URL de API contiene funciones Zustand serializadas |
| 28 | dian-ui | Documentos Soporte | `/documentos-soporte` | 🔴 FAIL | URL de API contiene funciones Zustand serializadas |
| 29 | dian-ui | Notas | `/notas` | 🔴 FAIL | URL de API contiene funciones Zustand serializadas |

---

## Detalle de fallos

---

### FALLO-01 — comercial-ui: 11 errores TypeScript — build imposible

**Severidad**: 🔴 CRÍTICO  
**SPA**: `comercial-ui`  
**Archivos afectados**: 6

#### Zustand v5 API break — subscribe con 2 argumentos (4 archivos)

En Zustand v5 la firma `subscribe(selector, listener)` fue eliminada. Ahora solo existe `subscribe(listener)`. Los 4 stores usan la API de v4:

| Archivo | Línea | Error |
|---------|-------|-------|
| `src/shared/stores/auth-store.ts` | 47 | `TS2554: Expected 0-1 args, got 2` |
| `src/shared/stores/comercial-filtros-store.ts` | 107, 114 | `TS2554: Expected 0-1 args, got 2` |
| `src/shared/stores/tenant-store.ts` | 42 | `TS2554: Expected 0-1 args, got 2` |
| `src/shared/stores/wizard-factura-store.ts` | 87 | `TS2554: Expected 0-1 args, got 2` |

**Causa raíz**: `subscribeWithSelector` middleware + `subscribe(selector, listener)` fue renombrado en Zustand v5. La solución requiere migrar a `subscribe(listener)` o añadir el middleware `subscribeWithSelector` explícitamente.

#### Zod v4 API break — errorMap / required_error removidos (1 archivo)

En Zod v4, `z.string({ required_error: '...' })` y `z.enum([...], { errorMap: () => ... })` ya no son válidos. El parámetro pasó a ser `{ error: '...' }`.

| Archivo | Líneas | Error |
|---------|--------|-------|
| `src/modules/clientes/schemas/clienteSchema.ts` | 9, 13, 17 | `TS2769: Argument of type ... is not assignable` |

#### Efecto cascada — store return type `unknown` (2 archivos)

Los errores en los stores hacen que TypeScript infiera el tipo de retorno como `unknown`, rompiendo todos los componentes que consumen esos stores:

| Archivo | Línea | Error |
|---------|-------|-------|
| `src/shared/components/Header.tsx` | 15, 16 | `TS2339: Property 'user'/'tenant' does not exist on type 'unknown'` |
| `src/modules/clientes/pages/ClientesPage.tsx` | 18 | `TS2339: Property 'filtros'/'setFiltros' does not exist on type 'unknown'` |

---

### FALLO-02 — dian-ui: funciones Zustand serializadas en URLs de API

**Severidad**: 🔴 ALTO (bug de código en producción)  
**SPA**: `dian-ui`  
**Archivos sospechosos**: servicio API de cada módulo + store de filtros

Las URLs de las peticiones HTTP contienen las funciones del store serializadas como query parameters:

```
GET /v1/dian/envios?page=1&page_size=20&setFiltros=s%3D%3Et(a%3D%3E(%7B...a%2C...s%2Cpage%3A1%7D))&resetFiltros=()%3D%3Et(l)
GET /v1/dian/documentos-soporte?page=1&page_size=20&setFiltros=r%3D%3Et(...)&resetFiltros=()%3D%3Et(l)
GET /v1/dian/notas?page=1&page_size=20&setFiltros=a%3D%3Et(...)&resetFiltros=()%3D%3Et(N)
GET /v1/dian/tracking?page=1&page_size=30
```

**Causa raíz probable**: los servicios de API reciben directamente el estado completo del store de Zustand (que incluye `setFiltros` y `resetFiltros` como métodos del store), en lugar de recibir solo los valores de datos. El `paramsSerializer` de Axios serializa **todo** el objeto, incluyendo las funciones.

**Ejemplo del bug**:
```ts
// Bug: se pasa todo el estado del store (incluye funciones)
api.get('/dian/envios', { params: filtrosStore })  // filtrosStore tiene setFiltros, resetFiltros

// Correcto: extraer solo los datos
const { setFiltros, resetFiltros, ...params } = filtrosStore
api.get('/dian/envios', { params })
```

**Impacto en producción**: La API backend recibiría parámetros de query inválidos con funciones JavaScript serializadas. Aunque el backend los ignoraría, esto contamina todos los logs, puede disparar WAF rules, y es evidencia de un error de diseño en la capa de servicio.

---

### FALLO-03 — Conflicto de puerto: dian-ui y comercial-ui usan el mismo puerto 5174

**Severidad**: 🟡 ALTO  
**Archivos**: `dian-ui/playwright.config.ts`, `comercial-ui/playwright.config.ts`

Ambas SPAs declaran `baseURL: 'http://localhost:5174'` en su configuración de Playwright. No se pueden ejecutar tests E2E de ambas SPAs simultáneamente sin conflicto de puerto.

```ts
// dian-ui/playwright.config.ts
use: { baseURL: 'http://localhost:5174' }  // ← igual que comercial-ui

// comercial-ui/playwright.config.ts
use: { baseURL: 'http://localhost:5174' }  // ← igual que dian-ui
```

---

### FALLO-04 — Cero archivos `.spec.ts` en todas las SPAs nuevas

**Severidad**: 🟡 ALTO  
**Afecta**: las 5 SPAs nuevas (`presupuesto-ui`, `nomina-ui`, `contabilidad-ui`, `dian-ui`, `comercial-ui`)

Todas tienen `playwright.config.ts` apuntando a `testDir: './e2e'`, pero los directorios `e2e/` están vacíos o no existen. El comando `pnpm test:e2e` devuelve 0 tests en todas las SPAs.

Los únicos tests E2E existentes están en el **monolito anterior**:
- `frontend/src/modules/nomina/__tests__/e2e/reportes.spec.ts`
- `frontend/src/modules/nomina/__tests__/e2e/prestaciones.spec.ts`
- `frontend/src/modules/nomina/__tests__/e2e/liquidaciones.spec.ts`

---

### FALLO-05 — presupuesto-ui: `/disponibilidades` devuelve 500 (vs 404 en el resto)

**Severidad**: 🟡 MEDIO  
**SPA**: `presupuesto-ui`  
**Ruta**: `GET /v1/presupuestal/disponibilidades/?page=1&page_size=20&ordering=-fecha_expedicion`

Todos los endpoints de las SPAs en modo preview devuelven 404 (el servidor Vite no reconoce la ruta). Sin embargo, `/v1/presupuestal/disponibilidades/` devuelve 500. Esto sugiere que existe algún handler o proxy en el servidor de Vite preview para esta ruta específica que falla internamente. Puede ser una configuración de `vite.config.ts` con proxy mal configurado, o una ruta de Vite que colisiona.

---

### FALLO-06 — contabilidad-ui: 2 módulos en stub redirect silencioso

**Severidad**: 🟠 MEDIO  
**SPA**: `contabilidad-ui`

| Ruta | Redirige a | Módulo |
|------|-----------|--------|
| `/libro-diario` | `/libro-mayor` | Libro Diario — no implementado |
| `/homologacion` | `/dashboard` | Homologación de cuentas — no implementado |

Las redirecciones son silenciosas: el usuario no recibe ninguna notificación de que el módulo no está disponible.

---

### FALLO-07 — presupuesto-ui: módulo Reportes es stub

**Severidad**: 🟠 MEDIO  
**SPA**: `presupuesto-ui`  
**Ruta**: `/reportes`

La página muestra únicamente: `"Reportes Presupuestales / Módulo en construcción."` Sin contenido ni estimación de disponibilidad.

---

### FALLO-08 — API base URL en build apunta a `/v1/` (configuración de producción)

**Severidad**: 🟡 MEDIO (no es bug de código, es config de ambiente)  
**Afecta**: las 4 SPAs que sí buildean

En modo `vite preview`, todas las SPAs hacen llamadas a `/v1/<modulo>/...` en lugar de `http://localhost:8000/api/...`. Esto indica que el `VITE_API_URL` al momento del build estaba seteado con el valor de producción/Docker (ruta relativa `/v1/`), no el de desarrollo local.

En Docker con Traefik, el proxy enruta `/v1/` al backend Django. En local sin Docker, el servidor Vite preview no puede resolver esas rutas y devuelve 404.

---

### FALLO-09 — nomina-ui: ruta de períodos usa `/liquidacion` en lugar de `/periodos`

**Severidad**: 🔵 BAJO (UX / nomenclatura)  
**SPA**: `nomina-ui`

La ruta para gestionar períodos de nómina es `/liquidacion` (mapeada en el router), pero el sidebar la llama "Liquidación". El término "Liquidación" puede prestarse a confusión: en el dominio de nómina colombiana, "liquidación" también hace referencia a la liquidación definitiva de un empleado.

---

### FALLO-10 — dian-ui: DashboardPage y TrackingPage importan `api` directamente

**Severidad**: 🔵 BAJO (anti-patrón DDD)  
**SPA**: `dian-ui`  
**Archivos**: `src/modules/dashboard/DashboardPage.tsx`, `src/modules/tracking/TrackingPage.tsx`

Estos dos componentes importan directamente la instancia de Axios (`import api from '@/shared/api/axios'`) en lugar de usar la capa de servicios. Viola el principio DDD establecido en CLAUDE.md: "Sin llamadas fetch directas en componentes — siempre via hooks".

---

### FALLO-11 — Vite warning: import estático + dinámico de `axios.ts` en interceptors

**Severidad**: 🔵 BAJO (non-blocking)  
**Afecta**: `presupuesto-ui`, `nomina-ui`, `contabilidad-ui`, `dian-ui`

Los interceptores (`proactive-refresh.ts`, `refresh-queue.ts`) importan `axios.ts` dinámicamente, pero otros módulos lo importan estáticamente. Vite emite warning de chunk optimization en cada build. No bloquea la ejecución pero indica una inconsistencia arquitectural en la inicialización de interceptores.

---

### FALLO-12 — contabilidad-ui: branding inconsistente en sidebar

**Severidad**: 🔵 BAJO (cosmético)  
**SPA**: `contabilidad-ui`

El sidebar muestra solo `CONTABILIDAD` (texto plano en azul) sin el componente de branding `GESPRECON + badge módulo` que usan el resto de SPAs (`GESPRECON [Presupuesto]`, `GESPRECON [Nómina]`, `GESPRECON [DIAN]`).

---

## Resumen de hallazgos por severidad

| Severidad | Cantidad | IDs |
|-----------|----------|-----|
| 🔴 CRÍTICO | 2 | FALLO-01 (build), FALLO-02 (bug URL) |
| 🟡 ALTO | 3 | FALLO-03 (port conflict), FALLO-04 (0 specs), FALLO-05 (500 vs 404) |
| 🟠 MEDIO | 3 | FALLO-06 (stubs contabilidad), FALLO-07 (stub reportes), FALLO-08 (API URL config) |
| 🔵 BAJO | 4 | FALLO-09 (ruta nombre), FALLO-10 (import directo), FALLO-11 (Vite warning), FALLO-12 (branding) |

---

## Recomendaciones iniciales (solo orientativas — no se implementó nada)

> Esta sección es informativa. No implica prioridad de implementación.

### Prioridad 1 — Corregir antes de poder usar la app

1. **FALLO-01**: Migrar stores de `comercial-ui` a Zustand v5 API (`subscribeWithSelector` o `subscribe(listener)`) y Zod v4 (`required_error` → `error`). Afecta todo el módulo comercial.

2. **FALLO-02**: En los servicios de `dian-ui`, destruir el objeto de filtros del store antes de pasarlo a Axios: `const { setFiltros, resetFiltros, ...queryParams } = useDianFiltrosStore()` y pasar solo `queryParams`. Afecta 3 de 4 módulos del módulo DIAN.

### Prioridad 2 — Infraestructura de tests

3. **FALLO-03**: Asignar puertos únicos en `playwright.config.ts`: `dian-ui` → 5178, `comercial-ui` → 5179 (o cualquier libre).

4. **FALLO-04**: Crear archivos `e2e/*.spec.ts` básicos (al menos happy path: navegar a index, verificar título, verificar que no hay errores JS) para cada SPA.

5. **FALLO-08**: Agregar un `.env.development` o `.env.local` en cada SPA con `VITE_API_URL=http://localhost:8000/api` para que los builds locales apunten correctamente al backend Django.

### Prioridad 3 — Completar módulos stub

6. **FALLO-06 + FALLO-07**: Implementar o mostrar "Próximamente disponible" con fecha estimada en: `contabilidad-ui/libro-diario`, `contabilidad-ui/homologacion`, `presupuesto-ui/reportes`.

### Prioridad 4 — Calidad de código

7. **FALLO-09**: Renombrar ruta `/liquidacion` a `/periodos` en `nomina-ui` (o actualizar el sidebar para usar término más preciso que no colisione con "liquidación de empleado").

8. **FALLO-10**: Mover las llamadas directas a `api` en `DashboardPage.tsx` y `TrackingPage.tsx` de `dian-ui` a sus respectivos servicios.

9. **FALLO-11**: Resolver el import circular de `axios.ts` en interceptores, eligiendo un patrón consistente (preferir import estático en todos los interceptores, o lazy init con closure).

10. **FALLO-12**: Unificar el componente de branding del sidebar en `contabilidad-ui` con el patrón `GESPRECON [módulo]` del resto de SPAs.

---

## Contexto de ejecución

```
Backend Django:     NO RUNNING (http://localhost:8000)
Base de datos:      NO RUNNING
Servidores preview: 
  presupuesto-ui  → http://localhost:5176  (dist/ existe)
  nomina-ui       → http://localhost:5177  (dist/ existe)
  contabilidad-ui → http://localhost:5175  (dist/ existe)
  dian-ui         → http://localhost:5178  (dist/ existe, en port 5178 para evitar conflicto)
  comercial-ui    → SIN SERVIDOR (build TS falla, dist/ no existe)

Todos los errores de red "Failed to load resource 404/500" son esperados 
sin backend y no representan bugs de código (excepto FALLO-02 y FALLO-05).
```

---

*Generado automáticamente — detección solamente. Ver sección Recomendaciones para plan de corrección.*
