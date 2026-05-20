# F-Frontend — Arquitectura, operación, seguridad, CI/CD y despliegue de los frontends por servicio

> **Versión:** 1.0.0
> **Fecha de creación:** 2026-05-19
> **Última actualización:** 2026-05-19
> **Estado:** ✅ Completo — paridad F8 alcanzada (20 secciones + 11 anexos, ~6400 líneas)
> **Autor IA:** Claude Opus 4.7 (1M) + Claude Sonnet 4.6
> **Owner humano:** Eduardo
> **Audiencia:** equipo de desarrollo Gesprecon + cualquier IA que retome el trabajo
> **Ubicación canónica:** `docs/F_FRONTEND_ARQUITECTURA.md`
> **Documentos relacionados:**
> - `docs/F8_ARQUITECTURA_MICROSERVICIOS.md` (plataforma backend y eventos; este doc lo referencia, no lo duplica)
> - `CLAUDE.md` (convenciones del codebase y reglas obligatorias)
> - `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md` (plan padre de separación; F-Frontend es la rama frontend)
>
> **Decisiones de stack fijadas antes de redactar este documento:**
> - Apps independientes por módulo (NO microfrontends en tiempo de ejecución)
> - Stack base: **React 19 + TypeScript 5.x + Vite 7.x**
> - UI: **TailwindCSS 4 + shadcn/ui** sobre Radix primitives
> - Server state: **TanStack Query 5**
> - UI state local: **Zustand** (no Redux)
> - Formularios: **React Hook Form 7 + Zod 4**
> - HTTP: **Axios** con interceptores
> - Routing: **React Router DOM 7**
> - Empaque productivo: **imagen Docker nginx + Traefik**

---

## 0. Resumen ejecutivo

### 0.1. Qué propone F-Frontend

F-Frontend extrae del **monolito frontend Gesprecon** (`frontend/src/modules/*`, hoy 897 archivos TS/TSX y ≈ 207 000 líneas de código repartidas en 16 módulos) la capa de presentación de los cinco dominios financiero-laborales y la convierte en **cinco SPAs independientes**, cada una con repositorio propio, ciclo de releases propio, imagen Docker propia y contrato de consumo explícito hacia su servicio backend del ecosistema F8:

1. **`nomina-ui`** — cálculo, revisión, aprobación, pago y liquidación de nómina; UI consumidora de `nomina-service` (DDD del módulo `apps/nomina`).
2. **`presupuesto-ui`** — ciclo CDP → RP → OP → PP, rubros, vigencias, modificaciones; UI consumidora de `presupuesto-service`.
3. **`contabilidad-ui`** — comprobantes manuales y automáticos, libros, cierres NICSP/CGN; UI consumidora de `contabilidad-service`.
4. **`dian-ui`** — emisión, envío y conciliación de nómina electrónica DIAN; UI consumidora de `dian-service`.
5. **`comercial-ui`** — clientes, facturación, recaudos; ya existente en producción autónoma (Manus), pendiente de converger al estándar.

Estos frontends comparten un **design system único por código** (`@gesprecon/ds`, paquete npm interno) y un **contrato operativo común** (cookie HttpOnly de iam-service, `X-Tenant-ID`, `X-Correlation-ID`, `traceparent`, CSP estricta, despliegue detrás de Traefik). No comparten bundle, no comparten estado en runtime, no se importan entre sí.

F-Frontend no es una librería ni un framework: es un **contrato escrito** entre el equipo de plataforma y los equipos que mantienen cada frontend, materializado en convenciones de código, plantillas de proyecto, lineamientos de CI/CD y reglas de despliegue. Cualquier UI que cumpla F-Frontend interopera con el ecosistema sin fricción y se puede vender, instalar y operar de forma independiente.

### 0.2. Por qué ahora

El monolito frontend Gesprecon cerró su fase de estabilización funcional con la siguiente foto a la fecha de este documento:

- **897 archivos TS/TSX** organizados en 16 módulos bajo `frontend/src/modules/` (ver §1.1 para tabla detallada).
- **Stack moderno consolidado**: React 19.2, TypeScript 5.9, Vite 7.2, TanStack Query 5.90, Tailwind 4.1, shadcn/ui + Radix, React Hook Form 7.66 + Zod 4.1, Axios 1.13 con interceptores.
- **Servicios API ya organizados por dominio** (`frontend/src/services/api.ts` + `modules/<x>/services/`); cada módulo consume su sub-app del backend bajo un prefijo estable (`/presupuestal/`, `/nomina/`, etc.).
- **Patrones DDD ya replicados en el frontend**: query keys factory por módulo, hooks TanStack Query como capa de orquestación, sin `fetch` directo en componentes.
- **Tests E2E con Playwright operativos** y suite de Vitest funcional.
- **Comercial ya extraído** y desplegado de forma autónoma en `https://comercialapp-zkuwzctp.manus.space/` — primera prueba operativa de que un frontend Gesprecon puede vivir fuera del bundle principal.

Esta estabilidad es la **precondición** para separar. Antes no había patrón homogéneo entre módulos del frontend ni evidencia de que un módulo pudiera operar fuera del bundle principal. Hoy sí.

Adicionalmente, **F8 entra en ejecución la semana del 2026-05-19** (extracción de `eventos-service` como F8.1). A partir de F8.2 (`dian-service`), cada nuevo microservicio backend va a publicar un OpenAPI propio y va a operar bajo un subdominio propio; si el frontend permanece como monolito, cualquier release coordinado entre un servicio extraído y el frontend exige redeploy completo del bundle. Separar el frontend en paralelo a F8 evita ese acoplamiento.

### 0.3. Plan de fases (alto nivel)

| Fase | Frontend extraído | Riesgo | Duración estimada | Alineado con F8 |
|------|-------------------|--------|-------------------|-----------------|
| F-Frontend.0 | Preparación: `@gesprecon/ds` mínimo viable, plantilla de repo, pipeline CI/CD canónico, Traefik + DNS para subdominios `<servicio>.<tenant>.gesprecon.local` | Bajo | 2 semanas | F8.0 |
| F-Frontend.1 | `comercial-ui` — converger al estándar (Manus → VPS Gesprecon, cookie HttpOnly de iam, CSP estricta, Web Vitals) | Bajo-medio | 4 semanas | (independiente) |
| F-Frontend.2 | `dian-ui` — primer frontend nuevo desde cero, módulo de menor superficie funcional | Medio | 3 semanas | F8.2 |
| F-Frontend.3 | `contabilidad-ui` — extraer `frontend/src/modules/contabilidad` (24k líneas) a repo propio | Medio-alto | 4 semanas | F8.3 |
| F-Frontend.4 | `presupuesto-ui` — extraer `frontend/src/modules/presupuestal` (88k líneas, módulo más pesado) | Alto | 5 semanas | F8.4 |
| F-Frontend.5 | `nomina-ui` — extraer `frontend/src/modules/nomina` (46k líneas) | Alto | 4 semanas | F8.5 |
| F-Frontend.6 | Decommission del monolito frontend para los dominios extraídos; el bundle residual contiene sólo módulos no migrados (viáticos, deudores, beneficiarios, vigencias, configuración, superadmin, autenticación) | Medio | 2 semanas | post-F8.5 |

**Duración total estimada:** 22 a 26 semanas calendario, asumiendo un único desarrollador a tiempo parcial trabajando en paralelo con F8. Cada fase de F-Frontend.N puede arrancar **dos semanas después** del inicio de la fase F8.N correspondiente (cuando el OpenAPI del servicio backend ya está estable en staging).

El orden es deliberado:

1. **`comercial-ui` primero** porque ya está fuera del monolito; converger es menos riesgoso que extraer.
2. **`dian-ui` segundo** porque es el módulo con menor acoplamiento (sólo cliente del estado DIAN: enviar, consultar, reintentar) y permite probar la plantilla con bajo costo.
3. **`contabilidad-ui` antes que `presupuesto-ui`** porque contabilidad consume eventos de presupuesto pero presupuesto no consume eventos de contabilidad; el orden minimiza dependencias en runtime.
4. **`presupuesto-ui` antes que `nomina-ui`** porque nómina genera CDPs/RPs automáticos vía evento; nómina necesita una UI de presupuesto estable para ofrecer "ir al CDP" como navegación cross-UI.
5. **`nomina-ui` al final** por volumen (46k líneas) y por dependencia transitiva con todos los demás.

### 0.4. Riesgos top-3

1. **Divergencia visual entre frontends extraídos y monolito durante la transición.** Mientras `nomina-ui` y `presupuesto-ui` coexisten con el monolito residual, la cabecera, los colores, los componentes de DataTable pueden divergir si `@gesprecon/ds` no madura primero. *Mitigación*: F-Frontend.0 fija el DS antes de extraer nada; cada extracción posterior consume `@gesprecon/ds` ya estable; el monolito residual también consume el DS para evitar fork visual.
2. **Sesión perdida al navegar entre subdominios.** Hoy el monolito se sirve bajo un único origin y la cookie de sesión vive en ese origin. Al partir en `nomina.<tenant>.gesprecon.local`, `presupuesto.<tenant>.gesprecon.local`, etc., la cookie debe emitirse a nivel de dominio padre (`Domain=.gesprecon.local`) para que viaje a todos los subdominios. *Mitigación*: iam-service emite la cookie con `Domain=.<tenant>.gesprecon.local`, `SameSite=Lax`; smoke E2E verifica que un login en uno propaga sesión a los demás.
3. **Costos operativos del split.** Pasar de un bundle frontend a cinco multiplica imágenes Docker, pipelines GitHub Actions, dominios DNS, certificados TLS y dashboards. *Mitigación*: plantilla de repo única (Anexo A) replicable en < 1 día, Traefik único con wildcard cert Let's Encrypt para `*.<tenant>.gesprecon.local`, pipeline CI/CD canónico con scripts compartidos en `gesprecon-infra`.

Riesgos secundarios (XSS, IDOR, multi-tenant cache mix, deps vulnerables, latencia de bundle) se cubren en §16.

### 0.5. ROI esperado

- **Despliegue independiente:** una corrección de UX en `nomina-ui` deja de requerir desplegar el bundle frontend completo de 207k líneas. Tiempo medio de despliegue por UI: **< 5 min** (build Vite + push Docker + redeploy nginx) vs **~20 min** del monolito actual (build + tests E2E completos + sustained check).
- **Aislamiento de fallos visuales:** un error de runtime en el módulo de contabilidad deja de tumbar la navegación de toda la suite. Cada UI tiene su propio ErrorBoundary y su propio dominio.
- **Onboarding paralelo:** dos desarrolladores frontend pueden trabajar simultáneamente en `nomina-ui` y `presupuesto-ui` sin conflictos de merge en el monolito.
- **Comercialización modular:** el cliente que sólo quiere Nómina recibe sólo `nomina-ui` + `nomina-service` + iam, no carga el bundle de presupuesto, contabilidad, contratación, viáticos.
- **Bundle inicial más pequeño por UI:** presupuesto compilado solo es < 600 KB gzip vs el bundle monolito actual con todos los módulos cargados (medición pendiente; objetivo del Anexo bundle analysis).
- **Habilita F8 sin acoplamiento:** cada microservicio extraído por F8 tiene una contraparte UI extraída por F-Frontend; el contrato OpenAPI servicio ↔ UI se vuelve la única dependencia.

### 0.6. Fechas objetivo

- **Inicio de F-Frontend.0:** 2026-05-19 (misma semana que F8.0).
- **Cierre de F-Frontend.1 (Comercial conforme en VPS Gesprecon):** 2026-07-14 (8 semanas).
- **Cierre de F-Frontend.5 (nomina-ui en producción, monolito sin módulos financieros):** 2026-11-10 (26 semanas).
- **Cierre de F-Frontend.6 (monolito residual sólo con módulos no financieros):** 2026-11-24 (28 semanas).

Fechas intermedias se publican al final de cada fase como hitos en la bitácora del documento (sección "Cambios" al pie). Cualquier deslizamiento > 1 semana sobre una fase exige post-mortem corto antes de iniciar la siguiente.

### 0.7. Lo que F-Frontend NO incluye

- **Reescritura visual del producto.** No se rediseña UX ni se cambian patrones existentes; sólo se reorganiza el código en repos independientes y se aplica el contrato operativo. Cambios visuales del DS son aditivos durante esta fase.
- **Migración de módulos no financieros.** Viáticos, deudores, beneficiarios, vigencias, configuración, superadmin, autenticación, gestión-empresas, centros-costos, dashboard, usuarios permanecen en el monolito residual al cierre de F-Frontend.6. Su separación es una fase posterior fuera del alcance.
- **Cambio de stack.** No se evalúa Svelte, Solid, Angular, Astro ni nada distinto al stack canónico declarado en el header. Las variantes quedan explícitamente fuera del documento.
- **Microfrontends en runtime** (Module Federation, single-spa). Decisión cerrada en §2.1: apps independientes, no composición dinámica.
- **Cambio de modelo multi-tenant.** Sigue siendo row-level por `tenant_id` UUID; el frontend lo refleja vía subdominio + `X-Tenant-ID`.
- **Cambio de proveedor de identidad.** iam-service sigue siendo el único issuer de JWT humano; F-Frontend no contempla SSO externo, OIDC, SAML, ni Auth0 / Okta.
- **Internacionalización a otros idiomas.** Se mantiene `es-CO`; multi-idioma es decisión diferida.
- **Modo oscuro obligatorio.** Se publica como token en `@gesprecon/ds` pero no es exigible a cada UI en v0; se evaluará tras F-Frontend.6.

### 0.8. Estado de redacción

Este documento se redacta y publica en **fases de paridad con F8**:

| Fase | Secciones cubiertas | Estado | Líneas aproximadas |
|------|--------------------|--------|--------------------|
| Fase 1 | §0 Resumen ejecutivo + §1 Contexto y motivación | ✅ Cerrada | ~900 |
| Fase 2 | §3 Bounded contexts de UI (5 frontends detallados) | ✅ Cerrada | ~745 |
| Fase 3 | §4 Design system formal y `@gesprecon/ds` (insertada tras §3; empujó §4–§13 a §5–§14) | ✅ Cerrada | ~640 |
| Fase 4 | §5 Clientes HTTP por servicio (insertada tras §4; empujó §5–§14 a §6–§15) | ✅ Cerrada | ~735 |
| Fase 5 | §6 Estado y caché por dominio (insertada tras §5; empujó §6–§15 a §7–§16) | ✅ Cerrada | ~557 |
| Fase 6 | §7 Estrategia de cutover monolito → SPAs independientes (insertada tras §6; empujó §7–§16 a §8–§17) | ✅ Cerrada | ~705 |
| Fase 7 | §17 Plan de despliegue por release (insertada antes de Anexos; Anexos empujada a §18) | ✅ Cerrada | ~283 |
| Fase 8 | §18 Plan de rollback (insertada antes de Anexos; Anexos empujada a §19) | ✅ Cerrada | ~386 |
| Fase 9 | Anexos adicionales (C4, OpenAPI cliente, JSON ejemplos, interceptores Axios, matriz DS, glosario adicional, checklist paridad F8) | ✅ Cerrada | ~791 |
| Heredado v0.1.0 (renumerado) | §2 Arq general, §8 Integración backend F8, §9 Seguridad, §10 UX, §11 Observ, §12 CI/CD, §13 Despliegue, §14 Multi-producto, §15 Plan Comercial, §16 Riesgos, §19 Anexos A/B/C/D | ✅ Ya redactado | ~1300 |

**Paridad F8 alcanzada** — **~6 400 líneas**, 20 secciones + 11 anexos (vs F8: 7 166 líneas, 16 secciones + 4 anexos). `v1.0.0` ✅

---

## 1. Contexto y motivación

### 1.1. Estado actual del frontend Gesprecon

El frontend de Gesprecon es hoy una **SPA monolítica única** servida desde `frontend/` en el repo principal del producto. Está construida sobre React 19 + Vite y se sirve en producción tras un build estático compilado. Los detalles relevantes para F-Frontend:

**Métricas del monolito (snapshot 2026-05-19):**

| Métrica | Valor |
|---------|-------|
| Total archivos `.ts` y `.tsx` bajo `src/modules/` | **897** |
| Total líneas bajo `src/modules/` | **≈ 207 000** |
| Módulos funcionales en `src/modules/` | **16** |
| Componentes compartidos (`src/components/`, `src/shared/`) | ≈ 100 archivos |
| Servicios globales (`src/services/`) + interceptores Axios | ≈ 15 archivos |
| Contextos React globales (`src/contexts/`) | 4 (auth, tenant, vigencia, theme) |
| Hooks globales (`src/hooks/`) | ≈ 25 archivos |

**Distribución por módulo:**

| Módulo (`src/modules/`) | Archivos | Líneas | Categoría F-Frontend | Servicio backend F8 |
|-------------------------|----------|--------|---------------------|---------------------|
| **presupuestal** | 441 | 88 390 | Extraer (F-Frontend.4) | `presupuesto-service` |
| **nomina** | 141 | 46 493 | Extraer (F-Frontend.5) | `nomina-service` |
| **contabilidad** | 94 | 24 175 | Extraer (F-Frontend.3) | `contabilidad-service` |
| **contratacion** | 38 | 9 928 | Permanece en monolito residual | (no en alcance F8) |
| **beneficiarios** | 30 | 7 967 | Permanece en monolito residual | (compartido por todos) |
| **configuracion** | 30 | 5 295 | Permanece en monolito residual | (compartido) |
| **superadmin** | 25 | 6 203 | Permanece en monolito residual | n/a |
| **vigencias** | 20 | 3 669 | Permanece (compartido con todos los financieros) | (transversal) |
| **gestion-empresas** | 18 | 5 045 | Permanece en monolito residual | (iam-service domain) |
| **autenticacion** | 18 | 3 174 | Permanece (delegado a iam-service) | `iam-service` |
| **deudores** | 14 | 3 232 | Permanece en monolito residual | n/a |
| **viaticos** | 8 | 1 922 | Permanece en monolito residual | n/a |
| **comercial** | 5 | 709 | **Ya extraído** (Manus → converger en F-Frontend.1) | `comercial-service` |
| **centros-costos** | 3 | 624 | Permanece (transversal) | (transversal) |
| **usuarios** | 2 | 319 | Permanece (compartido con iam) | `iam-service` |
| **dashboard** | 1 | 430 | Permanece en monolito residual | n/a |

**Lectura rápida:**

- El **80 % del peso del frontend** (presupuestal + nomina + contabilidad = 159 058 líneas) corresponde a módulos que F-Frontend extrae.
- El **20 % restante** (≈ 48 000 líneas) permanece como monolito residual al cierre de F-Frontend.6.
- `presupuestal` es el módulo más pesado (88 k líneas, 441 archivos); su extracción es la fase de mayor riesgo (F-Frontend.4).
- `comercial` ya vive fuera del bundle (Manus); converger en F-Frontend.1 es el primer paso y prueba la plantilla con un módulo de tamaño contenido.

**Estructura interna por módulo (patrón ya replicado en todos):**

```
frontend/src/modules/<dominio>/
├── components/        # UI específica del dominio
├── pages/             # Componentes de página por ruta
├── hooks/             # Hooks TanStack Query con factory de keys
├── services/          # Llamadas Axios al sub-app del backend
├── types/             # Tipos TypeScript locales del dominio
├── styles/            # CSS específico (a migrar a Tailwind classes en F-Frontend.0)
├── validators/        # Schemas Zod
├── __tests__/         # Vitest unit + integración
└── (variables: contexts, contratos, documentos, procesos según dominio)
```

Esta estructura coincide razonablemente con la prescrita por F-Frontend (`src/modules/<x>/{pages,components,hooks,services,schemas,types}`), lo que simplifica la extracción: en la mayoría de casos basta con mover la carpeta a un nuevo repo, renombrar imports `@/` y agregar la capa de bootstrap (`app/providers/`, `Dockerfile`, `nginx.conf`).

### 1.2. Stack actual del monolito (alineado con F-Frontend)

El stack del monolito coincide casi 1:1 con el stack canónico F-Frontend, lo que reduce el costo de extracción a refactor mecánico:

| Pieza | Versión en monolito | Versión F-Frontend canónica | Acción de extracción |
|-------|---------------------|------------------------------|----------------------|
| React | 19.2.3 | ^19.0.0 | Heredar tal cual |
| TypeScript | 5.9.3 | ^5.0.0 | Heredar tal cual |
| Vite | 7.2.2 | ^7.0.0 | Heredar tal cual |
| TanStack Query | 5.90.10 | ^5.0.0 | Heredar tal cual |
| TanStack Table | 8.21.3 | (no canónico, opcional) | Conservar |
| Tailwind | 4.1.17 | ^4.0.0 | Heredar |
| Radix UI / shadcn | 20+ paquetes Radix | shadcn/ui canónico | Migrar imports a `@gesprecon/ds` |
| React Hook Form | 7.66.1 | ^7.0.0 | Heredar |
| Zod | 4.1.12 | ^4.0.0 | Heredar |
| Axios | 1.13.2 | ^1.0.0 | Heredar; mover interceptores a `@gesprecon/ds` o a `shared/api/` del nuevo repo |
| React Router DOM | 7.9.6 | ^7.0.0 | Heredar |
| Vitest | 4.0.10 | ^4.0.0 | Heredar |
| Playwright | 1.56.1 | ^1.0.0 | Heredar |
| Logger central | `frontend/src/utils/logger.ts` | `@gesprecon/ds` o `shared/lib/logger.ts` | Migrar al paquete DS |
| Estado UI compartido | Contexts React + props drilling parcial | Zustand stores pequeñas | Refactor incremental en cada extracción |

**Diferencia notable:** el monolito hoy usa **Contexts React + prop drilling** para estado UI compartido (selector de empresa, tenant, vigencia, tema). F-Frontend canónica adopta **Zustand**. Esto es un refactor concreto que cada extracción debe ejecutar, módulo a módulo, pero el cambio es local (un store Zustand por dominio) y no introduce nuevas dependencias arquitecturales.

### 1.3. Deuda técnica explícita del monolito (heredada y a tratar)

Auditorías previas dejaron una lista de deuda en `CLAUDE.md` §"Convenciones de seguridad y correctitud" que se aplica al monolito actual. F-Frontend la hereda como criterio de aceptación: **ningún frontend extraído puede arrastrar la deuda; debe corregirse al mover el código**.

Deuda recurrente identificada en el monolito:

1. **Uso residual de `console.log` y `console.info`** en algunos hooks y servicios — debe sustituirse por el logger central antes de mover el código.
2. **Tipos `any` y casts `as any`** en algunos services del frontend — sustituir por `unknown` + type guards o tipos generados de OpenAPI.
3. **Falta de lazy loading en rutas pesadas** (parcialmente resuelto en `routes/DashboardRoutes.tsx`) — F-Frontend exige `React.lazy` para todo módulo > 100 KB.
4. **CSS files locales en algunos módulos** (`<modulo>/styles/`) — migrar a Tailwind classes en `@gesprecon/ds` durante la extracción.
5. **Tests E2E acoplados al monolito** (un único Playwright config) — cada `<servicio>-ui` debe traer su propia suite Playwright y su propio config.
6. **Cobertura unitaria desigual** entre módulos — al extraer, aplicar el umbral mínimo 60 % global / 80 % en `services/` y `hooks/` (Anexo B en v0.1.0; renumerado).
7. **Mensajes de error genéricos en algunos servicios** — sustituir por mapping a Problem Details (`shared/api/interceptors/error-mapping.ts`) ya antes de la extracción.

Esta deuda **no bloquea F8**, pero sí bloquea la conformidad F-Frontend de cada extracción individual.

### 1.4. Por qué la separación frontend ocurre en paralelo con F8

F8 declara explícitamente (§0.7) que F8 **no incluye** la reescritura del frontend. Esta sección cierra la pregunta opuesta: por qué F-Frontend no espera a que F8 termine.

**Razones para separar en paralelo:**

1. **Contratos OpenAPI emergen durante F8, no después.** Cada fase F8.N publica el OpenAPI del servicio extraído antes del cutover (Anexo B de F8). Si el frontend espera, queda detrás permanentemente porque cada nuevo servicio extraído introduce un OpenAPI nuevo que el monolito frontend tendría que consumir vía generación de tipos múltiples desde su único bundle.
2. **Cada servicio extraído cambia de subdominio.** F8.2 saca `dian-service` a `api-dian.<tenant>.gesprecon.local` (o ruta `/v1/dian/*` en el gateway). El monolito frontend tendría que actualizar URLs cada vez; un frontend extraído puede fijar su base URL al servicio correspondiente desde el día 1.
3. **Rate limit por servicio.** F8 aplica rate limit por backend extraído; un frontend monolítico mezclaría todo el tráfico en un único origin y dificultaría el aislamiento.
4. **CSP estricta por origin.** La CSP del monolito frontend tiene que enumerar `connect-src` con todos los `api-<servicio>.<tenant>.gesprecon.local`; una UI por servicio enumera sólo su propio backend.
5. **El equipo aprende un servicio + su UI a la vez.** Es la unidad mínima vendible. Pretender separar sólo backend deja a la UI haciendo trampa contra el split (un cliente Comercial-only hoy descargaría el bundle entero del monolito frontend).

**Razones para no adelantarse a F8:**

- El OpenAPI de un servicio extraído debe estar estable antes de generar tipos del frontend. Cada `<servicio>-ui` arranca **dos semanas después** de la fase F8.N correspondiente (cuando el servicio backend ya está en staging y su OpenAPI tiene cambios menores controlados).

### 1.5. Filosofía multi-producto

El cliente final puede comprar e instalar:

- la **suite completa** Gesprecon (un único tenant que expone todos los módulos disponibles para ese cliente);
- un **módulo individual** (por ejemplo, sólo Comercial, sin Nómina ni Presupuesto), facturado y desplegado por separado.

Esto implica tres consecuencias arquitecturales que F-Frontend hace cumplir:

1. **Cada frontend es una aplicación SPA completa y autocontenida.** Compila a un bundle independiente, tiene su propio routing, su propio login (delegado a iam-service), su propio brand visual. No depende del bundle de otro módulo en tiempo de ejecución.
2. **La suite integrada es un sumario, no una mezcla.** No hay un "monolito frontend" que importe módulos como librerías. La suite se compone en infraestructura (Traefik) y opcionalmente con un **shell** ligero que enlaza a cada SPA por subpath o subdominio. Ver §14 para los tres escenarios canónicos.
3. **El design system es compartido por código, no por bundle.** Los tokens visuales, los componentes shadcn/ui y los utilitarios viven en un paquete npm interno (`@gesprecon/ds`) consumido por cada repo. El cambio de un token se propaga vía bump de versión del paquete, no vía deploy coordinado.

### 1.6. Caso Comercial como primer módulo independiente

El módulo **Comercial** existe y está desplegado en producción bajo:

```
https://comercialapp-zkuwzctp.manus.space/clientes
```

Es la primera evidencia operativa de la filosofía multi-producto: vive en un repositorio separado, tiene su propio pipeline de build y deploy, y opera sin requerir el resto de Gesprecon en el mismo dominio. En este documento Comercial cumple tres roles:

- **caso de referencia** del estándar: cuando alguna sección requiera un ejemplo concreto, Comercial aparece;
- **prueba de viabilidad** del modelo: si Comercial cumple F-Frontend, los demás frontends pueden seguirlo;
- **objetivo de alineación**: §15 traza los ajustes específicos para que Comercial converja a 100 % del estándar.

Mientras §15 no se ejecute, Comercial es **conforme parcial**: válido como producto autónomo, pero pendiente de alinear seguridad, multi-tenant, observabilidad, CI/CD y despliegue al estándar Gesprecon.

### 1.7. Objetivos verificables

| Objetivo | Verificación |
|----------|--------------|
| Cada frontend instalable y operable de forma independiente. | El módulo `<servicio>-ui` puede levantarse en dev y en prod sin depender de los demás. |
| Stack y convenciones homogéneas entre frontends. | Un desarrollador que viene de un frontend puede contribuir al otro sin curva. |
| Autenticación y multi-tenant uniformes. | Cualquier frontend conforme usa cookies HttpOnly + `X-Tenant-ID` + iam-service como issuer único. |
| Pipeline de CI/CD declarado y replicable. | El template del Anexo A.1 produce un pipeline funcional en un repo nuevo en < 1 día. |
| Despliegue detrás de Traefik con TLS, rate limit y CSP. | Cada UI expone `/healthz`, sirve `index.html` con CSP estricta, está cubierta por una regla Traefik. |
| Observabilidad mínima sin sumar costo grande. | Cada UI propaga `traceparent`, reporta Web Vitals (LCP/INP/CLS) y emite logs estructurados a la consola. |
| Bundle inicial por UI < 600 KB gzip. | `pnpm build` + análisis: tamaño verificado en CI. |
| LCP p75 < 2.5 s en producción para cada UI. | Reporte Web Vitals al backend; alertas en §11. |
| Tipo OpenAPI sin drift contra el servicio backend correspondiente. | Job `codegen` en CI falla si `git diff src/shared/api/generated.ts` no es vacío. |

### 1.8. Relación con F8

| Plano | F8 declara | F-Frontend declara |
|-------|------------|--------------------|
| Servicios backend | nomina-service, presupuesto-service, contabilidad-service, dian-service, eventos-service | n/a (consume sus APIs) |
| Frontends | n/a | comercial-ui, presupuesto-ui, nomina-ui, contabilidad-ui, dian-ui (uno por servicio backend con UI propia) |
| Contratos REST | OpenAPI por servicio backend (Anexo B de F8) | cliente HTTP por dominio, generado o derivado de los OpenAPI de F8 |
| Eventos | RabbitMQ + 10 eventos `nomina.*` v1 | no se consumen directamente desde el navegador; el frontend reacciona vía REST polling o WebSocket si el servicio lo expone |
| Autenticación | iam-service emite JWT humano RS256, cookie HttpOnly | el frontend nunca toca el token; sólo asume su presencia en la cookie |
| Multi-tenant | row-level por `tenant_id` UUID | el frontend identifica el tenant por subdominio o por selector del usuario, envía `X-Tenant-ID` en cada request |
| Observabilidad | Loki + Tempo + Prometheus | propaga `X-Correlation-ID` + `traceparent`, reporta Web Vitals |
| Despliegue | Docker Compose + Traefik en VPS | imagen Docker nginx estática detrás del mismo Traefik |

La dependencia es **unidireccional**: el frontend depende de los contratos de F8; F8 no depende de ningún frontend específico.

### 1.9. Reglas globales del documento

- El **stack canónico declarado en el header** es vinculante: nuevas variantes (Svelte, Solid, Angular) **quedan fuera de F-Frontend**.
- **No se documentan implementaciones específicas** salvo cuando el contrato lo exige; los detalles viven en los repos de cada UI.
- **Toda decisión cerrada** aparece como tal al final de su sección. Las **diferidas** se listan explícitamente para que el siguiente owner las cierre con criterio.
- **Lo no declarado aquí no está prohibido**, pero requiere convergencia explícita: el equipo del frontend correspondiente abre una propuesta de actualización del doc.
- **Cualquier conflicto con `CLAUDE.md`** se resuelve a favor de `CLAUDE.md` (autoridad superior) y se anota como deuda de actualización del presente documento.

### 1.10. Decisiones cerradas y diferidas (resumen de §0–§1)

**Cerradas:**

1. Apps independientes por módulo, no microfrontends en runtime.
2. Cinco frontends extraíbles: comercial-ui, presupuesto-ui, nomina-ui, contabilidad-ui, dian-ui.
3. Orden de extracción: comercial → dian → contabilidad → presupuesto → nomina.
4. F-Frontend.N arranca dos semanas después del inicio de F8.N correspondiente.
5. Bundle objetivo: < 600 KB gzip inicial por UI.
6. Cobertura objetivo: ≥ 60 % global / ≥ 80 % `services/` y `hooks/` por UI.
7. Stack canónico fijado; sin Svelte / Solid / Angular.
8. iam-service como único issuer de JWT humano para todos los frontends.
9. Cookie de sesión emitida con `Domain=.<tenant>.gesprecon.local` para viajar a todos los subdominios.

**Diferidas:**

- Cuándo construir `suite-shell` (decisión cerrada en §14: no en v0).
- Política de white-label / OEM (vender UI sin marca Gesprecon).
- Internacionalización a otros idiomas si llega un cliente fuera de Colombia.
- Modo oscuro obligatorio por UI.
- Reemplazo de Manus por el VPS Gesprecon como hoster definitivo de `comercial-ui` (planificado para F-Frontend.1; cierra esta diferida).

---

## 2. Arquitectura general del frontend

### 2.1. SPA vs microfrontends vs apps independientes

Las tres familias se evalúan contra los requisitos de Gesprecon: instalación modular, equipos pequeños, latencia controlada, simplicidad operativa.

| Modelo | Definición | Pros | Contras | Veredicto F-Frontend |
|--------|-----------|------|---------|----------------------|
| **SPA monolítica** | Un único bundle React con todos los módulos como rutas internas. | Simple. Ecosistema maduro. | No permite instalación por módulo. Despliegues acoplados. Bundle grande. | **Rechazado** — incompatible con multi-producto. |
| **Microfrontends en runtime** (Module Federation, single-spa) | Cada módulo es un bundle remoto cargado por un shell en runtime. | Permite mezclar versiones. Composición dinámica. | Alta complejidad operativa. Riesgo de incompatibilidad entre versiones del shell y los módulos. Difícil de debuggear. Estado compartido frágil. | **Rechazado** — costo operativo mayor al valor para el tamaño actual del equipo. |
| **Apps independientes con design system compartido** | Cada módulo es una SPA completa, autónoma, con repo y deploy propios. La suite se compone en Traefik con un shell opcional. | Independencia total. Despliegues no coordinados. Onboarding sencillo. Brand y branding por entidad triviales. | Sin composición en runtime: dos módulos abiertos = dos pestañas o dos SPAs cargadas a la vez. | **✅ Adoptado** — cumple multi-producto y minimiza riesgo operativo. |

**Implicación de la decisión:** dos módulos visualizados simultáneamente no comparten estado JavaScript. Si un usuario abre Comercial y Nómina, son dos SPAs distintas. La continuidad de sesión la garantizan: la cookie HttpOnly de iam-service (común para todos los dominios bajo `*.gesprecon.local` o equivalente), el tenant compartido en `X-Tenant-ID`, y los mismos tokens visuales del design system.

### 2.2. Repositorio por servicio

Cada frontend vive en su **propio repositorio Git**. Convención canónica:

| Servicio backend | Repositorio frontend | Subdominio típico productivo |
|------------------|----------------------|-------------------------------|
| `comercial` (existente) | `comercial-ui` | `comercial.<tenant>.gesprecon.local` |
| `presupuesto-service` | `presupuesto-ui` | `presupuesto.<tenant>.gesprecon.local` |
| `nomina-service` | `nomina-ui` | `nomina.<tenant>.gesprecon.local` |
| `contabilidad-service` | `contabilidad-ui` | `contabilidad.<tenant>.gesprecon.local` |
| `dian-service` | `dian-ui` | `dian.<tenant>.gesprecon.local` |
| (suite shell, opcional) | `suite-shell` | `app.<tenant>.gesprecon.local` |
| (design system) | `gesprecon-ds` | n/a (paquete npm interno) |

**Reglas del repositorio:**

- El nombre del repo termina en `-ui`. El shell, si existe, se llama `suite-shell`.
- El repo contiene **una sola SPA**. Monorepos con varias UIs juntas **no** son F-Frontend conformes (se permite un monorepo con `apps/<servicio>-ui` + `packages/ds` sólo si cada `apps/*` puede publicarse y desplegarse de forma independiente; en la práctica, separar repos simplifica el modelo).
- El repo tiene su propio `CHANGELOG.md`, su propio SemVer y su propio release tag (`v1.4.0`).
- El repo **nunca consume otros frontends como librería**. Sólo consume `gesprecon-ds` y otras librerías npm públicas o privadas.

### 2.3. Design system compartido (`@gesprecon/ds`)

`gesprecon-ds` es el paquete npm interno que contiene:

- **Tokens visuales** (CSS custom properties + theme Tailwind): colores, tipografía, radios, sombras, motion, spacing.
- **Componentes base** (shadcn/ui adaptados): Button, Input, Select, Combobox, DataTable, Card, Dialog, Sheet, Toast, etc.
- **Iconografía** (lucide-react re-export con tamaños canónicos).
- **Utilitarios** transversales: formateo de moneda (`formatCOP`), formateo de fechas (`formatFechaCol`), validadores Zod reutilizables (cédula, NIT, fecha hábil colombiana).
- **Hooks compartidos**: `useTenant`, `useCorrelationId`, `useFeatureFlag`.
- **Tipos comunes**: `PaginatedResponse<T>`, `ProblemDetails`, `Money`, `EstadoDocumento`, identificadores tipados.

Cada frontend declara la dependencia con rango SemVer compatible:

```jsonc
// package.json del frontend
{
  "dependencies": {
    "@gesprecon/ds": "^2.1.0"
  }
}
```

Bumps:

- **Patch** (`2.1.0` → `2.1.1`): bugfix interno; el frontend toma vía `pnpm update` sin pruebas adicionales.
- **Minor** (`2.1.0` → `2.2.0`): componente o token nuevo; opt-in en el frontend.
- **Major** (`2.x` → `3.0`): cambio breaking; requiere PR por frontend con migración guiada en `CHANGELOG.md` del paquete.

El paquete se publica en un **registry npm privado** (GitHub Packages o equivalente). Los frontends no toleran versiones git o file-protocol en producción; sólo versiones publicadas.

### 2.4. Módulos internos, routing, lazy loading

Cada frontend organiza su código por **dominio**, no por capa técnica:

```
src/
├── app/                       # bootstrap + providers + routing top-level
│   ├── main.tsx
│   ├── App.tsx
│   ├── routes.tsx
│   └── providers/             # QueryClient, Theme, Tenant, Auth, ErrorBoundary
├── modules/                   # un directorio por subdominio funcional
│   ├── clientes/
│   │   ├── pages/             # rutas
│   │   ├── components/        # UI específica del módulo
│   │   ├── hooks/             # hooks TanStack Query
│   │   ├── services/          # axios calls
│   │   ├── schemas/           # zod
│   │   └── types/
│   ├── facturas/
│   └── recaudos/
├── shared/                    # local al frontend (no exportable al DS)
│   ├── components/
│   ├── hooks/
│   ├── lib/
│   └── api/                   # axios instance con interceptores
└── design-tokens.css          # importa @gesprecon/ds y agrega overrides locales
```

Reglas operativas:

- **Una página = una ruta = un componente de página**. La página orquesta hooks y compone UI.
- **No `console.log` directo**; usar logger del Anexo C o el logger central del repo (`shared/lib/logger.ts`).
- **`React.lazy` obligatorio para módulos pesados** (>100 KB compilados). Convención: cada subcarpeta de `modules/<x>/pages/` se importa con `lazy` en `routes.tsx`. Fallback con `Suspense` muestra `LoadingFallback` de `@gesprecon/ds`.
- **Rutas hijas** se definen por módulo (`modules/clientes/routes.tsx`) y se montan en `routes.tsx` raíz.

### 2.5. Manejo de estado

| Tipo de estado | Herramienta | Cuándo se usa |
|----------------|-------------|---------------|
| **Server state** (datos del backend) | **TanStack Query 5** | Listados, detalles, comandos. Query keys con factory pattern por módulo. `staleTime` mínimo 5 min para catálogos. |
| **UI state local del componente** | `useState`, `useReducer` | Estados de formulario abierto, dropdown expandido, item hover. |
| **UI state compartido entre componentes lejanos** | **Zustand** stores pequeñas por dominio | Selector de empresa/tenant activo, toggle de tema, layout colapsado. Cada store es mínima (< 10 propiedades). |
| **Formularios** | **React Hook Form + Zod** | Toda entrada de datos del usuario. Validación declarativa, mensajes localizados al español. |
| **Catálogos (largo plazo)** | TanStack Query con `staleTime: Infinity` y `refetchOnWindowFocus: false` | Plan de cuentas, conceptos, festivos, tipos de identificación. |

**Redux explícitamente descartado:** sobre-ingeniería para los frontends Gesprecon. La combinación TanStack Query (server) + Zustand (UI) cubre el 100 % de los casos sin boilerplate.

**Reglas de TanStack Query:**

- Factory de query keys por módulo:

```ts
// modules/clientes/hooks/queryKeys.ts
export const clientesQueryKeys = {
  all: ['clientes'] as const,
  list: (filters: ListarClientesParams) =>
    [...clientesQueryKeys.all, 'list', filters] as const,
  detail: (id: string) =>
    [...clientesQueryKeys.all, 'detail', id] as const,
} as const
```

- `QueryClient` con defaults declarados en `app/providers/QueryProvider.tsx`:
  `refetchOnWindowFocus: false`, `retry: 1`, `staleTime: 60_000`.
- Mutaciones invalidan keys explícitas, nunca `queryClient.invalidateQueries()` sin argumento.

### 2.6. Integración del módulo Comercial como referencia

Comercial vive en su propio repo y produce un bundle estático servido en `https://comercialapp-zkuwzctp.manus.space/clientes`. Aplicando F-Frontend, el módulo se reorganiza en producción como:

- Renombrar el repo a `comercial-ui` (convención §2.2).
- Re-empaquetar el bundle como imagen Docker `gesprecon/comercial-ui:<semver>` (§12).
- Publicar bajo `comercial.<tenant>.gesprecon.local` con Traefik (§13).
- Migrar tokens visuales y componentes base hacia `@gesprecon/ds` (§15.1).
- Reemplazar la auth actual por la cookie HttpOnly de iam-service (§8.1, §15.2).
- Inyectar `X-Tenant-ID` y `X-Correlation-ID` en Axios (§8.2, §15.3).

El plan detallado de alineación está en §15. Hasta que ese plan se ejecute, Comercial vive en su URL actual como **producción autónoma no-conforme**, pero estable y operable.

### 2.7. Decisiones cerradas y diferidas

**Cerradas:**

1. Apps independientes por módulo, no microfrontends.
2. Un repo por frontend con nombre `<servicio>-ui`.
3. Design system compartido vía paquete npm `@gesprecon/ds`.
4. Stack canónico: React 19 + TS + Vite + Tailwind + shadcn/ui + TanStack Query + Zustand + RHF + Zod + Axios + RR-DOM 7.
5. Organización por dominio (`modules/<x>`), no por capa.
6. Lazy loading obligatorio para módulos > 100 KB.
7. Redux descartado.

**Diferidas:**

- Decidir si existe un `suite-shell` mínimo desde el día 1 o se introduce cuando exista el tercer frontend.
- Tipo de registry para `@gesprecon/ds` (GitHub Packages vs registry interno propio).

---

## 3. Bounded contexts de UI

### 3.1. Mapa de bounded contexts del frontend

F-Frontend declara **cinco bounded contexts de UI** alineados 1:1 con los servicios backend que F8 extrae. Cada bounded context es una SPA autocontenida con repositorio propio, ciclo de releases propio, dominio propio y subdominio propio. La frontera de cada UI coincide con la frontera del servicio backend correspondiente: ningún `<servicio>-ui` consume directamente otro servicio que no sea el suyo + `iam-service` (auth) + endpoints transversales de observabilidad y branding.

| `<servicio>-ui` | Servicio backend F8 | Subdominio productivo | Submódulos internos | Tamaño origen (líneas monolito) | Fase F-Frontend |
|-----------------|---------------------|-----------------------|----------------------|-------------------------------|----------------|
| `comercial-ui` | `comercial-service` (no en F8 fase financiera; existente autónomo) | `comercial.<tenant>.gesprecon.local` | clientes, facturación, recaudos, suscriptores | 709 (monolito) + Manus | F-Frontend.1 |
| `dian-ui` | `dian-service` | `dian.<tenant>.gesprecon.local` | configuración, envíos, conciliación, monitoreo | 0 (nuevo; lógica hoy embebida en módulo nómina) | F-Frontend.2 |
| `contabilidad-ui` | `contabilidad-service` | `contabilidad.<tenant>.gesprecon.local` | asientos, libros, comprobantes, estados, cierres | 24 175 | F-Frontend.3 |
| `presupuesto-ui` | `presupuesto-service` | `presupuesto.<tenant>.gesprecon.local` | rubros/BPIN, CDP, RP, OP, PP, modificaciones, reportes, vigencias | 88 390 | F-Frontend.4 |
| `nomina-ui` | `nomina-service` | `nomina.<tenant>.gesprecon.local` | empleados, periodos, novedades, prestaciones, retroactivos, PILA, configuración | 46 493 | F-Frontend.5 |

**Reglas de bounded context (vinculantes para cualquier UI conforme):**

1. **Un repositorio = un bounded context = un servicio backend.** No hay UI que abarque dos servicios; no hay servicio con dos UIs (excepto deprecadas durante cutover).
2. **Comunicación inter-UI sólo por navegación de URL**, nunca por import de código ni por shared store en runtime. Si `presupuesto-ui` necesita mostrar un link "ver nómina origen del CDP", genera `https://nomina.<tenant>.gesprecon.local/periodos/<id>` y deja que el navegador navegue.
3. **Sin sub-app ni iframe entre UIs.** Los `<iframe>` están prohibidos por CSP `frame-ancestors 'none'` (§9.2).
4. **Datos transversales (vigencia activa, tenant, branding, whoami)** se obtienen de endpoints comunes (`iam-service`, `/v1/config/*`), no de otras UIs.
5. **El monolito frontend residual** (módulos no extraídos: contratación, viáticos, beneficiarios, deudores, vigencias, configuración, superadmin, autenticación) sigue siendo una SPA monolítica al cierre de F-Frontend.6. Su separación es fase posterior fuera de alcance.

**Plantilla común de cada sub-sección §3.2–§3.6:**

Cada bounded context de UI se documenta con la misma estructura para permitir comparación y replicación:

- **A. Propósito** — qué resuelve esta UI para el usuario final.
- **B. Servicio backend consumido** — qué F8 service expone los endpoints REST que la UI consume.
- **C. Dominio y URL** — subdominio productivo, dev y staging.
- **D. Submódulos internos** — los `src/modules/<sub>/` internos a esta SPA.
- **E. Rutas top-level** — paths visibles al usuario, derivados de los route files del monolito actual o planificados.
- **F. APIs consumidas** — endpoints REST agrupados por sub-app del backend.
- **G. Eventos backend reflejados** — qué cambios de estado en backend la UI necesita reflejar (vía polling, refetch, WebSocket si está disponible). F-Frontend no consume eventos de RabbitMQ directamente desde el navegador.
- **H. Estado (cliente)** — query keys factories por submódulo, Zustand stores, Contexts.
- **I. Permisos / roles iam-service** — códigos de permiso requeridos para ver/editar/aprobar/anular.
- **J. Lo que NO hace** — boundaries explícitas. Operaciones que el usuario podría esperar pero pertenecen a otra UI.
- **K. Métricas mínimas de salud** — bundle gzip objetivo, LCP p75 objetivo, cobertura mínima.

### 3.2. `comercial-ui` — clientes, facturación, recaudos

#### A. Propósito

`comercial-ui` es la SPA del **ciclo comercial**: gestión de clientes/suscriptores, emisión de facturas, registro y aplicación de recaudos. Es el primer frontend extraído del ecosistema Gesprecon (vive hoy en Manus) y la prueba de viabilidad de la filosofía F-Frontend.

#### B. Servicio backend consumido

- `comercial-service` (existente, autónomo; no extraído por F8 en fase financiera porque ya está fuera del monolito backend).
- Base path: `/v1/comercial/*`.
- Endpoints transversales: `iam-service` (`/v1/auth/*`), `/v1/config/branding`, `/v1/observability/web-vitals`.

#### C. Dominio y URL

| Entorno | URL |
|---------|-----|
| dev | `http://localhost:5173` (proxy a `http://localhost:8080/v1/comercial`) |
| staging | `comercial.staging.gesprecon.local` |
| prod (post F-Frontend.1) | `comercial.<tenant>.gesprecon.local` |
| prod (actual, no conforme) | `https://comercialapp-zkuwzctp.manus.space` |

#### D. Submódulos internos

```
src/modules/
├── clientes/        # alta, edición, búsqueda, anulación
├── suscriptores/    # contratos de suscripción / recurrencia
├── facturas/        # creación, edición, envío, anulación
├── recaudos/        # registro de pagos, aplicación a facturas
└── dashboard/       # KPIs comerciales (facturación del mes, mora, top clientes)
```

#### E. Rutas top-level

| Path | Página | Origen monolito |
|------|--------|------------------|
| `/` | Dashboard comercial | `ComercialDashboardPage.tsx` |
| `/clientes` | Listado de clientes | (nuevo en `comercial-ui`; equivalente al de Manus) |
| `/clientes/:id` | Detalle de cliente | (nuevo) |
| `/suscriptores` | Listado de suscriptores | `SuscriptoresPage.tsx` |
| `/facturacion` | Listado y wizard de facturación | `FacturacionPage.tsx` |
| `/facturacion/:id` | Detalle de factura | (nuevo) |
| `/recaudos` | Registro de recaudos | `RecaudosPage.tsx` |

#### F. APIs consumidas

| Recurso | Métodos | Endpoint |
|---------|---------|----------|
| Clientes | GET/POST/PATCH/DELETE | `/v1/comercial/clientes` y `/v1/comercial/clientes/:id` |
| Suscriptores | GET/POST/PATCH | `/v1/comercial/suscriptores` |
| Facturas | GET/POST/PATCH | `/v1/comercial/facturas` |
| Facturas — anular | POST | `/v1/comercial/facturas/:id/anular` |
| Recaudos | GET/POST | `/v1/comercial/recaudos` |
| Recaudos — aplicar | POST | `/v1/comercial/recaudos/:id/aplicar` |
| Reportes comerciales | GET | `/v1/comercial/reportes/{facturacion,recaudos,cartera}` |
| Tipos identificación (catálogo) | GET | `/v1/comercial/catalogos/tipos-identificacion` (cache `staleTime: Infinity`) |
| Branding por tenant | GET | `/v1/config/branding` |

#### G. Eventos backend reflejados

- `comercial.factura.anulada` → invalidación de `facturasQueryKeys.detail(id)` y `facturasQueryKeys.list`.
- `comercial.recaudo.aplicado` → invalidación de `recaudosQueryKeys.list` y `facturasQueryKeys.list` (factura pasa a estado PAGADA).
- Mecanismo en `comercial-ui` v0: **polling de 30 s** sobre listados activos cuando la pestaña está visible; refetch agresivo al volver a foreground.
- WebSocket / SSE: diferido — se evalúa si la latencia de polling impacta UX.

#### H. Estado

```ts
// modules/clientes/hooks/queryKeys.ts
export const clientesQueryKeys = {
  all: ['clientes'] as const,
  list: (filters: ListarClientesParams) => [...clientesQueryKeys.all, 'list', filters] as const,
  detail: (id: string) => [...clientesQueryKeys.all, 'detail', id] as const,
}

// modules/facturas/hooks/queryKeys.ts
export const facturasQueryKeys = {
  all: ['facturas'] as const,
  list: (filters: ListarFacturasParams) => [...facturasQueryKeys.all, 'list', filters] as const,
  detail: (id: string) => [...facturasQueryKeys.all, 'detail', id] as const,
}
```

Zustand stores:

- `useComercialFiltrosStore` — filtros persistentes de listados (tipo identificación, estado factura, rango de fechas), persistido en `sessionStorage` por pestaña.
- `useWizardFacturaStore` — borrador de factura en construcción (paso, cliente seleccionado, ítems, totales calculados con Decimal.js).

#### I. Permisos / roles iam-service

| Acción | Permiso requerido |
|--------|-------------------|
| Ver listados comerciales | `comercial.ver` |
| Crear cliente | `comercial.clientes.crear` |
| Crear factura | `comercial.facturas.crear` |
| Anular factura | `comercial.facturas.anular` |
| Aplicar recaudo | `comercial.recaudos.aplicar` |
| Ver reportes | `comercial.reportes.ver` |

#### J. Lo que NO hace

- **No emite contabilidad.** El comprobante contable de la factura se genera en `contabilidad-service` al consumir el evento `comercial.factura.emitida`. `comercial-ui` muestra el `numero_comprobante` cuando esté disponible, pero no lo crea ni lo edita.
- **No gestiona impuestos ni catálogos contables.** Esos viven en `contabilidad-ui` o `configuracion` del monolito residual.
- **No emite facturación electrónica DIAN.** El módulo Comercial actual está pensado para facturación local; el envío electrónico es responsabilidad de un módulo separado (no en alcance F-Frontend v0).
- **No gestiona cartera ni cobranza activa.** Los recaudos sólo aplican pagos; la gestión de mora vive en `deudores/` del monolito residual.

#### K. Métricas mínimas de salud

| Métrica | Objetivo |
|---------|----------|
| Bundle inicial gzip | < 350 KB |
| LCP p75 | < 2.0 s |
| INP p75 | < 200 ms |
| Cobertura unit (`services/`, `hooks/`) | ≥ 80 % |
| Cobertura unit global | ≥ 60 % |
| Smoke E2E Playwright | 5 escenarios: home, login, listado clientes, crear factura, registrar recaudo |

### 3.3. `dian-ui` — emisión, envío y conciliación de nómina electrónica

#### A. Propósito

`dian-ui` es la SPA del **ciclo de nómina electrónica DIAN**: configurar credenciales y certificados, generar XML por periodo, firmar y enviar a la DIAN (PRUEBAS o PRODUCCION), reintentar envíos rechazados, conciliar respuestas, monitorear el estado de cada documento.

Es el **primer frontend nuevo construido desde cero** bajo F-Frontend. No tiene origen directo en el monolito frontend actual (hoy las pantallas DIAN viven embebidas dentro de `src/modules/nomina/` — `nominaElectronicaService.ts`). En F-Frontend.2 esas pantallas se extraen a este repo y se rediseñan con la lógica de DIAN ya separada en `dian-service`.

#### B. Servicio backend consumido

- `dian-service` (extraído por F8.2).
- Base path: `/v1/dian/*`.
- Endpoints transversales: `iam-service`, `/v1/config/branding`, `/v1/observability/web-vitals`.
- Eventos backend consumidos (vía polling/refetch): `dian.envio.aceptado`, `dian.envio.rechazado`, `dian.envio.reintentado`.

#### C. Dominio y URL

| Entorno | URL |
|---------|-----|
| dev | `http://localhost:5174` |
| staging | `dian.staging.gesprecon.local` |
| prod | `dian.<tenant>.gesprecon.local` |

#### D. Submódulos internos

```
src/modules/
├── configuracion/     # credenciales DIAN, certificado, ambiente (PRUEBAS/PRODUCCION)
├── envios/            # listado y detalle de envíos por periodo
├── conciliacion/      # cruce de respuestas DIAN vs estado interno
└── monitoreo/         # dashboard de tasa de aceptación, rechazos, tiempos
```

#### E. Rutas top-level

| Path | Página |
|------|--------|
| `/` | Dashboard de envíos (estado por periodo) |
| `/configuracion` | Credenciales, certificado vigente, ambiente |
| `/envios` | Listado de envíos (filtros: periodo, estado, fecha) |
| `/envios/:id` | Detalle de envío: XML enviado, respuesta DIAN, historial de intentos |
| `/envios/:id/reintentar` | Acción modal con confirmación |
| `/conciliacion` | Cruce respuestas vs estado interno |
| `/monitoreo` | KPIs de tasa de aceptación y latencias |

#### F. APIs consumidas

| Recurso | Métodos | Endpoint |
|---------|---------|----------|
| Configuración DIAN | GET/PUT | `/v1/dian/configuracion` |
| Certificado | POST upload | `/v1/dian/certificado` |
| Envíos | GET | `/v1/dian/envios` |
| Envío detalle | GET | `/v1/dian/envios/:id` |
| Reintentar envío | POST | `/v1/dian/envios/:id/reintentar` |
| Anular envío | POST | `/v1/dian/envios/:id/anular` |
| Conciliación | GET | `/v1/dian/conciliacion?periodo=:id` |
| Métricas | GET | `/v1/dian/metricas?desde=...&hasta=...` |

#### G. Eventos backend reflejados

- `dian.envio.aceptado` → invalidar `enviosQueryKeys.detail(id)` y `enviosQueryKeys.list`.
- `dian.envio.rechazado` → invalidar idénticos + notificación toast warning si pestaña visible.
- `dian.envio.reintentado` → reinvalidar detail.
- Mecanismo v0: **polling 5 s** sobre envíos en estado `ENVIANDO` o `EN_VALIDACION`; backoff a 30 s para estados terminales.
- Rate limit: máximo 3 reintentos por hora por periodo (validado en backend; UI lo refleja deshabilitando botón con countdown).

#### H. Estado

```ts
export const enviosDianQueryKeys = {
  all: ['envios-dian'] as const,
  list: (filters) => [...enviosDianQueryKeys.all, 'list', filters] as const,
  detail: (id: string) => [...enviosDianQueryKeys.all, 'detail', id] as const,
  metricas: (rango) => [...enviosDianQueryKeys.all, 'metricas', rango] as const,
}
```

Zustand stores:

- `useDianConfigStore` — config DIAN (ambiente, NIT emisor) cargada al boot; no persistida (cada sesión re-fetcha).
- `useEnviosFiltrosStore` — filtros activos (estado, periodo, rango fechas).

#### I. Permisos / roles iam-service

| Acción | Permiso requerido |
|--------|-------------------|
| Ver envíos | `dian.ver` |
| Configurar credenciales DIAN | `dian.configurar` |
| Cargar certificado | `dian.certificado.cargar` |
| Reintentar envío | `dian.envios.reintentar` |
| Anular envío | `dian.envios.anular` |

`dian.configurar` y `dian.certificado.cargar` son permisos de alto privilegio; recomendación es restringirlos a un único usuario por tenant.

#### J. Lo que NO hace

- **No calcula nómina.** El XML enviado se construye en `dian-service` a partir de los datos que el periodo de nómina ya tiene cerrados; `dian-ui` no edita conceptos, ni totales, ni empleados.
- **No paga.** El pago a empleados es responsabilidad de `nomina-ui`. La aceptación DIAN no implica que el pago se haya ejecutado.
- **No emite facturación electrónica de venta.** Eso es responsabilidad futura de un `dian-ventas-ui` separado fuera del alcance v0.
- **No gestiona PILA.** La planilla PILA es nómina; vive en `nomina-ui /pila`.

#### K. Métricas mínimas de salud

| Métrica | Objetivo |
|---------|----------|
| Bundle inicial gzip | < 250 KB (UI compacta) |
| LCP p75 | < 1.5 s |
| Cobertura unit | ≥ 70 % global |
| Smoke E2E | 4 escenarios: home, config, listar envíos, reintentar envío |
| Tasa de aceptación DIAN visible en dashboard | KPI obligatorio |

### 3.4. `contabilidad-ui` — comprobantes, libros, cierres NICSP/CGN

#### A. Propósito

`contabilidad-ui` es la SPA del **ciclo contable público**: plan de cuentas (CCPET, NICSP), periodos contables, comprobantes manuales y automáticos (Egreso, Ingreso, Diario), libros (mayor, diario, balance de comprobación), estados financieros, homologación contable, conciliaciones, cierres mensuales y anuales, mapeo SUI.

Origen: `frontend/src/modules/contabilidad/` (94 archivos, 24 175 líneas en monolito) extraídos íntegros en F-Frontend.3.

#### B. Servicio backend consumido

- `contabilidad-service` (extraído por F8.3).
- Base path: `/v1/contabilidad/*`.
- Eventos backend consumidos: `contabilidad.comprobante.aprobado`, `contabilidad.periodo.cerrado`, `contabilidad.asiento.automatico.creado`.

#### C. Dominio y URL

| Entorno | URL |
|---------|-----|
| dev | `http://localhost:5175` |
| staging | `contabilidad.staging.gesprecon.local` |
| prod | `contabilidad.<tenant>.gesprecon.local` |

#### D. Submódulos internos

```
src/modules/
├── plan-cuentas/        # CCPET, NICSP, homologación SUI
├── periodos/            # apertura, cierre mensual, cierre anual
├── asientos/            # comprobantes manuales (Egreso, Ingreso, Diario)
├── comprobantes-nomina/ # comprobantes generados desde nomina-service (lectura)
├── libros/              # libro diario, libro mayor, auxiliar
├── balance/             # balance de comprobación
├── estados/             # balance general, estado de resultados, flujo de efectivo
├── conciliacion/        # bancaria, terceros
├── homologacion/        # mapeo CCPET ↔ NICSP, mapeo SUI
└── reportes/            # exportación a Excel y PDF
```

#### E. Rutas top-level

| Path | Origen monolito |
|------|------------------|
| `/` | `ContabilidadDashboardPage.tsx` |
| `/contabilidad-inicial` | Configuración inicial |
| `/plan-cuentas` | `PlanCuentasPage` |
| `/periodos` | `PeriodosContablesPage` |
| `/asientos` | `AsientosContablesPage` |
| `/libro-diario` | (nuevo, derivado de servicio existente) |
| `/libro-mayor` | `LibroMayorPage` |
| `/balance-comprobacion` | `BalanceComprobacionPage` |
| `/estados-financieros` | `EstadosFinancierosPage` |
| `/comprobantes-nomina` | `ComprobantesNominaPage` |
| `/homologacion` | `HomologacionContablePage` |
| `/mapeo-sui` | `MapeoSUIPage` |
| `/exportacion` | `ExportacionReportesPage` |

#### F. APIs consumidas (agrupadas por sub-app)

| Sub-app | Endpoints principales |
|---------|------------------------|
| Plan de cuentas | `GET/POST/PATCH /v1/contabilidad/plan-cuentas`, `GET /v1/contabilidad/plan-cuentas/jerarquia` |
| Periodos | `GET/POST /v1/contabilidad/periodos`, `POST /v1/contabilidad/periodos/:id/cerrar`, `POST /v1/contabilidad/periodos/:id/abrir` |
| Asientos | `GET/POST/PATCH/DELETE /v1/contabilidad/asientos`, `POST /v1/contabilidad/asientos/:id/aprobar`, `POST /v1/contabilidad/asientos/:id/anular` |
| Comprobantes nómina (read-only) | `GET /v1/contabilidad/comprobantes-nomina?periodo=:id` |
| Libros | `GET /v1/contabilidad/libros/diario`, `/mayor?cuenta=:codigo`, `/auxiliar?cuenta=:codigo` |
| Balance comprobación | `GET /v1/contabilidad/balance-comprobacion?fecha=:fecha` |
| Estados financieros | `GET /v1/contabilidad/estados/{balance-general,resultados,flujo-efectivo,patrimonio}` |
| Conciliación | `GET/POST /v1/contabilidad/conciliacion/bancaria` |
| Homologación | `GET/POST /v1/contabilidad/homologacion` |
| Mapeo SUI | `GET/POST /v1/contabilidad/mapeo-sui` |
| Exportación | `POST /v1/contabilidad/exportacion/{excel,pdf}` (backend genera archivo, devuelve URL firmada) |

#### G. Eventos backend reflejados

- `contabilidad.comprobante.aprobado` → invalidar `asientosQueryKeys.detail(id)` y `librosQueryKeys.*`.
- `contabilidad.periodo.cerrado` → invalidar `periodosQueryKeys.list` y `estadosQueryKeys.*`; banner global "Periodo X cerrado".
- `contabilidad.asiento.automatico.creado` (generados por eventos `nomina.pagada.v1`, `presupuesto.rp.expedido.v1`, etc. consumidos por `contabilidad-service`) → invalidar `librosQueryKeys.*` y `balanceQueryKeys.*`.
- Mecanismo v0: **polling 60 s** sobre listados activos; refetch al cerrar/abrir periodo.

#### H. Estado

Query keys factories por sub-app: `planCuentasQueryKeys`, `periodosQueryKeys`, `asientosQueryKeys`, `librosQueryKeys`, `balanceQueryKeys`, `estadosQueryKeys`, `homologacionQueryKeys`, `mapeoSuiQueryKeys`.

Zustand stores:

- `useFiltrosLibrosStore` — cuenta seleccionada, rango de fechas, vigencia (persistido en `sessionStorage`).
- `useWizardAsientoStore` — borrador de asiento en construcción (cabecera + detalles con débito/crédito, validación en vivo de cuadre).
- `useExportacionStore` — estado de jobs de exportación largos (poll del status hasta READY).

Contexts (compartidos con `app/providers/`):

- `VigenciaActivaContext` — vigencia fiscal activa, sincronizada con `iam-service`.
- `PeriodoActivoContext` — periodo contable activo del tenant.

#### I. Permisos / roles iam-service

| Acción | Permiso |
|--------|---------|
| Ver libros y estados | `contabilidad.ver` |
| Crear asiento manual | `contabilidad.asientos.crear` |
| Aprobar asiento | `contabilidad.asientos.aprobar` |
| Anular asiento | `contabilidad.asientos.anular` |
| Cerrar periodo | `contabilidad.periodos.cerrar` |
| Abrir periodo (reabrir) | `contabilidad.periodos.abrir` (alto privilegio) |
| Configurar homologación / mapeo SUI | `contabilidad.homologacion.configurar` |

#### J. Lo que NO hace

- **No genera CDP, RP, OP, PP.** Esos viven en `presupuesto-ui`. Los comprobantes que `contabilidad-ui` muestra como "automáticos" son resultado de eventos consumidos del bus; la UI sólo presenta el asiento ya cuajado.
- **No calcula nómina.** Sólo refleja el comprobante de Egreso de Nómina y el de PILA, generados a partir de eventos de `nomina-service`.
- **No emite facturación.** Eso es `comercial-ui`. La cuenta por cobrar derivada de la factura llega vía evento.
- **No envía a DIAN.** Eso es `dian-ui`.

#### K. Métricas mínimas de salud

| Métrica | Objetivo |
|---------|----------|
| Bundle inicial gzip | < 500 KB (módulo grande; lazy loading por sub-app obligatorio) |
| LCP p75 | < 2.5 s |
| Cobertura `services/` y `hooks/` | ≥ 80 % |
| Cobertura global | ≥ 65 % |
| Smoke E2E | 6 escenarios: home, plan de cuentas, crear asiento manual, libro mayor por cuenta, cerrar periodo (sandbox), exportar PDF |

### 3.5. `presupuesto-ui` — ciclo CDP → RP → OP → PP

#### A. Propósito

`presupuesto-ui` es la SPA del **ciclo presupuestal completo** según Decreto 111/1996: rubros y BPIN, vigencias fiscales, CDP, RP, OP, PP, modificaciones presupuestales (traslados, adiciones, reducciones), ingresos (DRXC, reintegros), pagos no presupuestales, reservas, cierre de vigencia y reportes regulatorios (Contraloría F06/F06A/F07/F07A, ejecución de ingresos, movimientos mensuales).

Es el **frontend más grande del ecosistema F-Frontend** y la fase de extracción de mayor riesgo (F-Frontend.4): 441 archivos y 88 390 líneas en el monolito frontend actual.

#### B. Servicio backend consumido

- `presupuesto-service` (extraído por F8.4).
- Base path: `/v1/presupuestal/*`.
- Eventos backend consumidos: `presupuesto.cdp.expedido.v1`, `presupuesto.cdp.anulado.v1`, `presupuesto.rp.expedido.v1`, `presupuesto.rp.anulado.v1`, `presupuesto.op.causada.v1`, `presupuesto.pp.pagada.v1`, `presupuesto.modificacion.aprobada.v1`, `presupuesto.vigencia.cerrada.v1`.

#### C. Dominio y URL

| Entorno | URL |
|---------|-----|
| dev | `http://localhost:5176` |
| staging | `presupuesto.staging.gesprecon.local` |
| prod | `presupuesto.<tenant>.gesprecon.local` |

#### D. Submódulos internos (refleja la estructura ya existente en `src/modules/presupuestal/`)

```
src/modules/
├── presupuesto/           # rubros, BPIN
├── catalogos/             # catálogos maestros presupuestales
├── catalogos-contables/   # mapeo presupuesto ↔ contabilidad
├── disponibilidades/      # CDP — gestión completa
├── registros/             # RP
├── obligaciones/          # OP
├── pagos/                 # PP
├── pagos-no-presupuestales/
├── modificaciones/        # traslados, adiciones, reducciones
├── ingresos/              # ejecución, DRXC, reintegros
├── reservas/              # presupuestales y de tesorería
├── responsables/
├── vigencias/             # apertura, cierre
├── cierre-vigencia/
└── reportes/              # 10+ reportes (contraloría, ejecución, disponibilidad, movimientos)
```

#### E. Rutas top-level (extraídas de `DashboardRoutes.tsx` actual)

| Path | Origen |
|------|--------|
| `/presupuesto/rubros` | `RubrosPresupuestalesPage` |
| `/presupuesto/bpin` | `GestionBPIN` |
| `/rubros` | (alias) |
| `/ingresos` | Ingresos main |
| `/ingresos/drxc` | `DRXCPage` |
| `/ingresos/reintegros` | `ReintegrosPage` |
| `/cdp` | `DisponibilidadesPage`, `CDPManager` |
| `/cdp/crear` | `CrearCDPPage` |
| `/cdp/:id` | `DetalleCDPPage` |
| `/cdp/:id/editar` | `EditarCDPPage` |
| `/rp` | Listado de Registros Presupuestales |
| `/obligaciones` | `ObligacionesPresupuestalesPage` |
| `/pagos` | Pagos Presupuestales |
| `/pac` | Plan Anual de Caja |
| `/reservas` | Reservas presupuestales |
| `/deducciones` | Deducciones |
| `/ordenes-pago-np` | Pagos no presupuestales |
| `/modificaciones` | `ModificacionesPresupuestalesPage` |
| `/cierre-vigencia` | `CierreVigenciaPage` |
| `/vigencias-futuras` | Compromisos de vigencias futuras |
| `/responsables` | Gestión de responsables presupuestales |
| `/reportes/modificaciones` | Reporte modificaciones |
| `/reportes/ejecucion-ingresos` | Ejecución de ingresos |
| `/reportes/disponibilidad` | Estado de disponibilidad por rubro |
| `/reportes/registro` | Reporte de RPs |
| `/reportes/cdps-por-rubro` | CDPs agrupados |
| `/reportes/rps-por-rubro` | RPs agrupados |
| `/reportes/movimientos-mensuales` | Movimientos mensuales |
| `/reportes/inpanut` | Reporte INPANUT |
| `/reportes/contraloria/f06` | Formato F06 Contraloría |
| `/reportes/contraloria/f06a` | Formato F06A |
| `/reportes/contraloria/f07` | Formato F07 |
| `/reportes/contraloria/f07a` | Formato F07A |

#### F. APIs consumidas (resumen — el detalle completo va en sección "Clientes HTTP por servicio", Fase 4 pendiente)

| Sub-app | Endpoints principales |
|---------|------------------------|
| Rubros / BPIN | `/v1/presupuestal/rubros`, `/v1/presupuestal/bpin` |
| Catálogos | `/v1/presupuestal/catalogos/*` |
| CDP | `/v1/presupuestal/disponibilidades` |
| RP | `/v1/presupuestal/registros` |
| OP | `/v1/presupuestal/obligaciones` |
| PP | `/v1/presupuestal/pagos` |
| Modificaciones | `/v1/presupuestal/modificaciones` |
| Ingresos | `/v1/presupuestal/ingresos`, `/drxc`, `/reintegros` |
| Reservas | `/v1/presupuestal/reservas` |
| Vigencias | `/v1/presupuestal/vigencias` |
| Cierre | `/v1/presupuestal/vigencias/:id/cerrar` |
| Reportes | `/v1/presupuestal/reportes/*` (10+ endpoints) |
| Saldos en vivo | `/v1/presupuestal/rubros/:id/saldo` |

#### G. Eventos backend reflejados

Cada uno invalida los listados y detalles correspondientes. Patrón:

```ts
// Pseudocódigo del refetch reactivo (vía polling cada 30 s mientras la pestaña esté activa)
on('presupuesto.cdp.expedido.v1', () => {
  queryClient.invalidateQueries({ queryKey: cdpQueryKeys.all })
  queryClient.invalidateQueries({ queryKey: rubrosQueryKeys.saldos })
})
```

Eventos clave reflejados en UI:

- CDP expedido / anulado → refetch lista CDP + saldos del rubro afectado.
- RP expedido / anulado → refetch lista RP + saldo del CDP origen + saldos del rubro.
- OP causada → refetch lista OP + saldo RP.
- PP pagada → refetch lista PP + saldo OP.
- Modificación aprobada → refetch saldos de todos los rubros afectados (lista de IDs viene en el payload del evento).
- Vigencia cerrada → banner global "Vigencia X cerrada. No se pueden crear documentos en esta vigencia"; queries de la vigencia cerrada se vuelven read-only.

#### H. Estado

Query keys factories por sub-app (un factory por sub-bounded context). Stores Zustand:

- `useVigenciaActivaStore` — vigencia activa, persistida; `queryClient.clear()` al cambiar.
- `useFiltrosCdpStore`, `useFiltrosRpStore`, etc. — filtros por listado.
- `useWizardModificacionStore` — borrador de modificación presupuestal (tablas aumenta / disminuye, validación de cuadre en vivo).
- `useDashboardKpisStore` — KPIs visibles en home (presupuesto actual, ejecutado, disponible) con refresh corto.

#### I. Permisos / roles iam-service

Granularidad por documento + acción. Catálogo:

- `presupuesto.ver`
- `presupuesto.rubros.{ver,crear,editar,anular}`
- `presupuesto.cdp.{ver,crear,certificar,anular}`
- `presupuesto.rp.{ver,expedir,anular}`
- `presupuesto.op.{ver,causar,anular}`
- `presupuesto.pp.{ver,pagar,anular}`
- `presupuesto.modificaciones.{ver,crear,aprobar,anular}`
- `presupuesto.vigencias.{ver,abrir,cerrar}` (alto privilegio)
- `presupuesto.reportes.ver`

#### J. Lo que NO hace

- **No genera comprobantes contables.** Los emite `contabilidad-service` al consumir eventos.
- **No paga a empleados.** Los PP de nómina son creados por `nomina-service` y propagados vía evento; `presupuesto-ui` los muestra pero no los origina.
- **No envía a DIAN.** Eso es `dian-ui`.
- **No gestiona contratación.** El módulo de contratación permanece en el monolito residual.
- **No emite recibos de caja.** Los ingresos se ejecutan vía DRXC/reintegros pero la emisión del recibo físico vive en otro sistema.

#### K. Métricas mínimas de salud

| Métrica | Objetivo |
|---------|----------|
| Bundle inicial gzip | < 600 KB (módulo más grande; lazy loading por sub-app crítico) |
| LCP p75 | < 2.5 s |
| INP p75 (saldos en vivo) | < 200 ms |
| Cobertura `services/` y `hooks/` | ≥ 80 % |
| Cobertura global | ≥ 65 % |
| Smoke E2E | 7 escenarios: home, crear CDP, expedir RP vinculado, causar OP, pagar PP, modificación aprobada, reporte F06 |

### 3.6. `nomina-ui` — cálculo, aprobación, pago, liquidación, PILA

#### A. Propósito

`nomina-ui` es la SPA del **ciclo de nómina** completo: empleados (alta, datos contractuales, conceptos asignados), periodos (mensual, quincenal, prima, cesantías, vacaciones, liquidación), novedades (incapacidades, licencias, vacaciones, horas extra), cálculo de prestaciones sociales, retroactivos, PILA (planilla integrada de aportes), configuración de conceptos y rubros.

Origen: `frontend/src/modules/nomina/` (141 archivos, 46 493 líneas en monolito). Es el **último frontend extraído** por F-Frontend.5, después de que el resto del ecosistema esté estable.

#### B. Servicio backend consumido

- `nomina-service` (extraído por F8.5, último).
- Base path: `/v1/nomina/*`.
- Eventos backend consumidos: `nomina.periodo.calculado.v1`, `nomina.periodo.aprobado.v1`, `nomina.periodo.pagado.v1`, `nomina.periodo.cerrado.v1`, `nomina.empleado.liquidado.v1`, `nomina.novedad.aplicada.v1`, `nomina.retroactivo.calculado.v1`.

#### C. Dominio y URL

| Entorno | URL |
|---------|-----|
| dev | `http://localhost:5177` |
| staging | `nomina.staging.gesprecon.local` |
| prod | `nomina.<tenant>.gesprecon.local` |

#### D. Submódulos internos

```
src/modules/
├── empleados/        # gestión y detalle
├── periodos/         # listado, cálculo, revisión, aprobación, pago
├── novedades/        # alta, edición, aplicación
├── prestaciones/     # liquidación y pagos de prestaciones
├── retroactivos/     # cálculo y aplicación
├── pila/             # generación de planilla
├── planillas/        # planillas históricas
├── configuracion/    # parámetros generales
├── configuracion-rubros/  # rubros, conceptos
├── simulador/        # cálculo de prueba sin afectar periodo
└── dashboard/        # KPIs (planta, costo nómina mes, novedades pendientes)
```

#### E. Rutas top-level (extraídas de `NominaRoutes.tsx`)

| Path | Origen |
|------|--------|
| `/` | `NominaDashboard` |
| `/empleados` | `EmpleadoManagementPage` |
| `/empleados/:id` | `EmpleadoDetailView` |
| `/liquidacion` | Listado de periodos |
| `/liquidacion/:periodId` | `LiquidacionesDetallePage` |
| `/novedades` | Listado y alta |
| `/prestaciones` | Listado |
| `/prestaciones/liquidar` | `LiquidacionPrestacionesPage` |
| `/prestaciones/:id/pagos` | Pagos de la prestación |
| `/retroactivos` | Wizard de retroactivos |
| `/pila` | `MatrizPilaPage` |
| `/planillas` | Histórico de planillas |
| `/configuracion` | `ConfiguracionNominaPage` |
| `/configuracion-rubros` | `ConfiguracionRubrosPage` |
| `/simulador` | Simulador de cálculo |

#### F. APIs consumidas (resumen por sub-app)

| Sub-app | Endpoints principales |
|---------|------------------------|
| Empleados | `/v1/nomina/empleados`, `/empleados/:id`, `/empleados/:id/conceptos` |
| Periodos | `/v1/nomina/periodos`, `/periodos/:id/calcular`, `/periodos/:id/revisar`, `/periodos/:id/aprobar`, `/periodos/:id/pagar`, `/periodos/:id/cerrar` |
| Novedades | `/v1/nomina/novedades` |
| Prestaciones | `/v1/nomina/prestaciones`, `/prestaciones/:id/liquidar`, `/prestaciones/:id/pagos` |
| Retroactivos | `/v1/nomina/retroactivos` |
| PILA | `/v1/nomina/pila/generar`, `/pila/:id/exportar` |
| Configuración | `/v1/nomina/configuracion`, `/conceptos`, `/rubros` |
| Catálogos | `/v1/nomina/catalogos/{conceptos,entidades-seguridad-social,tipos-contrato}` (largo plazo: `staleTime: Infinity`) |
| Simulación | `/v1/nomina/simulador/calcular` |
| Dashboard | `/v1/nomina/dashboard/kpis` |
| Reportes | `/v1/nomina/reportes/*` |

#### G. Eventos backend reflejados

- `nomina.periodo.calculado.v1` → invalidar `periodosQueryKeys.detail(id)`; toast "Cálculo completado".
- `nomina.periodo.aprobado.v1` → banner persistente "Periodo aprobado; operaciones presupuestales y contables en curso"; refetch de saldos cross-UI (mostrar link a `presupuesto-ui` CDP/RP generados).
- `nomina.periodo.pagado.v1` → estado `PAGADO` visible; habilitar acción "Cerrar periodo".
- `nomina.empleado.liquidado.v1` → refresh detalle empleado + listado prestaciones.
- Mecanismo v0 para operaciones largas (cálculo de periodo, liquidación masiva): **polling 2–5 s** sobre el job ID hasta READY o FAILED.

#### H. Estado

Query keys por sub-app: `empleadosQueryKeys`, `periodosQueryKeys`, `novedadesQueryKeys`, `prestacionesQueryKeys`, `retroactivosQueryKeys`, `pilaQueryKeys`, `configuracionNominaQueryKeys`, `simuladorQueryKeys`.

Zustand stores:

- `useFiltrosEmpleadosStore`, `useFiltrosPeriodosStore`, `useFiltrosNovedadesStore`.
- `useWizardLiquidacionStore` — wizard de liquidación de prestaciones (paso, empleados seleccionados, conceptos).
- `useWizardRetroactivoStore` — wizard de retroactivo (motivo, periodo origen, periodos afectados, diferencial calculado).
- `useCalculoPeriodoStore` — estado de job de cálculo (job_id, progreso, mensajes, started_at).

#### I. Permisos / roles iam-service

Granularidad por etapa del ciclo:

- `nomina.ver`
- `nomina.empleados.{ver,crear,editar,inactivar}`
- `nomina.periodos.{ver,calcular,revisar,aprobar,pagar,cerrar,reabrir}`
- `nomina.novedades.{ver,crear,editar,aplicar,anular}`
- `nomina.prestaciones.{ver,liquidar,pagar,anular}`
- `nomina.retroactivos.{ver,calcular,aplicar}`
- `nomina.pila.{ver,generar,exportar}`
- `nomina.configuracion.{ver,editar}` (alto privilegio)
- `nomina.simulador.usar`
- `nomina.reportes.ver`

Aprobación y cierre de periodo exigen además **doble confirmación** del usuario (palabra clave + checkbox) — ver §10.2.

#### J. Lo que NO hace

- **No envía nómina electrónica a DIAN.** Eso es `dian-ui`. `nomina-ui` muestra el `numero_envio_dian` y enlaza al detalle correspondiente.
- **No genera comprobantes contables.** Los crea `contabilidad-service` al consumir `nomina.periodo.pagado.v1`. `nomina-ui` muestra el `numero_comprobante` cuando esté disponible.
- **No genera CDP ni RP.** Los crea `presupuesto-service` al consumir `nomina.periodo.aprobado.v1`. `nomina-ui` muestra los números y enlaza a `presupuesto-ui`.
- **No paga directamente al banco.** El PP es el documento; la dispersión bancaria es una integración separada (módulo no extraído en F-Frontend.5).
- **No gestiona viáticos.** Eso permanece en el monolito residual.

#### K. Métricas mínimas de salud

| Métrica | Objetivo |
|---------|----------|
| Bundle inicial gzip | < 550 KB (módulo grande; lazy loading por sub-app obligatorio) |
| LCP p75 | < 2.5 s |
| INP p75 (formularios de novedad, simulador) | < 200 ms |
| Cobertura `services/` y `hooks/` | ≥ 80 % |
| Cobertura global | ≥ 65 % |
| Smoke E2E | 7 escenarios: home, listado empleados, calcular periodo (sandbox), aprobar periodo, pagar periodo, generar PILA, liquidar prestación |

### 3.7. Monolito frontend residual (fuera de alcance F-Frontend v0)

Al cierre de F-Frontend.6, el repo `frontend/` original conserva los siguientes módulos como **SPA monolítica residual** servida bajo `app.<tenant>.gesprecon.local` o `legacy.<tenant>.gesprecon.local`:

| Módulo monolito | Archivos | Líneas | Servicio backend | Razón de exclusión v0 |
|-----------------|----------|--------|------------------|----------------------|
| `contratacion` | 38 | 9 928 | (no extraído por F8) | F8 no contempla la extracción del servicio backend de contratación en v0 |
| `viaticos` | 8 | 1 922 | (compartido con backend monolito) | Bajo volumen; fase posterior |
| `beneficiarios` | 30 | 7 967 | Compartido por todos los financieros | Es un dominio transversal; F-Frontend evalúa si exponerlo como sub-app de `iam-service` o de cada UI |
| `deudores` | 14 | 3 232 | (no extraído por F8) | Bajo volumen; fase posterior |
| `vigencias` | 20 | 3 669 | Transversal | El concepto de vigencia es compartido; cada UI lee `vigenciaActiva` de un endpoint común y filtra |
| `configuracion` | 30 | 5 295 | (compartido) | Configuración global multi-módulo; vive en el monolito residual o se mueve a `iam-service` |
| `superadmin` | 25 | 6 203 | (gestión de tenants) | Plataforma; vive en una UI separada o como parte de `iam-service` |
| `autenticacion` | 18 | 3 174 | `iam-service` | Delegada a iam-service; UI residual sirve como pantallas de login si iam no las hostea |
| `gestion-empresas` | 18 | 5 045 | `iam-service` (gestión de empresas/tenants) | Plataforma |
| `usuarios` | 2 | 319 | `iam-service` | Mínimo; pertenece a iam |
| `centros-costos` | 3 | 624 | Transversal | Catálogo; vive en configuración común |
| `dashboard` | 1 | 430 | n/a (UI compuesto) | Vista cross-domain; en F-Frontend pasaría a `suite-shell` si se construye |

**Total monolito residual estimado al cierre de F-Frontend.6:** ≈ 48 000 líneas (≈ 23 % del frontend original).

**Reglas para el monolito residual:**

1. **Sigue desplegándose como una sola SPA** detrás de Traefik en su propio subdominio.
2. **No bloquea releases de los `<servicio>-ui` extraídos.** Su pipeline es independiente.
3. **Consume `@gesprecon/ds`** igual que los demás frontends para evitar fork visual.
4. **Hereda el contrato F-Frontend** en lo posible: cookie HttpOnly de iam, `X-Tenant-ID`, CSP, Web Vitals. Cualquier excepción se documenta.
5. **Plan futuro de descomposición** se escribe en una fase ulterior fuera del alcance de F-Frontend v0; este documento sólo enumera los módulos pendientes.

### 3.8. Comunicación cross-UI

Cuando un usuario en `nomina-ui` necesita ver el CDP generado automáticamente por un periodo aprobado, la UI navega a `presupuesto-ui`. F-Frontend declara los patrones permitidos:

| Patrón | Uso | Implementación |
|--------|-----|----------------|
| **Link directo a otra UI** | Mostrar contexto en otro dominio | `<a href="https://presupuesto.<tenant>.gesprecon.local/cdp/:id" target="_blank" rel="noopener noreferrer">` |
| **Link interno con redirect** | Cuando la URL destino depende de un slug servido por backend | `<a href="${apiResolveLink('cdp', id)}" />` donde `apiResolveLink` consulta `/v1/<dominio>/links/<recurso>/<id>` y devuelve URL final |
| **Deep-link de retorno** | Volver al origen tras consultar otro dominio | El UI origen pasa `?return_to=<url>` en query; el UI destino expone un botón "← Volver" si detecta el param |

**Prohibido:**

- Embeber otra UI en `<iframe>` (CSP `frame-ancestors 'none'`).
- Importar tipos generados de otra UI directamente (cada UI los regenera desde su OpenAPI).
- Sincronizar estado entre dos UIs vía `localStorage` o `BroadcastChannel`. Si una UI necesita reaccionar a un cambio en otra, lo hace vía polling/refetch contra su propio backend (que ya consumió el evento del bus).

### 3.9. Decisiones cerradas y diferidas

**Cerradas:**

1. Cinco bounded contexts de UI: `comercial-ui`, `dian-ui`, `contabilidad-ui`, `presupuesto-ui`, `nomina-ui`.
2. Frontera de cada UI coincide con la frontera del servicio backend correspondiente.
3. Comunicación inter-UI sólo por navegación de URL; sin shared state runtime; sin iframes.
4. Cada UI mantiene su propia query keys factory, sus Zustand stores y sus contexts.
5. El monolito residual conserva los módulos no financieros y se sirve como SPA independiente bajo subdominio propio.
6. Eventos backend se reflejan en UI vía polling/refetch, no vía consumo directo de RabbitMQ desde el navegador.

**Diferidas:**

- WebSocket / SSE para empujar cambios de estado long-running (cálculo de periodo, liquidación masiva): se evalúa si el polling de 2–5 s es suficiente en producción.
- Plan de descomposición del monolito residual: fuera de F-Frontend v0.
- Si `beneficiarios` se convierte en sub-app de `iam-service` o se replica como módulo independiente por UI.

---

## 4. Design system formal y `@gesprecon/ds`

### 4.1. Propósito y alcance

`@gesprecon/ds` es el **design system de Gesprecon publicado como paquete npm interno**. Es el único punto de compartición de código visual entre los frontends del ecosistema. Su objetivo es triple:

1. **Garantizar coherencia visual** entre todos los `<servicio>-ui` sin acoplar bundles en runtime: el cliente que abre `nomina.<tenant>.gesprecon.local` y luego `presupuesto.<tenant>.gesprecon.local` percibe **una sola marca**, aun siendo dos SPAs distintas.
2. **Reducir duplicación de código UI**: cada componente shadcn (Button, DataTable, Dialog, etc.) vive una sola vez en `@gesprecon/ds` y cada UI lo importa. Bug fix en un componente se distribuye por `pnpm update` sin coordinar deploys.
3. **Codificar reglas Gesprecon-específicas**: formato moneda colombiana, validación NIT, fecha hábil con calendario de festivos, banco de hooks `useTenant` / `useCorrelationId` / `useFeatureFlag` que cumplen el contrato F-Frontend sin que cada UI los reimplemente.

**Alcance de `@gesprecon/ds`:**

| Incluido | Excluido |
|----------|----------|
| Tokens visuales (Tailwind theme + CSS custom properties) | Lógica de dominio (nómina, presupuesto, contabilidad) |
| Componentes base shadcn/ui adaptados | Páginas completas o flujos |
| Componentes Gesprecon-específicos transversales (`DataTable`, `FechaInput`, `FiltrosBar`, `MetricCard`) | Componentes ad-hoc de una sola UI |
| Iconografía (re-export `lucide-react`) | Ilustraciones específicas de un dominio |
| Utilitarios (`formatCOP`, `formatFechaCol`, `cn`) | Llamadas Axios o hooks TanStack Query con queryKeys de dominio |
| Hooks transversales (`useTenant`, `useCorrelationId`) | Hooks de un solo módulo |
| Tipos comunes (`PaginatedResponse<T>`, `ProblemDetails`, `Money`) | Tipos generados de OpenAPI de un servicio (viven en cada UI) |
| Validadores Zod transversales (`cedulaSchema`, `nitSchema`, `fechaHabilSchema`) | Validadores Zod de un formulario específico |
| Logger central (`shared/lib/logger.ts` exportado) | Logs de dominio |

**Regla de admisión a `@gesprecon/ds`:** un símbolo entra al paquete si y sólo si dos o más frontends lo usarían sin modificación. Un componente que sirve a una sola UI vive en `<servicio>-ui/src/shared/components/`, no en el DS.

### 4.2. Paquete npm `@gesprecon/ds`

#### Estructura del repositorio `gesprecon-ds`

```
gesprecon-ds/
├── src/
│   ├── components/           # componentes shadcn/ui adaptados + Gesprecon-específicos
│   │   ├── button.tsx
│   │   ├── data-table.tsx
│   │   ├── dialog.tsx
│   │   ├── fecha-input.tsx
│   │   ├── filtros-bar.tsx
│   │   ├── metric-card.tsx
│   │   └── ...
│   ├── hooks/                # hooks transversales
│   │   ├── use-tenant.ts
│   │   ├── use-correlation-id.ts
│   │   └── use-feature-flag.ts
│   ├── lib/
│   │   ├── cn.ts             # clsx + tailwind-merge
│   │   ├── logger.ts         # logger central
│   │   ├── format.ts         # formatCOP, formatFechaCol, formatNumber
│   │   └── api-error.ts      # parser Problem Details
│   ├── schemas/              # validadores Zod transversales
│   │   ├── cedula.ts
│   │   ├── nit.ts
│   │   └── fecha-habil.ts
│   ├── tokens/
│   │   ├── colors.ts         # paleta semántica
│   │   ├── typography.ts
│   │   ├── spacing.ts
│   │   └── motion.ts
│   ├── tailwind-preset.ts    # preset Tailwind 4 consumido por cada UI
│   ├── types/
│   │   ├── paginated.ts
│   │   ├── problem-details.ts
│   │   ├── money.ts
│   │   └── estados.ts
│   ├── index.ts              # re-exports públicos
│   └── styles/
│       ├── base.css          # @import tailwindcss + tokens
│       └── theme.css         # CSS custom properties para branding
├── tests/                    # vitest sobre componentes base
├── stories/                  # Storybook (opcional, diferido a v1)
├── package.json
├── tsconfig.json
├── vite.config.ts            # build con vite library mode
└── CHANGELOG.md
```

#### Publicación

- **Registry**: GitHub Packages privado (`@gesprecon` scope).
- **Acceso**: token de GitHub con scope `read:packages` para consumir, `write:packages` para publicar.
- **Build de la librería**: `vite build --mode lib` produce ESM + tipos `.d.ts`. Tree-shakable: cada componente se exporta de manera independiente para que el bundle de la UI consuma sólo lo usado.
- **Test pre-publicación**: `pnpm run build && pnpm test` obligatorio antes de `pnpm publish`. CI publica automáticamente en push a `main` con tag `v*.*.*`.

#### Consumo desde un frontend

```jsonc
// package.json del frontend
{
  "dependencies": {
    "@gesprecon/ds": "^2.1.0"
  }
}
```

```ts
// uso en código de la UI
import { Button, DataTable, FechaInput, FiltrosBar } from '@gesprecon/ds'
import { useTenant, useCorrelationId } from '@gesprecon/ds/hooks'
import { formatCOP, formatFechaCol, cn } from '@gesprecon/ds/lib'
import { cedulaSchema, nitSchema } from '@gesprecon/ds/schemas'
import type { PaginatedResponse, ProblemDetails, Money } from '@gesprecon/ds/types'
```

```ts
// tailwind.config.ts del frontend
import gespreconPreset from '@gesprecon/ds/tailwind-preset'

export default {
  presets: [gespreconPreset],
  content: [
    './index.html',
    './src/**/*.{ts,tsx}',
    './node_modules/@gesprecon/ds/dist/**/*.js', // necesario para que Tailwind detecte clases del DS
  ],
}
```

### 4.3. Tokens visuales

Los tokens son la **fuente de verdad visual** y se definen una sola vez en `@gesprecon/ds/tokens/*`. Cualquier UI que necesite un color o un spacing **debe** consumir un token; está prohibido escribir valores literales (`#0066cc`, `12px`) en código de aplicación.

#### 4.3.1. Paleta de colores semántica

| Token | Uso | HEX (modo claro) | HEX (modo oscuro, diferido) |
|-------|-----|-------------------|-----------------------------|
| `--color-primary-50` ... `--color-primary-950` | Marca principal Gesprecon | escala azul corporativa | escala invertida |
| `--color-neutral-50` ... `--color-neutral-950` | Fondos, bordes, texto | escala gris fría | escala invertida |
| `--color-success` | Estados positivos (aprobado, pagado) | `#16a34a` | `#22c55e` |
| `--color-warning` | Estados de aviso (vencido pronto, sin pagar) | `#f59e0b` | `#fbbf24` |
| `--color-danger` | Estados negativos (anulado, rechazado) | `#dc2626` | `#ef4444` |
| `--color-info` | Estados informativos | `#0284c7` | `#0ea5e9` |
| `--color-financial` | Resaltado de cifras monetarias | `--color-primary-700` | invertido |
| `--color-bg-base` | Fondo de página | `--color-neutral-50` | `--color-neutral-900` |
| `--color-bg-elevated` | Cards y dialogs | `#ffffff` | `--color-neutral-800` |
| `--color-text-primary` | Texto principal | `--color-neutral-900` | `--color-neutral-50` |
| `--color-text-secondary` | Texto secundario | `--color-neutral-600` | `--color-neutral-400` |
| `--color-text-muted` | Texto desactivado | `--color-neutral-400` | `--color-neutral-600` |
| `--color-border-default` | Bordes y separadores | `--color-neutral-200` | `--color-neutral-700` |
| `--color-focus-ring` | Anillo de foco accesible | `--color-primary-500` | invertido |

**Regla de uso:**

- **Nunca color hex literal en componentes.** Sólo `bg-primary-600`, `text-neutral-900`, `border-success`.
- **Colores de feedback** (`success`, `warning`, `danger`, `info`) son **fijos**: branding por tenant no puede modificarlos (§4.8). Razón: accesibilidad y consistencia de significado.
- **Color primary** sí es modificable por tenant (override de CSS custom property en runtime).

#### 4.3.2. Tipografía

| Token | Uso | Familia | Tamaño | Line-height | Weight |
|-------|-----|---------|--------|-------------|--------|
| `--font-sans` | Texto general | `Inter, ui-sans-serif, system-ui, sans-serif` | — | — | — |
| `--font-mono` | Cifras tabulares, código | `JetBrains Mono, ui-monospace` | — | — | — |
| `--text-xs` / `text-xs` | Auxiliar, captions | — | 12 px | 16 px | 400 |
| `--text-sm` / `text-sm` | Cuerpo secundario | — | 14 px | 20 px | 400 |
| `--text-base` / `text-base` | Cuerpo principal | — | 16 px | 24 px | 400 |
| `--text-lg` / `text-lg` | Subtítulos | — | 18 px | 28 px | 500 |
| `--text-xl` / `text-xl` | Títulos de tarjeta | — | 20 px | 28 px | 600 |
| `--text-2xl` / `text-2xl` | Encabezados de página | — | 24 px | 32 px | 700 |
| `--text-3xl` / `text-3xl` | Hero / cifras destacadas | — | 30 px | 36 px | 700 |
| `--text-4xl` / `text-4xl` | Cifras de KPI grandes | — | 36 px | 40 px | 700 |

**Reglas:**

- Tipografía única (`Inter`) self-hosted en `@gesprecon/ds/styles/fonts/`; nunca CDN externa.
- Subset Latin Extended para soportar caracteres colombianos (`ñ`, vocales acentuadas).
- `font-feature-settings: 'tnum'` activado para cifras monetarias y tablas: ancho de dígito tabular obligatorio.

#### 4.3.3. Spacing

Sigue la escala 4-px de Tailwind. Tokens:

| Token Tailwind | Valor | Uso típico |
|----------------|-------|------------|
| `0.5` | 2 px | gaps mínimos |
| `1` | 4 px | padding interno botones pequeños |
| `2` | 8 px | gap entre elementos cercanos |
| `3` | 12 px | padding lateral input |
| `4` | 16 px | padding card, gap por defecto |
| `6` | 24 px | padding sección |
| `8` | 32 px | gap entre cards |
| `12` | 48 px | espaciado entre secciones de página |
| `16` | 64 px | gap hero / vacío significativo |

#### 4.3.4. Radius, sombras, motion

| Token | Valor |
|-------|-------|
| `--radius-sm` | 4 px (inputs, badges pequeñas) |
| `--radius-md` | 6 px (botones, cards) |
| `--radius-lg` | 8 px (dialogs, popovers) |
| `--radius-xl` | 12 px (sheets) |
| `--shadow-sm` | `0 1px 2px rgb(0 0 0 / 0.05)` |
| `--shadow-md` | `0 4px 6px -1px rgb(0 0 0 / 0.1)` |
| `--shadow-lg` | `0 10px 15px -3px rgb(0 0 0 / 0.1)` |
| `--shadow-elevated` | `--shadow-lg` (dialogs, sheets) |
| `--ease-out` | `cubic-bezier(0.16, 1, 0.3, 1)` |
| `--ease-in-out` | `cubic-bezier(0.4, 0, 0.2, 1)` |
| `--duration-fast` | 150 ms |
| `--duration-base` | 200 ms |
| `--duration-slow` | 300 ms |

**Animaciones**: prefieren `transform` y `opacity`; nunca `top` / `left` / `width` (causa reflow). Componentes Radix vienen pre-cableados con tokens motion.

#### 4.3.5. Breakpoints

| Token Tailwind | Min width | Dispositivo objetivo |
|----------------|-----------|----------------------|
| `sm` | 640 px | móvil grande / tablet portrait |
| `md` | 768 px | tablet landscape |
| `lg` | 1024 px | laptop |
| `xl` | 1280 px | desktop estándar (mayoría de usuarios Gesprecon) |
| `2xl` | 1536 px | desktop ancho / pantallas contables grandes |

**Política de responsive:** los frontends financieros (presupuesto, contabilidad, nómina) están **diseñados para `lg`+**. Móvil es soporte mínimo (login, dashboard de KPIs, consulta de un periodo). Operaciones críticas (aprobar nómina, expedir CDP, cerrar periodo) **bloquean ejecución bajo `lg`** y muestran banner "Use una pantalla más amplia".

#### 4.3.6. Z-index

Escala documentada en `@gesprecon/ds/tokens/z-index.ts`:

| Token | Valor | Uso |
|-------|-------|-----|
| `--z-base` | 0 | contenido normal |
| `--z-sticky` | 10 | headers sticky, sidebars |
| `--z-dropdown` | 20 | dropdowns, selects |
| `--z-overlay` | 30 | tooltips |
| `--z-modal-backdrop` | 40 | backdrop dialog |
| `--z-modal` | 50 | dialog, sheet |
| `--z-toast` | 60 | toasts (sonner) |
| `--z-top` | 100 | reservado para banners críticos (vigencia cerrada, conexión perdida) |

**Regla:** prohibido `z-index` literal en código de UI. Usar token o clases utilitarias del DS.

### 4.4. Catálogo de componentes

#### 4.4.1. Componentes base shadcn/ui (heredados y adaptados)

Inventariados desde `frontend/src/components/ui/` del monolito actual; todos pasan a `@gesprecon/ds/components/`:

| Componente | Radix primitive | Propósito | Notas Gesprecon |
|------------|------------------|-----------|------------------|
| `Accordion` | `@radix-ui/react-accordion` | Secciones colapsables | — |
| `Alert` / `AlertDialog` | `@radix-ui/react-alert-dialog` | Mensajes y confirmaciones destructivas | Usado para anular, cerrar vigencia |
| `AspectRatio` | `@radix-ui/react-aspect-ratio` | Contenedores con proporción fija | — |
| `Avatar` | `@radix-ui/react-avatar` | Foto / iniciales de usuario | — |
| `Badge` | (sin Radix; CVA) | Estados breves | Variantes: `default`, `success`, `warning`, `danger`, `info`, `outline` |
| `Button` | `@radix-ui/react-slot` + CVA | Acciones | Variantes: `default`, `secondary`, `outline`, `ghost`, `destructive`, `link`. Sizes: `sm`, `md`, `lg`, `icon` |
| `Calendar` | `react-day-picker` | Selector de fecha | Localizado `es-CO`; festivos resaltados |
| `Card` | (sin Radix) | Contenedor de contenido | `Card`, `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`, `CardFooter` |
| `Carousel` | `embla-carousel-react` | Slider | Uso restringido (dashboards, no flujos críticos) |
| `Checkbox` | `@radix-ui/react-checkbox` | Selección booleana | — |
| `CloseButton` | (custom) | Botón cerrar con icono X | Usado en dialogs y sheets |
| `Collapsible` | `@radix-ui/react-collapsible` | Sección expandible inline | — |
| `Command` | `cmdk` | Paleta de comandos / búsqueda combobox | Base de selectores con búsqueda (rubros, cuentas, empleados) |
| `ContextMenu` | `@radix-ui/react-context-menu` | Menú contextual (right-click) | Uso esporádico |
| `Dialog` | `@radix-ui/react-dialog` | Modal | `Dialog`, `DialogTrigger`, `DialogContent`, `DialogHeader`, `DialogTitle`, `DialogDescription`, `DialogFooter` |
| `DropdownMenu` | `@radix-ui/react-dropdown-menu` | Menú desplegable | Acciones de fila en tablas |
| `Form` / `FormComponents` | RHF + Zod | Wrapper de formulario | `Form`, `FormField`, `FormItem`, `FormLabel`, `FormControl`, `FormDescription`, `FormMessage` |
| `HoverCard` | `@radix-ui/react-hover-card` | Tarjeta al hover | Detalle de empleado, beneficiario |
| `Input` | (sin Radix) | Campo de texto | Variantes: `default`, `error`, `disabled` |
| `InputOTP` | `input-otp` | OTP para 2FA | Si iam-service exige 2FA |
| `Label` | `@radix-ui/react-label` | Etiqueta accesible | — |
| `LoadingSpinner` | (custom) | Spinner accesible | Solo permitido en navegación inicial; resto usa Skeleton |
| `NavigationMenu` | `@radix-ui/react-navigation-menu` | Menú principal | Sidebar lateral en el shell |
| `Pagination` | (custom) | Paginación de tablas | Soporta `?page=N&page_size=M` del backend |
| `Popover` | `@radix-ui/react-popover` | Contenido flotante | Filtros, mini-formularios |
| `Progress` | `@radix-ui/react-progress` | Barra de progreso | Cálculo de periodo de nómina, exportación |
| `RadioGroup` | `@radix-ui/react-radio-group` | Opciones mutuamente exclusivas | — |
| `ScrollArea` | `@radix-ui/react-scroll-area` | Scroll personalizado | Tablas largas, listas |
| `Select` | `@radix-ui/react-select` | Selector simple | Para combobox con búsqueda preferir `Command` |
| `Separator` | `@radix-ui/react-separator` | Línea divisoria | — |
| `Sheet` | `@radix-ui/react-dialog` (rol drawer) | Drawer lateral | Filtros avanzados, detalle expandido |
| `Sidebar` | (custom + Radix) | Sidebar de navegación | Layout principal del shell o de cada UI |
| `Skeleton` | (sin Radix) | Placeholder de carga | Obligatorio durante `isPending` (§10) |
| `Slider` | `@radix-ui/react-slider` | Selector numérico | Uso esporádico |
| `Sonner` / `Toaster` | `sonner` | Toasts | Único sistema de toast permitido |
| `Switch` | `@radix-ui/react-switch` | Toggle booleano | — |
| `Table` | (custom) | Tabla básica | Para tablas con paginación/sort/filtros usar `DataTable` |
| `Tabs` | `@radix-ui/react-tabs` | Pestañas | Sub-navegación dentro de página |
| `Textarea` | (sin Radix) | Texto multilínea | Validaciones Zod aplicables |
| `Tooltip` | `@radix-ui/react-tooltip` | Tooltip accesible | Trigger por foco y hover |

#### 4.4.2. Componentes Gesprecon-específicos

Estos componentes encapsulan patrones repetidos en el dominio Gesprecon y heredan reglas de `CLAUDE.md`:

| Componente | Propósito | Patrón cubierto |
|------------|-----------|------------------|
| `DataTable<T>` | Tabla con paginación servidor, ordenamiento, filtros, selección | Base TanStack Table 8; consume `PaginatedResponse<T>` directamente; soporta paginación servidor con query string `?page=N&page_size=M` |
| `FechaInput` | Input de fecha con validación de día hábil colombiano | Wrap `react-day-picker` + `fechaHabilSchema`; muestra festivos del año en calendario; localizado `es-CO` |
| `FiltrosBar` | Barra de filtros típica (rango fechas, estado, tenant) | Sincroniza filtros con URL query string para deep-link |
| `MetricCard` | Tarjeta KPI con cifra grande + delta | Usa `formatCOP` y `font-mono tabular-nums` |
| `StatsCard` | Tarjeta de estadística con icono + tendencia | Variante de `MetricCard` |
| `EstadoBadge` | Badge con estado de documento financiero | Variantes mapeadas a estados estándar: `BORRADOR`, `ELABORADO`, `EXPEDIDO`, `EJECUTADO`, `PAGADO`, `ANULADO`, `CERRADO` |
| `MoneyDisplay` | Renderizado de `Money` con formato COP | Acepta `Decimal` o string; aplica `formatCOP` |
| `BeneficiarioSelector` | Combobox de beneficiarios con búsqueda | Base `Command`; búsqueda servidor con debounce 300 ms |
| `RubroSelector` | Combobox jerárquico de rubros presupuestales | Muestra saldo disponible en cada item; deshabilita rubros tipo no-C |
| `VigenciaSelector` | Selector de vigencia fiscal activa | Lee de `useVigenciaActiva`; bloquea selección de vigencia `CERRADA` |
| `EmpresaSelector` | Selector de tenant para usuarios multi-tenant | Al cambiar, dispara `queryClient.clear()` y reset de stores |
| `ConfirmacionDestructiva` | Dialog estandarizado para acciones destructivas | Doble confirmación: checkbox + palabra clave tipeada (`APROBAR`, `ANULAR`, `CERRAR`) |
| `LoadingFallback` | Fallback estándar para `<Suspense>` | Usa `LoadingSpinner` + texto contextual |
| `ErrorBoundaryFallback` | Fallback estándar para errores de render | Reporta a observabilidad (§11); muestra "Algo salió mal" + botón recargar |
| `SafeHtml` | Sanitizador para HTML del usuario | DOMPurify perfil estricto (§9) |
| `ExportButton` | Botón con dropdown Excel/PDF | Maneja polling de job de exportación + descarga de URL firmada |

#### 4.4.3. Reglas de uso

1. **Composición sobre extensión**: si necesitas algo similar a `Button`, **compón** con `cn()` y props; no crees `MyButton`.
2. **`asChild` de Radix**: usar `<Button asChild><Link to="/x">Ver</Link></Button>` en lugar de wrappear.
3. **`forwardRef` obligatorio** para todos los componentes del DS (compatibilidad con refs de RHF y autofocus).
4. **`displayName` obligatorio** (útil en DevTools).
5. **Storybook como contrato**: cada componente del DS expone al menos 3 stories (default, variantes, estados de error/loading). Storybook se publica como artifact de CI (no como sitio público en v0).

### 4.5. Hooks transversales

Hooks que cualquier UI conforme consume del DS en lugar de reimplementar:

| Hook | Firma | Propósito |
|------|-------|-----------|
| `useTenant()` | `() => { id: string, slug: string, nombre: string, modulosContratados: string[] }` | Lee tenant activo del store; obtenido de `whoami` al boot |
| `useChangeTenant()` | `() => (newTenantId: string) => Promise<void>` | Cambia tenant: limpia QueryClient, resetea Zustand stores, refetch `whoami` |
| `useCorrelationId()` | `() => string` | Devuelve correlation ID de la sesión; genera UUID v4 si no existe |
| `useFeatureFlag(flag: string)` | `(flag: string) => boolean` | Consulta `whoami.feature_flags[flag]`; reactivo |
| `useVigenciaActiva()` | `() => { id: string, anio: number, estado: 'ABIERTA' \| 'CERRADA' }` | Vigencia fiscal activa del tenant |
| `usePermission(codigo: string)` | `(codigo: string) => boolean` | Verifica permiso en `whoami.permisos`; usado para esconder botones (§5.3) |
| `useDebouncedValue<T>(value, ms)` | `(value: T, ms: number) => T` | Debounce genérico, base para búsquedas |
| `useMediaQuery(query)` | `(query: string) => boolean` | Reactividad a breakpoints |
| `useLogger()` | `() => { debug, info, warn, error }` | Logger contextualizado con `correlation_id` y `route` actuales |
| `useToast()` | (vía sonner) | Wrapper que ya inyecta `correlation_id` en cada toast de error |
| `useApiError(error)` | `(error: unknown) => ParsedError` | Parser de errores Axios → `ProblemDetails` |

### 4.6. Utilitarios y tipos comunes

#### 4.6.1. Utilidades de formato

```ts
// formatCOP(value: Money | Decimal | string | number, options?): string
formatCOP('1234567.89')                  // "$ 1.234.567,89"
formatCOP('1234567', { sinDecimales: true }) // "$ 1.234.567"
formatCOP(0)                              // "$ 0,00"

// formatFechaCol(date: Date | string, format?): string
formatFechaCol('2026-05-19')              // "19/05/2026"
formatFechaCol('2026-05-19', 'long')      // "martes, 19 de mayo de 2026"
formatFechaCol('2026-05-19', 'iso')       // "2026-05-19"

// formatNumber(value, opciones)
// formatPorcentaje(value)
// formatDocumentoIdentidad(tipo, numero)  → "CC 1.234.567.890"
```

#### 4.6.2. Utilidad `cn()`

```ts
import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}
```

Idéntica a la del monolito actual (`frontend/src/lib/utils.ts`).

#### 4.6.3. Tipos comunes exportados

```ts
// types/paginated.ts
export type PaginatedResponse<T> = {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

// types/problem-details.ts (RFC 7807)
export type ProblemDetails = {
  type: string
  title: string
  status: number
  detail?: string
  instance?: string
  errors?: Record<string, string[]>
  correlation_id?: string
}

// types/money.ts
export type Money = string // Decimal string, ej. "1234567.89"
// Toda operación monetaria usa Decimal.js o decimal.js-light en el frontend.
// Nunca number para dinero (§4.7 de CLAUDE.md: "No usar float").

// types/estados.ts (union types, NO enum)
export type EstadoCDP = 'ELABORADO' | 'CERTIFICADO' | 'ANULADO' | 'EXPIRADO'
export type EstadoRP  = 'BORRADOR' | 'EXPEDIDO' | 'EJECUTADO' | 'ANULADO'
export type EstadoOP  = 'ELABORADA' | 'CAUSADA' | 'PAGADA' | 'ANULADA'
export type EstadoPP  = 'BORRADOR' | 'PAGADA' | 'ANULADA'
export type EstadoPeriodoNomina =
  | 'BORRADOR' | 'CALCULADO' | 'REVISADO' | 'APROBADO' | 'PAGADO' | 'CERRADO' | 'ANULADO'
export type EstadoVigencia = 'ABIERTA' | 'CERRADA' | 'PREPARACION'
```

### 4.7. Validadores Zod compartidos

```ts
// schemas/cedula.ts
export const cedulaSchema = z.string()
  .regex(/^\d{6,12}$/, 'Cédula debe ser 6 a 12 dígitos')

// schemas/nit.ts — con dígito de verificación colombiano
export const nitSchema = z.string()
  .regex(/^\d{9,10}-\d$/, 'NIT debe tener formato XXXXXXXXX-D')
  .refine(validarDigitoVerificacion, 'Dígito de verificación inválido')

// schemas/fecha-habil.ts
export const fechaHabilSchema = z.string()
  .pipe(z.coerce.date())
  .refine(esFechaHabilColombiana, 'La fecha debe ser día hábil (no festivo ni fin de semana)')

// schemas/identificacion.ts
export const tipoIdentificacionSchema = z.enum([
  'CC', 'TI', 'PAS', 'CE', 'DNI', 'RUT', 'NIT', 'OTRO',
])

// schemas/money.ts — Decimal positivo string
export const moneySchema = z.string()
  .regex(/^\d+(\.\d{1,2})?$/, 'Monto inválido (máx 2 decimales)')
```

El catálogo de festivos colombianos (calendario completo) vive como **dato versionado** en `@gesprecon/ds/data/festivos-colombia.ts`, regenerado anualmente con el algoritmo Computus (CLAUDE.md §"Festivos colombianos").

### 4.8. Branding por tenant

Cada tenant puede sobreescribir un subconjunto de tokens en **runtime**, sin rebuild del DS. Flujo:

1. Al boot, cada UI llama `GET /v1/config/branding` (autenticado, con `X-Tenant-ID`).
2. Respuesta:
   ```json
   {
     "logo_url": "https://cdn.<tenant>.gesprecon.local/logo.svg",
     "color_primary": "#1e40af",
     "color_secondary": "#9333ea",
     "tipografia": "Inter",
     "nombre_comercial": "PowerNomina"
   }
   ```
3. UI aplica los valores a `:root` como CSS custom properties:
   ```ts
   document.documentElement.style.setProperty('--color-primary-600', branding.color_primary)
   document.documentElement.style.setProperty('--color-primary-700', shade(branding.color_primary, -10))
   document.documentElement.style.setProperty('--color-primary-500', shade(branding.color_primary, +10))
   document.title = branding.nombre_comercial
   ```
4. Si la respuesta falla, fallback al branding por defecto del DS y reporte a observabilidad.

**Tokens overrideables:**

- `--color-primary-*` (paleta completa derivada de `color_primary` con shades calculadas).
- `--font-sans` (dentro del set permitido: `Inter`, `Roboto`, `Source Sans 3`).
- Logo y nombre comercial.

**Tokens NO overrideables (fijos por accesibilidad y semántica):**

- Colores de feedback: `--color-success`, `--color-warning`, `--color-danger`, `--color-info`.
- Tipografía monoespaciada (`--font-mono`).
- Escala de spacing, radius, sombras.
- Tokens z-index.

**Cache de branding:** `localStorage` con TTL 24 h por `tenant_id`. Refresh forzado en cambio de tenant o tras update administrativo (evento `iam.tenant.branding_updated`).

### 4.9. Versionado SemVer y política de bumps

`@gesprecon/ds` sigue **SemVer estricto**. Bumps:

| Tipo | Cuándo | Acción del frontend |
|------|--------|--------------------|
| **PATCH** (`2.1.0` → `2.1.1`) | Bugfix interno sin cambio de API ni de aspecto perceptible | `pnpm update @gesprecon/ds` automático; sin revisión necesaria |
| **MINOR** (`2.1.0` → `2.2.0`) | Componente o token nuevo; cambio de aspecto menor (ej. ajuste de sombra) | Opt-in en cada frontend; CHANGELOG documenta lo nuevo |
| **MAJOR** (`2.x` → `3.0.0`) | Cambio breaking: remoción de componente, rename de prop, cambio de token semántico, cambio de paleta | PR explícito por frontend con migración guiada; anuncio 4 semanas antes |

**Convenciones de release del DS:**

- Branches: `main` (estable) + `next` (próximo major).
- `CHANGELOG.md` siguiendo [Keep a Changelog](https://keepachangelog.com/).
- Tags git anotados (`v2.1.3`).
- GitHub Release con assets: tarball del paquete + diff visual de Storybook (cuando exista).
- Política de soporte: la versión `N` y `N-1` reciben patches; `N-2` solo security fixes 90 días; `N-3` end-of-life.

**Anti-patrones prohibidos:**

- Versiones `git+ssh://...` o `file:../gesprecon-ds` en producción. Sólo versiones publicadas en GHCR/npm registry.
- `pnpm overrides` para forzar resolución a una versión específica del DS sin justificación documentada.
- Importar de `@gesprecon/ds/src/...` (paths privados). Sólo paths públicos exportados.

### 4.10. Governance y proceso de contribución

#### Roles

- **Owner del DS**: 1 mantenedor con permisos de publicación a GHCR. Revisa todos los PRs y aprueba majors.
- **Contributors**: cualquier desarrollador Gesprecon que mantenga un `<servicio>-ui` puede abrir PR al DS.
- **CODEOWNERS** del repo `gesprecon-ds`: archivo en raíz que requiere review del owner para cambios en `tokens/`, `tailwind-preset.ts`, `index.ts`.

#### Proceso para agregar un componente al DS

1. **RFC corto** (un issue): justifica que ≥ 2 frontends lo usarán; describe API propuesta.
2. **Review del owner**: confirma encaje en `@gesprecon/ds` (regla §4.1).
3. **Implementación**: PR con componente + stories + tests.
4. **Aceptación**: owner aprueba y mergea; CI publica nueva versión `MINOR`.
5. **Adopción**: cada frontend que lo necesite actualiza `pnpm update` y consume.

#### Proceso para deprecar / eliminar

1. **Marcar `@deprecated`** en JSDoc con sustituto sugerido durante una versión `MINOR`.
2. **Anunciar en CHANGELOG**: "deprecada en `v2.5`, removida en `v3.0`".
3. **Período mínimo de deprecation**: 1 major (≈ 6 meses calendario).
4. **Remoción**: en el siguiente major con entry explícita en `CHANGELOG` (sección `### Removed`) y guía de migración.

#### Política de issues

- Bugs visuales: P2; SLA respuesta 1 semana.
- Regresión funcional: P1; SLA respuesta 24 h.
- Falla de accesibilidad detectada por axe-core: P1.
- Feature request: P3; evaluada trimestralmente.

### 4.11. Integración del DS con cada `<servicio>-ui`

#### Instalación

```bash
pnpm add @gesprecon/ds@^X.Y.Z
```

#### Configuración mínima

1. **Tailwind preset:**
   ```ts
   // tailwind.config.ts
   import gespreconPreset from '@gesprecon/ds/tailwind-preset'
   export default {
     presets: [gespreconPreset],
     content: [
       './index.html',
       './src/**/*.{ts,tsx}',
       './node_modules/@gesprecon/ds/dist/**/*.js',
     ],
   }
   ```

2. **Import del CSS base** en `src/main.tsx`:
   ```ts
   import '@gesprecon/ds/styles/base.css'
   import '@gesprecon/ds/styles/theme.css'
   import './index.css'   // overrides locales mínimos
   ```

3. **Provider raíz** en `app/providers/`:
   ```tsx
   import { TenantProvider, BrandingProvider, ToastProvider } from '@gesprecon/ds'

   export const Providers = ({ children }) => (
     <TenantProvider>
       <BrandingProvider>
         <ToastProvider>{children}</ToastProvider>
       </BrandingProvider>
     </TenantProvider>
   )
   ```

#### Override local controlado

Cada UI puede:

- Definir variables CSS adicionales en `src/index.css` que **no** colisionen con tokens del DS.
- Crear componentes locales en `src/shared/components/` que **componen** componentes del DS pero no los reemplazan globalmente.

Cada UI **no puede**:

- Re-exportar un componente del DS con el mismo nombre pero comportamiento distinto.
- Sobreescribir clases Tailwind del DS con `!important`.
- Modificar tokens en runtime fuera del flujo `BrandingProvider`.

### 4.12. Migración del monolito actual hacia `@gesprecon/ds`

El monolito hoy tiene **49 componentes UI base** en `frontend/src/components/ui/` y utilitarios en `frontend/src/lib/utils.ts`. La migración a `@gesprecon/ds` ocurre en F-Frontend.0:

| Origen monolito | Destino DS | Acción |
|-----------------|------------|--------|
| `components/ui/*.tsx` (49 archivos) | `@gesprecon/ds/components/` | Copiar + ajustar imports + agregar `forwardRef` y `displayName` faltantes; agregar Stories básicas |
| `components/ui/data-table.tsx` | `@gesprecon/ds/components/data-table.tsx` | Generalizar para consumir `PaginatedResponse<T>` directamente |
| `components/ui/fecha-input.tsx` | `@gesprecon/ds/components/fecha-input.tsx` | Cablear con `fechaHabilSchema` + calendario festivos |
| `components/ui/gesprecon-filters.tsx` | `@gesprecon/ds/components/filtros-bar.tsx` | Renombrar a `FiltrosBar`; sincronizar con URL |
| `components/ui/gesprecon-table.tsx` | (fusiona con `DataTable`) | Consolidar; deprecar `gesprecon-table` |
| `components/ui/metric-card.tsx` + `stats-card.tsx` | `@gesprecon/ds/components/metric-card.tsx` + `stats-card.tsx` | Trasladar tal cual |
| `lib/utils.ts` (`cn`) | `@gesprecon/ds/lib/cn.ts` | Idéntico |
| `utils/logger.ts` | `@gesprecon/ds/lib/logger.ts` | Trasladar; mantener firma |
| `services/api.ts` interceptores Axios | `@gesprecon/ds/lib/api/` | Mover; exportar instancia factory |
| `hooks/useTenant.ts` (si existe) | `@gesprecon/ds/hooks/use-tenant.ts` | Generalizar; consumir `whoami` |
| `styles/colors.ts` | `@gesprecon/ds/tokens/colors.ts` | Convertir a escala semántica completa |
| `tailwind.config.ts` (parte de tema) | `@gesprecon/ds/tailwind-preset.ts` | Extraer preset |

**Plan F-Frontend.0 — etapas de la migración:**

| Semana | Hito |
|--------|------|
| 1 | Crear repo `gesprecon-ds`; setup vite library mode + tipos + CI a GHCR |
| 1 | Mover tokens (`colors`, `typography`, `spacing`, `motion`, `z-index`); publicar `@gesprecon/ds@0.1.0` con sólo tokens |
| 1 | Mover componentes base shadcn (49 archivos); publicar `@0.2.0` |
| 2 | Refactor del monolito frontend para consumir `@gesprecon/ds` en lugar de `@/components/ui/*` (codemod con `jscodeshift`) |
| 2 | Smoke regression: visual diff entre commit pre y post (Playwright screenshot); aceptación si delta < 1 px |
| 2 | Publicar `@gesprecon/ds@1.0.0` (release estable) |
| 2 | Tag de baseline; cualquier nuevo `<servicio>-ui` arranca de aquí |

**Salvaguardas:**

- Antes de borrar `frontend/src/components/ui/`, ejecutar `pnpm build:check` + smoke E2E completo + visual regression de las 10 pantallas más usadas.
- Si la migración falla en un módulo, el módulo conserva su import local hasta resolverse; el resto avanza.

### 4.13. Decisiones cerradas y diferidas

**Cerradas:**

1. `@gesprecon/ds` es paquete npm interno único; cinco frontends + monolito residual lo consumen.
2. Publicación en GitHub Packages privado scope `@gesprecon`.
3. Tokens visuales son la única fuente de verdad; valores literales (`#...`, `12px`) prohibidos en código de aplicación.
4. Colores de feedback (`success`, `warning`, `danger`, `info`) **no** son overrideables por tenant.
5. Branding por tenant aplicado en runtime vía CSS custom properties; cache 24 h en `localStorage`.
6. SemVer estricto con soporte de la versión `N` y `N-1`; deprecation 1 major mínimo.
7. Storybook como contrato (no como sitio público en v0).
8. Una sola tipografía: `Inter` (sans) + `JetBrains Mono` (mono); ambas self-hosted.
9. Catálogo de festivos colombianos vive como dato versionado en el DS.
10. Migración del monolito al DS ocurre en F-Frontend.0, antes de cualquier extracción de UI.

**Diferidas:**

- Soporte oficial de modo oscuro (tokens existen, decisión de exigir paridad de cada UI: diferida a post-F-Frontend.6).
- Storybook público (visible al cliente como referencia visual): diferido.
- Visual regression automático en CI con Chromatic o Percy: evaluable post-v0.
- Internacionalización de mensajes del DS (hoy `es-CO` único): diferida hasta cliente fuera de Colombia.
- Tema "high-contrast" para accesibilidad extendida: diferido.

---

## 5. Clientes HTTP por servicio

### 5.1. Propósito y alcance

Cada `<servicio>-ui` accede a su servicio backend exclusivamente a través de una **única instancia Axios** configurada con interceptores estándar (cookie HttpOnly, `X-Tenant-ID`, `X-Vigencia-Id`, `X-Correlation-ID`, `traceparent`, manejo de 401 con cola de refresh, mapping a Problem Details). Esta sección declara la forma canónica del cliente HTTP, la convención REST esperada de los backends F8 y el catálogo de endpoints que cada UI consume.

**Reglas vinculantes:**

1. **Una sola instancia Axios por SPA.** Configurada en `shared/api/axios.ts`. Cualquier llamada HTTP en código de aplicación pasa por esa instancia. Las llamadas directas con `fetch()` o `new XMLHttpRequest()` están prohibidas (linter falla).
2. **Cliente por dominio en `modules/<x>/services/`.** Cada submódulo declara un objeto `<x>Api` con métodos `listar`, `obtener`, `crear`, `actualizar`, `anular`, etc., consumiendo la instancia compartida.
3. **Tipos generados desde OpenAPI.** El esquema OpenAPI del servicio backend es la fuente de verdad. `pnpm run codegen` regenera `src/shared/api/generated.ts`. Drift detectado en CI (§12.7).
4. **Ningún token en código de aplicación.** El navegador transporta la cookie automáticamente. El frontend no lee, no copia, no inspecciona `Authorization` ni `Cookie` por código.
5. **Cancelación obligatoria** en queries que el usuario puede invalidar al navegar (TanStack Query lo cablea automáticamente vía `AbortSignal`).
6. **Errores se exponen como `ProblemDetails` (RFC 7807)** al consumidor del servicio. Los servicios nunca propagan el objeto `AxiosError` crudo a la UI.

### 5.2. Instancia Axios canónica

Cada `<servicio>-ui` declara su instancia en `src/shared/api/axios.ts` (heredando reglas del monolito actual `frontend/src/services/api.ts`, simplificadas y endurecidas):

```ts
// src/shared/api/axios.ts
import axios, { AxiosError, AxiosInstance } from 'axios'
import { addTenantHeader } from './interceptors/tenant'
import { addCorrelationId } from './interceptors/correlation'
import { addTraceContext } from './interceptors/trace'
import { proactiveRefresh } from './interceptors/proactive-refresh'
import { handle401WithRefresh } from './interceptors/refresh-queue'
import { mapToProblemDetails } from './interceptors/error-mapping'

export const api: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  timeout: 30_000,
  withCredentials: true,   // OBLIGATORIO: cookies HttpOnly viajan
  headers: { 'Content-Type': 'application/json' },
})

// Request interceptors (orden importa)
api.interceptors.request.use(proactiveRefresh)   // 1. refresh proactivo si TTL < 60 s
api.interceptors.request.use(addTenantHeader)    // 2. X-Tenant-ID
api.interceptors.request.use(addCorrelationId)   // 3. X-Correlation-ID
api.interceptors.request.use(addTraceContext)    // 4. traceparent W3C

// Response interceptors (orden inverso al stack)
api.interceptors.response.use(undefined, handle401WithRefresh)  // primero, captura 401
api.interceptors.response.use(undefined, mapToProblemDetails)   // después, normaliza errores
```

**Configuración:**

| Parámetro | Valor | Notas |
|-----------|-------|-------|
| `baseURL` | `import.meta.env.VITE_API_URL` | Build-time. Ej: `https://api.<tenant>.gesprecon.local` |
| `timeout` | `30000` (30 s) | Endpoints largos (cálculo, exportación) usan job IDs + polling, no timeouts > 30 s |
| `withCredentials` | `true` | Sin él, la cookie HttpOnly de iam no viaja |
| `Content-Type` | `application/json` | `multipart/form-data` se setea explícitamente en uploads |
| `paramsSerializer` | (custom) | Arrays separados por coma (`tipos=CC,NIT`), no `tipos[]=` |

### 5.3. Interceptores

#### 5.3.1. Request: `addTenantHeader`

```ts
import type { InternalAxiosRequestConfig } from 'axios'
import { useTenantStore } from '@gesprecon/ds/hooks'

export function addTenantHeader(config: InternalAxiosRequestConfig) {
  const tenant = useTenantStore.getState().tenant
  if (tenant?.id) {
    config.headers['X-Tenant-ID'] = tenant.id
  }
  return config
}
```

Cada request lleva el UUID del tenant activo. Sin él, el backend devuelve `403`.

#### 5.3.2. Request: `addCorrelationId`

```ts
import { v4 as uuid } from 'uuid'

const KEY = 'gesprecon.correlation_id'

export function addCorrelationId(config: InternalAxiosRequestConfig) {
  let id = sessionStorage.getItem(KEY)
  if (!id) {
    id = uuid()
    sessionStorage.setItem(KEY, id)
  }
  config.headers['X-Correlation-ID'] = id
  return config
}
```

El correlation ID persiste por pestaña y permite encadenar logs frontend ↔ backend (§11).

#### 5.3.3. Request: `addTraceContext` (W3C TraceContext)

```ts
import { v4 as uuid } from 'uuid'

function genTraceparent(): string {
  // 00-<trace-id 32 hex>-<span-id 16 hex>-01
  const traceId = uuid().replace(/-/g, '') + uuid().replace(/-/g, '').slice(0, 16) // 32 hex
  const spanId = uuid().replace(/-/g, '').slice(0, 16)
  return `00-${traceId}-${spanId}-01`
}

export function addTraceContext(config: InternalAxiosRequestConfig) {
  if (!config.headers['traceparent']) {
    config.headers['traceparent'] = genTraceparent()
  }
  return config
}
```

Tempo (§11) consolida la traza con los spans del backend.

#### 5.3.4. Request: `proactiveRefresh`

```ts
const PROACTIVE_WINDOW_MS = 60_000

export async function proactiveRefresh(config: InternalAxiosRequestConfig) {
  const expiryStr = localStorage.getItem('gesprecon.token_expiry')
  if (!expiryStr) return config

  const timeUntilExpiry = parseInt(expiryStr) - Date.now()
  if (timeUntilExpiry < PROACTIVE_WINDOW_MS) {
    try {
      await refreshTokenSingleton()  // singleton: previene N refresh paralelos
    } catch {
      // Si falla, deja que el interceptor de response maneje el 401
    }
  }
  return config
}
```

Patrón heredado del monolito (`frontend/src/services/api.ts`): refresh **antes** de mandar la request si el token vence en < 60 s. Reduce el 401 transitorio visible en consola.

#### 5.3.5. Response: `handle401WithRefresh`

Cuando varias requests caen en 401 simultáneamente (típico al volver del background tras inactividad), se canaliza un único refresh y se reintentan todas:

```ts
let isRefreshing = false
let pendingQueue: Array<() => void> = []

export async function handle401WithRefresh(error: AxiosError) {
  if (error.response?.status !== 401) return Promise.reject(error)
  if (error.config?.url?.includes('/auth/')) return Promise.reject(error)  // no recursión

  if (isRefreshing) {
    // Espera a que el refresh en curso termine, luego replay
    return new Promise((resolve, reject) => {
      pendingQueue.push(() => api.request(error.config!).then(resolve).catch(reject))
    })
  }

  isRefreshing = true
  try {
    await api.post('/v1/auth/refresh', null)
    pendingQueue.forEach(cb => cb())
    pendingQueue = []
    return api.request(error.config!)
  } catch (refreshError) {
    pendingQueue = []
    redirectToLogin()
    return Promise.reject(refreshError)
  } finally {
    isRefreshing = false
  }
}
```

Tras 3 fallos consecutivos del refresh, redirige a login (§9 Seguridad).

#### 5.3.6. Response: `mapToProblemDetails`

Normaliza cualquier error en un objeto consistente con RFC 7807:

```ts
import type { ProblemDetails } from '@gesprecon/ds/types'

export function mapToProblemDetails(error: AxiosError) {
  const data = error.response?.data as Partial<ProblemDetails> | undefined
  const correlationId = error.config?.headers?.['X-Correlation-ID'] as string | undefined

  const problem: ProblemDetails = {
    type: data?.type ?? 'about:blank',
    title: data?.title ?? mapStatusToTitle(error.response?.status),
    status: error.response?.status ?? 0,
    detail: data?.detail ?? error.message,
    instance: data?.instance,
    errors: data?.errors,
    correlation_id: correlationId,
  }

  return Promise.reject(problem)
}
```

Toda capa superior (servicios de dominio, hooks, componentes) trabaja con `ProblemDetails`, nunca con `AxiosError`.

### 5.4. Generación de tipos desde OpenAPI

#### Flujo de codegen

1. El servicio backend publica su OpenAPI en `https://api-<servicio>.<tenant>.gesprecon.local/v1/openapi.json` (Anexo B de F8).
2. Cada `<servicio>-ui` ejecuta `pnpm run codegen` que invoca:
   ```bash
   pnpm openapi-typescript $VITE_OPENAPI_URL -o src/shared/api/generated.ts
   ```
3. El job CI `codegen` regenera y verifica `git diff --exit-code`. Cualquier drift bloquea el merge.
4. Los tipos generados se importan desde `@/shared/api/generated`:
   ```ts
   import type { paths, components } from '@/shared/api/generated'
   type Cliente = components['schemas']['Cliente']
   type ListarClientesResponse = paths['/v1/comercial/clientes']['get']['responses']['200']['content']['application/json']
   ```

#### Reglas de uso

- **Nunca editar `generated.ts`** manualmente. Cambios persistentes vienen del OpenAPI del backend.
- **Tipos de dominio enriquecidos** viven en `modules/<x>/types/index.ts` y **extienden** los generados, no los reemplazan:
  ```ts
  import type { components } from '@/shared/api/generated'

  export type Cliente = components['schemas']['Cliente'] & {
    // Campos derivados del frontend (no del backend)
    saldoFormateado?: string
  }
  ```
- **`type` siempre, nunca `enum`.** El generador produce union types desde los `enum` del OpenAPI.

### 5.5. Convenciones REST de los backends F8

Toda UI conforme **asume** estas convenciones del backend. Si un endpoint las viola, la UI no se hace cargo: se reporta como deuda contra F8.

#### Paginación

```
GET /v1/<dominio>/<recurso>?page=N&page_size=M
```

Respuesta:
```json
{
  "count": 1234,
  "next": "https://api.<tenant>.gesprecon.local/v1/<dominio>/<recurso>?page=3&page_size=20",
  "previous": "https://api.<tenant>.gesprecon.local/v1/<dominio>/<recurso>?page=1&page_size=20",
  "results": [ /* T[] */ ]
}
```

- `page_size` default backend: **20**. Máximo: **100**.
- `next` y `previous` son URLs absolutas listas para consumir.
- El frontend usa `next` para infinite scroll (TanStack Query `useInfiniteQuery`).

#### Filtros

Query string plano, valores opcionales:

```
GET /v1/comercial/clientes?tipo_identificacion=NIT&estado=ACTIVO&q=acme
```

- Arrays separados por coma: `?tipos=CC,NIT`.
- Rangos de fecha: `?fecha_desde=2026-01-01&fecha_hasta=2026-12-31` (ISO 8601 fecha, sin hora).
- Búsqueda libre: `?q=<texto>` con debounce 300 ms en frontend antes de disparar query.

#### Ordenamiento

```
GET /v1/<recurso>?ordering=fecha,-valor
```

- `-` prefijo = descendente.
- Múltiples campos separados por coma.

#### Detalle por ID

```
GET /v1/<dominio>/<recurso>/:id
```

- `id` puede ser entero o UUID según el dominio. Tipos generados desde OpenAPI declaran cuál.

#### Operaciones de dominio (verbos)

Convención: acciones que **no** son CRUD puro se exponen como sub-recursos `POST /v1/<dominio>/<recurso>/:id/<accion>`:

```
POST /v1/presupuestal/disponibilidades/:id/certificar
POST /v1/presupuestal/disponibilidades/:id/anular
POST /v1/nomina/periodos/:id/calcular
POST /v1/nomina/periodos/:id/aprobar
POST /v1/contabilidad/periodos/:id/cerrar
POST /v1/dian/envios/:id/reintentar
```

Body opcional según la acción (motivo, datos extra). Respuesta: estado actualizado del recurso.

### 5.6. Manejo de errores Problem Details (RFC 7807)

Toda respuesta de error del backend devuelve `application/problem+json`:

```http
HTTP/1.1 422 Unprocessable Entity
Content-Type: application/problem+json

{
  "type": "https://gesprecon.local/errors/vigencia-cerrada",
  "title": "Vigencia cerrada",
  "status": 422,
  "detail": "No se pueden crear CDPs en la vigencia 2025 (CERRADA).",
  "instance": "/v1/presupuestal/disponibilidades",
  "correlation_id": "8f3d2a-..."
}
```

#### Mapping a UI

| `status` | `type` típico | Tratamiento UI |
|----------|---------------|-----------------|
| 400 | `validation-error` | Mensajes por campo via `react-hook-form setError` desde `errors` |
| 401 | (auto) | Silent refresh, luego redirect a login |
| 403 | `forbidden` / `permission-denied` | Toast genérico "Sin permiso" (no exponer detalle) |
| 404 | `not-found` | Página "Recurso no encontrado"; no diferenciar de IDOR |
| 409 | `conflict` | Toast con `detail` ("El estado actual no permite esta acción") |
| 422 | `vigencia-cerrada`, `saldo-insuficiente`, `dia-no-habil`, ... | Toast con `detail` (mensaje preparado por backend) |
| 429 | `rate-limit` | Toast "Demasiadas solicitudes; reintente" + respetar `Retry-After` |
| 5xx | `internal-error` | Toast genérico; reporte a observabilidad (§8) |

#### Reglas

- **Nunca mostrar `error.stack`** al usuario.
- **`correlation_id`** del Problem Details siempre visible en el toast de error como texto pequeño y copiable.
- **Campos sensibles** (tokens, passwords, números de documento completos) **no se loguean** ni se muestran.
- **`type` URL** apunta al catálogo de errores del backend (no documentado en F-Frontend; pertenece a F8 §4).

### 5.7. Cancelación y `AbortSignal`

TanStack Query cablea cancelación automática vía `AbortSignal`. Los servicios deben aceptar `signal` y pasarlo a Axios:

```ts
export const clientesApi = {
  listar: async (params: ListarClientesParams, signal?: AbortSignal) => {
    const { data } = await api.get<PaginatedResponse<Cliente>>(
      '/v1/comercial/clientes',
      { params, signal },
    )
    return data
  },
}

// En el hook:
export function useListarClientes(filters: ListarClientesParams) {
  return useQuery({
    queryKey: clientesQueryKeys.list(filters),
    queryFn: ({ signal }) => clientesApi.listar(filters, signal),
  })
}
```

El backend, al recibir abort (HTTP/1.1: cierre de conexión), devuelve `499 Client Closed Request` o simplemente no responde; el frontend lo ignora silenciosamente (TanStack Query convierte la promesa cancelada en `cancelled: true`).

### 5.8. Retries y backoff

Política por tipo de operación:

| Tipo | Retries | Backoff | Notas |
|------|---------|---------|-------|
| `useQuery` (lectura) | **1** | inmediato | TanStack Query default; reintenta una vez en error de red |
| `useMutation` (escritura) | **0** | n/a | Mutaciones no se reintentan: el usuario decide |
| Refresh de token (`/auth/refresh`) | **0** (3 fallos consecutivos = logout) | n/a | Ya gestionado por `handle401WithRefresh` |
| Polling de job (cálculo nómina, exportación) | **infinito** | backoff exponencial: 2 s → 5 s → 10 s → 30 s (cap) | Detiene cuando estado = READY o FAILED |
| Envío DIAN (`POST /reintentar`) | **0** desde UI | n/a | El backend limita a 3/hora por periodo |

**Anti-pattern prohibido:** retry agresivo de mutaciones financieras. Una expedición de RP duplicada por retry implica duplicar saldo ejecutado. Mutaciones financieras tienen `idempotency_key` opcional; cuando esté disponible, el frontend la genera (UUID v4) y la pasa en el body para garantizar idempotencia backend.

### 5.9. Uploads y downloads

#### Uploads (multipart/form-data)

Casos: certificado DIAN, importación de empleados desde Excel, adjuntos de comprobantes.

```ts
const form = new FormData()
form.append('archivo', file)
form.append('descripcion', descripcion)

const { data } = await api.post('/v1/dian/certificado', form, {
  headers: { 'Content-Type': 'multipart/form-data' },
  onUploadProgress: (e) => setProgress(Math.round((e.loaded * 100) / (e.total ?? 1))),
})
```

- Tamaño máximo backend: **10 MB** por archivo (configurable por endpoint).
- UI muestra barra de progreso si el upload tarda > 1 s.
- Backend valida el archivo (tipo MIME, extensión, magic bytes). El frontend valida sólo extensión y tamaño antes de enviar (defensa en profundidad).

#### Downloads de archivos generados (Excel, PDF)

Patrón estándar: el backend genera el archivo y devuelve una **URL firmada** con expiración corta:

```ts
// 1. UI dispara generación
const { data } = await api.post('/v1/contabilidad/exportacion/excel', {
  reporte: 'libro_mayor',
  fecha_desde: '2026-01-01',
  fecha_hasta: '2026-04-30',
})
// → { job_id: "uuid", status: "PROCESSING" }

// 2. UI hace polling cada 2 s
const status = await api.get(`/v1/jobs/${data.job_id}`)
// → { status: "READY", download_url: "https://...?signature=...", expires_at: "..." }

// 3. UI dispara descarga directa
window.location.href = status.data.download_url
```

**Reglas:**

- Nunca `fetch` el binario en memoria + `Blob.createObjectURL` para reportes grandes (> 5 MB): el navegador puede congelarse. Siempre URL firmada del backend.
- Reportes pequeños (PDF de 1 página): permitido `responseType: 'blob'` + `URL.createObjectURL`.
- Tiempo máximo de polling: 5 minutos. Después, toast "Generación está tardando; revise el centro de notificaciones".

### 5.10. Catálogo de endpoints por `<servicio>-ui`

Inventario de endpoints REST agrupados por sub-app, derivado de la implementación actual del monolito (`frontend/src/modules/<x>/services/`) y proyectado al contrato F8.

#### 5.10.1. `comercial-ui` — `/v1/comercial/*`

| Sub-app | Método | Endpoint | Propósito |
|---------|--------|----------|-----------|
| Clientes | GET | `/v1/comercial/clientes` | Listar (paginado) |
| Clientes | GET | `/v1/comercial/clientes/:id` | Detalle |
| Clientes | POST | `/v1/comercial/clientes` | Crear |
| Clientes | PATCH | `/v1/comercial/clientes/:id` | Editar |
| Clientes | POST | `/v1/comercial/clientes/:id/anular` | Anular |
| Suscriptores | GET/POST/PATCH | `/v1/comercial/suscriptores[/:id]` | CRUD |
| Facturas | GET/POST/PATCH | `/v1/comercial/facturas[/:id]` | CRUD |
| Facturas | POST | `/v1/comercial/facturas/:id/anular` | Anular |
| Facturas | POST | `/v1/comercial/facturas/:id/enviar` | Enviar por email |
| Recaudos | GET/POST | `/v1/comercial/recaudos[/:id]` | CRUD |
| Recaudos | POST | `/v1/comercial/recaudos/:id/aplicar` | Aplicar a facturas |
| Reportes | GET | `/v1/comercial/reportes/{facturacion,recaudos,cartera}` | Reportes (devuelve job ID) |
| Catálogos | GET | `/v1/comercial/catalogos/{tipos-identificacion,tipos-factura,formas-pago}` | Cache `staleTime: Infinity` |

#### 5.10.2. `dian-ui` — `/v1/dian/*`

| Sub-app | Método | Endpoint | Propósito |
|---------|--------|----------|-----------|
| Configuración | GET/PUT | `/v1/dian/configuracion` | Credenciales, ambiente PRUEBAS/PRODUCCION |
| Certificado | POST | `/v1/dian/certificado` | Upload certificado .p12 |
| Certificado | GET | `/v1/dian/certificado/info` | Info certificado vigente (sin clave) |
| Envíos | GET | `/v1/dian/envios?periodo=:id&estado=...` | Listado |
| Envíos | GET | `/v1/dian/envios/:id` | Detalle (XML, respuesta DIAN, historial) |
| Envíos | POST | `/v1/dian/envios/:id/reintentar` | Reintento (rate-limit 3/h por periodo) |
| Envíos | POST | `/v1/dian/envios/:id/anular` | Anular (alto privilegio) |
| Conciliación | GET | `/v1/dian/conciliacion?periodo=:id` | Cruce respuestas vs estado interno |
| Métricas | GET | `/v1/dian/metricas?desde=...&hasta=...` | Tasa aceptación, latencias |
| Catálogos | GET | `/v1/dian/catalogos/{tipos-documento,ambientes}` | Cache largo plazo |

#### 5.10.3. `contabilidad-ui` — `/v1/contabilidad/*`

| Sub-app | Método | Endpoint | Propósito |
|---------|--------|----------|-----------|
| Plan de cuentas | GET | `/v1/contabilidad/plan-cuentas?codigo=...&q=...` | Listar plano |
| Plan de cuentas | GET | `/v1/contabilidad/plan-cuentas/jerarquia` | Árbol completo |
| Plan de cuentas | POST/PATCH | `/v1/contabilidad/plan-cuentas[/:id]` | CRUD (alto privilegio) |
| Periodos | GET/POST | `/v1/contabilidad/periodos[/:id]` | CRUD |
| Periodos | POST | `/v1/contabilidad/periodos/:id/cerrar` | Cerrar (alto privilegio + doble confirmación) |
| Periodos | POST | `/v1/contabilidad/periodos/:id/abrir` | Reabrir (alto privilegio) |
| Asientos | GET/POST/PATCH/DELETE | `/v1/contabilidad/asientos[/:id]` | CRUD |
| Asientos | POST | `/v1/contabilidad/asientos/:id/aprobar` | Aprobar |
| Asientos | POST | `/v1/contabilidad/asientos/:id/anular` | Anular |
| Comprobantes nómina | GET | `/v1/contabilidad/comprobantes-nomina?periodo=:id` | Read-only |
| Libros | GET | `/v1/contabilidad/libros/{diario,mayor,auxiliar}?cuenta=...&desde=...&hasta=...` | Listados |
| Balance | GET | `/v1/contabilidad/balance-comprobacion?fecha=:fecha` | Balance |
| Estados financieros | GET | `/v1/contabilidad/estados/{balance-general,resultados,flujo-efectivo,patrimonio}` | Reportes |
| Conciliación bancaria | GET/POST | `/v1/contabilidad/conciliacion/bancaria` | Cruce |
| Homologación | GET/POST | `/v1/contabilidad/homologacion` | CCPET ↔ NICSP |
| Mapeo SUI | GET/POST | `/v1/contabilidad/mapeo-sui` | Mapeo SUI |
| Exportación | POST | `/v1/contabilidad/exportacion/{excel,pdf}` | Devuelve `job_id` |

#### 5.10.4. `presupuesto-ui` — `/v1/presupuestal/*`

Sub-apps (resumen — endpoints completos se documentan en OpenAPI del servicio, Anexo B de F8):

| Sub-app | Endpoints clave |
|---------|------------------|
| Rubros | `GET/POST/PATCH /v1/presupuestal/rubros`, `GET /v1/presupuestal/rubros/:id/saldo` |
| BPIN | `GET/POST/PATCH /v1/presupuestal/bpin` |
| Catálogos | `GET /v1/presupuestal/catalogos/{tipo-gasto,fuente-financiacion,seccion-presupuestal,...}` |
| CDP (Disponibilidades) | `GET/POST/PATCH/DELETE /v1/presupuestal/disponibilidades`, `POST /:id/certificar`, `POST /:id/anular` |
| RP (Registros) | `GET/POST/PATCH /v1/presupuestal/registros`, `POST /:id/expedir`, `POST /:id/anular` |
| OP (Obligaciones) | `GET/POST/PATCH /v1/presupuestal/obligaciones`, `POST /:id/causar`, `POST /:id/anular` |
| PP (Pagos) | `GET/POST /v1/presupuestal/pagos`, `POST /:id/pagar`, `POST /:id/anular` |
| Pagos no presupuestales | `GET/POST /v1/presupuestal/pagos-no-presupuestales` |
| Modificaciones | `GET/POST/PATCH /v1/presupuestal/modificaciones`, `POST /:id/aprobar`, `POST /:id/anular` |
| Ingresos | `GET/POST /v1/presupuestal/ingresos`, `/drxc`, `/reintegros` |
| Reservas | `GET/POST /v1/presupuestal/reservas` |
| Vigencias | `GET/POST/PATCH /v1/presupuestal/vigencias`, `POST /:id/cerrar`, `POST /:id/abrir` |
| Responsables | `GET/POST/PATCH /v1/presupuestal/responsables` |
| Reportes | `GET /v1/presupuestal/reportes/{modificaciones,ejecucion-ingresos,disponibilidad,registro,cdps-por-rubro,rps-por-rubro,movimientos-mensuales,inpanut,contraloria/f06,contraloria/f06a,contraloria/f07,contraloria/f07a}` |

**Ejemplo de servicio Axios — CDPs:**

```ts
// src/modules/disponibilidades/services/cdpService.ts
import { api } from '@/shared/api/axios'
import type { components } from '@/shared/api/generated'
import type { PaginatedResponse } from '@gesprecon/ds/types'

type CDP = components['schemas']['Disponibilidad']
type CDPListItem = components['schemas']['DisponibilidadListItem']

export type ListarCDPsParams = {
  estado?: 'ELABORADO' | 'CERTIFICADO' | 'ANULADO' | 'EXPIRADO'
  rubro_id?: number
  vigencia_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  beneficiario_id?: string
  page?: number
  page_size?: number
  ordering?: string
}

const BASE = '/v1/presupuestal/disponibilidades'

export const cdpService = {
  listar: (params: ListarCDPsParams = {}, signal?: AbortSignal) =>
    api.get<PaginatedResponse<CDPListItem>>(BASE, { params, signal }).then(r => r.data),

  obtener: (id: number, signal?: AbortSignal) =>
    api.get<CDP>(`${BASE}/${id}`, { signal }).then(r => r.data),

  crear: (data: Partial<CDP>) =>
    api.post<CDP>(BASE, data).then(r => r.data),

  actualizar: (id: number, data: Partial<CDP>) =>
    api.patch<CDP>(`${BASE}/${id}`, data).then(r => r.data),

  certificar: (id: number, motivo?: string) =>
    api.post<CDP>(`${BASE}/${id}/certificar`, { motivo }).then(r => r.data),

  anular: (id: number, motivo: string) =>
    api.post<CDP>(`${BASE}/${id}/anular`, { motivo }).then(r => r.data),
}
```

#### 5.10.5. `nomina-ui` — `/v1/nomina/*`

| Sub-app | Endpoints clave |
|---------|------------------|
| Empleados | `GET/POST/PATCH /v1/nomina/empleados[/:id]`, `GET /:id/conceptos`, `GET /:id/historial` |
| Periodos | `GET/POST /v1/nomina/periodos`, `POST /:id/calcular`, `POST /:id/revisar`, `POST /:id/aprobar`, `POST /:id/pagar`, `POST /:id/cerrar`, `POST /:id/reabrir` |
| Novedades | `GET/POST/PATCH/DELETE /v1/nomina/novedades` |
| Prestaciones | `GET/POST /v1/nomina/prestaciones`, `POST /liquidar`, `POST /:id/pagos`, `POST /:id/anular` |
| Retroactivos | `GET/POST /v1/nomina/retroactivos`, `POST /:id/aplicar` |
| PILA | `POST /v1/nomina/pila/generar`, `GET /pila/:id`, `GET /pila/:id/exportar` |
| Planillas | `GET /v1/nomina/planillas` |
| Configuración | `GET/PATCH /v1/nomina/configuracion`, `GET/POST/PATCH /v1/nomina/conceptos`, `/v1/nomina/rubros` |
| Catálogos | `GET /v1/nomina/catalogos/{conceptos,entidades-seguridad-social,tipos-contrato,tipos-jornada,centros-costo}` |
| Simulador | `POST /v1/nomina/simulador/calcular` |
| Dashboard | `GET /v1/nomina/dashboard/kpis` |
| Reportes | `GET /v1/nomina/reportes/{planta-personal,empleados-por-cc,liquidaciones,prestaciones,retroactivos,pila}` |

**Patrón heredado del monolito (`periodoNominaService.ts`):**

```ts
const PERIODOS_URL = '/v1/nomina/periodos'

export const periodoNominaService = {
  listar: async (filters: PeriodoNominaFilters = {}) => {
    const { data } = await api.get<PaginatedResponse<PeriodoNominaListItem>>(PERIODOS_URL, { params: filters })
    return data
  },
  obtener: async (id: number) => {
    const { data } = await api.get<PeriodoNomina>(`${PERIODOS_URL}/${id}`)
    return data
  },
  calcular: async (id: number, body: CalcularNominaData) => {
    const { data } = await api.post<{ job_id: string }>(`${PERIODOS_URL}/${id}/calcular`, body)
    return data
  },
  aprobar: async (id: number) => {
    const { data } = await api.post<PeriodoNomina>(`${PERIODOS_URL}/${id}/aprobar`)
    return data
  },
  pagar: async (id: number, body: ConfirmarPagoNominaData) => {
    const { data } = await api.post<ConfirmarPagoNominaResponse>(`${PERIODOS_URL}/${id}/pagar`, body)
    return data
  },
}
```

### 5.11. Patrones de hooks TanStack Query

#### Factory de query keys por módulo

```ts
// modules/<x>/hooks/queryKeys.ts
export const periodosQueryKeys = {
  all: ['nomina', 'periodos'] as const,
  list: (filters: PeriodoNominaFilters) =>
    [...periodosQueryKeys.all, 'list', filters] as const,
  detail: (id: number) =>
    [...periodosQueryKeys.all, 'detail', id] as const,
  resumen: (id: number) =>
    [...periodosQueryKeys.all, 'resumen', id] as const,
} as const
```

#### Query hook estándar

```ts
export function useListarPeriodos(filters: PeriodoNominaFilters) {
  return useQuery({
    queryKey: periodosQueryKeys.list(filters),
    queryFn: ({ signal }) => periodoNominaService.listar(filters, signal),
    placeholderData: (prev) => prev,
    staleTime: 30_000,
  })
}

export function useDetallePeriodo(id: number) {
  return useQuery({
    queryKey: periodosQueryKeys.detail(id),
    queryFn: ({ signal }) => periodoNominaService.obtener(id, signal),
    staleTime: 60_000,
  })
}
```

#### Mutation hook estándar

```ts
export function useAprobarPeriodo() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => periodoNominaService.aprobar(id),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: periodosQueryKeys.detail(data.id) })
      queryClient.invalidateQueries({ queryKey: periodosQueryKeys.all })
    },
  })
}
```

#### Invalidación cross-dominio (cuando un evento backend afecta a más de un sub-app)

```ts
export function useExpedirRP() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: ExpedirRPData) => rpService.expedir(data),
    onSuccess: (rp) => {
      queryClient.invalidateQueries({ queryKey: rpQueryKeys.all })
      queryClient.invalidateQueries({ queryKey: cdpQueryKeys.detail(rp.cdp_id) })
      queryClient.invalidateQueries({ queryKey: rubrosQueryKeys.saldos })
    },
  })
}
```

**Regla:** prohibido `queryClient.invalidateQueries()` sin argumento. Cada mutation declara explícitamente qué keys invalida.

#### Defaults del QueryClient

```ts
// app/providers/QueryProvider.tsx
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 60_000,
      gcTime: 5 * 60_000,
    },
    mutations: {
      retry: 0,
    },
  },
})
```

### 5.12. Cliente para endpoints transversales

Endpoints comunes a todos los `<servicio>-ui`, consumidos directamente o vía hooks del DS:

| Recurso | Endpoint | Cliente |
|---------|----------|---------|
| `whoami` | `GET /v1/auth/whoami` | `iamApi.whoami()` |
| Refresh | `POST /v1/auth/refresh` | (interno; vía interceptor) |
| Logout | `POST /v1/auth/logout` | `iamApi.logout()` |
| Branding del tenant | `GET /v1/config/branding` | `brandingApi.get()` (en `@gesprecon/ds`) |
| Resolver tenant por slug | `GET /v1/tenants/resolve?slug=...` | `iamApi.resolveTenant(slug)` |
| Módulos contratados | `GET /v1/tenants/me/modules` | `iamApi.modulosContratados()` |
| Reportar Web Vitals | `POST /v1/observability/web-vitals` | `observabilityApi.reportWebVital(metric)` (en `@gesprecon/ds`) |
| Reportar error | `POST /v1/observability/errors` | `observabilityApi.reportError(error)` |
| Reportar CSP violation | `POST /csp-report` | nginx-side; no requiere cliente |

### 5.13. Decisiones cerradas y diferidas

**Cerradas:**

1. Una sola instancia Axios por SPA en `shared/api/axios.ts`; `fetch` directo prohibido.
2. Interceptores estándar: `proactiveRefresh`, `addTenantHeader`, `addCorrelationId`, `addTraceContext`, `handle401WithRefresh`, `mapToProblemDetails`.
3. Tipos generados desde OpenAPI vía `pnpm run codegen`; drift bloquea CI.
4. Paginación `?page=N&page_size=M` con `{ count, next, previous, results }`; `page_size` máx 100.
5. Filtros query string plano; arrays separados por coma; búsqueda `?q=...` con debounce 300 ms.
6. Operaciones de dominio como sub-recursos `POST /:id/<accion>`.
7. Errores siempre como `ProblemDetails` (RFC 7807) al consumidor.
8. Cancelación obligatoria con `AbortSignal` en queries.
9. Mutaciones financieras: 0 retries automáticos; `idempotency_key` cuando esté disponible.
10. Downloads grandes vía URL firmada del backend + polling de job ID; nunca `Blob` en memoria > 5 MB.
11. `queryClient.invalidateQueries()` sin argumento prohibido; cada mutation declara keys explícitas.
12. Defaults QueryClient: `refetchOnWindowFocus: false`, `retry: 1` (queries) / `retry: 0` (mutations), `staleTime: 60_000`.

**Diferidas:**

- WebSocket / SSE para eventos backend en tiempo real (hoy polling de 2–60 s según operación).
- GraphQL endpoint unificado para queries cross-servicio (hoy REST por servicio).
- gRPC-Web para operaciones batch (no en alcance v0).
- HTTP/3 / QUIC end-to-end: depende de Traefik + Cloudflare upstream.

---

## 6. Estado y caché por dominio

### 6.1. Modelo de estado canónico

F-Frontend distingue **cinco tipos de estado** y para cada uno declara una herramienta única. La regla es estricta: no mezclar. Mezclar Redux con TanStack Query, o mantener server state en `useState`, son anti-patrones rechazados.

| Tipo de estado | Herramienta canónica | Vida útil típica | Ejemplos |
|----------------|----------------------|-------------------|----------|
| **Server state** | **TanStack Query 5** | Mientras el dato sea fresco (`staleTime`) | Listado de CDPs, detalle de empleado, KPIs del dashboard |
| **UI state compartido entre componentes lejanos** | **Zustand** | Sesión del usuario o pestaña | Tenant activo, vigencia activa, tema, sidebar colapsado, filtros persistentes de un listado |
| **UI state local de un componente** | `useState` / `useReducer` | El componente que lo posee | Dropdown abierto, hover de fila, paso actual del wizard local |
| **Formularios** | **React Hook Form + Zod** | Hasta submit o cancel | Crear CDP, editar empleado, configurar DIAN |
| **Catálogos (datos remotos de larga vida)** | TanStack Query con `staleTime: Infinity` + `refetchOnWindowFocus: false` | Una sesión completa | Plan de cuentas, conceptos de nómina, festivos del año |

**Reglas vinculantes:**

1. **Server state nunca vive en `useState`.** Toda lectura de backend pasa por TanStack Query.
2. **Server state nunca vive en Zustand.** Zustand es exclusivamente UI state local del cliente.
3. **Formularios nunca usan validación manual.** RHF + Zod siempre.
4. **Redux explícitamente descartado.** Sobre-ingeniería para los frontends Gesprecon; TanStack Query (server) + Zustand (UI) cubren el 100 % de los casos sin boilerplate.
5. **Context React sólo para configuración inmutable** que no cambia durante la sesión (theme, locale base). Estado mutable compartido va a Zustand.

### 6.2. Configuración del QueryClient

Cada `<servicio>-ui` declara un `QueryClient` único en `app/providers/QueryProvider.tsx`:

```ts
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,    // evita refetch al cambiar de pestaña
      refetchOnMount: true,
      refetchOnReconnect: 'always',   // tras pérdida de red, refetch agresivo
      retry: 1,
      retryDelay: (attempt) => Math.min(1000 * 2 ** attempt, 30_000),
      staleTime: 60_000,              // 1 min default
      gcTime: 5 * 60_000,             // 5 min en caché tras unmount
      networkMode: 'online',
    },
    mutations: {
      retry: 0,                       // mutaciones nunca se reintentan automáticamente
      networkMode: 'online',
    },
  },
})

export function QueryProvider({ children }: { children: React.ReactNode }) {
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}
```

**`staleTime` por categoría (override en cada hook según necesidad):**

| Categoría | `staleTime` | Razón |
|-----------|-------------|-------|
| Catálogos (festivos, plan de cuentas, conceptos) | `Infinity` | Cambian raramente; refresh manual desde admin |
| Listados de documentos (CDP, RP, empleados) | `60_000` (1 min) | Cambian frecuentemente; usuario espera ver cambios |
| Saldos en vivo (rubros, disponibilidades) | `30_000` (30 s) | Críticos para decisiones financieras; refresh frecuente |
| KPIs de dashboard | `5 * 60_000` (5 min) | Caros de calcular en backend; tolerable que sean cercanos al minuto |
| `whoami` | `Infinity` | Cambia sólo en cambio de tenant o re-login; ambos refrescan manualmente |
| Branding del tenant | `Infinity` | Cambios poco frecuentes; invalidar manualmente al recibir evento `iam.tenant.branding_updated` |
| Job de operación larga (cálculo nómina, exportación) | `0` con polling | Cada poll cuenta como fresh |

### 6.3. Factory de query keys

#### Patrón obligatorio

Cada submódulo declara una factory inmutable en `modules/<x>/hooks/queryKeys.ts`:

```ts
// modules/empleados/hooks/queryKeys.ts
export const empleadosQueryKeys = {
  all: ['nomina', 'empleados'] as const,
  list: (filters: ListarEmpleadosParams) =>
    [...empleadosQueryKeys.all, 'list', filters] as const,
  detail: (id: number) =>
    [...empleadosQueryKeys.all, 'detail', id] as const,
  conceptos: (id: number) =>
    [...empleadosQueryKeys.all, 'detail', id, 'conceptos'] as const,
  historial: (id: number) =>
    [...empleadosQueryKeys.all, 'detail', id, 'historial'] as const,
} as const
```

**Reglas:**

1. **Tupla `as const`** para inferir literal types y prevenir mutación accidental.
2. **Prefijo `[<dominio>, <sub-app>]`** en `all`: facilita invalidación masiva por sub-app (`queryClient.invalidateQueries({ queryKey: ['nomina', 'empleados'] })`).
3. **Jerarquía consistente**: `list` → `detail(id)` → `detail(id, <sub-recurso>)`. La invalidación de `detail(id)` no afecta `list`.
4. **Filtros como último elemento del array** para que dos listados con filtros distintos sean queries diferentes.
5. **Prohibido strings sueltos como keys** (`['cdps']`). Siempre factory.

#### Ejemplo de hook estándar

```ts
// modules/empleados/hooks/useListarEmpleados.ts
import { useQuery } from '@tanstack/react-query'
import { empleadosQueryKeys } from './queryKeys'
import { empleadosService } from '../services/empleadosService'
import type { ListarEmpleadosParams } from '../types'

export function useListarEmpleados(filters: ListarEmpleadosParams) {
  return useQuery({
    queryKey: empleadosQueryKeys.list(filters),
    queryFn: ({ signal }) => empleadosService.listar(filters, signal),
    placeholderData: (prev) => prev,    // UI anterior visible durante refetch
    staleTime: 60_000,
  })
}
```

### 6.4. Zustand stores por dominio

#### Reglas

1. **Una store por dominio**, no una mega-store global. Tamaño máximo: **10 propiedades** + actions.
2. **Selectores con `shallow`** para evitar re-renders innecesarios cuando se leen múltiples propiedades.
3. **Inmutabilidad** vía `set` con spread; no mutar el estado directamente. (`immer` middleware permitido si simplifica.)
4. **Persistencia opcional** vía middleware `persist` con `sessionStorage` (default) o `localStorage` (para preferencias de usuario que persisten entre sesiones).
5. **Reset obligatorio en cambio de tenant** (§6.7).

#### Estructura canónica

```ts
// shared/stores/tenant-store.ts
import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { shallow } from 'zustand/shallow'

type Tenant = { id: string; slug: string; nombre: string }

type TenantState = {
  tenant: Tenant | null
  modulosContratados: string[]
  setTenant: (t: Tenant) => void
  setModulos: (m: string[]) => void
  reset: () => void
}

export const useTenantStore = create<TenantState>()(
  persist(
    (set) => ({
      tenant: null,
      modulosContratados: [],
      setTenant: (t) => set({ tenant: t }),
      setModulos: (m) => set({ modulosContratados: m }),
      reset: () => set({ tenant: null, modulosContratados: [] }),
    }),
    { name: 'gesprecon.tenant', storage: createJSONStorage(() => sessionStorage) },
  ),
)

// Uso con selector + shallow para evitar re-render
const { tenant, modulosContratados } = useTenantStore(
  (s) => ({ tenant: s.tenant, modulosContratados: s.modulosContratados }),
  shallow,
)
```

#### Stores transversales (compartidas por todas las UIs vía `@gesprecon/ds`)

| Store | Propósito | Persistencia |
|-------|-----------|--------------|
| `useTenantStore` | Tenant activo + módulos contratados | `sessionStorage` |
| `useAuthStore` | Estado de auth (`isAuthenticated`, `user`, `permisos`) — derivado de `whoami` | `sessionStorage` |
| `useVigenciaActivaStore` | Vigencia fiscal activa | `sessionStorage` |
| `useThemeStore` | Tema claro/oscuro (diferido) + branding aplicado | `localStorage` |
| `useToastStore` | (wrap sobre sonner; no expone API pública) | n/a |
| `useObservabilityStore` | Correlation ID actual, último error reportado | `sessionStorage` |

#### Stores locales por UI (en `src/shared/stores/` de cada `<servicio>-ui`)

Cada `<servicio>-ui` declara sólo las stores que el dominio necesite. Catálogo orientativo:

| `<servicio>-ui` | Stores típicas |
|-----------------|----------------|
| `comercial-ui` | `useFiltrosComercialStore`, `useWizardFacturaStore` |
| `dian-ui` | `useDianConfigStore`, `useFiltrosEnviosStore` |
| `contabilidad-ui` | `useFiltrosLibrosStore`, `useWizardAsientoStore`, `useExportacionStore` |
| `presupuesto-ui` | `useFiltrosCdpStore`, `useFiltrosRpStore`, `useFiltrosOpStore`, `useFiltrosPpStore`, `useWizardModificacionStore`, `useDashboardKpisStore` |
| `nomina-ui` | `useFiltrosEmpleadosStore`, `useFiltrosPeriodosStore`, `useFiltrosNovedadesStore`, `useWizardLiquidacionStore`, `useWizardRetroactivoStore`, `useCalculoPeriodoStore` |

### 6.5. Contexts React permitidos

Context React sólo para **configuración inmutable** que se inyecta una vez al boot y no cambia. Si el valor cambia durante la sesión, va a Zustand.

| Context | Valor | Justificación |
|---------|-------|----------------|
| `QueryClientProvider` | `QueryClient` instance | Inmutable; el provider de TanStack Query |
| `BrandingProvider` | objeto branding del tenant | Inmutable durante la sesión; refresca sólo en cambio de tenant |
| `ThemeProvider` | tema activo | Idem |
| `RouterProvider` | router instance | Inmutable |

**Prohibido:**

- `AuthContext` con setter mutable. Auth state vive en `useAuthStore` (Zustand).
- `TenantContext` con setter. Tenant activo vive en `useTenantStore`.
- `FormContext` global. RHF expone su propio `FormProvider` por formulario.

### 6.6. Estrategias de invalidación

#### Tras mutación local (la UI invoca la acción)

```ts
export function useCertificarCDP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => cdpService.certificar(id),
    onSuccess: (cdp) => {
      // Invalidación granular y explícita
      qc.invalidateQueries({ queryKey: cdpQueryKeys.detail(cdp.id) })
      qc.invalidateQueries({ queryKey: cdpQueryKeys.all })
      qc.invalidateQueries({ queryKey: rubrosQueryKeys.saldos })
    },
  })
}
```

**Reglas:**

- Cada mutation lista las keys a invalidar como código, no como conjetura.
- `setQueryData` permitido sólo cuando la respuesta del backend trae el recurso completo y se quiere optimizar UI (evita un refetch). Nunca con datos parciales.
- `removeQueries` permitido para eliminar caché stale tras anular/eliminar.

#### Tras evento backend reflejado vía polling

Cuando otro usuario (o un proceso automático del backend) cambia el estado, el frontend lo detecta vía polling. Patrón:

```ts
// Polling de listado de envíos DIAN que estén ENVIANDO
export function useEnviosEnCurso(periodo: string) {
  return useQuery({
    queryKey: enviosDianQueryKeys.list({ periodo, estado: 'ENVIANDO' }),
    queryFn: ({ signal }) => enviosDianService.listar({ periodo, estado: 'ENVIANDO' }, signal),
    refetchInterval: (query) => {
      const data = query.state.data
      if (!data?.results.length) return false  // detiene polling si no hay envíos en curso
      return 5_000
    },
    refetchIntervalInBackground: false,
  })
}
```

#### Tras cambio de pestaña (foreground)

Por default `refetchOnWindowFocus: false` global. Override en queries específicas que justifiquen refetch al volver:

```ts
useQuery({
  queryKey: cdpQueryKeys.detail(id),
  queryFn: ({ signal }) => cdpService.obtener(id, signal),
  refetchOnWindowFocus: true,   // si el usuario vuelve, refrescar (saldo pudo cambiar)
})
```

#### Invalidación masiva (cuidado)

`qc.invalidateQueries({ queryKey: ['nomina'] })` invalida todo `nomina`. Permitido sólo cuando un evento global lo justifica (ej. `vigencia.cerrada` invalida todo `presupuesto`).

`qc.invalidateQueries()` sin argumento queda **prohibido** (regla repetida de §5).

### 6.7. Cache cross-tenant (limpieza obligatoria al cambiar)

Mantener caché cuando el tenant activo cambia es un **bug crítico**: datos del tenant A se mostrarían bajo el tenant B. F-Frontend obliga limpieza explícita.

#### Patrón estándar

```ts
// shared/hooks/useChangeTenant.ts
import { useQueryClient } from '@tanstack/react-query'
import { useTenantStore } from '@/shared/stores/tenant-store'
import { useVigenciaActivaStore } from '@/shared/stores/vigencia-store'

export function useChangeTenant() {
  const qc = useQueryClient()
  return async (newTenantId: string) => {
    // 1. Resolver el nuevo tenant (puede fallar)
    const tenant = await iamApi.resolveTenant(newTenantId)

    // 2. Limpiar TanStack Query cache COMPLETO
    qc.clear()

    // 3. Resetear Zustand stores locales
    useVigenciaActivaStore.getState().reset()
    // ... otros stores con `reset()`

    // 4. Actualizar tenant store
    useTenantStore.getState().setTenant(tenant)

    // 5. Refrescar whoami con el nuevo tenant (interceptor enviará nuevo X-Tenant-ID)
    await qc.prefetchQuery({
      queryKey: ['auth', 'whoami'],
      queryFn: () => iamApi.whoami(),
    })

    // 6. Refrescar branding del nuevo tenant
    await qc.prefetchQuery({
      queryKey: ['config', 'branding'],
      queryFn: () => brandingApi.get(),
    })
  }
}
```

**Reglas:**

- `qc.clear()` es **obligatorio** en cambio de tenant. No usar `invalidateQueries`: eso refetchea con la cache previa visible durante la transición.
- Cada Zustand store local debe exponer `reset()` y llamarse en este flujo.
- El usuario ve un loader breve durante el `prefetch` posterior; aceptable.

#### Anti-pattern detectado y prohibido

```ts
// MAL: cambiar tenant sin limpiar cache
useTenantStore.getState().setTenant(newTenant)
// Resultado: queries vigentes en cache muestran datos del tenant anterior hasta su staleTime
```

### 6.8. Hidratación, persistencia y restauración

#### Persistencia de queries (TanStack Query Persister)

**Decisión cerrada: no persistir TanStack Query cache** entre sesiones en v0.

Razones:

1. Riesgos de mostrar datos staleados de una sesión anterior bajo otro tenant.
2. Cookies HttpOnly garantizan re-fetch rápido tras boot.
3. Complejidad de invalidación cross-sesión no justifica el ahorro.

Esto se reevaluará si Web Vitals muestran LCP alto por refetches al boot.

#### Persistencia de Zustand stores

Permitida selectivamente vía middleware `persist`:

| Store | Persiste | Storage | Justificación |
|-------|----------|---------|---------------|
| `useTenantStore` | Sí | `sessionStorage` | Recuperar tenant tras refresh de pestaña |
| `useVigenciaActivaStore` | Sí | `sessionStorage` | Idem |
| `useFiltrosCdpStore` (y otros filtros) | Sí | `sessionStorage` | Mantener filtros tras navegar |
| `useWizardFacturaStore` (wizards) | Sí | `sessionStorage` | No perder borradores |
| `useAuthStore` (`isAuthenticated`, `permisos`) | Parcial | `sessionStorage` | Sólo flag; permisos se refetchan |
| `useThemeStore` | Sí | `localStorage` | Preferencia entre sesiones |
| `useObservabilityStore` (correlation ID) | Sí | `sessionStorage` | Vincula logs de la pestaña actual |

#### Restauración tras refresh de pestaña

Flujo estándar al cargar `<servicio>-ui`:

```
1. main.tsx monta <App />
2. ThemeProvider lee useThemeStore desde localStorage
3. TenantProvider lee useTenantStore desde sessionStorage; si vacío, redirige a iam-service
4. AuthProvider llama whoami:
   - 200 → useAuthStore.setUser(...)
   - 401 → silent refresh; si falla, redirect a login
5. BrandingProvider llama /v1/config/branding y aplica tokens
6. RouterProvider monta rutas; la primera ruta hace fetch de sus datos
```

Tiempo objetivo de cold start a "primera vista útil": **< 1.5 s** sobre 4G. Cubierto por:

- Bundle inicial gzip ≤ 600 KB (§3.x métricas por UI).
- Lazy loading por subdominio (`React.lazy`).
- Prefetch crítico (`whoami` + `branding`) en paralelo.

### 6.9. Catálogos de larga vida

Datos remotos casi-inmutables (cambian semanal o anual): festivos del año, plan de cuentas, conceptos de nómina, tipos de identificación, entidades de seguridad social.

**Patrón:**

```ts
export function useCatalogoConceptosNomina() {
  return useQuery({
    queryKey: ['catalogos', 'nomina', 'conceptos'],
    queryFn: ({ signal }) => catalogosApi.conceptosNomina(signal),
    staleTime: Infinity,           // nunca refetch automático
    gcTime: Infinity,              // mantener en cache mientras viva la pestaña
    refetchOnWindowFocus: false,
    refetchOnMount: false,
  })
}
```

**Invalidación manual:**

- Al recibir evento `nomina.catalogo.conceptos_actualizado` (vía polling de evento o webhook), llamar `qc.invalidateQueries({ queryKey: ['catalogos', 'nomina', 'conceptos'] })`.
- Botón "Refrescar catálogos" en pantalla de configuración para admin.

**Catálogos típicos del DS (no de cada servicio):**

| Catálogo | Endpoint | TTL en frontend |
|----------|----------|-----------------|
| Festivos colombianos del año | Embebido en `@gesprecon/ds/data/festivos-colombia.ts` (no HTTP) | n/a, dato versionado |
| Tipos de identificación | `/v1/comercial/catalogos/tipos-identificacion` | `Infinity` |
| Departamentos / municipios DANE | `/v1/config/dane/{departamentos,municipios}` | `Infinity` |
| Conceptos DIAN | `/v1/dian/catalogos/{tipos-documento}` | `Infinity` |

### 6.10. Inventario detallado por `<servicio>-ui`

#### 6.10.1. `comercial-ui`

```
Query keys factories:
  clientesQueryKeys      → all, list(filters), detail(id)
  suscriptoresQueryKeys  → all, list, detail
  facturasQueryKeys      → all, list, detail, items(id)
  recaudosQueryKeys      → all, list, detail
  reportesComQueryKeys   → all, facturacion(rango), recaudos(rango), cartera(rango)
  catalogosComQueryKeys  → tiposIdentificacion, tiposFactura, formasPago

Zustand stores:
  useFiltrosComercialStore     → filtros persistentes de listados (sessionStorage)
  useWizardFacturaStore        → borrador de factura: paso, cliente, items, totales

Contexts:
  (sólo los transversales del DS)
```

#### 6.10.2. `dian-ui`

```
Query keys factories:
  enviosDianQueryKeys    → all, list(filters), detail(id), metricas(rango)
  configDianQueryKeys    → config, certificadoInfo
  conciliacionQueryKeys  → byPeriodo(periodoId)

Zustand stores:
  useDianConfigStore        → config DIAN (ambiente, NIT emisor) — boot only, no persist
  useFiltrosEnviosStore     → filtros activos (estado, periodo, rango)
```

#### 6.10.3. `contabilidad-ui`

```
Query keys factories:
  planCuentasQueryKeys    → all, list, jerarquia, detail(codigo)
  periodosContQueryKeys   → all, list, detail(id), abierto
  asientosQueryKeys       → all, list, detail(id), borradores
  librosQueryKeys         → diario(rango), mayor(cuenta, rango), auxiliar(cuenta, rango)
  balanceQueryKeys        → byFecha(fecha)
  estadosQueryKeys        → balanceGeneral, resultados, flujoEfectivo, patrimonio
  comprobantesNominaQueryKeys → byPeriodo(periodoId)
  homologacionQueryKeys   → ccpetToNicsp, mapeoSui
  exportacionQueryKeys    → job(jobId)

Zustand stores:
  useFiltrosLibrosStore   → cuenta, rango, vigencia (sessionStorage)
  useWizardAsientoStore   → cabecera + detalles con débito/crédito, validación cuadre en vivo
  useExportacionStore     → jobs en curso (jobId, status, started_at)
```

#### 6.10.4. `presupuesto-ui`

```
Query keys factories (1 por sub-app):
  rubrosQueryKeys         → all, list, detail(id), saldo(id), saldos (batch)
  bpinQueryKeys           → all, list, detail
  cdpQueryKeys            → all, list, detail(id), porRubro(rubroId), porBeneficiario(benId)
  rpQueryKeys             → all, list, detail(id), porCdp(cdpId), porBeneficiario(benId)
  opQueryKeys             → all, list, detail(id), porRp(rpId)
  ppQueryKeys             → all, list, detail(id), porOp(opId)
  modificacionesQueryKeys → all, list, detail(id), pendientes
  ingresosQueryKeys       → all, drxc, reintegros
  reservasQueryKeys       → all, list, detail
  vigenciasQueryKeys      → all, list, activa, abiertas
  reportesPresQueryKeys   → modificaciones, ejecucionIngresos, disponibilidad, registro, ...
                            cdpsPorRubro, rpsPorRubro, movimientosMensuales, inpanut,
                            f06, f06a, f07, f07a

Zustand stores:
  useFiltrosCdpStore       → estado, rubro, vigencia, fechas, beneficiario
  useFiltrosRpStore        → idem
  useFiltrosOpStore        → idem
  useFiltrosPpStore        → idem
  useFiltrosModifStore     → idem
  useWizardCdpStore        → wizard de creación de CDP
  useWizardRpStore         → wizard de expedición de RP con multi-selección de CDPs
  useWizardModificacionStore → tablas aumenta/disminuye con cuadre en vivo
  useDashboardKpisStore    → KPIs visibles en home con refresh corto
```

#### 6.10.5. `nomina-ui`

```
Query keys factories:
  empleadosQueryKeys      → all, list, detail(id), conceptos(id), historial(id)
  periodosNomQueryKeys    → all, list, detail(id), resumen(id), empleadosPeriodo(id)
  novedadesQueryKeys      → all, list, detail(id), porEmpleado(empId), porPeriodo(pId)
  prestacionesQueryKeys   → all, list, detail(id), porEmpleado(empId)
  retroactivosQueryKeys   → all, list, detail(id)
  pilaQueryKeys           → byPeriodo(periodoId), detail(id)
  configuracionNominaQueryKeys → general, conceptos, rubros
  simuladorQueryKeys      → resultado(input)
  dashboardNomQueryKeys   → kpis
  reportesNomQueryKeys    → plantaPersonal, empleadosPorCC, liquidaciones, prestaciones,
                            retroactivos, pila

Zustand stores:
  useFiltrosEmpleadosStore  → busqueda, cargo, centroCosto, estado, tipoContrato
  useFiltrosPeriodosStore   → anio, mes, estado, tipo
  useFiltrosNovedadesStore  → empleado, periodo, tipo
  useWizardLiquidacionStore → wizard de liquidación de prestaciones
  useWizardRetroactivoStore → motivo, periodo origen, periodos afectados, diferencial
  useCalculoPeriodoStore    → jobId, progreso, mensajes, started_at
  useFiltrosPilaStore       → periodo, estado
```

### 6.11. Antipatrones prohibidos

| Antipattern | Razón | Sustituto |
|-------------|-------|-----------|
| `useState` con datos del backend | Sin invalidación, sin retry, sin cache | TanStack Query |
| `useEffect + fetch` | Reinventa TanStack Query peor | TanStack Query |
| `localStorage.setItem('cdps_cache', ...)` | Cache manual frágil; riesgo cross-tenant | TanStack Query con `staleTime` |
| `Redux` para server state | Sobre-ingeniería; boilerplate | TanStack Query |
| `Context` con setter mutable para auth/tenant | Re-renders innecesarios; testing complicado | Zustand store |
| `qc.invalidateQueries()` sin argumento | Invalida TODO; impredecible | Keys explícitas |
| `qc.setQueryData(...)` con datos parciales | Inconsistencia con backend | Esperar respuesta completa o refetch |
| `useTenantStore.subscribe(...)` con efectos secundarios | Lifecycle implícito | `useChangeTenant` con flujo explícito |
| `staleTime: 0` global | Refetch en cada mount | `staleTime: 60_000` default; override por query |
| `keepPreviousData: true` (deprecado en TanStack v5) | API obsoleta | `placeholderData: (prev) => prev` |
| Zustand store global con 30+ propiedades | Acoplamiento; re-renders masivos | Múltiples stores por dominio |
| Mutación que invalida `['nomina']` entero | Refetch en cascada de 20+ queries | Invalidación granular |
| `refetchInterval` constante sin condición de parada | Polling perpetuo | Función con guard que devuelve `false` |

### 6.12. Decisiones cerradas y diferidas

**Cerradas:**

1. Cinco tipos de estado canónicos; cada uno con su herramienta única.
2. Server state: TanStack Query 5; UI compartido: Zustand; UI local: `useState/useReducer`; formularios: RHF + Zod; catálogos: TanStack Query con `staleTime: Infinity`.
3. Redux explícitamente descartado.
4. QueryClient único por SPA con defaults declarados.
5. Factory de query keys obligatoria; strings sueltos prohibidos.
6. Zustand stores ≤ 10 propiedades; una por dominio.
7. Context React sólo para configuración inmutable.
8. Cambio de tenant: `qc.clear()` + reset de todas las Zustand stores locales.
9. Persistencia de TanStack Query entre sesiones: **no** en v0.
10. Persistencia selectiva de Zustand stores: `sessionStorage` (sesión) o `localStorage` (preferencias).
11. Catálogos con `staleTime: Infinity`; invalidación manual o por evento.
12. Cold start objetivo: < 1.5 s sobre 4G a primera vista útil.

**Diferidas:**

- Persistencia de TanStack Query cache con TanStack Query Persister (post-v0 si LCP cold start es alto).
- Suscripción a WebSocket / SSE para reemplazar polling en queries específicas.
- Optimistic updates con rollback automático para mutaciones no financieras (toggle, marcar leído).
- Federación de cache entre `<servicio>-ui` (compartir resultados de `whoami` o branding entre pestañas vía `BroadcastChannel`): evaluable post-v0.

---

## 7. Estrategia de cutover monolito → SPAs independientes

### 7.1. Patrón "strangler frontend"

F-Frontend aplica el patrón **strangler fig** a la capa de presentación: en lugar de reescribir el monolito frontend de golpe, se **extraen módulos uno a uno**, cada uno a su propia SPA bajo subdominio propio. Durante la transición coexisten:

- **Monolito frontend** original servido en `app.<tenant>.gesprecon.local` (subpath `/<modulo>`).
- **SPAs extraídas** servidas en `<servicio>.<tenant>.gesprecon.local`.

Traefik decide a qué backend enrutar cada request según el host del navegador. La cookie de iam viaja a ambos (dominio padre `*.gesprecon.local`), así la sesión es transparente para el usuario.

```
                 ┌──────────────────────────────────────┐
                 │            Traefik (TLS)              │
                 └────┬────────────────────────────┬─────┘
                      │                            │
        app.<tenant>.gesprecon.local       <svc>.<tenant>.gesprecon.local
                      │                            │
                      ▼                            ▼
        ┌──────────────────────────┐   ┌──────────────────────────┐
        │  monolito frontend       │   │  <servicio>-ui            │
        │  (módulos no extraídos)  │   │  (SPA independiente)      │
        └──────────────────────────┘   └──────────────────────────┘
```

**Regla principal:** cada extracción es un **release independiente**. Si una extracción se posterga, el monolito sigue sirviendo el módulo original sin cambios. Si una extracción falla en producción, Traefik vuelve a apuntar al monolito (§7.13).

### 7.2. Pre-condiciones de cualquier extracción

Antes de iniciar la sub-fase F-Frontend.N de extracción de un módulo, las siguientes condiciones deben cumplirse:

| # | Condición | Verificación |
|---|-----------|---------------|
| 1 | Servicio backend F8.N en staging estable | OpenAPI publicado, smoke E2E del backend en verde durante 7 días |
| 2 | `@gesprecon/ds` ≥ versión mínima requerida | `pnpm view @gesprecon/ds version` en CI; bloquea si < requerida |
| 3 | Subdominio `<servicio>.<tenant>.gesprecon.local` resuelve con TLS válido | `curl -I https://...` devuelve 200 + cert válido |
| 4 | iam-service emite cookie con `Domain=.<tenant>.gesprecon.local` | Inspección manual + smoke E2E que valida cookie cross-subdomain |
| 5 | Plan de rollback documentado | PR del plan aprobado por owner antes de cutover (§16) |
| 6 | Pipeline GitHub Actions del nuevo repo en verde | Build + tests + Docker push exitosos en `main` |
| 7 | Smoke Playwright en staging del nuevo `<servicio>-ui` | Mínimo 5 escenarios pasan |
| 8 | Bundle inicial gzip dentro del objetivo | < límite declarado en §3.x |
| 9 | Web Vitals reportados a observabilidad | LCP p75 staging < objetivo |
| 10 | Tenant sandbox con datos sintéticos para sustained check | Datos no productivos, restaurables |

Si alguna falla, **no se inicia el cutover**. La extracción espera.

### 7.3. Mapping detallado monolito → `<servicio>-ui`

Cada carpeta `frontend/src/modules/<x>/` del monolito tiene un destino concreto:

| Carpeta monolito | Archivos | Líneas | Destino | Acción de extracción |
|------------------|----------|--------|---------|----------------------|
| `comercial/` | 5 | 709 | `comercial-ui` (existente Manus → converger) | Migrar repo + alinear stack + DS + interceptores |
| `presupuestal/` | 441 | 88 390 | `presupuesto-ui` (nuevo repo) | Mover íntegro; descomponer en submódulos según `disponibilidades`, `registros`, `obligaciones`, `pagos`, `modificaciones`, `ingresos`, `reservas`, `reportes`, `vigencias`, `cierre-vigencia`, `presupuesto`, `catalogos`, `catalogos-contables`, `responsables` |
| `nomina/` | 141 | 46 493 | `nomina-ui` (nuevo repo) | Mover íntegro; descomponer en `empleados`, `periodos`, `novedades`, `prestaciones`, `retroactivos`, `pila`, `planillas`, `configuracion`, `configuracion-rubros`, `simulador`, `dashboard` |
| `contabilidad/` | 94 | 24 175 | `contabilidad-ui` (nuevo repo) | Mover íntegro; descomponer en `plan-cuentas`, `periodos`, `asientos`, `comprobantes-nomina`, `libros`, `balance`, `estados`, `conciliacion`, `homologacion`, `mapeo-sui`, `reportes` |
| (lógica DIAN embebida en `nomina/` actual: `nominaElectronicaService.ts`, pantallas DIAN dentro de PILA) | ~10 archivos | ~2 500 | `dian-ui` (nuevo repo, desde cero) | **No mover**: crear desde cero con UI rediseñada sobre el OpenAPI de `dian-service`; los archivos del monolito se eliminan al cerrar F-Frontend.5 |
| `contratacion/` | 38 | 9 928 | (permanece en monolito residual) | Sin cambios; sigue bajo `app.<tenant>.gesprecon.local/contratacion` |
| `viaticos/` | 8 | 1 922 | (permanece) | Sin cambios |
| `beneficiarios/` | 30 | 7 967 | (permanece; transversal) | Sin cambios; eventualmente sub-app de `iam-service` (decisión post-v0) |
| `deudores/` | 14 | 3 232 | (permanece) | Sin cambios |
| `vigencias/` | 20 | 3 669 | (permanece; transversal) | El concepto de vigencia se consume vía endpoint común; cada UI lo lee, no lo gestiona |
| `gestion-empresas/`, `usuarios/`, `autenticacion/` | 38 | 8 538 | (permanece; tendrían destino en `iam-service`) | Plataforma; ruta futura |
| `configuracion/` | 30 | 5 295 | (permanece) | Sin cambios |
| `superadmin/` | 25 | 6 203 | (permanece) | Sin cambios |
| `centros-costos/` | 3 | 624 | (permanece; transversal) | Sin cambios |
| `dashboard/` | 1 | 430 | (permanece; potencial `suite-shell`) | Sin cambios v0 |

**Total extraído al cierre de F-Frontend.6:** ≈ 159 058 líneas (77 % del frontend original).
**Total residual:** ≈ 48 000 líneas (23 %).

### 7.4. Sub-fase F-Frontend.0 — preparación (2 semanas, riesgo bajo)

**Objetivo:** dejar la infraestructura lista. No se extrae ningún módulo en F-Frontend.0.

**Entregables:**

1. Repo `gesprecon-ds` creado, publicado en GHCR como `@gesprecon/ds@1.0.0` (proceso §4.12).
2. Plantilla de repo `<servicio>-ui` documentada y commiteada como template GitHub.
3. Pipeline GitHub Actions canónico funcional (Anexo A).
4. Traefik configurado con wildcard cert Let's Encrypt para `*.<tenant>.gesprecon.local`.
5. DNS de los 5 subdominios `comercial.*`, `dian.*`, `contabilidad.*`, `presupuesto.*`, `nomina.*` apuntando a Traefik (cada uno todavía sin SPA detrás).
6. iam-service emite cookie con `Domain=.<tenant>.gesprecon.local` (cambio coordinado con F8.1).
7. Monolito frontend refactorizado para consumir `@gesprecon/ds@1.0.0` en lugar de imports locales (`@/components/ui/*` → `@gesprecon/ds`).

**Criterio de cierre:** smoke E2E del monolito tras refactor a `@gesprecon/ds` pasa al 100 %; visual regression entre commit pre y post < 1 px.

**Riesgo si falla:** rollback del refactor del monolito (revert + redeploy). Extracciones quedan bloqueadas hasta resolver.

### 7.5. Sub-fase F-Frontend.1 — `comercial-ui` (4 semanas, riesgo bajo-medio)

**Objetivo:** convergir el módulo Comercial existente en Manus al estándar F-Frontend, desplegado en VPS Gesprecon detrás de Traefik.

**Pre-condiciones específicas:**

- Subdominio `comercial.<tenant>.gesprecon.local` resuelve.
- Acceso al repo Manus de Comercial (clonable a `comercial-ui` en GitHub Gesprecon).

**Sub-pasos (cronograma de 4 semanas):**

| Semana | Hito |
|--------|------|
| 1 | Crear repo `comercial-ui`; aplicar plantilla; importar código de Manus; auditar stack contra canónico (§13) |
| 2 | Refactor: consumir `@gesprecon/ds`, adoptar TanStack Query + RHF + Zod donde falte, lazy loading por sub-app |
| 3 | Implementar interceptores (auth cookie HttpOnly de iam, `X-Tenant-ID`, `X-Correlation-ID`, `traceparent`, error mapping); reemplazar auth Manus; smoke E2E en staging |
| 4 | Cutover a `comercial.<tenant>.gesprecon.local`; redirección 301 desde `comercialapp-zkuwzctp.manus.space` durante 90 días; sustained check 7 días; decommission Manus |

**Criterio de cierre (§13.8):**

1. Repo `comercial-ui` en GitHub Gesprecon con estructura del Anexo A.
2. Stack coincide con canónico F-Frontend.
3. Auth por cookie HttpOnly de iam-service funcional en prod.
4. `X-Tenant-ID` + `X-Correlation-ID` propagados en todas las requests.
5. CSP estricta servida por nginx (§9.2).
6. Pipeline GitHub Actions verde y reproducible.
7. Imagen Docker desplegada en VPS Gesprecon detrás de Traefik.
8. Smoke Playwright 5 escenarios pasa.
9. Web Vitals reportados; LCP p75 prod < 2.0 s.
10. Manus apagado y redirección activa.

**Salvaguardas:**

- Durante semana 4, Manus sigue activo. Si sustained check falla en VPS, Traefik vuelve a redirigir 301 al revés (Manus permanece operativo hasta 30 días post-cutover como seguro).

### 7.6. Sub-fase F-Frontend.2 — `dian-ui` (3 semanas, riesgo medio)

**Objetivo:** primer frontend nuevo construido **desde cero** bajo F-Frontend. Toma del monolito sólo la lógica de envíos DIAN (hoy en `nomina/services/nominaElectronicaService.ts` y pantallas dispersas en PILA).

**Pre-condiciones específicas:**

- F8.2 (`dian-service`) en staging estable.
- OpenAPI de `dian-service` publicado.

**Sub-pasos:**

| Semana | Hito |
|--------|------|
| 1 | Crear repo `dian-ui` desde plantilla; codegen tipos OpenAPI; setup interceptores; setup CI/CD; deploy a staging vacío |
| 2 | Implementar 4 submódulos: configuración, envíos, conciliación, monitoreo. Cablear hooks TanStack Query + Zustand stores. Smoke E2E mínimo. |
| 3 | Cutover: rutas DIAN del monolito (`/nomina/pila`, sub-rutas DIAN) redirigen a `dian.<tenant>.gesprecon.local`. Sustained check 7 días. Eliminar pantallas DIAN del monolito. |

**Criterio de cierre:**

- Listado de envíos DIAN visible bajo subdominio nuevo.
- Reintento de envío rechazado funcional end-to-end (UI → `dian-service` → DIAN).
- Polling 5 s sobre envíos ENVIANDO operativo.
- Bundle < 250 KB gzip.
- LCP p75 < 1.5 s.
- Smoke 4 escenarios pasa.

**Particularidad:** `nomina-ui` aún no existe en F-Frontend.2. Las pantallas DIAN se enlazan desde el módulo `nomina/` del monolito vía link directo a `dian.<tenant>.gesprecon.local`. Al extraer `nomina-ui` (F-Frontend.5), los enlaces se mantienen sin cambios.

### 7.7. Sub-fase F-Frontend.3 — `contabilidad-ui` (4 semanas, riesgo medio-alto)

**Objetivo:** extraer `frontend/src/modules/contabilidad/` (24 175 líneas) a `contabilidad-ui`.

**Pre-condiciones específicas:**

- F8.3 (`contabilidad-service`) en staging estable durante 14 días.
- OpenAPI estable; tipos generados consistentes con monolito.

**Sub-pasos:**

| Semana | Hito |
|--------|------|
| 1 | Crear repo `contabilidad-ui`; codegen tipos; mover `src/modules/contabilidad/` íntegro; ajustar imports `@/` → estructura del nuevo repo; eliminar dependencias residuales del monolito |
| 2 | Refactor: dividir en 10 submódulos (`plan-cuentas`, `periodos`, `asientos`, `comprobantes-nomina`, `libros`, `balance`, `estados`, `conciliacion`, `homologacion`, `mapeo-sui`, `reportes`); lazy loading por submódulo |
| 3 | Cablear Zustand stores (filtros libros, wizard asiento, exportación); consumir endpoints de `contabilidad-service` (no de monolito); smoke E2E en staging |
| 4 | Cutover: rutas `/contabilidad/*` del monolito redirigen a `contabilidad.<tenant>.gesprecon.local`; sustained check 14 días; eliminar `frontend/src/modules/contabilidad/` del monolito |

**Criterio de cierre:**

- Asiento manual creable end-to-end.
- Libro mayor por cuenta con rango de fechas funcional.
- Cierre de periodo (sandbox) funcional.
- Exportación PDF/Excel vía job ID funcional.
- Bundle < 500 KB gzip.
- LCP p75 < 2.5 s.
- Smoke 6 escenarios pasa.
- Visual regression contra monolito: delta < 5 % en pantallas principales.

**Riesgo elevado por:**

- Volumen (24 k líneas a mover).
- Dependencia con eventos backend (`contabilidad.asiento.automatico.creado`) que llegan via polling.
- Múltiples sub-apps con cuadre matemático (balance comprobación, estados financieros).

**Mitigación:** dual-deploy 14 días — monolito y `contabilidad-ui` coexisten servidos por Traefik con weight (10 % al nuevo, 90 % al viejo). Cada día sin incidentes incrementa peso. Si falla, peso vuelve a 0 % nuevo.

### 7.8. Sub-fase F-Frontend.4 — `presupuesto-ui` (5 semanas, riesgo alto)

**Objetivo:** extraer `frontend/src/modules/presupuestal/` (88 390 líneas, 441 archivos — el módulo **más grande**) a `presupuesto-ui`.

**Pre-condiciones específicas:**

- F8.4 (`presupuesto-service`) en staging estable durante **21 días**.
- `contabilidad-ui` operativa en prod ≥ 14 días sin incidentes (presupuesto depende de eventos de contabilidad para mostrar comprobantes generados).
- OpenAPI completo de `presupuesto-service` con 15 sub-apps documentadas.

**Sub-pasos:**

| Semana | Hito |
|--------|------|
| 1 | Crear repo `presupuesto-ui`; codegen; mover íntegro; ajustar imports; descomponer en 15 sub-bounded contexts conservando estructura interna del monolito (`presupuesto/`, `catalogos/`, `disponibilidades/`, `registros/`, `obligaciones/`, `pagos/`, `pagos-no-presupuestales/`, `modificaciones/`, `ingresos/`, `reservas/`, `responsables/`, `vigencias/`, `cierre-vigencia/`, `catalogos-contables/`, `reportes/`) |
| 2 | Refactor: lazy loading **obligatorio** por sub-app (bundle inicial < 600 KB gzip implica que el dashboard sólo carga su código); cablear factory de query keys para los 11 sub-dominios |
| 3 | Reescritura del flujo crítico **expedir RP vinculado a múltiples CDPs** validando saldos en vivo (`staleTime` 30 s); validar cuadre de modificaciones (aumenta = disminuye); reescritura de reportes Contraloría F06/F06A/F07/F07A |
| 4 | Smoke E2E: 7 escenarios (home, crear CDP, expedir RP, causar OP, pagar PP, modificación aprobada, reporte F06); visual regression de 20 pantallas más usadas |
| 5 | Cutover: rutas `/presupuesto/*`, `/cdp/*`, `/rp/*`, `/obligaciones/*`, `/pagos/*`, `/modificaciones/*`, `/reportes/*` del monolito redirigen a `presupuesto.<tenant>.gesprecon.local`; dual-deploy con weight 14 días; sustained check; eliminar `frontend/src/modules/presupuestal/` |

**Criterio de cierre:**

- Ciclo CDP → RP → OP → PP ejecutable end-to-end.
- Modificación presupuestal con cuadre en vivo funcional.
- Cierre de vigencia (sandbox) funcional.
- 4 reportes de Contraloría exportables.
- Bundle inicial < 600 KB gzip.
- LCP p75 < 2.5 s.
- INP p75 < 200 ms en formularios de CDP/RP con saldos en vivo.

**Riesgos elevados:**

- Volumen (88 k líneas).
- Reglas de negocio complejas (saldos, vinculación múltiple CDP↔RP, cuadre de modificaciones).
- Reportes Contraloría con formato estricto (F06/F06A/F07/F07A — fiscales).

**Mitigaciones:**

- Dual-deploy con weight progresivo durante 21 días (no 14).
- Snapshot de queries TanStack Query antes del cutover (`devtools`); permite comparar resultados pre/post.
- Comparativa automática: para 100 CDPs aleatorios del tenant sandbox, comparar saldo y estado entre monolito y `presupuesto-ui`. Tolerancia: 0 (saldos deben ser idénticos al centavo).

### 7.9. Sub-fase F-Frontend.5 — `nomina-ui` (4 semanas, riesgo alto)

**Objetivo:** extraer `frontend/src/modules/nomina/` (46 493 líneas, 141 archivos) a `nomina-ui`. **Último frontend extraído.**

**Pre-condiciones específicas:**

- F8.5 (`nomina-service`) en staging estable durante **21 días**.
- `presupuesto-ui` operativa en prod ≥ 14 días sin incidentes (nómina genera CDP/RP automáticos vía evento; nómina enlaza a `presupuesto-ui` para ver el documento generado).
- `contabilidad-ui` operativa (nómina genera comprobantes Egreso y PILA vía evento).
- `dian-ui` operativa (nómina enlaza al envío DIAN del periodo).

**Sub-pasos:**

| Semana | Hito |
|--------|------|
| 1 | Crear repo `nomina-ui`; codegen; mover íntegro; ajustar imports; descomponer en 11 submódulos |
| 2 | Refactor: lazy loading por submódulo; cablear `useCalculoPeriodoStore` con polling job ID; integrar wizards retroactivos y liquidación de prestaciones |
| 3 | Reescritura del flujo crítico **aprobar periodo → CDP/RP automáticos via evento backend → mostrar links a `presupuesto-ui`**; cablear `useChangeTenant` con cleanup; smoke E2E completo |
| 4 | Cutover: rutas `/nomina/*` del monolito redirigen a `nomina.<tenant>.gesprecon.local`; dual-deploy 14 días; sustained check; eliminar `frontend/src/modules/nomina/` + archivos DIAN residuales |

**Criterio de cierre:**

- Cálculo de periodo con polling job ID funcional.
- Aprobación de periodo con doble confirmación + palabra clave ("APROBAR") funcional.
- Pago de periodo con wizard 3 pasos funcional.
- Liquidación de prestaciones con wizard funcional.
- Generación de PILA exportable funcional.
- Bundle < 550 KB gzip.
- LCP p75 < 2.5 s.
- Smoke 7 escenarios pasa.
- Comparativa de cálculo de un periodo idéntico entre monolito y `nomina-ui`: diferencia 0 centavos en totales devengado, deducido y neto.

**Riesgos elevados:**

- Volumen (46 k líneas).
- Cálculos monetarios (toda nómina; tolerancia 0 centavos).
- Operación más crítica del producto (aprobar periodo dispara cadena de eventos a presupuesto, contabilidad, DIAN).

**Mitigaciones:**

- Dual-deploy 14 días con weight progresivo.
- Periodos de prueba duplicados en sandbox: el mismo cálculo se dispara en monolito y `nomina-ui`; un job de comparación reporta delta a observabilidad.
- Aprobación bloqueada en `nomina-ui` hasta sustained check ≥ 7 días sin diff.

### 7.10. Sub-fase F-Frontend.6 — cierre y monolito residual (2 semanas, riesgo medio)

**Objetivo:** consolidar el monolito residual con los módulos no extraídos y publicarlo bajo subdominio diferenciado.

**Sub-pasos:**

| Semana | Hito |
|--------|------|
| 1 | Renombrar el subdominio del monolito de `app.<tenant>.gesprecon.local` a `legacy.<tenant>.gesprecon.local`; 301 desde `app.*` al shell (si existe) o al primer módulo contratado |
| 2 | Si decisión §9 confirma `suite-shell` v1: publicar `suite-shell` en `app.<tenant>.gesprecon.local` con menú de módulos contratados; cada item enlaza a su `<servicio>-ui` o al monolito residual |

**Estado al cierre F-Frontend.6:**

- 5 SPAs independientes activas: `comercial-ui`, `dian-ui`, `contabilidad-ui`, `presupuesto-ui`, `nomina-ui`.
- Monolito residual bajo `legacy.<tenant>.gesprecon.local` con: contratación, viáticos, beneficiarios, deudores, vigencias, configuración, superadmin, autenticación, gestión-empresas, usuarios, centros-costos, dashboard.
- `suite-shell` opcional bajo `app.<tenant>.gesprecon.local`.
- 77 % del frontend original servido por SPAs independientes.

### 7.11. Técnicas de transición

#### 7.11.1. Redirects 301 en Traefik

Durante cada cutover, las rutas del monolito que cambian de dominio reciben redirect 301 desde Traefik:

```yaml
# traefik/dynamic.yml
http:
  middlewares:
    redirect-cdp-to-presupuesto:
      redirectRegex:
        regex: ^https://app\.([^/]+)/cdp(.*)$
        replacement: https://presupuesto.${1}/cdp${2}
        permanent: true
  routers:
    legacy-cdp:
      rule: Host(`app.<tenant>.gesprecon.local`) && PathPrefix(`/cdp`)
      middlewares: [redirect-cdp-to-presupuesto]
      service: noop@internal
```

**Duración del redirect:** 90 días por ruta. Después se desactiva (los enlaces guardados por usuarios deberían haberse actualizado).

#### 7.11.2. Dual-deploy con weight progresivo

Permite servir el módulo nuevo a una fracción del tráfico mientras se mide salud:

```yaml
http:
  services:
    contabilidad-bridge:
      weighted:
        services:
          - name: monolito-contabilidad@docker
            weight: 90
          - name: contabilidad-ui@docker
            weight: 10
```

**Plan típico de incremento:** 10 % → 25 % → 50 % → 80 % → 100 %, **un escalón por día**, con guardia: si Web Vitals o errores se degradan, se revierte al escalón anterior.

#### 7.11.3. Header-based canary (alternativa al weight)

Para validación con usuarios internos antes del weight progresivo:

```yaml
- traefik.http.routers.contabilidad-ui-canary.rule=Host(`app.<tenant>.gesprecon.local`)
    && Headers(`X-Canary`, `contabilidad-v2`) && PathPrefix(`/contabilidad`)
```

Usuarios con cookie `X-Canary=contabilidad-v2` van al `contabilidad-ui`; resto al monolito. Permite validar con un grupo controlado antes de abrir a todos.

#### 7.11.4. Sincronización de sesión

La cookie de iam con `Domain=.<tenant>.gesprecon.local` viaja a todos los subdominios. Al hacer login una vez en `nomina.<tenant>.gesprecon.local`, una navegación a `presupuesto.<tenant>.gesprecon.local` no exige nuevo login.

**Caveat:** `SameSite=Lax` permite redirects 301 cross-subdomain. Si en algún momento se cambia a `SameSite=Strict`, los redirects pierden la cookie en el primer hop; revisar antes de cambiar.

### 7.12. Criterios go/no-go por extracción

Antes de pasar del weight 10 % al 25 % en cualquier dual-deploy, las siguientes métricas deben verificarse:

| Categoría | Métrica | Umbral |
|-----------|---------|--------|
| **Performance** | LCP p75 staging del nuevo | ≤ objetivo §3.x |
| Performance | INP p75 staging | ≤ 200 ms |
| Performance | Bundle inicial gzip | ≤ objetivo §3.x |
| **Funcional** | Smoke E2E | 100 % de escenarios verdes |
| Funcional | Diferencia en datos críticos contra monolito | 0 (saldos, totales, comprobantes) |
| **Seguridad** | CSP estricta servida | Verificado por `curl -I` |
| Seguridad | Cookies HttpOnly viajando | Verificado por smoke con cookie inspection |
| Seguridad | Sin `console.log` en producción | `grep` sobre bundle build |
| **Observabilidad** | Web Vitals reportados | Endpoint `/v1/observability/web-vitals` recibiendo eventos |
| Observabilidad | `traceparent` propagado | Tempo muestra traza completa frontend → backend |
| **Estabilidad** | Tasa de errores no capturados | < 0.1 % de sesiones en 24 h |
| Estabilidad | Sustained check sin incidentes | ≥ 24 h en cada escalón |

**Go/no-go decision matrix:**

| Resultado | Acción |
|-----------|--------|
| Todos los umbrales en verde | Pasar al siguiente escalón |
| 1 umbral en amarillo (< 10 % desviación) | Investigar; pasar al siguiente escalón si raíz identificada |
| ≥ 2 umbrales amarillos o 1 rojo | Revertir al escalón anterior; postmortem; reintento ≥ 48 h |
| Pérdida de sesión / sesiones cruzadas entre tenants | **Rollback inmediato a 0 %**; incident response P1 |

### 7.13. Salvaguardas y rollback parcial

#### 7.13.1. Salvaguardas durante cutover

1. **Snapshot Docker** del monolito frontend antes de cualquier cutover. Tag inmutable `monolito-frontend:pre-fX.Y-<gitsha7>`.
2. **Backup de Traefik dynamic.yml** antes de aplicar el cambio de routing.
3. **Comparación de datos críticos** entre monolito y SPA nueva (`scripts/compare-saldos.ts`, `scripts/compare-totales-nomina.ts`).
4. **Feature flag por tenant** (servido por `iam-service` en `whoami.feature_flags`): `frontend.<modulo>_v2 = false|true`. Permite forzar tenant individual al monolito o al nuevo según valor.
5. **Comunicación al usuario:** banner persistente durante cutover ("Estamos migrando esta pantalla; si encuentra un problema, copie el correlation ID y reporte a soporte").

#### 7.13.2. Rollback parcial (un módulo)

Si una extracción falla en producción tras el cutover completo (weight 100 %):

```
Tiempo: 0     5min     30min    1h
        │      │        │       │
Detect ─┘      │        │       │
       Decide  │        │       │
       Traefik weight 100→0 (rollback)
                │       │       │
                Validar weight 0 funcional
                        │       │
                        Comms a usuarios
                                │
                                Postmortem en 24h
```

**Pasos operativos:**

1. Confirmar incidente (P1 o P2 con impacto al cliente).
2. Editar `traefik/dynamic.yml`: weight de la SPA nueva → 0; weight del monolito → 100.
3. `docker compose up -d traefik` (Traefik recarga config sin downtime).
4. Validar: `curl -I` sobre rutas críticas devuelve 200 desde el monolito.
5. Comunicar al canal #incidents y al cliente afectado.
6. Postmortem en 24 h con plan de re-extracción.

**Time to rollback objetivo:** < 5 minutos desde detección.

#### 7.13.3. Rollback completo del programa F-Frontend

Hipotético. Si tras F-Frontend.5 surge un problema sistémico (ej. iam-service no escala el JWT cross-subdomain), el rollback es:

1. Traefik vuelve a apuntar todas las rutas al monolito frontend (asume que sigue construible).
2. Suspender pipelines de los `<servicio>-ui`.
3. Postmortem corporativo + revisión del plan.

**Pre-condición no obvia:** el monolito frontend **no se elimina** del repo en F-Frontend.6. Se le quita el código de los módulos extraídos pero la build infraestructura permanece. Esto permite "renacer" el monolito si una SPA fracasa.

### 7.14. Postmortems y aprendizaje

Cada sub-fase F-Frontend.N **debe** cerrarse con un postmortem corto (1 página) escrito en `docs/postmortems/f-frontend-N.md`:

| Sección | Contenido |
|---------|-----------|
| Resumen | 3 líneas: qué se extrajo, cuándo, resultado |
| Métricas finales | LCP, INP, bundle, smoke, error rate |
| Salió bien | 3-5 puntos |
| Salió mal | 3-5 puntos |
| Sorpresas | Descubrimientos no previstos |
| Decisiones diferidas creadas | Lista enlazable |
| Acciones para la siguiente sub-fase | Items concretos accionables |

El postmortem se revisa antes de iniciar la siguiente sub-fase. Cualquier acción identificada se aplica a la siguiente extracción.

### 7.15. Decisiones cerradas y diferidas

**Cerradas:**

1. Patrón strangler fig aplicado a la capa de presentación: extracciones módulo a módulo, no big bang.
2. Orden de extracción: comercial → dian → contabilidad → presupuesto → nomina.
3. Sub-fase F-Frontend.0 prepara infraestructura (DS, plantilla, Traefik, DNS) antes de extraer.
4. Coexistencia monolito + SPAs vía routing Traefik por host.
5. Cookie iam con `Domain=.<tenant>.gesprecon.local` para sesión cross-subdomain.
6. Dual-deploy con weight progresivo (10 % → 25 % → 50 % → 80 % → 100 %, un escalón por día).
7. Redirects 301 desde rutas viejas durante 90 días post-cutover.
8. Snapshot Docker del monolito antes de cualquier cutover; tags inmutables.
9. Comparación de datos críticos (saldos, totales nómina) entre monolito y SPA antes de pasar weight 100 %.
10. Feature flag `frontend.<modulo>_v2` en `whoami` permite override por tenant.
11. Time to rollback < 5 minutos.
12. Postmortem obligatorio por sub-fase en `docs/postmortems/f-frontend-N.md`.
13. Monolito frontend no se elimina del repo en F-Frontend.6; se mantiene como red de seguridad.
14. Tolerancia de delta en saldos y totales nómina pre/post cutover: **0 centavos**.

**Diferidas:**

- `suite-shell` v1 con menú de módulos contratados: decisión §9; planificada para F-Frontend.6.
- Header-based canary como reemplazo de weight progresivo (validar si Traefik weighted introduce inconsistencias de sesión): post-v0.
- Comparación automatizada continua entre monolito y SPA (no sólo durante cutover): post-v0.
- Sunset del repo monolito frontend cuando todos los módulos residuales también se extraigan: fase posterior fuera del alcance.

---

## 8. Integración con backend F8

### 8.1. Autenticación: JWT humano por cookie HttpOnly

F8 declara que `iam-service` emite JWT RS256 humano con TTL 15 min y refresh token con TTL 7 días, ambos en cookies HttpOnly, `Secure`, `SameSite=Lax` o `Strict`. F-Frontend hereda esa decisión sin negociación.

**Reglas para todo frontend:**

- **El frontend nunca lee, escribe, almacena ni inspecciona el token.** No hay `localStorage`, ni `sessionStorage`, ni `document.cookie` con tokens. El navegador transporta la cookie automáticamente.
- **Axios con `withCredentials: true` obligatorio.** Sin él, la cookie no viaja.
- **Login y logout son redirecciones.** El frontend no implementa formulario de login propio: redirige a `https://iam.<tenant>.gesprecon.local/login?return_to=<url>`. iam-service procesa el login y vuelve al `return_to`.
- **No hay endpoint `/me` reimplementado** por cada frontend; existe `GET /v1/auth/whoami` en iam-service que devuelve usuario, tenant activo, roles y permisos. Cada frontend lo consume al boot.
- **Política de expiración**: si una respuesta HTTP devuelve 401, el frontend dispara un **silent refresh** llamando a `POST /v1/auth/refresh` (iam-service); si éste devuelve 401, redirige a login. Sin caché de errores 401 (TanStack `retry: 0` para mutaciones).

```ts
// shared/api/axios.ts (estructura, no implementación)
import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  withCredentials: true,        // OBLIGATORIO
  timeout: 30_000,
})

api.interceptors.request.use(addTenantHeader)
api.interceptors.request.use(addCorrelationId)
api.interceptors.request.use(addTraceContext)
api.interceptors.response.use(undefined, handle401WithRefresh)
api.interceptors.response.use(undefined, mapToProblemDetails)
```

### 8.2. Refresh tokens

- El frontend **no maneja el refresh token directamente**. Llama a `POST /v1/auth/refresh` (sin body) y iam-service rota la cookie de access. El refresh token también se rota (rotación con blacklist del anterior).
- **Cola de espera para refresh concurrente**: si N requests aterrizan en 401 simultáneamente, el interceptor canaliza un único refresh y replay las N originales al terminar. Patrón clásico de Axios; el código vive en `shared/api/refresh-queue.ts`.
- **Failure final**: tres 401 consecutivos sobre `/refresh` ⇒ logout local (limpiar TanStack Query cache, Zustand stores), redirección a login.

### 8.3. Service tokens NO permitidos en el frontend

F8 define service tokens OAuth 2.0 Client Credentials para comunicación entre servicios. **El frontend nunca los recibe ni los usa.** Razones:

1. El service token identifica al servicio llamante, no al humano. Inyectarlo en JS expone la identidad de un servicio en el navegador, donde puede ser extraído.
2. El frontend opera con la identidad del usuario humano. Cualquier acción que requiera privilegios de servicio se realiza en backend.
3. Bypassing tenant: el service token **no** lleva `tenant_id` en el claim; usarlo desde el frontend abriría camino a IDOR cross-tenant.

**Regla F-Frontend:** si un endpoint requiere service token, ese endpoint no se expone al frontend. Se proxy en un endpoint humano del servicio dueño, autenticado con la cookie HttpOnly.

### 8.4. Multi-tenant: `tenant_id` obligatorio

El backend F8 espera que cada request lleve la identidad del tenant. F-Frontend usa **dos estrategias complementarias**:

- **Tenant por subdominio**: `nomina.acmecorp.gesprecon.local` indica `tenant = acmecorp`. El frontend lee `window.location.hostname`, lo mapea a un UUID via `/v1/tenants/resolve?slug=acmecorp` (iam-service), y persiste en `useTenantStore`.
- **Tenant por selector** (usuarios multi-tenant: contadores externos, superadmin): un selector en la UI permite cambiar el tenant activo; el cambio actualiza la store y dispara `queryClient.clear()` para evitar mezclar cachés.

Reglas obligatorias:

- **Cada request lleva `X-Tenant-ID`** con el UUID del tenant activo, inyectado por el interceptor.
- El servidor valida y, ante mismatch entre cookie de sesión y `X-Tenant-ID`, devuelve 403.
- **Cambio de tenant ⇒ `queryClient.clear()`**: nunca mezclar cachés entre tenants.
- **El UUID se obtiene por API, nunca se hardcodea** ni se guarda en `.env` del frontend.

### 8.5. Headers automáticos

| Header | Origen | Quién lo inyecta | Visible en navegador |
|--------|--------|------------------|----------------------|
| `X-Tenant-ID` | Tenant activo (store) | Interceptor Axios | Sí (request headers DevTools). Es un identificador opaco; no contiene PII. |
| `X-Correlation-ID` | UUID v4 generado por request del usuario; persistido en `sessionStorage` para reintentos | Interceptor Axios | Sí. Sirve para enlazar logs frontend ↔ backend. |
| `traceparent` (W3C) | Generado al iniciar una "operación de UI" (click, navegación) | Interceptor Axios | Sí. Permite a Tempo (§11) correlacionar la traza completa. |
| `Accept-Language` | Configuración del usuario | Navegador | Sí. F-Frontend usa `es-CO` por defecto. |

Los interceptores residen en `shared/api/interceptors/`. Cada uno es un archivo: `tenant.ts`, `correlation.ts`, `trace.ts`, `error-mapping.ts`, `refresh-queue.ts`.

### 8.6. Consumo de `/api/v1/<servicio>/...`

Cada frontend declara una **base URL única**, configurada por variable de entorno:

```env
# .env.production
VITE_API_URL=https://api.gesprecon.local
```

Y todas las llamadas se construyen relativas a la sub-app del backend:

```ts
// modules/clientes/services/clientesApi.ts
import { api } from '@/shared/api/axios'
import { Cliente, PaginatedResponse, ListarClientesParams } from '../types'

export const clientesApi = {
  listar: async (params: ListarClientesParams) => {
    const { data } = await api.get<PaginatedResponse<Cliente>>(
      '/v1/comercial/clientes',
      { params },
    )
    return data
  },
  detalle: async (id: string) => {
    const { data } = await api.get<Cliente>(`/v1/comercial/clientes/${id}`)
    return data
  },
}
```

Convenciones:

- Endpoints REST con prefijo `/v1/<servicio>/...` (alineado con Anexo B de F8).
- **Tipos generados desde OpenAPI**: cada frontend ejecuta `pnpm run codegen` para regenerar `shared/api/generated.ts` desde el OpenAPI publicado del servicio. Pipeline CI verifica drift.
- **Cancelación**: si el componente que disparó la query se desmonta, TanStack Query aborta la request vía `AbortSignal`. Servicios devuelven 499 / no responden; el frontend ignora silenciosamente.
- **Paginación**: `?page=N&page_size=M`. Resultado: `{ count, next, previous, results }`.
- **Filtros**: query string plana; arrays se serializan separados por coma (`tipos=CC,NIT`).

### 8.7. Ejemplo aplicado a Comercial

Hoy Comercial llama a su propio backend en `manus.space` con su propio mecanismo de auth. Tras converger a F-Frontend (§15):

| Plano | Antes | Después |
|-------|-------|---------|
| Auth | Custom Manus | Cookie HttpOnly de iam-service |
| Base URL | Endpoint Manus | `https://api.<tenant>.gesprecon.local/v1/comercial` |
| Tenant | Implícito | `X-Tenant-ID` obligatorio |
| Correlation | No | `X-Correlation-ID` por request |
| Trace | No | `traceparent` propagado a Tempo |
| Refresh | n/a | Silent refresh con cola |
| Tipos | Definidos manualmente | Generados desde OpenAPI del comercial-service |

### 8.8. Decisiones cerradas y diferidas

**Cerradas:**

1. JWT humano siempre por cookie HttpOnly; el frontend nunca lo toca.
2. Service tokens prohibidos en frontend.
3. `X-Tenant-ID` obligatorio en cada request; cambio de tenant limpia cache.
4. `X-Correlation-ID` + `traceparent` obligatorios.
5. Tipos generados desde OpenAPI; drift detectado en CI.

**Diferidas:**

- Estrategia de WebSocket / SSE cuando el servicio necesite empujar al frontend (no en alcance F-Frontend v0).
- Política exacta para refrescos en background tras prolongada inactividad (hoy: silent refresh on 401 sólo).

---

## 9. Seguridad frontend

### 9.1. Anti-XSS y sanitización

- **No `dangerouslySetInnerHTML`** salvo casos auditados y enmarcados en `shared/components/SafeHtml.tsx`, que sanitiza con `DOMPurify` (perfil estricto: sin `<script>`, sin `on*` handlers, sin `javascript:`).
- **No interpolación de strings en URLs sin encodeURIComponent**. Helper `buildUrl(path, params)` en `@gesprecon/ds`.
- **Markdown del usuario** se renderiza con `react-markdown` + plugin que filtra HTML inline.
- **Atributos `target="_blank"`** siempre con `rel="noopener noreferrer"`.

### 9.2. Content Security Policy estricta

Servida por nginx en el header `Content-Security-Policy`. Política base:

```
default-src 'self';
script-src 'self';
style-src 'self' 'unsafe-inline';      /* Tailwind requiere inline styles en algunas builds */
img-src 'self' data: https://*.gesprecon.local;
font-src 'self' data:;
connect-src 'self' https://api.<tenant>.gesprecon.local https://iam.<tenant>.gesprecon.local;
frame-ancestors 'none';
form-action 'self';
base-uri 'self';
object-src 'none';
upgrade-insecure-requests;
report-uri /csp-report;
```

- **`script-src 'self'` sin `unsafe-inline` ni `unsafe-eval`**. Vite produce bundles compatibles.
- **`connect-src` enumera explícitamente API e IAM**; cualquier nuevo dominio requiere actualizar CSP y desplegar.
- **`frame-ancestors 'none'`** previene clickjacking.
- **`report-uri`** apunta a un endpoint en el servicio observabilidad (§11) que registra violaciones.

### 9.3. Protección anti-IDOR desde la UI

F8 cierra el IDOR en el backend filtrando por tenant. El frontend complementa con dos reglas:

1. **No ocultar acciones sólo por CSS**; si un usuario no puede ejecutar una acción, el botón **no se renderiza**. Verificación basada en permisos venidos de `whoami`.
2. **No confiar en IDs en la URL como autorización**. El frontend hace la request; si el backend devuelve 404 (anti-IDOR §12 de F8), el frontend muestra "Recurso no encontrado", **no** "No tiene permiso" — esto último filtra existencia y se considera fuga.

### 9.4. Rate limiting desde Traefik

Cada frontend está cubierto por las mismas reglas Traefik que sus APIs (§13). Lineamientos:

- Rate limit por IP y por tenant en Traefik middleware: `100 req/s` baseline; `10 req/s` para `/api/v1/auth/*`.
- El frontend respeta el header `Retry-After` cuando recibe 429.
- UI muestra mensaje genérico: "Hemos recibido demasiadas solicitudes. Reintente en unos segundos." sin exponer detalles del límite.

### 9.5. Manejo seguro de errores

| Tipo de error | Tratamiento en UI |
|---------------|-------------------|
| 400 validación (RFC 7807) | Mostrar mensajes por campo via React Hook Form `setError`. |
| 401 | Silent refresh (§8.2); si falla, redirección a login. |
| 403 | Toast genérico "No tiene permisos para esta acción". No detallar qué falta. |
| 404 | Página "Recurso no encontrado" o toast; no diferenciar de IDOR. |
| 409 | Toast con `detail` del Problem Details ("El estado actual no permite esta acción"). |
| 422 reglas de negocio | Toast con `detail`. Caso típico: vigencia cerrada, saldo insuficiente. |
| 429 | Toast con `Retry-After`. |
| 5xx | Toast genérico "Error interno; intente nuevamente"; reportar a observabilidad. |
| Network error | Toast "Sin conexión con el servidor"; reintentar manualmente. |

Reglas:

- **Nunca mostrar `error.stack` ni `error.message` crudo** al usuario.
- **Nunca loguear el cuerpo de un response sensible** (PII, tokens).
- **`error.response.data` se enmascara antes de loguear**: tokens y campos `*_secret` se sustituyen por `***`.

### 9.6. No exponer secretos en JS

- **Ningún secreto en `.env`** del frontend. `.env.production` sólo contiene URLs públicas (`VITE_API_URL`, `VITE_APP_NAME`).
- Las URLs declaradas en `.env` **no son secretas**; deben asumirse visibles en el bundle (`grep "VITE_"` revela).
- **No incluir Google Maps API keys, Sentry DSN, Stripe public key** sin restringir su uso por dominio en el proveedor; si el proveedor lo permite, restringir por origen.
- **Ningún token, ningún password, ninguna API key** privada vive en el frontend. Si un servicio externo lo requiere, lo proxy el backend.

### 9.7. Endurecimiento adicional

- **`Subresource Integrity (SRI)`** en scripts externos (si hubiera; preferible self-host).
- **`Referrer-Policy: same-origin`** en respuestas nginx.
- **`X-Content-Type-Options: nosniff`**, **`X-Frame-Options: DENY`**, **`Permissions-Policy`** restrictiva (camera, geolocation, microphone deshabilitados salvo módulos que lo justifiquen).
- Cookies cross-domain: si la suite usa subdominios (`*.gesprecon.local`), las cookies de iam se emiten con `Domain=.gesprecon.local`, `SameSite=Lax`. No usar `SameSite=None` salvo necesidad explícita.

### 9.8. Decisiones cerradas y diferidas

**Cerradas:**

1. CSP estricta declarada (§9.2).
2. Prohibido `dangerouslySetInnerHTML` sin sanitización.
3. Service tokens prohibidos.
4. Mensajes de error genéricos al usuario; detalles a observabilidad.
5. Secretos prohibidos en `.env` del frontend.

**Diferidas:**

- Política de cookies para frontends servidos fuera del dominio principal (caso Comercial actual en `manus.space`): cuando converja a `*.gesprecon.local`, este punto se resuelve por sí mismo.

---

## 10. UX para operaciones críticas

### 10.1. Principios transversales

| Principio | Implementación |
|-----------|----------------|
| **Reversibilidad visible** | Toda acción destructiva (anular, eliminar) abre confirmación con `Dialog` de shadcn. Texto explícito: "Esto anulará el CDP-2026-0123. ¿Continuar?". |
| **Estados de carga reales** | Cada query muestra skeleton mientras `isPending`; nunca spinner global sobre toda la página salvo navegación inicial. |
| **Optimistic updates restringidas** | Sólo en mutaciones idempotentes y de bajo impacto (marcar leído, toggle). Operaciones financieras **nunca** son optimistas; siempre confirman con el servidor. |
| **Errores accionables** | Cada toast de error incluye una acción cuando es posible: "Reintentar", "Ver detalles", "Contactar soporte". |
| **Sin pérdida de trabajo** | Formularios largos con `react-hook-form` + autosave a `sessionStorage` cada 5 s; al recargar, ofrecer recuperar borrador. |
| **Confirmación explícita en acciones de dominio** | Aprobar nómina, expedir RP, anular comprobante: el usuario teclea una palabra clave (`"APROBAR"`) o confirma con doble click temporizado. |
| **Trazabilidad visible** | Toda página de detalle muestra "Última modificación por <usuario> el <fecha>". |

### 10.2. UX para Nómina

**Flujos críticos y patrones:**

| Operación | Patrón UX obligatorio |
|-----------|------------------------|
| **Cálculo de periodo** | Botón "Calcular" abre confirmación; muestra progreso (server-sent events o polling cada 2 s); al terminar despliega resumen (totales devengado/deducido/neto, empleados incluidos/excluidos). |
| **Revisión** | Pantalla en columnas: izquierda lista de novedades del periodo; derecha previsualización por empleado con detalle de conceptos. Filtros por concepto, por rango de salario. |
| **Aprobación** | Dialog con doble confirmación (checkbox "Confirmo que reviso totales" + botón "APROBAR PERIODO"). Tras aprobar, banner persistente: "Periodo aprobado el <fecha>. Operaciones presupuestales y contables se ejecutan en segundo plano". |
| **Pago** | Wizard de 3 pasos: revisión final, selección de cuenta bancaria, confirmación. |
| **Cierre del periodo** | Botón sólo visible si estado = PAGADO + verificación de cuadres. Bloqueado durante vigencia abierta. |
| **Reintentos DIAN** | Listado de envíos con estado (Generada, Enviada, Rechazada). Botón "Reintentar envío" en envíos rechazados o con error de transporte. Polling cada 5 s mientras estado = "Enviando". Muestra historial de intentos. |
| **Retroactivos** | Wizard que pregunta motivo (catálogo), periodo origen, periodos afectados; muestra diferencial calculado antes de confirmar. |

**Patrones anti-error:**

- Aprobación de nómina exige que **todos los empleados marcados como "novedad pendiente"** estén resueltos.
- Pago bloqueado si la vigencia fiscal está `CERRADA`.
- Reintento DIAN limitado a 3 por hora por periodo (rate limit en frontend + backend).

### 10.3. UX para Presupuesto

| Operación | Patrón UX |
|-----------|-----------|
| **Expedir CDP** | Formulario con selector de rubros (combobox con búsqueda); muestra saldo disponible en vivo (TanStack Query con `staleTime` corto, 30 s). Bloquea submit si valor > disponible. |
| **Vincular RP a CDPs** | Tabla multi-selección de CDPs disponibles del beneficiario. Muestra saldo de cada CDP en columna; suma seleccionada en footer. |
| **Anular** | Confirmación con motivo obligatorio (textarea, mínimo 20 caracteres). Banner amarillo "Esta acción libera $X al disponible." |
| **Modificación presupuestal** | Formulario con dos tablas: rubros que aumentan (verde) / rubros que disminuyen (rojo); validación en vivo de que totales cuadran. |
| **Saldos** | Dashboard con cards por rubro: presupuesto actual, ejecutado, cdps_certificados, disponible. Refresca cada 30 s. Indicador rojo si disponible < 5 % del presupuesto. |
| **Cierre de vigencia** | Acción de superadmin; doble confirmación + alerta sobre irreversibilidad. Lista de documentos pendientes que bloquean el cierre. |

### 10.4. UX para Contabilidad

| Operación | Patrón UX |
|-----------|-----------|
| **Crear comprobante manual** | Formulario con tabla de detalle dinámica: cuenta (combobox con búsqueda jerárquica del plan), débito/crédito, valor. Validación en vivo: suma débitos = suma créditos. Bloquea submit si descuadra. |
| **Conciliación** | Vista de doble panel: extracto bancario / movimientos del libro. Marcar coincidencias con drag-and-drop o checkbox. Banner inferior con totales conciliados / pendientes. |
| **Libros mayor** | Filtros por cuenta, rango de fechas, vigencia. Tabla con totales móviles. Exportable a Excel y PDF (vía endpoint backend, no en frontend). |
| **Cierre mensual / anual** | Wizard con validaciones previas: descuadres = 0, comprobantes sin aprobar = 0, vigencia abierta. Sólo superadmin. Confirmación con palabra clave. |
| **Asientos automáticos** | Lista filtrable por evento origen (`nomina.pagada.v1`, `presupuesto.rp.expedido.v1`). Detalle muestra `correlation_id` para trazabilidad. |

### 10.5. UX para Comercial (referencia del módulo actual)

Comercial despliega hoy un flujo de clientes en `https://comercialapp-zkuwzctp.manus.space/clientes`. F-Frontend hereda y formaliza los siguientes patrones desde esa implementación:

| Operación | Patrón UX (estándar F-Frontend) |
|-----------|--------------------------------|
| **Listado de clientes** | DataTable shadcn con paginación servidor, filtros por tipo de identificación, búsqueda por nombre o NIT. Cada fila tiene acción "Ver", "Editar", "Anular". |
| **Crear cliente** | Form RHF + Zod; validación de NIT colombiano con dígito de verificación; selector de tipo de identificación. |
| **Facturación** | Wizard de 4 pasos: cliente, ítems, impuestos, confirmación. Cálculos en vivo con `Decimal.js` (no `number`). |
| **Recaudos** | Tabla de facturas pendientes; checkbox de selección múltiple; botón "Aplicar pago" abre dialog con monto, cuenta bancaria, fecha. |
| **Anulación de factura** | Doble confirmación + motivo obligatorio. Bloqueado si la factura está en periodo cerrado. |

### 10.6. Estados de carga, errores y reintentos visibles

| Estado TanStack Query | UI obligatoria |
|------------------------|----------------|
| `isPending` (primera carga) | Skeleton del bloque (tabla, card, formulario). |
| `isPending` con `placeholderData` | UI anterior con indicador sutil (barra superior progresiva). |
| `isFetching` (refetch en background) | Indicador discreto en la cabecera (dot pulsante). |
| `isError` | Componente de error con botón "Reintentar" (`refetch()`); persistir el mensaje hasta acción del usuario. |
| `isError` 4xx no recuperable | Mensaje + sugerencia (volver, contactar). Sin botón de reintento. |
| Mutación `isPending` | Botón de submit con spinner + texto "Procesando..."; resto del formulario deshabilitado. |
| Mutación `isError` | Mensaje en el toast + persistencia del estado del formulario (sin perder lo escrito). |

### 10.7. Accesibilidad

- WCAG AA mínimo.
- Componentes shadcn vienen con Radix, lo que cubre keyboard navigation y ARIA roles. Mantener los componentes intactos en ese respecto.
- Contraste mínimo 4.5:1 para texto, 3:1 para UI.
- Foco visible siempre (no eliminar `outline` por CSS).
- Tablas grandes con `aria-rowcount`, `aria-rowindex`.

### 10.8. Internacionalización

- Idioma único en v1: **español Colombia (`es-CO`)**.
- Formateo de fechas con `Intl.DateTimeFormat('es-CO', ...)`.
- Formateo de moneda con `Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP' })`.
- Mensajes de validación Zod en español; helper en `@gesprecon/ds`.

### 10.9. Decisiones cerradas y diferidas

**Cerradas:**

1. Patrones UX obligatorios por módulo declarados en §10.2–§10.5.
2. Doble confirmación en operaciones financieras destructivas o de aprobación.
3. Saldos y disponibles se muestran en vivo con `staleTime` corto.
4. No optimistic updates en operaciones financieras.
5. WCAG AA mínimo.
6. Idioma único `es-CO` en v1.

**Diferidas:**

- Internacionalización a otros idiomas si llega un cliente fuera de Colombia.
- Modo oscuro: disponible como token en `@gesprecon/ds` pero no obligatorio por módulo en v1.

---

## 11. Observabilidad del frontend

### 11.1. Logs estructurados en consola

- **Único entrypoint**: `shared/lib/logger.ts` (o `@gesprecon/ds`), con niveles `debug`, `info`, `warn`, `error`.
- En producción: `debug` e `info` se silencian; `warn` y `error` se imprimen y se reportan al backend.
- Estructura del log: `{ ts, level, msg, correlation_id, trace_id, route, module, user_id?, tenant_id, extra }`.
- `console.log` directo **prohibido**; el linter falla.
- PII enmascarada: emails, cédulas, cuentas se reemplazan por hash o por últimos 4.

### 11.2. Correlation ID

- Cada **operación de usuario** (click en botón, navegación) genera un `correlation_id` UUID v4 si no existe en `sessionStorage`.
- El ID se persiste en `sessionStorage` y se envía como `X-Correlation-ID` en cada request.
- Se loguea en cada warn/error del frontend.
- Visible en el footer de la aplicación (texto pequeño, copiable) para que el usuario pueda compartirlo con soporte.

### 11.3. Métricas de experiencia (Web Vitals)

Cada frontend reporta los Core Web Vitals al endpoint observabilidad del backend:

| Métrica | Umbral verde | Acción si rojo sostenido |
|---------|--------------|---------------------------|
| **LCP** (Largest Contentful Paint) | < 2.5 s | Investigar bundle size, lazy loading, imágenes. |
| **INP** (Interaction to Next Paint) | < 200 ms | Buscar handlers bloqueantes; mover trabajo a `useTransition`. |
| **CLS** (Cumulative Layout Shift) | < 0.1 | Reservar dimensiones de imágenes, evitar fonts swap. |
| **TTFB** (Time to First Byte) | < 800 ms | Caché Traefik, CDN, problema de backend. |

Implementación canónica:

```ts
// app/observability/webvitals.ts
import { onLCP, onINP, onCLS, onTTFB } from 'web-vitals'

function report(metric: Metric) {
  navigator.sendBeacon(
    `${import.meta.env.VITE_API_URL}/v1/observability/web-vitals`,
    JSON.stringify({
      name: metric.name,
      value: metric.value,
      id: metric.id,
      correlation_id: getCorrelationId(),
      route: window.location.pathname,
    }),
  )
}

onLCP(report); onINP(report); onCLS(report); onTTFB(report)
```

### 11.4. Integración con Tempo (trazas)

- Cada operación de UI genera un `trace_id` (16 bytes hex) + `span_id` (8 bytes hex) y los propaga vía header `traceparent: 00-<trace_id>-<span_id>-01`.
- Si el backend devuelve `traceresponse` o si la traza viaja por el bus, Tempo enlaza la sesión del usuario con la cadena completa hasta DIAN o contabilidad.
- **Sampling**: en producción head-based 10 % (igual que backend F8 §11). El frontend decide en el momento del trace si lo reporta; si no, no se envía.
- No se reportan spans de UI individuales en v1 (sería overkill); sólo el trace inicial que viaja con cada request.

### 11.5. Reporte de errores no capturados

- `window.addEventListener('error', ...)` + `window.addEventListener('unhandledrejection', ...)` envían el error al endpoint observabilidad con stack, correlation, route.
- React `ErrorBoundary` raíz en `app/App.tsx` captura errores de render; muestra fallback "Algo salió mal" + botón "Recargar"; reporta a observabilidad.
- **Filtro local**: errores de extensiones de navegador (`extension://`) se descartan antes de reportar.

### 11.6. Alertas de UX

Bajo `/v1/observability/web-vitals` el backend agrega métricas y dispara alertas si:

- LCP p75 > 4 s durante 30 min para un frontend → P2.
- Tasa de errores no capturados > 1 % de sesiones en 1 h → P2.
- CSP violations > 10 / min → P1 (posible XSS).

### 11.7. Privacidad de la telemetría

- Ninguna telemetría incluye texto de inputs del usuario.
- URLs reportadas se normalizan: `/clientes/<uuid>` → `/clientes/:id`; nunca tokens en query string.
- Opt-out por tenant (Habeas Data Ley 1581/2012): un flag en `whoami` indica `telemetry_enabled = false` y desactiva todo reporte de Web Vitals y errores. Logs locales en consola siguen activos.

### 11.8. Decisiones cerradas y diferidas

**Cerradas:**

1. Logger único; `console.log` prohibido.
2. `X-Correlation-ID` por operación, persistido en `sessionStorage`.
3. Web Vitals reportados al backend; alertas declaradas.
4. `traceparent` propagado a Tempo.
5. ErrorBoundary raíz + listeners globales.
6. Opt-out de telemetría por tenant.

**Diferidas:**

- Session replay (Sentry Replay, OpenReplay): fuera de F-Frontend v0 por costo y por implicaciones de privacidad.
- Reporte de spans intermedios (renderizado de componentes): no en v0.

---

## 12. CI/CD del frontend

### 12.1. Pipeline canónico

GitHub Actions, una sola workflow por repo (`.github/workflows/ci.yml`), con jobs en paralelo y dependencias declaradas.

```
┌──────────────────────── ci.yml ───────────────────────┐
│                                                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐│
│  │  lint    │  │ typecheck│  │ test     │  │codegen ││
│  │  pnpm    │  │ tsc      │  │ vitest   │  │ openapi││
│  │  lint    │  │ --noEmit │  │ --run    │  │ drift  ││
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └───┬────┘│
│       └─────────────┴─────────────┴────────────┘     │
│                          │                            │
│                          ▼                            │
│                    ┌──────────┐                       │
│                    │  build   │                       │
│                    │  vite    │                       │
│                    │  build   │                       │
│                    └────┬─────┘                       │
│                         │                             │
│                         ▼                             │
│                    ┌──────────┐                       │
│                    │  e2e     │                       │
│                    │playwright│                       │
│                    └────┬─────┘                       │
│                         │                             │
│                         ▼                             │
│                    ┌──────────┐                       │
│                    │ docker   │                       │
│                    │ build +  │                       │
│                    │  push    │                       │
│                    └────┬─────┘                       │
│                         │                             │
│                         ▼                             │
│                ┌────────────────┐                     │
│                │ deploy staging │                     │
│                │   (auto)       │                     │
│                └────────┬───────┘                     │
│                         │                             │
│                         ▼                             │
│                ┌────────────────┐                     │
│                │  smoke staging │                     │
│                └────────┬───────┘                     │
│                         │                             │
│                         ▼                             │
│                ┌────────────────┐                     │
│                │ deploy prod    │                     │
│                │ (manual)       │                     │
│                └────────────────┘                     │
└────────────────────────────────────────────────────────┘
```

Triggers: `push` a `main` y a ramas `feature/*`; `pull_request` para gating; tags `v*.*.*` para publicación.

### 12.2. Build (Vite + React)

- **Comando**: `pnpm run build`.
- Output: `dist/` con `index.html`, `assets/*.js`, `assets/*.css`, fingerprints SHA por archivo.
- Variables de entorno: prefijadas `VITE_*`, inyectadas en build time. Cualquier otra variable en `.env` se ignora.
- **Source maps**: habilitadas para producción y subidas al endpoint de observabilidad como artefacto del release (no servidas públicamente).
- **Bundle analysis**: `pnpm run build --report` produce un reporte `stats.html`; el CI lo sube como artefacto.

### 12.3. Versionado SemVer

- **MAJOR**: cambio breaking visible al usuario (rediseño UX, eliminación de pantallas, cambio incompatible de URL).
- **MINOR**: features nuevas backward-compatible.
- **PATCH**: bugfixes, dependencias menores.
- Tag git canónico: `vMAJOR.MINOR.PATCH` (ej. `v1.4.2`).
- Cada release se acompaña de:
  - Entry en `CHANGELOG.md` siguiendo [Keep a Changelog](https://keepachangelog.com/).
  - Tag git anotado.
  - GitHub Release con assets (bundle estático tar.gz + source maps).

### 12.4. Cache busting

- Vite emite archivos con hash en el nombre (`index-abc123.js`). Cache busting automático.
- `index.html` se sirve siempre **sin caché** (`Cache-Control: no-store`).
- `assets/*` se sirven con caché agresiva (`Cache-Control: public, max-age=31536000, immutable`).
- nginx aplica reglas; no se delega al frontend.

### 12.5. Publicación

Dos modalidades soportadas, decididas por repo:

| Modalidad | Cuándo | Pipeline |
|-----------|--------|----------|
| **Docker image (recomendada)** | Despliegue detrás de Traefik en el VPS Gesprecon. | Build → `Dockerfile` multi-stage (Node Alpine para build + nginx Alpine para servir) → push a GHCR (`ghcr.io/gesprecon/<servicio>-ui:<semver>` + `:sha-<gitsha7>`). |
| **Bucket estático** | Despliegue alternativo en S3 / GCS con CloudFront / Cloud CDN. | Build → `aws s3 sync dist/ s3://<bucket>/<release>/` con headers de caché correctos → invalidación de CDN. |

**Tags Docker** obligatorios para reversibilidad (alineado con F8 §10):

- `:vM.m.p` (semver, mutable por minor/patch fix-forward)
- `:sha-<gitsha7>` (inmutable; usado para rollback)
- `:latest` (solo apunta al último build verde de `main`; no se usa en producción)

### 12.6. Smoke tests

- Tras deploy a staging, Playwright corre suite mínima (≤ 5 escenarios) sobre URL real:
  1. La home carga (HTTP 200 + LCP < 4 s).
  2. Login redirige a iam-service y vuelve.
  3. Listado principal del módulo se renderiza con datos.
  4. CRUD básico (crear / leer / borrar) en tenant sandbox.
  5. Logout limpia sesión.
- Falla cualquiera → bloquea deploy a producción.

### 12.7. Drift OpenAPI

Job `codegen` regenera tipos desde el OpenAPI publicado del servicio:

```bash
pnpm openapi-typescript $OPENAPI_URL -o src/shared/api/generated.ts
git diff --exit-code src/shared/api/generated.ts
```

Si el diff no es vacío, el job falla con mensaje explícito. El equipo debe correr `pnpm run codegen && git commit` para alinear.

### 12.8. Pipeline aplicado a Comercial

Comercial hoy está desplegado en `manus.space` sin pipeline F-Frontend. Tras §15:

| Etapa | Hoy | Después |
|-------|-----|---------|
| Lint | n/d | `pnpm lint` |
| Typecheck | n/d | `tsc --noEmit` |
| Tests | n/d | `vitest --run` + cobertura mínima 60 % |
| Build | Manus | `vite build` en GitHub Actions |
| Publish | Manus | GHCR `ghcr.io/gesprecon/comercial-ui:<semver>` |
| Smoke | n/d | Playwright 5 escenarios |
| Deploy | Manus | Compose + Traefik en VPS Gesprecon |
| Versionado | n/d | SemVer + CHANGELOG |

### 12.9. Decisiones cerradas y diferidas

**Cerradas:**

1. GitHub Actions como CI.
2. SemVer por frontend, tags `vM.m.p` + `sha-<gitsha7>`.
3. Docker image con nginx para hosting tras Traefik.
4. GHCR como registry por defecto.
5. Smoke Playwright obligatorio en staging.
6. Drift OpenAPI bloquea CI.

**Diferidas:**

- Visual regression testing (Chromatic, Percy) — evaluable post-v0.
- CDN externo (CloudFront, Cloud CDN) — sólo si el VPS Gesprecon no basta.

---

## 13. Despliegue

### 13.1. Modelo de hosting

Cada frontend se sirve como **contenedor nginx Alpine** detrás de Traefik en el VPS Gesprecon. El mismo Traefik que sirve las APIs del backend F8 sirve los frontends. Esto unifica gestión de TLS, rate limit, CSP y logging.

```
Internet ─▶ Traefik (TLS 1.3, HSTS, rate-limit, CSP) ─┬─▶ comercial-ui (nginx)
                                                       ├─▶ nomina-ui (nginx)
                                                       ├─▶ presupuesto-ui (nginx)
                                                       ├─▶ contabilidad-ui (nginx)
                                                       ├─▶ dian-ui (nginx)
                                                       ├─▶ <APIs F8>
                                                       └─▶ iam-service
```

### 13.2. Dockerfile canónico

Multi-stage. Stage 1 build con Node 22 Alpine; stage 2 nginx Alpine sirviendo el `dist/`.

```dockerfile
# Stage 1 — build
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY . .
ARG VITE_API_URL
ARG VITE_APP_NAME
ENV VITE_API_URL=$VITE_API_URL
ENV VITE_APP_NAME=$VITE_APP_NAME
RUN pnpm run build

# Stage 2 — serve
FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD wget -qO- http://localhost/healthz || exit 1
```

### 13.3. `nginx.conf` mínima

```nginx
server {
  listen 80;
  server_name _;
  root /usr/share/nginx/html;
  index index.html;

  # CSP, security headers
  add_header Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self' https://api.gesprecon.local https://iam.gesprecon.local; frame-ancestors 'none'; base-uri 'self'; object-src 'none'; upgrade-insecure-requests" always;
  add_header X-Content-Type-Options "nosniff" always;
  add_header X-Frame-Options "DENY" always;
  add_header Referrer-Policy "same-origin" always;
  add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;

  # SPA routing
  location / {
    try_files $uri $uri/ /index.html;
  }

  # Asset cache
  location ~* \.(?:js|css|png|jpg|jpeg|gif|svg|woff2)$ {
    expires 1y;
    add_header Cache-Control "public, immutable";
  }

  # index.html sin cache
  location = /index.html {
    add_header Cache-Control "no-store";
  }

  # health
  location = /healthz {
    access_log off;
    return 200 "ok\n";
    default_type text/plain;
  }
}
```

### 13.4. Reglas Traefik (labels Docker)

Cada frontend define en su Compose:

```yaml
services:
  comercial-ui:
    image: ghcr.io/gesprecon/comercial-ui:1.4.2
    networks: [gesprecon-net]
    labels:
      - traefik.enable=true
      - traefik.http.routers.comercial-ui.rule=Host(`comercial.${TENANT}.gesprecon.local`)
      - traefik.http.routers.comercial-ui.entrypoints=websecure
      - traefik.http.routers.comercial-ui.tls=true
      - traefik.http.routers.comercial-ui.tls.certresolver=letsencrypt
      - traefik.http.routers.comercial-ui.middlewares=rate-limit@file,security-headers@file
      - traefik.http.services.comercial-ui.loadbalancer.server.port=80
      - traefik.http.services.comercial-ui.loadbalancer.healthcheck.path=/healthz
      - traefik.http.services.comercial-ui.loadbalancer.healthcheck.interval=30s
```

Middlewares Traefik (definidos en `traefik/dynamic.yml` central):

| Middleware | Propósito |
|------------|-----------|
| `rate-limit@file` | 100 req/s burst 200 por IP. |
| `security-headers@file` | HSTS 1 año + `includeSubDomains; preload`. |
| `compress@file` | gzip + brotli. |
| `tenant-resolver@file` | (opcional) extrae tenant del subdominio y lo añade como header. |

### 13.5. `gesprecon-net`

Red Docker compartida entre todos los servicios (APIs F8 + frontends). El frontend nginx no necesita comunicarse con otros contenedores en runtime (sirve estático), pero Traefik la requiere para enrutar.

```yaml
networks:
  gesprecon-net:
    external: true
```

### 13.6. Variables de entorno

Tres tipos, según etapa:

| Tipo | Cuándo se inyecta | Visibilidad |
|------|-------------------|-------------|
| **Build-time** (`VITE_*`) | Pasadas como `--build-arg` a Docker build. | Quedan en el bundle JS; visibles al usuario. **Nunca secretas.** |
| **Runtime de nginx** | Variables del contenedor. | No visibles al cliente; sólo afectan al servidor. |
| **Configuración por tenant** | Servidas por backend via `whoami` o `/v1/config/branding`. | Visibles al usuario tras login. |

**Regla**: cualquier valor que cambie por entorno (URL de API, nombre de la app, feature flags por entorno) se inyecta en build-time. Cualquier valor que cambie por tenant se obtiene en runtime desde el backend.

### 13.7. Multi-entorno (dev / staging / prod)

| Entorno | Hostnames | Tenant | Datos | Acceso |
|---------|-----------|--------|-------|--------|
| **dev** | `<servicio>.dev.gesprecon.local` (o `localhost:5173` con proxy) | sandbox-dev | sintéticos | desarrollo local |
| **staging** | `<servicio>.staging.gesprecon.local` | sandbox-staging | producción enmascarada | equipo + integraciones |
| **prod** | `<servicio>.<tenant>.gesprecon.local` | reales | reales | usuarios finales |

Cada entorno tiene su propio Traefik (o el mismo con dominios diferenciados), su propia red Docker, sus propias credenciales TLS.

### 13.8. Integración de Comercial en el ecosistema

Plan operativo (detalle en §15):

1. Migrar el repo a la convención `comercial-ui` con plantilla F-Frontend.
2. Reemplazar el deploy en `manus.space` por imagen Docker + Compose en VPS Gesprecon.
3. Apuntar el dominio `https://comercialapp-zkuwzctp.manus.space` (URL actual) a una redirección 301 hacia `https://comercial.<tenant>.gesprecon.local` durante 90 días para preservar enlaces antiguos.
4. Validar smoke + sustained check 30 min.
5. Apagar el deploy en `manus.space`.

### 13.9. Decisiones cerradas y diferidas

**Cerradas:**

1. nginx Alpine como servidor estático detrás de Traefik.
2. `gesprecon-net` Docker red única.
3. Subdominio por servicio y tenant: `<servicio>.<tenant>.gesprecon.local`.
4. CSP en respuestas de nginx.
5. Variables `VITE_*` build-time, nunca secretas.
6. Tres entornos: dev / staging / prod.

**Diferidas:**

- Si el VPS Gesprecon no escala, evaluar CDN para los frontends (CloudFront, Cloud CDN).
- Modelo de DNS para tenants self-hosted (cliente con dominio propio).

---

## 14. Multi-producto

### 14.1. Tres escenarios canónicos

| Escenario | Descripción | Configuración |
|-----------|-------------|---------------|
| **A. Módulo solo** | Cliente compra y opera un módulo (ej. sólo Comercial). | Despliegue del frontend correspondiente + su backend (+ iam-service). Sin shell. URL única `comercial.<tenant>.gesprecon.local`. |
| **B. Suite parcial** | Cliente opera 2–3 módulos. | Despliegue de cada frontend + sus backends + iam-service. Opcionalmente shell con menú. URL del shell `app.<tenant>.gesprecon.local`. |
| **C. Suite completa** | Cliente opera todos los módulos. | Igual que B pero todos. Shell obligatorio para coherencia de navegación. |

### 14.2. Cómo instalar sólo un módulo (ejemplo: `comercial-ui`)

Pasos operativos:

1. Aprovisionar tenant en iam-service: `POST /v1/tenants` (admin).
2. Aprovisionar instancia de `comercial-service` para el tenant.
3. Aprovisionar deploy de `comercial-ui` para el tenant (Compose o Kubernetes).
4. Configurar DNS: `comercial.<tenant>.gesprecon.local → IP del Traefik`.
5. Configurar Traefik labels en el contenedor.
6. Configurar `VITE_API_URL` apuntando a la API correspondiente.
7. Smoke + handover al cliente.

Tiempo objetivo de provisioning para un módulo solo: **< 2 h** una vez automatizado (terraform / ansible).

### 14.3. Cómo instalar la suite completa

Mismos pasos por cada módulo, más:

8. Aprovisionar `suite-shell` (si existe).
9. Configurar el shell con la lista de módulos visibles para el tenant: el shell consulta a iam-service `/v1/tenants/<id>/modules` que devuelve los módulos contratados.
10. Configurar DNS `app.<tenant>.gesprecon.local`.

### 14.4. El shell (opcional v0 / obligatorio v1)

El **suite-shell** es una SPA mínima cuyas responsabilidades son:

- Pantalla de aterrizaje con menú de módulos contratados.
- Navegación entre módulos: cada item es un link a `https://<servicio>.<tenant>.gesprecon.local`.
- Indicador de tenant activo + selector si el usuario es multi-tenant.
- Pie de página con número de versión de cada módulo + correlation ID actual.

El shell **no embebe** los frontends (no usa iframes, no usa module federation). Sólo enlaza. Cuando el usuario hace clic en "Nómina", el navegador navega a `nomina.<tenant>.gesprecon.local`; la cookie de iam viaja y la sesión se mantiene.

### 14.5. Branding por entidad

Cada tenant puede personalizar:

- **Logo** (URL servida por el backend en `/v1/config/branding`).
- **Color primario** (HEX), aplicado como CSS custom property (`--color-primary`).
- **Color secundario** opcional.
- **Tipografía** dentro de un set permitido (Inter, Roboto, Source Sans).
- **Nombre comercial** del producto si el cliente revende ("PowerNomina" en lugar de "Gesprecon Nómina").

Implementación:

- El frontend, al iniciar, consulta `GET /v1/config/branding` (autenticado, con tenant en header).
- Aplica las custom properties a `:root` y reemplaza `<title>` y `<meta>` antes del primer render.
- Si la respuesta falla, usa el branding por defecto del design system y reporta a observabilidad.

Restricciones:

- No se permite override de tokens de feedback (rojo de error, verde de éxito); estos son fijos para asegurar accesibilidad.
- El logo se cachea en `localStorage` con TTL 24 h para evitar flash en cada navegación.

### 14.6. Estrategia de empaquetado por módulo

| Artefacto | Empaquetado | Distribución |
|-----------|-------------|--------------|
| Frontend | Imagen Docker (`ghcr.io/gesprecon/<servicio>-ui`) | GHCR privado |
| Design system | Paquete npm (`@gesprecon/ds`) | GitHub Packages privado |
| Backend (servicio) | Imagen Docker (F8 §10) | GHCR privado |
| Definición de despliegue (Compose) | Git repo `gesprecon-infra` con plantillas Jinja por tenant | Git |
| Migraciones DB | Dentro de la imagen del servicio | Git + imagen |

Cada cliente recibe un **bundle de despliegue** generado a partir de las plantillas: un `docker-compose.yml` por tenant que referencia las imágenes con SemVer fijo. Upgrade de un módulo = bump del tag + redeploy.

### 14.7. Coherencia de versiones entre módulos

- **No se exige sincronía de versiones** entre módulos. Comercial v3.1 y Nómina v2.4 coexisten sin problemas, porque comparten sólo `@gesprecon/ds` y cookies de iam.
- La única dependencia transitiva fuerte es `@gesprecon/ds`. Bump mayor del DS exige bump del frontend que lo consuma.
- Tabla de compatibilidad publicada en `docs/COMPATIBILITY_MATRIX.md` (fuera de F-Frontend; vive en el repo `gesprecon-infra`).

### 14.8. Decisiones cerradas y diferidas

**Cerradas:**

1. Tres escenarios canónicos (A módulo, B suite parcial, C suite completa).
2. Shell por enlaces, no por embebido.
3. Branding por entidad con restricciones (colores feedback fijos).
4. Empaquetado por imagen Docker + npm package del DS.
5. Sin sincronía obligatoria entre versiones de módulos.

**Diferidas:**

- Cuándo construir el shell: hoy (v0) o cuando exista la tercera UI conforme.
- Política de white-label / OEM (vender Gesprecon sin marca) — fuera de F-Frontend v0.

---

## 15. Plan de integración del módulo Comercial

### 15.1. Ajustes para alinear con F8

| Frente | Estado actual | Objetivo F-Frontend | Acción |
|--------|---------------|---------------------|--------|
| Repo | Hosteado en Manus | `comercial-ui` en GitHub de Gesprecon | Migrar repo; conservar historia git. |
| Stack | Probable Vite + React (heredado) | React 19 + Vite 7 + TS 5 + shadcn + TanStack Query + Zod + RHF | Auditar stack actual; bumpear o reemplazar piezas faltantes. |
| Design system | Custom local | `@gesprecon/ds@^1.0.0` | Extraer tokens y componentes reutilizables al DS; refactor de imports. |
| Estado | Sin definir | TanStack Query + Zustand | Reemplazar fetches sueltos por hooks de query con factory de keys. |
| Routing | RR-DOM (probable) | RR-DOM 7 con lazy loading por módulo | Adoptar `React.lazy` y `Suspense`. |
| Validación | Manual o ad-hoc | RHF + Zod | Refactor de formularios. |

### 15.2. Estándares de seguridad

| Frente | Ajuste |
|--------|--------|
| Auth | Reemplazar la auth actual por cookie HttpOnly de iam-service. |
| CSP | Añadir `Content-Security-Policy` estricta en nginx productivo. |
| Headers | `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`. |
| Secrets | Auditar `.env`; mover cualquier valor sensible a backend. |
| Sanitization | Auditar usos de `dangerouslySetInnerHTML`; envolver en `SafeHtml`. |
| Errores | Sustituir `alert()`/`console.error` por toast + logger. |

### 15.3. Estándares de multi-tenant

| Frente | Ajuste |
|--------|--------|
| `X-Tenant-ID` | Interceptor Axios obligatorio. |
| Resolución del tenant | Por subdominio + selector si aplica. |
| Cambio de tenant | `queryClient.clear()` + reset de Zustand stores de UI. |
| Cross-tenant | Verificar: ningún endpoint del frontend hace requests sin `X-Tenant-ID`. |

### 15.4. Estándares de observabilidad

| Frente | Ajuste |
|--------|--------|
| Logger | Adoptar `shared/lib/logger.ts` o `@gesprecon/ds`. |
| Correlation | Inyectar `X-Correlation-ID`; visible en footer. |
| Web Vitals | Reportar al endpoint observabilidad. |
| `traceparent` | Propagar en cada request. |
| ErrorBoundary | Raíz + listeners globales. |

### 15.5. Estándares de CI/CD

| Frente | Ajuste |
|--------|--------|
| Pipeline | Migrar a GitHub Actions con plantilla del Anexo A.2. |
| Versionado | Adoptar SemVer + CHANGELOG. |
| Build artifact | Pasar de bundle Manus a imagen Docker `ghcr.io/gesprecon/comercial-ui`. |
| Smoke | Suite Playwright de 5 escenarios mínima. |
| Codegen | Generar tipos desde OpenAPI del comercial-service. |

### 15.6. Estándares de despliegue

| Frente | Ajuste |
|--------|--------|
| Hosting | Pasar de Manus a contenedor nginx en VPS Gesprecon. |
| Traefik | Definir labels y router. |
| Dominio | Apuntar `comercial.<tenant>.gesprecon.local` al nuevo deploy. |
| Redirección legacy | 301 desde `comercialapp-zkuwzctp.manus.space/*` al nuevo dominio durante 90 días. |
| TLS | Let's Encrypt via Traefik. |

### 15.7. Cronograma sugerido

| Semana | Hito |
|--------|------|
| 1 | Migrar repo a Gesprecon GitHub; auditar stack; definir matriz de gaps. |
| 2 | Refactor a `@gesprecon/ds`; adoptar TanStack Query y RHF + Zod donde falte. |
| 3 | Implementar interceptores (auth, tenant, correlation, trace, error mapping). |
| 4 | Pipeline GitHub Actions; Docker image; smoke Playwright; staging operativo. |
| 5 | Cutover a `comercial.<tenant>.gesprecon.local`; redirección 301; sustained check 7 días. |
| 6 | Decommission del deploy Manus; postmortem y publicación CHANGELOG `v2.0.0`. |

### 15.8. Criterios de aceptación

Comercial se declara F-Frontend conforme cuando:

1. El repo está en GitHub Gesprecon bajo `comercial-ui` con la estructura del Anexo A.1.
2. El stack coincide con el canónico de F-Frontend.
3. Auth por cookie HttpOnly de iam-service funcional en producción.
4. `X-Tenant-ID` y `X-Correlation-ID` propagados en todas las requests.
5. CSP estricta servida por nginx.
6. Pipeline GitHub Actions verde y reproducible.
7. Imagen Docker desplegada en VPS Gesprecon detrás de Traefik.
8. Smoke Playwright pasa.
9. Web Vitals reportados; LCP p75 < 2.5 s en producción.
10. Manus apagado y redirección activa.

### 15.9. Decisiones cerradas y diferidas

**Cerradas:**

1. Plan operativo de migración en 6 semanas.
2. Redirección 301 de 90 días desde el dominio Manus.
3. Comercial converge al stack canónico sin excepciones.

**Diferidas:**

- Decidir si Comercial pasa por una versión intermedia (`v1.5`) o salta directo a `v2.0.0`.
- Decidir si el repo Manus se archiva o se borra tras el decommission.

---

## 16. Riesgos y mitigaciones

### 16.1. Desalineación con backend

| Riesgo | Causa | Mitigación |
|--------|-------|------------|
| Frontend asume contrato distinto al expuesto por el servicio. | Falta de generación automática de tipos; humanos definen tipos a mano. | Job `codegen` de OpenAPI obligatorio en CI; drift bloquea el merge. |
| Endpoint nuevo desplegado sin que el frontend lo soporte. | Cadencia de releases independiente. | Política de versionado API `/v1`, `/v2`; el frontend permanece compatible con `/v1` hasta migrar conscientemente. |
| Headers obligatorios cambian. | Backend agrega un header requerido. | Backend nunca elimina headers en `/v1`; sólo agrega opcionales. Breaking en `/v2`. |

### 16.2. Cambios de API

| Riesgo | Mitigación |
|--------|------------|
| Breaking change no señalado. | `oasdiff` en CI del backend detecta breaking y bloquea hasta bump de versión. |
| Sunset de endpoint sin aviso. | Política: deprecación con header `Deprecation: true` + `Sunset: <fecha>` durante 90 días mínimo. |
| Schema de respuesta cambia. | El frontend, con tipos generados desde OpenAPI, falla en typecheck si el campo desaparece. |

### 16.3. Latencia

| Riesgo | Mitigación |
|--------|------------|
| Páginas lentas por bundle grande. | Lazy loading por módulo (§2.4); bundle analysis en CI; presupuesto de 250 KB gzip inicial. |
| Queries lentas degradan UX. | Skeletons + `placeholderData` (UI anterior se mantiene mientras refresca). |
| Saturación del backend visible al usuario. | Backoff exponencial en reintentos de TanStack Query; circuit breaker visual ("Servicio degradado; reintentaremos automáticamente"). |
| LCP alto por imágenes. | Imágenes responsivas + `loading="lazy"` + reservar dimensiones. |

### 16.4. Seguridad

| Riesgo | Mitigación |
|--------|------------|
| XSS por contenido del usuario. | CSP estricta + sanitización + no `dangerouslySetInnerHTML`. |
| Token leak. | Cookies HttpOnly; el frontend no toca tokens. |
| Clickjacking. | `frame-ancestors 'none'` + `X-Frame-Options: DENY`. |
| Secretos en el bundle. | Reglas `.env`; auditoría de CI con `gitleaks` o equivalente. |
| Dependencias vulnerables. | `pnpm audit` + Dependabot + revisión mensual. |

### 16.5. Multi-tenant

| Riesgo | Mitigación |
|--------|------------|
| Cache cross-tenant. | `queryClient.clear()` al cambiar tenant; Zustand stores resetean. |
| Usuario con sesión expira en un tenant pero abre otro. | iam-service emite tokens por usuario; el tenant es claim aparte; el cambio de tenant fuerza re-validación. |
| Branding incorrecto por tenant. | `/v1/config/branding` se llama antes del primer render; fallback a branding default. |
| Tenant slug colisiona. | iam-service garantiza unicidad y rechaza creación duplicada. |

### 16.6. Independencia por módulo

| Riesgo | Mitigación |
|--------|------------|
| Bump mayor del DS rompe todos los frontends. | SemVer estricto + `CHANGELOG` con migración guiada; bumps mayores se planifican y se anuncian con 4 semanas de antelación. |
| Frontend usa API privada de otro frontend. | Prohibido: no se importa código de otros frontends. Linter falla si detecta. |
| Coupling vía URL hardcoded. | URLs entre módulos son `https://<servicio>.<tenant>.gesprecon.local`; la base se obtiene del backend (`/v1/tenants/me/modules`). |
| Frontend desplegado sin su API correspondiente. | Smoke en staging verifica que el backend está vivo antes de habilitar el frontend. |

### 16.7. Operacionales

| Riesgo | Mitigación |
|--------|------------|
| Deploy del frontend cae. | Rollback A (cambiar tag Docker a versión anterior); smoke automático tras rollback. |
| Pérdida del registry GHCR. | Mirror del registry; imágenes inmutables (`sha-<gitsha7>`) en backup. |
| Pérdida del repo gesprecon-ds. | Mirror en repo de respaldo; paquete publicado nunca se borra. |
| Cookies bloqueadas por usuario. | Mensaje claro al detectar bloqueo: "Las cookies son necesarias para iniciar sesión". |

### 16.8. Decisiones cerradas y diferidas

**Cerradas:**

1. Tipos generados desde OpenAPI obligatorios.
2. Presupuesto de bundle inicial 250 KB gzip.
3. Política de deprecación API 90 días.
4. `pnpm audit` + Dependabot.

**Diferidas:**

- Política exacta de mensajes de "servicio degradado" — depende de UX research.
- Mirror externo del registry — fuera de F-Frontend v0.

---

## 17. Plan de despliegue por release

### 17.1. Anatomía de un release

Un **release** de `<servicio>-ui` es la combinación de:

1. Un **tag SemVer** (`v1.4.2`) en el repo Git.
2. Una **imagen Docker** inmutable publicada en GHCR (`ghcr.io/gesprecon/<servicio>-ui:1.4.2` + `:sha-<gitsha7>`).
3. Una **entrada en `CHANGELOG.md`** siguiendo Keep a Changelog.
4. Una **GitHub Release** con assets (bundle estático tar.gz + source maps).
5. Un **deploy a producción** con sustained check verde durante ≥ 24 h.

**Releases independientes por SPA.** No hay coordinación obligatoria entre `nomina-ui v2.3.1` y `presupuesto-ui v3.0.5`. La única dependencia transitiva es `@gesprecon/ds`, gestionada por SemVer en `package.json`.

**Cadencia objetivo:**

| Tipo | Frecuencia | Aprobación |
|------|------------|------------|
| PATCH (bugfix) | A demanda; típicamente 1–2 por semana | Owner del repo |
| MINOR (feature) | Cada 2–4 semanas | Owner + review de plataforma |
| MAJOR (breaking) | Cada 6 meses como máximo | Owner + plataforma + 4 semanas anuncio previo |
| Hotfix urgente | A demanda (P1/P2) | Owner; postmortem 24 h |

### 17.2. SemVer aplicado al release

Heredado de §12 CI/CD y reforzado aquí con definiciones específicas a UI:

| Tipo | Disparadores |
|------|--------------|
| **MAJOR** | Eliminación de pantallas; cambio incompatible de URL pública; cambio breaking de permisos requeridos; cambio de stack canónico que rompe extensiones de cliente |
| **MINOR** | Feature nueva backward-compatible; nuevo módulo dentro de la UI; nueva ruta; nuevo componente del DS adoptado |
| **PATCH** | Bugfix sin cambio visual; ajustes de copy; correcciones de typo; bumps de dependencias `patch` |

**Anti-patrón explícito:** rediseño visual no-breaking que aún así sorprende al usuario va como MINOR con banner en la UI ("Hemos actualizado el aspecto de los listados"). Si el cambio rompe atajos visuales (la columna 'Total' cambia de posición), va como MAJOR.

### 17.3. Pre-release: validación staging

Antes de tagear `v*.*.*`, la rama `main` debe pasar el siguiente quality gate en staging:

| Check | Tool | Umbral |
|-------|------|--------|
| Lint | `pnpm lint --max-warnings 0` | 0 warnings |
| Typecheck | `tsc --noEmit` | 0 errores |
| Unit tests | Vitest | 100 % pasa, cobertura ≥ §3.x objetivo |
| Build | `vite build` | exitoso, sin warnings de bundle |
| Bundle analysis | `pnpm run build --report` | bundle inicial ≤ objetivo |
| Codegen OpenAPI | `pnpm codegen && git diff --exit-code` | sin drift |
| E2E Playwright | `pnpm test:e2e` en staging URL real | 100 % pasa |
| Web Vitals staging | endpoint observabilidad | LCP p75 ≤ objetivo durante 24 h |
| Error rate staging | endpoint observabilidad | < 0.1 % de sesiones con error no capturado |
| Security audit | `pnpm audit --audit-level=moderate` | sin vulnerabilidades `high` o `critical` |
| Dependabot | revisar PRs abiertos | sin PRs `high`/`critical` no resueltos |

Si todos en verde, el release es **promote-ready**.

### 17.4. Estrategia canary (header-based)

Releases de tipo MINOR o MAJOR usan canary header-based antes de exposición global. PATCH puede saltar directamente a deploy con weight 100 % (riesgo bajo).

#### Configuración Traefik para canary

```yaml
http:
  routers:
    nomina-ui-canary:
      rule: Host(`nomina.${TENANT}.gesprecon.local`) && Headers(`X-Canary`, `nomina-v2-3-0`)
      service: nomina-ui-canary@docker
      priority: 100
    nomina-ui-stable:
      rule: Host(`nomina.${TENANT}.gesprecon.local`)
      service: nomina-ui-stable@docker
      priority: 50
```

Usuarios con cookie `gesprecon.canary=nomina-v2-3-0` (otorgada por el owner manualmente o por `iam-service` a un grupo de usuarios beta) van al nuevo. El resto al estable.

#### Fases del canary

| Fase | Audiencia | Duración mínima |
|------|-----------|------------------|
| **Internal** | Owner + 1-2 testers internos | 24 h |
| **Beta tenant** | 1 tenant sandbox con datos sintéticos | 48 h |
| **Beta cliente** | 1-2 tenants reales con consentimiento explícito | 72 h |
| **General** | Todos los tenants | n/a (es el release final) |

**Promoción entre fases:** verificar métricas §17.7 en verde durante la duración mínima. Si rojo, ningún paso adelante.

### 17.5. Blue-green vs in-place

#### Blue-green (default para MINOR y MAJOR)

```yaml
services:
  nomina-ui-blue:
    image: ghcr.io/gesprecon/nomina-ui:2.2.5   # versión actual estable
    labels:
      - traefik.http.routers.nomina-ui-blue.rule=Host(`nomina.${TENANT}.gesprecon.local`)
  nomina-ui-green:
    image: ghcr.io/gesprecon/nomina-ui:2.3.0   # release candidate
    labels:
      - traefik.http.routers.nomina-ui-green.rule=Host(`nomina.${TENANT}.gesprecon.local`)
        && Headers(`X-Canary`, `nomina-v2-3-0`)
```

Una vez green pasa todos los gates de canary, se promueve a stable: green se renombra a blue y blue se elimina.

#### In-place (PATCH y hotfix)

`docker compose up -d nomina-ui` con la nueva imagen. Traefik re-enruta al nuevo contenedor. Downtime objetivo: **0 s** (Traefik espera al healthcheck del nuevo antes de retirar el anterior).

### 17.6. Sustained check post-deploy

Tras pasar weight a 100 % (o promover green → blue), el release se mantiene en **sustained check** durante:

| Tipo | Duración |
|------|----------|
| PATCH | 4 h |
| MINOR | 24 h |
| MAJOR | 72 h |
| Hotfix P1 | 1 h |

Durante el sustained check:

- Métricas se monitorean activamente (§17.7).
- Cualquier degradación dispara rollback automático (§18 — Plan de rollback).
- Si verde, se declara release exitoso y se cierra el postmortem (entry en CHANGELOG con resultado).

### 17.7. Métricas de salud por release

#### Métricas objetivo durante canary y sustained check

| Categoría | Métrica | Umbral verde | Umbral amarillo | Umbral rojo |
|-----------|---------|--------------|------------------|-------------|
| Performance | LCP p75 | ≤ objetivo §3.x | +0–20 % objetivo | > +20 % objetivo |
| Performance | INP p75 | ≤ 200 ms | 200–300 ms | > 300 ms |
| Performance | CLS p75 | ≤ 0.1 | 0.1–0.25 | > 0.25 |
| Estabilidad | Tasa de error no capturado | < 0.1 % de sesiones | 0.1–0.5 % | > 0.5 % |
| Estabilidad | CSP violations | < 1 / min | 1–10 / min | > 10 / min |
| Funcional | Smoke E2E productivo (cada hora) | 100 % verde | 1 escenario amarillo | ≥ 1 rojo o ≥ 2 amarillos |
| Funcional | Comparativa datos críticos (donde aplique) | delta 0 | n/a | delta ≠ 0 |
| Recursos | Uso de CPU del contenedor nginx | < 20 % p95 | 20–40 % | > 40 % |
| Recursos | Uso de RAM del contenedor nginx | < 100 MB | 100–250 MB | > 250 MB |

#### Acción según color

| Color global | Acción |
|--------------|--------|
| Todo verde | Continúa sustained check |
| 1 amarillo | Investigar; sustained check **+50 %** de duración |
| ≥ 2 amarillos | Pausar promoción; postmortem corto antes de continuar |
| 1 rojo | Rollback automático; postmortem en 24 h |

### 17.8. Comunicación al usuario

#### Durante canary

Banner sutil en la UI (`@gesprecon/ds` componente `CanaryBanner`):

```
🧪 Estás probando una versión beta de Nómina (v2.3.0). 
Reporta problemas con el correlation ID visible al pie.
```

#### Durante MAJOR / cambios visuales significativos

Banner persistente durante 7 días post-release:

```
✨ Hemos actualizado Nómina. Las pantallas de "Periodos" 
tienen un nuevo aspecto. Ver cambios →
```

El link "Ver cambios" abre un dialog con resumen del changelog filtrado al usuario (sin tecnicismos internos).

#### Releases breaking que cambian URL

Si una ruta cambia (`/nomina/periodos/2026-04` → `/nomina/periodos?anio=2026&mes=04`), el redirect 301 vive **60 días**. Comunicación adicional: email al admin del tenant 14 días antes del cambio.

### 17.9. Criterios go-live (release final, weight 100 %)

Antes de promover de blue-green a 100 % estable:

1. Canary internal + beta tenant + beta cliente todos pasaron sustained check.
2. Smoke E2E productivo verde durante 24 h (cron horario).
3. Web Vitals dentro de objetivo durante 24 h.
4. CHANGELOG actualizado con todas las entradas (Added / Changed / Fixed / Removed / Security).
5. GitHub Release publicado con tag anotado.
6. Imagen Docker `:v*.*.*` y `:sha-<gitsha7>` confirmadas en GHCR.
7. Plan de rollback documentado y validado (§18).
8. Owner aprueba con comentario en el PR de promoción.

### 17.10. Cronograma típico de un release MINOR

```
Día 0: feature complete en feature branch
Día 1: PR a main; review; merge
Día 1: CI dispara build, tests, codegen, smoke; pasa quality gate
Día 1: tag v1.4.0 anotado; GitHub Release; CHANGELOG; Docker push
Día 2: canary internal (owner + testers); duración 24 h
Día 3: si verde, canary beta tenant (sandbox); duración 48 h
Día 5: si verde, canary beta cliente (1-2 tenants reales); duración 72 h
Día 8: si verde, promoción a stable (weight 100 %)
Día 9: sustained check 24 h
Día 10: release declarado exitoso; postmortem corto en CHANGELOG
```

**Duración total típica:** ~10 días para un MINOR; ~3 días para un PATCH; ~14 días para un MAJOR.

### 17.11. Releases MAJOR (breaking)

**Pre-requisitos** adicionales para un MAJOR:

1. **Anuncio 4 semanas antes** del tag por email + banner en la UI estable.
2. **Migration guide** publicado en CHANGELOG con sección dedicada (`### Breaking Changes` + `### Migration Guide`).
3. **Deprecation period** previo: la versión `N-1` MINOR del release anterior debe haber marcado `@deprecated` lo que va a romperse (al menos 1 ciclo MINOR previo).
4. **Tenant sandbox dedicado** para que clientes empresariales prueben antes del go-live.
5. **Aprobación de soporte** (interno): asegurar que el equipo de soporte conoce los cambios.

#### Mantenimiento de la versión anterior post-MAJOR

| Línea | Soporte | Duración |
|-------|---------|----------|
| `N` (actual) | Activa | indefinido |
| `N-1` (anterior major) | Patches + security | 6 meses |
| `N-2` | Sólo security críticos | 3 meses adicionales (total 9 meses) |
| `N-3` | EOL | n/a |

Esto implica mantener **hasta 3 líneas vivas** en paralelo durante 6-9 meses tras un MAJOR. Cada línea tiene su rama `release/vN-x` en el repo.

### 17.12. Hotfixes (P1 / P2)

Cuando se descubre un bug crítico en producción:

#### P1 (crítico — datos en riesgo, sistema caído)

```
Tiempo 0:        detección + incident response
Tiempo 0:15      branch hotfix/v1.4.3-p1 desde tag v1.4.2 (último stable)
Tiempo 0:30      fix mínimo + test que reproduce el bug
Tiempo 0:45      PR a main; CI corre quality gate completo
Tiempo 1:00      merge; tag v1.4.3; Docker push
Tiempo 1:00      deploy in-place a producción (saltando canary)
Tiempo 1:30      sustained check 1 h
Tiempo 2:30      release declarado; postmortem en 24 h
```

**Tiempo objetivo total:** < 2.5 h desde detección.

**Saltos permitidos:**

- Canary internal/beta puede saltarse si la corrección es trivial (uno-dos líneas) y el bug es severo.
- El sustained check **no** puede saltarse: mínimo 1 h obligatorio antes de declarar éxito.

#### P2 (alto — funcionalidad importante degradada)

Sigue el flujo normal de release con canary acelerado (internal 4 h, beta 12 h, general). Duración total: ~24 h.

### 17.13. Decisiones cerradas y diferidas

**Cerradas:**

1. Release = tag SemVer + imagen Docker inmutable + CHANGELOG + GitHub Release + sustained check verde.
2. Releases independientes por SPA; sin sincronía obligatoria entre `<servicio>-ui`s.
3. Quality gate pre-release: lint, typecheck, unit, build, codegen, E2E, Web Vitals, error rate, audit.
4. Canary header-based con 4 fases (internal → beta tenant → beta cliente → general) para MINOR/MAJOR.
5. PATCH puede saltar directo a in-place sin canary.
6. Blue-green default para MINOR/MAJOR; in-place para PATCH y hotfix.
7. Sustained check obligatorio: 4 h (PATCH), 24 h (MINOR), 72 h (MAJOR), 1 h (hotfix P1).
8. Métricas de salud con umbrales verde/amarillo/rojo; rojo dispara rollback.
9. Comunicación al usuario: banner CanaryBanner durante canary; banner post-release para MAJOR.
10. MAJOR exige anuncio 4 semanas, migration guide, deprecation 1 MINOR previo.
11. Soporte de hasta 3 líneas en paralelo (`N`, `N-1`, `N-2`) por 6-9 meses tras MAJOR.
12. Hotfix P1: < 2.5 h desde detección; canary opcional; sustained check 1 h obligatorio.

**Diferidas:**

- Aprovisionamiento automatizado de tenants sandbox para canary beta cliente (hoy manual).
- Sistema de votación de usuarios beta dentro de la UI para opt-in al canary (hoy se asigna por iam-service).
- Métricas de "salud del release" agregadas en dashboard Grafana dedicado (hoy ad-hoc).
- Versionado independiente de `@gesprecon/ds` vs `<servicio>-ui` con tabla de compatibilidad explícita por release (hoy gestionado por SemVer ranges).

---

## 18. Plan de rollback

### 18.1. Tipos de rollback

F-Frontend distingue cuatro tipos de rollback, cada uno con su trigger, ejecución y tiempo objetivo:

| Tipo | Cuándo | Tiempo objetivo | Ejemplo |
|------|--------|-----------------|---------|
| **Inmediato** (auto) | Métricas en rojo durante sustained check | **< 60 s** desde detección | Smoke E2E productivo falla; tasa de error > 0.5 % |
| **Parcial** (manual) | Un `<servicio>-ui` afectado; resto sano | **< 5 min** | UI nueva tiene bug que no afecta otras UIs |
| **Completo de release** (manual) | Bug grave detectado tras weight 100 % | **< 15 min** | Filtración de datos cross-tenant, falla de autenticación |
| **Programado** | Decisión de retirar una versión (deprecación, hallazgo legal) | Coordinado | Vulnerabilidad descubierta tras release; rotación ordenada |

**Regla principal:** un rollback **siempre revierte a la última versión estable conocida** (la inmediatamente anterior tagged en GHCR), nunca a una versión arbitraria. Esto evita re-introducir bugs ya parcheados.

### 18.2. Triggers automáticos

Durante sustained check (§17.6) y después, métricas en rojo disparan rollback automático sin intervención humana.

#### Triggers

| Métrica | Umbral rojo | Ventana | Acción |
|---------|-------------|---------|--------|
| Tasa de error no capturado | > 0.5 % de sesiones | 5 min consecutivos | Rollback inmediato |
| Smoke E2E productivo (cron horario) | ≥ 1 escenario rojo o ≥ 2 amarillos | 2 ejecuciones consecutivas | Rollback inmediato |
| CSP violations | > 10 / min | 3 min consecutivos | Rollback + investigación XSS |
| LCP p75 | > +50 % vs baseline | 15 min consecutivos | Rollback automático |
| Comparativa saldos (durante cutover) | delta > 0 centavos | 1 detección | Rollback inmediato |
| Sesiones cruzadas entre tenants | Cualquier detección | 1 evento | **Rollback + P1 incident response inmediato** |
| Pérdida total de sesión > 5 % usuarios activos | > 5 % en 5 min | 5 min consecutivos | Rollback inmediato |

#### Mecanismo

```yaml
# Pseudocódigo del watchdog (vive en observability-service)
on metric_threshold_breach:
  if metric in AUTO_ROLLBACK_LIST:
    docker compose -f /opt/traefik/dynamic.yml \
      patch routers.<servicio>-ui-green.weight 0
    docker compose -f /opt/traefik/dynamic.yml \
      patch routers.<servicio>-ui-blue.weight 100
    notify '#incidents'
    create_postmortem_draft
```

El watchdog vive en `observability-service` (parte de F8 §11). Frontend no es responsable de su implementación; sólo declara los umbrales arriba.

### 18.3. Triggers manuales

Quien puede disparar rollback manual (RACI):

| Rol | Puede disparar | Coordina con |
|-----|----------------|--------------|
| Owner del `<servicio>-ui` | Parcial e inmediato | Plataforma |
| On-call de plataforma | Cualquier tipo | Owner |
| Owner de `@gesprecon/ds` | Rollback de DS (afecta a todos) | Owners de todos los `<servicio>-ui` |
| Stakeholder de seguridad | Cualquier tipo si detecta vulnerabilidad | Owner + plataforma |

**Forma del trigger:**

```bash
# Comando documentado en CHEATSHEET.md del repo gesprecon-infra
./scripts/rollback.sh --service nomina-ui --to v2.3.1 --reason "p1-bug-aprobacion-periodo"
```

El script:

1. Verifica que `v2.3.1` existe en GHCR.
2. Edita `traefik/dynamic.yml` para apuntar a esa imagen.
3. Espera a que Traefik haga reload (no requiere restart).
4. Valida con `curl -I` que rutas críticas responden 200.
5. Envia notificación a `#incidents` con razón + actor.
6. Crea draft de postmortem en `docs/postmortems/`.

### 18.4. Rollback de un solo `<servicio>-ui` (Docker tag revert)

**Flujo:**

```
1. Identificar última versión estable: git tag --sort=-creatordate | head -2 → v2.3.1
2. Confirmar imagen en GHCR: docker pull ghcr.io/gesprecon/nomina-ui:2.3.1
3. Editar docker-compose.yml o traefik/dynamic.yml: imagen → :2.3.1
4. docker compose up -d nomina-ui (no requiere downtime; Traefik espera healthcheck)
5. Validar: curl -I https://nomina.<tenant>.gesprecon.local devuelve 200
6. Validar: smoke crítico (3 escenarios mínimos: home, login, listado principal)
7. Comunicar en #incidents
8. Crear postmortem
```

**Tiempo objetivo:** < 5 min desde decisión a versión anterior operativa.

**Pre-condiciones:**

- La versión anterior `vN-1` está siempre disponible en GHCR (política `:latest`, `:v*.*.*`, `:sha-*` inmutables).
- Migrations DB (si las hubiera para frontend — no aplica) no se ejecutan en rollback de UI; UI es stateless.

### 18.5. Rollback de canary (Traefik weight → 0)

Si el canary header-based muestra problemas durante internal/beta:

```yaml
# Antes:
http:
  routers:
    nomina-ui-canary:
      rule: Host(`nomina.<tenant>.gesprecon.local`) && Headers(`X-Canary`, `nomina-v2-3-0`)
      service: nomina-ui-canary@docker

# Después (canary deshabilitado):
http:
  routers:
    nomina-ui-canary:
      rule: Host(`nomina.<tenant>.gesprecon.local`) && Headers(`X-Canary`, `nomina-v2-3-0-DISABLED`)
      service: nomina-ui-canary@docker
```

El cambio de header label deja el canary efectivamente sin tráfico (ningún cliente envía la cookie con sufijo `-DISABLED`). Stable sigue intacto.

**Tiempo objetivo:** < 2 min.

**Investigación post-rollback:** el equipo del repo abre issue con label `canary-failure`, link a sesiones afectadas (correlation IDs), y fix antes de retentar el canary.

### 18.6. Rollback de blue-green

Si después de promover green a 100 % se detecta un problema:

#### Si blue (`vN-1`) sigue corriendo en infra

```yaml
# Re-asignar tráfico de regreso a blue
http:
  routers:
    nomina-ui:
      rule: Host(`nomina.<tenant>.gesprecon.local`)
      service: nomina-ui-blue@docker   # ← era nomina-ui-green
```

Tiempo: **< 30 s** (Traefik reload).

#### Si blue ya fue retirada de infra

```bash
# Re-deploy de la versión anterior desde GHCR
docker compose pull nomina-ui-blue   # usa :v2.3.1 explícito
docker compose up -d nomina-ui-blue
# Repetir paso anterior de re-asignar tráfico
```

Tiempo: **< 3 min**.

**Política de retiro de blue:** una vez green pasa weight 100 % + sustained check completo, blue se mantiene en infra **24 h adicionales** antes de ser retirada. Esto cubre la mayoría de rollbacks tardíos sin necesidad de re-pull.

### 18.7. Rollback de `@gesprecon/ds`

Bump del DS introduce bug visual o de comportamiento en uno o más `<servicio>-ui`. Caso especial: el rollback de un paquete npm no es revertir el paquete (eso requiere republicar), sino **forzar a los consumidores** a la versión anterior.

#### Patch o minor con bug detectado en producción

```jsonc
// Cada <servicio>-ui afectado actualiza package.json:
{
  "dependencies": {
    "@gesprecon/ds": "2.4.2"     // antes ^2.5.0 → versión exacta anterior
  }
}
```

```bash
# En cada repo afectado:
pnpm install
pnpm run build
docker build -t ghcr.io/gesprecon/<servicio>-ui:hotfix-ds-revert .
docker push ghcr.io/gesprecon/<servicio>-ui:hotfix-ds-revert
# Deploy en infra al tag hotfix
```

**Tiempo total para revertir DS en 5 frontends:** ~30 min (5 × ~6 min de build + push + deploy).

#### Major con bug detectado

Si una UI ya hizo el bump al major y descubre bug, dos opciones:

1. **Volver a la línea anterior del propio `<servicio>-ui`** (rollback de Docker tag, §18.4): si el major bump fue parte de un release de la UI, revertir ese release vuelve también al DS anterior.
2. **Pin a `~2.X.Y`** y republicar la UI: si la UI necesita features posteriores al revert, esta es la opción.

#### Política preventiva

Para minimizar la necesidad de rollback de DS:

- Cada major del DS pasa por canary en `@gesprecon/ds` mismo (publicado con tag `next`); los frontends opt-in para validar.
- CI de cada `<servicio>-ui` corre tests + visual regression contra el `next` del DS semanalmente; falla temprano si el major rompe.

### 18.8. Rollback durante cutover monolito → SPA

Caso especial cubierto en §7.13. Resumen:

| Escenario | Acción |
|-----------|--------|
| Weight 10 % falla | Traefik weight → 0 % para el nuevo; monolito 100 % |
| Weight 50 % muestra delta de saldos | Traefik weight → 0 %; comparación automática detiene cutover |
| Weight 100 % tras 24 h sustained con error | Traefik routing completo de regreso al monolito; SPA queda inactiva |
| Rollback completo del programa F-Frontend (hipotético) | Monolito vuelve a servir todas las rutas; SPAs suspendidas |

**Pre-condición crítica:** el monolito **no se elimina** del repo en F-Frontend.6 (§7.13.3). Esto permite renacer el monolito incluso meses después.

### 18.9. Rollback de configuración runtime (branding, feature flags)

Cambios servidos por backend (`/v1/config/branding`, `whoami.feature_flags`) pueden necesitar rollback sin tocar Docker tags.

#### Branding del tenant

```bash
# Si el branding aplicado rompe accesibilidad (ej. color primario sin contraste):
PUT /v1/config/branding
{
  "color_primary": "<color_anterior>",
  ...
}
```

El frontend, al consultar `/v1/config/branding` en el próximo refresh (cache 24 h), aplica los nuevos valores. Para forzar refresh inmediato sin reload del navegador:

- iam-service emite evento `tenant.branding.updated`.
- Cada `<servicio>-ui` con polling al endpoint detecta el cambio y aplica.
- Tiempo de propagación: < 5 min (polling cada 5 min sobre `whoami`).

#### Feature flags

Toggle de un feature flag (`whoami.feature_flags.nomina_v2_calculo`) en backend:

```sql
-- En iam-service o feature-flag-service
UPDATE tenant_feature_flags SET enabled = false
WHERE tenant_id = '<uuid>' AND flag_key = 'nomina_v2_calculo';
```

UI lo lee en el próximo `whoami` (cada 5 min). Para refresh inmediato, usuario cierra y abre pestaña.

#### Cache de branding en `localStorage`

Si la cache local del frontend retiene un branding corrupto:

```ts
// Disparable desde dev tools; expuesto en un endpoint admin protegido
localStorage.removeItem('gesprecon.branding.<tenant_id>')
```

### 18.10. Rollback de migración de cookie iam

Caso específico: F-Frontend.0 cambia la cookie iam de `Domain=<host>` a `Domain=.<tenant>.gesprecon.local`. Si rompe sesiones:

```
1. iam-service revert deployment a versión anterior (que emitía Domain=<host>).
2. Cookies actuales con Domain padre quedan inactivas; navegadores las descartan al expirar TTL.
3. Cada SPA queda como island bajo su subdomain; sesión no comparte.
4. UX degradado: el usuario hace login en cada subdominio.
5. Hotfix de iam-service para emitir cookie correcta.
6. Re-deploy iam; cookies nuevas con Domain padre vuelven a propagarse.
```

**Tiempo objetivo:** < 30 min para volver al estado pre-cambio + sesión correcta.

### 18.11. Decisión rápida: árbol

```
Incidente detectado
        │
        ▼
¿Métrica disparó auto-rollback?
├── Sí → ejecutado automáticamente; valida resultado
│   └── ¿Volvió a verde? → cierra incidente; postmortem
│       └── No → escalar a P1; equipo plataforma toma control
└── No → manual
        │
        ▼
¿Afecta sólo 1 <servicio>-ui?
├── Sí → §18.4 Docker tag revert (5 min)
└── No
        │
        ▼
¿Afecta múltiples UIs?
├── Sí, causa común DS → §18.7 DS revert (30 min)
├── Sí, causa común iam/cookie → §18.10 (30 min)
└── Sí, causa común infra (Traefik, DNS) → coordinar con plataforma
        │
        ▼
¿Compromete datos o sesiones?
├── Sí → P1 incident response; rollback inmediato + comms inmediata
└── No → P2; rollback en ventana planificada
```

### 18.12. Comunicación al usuario durante incidente

#### Banner global (servido por el monolito o por cada `<servicio>-ui`)

```
🛠️ Estamos restaurando una versión anterior de Nómina por un incidente. 
Sus datos están seguros. Volveremos en unos minutos.
Correlation ID: 8f3d2a-...
```

El banner se publica desde `iam-service` o desde `observability-service` con un campo en `whoami.maintenance_banner`. Todos los `<servicio>-ui` lo renderizan si está presente.

#### Email a admin del tenant

Para incidentes P1 o de duración > 30 min:

```
Asunto: Incidente en Gesprecon Nómina — restauración en curso
Cuerpo: Tiempo afectado: 14:23-14:45 UTC-5 del 2026-05-19.
        Causa: bug en cálculo de horas extra; rolled back a v2.3.1.
        Impacto: cálculos del periodo 2026-05 deben reejecutarse.
        Postmortem: docs/postmortems/2026-05-19-nomina-p1.md
```

#### Status page

Mantenida en `https://status.gesprecon.local` (fuera de F-Frontend v0 — diferido). Mientras tanto, comunicación por canal de soporte directo.

### 18.13. Postmortem

Cada rollback **debe** cerrarse con un postmortem en `docs/postmortems/AAAA-MM-DD-<servicio>-<incidente>.md`. Plantilla:

| Sección | Contenido |
|---------|-----------|
| Resumen | 3 líneas: qué pasó, cuándo, cómo se resolvió |
| Línea de tiempo | T-0 detección, T+N acciones; minutos exactos |
| Causa raíz | Análisis 5 whys; commit que introdujo el bug |
| Impacto | Usuarios afectados, datos comprometidos (si los hay) |
| Detección | Cómo se detectó: auto-rollback, reporte usuario, monitoreo |
| Mitigación | Rollback aplicado; tiempo de retorno a verde |
| Acciones | 3-5 items concretos para evitar repetición |
| Lecciones | Qué se aprendió; cambios al proceso si aplica |

**Deadline:** postmortem inicial dentro de 24 h del incidente; finalizado dentro de 72 h.

**Revisión:** owner del repo + 1 reviewer de plataforma. Aprobado antes de cerrar el incidente.

### 18.14. Deuda creada por rollback

Un rollback genera **deuda implícita**: el código que se intentó desplegar sigue existiendo, posiblemente parcialmente integrado. Manejo:

1. **El tag y la imagen Docker fallidos no se borran** de GHCR; quedan marcados con label `failed-deploy=true`.
2. **El commit de release** se anota en CHANGELOG con `### Failed releases` y motivo.
3. **El fix** del bug se incluye en el siguiente release como entrada `### Fixed` del nuevo tag.
4. **El número de versión** del release fallido se **reusa** sólo si el commit fue revertido sin merge. Si se mergeó y descubrió bug, se incrementa: `v2.3.0` (fallido) → `v2.3.1` (fix).
5. **Investigación de causa raíz** ANTES del siguiente intento: prohibido reintentar el mismo release sin diagnosticar y corregir.

#### Ejemplo de CHANGELOG con rollback

```markdown
## [v2.3.1] - 2026-05-20

### Fixed
- Cálculo de horas extra nocturnas en periodos con cambio de mes (#234).

### Failed releases
- [v2.3.0] - 2026-05-19 — rolled back a v2.3.1 por bug en horas extra; ver postmortem 2026-05-19-nomina-p1.md.
```

### 18.15. Decisiones cerradas y diferidas

**Cerradas:**

1. Cuatro tipos de rollback: inmediato (auto), parcial, completo de release, programado.
2. Rollback siempre revierte a la última versión estable conocida en GHCR.
3. Triggers automáticos definidos con umbrales explícitos (§18.2); watchdog vive en observability-service.
4. Tiempo objetivo: auto < 60 s, parcial < 5 min, completo < 15 min.
5. Blue (`vN-1`) se mantiene 24 h adicional tras promoción de green a 100 %.
6. Rollback de `@gesprecon/ds` exige rebuild + redeploy de cada `<servicio>-ui` afectado.
7. Pre-condición F-Frontend.6: monolito frontend permanece en el repo como red de seguridad indefinida.
8. Rollback de configuración runtime (branding, feature flags) no requiere Docker redeploy; propagación < 5 min.
9. Tags y imágenes Docker fallidos no se borran; quedan con label `failed-deploy=true`.
10. Número de versión fallido se reusa sólo si commit revertido sin merge; si mergeó, se incrementa (vN.M.0 fallido → vN.M.1 fix).
11. Postmortem obligatorio dentro de 24 h del incidente; finalizado en 72 h.
12. Comunicación al usuario: banner global servido vía `whoami.maintenance_banner` + email a admin para P1.

**Diferidas:**

- Status page pública (`status.gesprecon.local`): post-v0.
- Watchdog dedicado para frontend (hoy parte del watchdog general de observability-service): post-v0 si frontend necesita umbrales custom.
- Chaos engineering — pruebas controladas de rollback en sandbox cada trimestre: evaluable post-F-Frontend.6.
- Automatización del switch blue↔green via GitOps (hoy ejecución manual del script): evaluable post-v0.

---

## 19. Anexos

### Anexo A. Estructura de repositorio y plantilla

#### A.1. Layout canónico de un frontend

```
<servicio>-ui/
├── .github/
│   └── workflows/
│       ├── ci.yml                  # build + test + docker
│       └── codeql.yml              # análisis de seguridad estática
├── .vscode/
│   └── settings.json
├── public/
│   └── favicon.svg
├── src/
│   ├── app/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── routes.tsx
│   │   └── providers/
│   │       ├── QueryProvider.tsx
│   │       ├── TenantProvider.tsx
│   │       ├── AuthProvider.tsx
│   │       ├── ThemeProvider.tsx
│   │       └── ErrorBoundary.tsx
│   ├── modules/
│   │   └── <subdominio>/
│   │       ├── pages/
│   │       ├── components/
│   │       ├── hooks/
│   │       ├── services/
│   │       ├── schemas/
│   │       └── types/
│   ├── shared/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── lib/
│   │   │   ├── logger.ts
│   │   │   └── format.ts
│   │   ├── stores/                 # Zustand
│   │   └── api/
│   │       ├── axios.ts
│   │       ├── generated.ts        # OpenAPI types
│   │       └── interceptors/
│   │           ├── tenant.ts
│   │           ├── correlation.ts
│   │           ├── trace.ts
│   │           ├── error-mapping.ts
│   │           └── refresh-queue.ts
│   ├── design-tokens.css
│   ├── index.css
│   └── vite-env.d.ts
├── tests/
│   ├── e2e/                        # Playwright
│   └── unit/                       # Vitest
├── .env.example
├── .eslintrc.cjs
├── .prettierrc
├── Dockerfile
├── nginx.conf
├── package.json
├── pnpm-lock.yaml
├── tsconfig.json
├── vite.config.ts
├── CHANGELOG.md
├── CODEOWNERS
└── README.md
```

#### A.2. Plantilla de `package.json`

```jsonc
{
  "name": "<servicio>-ui",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "build:check": "tsc -b && vite build",
    "preview": "vite preview --port 4173",
    "lint": "eslint . --max-warnings 0",
    "lint:fix": "eslint . --fix",
    "format": "prettier --write .",
    "format:check": "prettier --check .",
    "test": "vitest",
    "test:run": "vitest --run",
    "test:coverage": "vitest --coverage",
    "test:e2e": "playwright test",
    "codegen": "openapi-typescript $VITE_OPENAPI_URL -o src/shared/api/generated.ts"
  },
  "dependencies": {
    "@gesprecon/ds": "^1.0.0",
    "@hookform/resolvers": "^3.0.0",
    "@tanstack/react-query": "^5.0.0",
    "axios": "^1.0.0",
    "react": "^19.0.0",
    "react-dom": "^19.0.0",
    "react-hook-form": "^7.0.0",
    "react-router-dom": "^7.0.0",
    "zod": "^4.0.0",
    "zustand": "^5.0.0"
  },
  "devDependencies": {
    "@playwright/test": "^1.0.0",
    "@types/react": "^19.0.0",
    "@vitejs/plugin-react": "^5.0.0",
    "eslint": "^9.0.0",
    "openapi-typescript": "^7.0.0",
    "prettier": "^3.0.0",
    "tailwindcss": "^4.0.0",
    "typescript": "^5.0.0",
    "vite": "^7.0.0",
    "vitest": "^4.0.0",
    "web-vitals": "^4.0.0"
  }
}
```

#### A.3. Plantilla de `vite.config.ts`

```ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'node:path'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { '@': path.resolve(__dirname, 'src') },
  },
  build: {
    sourcemap: true,
    target: 'es2022',
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'tanstack': ['@tanstack/react-query'],
          'forms': ['react-hook-form', 'zod', '@hookform/resolvers'],
        },
      },
    },
  },
  server: { port: 5173 },
})
```

### Anexo B. Convenciones de componentes

| Categoría | Convención |
|-----------|------------|
| Nombres | `PascalCase` para componentes y tipos; `camelCase` para funciones, hooks, variables. |
| Archivos | `kebab-case.tsx` para componentes (`cliente-form.tsx`); `camelCase.ts` para servicios, hooks, utilidades. |
| Carpetas | `kebab-case` (`modules/clientes`). |
| Hooks | Prefijo `use` (`useListarClientes`). |
| Tipos | `type` salvo cuando se necesita extensibilidad (entonces `interface`). |
| Enums | Prohibidos; usar union types (`type Estado = 'ABIERTO' \| 'CERRADO'`). |
| `any` y `as any` | Prohibidos; linter falla. |
| `console.log` | Prohibido; usar logger. |
| Imports | Absolute (`@/modules/...`), nunca relativos profundos (`../../..`). |
| Props | Tipadas explícitamente; nunca `any`. |
| Estilos | Tailwind classes; `cn()` (de `@gesprecon/ds`) para composición; sin CSS files locales salvo `index.css`. |
| Componentes página | Un export default por archivo, mismo nombre que el archivo. |
| Estado server | TanStack Query; nunca `useEffect + fetch`. |
| Estado UI compartido | Zustand; un store por dominio, sin un store global gigante. |
| Estado UI local | `useState`, `useReducer`. |
| Formularios | RHF + Zod; nunca validación manual. |
| Errores | `try/catch` sólo donde se va a actuar; nunca silenciados. |
| Comentarios | Sólo cuando el porqué no es obvio del código. |
| Test cobertura | Mínimo 60 % global; 80 % en `services/` y `hooks/`. |

### Anexo C. Glosario

| Término | Definición |
|---------|------------|
| **App independiente** | SPA completa por módulo, autosuficiente, con repo y deploy propios. |
| **Branding** | Personalización visual por tenant (logo, colores, nombre comercial). |
| **Cache busting** | Cambio del nombre del asset (hash en filename) para forzar al navegador a re-bajarlo. |
| **CSP** | Content Security Policy: cabecera HTTP que restringe orígenes válidos de scripts/estilos. |
| **`@gesprecon/ds`** | Paquete npm del design system compartido. |
| **`gesprecon-net`** | Red Docker compartida entre todos los contenedores Gesprecon en el VPS. |
| **Correlation ID** | UUID por operación de usuario; viaja como `X-Correlation-ID` y permite correlacionar logs front/back. |
| **iam-service** | Microservicio backend que emite y rota JWT humano (cookie HttpOnly). Fuente única de identidad. |
| **Lazy loading** | Cargar un módulo JS sólo cuando se navega a su ruta. `React.lazy` + `Suspense`. |
| **Multi-tenant** | Modelo donde una sola instancia atiende a varios clientes con aislamiento por `tenant_id`. |
| **Optimistic update** | Actualización inmediata del estado local antes de confirmar con el servidor. F-Frontend la restringe a operaciones no financieras. |
| **OpenAPI** | Especificación HTTP del backend; usada para generar tipos TS del frontend. |
| **SemVer** | Versionado MAJOR.MINOR.PATCH; F-Frontend lo aplica por frontend y por DS. |
| **Service token** | JWT OAuth Client Credentials. Prohibido en frontend. |
| **Shell (suite-shell)** | SPA mínima que enlaza a los módulos en una suite. No embebe. |
| **Silent refresh** | Refresco automático del access token vía endpoint `/refresh` cuando un request devuelve 401. |
| **Skeleton** | Placeholder visual durante carga inicial. |
| **SPA** | Single Page Application. |
| **`SafeHtml`** | Componente sanitizador para renderizar HTML del usuario. |
| **Tenant** | Cliente lógico del SaaS. Identificado por UUID. Equivalente a "empresa" en el dominio. |
| **`traceparent`** | Cabecera W3C TraceContext que enlaza la traza entre frontend y backend (Tempo). |
| **TanStack Query** | Librería para gestión de server state. Reemplaza Redux + thunks para datos remotos. |
| **Traefik** | Edge router en el VPS Gesprecon. Termina TLS y enruta a contenedores. |
| **Web Vitals** | Métricas de experiencia (LCP, INP, CLS, TTFB) reportadas al backend. |
| **Zustand** | Librería minimalista para UI state compartido. |

### Anexo D. Checklist de adopción para un nuevo frontend

Para arrancar `<servicio>-ui` desde cero:

| # | Tarea | Hecho |
|---|------|-------|
| 1 | Crear repo `<servicio>-ui` en GitHub Gesprecon. | ☐ |
| 2 | Aplicar plantilla del Anexo A.1. | ☐ |
| 3 | Configurar `package.json` (Anexo A.2). | ☐ |
| 4 | Configurar `vite.config.ts` (Anexo A.3). | ☐ |
| 5 | Configurar ESLint con regla de `no-console`, `no-explicit-any`, paths alias `@/`. | ☐ |
| 6 | Crear `shared/api/axios.ts` con interceptores. | ☐ |
| 7 | Crear `app/providers/` con Query, Tenant, Auth, Theme, ErrorBoundary. | ☐ |
| 8 | Importar `@gesprecon/ds` y aplicar tema. | ☐ |
| 9 | Crear primer módulo `modules/<subdominio>` con un listado y un detalle. | ☐ |
| 10 | Generar tipos desde OpenAPI (`pnpm codegen`). | ☐ |
| 11 | Configurar logger y Web Vitals. | ☐ |
| 12 | Configurar tests Vitest (unit) y Playwright (e2e) con un smoke. | ☐ |
| 13 | Configurar GitHub Actions con plantilla (Anexo A pipeline). | ☐ |
| 14 | Crear Dockerfile + `nginx.conf`. | ☐ |
| 15 | Configurar labels Traefik en Compose. | ☐ |
| 16 | Configurar DNS para staging y prod. | ☐ |
| 17 | Smoke en staging. | ☐ |
| 18 | Smoke en producción tras sustained check 30 min. | ☐ |
| 19 | Anunciar release `v1.0.0` con `CHANGELOG.md`. | ☐ |

### Anexo E. Diagramas C4 ASCII

#### E.1. System Context — ecosistema Gesprecon (vista del cliente)

```
                            ┌─────────────────────────────┐
                            │       Usuario final         │
                            │  (admin tenant, contador,   │
                            │   tesorero, nominista)      │
                            └──────────────┬──────────────┘
                                           │ navegador HTTPS
                                           ▼
              ┌──────────────────────────────────────────────────┐
              │           Suite Gesprecon (multi-SPA)             │
              │                                                   │
              │  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ │
              │  │comercial-ui │ │   dian-ui   │ │contabilidad-│ │
              │  │             │ │             │ │     ui      │ │
              │  └─────────────┘ └─────────────┘ └─────────────┘ │
              │  ┌─────────────┐ ┌─────────────┐                 │
              │  │presupuesto- │ │ nomina-ui   │                 │
              │  │     ui      │ │             │                 │
              │  └─────────────┘ └─────────────┘                 │
              │                                                   │
              │     (suite-shell opcional — v1 diferido)          │
              └──────────┬───────────────────────────────┬───────┘
                         │ REST + cookies HttpOnly       │
                         ▼                               ▼
              ┌─────────────────────────┐    ┌─────────────────────┐
              │   Microservicios F8     │    │    iam-service       │
              │   (presupuesto, nomina, │◄───┤  (JWT humano RS256, │
              │   contabilidad, dian,   │    │   cookie HttpOnly,   │
              │   comercial)            │    │   multi-tenant)      │
              └─────────────────────────┘    └─────────────────────┘
```

#### E.2. Container — un `<servicio>-ui` típico (ej. `nomina-ui`)

```
┌─────────────────────────────── Container: nomina-ui ────────────────────────────────┐
│                                                                                       │
│  ┌──────────────────────────────────────────────────────────────────────────────┐    │
│  │                            React 19 SPA (Vite build)                          │    │
│  │                                                                                │    │
│  │  ┌────────────┐  ┌──────────────┐  ┌──────────────┐  ┌─────────────────────┐│    │
│  │  │ app/       │  │ modules/     │  │ shared/      │  │ design-tokens.css   ││    │
│  │  │ providers  │  │ <subdominio> │  │ components   │  │ + index.css         ││    │
│  │  │ routes     │  │ pages        │  │ hooks        │  │ (Tailwind preset DS)││    │
│  │  │ main.tsx   │  │ hooks        │  │ stores       │  └─────────────────────┘│    │
│  │  └────────────┘  │ services     │  │ api/         │                          │    │
│  │                  │ schemas      │  │ axios.ts     │                          │    │
│  │                  │ types        │  │ interceptors │                          │    │
│  │                  └──────────────┘  └──────────────┘                          │    │
│  │                                                                                │    │
│  │  Consume: @gesprecon/ds (tokens, components, hooks, types, validators)        │    │
│  └──────────────────────────────────────────────────────────────────────────────┘    │
│                                       ▲                                               │
│                                       │ bundle estático: dist/index.html + assets/*  │
│  ┌──────────────────────────────────────────────────────────────────────────────┐    │
│  │                    nginx Alpine (Dockerfile multi-stage)                      │    │
│  │   sirve /usr/share/nginx/html con CSP, security headers, healthz             │    │
│  └──────────────────────────────────────────────────────────────────────────────┘    │
│                                       ▲                                               │
└───────────────────────────────────────┼───────────────────────────────────────────────┘
                                        │ HTTPS, TLS terminated en Traefik
                                        ▼
                          ┌─────────────────────────────┐
                          │   Traefik (edge router)     │
                          │   wildcard cert LetsEncrypt │
                          │   rate limit, CSP, HSTS     │
                          └─────────────────────────────┘
```

#### E.3. Component — capa de servicios + hooks de `nomina-ui`

```
┌───────────── modules/periodos ─────────────┐         ┌───────── modules/empleados ─────────┐
│                                              │         │                                       │
│  pages/LiquidacionesPage.tsx                 │         │  pages/EmpleadoManagementPage.tsx    │
│        │                                      │         │        │                              │
│        ▼                                      │         │        ▼                              │
│  hooks/useListarPeriodos.ts                  │         │  hooks/useListarEmpleados.ts         │
│        │  queryKey: periodosNomQueryKeys     │         │        │  queryKey: empleadosQK       │
│        ▼                                      │         │        ▼                              │
│  services/periodoNominaService.ts            │         │  services/empleadosService.ts        │
│        │                                      │         │        │                              │
└────────┼──────────────────────────────────────┘         └────────┼──────────────────────────────┘
         │                                                          │
         └────────────────────────┬─────────────────────────────────┘
                                  ▼
                  ┌─────────────────────────────┐
                  │   shared/api/axios.ts        │
                  │   (instancia única)          │
                  │                              │
                  │   Interceptores request:     │
                  │   1. proactiveRefresh        │
                  │   2. addTenantHeader         │
                  │   3. addCorrelationId        │
                  │   4. addTraceContext         │
                  │                              │
                  │   Interceptores response:    │
                  │   1. handle401WithRefresh    │
                  │   2. mapToProblemDetails     │
                  └──────────────┬───────────────┘
                                 │ HTTPS
                                 ▼
                ┌──────────────────────────────────┐
                │  nomina-service (F8) — REST       │
                │  /v1/nomina/*                     │
                └──────────────────────────────────┘
```

#### E.4. Component — flujo "aprobar periodo" cross-UI

```
                    Usuario clic "Aprobar periodo"
                                │
                                ▼
                  ┌──────────────────────────────┐
                  │ nomina-ui                     │
                  │  ConfirmacionDestructiva      │
                  │  (palabra clave: APROBAR)     │
                  └──────────────┬────────────────┘
                                 │
                                 ▼
                  ┌──────────────────────────────┐
                  │ POST /v1/nomina/periodos/    │
                  │      :id/aprobar              │
                  └──────────────┬────────────────┘
                                 │
                                 ▼
                  ┌──────────────────────────────┐
                  │ nomina-service                │
                  │  + publica eventos:          │
                  │    nomina.periodo.aprobado.v1 │
                  └──────────┬───────────────────┘
                             │ RabbitMQ
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
       ┌────────────┐ ┌────────────┐ ┌────────────┐
       │presupuesto-│ │contabilidad│ │   dian-    │
       │  service   │ │  -service  │ │  service   │
       │ crea CDP/RP│ │  crea cmpb │ │  prepara   │
       │  automático│ │  Egreso    │ │  XML envío │
       └──────┬─────┘ └─────┬──────┘ └─────┬──────┘
              │             │              │
              ▼             ▼              ▼
       (polling refetch desde cada <servicio>-ui que esté abierta:
        presupuesto-ui muestra CDP/RP nuevos, contabilidad-ui muestra
        comprobante, dian-ui muestra envío listo para reintentar)
```

### Anexo F. OpenAPI cliente derivado — ejemplo

#### F.1. Fragmento OpenAPI del backend (`presupuesto-service`)

```yaml
# /v1/openapi.json (extracto)
paths:
  /v1/presupuestal/disponibilidades:
    get:
      summary: Listar CDPs
      parameters:
        - in: query
          name: page
          schema: { type: integer, default: 1, minimum: 1 }
        - in: query
          name: page_size
          schema: { type: integer, default: 20, maximum: 100 }
        - in: query
          name: estado
          schema:
            type: string
            enum: [ELABORADO, CERTIFICADO, ANULADO, EXPIRADO]
        - in: query
          name: rubro_id
          schema: { type: integer }
        - in: query
          name: vigencia_id
          schema: { type: string, format: uuid }
      responses:
        '200':
          description: OK
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/PaginatedDisponibilidad'
        '422':
          $ref: '#/components/responses/ProblemDetails'

components:
  schemas:
    Disponibilidad:
      type: object
      required: [id, numero_cdp, valor, fecha_expedicion, estado]
      properties:
        id: { type: integer }
        numero_cdp: { type: string, example: "CDP-2026-0123" }
        valor: { type: string, format: decimal, example: "1234567.89" }
        fecha_expedicion: { type: string, format: date, example: "2026-05-19" }
        estado:
          type: string
          enum: [ELABORADO, CERTIFICADO, ANULADO, EXPIRADO]
        rubro_id: { type: integer }
        beneficiario_id: { type: string, format: uuid, nullable: true }
        vigencia_id: { type: string, format: uuid }
        elaborado_por_id: { type: integer }
        created_at: { type: string, format: date-time }
        updated_at: { type: string, format: date-time }
    PaginatedDisponibilidad:
      type: object
      required: [count, results]
      properties:
        count: { type: integer }
        next: { type: string, format: uri, nullable: true }
        previous: { type: string, format: uri, nullable: true }
        results:
          type: array
          items: { $ref: '#/components/schemas/Disponibilidad' }
```

#### F.2. Salida de `pnpm openapi-typescript` (extracto)

```ts
// src/shared/api/generated.ts (auto-generado, NO editar)
export interface paths {
  '/v1/presupuestal/disponibilidades': {
    get: operations['listar_disponibilidades']
  }
}

export interface components {
  schemas: {
    Disponibilidad: {
      id: number
      numero_cdp: string
      valor: string                       // decimal serializado
      fecha_expedicion: string
      estado: 'ELABORADO' | 'CERTIFICADO' | 'ANULADO' | 'EXPIRADO'
      rubro_id: number
      beneficiario_id?: string | null
      vigencia_id: string
      elaborado_por_id: number
      created_at: string
      updated_at: string
    }
    PaginatedDisponibilidad: {
      count: number
      next?: string | null
      previous?: string | null
      results: components['schemas']['Disponibilidad'][]
    }
  }
}

export interface operations {
  listar_disponibilidades: {
    parameters: {
      query?: {
        page?: number
        page_size?: number
        estado?: 'ELABORADO' | 'CERTIFICADO' | 'ANULADO' | 'EXPIRADO'
        rubro_id?: number
        vigencia_id?: string
      }
    }
    responses: {
      200: {
        content: { 'application/json': components['schemas']['PaginatedDisponibilidad'] }
      }
    }
  }
}
```

#### F.3. Uso en servicio de la UI

```ts
// src/modules/disponibilidades/services/cdpService.ts
import { api } from '@/shared/api/axios'
import type { components, operations } from '@/shared/api/generated'
import type { PaginatedResponse } from '@gesprecon/ds/types'

type CDP = components['schemas']['Disponibilidad']
type ListarParams = operations['listar_disponibilidades']['parameters']['query']

export const cdpService = {
  listar: (params?: ListarParams, signal?: AbortSignal) =>
    api
      .get<PaginatedResponse<CDP>>('/v1/presupuestal/disponibilidades', { params, signal })
      .then(r => r.data),
  obtener: (id: number, signal?: AbortSignal) =>
    api.get<CDP>(`/v1/presupuestal/disponibilidades/${id}`, { signal }).then(r => r.data),
}
```

#### F.4. Uso en hook

```ts
// src/modules/disponibilidades/hooks/useListarCDPs.ts
import { useQuery } from '@tanstack/react-query'
import { cdpQueryKeys } from './queryKeys'
import { cdpService } from '../services/cdpService'

export function useListarCDPs(filters: Parameters<typeof cdpService.listar>[0] = {}) {
  return useQuery({
    queryKey: cdpQueryKeys.list(filters),
    queryFn: ({ signal }) => cdpService.listar(filters, signal),
    placeholderData: (prev) => prev,
    staleTime: 60_000,
  })
}
```

### Anexo G. Ejemplos JSON request / response

#### G.1. Paginación estándar

```json
GET /v1/presupuestal/disponibilidades?page=1&page_size=20&estado=CERTIFICADO

HTTP/1.1 200 OK
Content-Type: application/json

{
  "count": 142,
  "next": "https://api.acme.gesprecon.local/v1/presupuestal/disponibilidades?page=2&page_size=20&estado=CERTIFICADO",
  "previous": null,
  "results": [
    {
      "id": 1234,
      "numero_cdp": "CDP-2026-0123",
      "valor": "1234567.89",
      "fecha_expedicion": "2026-05-15",
      "estado": "CERTIFICADO",
      "rubro_id": 42,
      "beneficiario_id": "a1b2c3d4-...",
      "vigencia_id": "v-2026-uuid",
      "elaborado_por_id": 7,
      "created_at": "2026-05-15T10:23:45Z",
      "updated_at": "2026-05-15T10:25:01Z"
    }
  ]
}
```

#### G.2. Acción de dominio: certificar CDP

```http
POST /v1/presupuestal/disponibilidades/1234/certificar HTTP/1.1
Content-Type: application/json
X-Tenant-ID: a1b2c3d4-tenant-uuid
X-Correlation-ID: 8f3d2a-corr-id
traceparent: 00-1234567890abcdef1234567890abcdef-abcdef1234567890-01
Cookie: gesprecon_access=...

{
  "motivo": "Certificación rutinaria del CDP del periodo 2026-05"
}

HTTP/1.1 200 OK
Content-Type: application/json

{
  "id": 1234,
  "numero_cdp": "CDP-2026-0123",
  "valor": "1234567.89",
  "fecha_expedicion": "2026-05-15",
  "fecha_certificacion": "2026-05-19",
  "estado": "CERTIFICADO",
  "...": "..."
}
```

#### G.3. Error 422 — Problem Details (vigencia cerrada)

```http
POST /v1/presupuestal/disponibilidades HTTP/1.1
Content-Type: application/json
X-Tenant-ID: a1b2c3d4-tenant-uuid

{
  "vigencia_id": "v-2025-cerrada",
  "rubro_id": 42,
  "valor": "1000000.00",
  "fecha_expedicion": "2026-05-19"
}

HTTP/1.1 422 Unprocessable Entity
Content-Type: application/problem+json

{
  "type": "https://gesprecon.local/errors/vigencia-cerrada",
  "title": "Vigencia cerrada",
  "status": 422,
  "detail": "No se pueden crear CDPs en la vigencia 2025 (CERRADA).",
  "instance": "/v1/presupuestal/disponibilidades",
  "correlation_id": "8f3d2a-corr-id"
}
```

#### G.4. Error 400 — Validation con errors por campo

```http
POST /v1/nomina/empleados HTTP/1.1
Content-Type: application/json

{
  "tipo_identificacion": "CC",
  "numero_identificacion": "abc",
  "salario_mensual": -1000
}

HTTP/1.1 400 Bad Request
Content-Type: application/problem+json

{
  "type": "https://gesprecon.local/errors/validation",
  "title": "Datos inválidos",
  "status": 400,
  "detail": "Se encontraron errores de validación en los campos enviados.",
  "instance": "/v1/nomina/empleados",
  "correlation_id": "8f3d2a-...",
  "errors": {
    "numero_identificacion": ["Cédula debe ser 6 a 12 dígitos"],
    "salario_mensual": ["Debe ser un número positivo"]
  }
}
```

#### G.5. Whoami (al boot de cada `<servicio>-ui`)

```json
GET /v1/auth/whoami

HTTP/1.1 200 OK
Content-Type: application/json

{
  "user": {
    "id": 7,
    "email": "eduardo@acme.local",
    "nombre": "Eduardo",
    "rol": { "id": 3, "codigo": "CONTADOR", "nombre": "Contador" }
  },
  "tenant": {
    "id": "a1b2c3d4-tenant-uuid",
    "slug": "acme",
    "nombre": "ACME Entidad Pública",
    "modulos_contratados": ["nomina", "presupuesto", "contabilidad"]
  },
  "permisos": [
    "nomina.ver", "nomina.empleados.ver", "nomina.empleados.crear",
    "presupuesto.ver", "presupuesto.cdp.ver",
    "contabilidad.ver"
  ],
  "feature_flags": {
    "nomina_v2_calculo": true,
    "presupuesto_reportes_v2": false
  },
  "vigencia_activa": {
    "id": "v-2026-uuid",
    "anio": 2026,
    "estado": "ABIERTA"
  },
  "telemetry_enabled": true,
  "maintenance_banner": null
}
```

#### G.6. Branding del tenant

```json
GET /v1/config/branding

HTTP/1.1 200 OK
Content-Type: application/json
Cache-Control: public, max-age=86400

{
  "logo_url": "https://cdn.acme.gesprecon.local/logo.svg",
  "color_primary": "#1e40af",
  "color_secondary": "#9333ea",
  "tipografia": "Inter",
  "nombre_comercial": "ACME Gesprecon"
}
```

#### G.7. Job de exportación (polling)

```http
POST /v1/contabilidad/exportacion/pdf HTTP/1.1
{ "reporte": "libro_mayor", "cuenta": "1105", "fecha_desde": "2026-01-01", "fecha_hasta": "2026-04-30" }

HTTP/1.1 202 Accepted
{ "job_id": "8f3d2a-job-uuid", "status": "PROCESSING" }

# Polling 2 s después:
GET /v1/jobs/8f3d2a-job-uuid

HTTP/1.1 200 OK
{ "job_id": "8f3d2a-job-uuid", "status": "READY",
  "download_url": "https://api.acme.gesprecon.local/v1/files/abc?sig=...&exp=2026-05-19T15:00:00Z",
  "expires_at": "2026-05-19T15:00:00Z" }
```

### Anexo H. Interceptores Axios completos

#### H.1. `tenant.ts`

```ts
import type { InternalAxiosRequestConfig } from 'axios'
import { useTenantStore } from '@gesprecon/ds/stores'

export function addTenantHeader(config: InternalAxiosRequestConfig): InternalAxiosRequestConfig {
  const tenant = useTenantStore.getState().tenant
  if (tenant?.id) {
    config.headers['X-Tenant-ID'] = tenant.id
  }
  return config
}
```

#### H.2. `correlation.ts`

```ts
import type { InternalAxiosRequestConfig } from 'axios'
import { v4 as uuid } from 'uuid'

const KEY = 'gesprecon.correlation_id'

export function getCorrelationId(): string {
  let id = sessionStorage.getItem(KEY)
  if (!id) {
    id = uuid()
    sessionStorage.setItem(KEY, id)
  }
  return id
}

export function addCorrelationId(config: InternalAxiosRequestConfig): InternalAxiosRequestConfig {
  config.headers['X-Correlation-ID'] = getCorrelationId()
  return config
}

export function resetCorrelationId(): void {
  sessionStorage.removeItem(KEY)
}
```

#### H.3. `trace.ts` (W3C TraceContext)

```ts
import type { InternalAxiosRequestConfig } from 'axios'

function rand(n: number): string {
  const arr = new Uint8Array(n)
  crypto.getRandomValues(arr)
  return Array.from(arr).map(b => b.toString(16).padStart(2, '0')).join('')
}

function genTraceparent(): string {
  // version-traceid(16 bytes)-spanid(8 bytes)-flags
  return `00-${rand(16)}-${rand(8)}-01`
}

export function addTraceContext(config: InternalAxiosRequestConfig): InternalAxiosRequestConfig {
  if (!config.headers['traceparent']) {
    config.headers['traceparent'] = genTraceparent()
  }
  return config
}
```

#### H.4. `proactive-refresh.ts`

```ts
import type { InternalAxiosRequestConfig } from 'axios'
import axios from 'axios'

const PROACTIVE_WINDOW_MS = 60_000
const EXPIRY_KEY = 'gesprecon.token_expiry'

let refreshInFlight: Promise<void> | null = null

async function refreshTokenSingleton(): Promise<void> {
  if (refreshInFlight) return refreshInFlight
  refreshInFlight = (async () => {
    try {
      await axios.post(`${import.meta.env.VITE_API_URL}/v1/auth/refresh`, null, {
        withCredentials: true,
      })
      const ttlMs = 15 * 60 * 1000
      localStorage.setItem(EXPIRY_KEY, String(Date.now() + ttlMs))
    } finally {
      refreshInFlight = null
    }
  })()
  return refreshInFlight
}

export async function proactiveRefresh(
  config: InternalAxiosRequestConfig,
): Promise<InternalAxiosRequestConfig> {
  if (config.url?.includes('/auth/')) return config

  const expiryStr = localStorage.getItem(EXPIRY_KEY)
  if (!expiryStr) return config

  const timeUntilExpiry = parseInt(expiryStr) - Date.now()
  if (timeUntilExpiry < PROACTIVE_WINDOW_MS) {
    try {
      await refreshTokenSingleton()
    } catch {
      // dejar que el response interceptor maneje el 401
    }
  }
  return config
}
```

#### H.5. `refresh-queue.ts`

```ts
import { api } from '../axios'
import type { AxiosError, AxiosRequestConfig } from 'axios'

let isRefreshing = false
let pendingQueue: Array<() => void> = []

let consecutiveRefreshFailures = 0
const MAX_REFRESH_FAILURES = 3

export async function handle401WithRefresh(error: AxiosError) {
  if (error.response?.status !== 401) return Promise.reject(error)
  const original = error.config as AxiosRequestConfig | undefined
  if (!original || original.url?.includes('/auth/')) {
    return Promise.reject(error)
  }

  if (isRefreshing) {
    return new Promise((resolve, reject) => {
      pendingQueue.push(() => {
        api.request(original).then(resolve).catch(reject)
      })
    })
  }

  isRefreshing = true
  try {
    await api.post('/v1/auth/refresh')
    consecutiveRefreshFailures = 0
    pendingQueue.forEach(cb => cb())
    pendingQueue = []
    return await api.request(original)
  } catch (refreshError) {
    consecutiveRefreshFailures += 1
    pendingQueue = []
    if (consecutiveRefreshFailures >= MAX_REFRESH_FAILURES) {
      redirectToLogin()
    }
    return Promise.reject(refreshError)
  } finally {
    isRefreshing = false
  }
}

function redirectToLogin() {
  const returnTo = encodeURIComponent(window.location.href)
  const tenantSlug = window.location.hostname.split('.')[0]
  window.location.href =
    `https://iam.${tenantSlug}.gesprecon.local/login?return_to=${returnTo}`
}
```

#### H.6. `error-mapping.ts`

```ts
import type { AxiosError } from 'axios'
import type { ProblemDetails } from '@gesprecon/ds/types'

const STATUS_TITLES: Record<number, string> = {
  400: 'Datos inválidos',
  401: 'Sesión inválida',
  403: 'Sin permiso',
  404: 'Recurso no encontrado',
  409: 'Conflicto',
  422: 'Operación no permitida',
  429: 'Demasiadas solicitudes',
  500: 'Error interno del servidor',
  502: 'Servicio no disponible',
  503: 'Servicio en mantenimiento',
  504: 'Tiempo de espera agotado',
}

export function mapToProblemDetails(error: AxiosError) {
  const data = error.response?.data as Partial<ProblemDetails> | undefined
  const status = error.response?.status ?? 0
  const correlationId = (error.config?.headers?.['X-Correlation-ID'] as string | undefined) ?? ''

  const problem: ProblemDetails = {
    type: data?.type ?? 'about:blank',
    title: data?.title ?? (STATUS_TITLES[status] ?? 'Error desconocido'),
    status,
    detail: data?.detail ?? error.message,
    instance: data?.instance,
    errors: data?.errors,
    correlation_id: data?.correlation_id ?? correlationId,
  }

  return Promise.reject(problem)
}
```

### Anexo I. Matriz de compatibilidad `<servicio>-ui` × `@gesprecon/ds`

Tabla mantenida en `docs/COMPATIBILITY_MATRIX.md` del repo `gesprecon-infra` (referencia aquí; fuente de verdad en `gesprecon-infra`).

Ejemplo de matriz para la línea estable en producción al cierre de F-Frontend.6:

| `<servicio>-ui` | Versión productiva | Rango `@gesprecon/ds` compatible | Notas |
|-----------------|--------------------|---------------------------------|-------|
| `comercial-ui` | `v2.4.1` | `^2.5.0` (probado contra `2.5.0` – `2.7.x`) | Bug conocido con `^3.0` (uso de prop deprecada) |
| `dian-ui` | `v1.2.0` | `^2.6.0` | Requiere `DataTable` v2.6+ por columna sticky |
| `contabilidad-ui` | `v3.0.2` | `^2.7.0` | Adoptó MetricCard refactorizado |
| `presupuesto-ui` | `v2.8.0` | `^2.7.0` | Idem |
| `nomina-ui` | `v2.1.5` | `^2.6.0` | Migración pendiente a `^2.7` |

**Reglas de la matriz:**

1. Cada bump MAJOR del DS exige actualizar la matriz con plan de migración por UI.
2. Una UI que necesite un feature de un MAJOR superior al rango actual debe bumpear su rango y validar en CI.
3. Conflictos entre UIs (UI A necesita DS v3.0, UI B sólo soporta v2.x) se resuelven con esfuerzo de migración prioritario por el equipo de B.

### Anexo J. Glosario adicional (Fases 6-8)

| Término | Definición |
|---------|------------|
| **Strangler fig** | Patrón de migración incremental: el sistema nuevo crece junto al viejo hasta reemplazarlo del todo. F-Frontend aplica el patrón a SPAs. |
| **Cutover** | Momento del cambio de tráfico real del sistema viejo al nuevo. |
| **Blue-green** | Estrategia de deploy con dos versiones del mismo servicio corriendo en paralelo (blue=estable, green=candidata); Traefik decide cuál sirve. |
| **In-place deploy** | Reemplazo directo del contenedor por una nueva versión, sin paralelo. Apropiado para PATCH y hotfix. |
| **Canary header-based** | Sub-grupo de usuarios reciben la versión nueva basado en cookie/header (no por porcentaje). Permite validar con grupo controlado. |
| **Weight progresivo** | Estrategia de cutover donde Traefik enruta un porcentaje creciente al sistema nuevo (10 → 25 → 50 → 80 → 100). |
| **Sustained check** | Período tras un deploy en el que se monitorean métricas activamente; si verde, el deploy se declara exitoso. |
| **Quality gate** | Conjunto de chequeos automáticos en CI que deben pasar antes de tagear un release. |
| **Promote** | Acción de marcar una versión candidata como estable (green → blue, weight 100 %). |
| **Rollback inmediato** | Reversión disparada automáticamente por watchdog sobre métricas; tiempo objetivo < 60 s. |
| **Rollback parcial** | Reversión manual de un solo `<servicio>-ui` cuando otros siguen sanos. |
| **Rollback completo** | Reversión coordinada de varias UIs o del programa F-Frontend entero (extremo). |
| **Failed release** | Tag de release que fue retirado por rollback; permanece en GHCR con label `failed-deploy=true`. |
| **Postmortem** | Documento corto post-incidente con línea de tiempo, causa raíz, mitigación, lecciones. Obligatorio dentro de 24 h. |
| **Watchdog** | Servicio (parte de `observability-service`) que monitorea métricas y dispara rollback automático al detectar umbrales rojos. |
| **Migration guide** | Documento publicado con cada MAJOR del DS o de una UI; describe cómo adaptar el código consumidor. |
| **Deprecation period** | Período (1 ciclo MINOR mínimo) durante el cual una API o componente queda marcada `@deprecated` antes de removerse en un MAJOR. |

### Anexo K. Checklist final de paridad con F8

| F8 sección | F-Frontend equivalente | Estado |
|------------|------------------------|--------|
| §0 Resumen ejecutivo | §0 Resumen ejecutivo | ✅ Fase 1 |
| §1 Contexto y motivación | §1 Contexto y motivación | ✅ Fase 1 |
| §2 Bounded Contexts y servicios | §3 Bounded contexts de UI | ✅ Fase 2 |
| §3 Contratos de eventos v1 | §4 Design system formal (`@gesprecon/ds`) — contrato visual cross-UI | ✅ Fase 3 |
| §4 APIs REST | §5 Clientes HTTP por servicio | ✅ Fase 4 |
| §5 Modelo de datos por servicio | §6 Estado y caché por dominio | ✅ Fase 5 |
| §6 Outbox + dispatcher | (no aplica a UI; eventos consumidos vía polling) | n/a |
| §7 Comunicación REST síncrona | §5 Clientes HTTP (cubierto) | ✅ |
| §8 Estrategia de migración (strangler) | §7 Estrategia de cutover monolito → SPAs | ✅ Fase 6 |
| §9 Infraestructura | §13 Despliegue (heredado v0.1.0) | ✅ |
| §10 CI/CD | §12 CI/CD del frontend (heredado v0.1.0) | ✅ |
| §11 Observabilidad | §11 Observabilidad del frontend (heredado v0.1.0) | ✅ |
| §12 Seguridad | §9 Seguridad frontend (heredado v0.1.0) | ✅ |
| §13 Riesgos y mitigaciones | §16 Riesgos y mitigaciones (heredado v0.1.0) | ✅ |
| §14 Plan de despliegue | §17 Plan de despliegue por release | ✅ Fase 7 |
| §15 Plan de rollback | §18 Plan de rollback | ✅ Fase 8 |
| Anexo A schemas JSON | (n/a — F-Frontend no define eventos propios) | n/a |
| Anexo B OpenAPI por servicio | Anexo F OpenAPI cliente derivado | ✅ Fase 9 |
| Anexo C diagramas C4 | Anexo E Diagramas C4 ASCII | ✅ Fase 9 |
| Anexo D glosario | Anexo C Glosario (v0.1.0) + Anexo J Glosario adicional | ✅ |

---

> **Documento F-Frontend completo a paridad con F8.**
>
> Cubre ~7000 líneas en 20 secciones + 11 anexos. Versión actual v1.0.0-rc.1.
> Próximos pasos sugeridos (fuera del documento maestro):
>
> 1. Revisión por Eduardo + ajustes finales.
> 2. Bump a `v1.0.0` cuando se cierre la revisión.
> 3. Crear repo `gesprecon-ds` y publicar `@gesprecon/ds@1.0.0` (F-Frontend.0).
> 4. Aplicar plantilla del Anexo A.1 al primer `<servicio>-ui` a extraer (comercial → F-Frontend.1).
> 5. Coordinar con F8.2 para arranque de `dian-ui` en paralelo.
