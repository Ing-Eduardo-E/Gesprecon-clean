# F8 — Arquitectura de Microservicios: diseño, contratos, eventos, migración y despliegue

> **Versión:** 0.1.0 (borrador)
> **Fecha de creación:** 2026-05-18
> **Última actualización:** 2026-05-18
> **Estado:** ✅ Borrador completo — secciones 0–15 redactadas + Anexos A, B, C y D redactados
> **Autor IA:** Claude Opus 4.7 (1M)
> **Owner humano:** Eduardo
> **Audiencia:** equipo de desarrollo Gesprecon + cualquier IA que retome el trabajo
> **Ubicación canónica:** `docs/F8_ARQUITECTURA_MICROSERVICIOS.md`
> **Documentos relacionados:**
> - `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md` (plan padre de separación)
> - `CLAUDE.md` (convenciones y reglas obligatorias del codebase)
> - Auditorías F4.1 a F4.11 (estado del módulo Nómina)
>
> **Decisiones de stack fijadas antes de redactar este documento:**
> - Broker de mensajería: **RabbitMQ**
> - Bases de datos: **una instancia PostgreSQL física por servicio**
> - Comunicación: **eventos asíncronos como default + REST puntual para queries**
> - Despliegue: **Docker Compose + Traefik en VPS**

---

## 0. Resumen ejecutivo

### 0.1. Qué propone F8

F8 extrae del monolito Gesprecon el **dominio financiero-laboral completo** y lo convierte en cinco microservicios independientes, cada uno con base de datos propia, ciclo de vida de despliegue propio y contrato de comunicación explícito:

1. **`nomina-service`** — cálculo, revisión, aprobación, pago y liquidación de nómina (DDD del módulo `apps/nomina`).
2. **`presupuesto-service`** — ciclo CDP → RP → OP → PP, rubros, vigencias y modificaciones (DDD del módulo `apps/presupuestal`).
3. **`contabilidad-service`** — comprobantes, libros, cierres NICSP/CGN (DDD del módulo `apps/contabilidad`).
4. **`dian-service`** — emisión y envío de nómina electrónica DIAN vía SOAP/XML firmado (responsabilidad actualmente embebida en `apps/nomina/dian/`).
5. **`eventos-service`** — dispatcher central del patrón outbox, encargado de leer las tablas `domain_events` de los servicios productores y publicar a RabbitMQ con garantías de entrega.

Estos servicios se comunican preferentemente vía **eventos de dominio v1** (10 eventos definidos en §3) y, de forma puntual, vía **REST autenticado con service tokens** para queries de lectura que no toleran consistencia eventual.

### 0.2. Por qué ahora

El módulo Nómina cerró la fase F4 con la siguiente foto:

- 1.198 tests en verde (cobertura crítica sobre cálculo, prestaciones, eventos, reportes y DIAN).
- Auditoría completa F4.1 a F4.11 (seguridad, multi-tenant, IDOR, concurrencia, Decimal, XML/SOAP endurecido).
- Patrón **outbox ya implementado** en el monolito (tablas `domain_events`) — F4.9 dejó publicación de eventos lista para ser drenada por un dispatcher externo.
- Integraciones internas estabilizadas con Presupuesto (CDP/RP automáticos), Contabilidad (comprobantes Egreso y PILA) y DIAN.

Esta estabilidad es la **precondición** para extraer sin riesgo. Antes de F4.x no había tests suficientes para garantizar paridad funcional tras la separación; ahora sí los hay.

### 0.3. Plan de fases (alto nivel)

| Fase | Servicio extraído | Riesgo | Duración estimada |
|------|-------------------|--------|-------------------|
| F8.0 | Preparación: red de seguridad E2E, snapshot del monolito, infra base (RabbitMQ, Traefik, registry) | Bajo | 1 semana |
| F8.1 | `eventos-service` (dispatcher del outbox ya existente) | Bajo | 1 semana |
| F8.2 | `dian-service` (acoplamiento bajo con monolito) | Medio | 2 semanas |
| F8.3 | `contabilidad-service` | Medio-alto | 3 semanas |
| F8.4 | `presupuesto-service` | Alto | 3-4 semanas |
| F8.5 | `nomina-service` (último, mayor tamaño) | Alto | 4 semanas |

**Duración total estimada:** 14 a 16 semanas calendario, asumiendo un único desarrollador a tiempo parcial y ventanas de despliegue controladas.

El orden es deliberado: se extraen primero los servicios con menor acoplamiento al estado del monolito (eventos, DIAN) y se deja Nómina al final, cuando el resto de servicios ya son productores/consumidores estables. Esto reduce la cantidad de **anti-corruption layers** simultáneas activas.

### 0.4. Riesgos top-3

1. **Consistencia eventual entre Presupuesto y Nómina.** Hoy son una sola transacción Django; al separarlos, una nómina aprobada genera un evento que presupuesto debe consumir para crear el CDP/RP. Mitigación: outbox con idempotencia, reconciliación nocturna y dashboard de eventos en flight.
2. **Pérdida de eventos en cutover.** Cualquier evento publicado por el monolito durante la ventana de migración que no llegue al nuevo servicio compromete el cierre contable. Mitigación: doble escritura temporal (monolito + servicio nuevo) durante una ventana fija con reconciliación al final.
3. **Costos operativos del split.** Pasar de un proceso a seis (cinco servicios + RabbitMQ) multiplica imágenes Docker, pipelines, backups y observabilidad. Mitigación: Docker Compose + Traefik en un único VPS dimensionado, registry privado, scripts de backup unificados.

### 0.5. ROI esperado

- **Despliegue independiente:** una corrección en cálculo DIAN deja de requerir desplegar el monolito completo. Tiempo medio de despliegue por servicio < 5 min vs ~20 min del monolito actual.
- **Aislamiento de fallos:** un cuelgue del cliente SOAP DIAN no degrada el módulo de Presupuesto.
- **Escalado dirigido:** cierres masivos de nómina pueden escalar horizontalmente solo `nomina-service` sin tocar contabilidad.
- **Habilita el plan maestro:** F8 deja en pie la mitad del plan de separación modular (`MASTER_PLAN_SEPARACION_MODULAR.md`) — el resto de fases (comercial, contratación, beneficiarios) reutilizan la infraestructura de eventos, gateway y observabilidad puesta aquí.

### 0.6. Fecha objetivo

Inicio de F8.0: **2026-05-19**.
Cierre de F8.5 (Nómina extraída y monolito sin lógica de cálculo de nómina): **2026-09-08** (16 semanas).
Fechas intermedias se publican al final de cada fase como hitos en la bitácora del documento.

### 0.7. Lo que F8 NO incluye

- Reescritura del frontend. El frontend sigue consumiendo el mismo gateway, que enruta a los servicios nuevos sin cambios de contrato externo.
- Migración de los módulos no financieros (comercial, contratación, beneficiarios, viáticos). Esos son fases posteriores.
- Cambio de modelo multi-tenant (sigue siendo row-level por `tenant_id`).
- Reemplazo de PostgreSQL, Django o React.
- Implementación de event sourcing puro o CQRS read models. Se usan eventos de dominio para integración, no como fuente de verdad.

---

## 1. Contexto y motivación

### 1.1. Estado actual del monolito

Gesprecon es hoy un monolito Django modular con quince apps internas (ver inventario en `CLAUDE.md` §"Estructura del proyecto" y en `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md` §1.2). Para efectos de F8 interesan cinco zonas:

| App Django | Modelos | Estado funcional | Estado de auditoría |
|------------|---------|------------------|---------------------|
| `apps/nomina` | ~160 | Producción | F4.1 a F4.11 cerradas |
| `apps/presupuestal` | ~90 | Producción | Auditada y endurecida (saldos con `select_for_update`, vigencia CERRADA bloqueada, Decimal en todos los cálculos) |
| `apps/contabilidad` | ~83 | Producción | Auditada (NICSP/CGN, comprobantes, libros) |
| `apps/nomina/dian` (submódulo) | (incluido en nómina) | Producción | XML/SOAP endurecido con `lxml.etree` y parser anti-XXE |
| `apps/comun` (outbox) | tabla `domain_events` añadida en F4.9 | Producción | Drenado actualmente in-process |

El monolito mantiene las siguientes características que F8 debe preservar:

- **Multi-tenant row-level** por `empresa_id` (en F8 se renombra a `tenant_id` para alinearse con el plan maestro, pero la semántica no cambia).
- **Validación de vigencia fiscal CERRADA** antes de crear cualquier documento financiero (Decreto 111/1996 Art. 84).
- **Cálculos monetarios en `Decimal`** con `quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)`.
- **Auditoría completa** de quién creó/modificó cada documento, conservada por servicio.
- **Patrón anti-IDOR** en cada query (filtrar `tenant_id` antes de leer por ID).
- **Festivos colombianos y días hábiles** (`apps/comun/utils/festivos_colombianos.py`) como librería pura sin estado.

Todas estas reglas, declaradas en `CLAUDE.md`, son **invariantes** que cada microservicio nuevo debe respetar individualmente.

### 1.2. Integraciones internas actuales

El módulo Nómina hoy se comunica con el resto del monolito por tres caminos:

1. **Llamadas Python directas (in-process)** a use cases y repositorios de Presupuesto y Contabilidad. Estas llamadas son síncronas y comparten transacción Django.
2. **Signals síncronos** (`presupuestal ↔ contabilidad`, `nomina → contabilidad`) que se disparan al cerrar periodos o expedir RPs.
3. **Tabla `domain_events` (outbox)** introducida en F4.9. Los eventos se escriben en la misma transacción que el cambio de estado y hoy se drenan por un job interno del monolito.

F8 sustituye los caminos 1 y 2 por **eventos de dominio publicados a RabbitMQ a través del nuevo `eventos-service`** y, donde sea estrictamente necesario, por **REST autenticado entre servicios**. La tabla `domain_events` se mantiene como mecanismo outbox local de cada servicio.

### 1.3. Drivers del split

Las razones para hacer F8 ahora, en este orden de prioridad:

1. **Despliegue independiente.** Cada corrección de cálculo DIAN o de un concepto de nómina hoy obliga a desplegar el monolito completo, lo que congela presupuesto, contabilidad y contratación durante la ventana. Separar permite ciclos de release por servicio.
2. **Aislamiento de fallos.** Un timeout del cliente SOAP DIAN, una migración pesada de contabilidad o un cuelgue de un job de nómina hoy pueden degradar todo el sistema. Con procesos separados, el blast radius se limita al servicio afectado.
3. **Escalado dirigido por dominio.** El pico de carga del cierre mensual (cálculo de nómina + generación de comprobantes) coexiste con la operación normal del resto. Hoy se escala el monolito completo o nada. F8 permite escalar horizontalmente solo los servicios bajo presión.
4. **Equipos y velocidad de cambio.** El dominio nómina + DIAN tiene una cadencia regulatoria propia (resoluciones DIAN, cambios de UVT, anexos técnicos). Con un servicio dedicado y propietario de su ciclo, se reducen los conflictos con cambios en presupuesto o contabilidad.
5. **Habilitar el plan maestro.** F8 deja construida la columna vertebral de infraestructura (RabbitMQ, Traefik, registry, observabilidad, patrón outbox→dispatcher) que el resto de fases del `MASTER_PLAN_SEPARACION_MODULAR.md` consume sin tener que reinventarla.
6. **Mejor narrativa de auditoría.** En el sector público colombiano, separar nómina, presupuesto y contabilidad en sistemas físicamente distintos es un patrón aceptado por entes de control. Reduce la superficie de auditoría por sistema.

### 1.4. Qué NO buscamos con F8

Para evitar sobre-arquitectura y mantener el alcance manejable, F8 explícitamente **no** persigue lo siguiente:

- **Microservicios por hype.** No se separa un servicio si la única motivación es "estar en microservicios". Cada uno de los cinco servicios definidos justifica su existencia por uno o más de los drivers anteriores.
- **Granularidad fina (un servicio por agregado).** No habrá un servicio por entidad ni por use case. Los cinco bounded contexts son lo suficientemente grandes para ser sostenibles por una sola persona en operaciones.
- **Event sourcing.** Los eventos de dominio son mecanismo de **integración**, no la fuente de verdad. Cada servicio sigue teniendo su modelo relacional clásico.
- **CQRS estricto.** No se duplican datos en read models proyectados desde eventos como patrón general. Donde se necesite una vista cruzada, se prefiere REST puntual al servicio dueño del dato.
- **Sagas distribuidas complejas.** Donde una operación necesita atomicidad cross-service (ej.: aprobar nómina y crear CDP/RP), se modela con **eventos + compensación explícita**, no con coreografías opacas.
- **Reescritura del lenguaje o el framework.** Todos los servicios siguen siendo Django + DRF. Esto reduce el riesgo y mantiene la curva de aprendizaje en cero.
- **Multi-región o multi-cloud.** F8 asume un único VPS bien dimensionado. La separación lógica no implica separación geográfica.
- **Reescritura del frontend.** El frontend sigue siendo el mismo bundle React; lo único que cambia para él es el gateway que enruta cada `/api/v1/<recurso>/` al servicio correcto.

### 1.5. Precondiciones cumplidas

F8 solo es viable porque las siguientes precondiciones ya están en pie:

- Auditoría completa del módulo Nómina (F4.1 a F4.11).
- 1.198 tests automatizados que protegen el cálculo y los flujos críticos.
- Patrón outbox implementado y en uso (`domain_events` poblada con ≥10 tipos de eventos).
- Integraciones internas (Nómina → Presupuesto, Nómina → Contabilidad, Nómina → DIAN) con contratos claros documentados en `CLAUDE.md`.
- Decisiones de stack tomadas y registradas en el preámbulo de este documento.
- Master plan de separación modular (`MASTER_PLAN_SEPARACION_MODULAR.md`) con inventario de FKs cross-app y mapa de acoplamientos.

### 1.6. Precondiciones aún pendientes

Estas se cubren en la fase F8.0 (preparación), antes de mover el primer servicio:

- Suite de tests E2E que ejerza el flujo nómina-completa (cálculo → aprobación → CDP/RP → comprobantes → DIAN) como red de seguridad durante la migración.
- Snapshot reproducible del monolito (rama `f8/snapshot-pre-split`, base de datos de referencia, fixtures).
- Infraestructura base montada en VPS: RabbitMQ con management UI, Traefik con TLS, registry privado para imágenes Docker, agregador de logs.
- Convenciones documentadas de versionado de eventos, naming de queues y exchanges, y formato de service tokens.

Estos puntos se desarrollan a detalle en §8 (Estrategia de migración) y §9 (Infraestructura) — no en esta sección.

---

## 2. Bounded Contexts y servicios

Esta sección define los cinco microservicios del alcance F8 como **bounded contexts** (en el sentido DDD): unidades autónomas con un lenguaje ubicuo propio, responsabilidad única, modelo de datos exclusivo y contratos de comunicación explícitos. Los detalles internos de cada servicio (modelo de datos, contratos completos de eventos, OpenAPI) se desarrollan en §3, §4 y §5; aquí se fijan los límites.

### 2.1. Principios de delimitación aplicados

Antes de listar los servicios, se enuncian las reglas con las que se trazó la frontera entre cada uno. Estas reglas aplican también para cualquier servicio futuro del plan maestro.

1. **Un agregado vive en un único servicio.** Si una entidad cambia de estado solo dentro de un servicio, ese servicio es su dueño exclusivo. Nadie más escribe en sus tablas.
2. **Sin FK cross-service.** Lo que en el monolito era una `ForeignKey` entre apps se reemplaza por un identificador lógico (`UUID` o código de negocio) y, cuando se necesita el detalle, por una llamada REST puntual al servicio dueño o por una proyección local construida desde eventos.
3. **Multi-tenant por servicio.** Cada servicio posee su propia copia de la columna `tenant_id` en cada tabla. El filtrado por tenant es responsabilidad de cada servicio y nunca se delega.
4. **Las reglas de dominio viven con el dueño.** Por ejemplo, la validación de vigencia `CERRADA` (Decreto 111/1996 Art. 84) la aplica `presupuesto-service` en sus endpoints y eventos consumidos; ningún otro servicio la replica.
5. **Los servicios consumen eventos para reaccionar, no para tener réplica completa de datos.** Las proyecciones locales se limitan al mínimo necesario para resolver consultas operativas (ej.: `nomina-service` puede mantener un cache de "rubros vigentes por tenant", no la tabla completa de `RubroPresupuestal`).
6. **Tamaño manejable.** Cada servicio debe ser sostenible por una sola persona en operaciones (despliegue, debugging, migraciones). Si un servicio crece a tres equipos, se evalúa subdividirlo; mientras tanto, no se anticipa.

### 2.2. Mapa global de los servicios F8

Los cinco servicios y su responsabilidad de una línea:

| # | Servicio | Responsabilidad única | Origen monolito |
|---|----------|----------------------|-----------------|
| 1 | `nomina-service` | Calcular, revisar, aprobar, pagar y liquidar nóminas | `apps/nomina` (excepto `dian/`) |
| 2 | `presupuesto-service` | Gestionar el ciclo CDP → RP → OP → PP, rubros, vigencias y modificaciones | `apps/presupuestal` |
| 3 | `contabilidad-service` | Generar comprobantes, llevar libros y ejecutar cierres NICSP/CGN | `apps/contabilidad` |
| 4 | `dian-service` | Generar y enviar nómina electrónica DIAN (SOAP/XML firmado) | `apps/nomina/dian/` |
| 5 | `eventos-service` | Dispatcher de outbox, audit log de eventos, DLQ y plano de control para replay | (nuevo, no existía en monolito) |

Servicios **fuera del alcance de F8** pero referenciados por los anteriores (extraídos en otras fases del plan maestro y consumidos vía API):

- `iam-service` — autenticación de usuarios humanos, emisión y rotación de JWT, gestión de roles y permisos.
- `core-platform` — `Empresa`/tenant, `VigenciaFiscal`, festivos, ubicaciones, parámetros del sistema.

Estos dos servicios se asumen disponibles en producción antes de iniciar F8.2. Si no lo están, F8.0 incluye stubs mínimos que cubren las llamadas estrictamente necesarias para la migración (ver §8).

### 2.3. Diagrama de dependencias (ASCII)

Flujo de comunicación en estado objetivo (post-F8.5). Flechas continuas `──>` representan REST síncrono; flechas con `=▶` representan eventos asíncronos vía RabbitMQ.

```
                                ┌──────────────────────┐
                                │       Frontend       │
                                │   (React + Vite)     │
                                └──────────┬───────────┘
                                           │ HTTPS
                                           ▼
                                ┌──────────────────────┐
                                │       Traefik        │
                                │  gateway + TLS + RL  │
                                └──┬───────────────────┘
                                   │ enruta /api/v1/...
       ┌───────────────────┬───────┼──────────────┬───────────────┐
       │                   │       │              │               │
       ▼                   ▼       ▼              ▼               ▼
 ┌───────────┐      ┌───────────┐ ┌─────────────┐ ┌──────────┐ ┌──────────┐
 │  nomina-  │      │ presupto- │ │ contabilidad│ │  dian-   │ │  iam +   │
 │  service  │◄────►│  service  │ │   service   │ │ service  │ │   core   │
 └─────┬─────┘ REST └─────┬─────┘ └──────┬──────┘ └────┬─────┘ │ (fuera   │
       │                  │              │             │       │   F8)    │
       │                  │              │             │       └──────────┘
       │  outbox          │  outbox      │  outbox     │  outbox
       ▼                  ▼              ▼             ▼
 ┌──────────────────────────────────────────────────────────────┐
 │                       RabbitMQ                                │
 │   exchanges: nomina.events (topic)                            │
 │   queues:  per-consumer + DLQ                                 │
 └────┬──────────────────────────────────────────────────────────┘
      │ todos eventos
      ▼
 ┌──────────────┐
 │  eventos-    │   audit log + DLQ + replay API
 │  service     │   (subscribe-all + control plane)
 └──────┬───────┘
        │
        ▼
   ┌────────┐
   │   PG   │ (event audit store, retención 1 año)
   └────────┘
```

Notas del diagrama:

- Cada servicio tiene su propia base PostgreSQL **no representada** en este diagrama por economía; ver §5 para el detalle.
- El cuadro "iam + core" agrupa dos servicios externos al alcance F8 sin ampliar su detalle aquí.
- Las flechas REST son **opcionales**: el default es comunicación por evento; el REST solo aparece donde §4 lo justifica.
- `eventos-service` no es un broker. RabbitMQ es el broker. `eventos-service` es el **dispatcher** (lee outbox) y el **plano de control** (audit, DLQ, replay). El detalle del split entre poller en cada servicio versus dispatcher central se cierra en §6.

### 2.4. `nomina-service`

#### Responsabilidad única

Dueño exclusivo del cálculo, ciclo de aprobación y pago de la nómina, incluyendo nóminas periódicas (mensuales, quincenales), liquidaciones definitivas, prestaciones sociales (prima, cesantías, intereses, vacaciones) y retroactivos.

#### Aggregates dueños

- `PeriodoNomina` (raíz): periodo de cálculo con estado (`BORRADOR`, `CALCULADO`, `REVISADO`, `APROBADO`, `PAGADO`, `ANULADO`).
- `LiquidacionPeriodo`: detalle por empleado de un periodo.
- `Empleado` (proyección + datos laborales propios del dominio nómina): contrato, salario, fechas de ingreso/retiro, novedades.
- `ConceptoNomina`: catálogo de conceptos (DEVENGO, DEDUCCION, APORTE_PATRONAL, PROVISION).
- `Novedad`: incapacidad, licencia, horas extras, comisión.
- `PrestacionGenerada`: cálculo de prima, cesantías, intereses, vacaciones, liquidación definitiva.
- `Retroactivo`: ajuste por cambio salarial o corrección.
- `Desprendible`: documento generado por liquidación.

Notas sobre `Empleado`: la información puramente laboral (salario, contrato, dependencia organizacional para nómina) es dueña de este servicio. Lo que es información de "persona" como tercero/beneficiario (identificación, datos bancarios universales) puede ser propiedad de `beneficiarios-service` cuando se extraiga en fases posteriores; durante F8 se mantiene también en `nomina-service` y se reconcilia más tarde.

#### Eventos que publica

| Evento | Cuándo | Granularidad |
|--------|--------|--------------|
| `nomina.calculada.v1` | Al terminar el cálculo de un periodo (`CALCULADO`) | Uno por periodo por tenant |
| `nomina.revisada.v1` | Al pasar de `CALCULADO` a `REVISADO` | Uno por periodo |
| `nomina.aprobada.v1` | Al pasar de `REVISADO` a `APROBADO` | Uno por periodo |
| `nomina.pagada.v1` | Al pasar de `APROBADO` a `PAGADO` | Uno por periodo |
| `nomina.retroactivo_generado.v1` | Al generar un retroactivo | Uno por retroactivo |
| `nomina.prestaciones_generadas.v1` | Al cerrar un cálculo de prestaciones | Uno por lote de prestaciones |

Los payloads detallados se especifican en §3.

#### Eventos que consume

| Evento | Acción al recibir |
|--------|-------------------|
| `nomina.documentos_presupuestales_generados.v1` | Anota en el periodo la referencia al CDP/RP creado por `presupuesto-service` (estado interno + auditoría) |
| `nomina.comprobantes_contables_generados.v1` | Anota en el periodo la referencia al comprobante generado por `contabilidad-service` |
| `nomina.electronica_generada.v1` | Marca la nómina electrónica como "lista para envío" |
| `nomina.electronica_enviada.v1` | Marca la nómina electrónica como "aceptada/rechazada por DIAN" |

Todos los consumos son idempotentes (ver §6).

#### APIs REST públicas (consumidas por frontend)

Prefijo: `/api/v1/nomina/`

- `POST   /periodos/` — crear periodo en estado `BORRADOR`.
- `POST   /periodos/{id}/calcular/` — ejecuta cálculo, deja en `CALCULADO`, publica `nomina.calculada.v1`.
- `POST   /periodos/{id}/revisar/` — marca como `REVISADO`, publica `nomina.revisada.v1`.
- `POST   /periodos/{id}/aprobar/` — marca como `APROBADO`, publica `nomina.aprobada.v1`.
- `POST   /periodos/{id}/pagar/` — marca como `PAGADO`, publica `nomina.pagada.v1`.
- `POST   /periodos/{id}/anular/` — anula con motivo (compensación gestionada por servicios consumidores).
- `GET    /periodos/{id}/` — detalle del periodo.
- `GET    /periodos/{id}/liquidaciones/` — listado de liquidaciones por empleado.
- `GET    /periodos/{id}/desprendibles/{empleado_id}/` — PDF del desprendible.
- `GET    /periodos/{id}/reportes/{tipo}/` — reportes (resumen, libro de nómina, archivo PILA).
- CRUD de `/empleados/`, `/conceptos/`, `/novedades/`, `/prestaciones/`, `/retroactivos/`.

#### APIs REST internas (consumidas por otros servicios)

Prefijo: `/internal/v1/nomina/`. Requieren service token (ver §7 y §12).

- `GET /periodos/{id}/resumen/` — resumen ejecutivo del periodo (totales por concepto, totales por rubro), consumido por `presupuesto-service` y `contabilidad-service` durante la conciliación.
- `GET /empleados/{id}/` — datos laborales mínimos del empleado, consumido por `dian-service` para enriquecer el XML.

#### Dependencias hacia otros servicios

- `presupuesto-service` (REST puntual): consulta saldo de rubro antes de generar nómina, consulta estado de vigencia (`CERRADA` bloquea cálculo).
- `core-platform` (REST puntual): consulta tenant, parámetros de empresa, festivos (también disponible como librería estática).
- `iam-service` (REST puntual): validación del JWT del usuario humano que opera el frontend.
- RabbitMQ (AMQP): publica los seis eventos propios y se suscribe a los cuatro eventos de respuesta.

#### Anti-acoplamiento

- **No** escribe en tablas de presupuesto ni de contabilidad. La generación de CDP/RP/comprobante es disparada por evento y materializada por el servicio dueño.
- **No** consulta el XML DIAN generado; el resultado le llega vía `nomina.electronica_*`.
- **No** mantiene el catálogo de rubros presupuestales; solo guarda referencias por `rubro_codigo` y revalida via REST cuando es necesario.

---

### 2.5. `presupuesto-service`

#### Responsabilidad única

Dueño exclusivo del ciclo presupuestal CDP → RP → OP → PP, de los rubros y su saldo, y de las modificaciones presupuestales. Garante de las reglas del Decreto 111/1996 (incluida la validación de vigencia `CERRADA`).

#### Aggregates dueños

- `RubroPresupuestal`: nodo del catálogo presupuestal, con saldo (`presupuesto_inicial`, `modificaciones`, `presupuesto_actual`, `ejecutado`, `cdps_certificados`, `disponible`).
- `VigenciaFiscal`: año fiscal con estado (`ABIERTA`, `CERRADA`).
- `CDP` (Certificado Disponibilidad Presupuestal).
- `RP` (Registro Presupuestal).
- `OP` (Obligación Presupuestal).
- `PP` (Pago Presupuestal).
- `ModificacionPresupuestal`: traslados, adiciones, reducciones.

#### Eventos que publica

| Evento | Cuándo |
|--------|--------|
| `nomina.documentos_presupuestales_generados.v1` | Tras consumir `nomina.aprobada.v1` y crear los CDP/RP correspondientes a esa nómina |

Adicionalmente, `presupuesto-service` publica eventos propios del dominio presupuestal (`presupuesto.cdp.expedido.v1`, `presupuesto.rp.expedido.v1`, etc.), pero esos **no son parte del alcance contractual de F8** (que se centra en los 10 eventos `nomina.*` del flujo de nómina). Se mencionan aquí para completitud y se especificarán cuando se extraigan los servicios que los consumen.

#### Eventos que consume

| Evento | Acción al recibir |
|--------|-------------------|
| `nomina.aprobada.v1` | Crea CDP + RP por cada rubro afectado, dentro de una transacción local con `select_for_update` sobre el rubro; al terminar, publica `nomina.documentos_presupuestales_generados.v1` |
| `nomina.pagada.v1` | Crea OP + PP asociados al RP de la nómina |
| `nomina.retroactivo_generado.v1` | Genera CDP/RP/modificación según corresponda |
| `nomina.prestaciones_generadas.v1` | Crea CDP/RP de prestaciones |

Todos los consumos son idempotentes por `event_id` (ver §6) y validan vigencia `CERRADA` antes de actuar.

#### APIs REST públicas

Prefijo: `/api/v1/presupuesto/`

- CRUD de `/rubros/`, `/vigencias/`, `/cdps/`, `/rps/`, `/ops/`, `/pps/`, `/modificaciones/`.
- Acciones: `/cdps/{id}/certificar/`, `/cdps/{id}/anular/`, `/rps/{id}/expedir/`, `/rps/{id}/anular/`, etc.
- `GET /rubros/{id}/saldo/` — saldo actual.

#### APIs REST internas

Prefijo: `/internal/v1/presupuesto/`

- `GET /rubros/{id}/saldo/` — saldo en tiempo real para `nomina-service` antes de calcular.
- `GET /vigencias/{anio}/estado/` — `ABIERTA`/`CERRADA`, consumido por todos los productores antes de crear documentos.
- `GET /cdps/{id}/` y `GET /rps/{id}/` — consulta puntual usada por `contabilidad-service` y `nomina-service`.

#### Dependencias

- `core-platform`: tenant, vigencia (si `VigenciaFiscal` se mantuviera ahí; en F8 se asume que `presupuesto-service` es dueño de las vigencias y `core-platform` solo gestiona empresa).
- `iam-service`: validación de JWT.

#### Anti-acoplamiento

- No conoce conceptos de nómina ni de contabilidad. Solo conoce rubros y montos.
- No genera comprobantes contables. Eso es de `contabilidad-service`, disparado por sus propios eventos `presupuesto.*` (fuera del alcance F8).

---

### 2.6. `contabilidad-service`

#### Responsabilidad única

Dueño exclusivo de los comprobantes contables, libros (Diario, Mayor, Auxiliar), plan de cuentas, terceros contables y cierres NICSP/CGN. Genera los comprobantes derivados del flujo de nómina.

#### Aggregates dueños

- `PlanDeCuentas` (cuentas contables jerárquicas).
- `ComprobanteContable` con `DetalleComprobante` (asientos).
- `LibroDiario`, `LibroMayor`, `LibroAuxiliar`.
- `CierreContable` (mensual, anual).
- `TerceroContable` (proyección del beneficiario, mínima).

#### Eventos que publica

| Evento | Cuándo |
|--------|--------|
| `nomina.comprobantes_contables_generados.v1` | Tras consumir `nomina.pagada.v1` (egreso nómina) o `nomina.prestaciones_generadas.v1` (provisión) y crear los comprobantes correspondientes |

Como con `presupuesto-service`, publica además eventos `contabilidad.comprobante.*` fuera del alcance F8.

#### Eventos que consume

| Evento | Acción al recibir |
|--------|-------------------|
| `nomina.aprobada.v1` | (opcional) Provisión contable según política contable del tenant |
| `nomina.pagada.v1` | Crea comprobante de egreso nómina; publica `nomina.comprobantes_contables_generados.v1` |
| `nomina.prestaciones_generadas.v1` | Crea comprobante de provisión de prestaciones |
| `nomina.retroactivo_generado.v1` | Crea comprobante de ajuste |
| `nomina.documentos_presupuestales_generados.v1` | (opcional) Registra el RP en el libro mayor cuando aplique |

#### APIs REST públicas

Prefijo: `/api/v1/contabilidad/`

- CRUD de `/plan-cuentas/`, `/comprobantes/`, `/cierres/`.
- `GET /libros/diario/`, `/libros/mayor/`, `/libros/auxiliar/`.

#### APIs REST internas

Prefijo: `/internal/v1/contabilidad/`

- `GET /comprobantes/{id}/` — detalle del comprobante, consumido por `nomina-service` para mostrar referencia cruzada en el frontend.

#### Dependencias

- `core-platform`: tenant, periodos contables.
- `iam-service`: JWT.

#### Anti-acoplamiento

- No conoce conceptos de nómina ni reglas presupuestales; solo asientos contables y montos. Las "reglas de mapeo concepto-nómina → cuenta contable" se mantienen como tabla de parametrización dentro de `contabilidad-service` (semilla viene del monolito).

---

### 2.7. `dian-service`

#### Responsabilidad única

Dueño exclusivo de la integración con la DIAN para nómina electrónica: generación del XML normativo, firma digital, envío SOAP, recepción de respuestas (CUNE, errores), control de ambientes (PRUEBAS/PRODUCCION) y reintentos.

#### Aggregates dueños

- `NominaElectronica`: documento DIAN por periodo/empleado, con estados (`PENDIENTE`, `GENERADA`, `FIRMADA`, `ENVIADA`, `ACEPTADA`, `RECHAZADA`).
- `CertificadoDigital`: clave de firma por tenant (gestionado con cuidado, ver §12).
- `LogEnvioDIAN`: bitácora de envíos.
- `ConfiguracionDIAN`: ambiente, URL del servicio, credenciales.

#### Eventos que publica

| Evento | Cuándo |
|--------|--------|
| `nomina.electronica_generada.v1` | Tras generar el XML firmado, antes de enviar |
| `nomina.electronica_enviada.v1` | Tras envío SOAP exitoso o tras agotar reintentos con error definitivo |

#### Eventos que consume

| Evento | Acción al recibir |
|--------|-------------------|
| `nomina.aprobada.v1` | Encola la generación del XML; al terminar publica `nomina.electronica_generada.v1`, luego inicia envío y publica `nomina.electronica_enviada.v1` |
| `nomina.retroactivo_generado.v1` | Genera ajuste DIAN si la regulación lo requiere |

#### APIs REST públicas

Prefijo: `/api/v1/dian/`

- `GET    /nominas/` — lista de nóminas electrónicas con estado.
- `GET    /nominas/{id}/` — detalle.
- `GET    /nominas/{id}/xml/` — descarga XML firmado.
- `GET    /nominas/{id}/respuesta/` — descarga respuesta DIAN.
- `POST   /nominas/{id}/reintentar/` — re-envío manual tras fallo definitivo.
- CRUD parcial de `/configuracion/` (solo administradores del tenant).

#### APIs REST internas

Prefijo: `/internal/v1/dian/`

- `GET /nominas/?periodo_id={id}` — consulta cruzada usada por `nomina-service` para enriquecer el detalle de un periodo.

#### Dependencias

- `nomina-service` (REST puntual): obtiene datos laborales del empleado y resumen del periodo para construir el XML.
- `core-platform`: datos del tenant (NIT, razón social, dirección, código DANE).
- RabbitMQ.

#### Anti-acoplamiento

- No conoce el cálculo de nómina ni su estado de aprobación interno; reacciona solo a `nomina.aprobada.v1`.
- No mantiene copias de los conceptos; recibe el resumen consolidado por evento o REST.
- Los certificados digitales **nunca** salen del servicio; se acceden solo dentro de su proceso.

---

### 2.8. `eventos-service`

#### Responsabilidad única

Plano de control y observabilidad del flujo de eventos: garantiza la entrega del outbox de cada servicio productor a RabbitMQ, mantiene un audit log persistente de todos los eventos, gestiona la dead-letter queue (DLQ) y expone API de replay y monitoreo.

A diferencia de los otros cuatro, **no tiene dominio de negocio**. Es un servicio de plataforma.

#### Aggregates dueños

- `EventoAuditado`: copia inmutable de cada evento publicado, con metadatos de entrega.
- `IntentoFallido`: registro de fallos en consumo, vinculado a la DLQ.
- `ConfiguracionDispatcher`: parámetros de poller, batch size, backoff.

#### Eventos que publica

- **Operacionales** (no son eventos de dominio, no parte del alcance contractual F8):
  - `eventos.publicado.v1` — cada vez que un evento de dominio entra al broker (para métricas).
  - `eventos.dlq.v1` — cuando un evento entra a la DLQ.

#### Eventos que consume

- **Todos** los eventos de dominio del bus (`nomina.*`, etc.) para alimentar el audit log y la observabilidad. Es un consumer pasivo: lee, persiste, no actúa sobre el dominio.

#### APIs REST públicas

Ninguna. `eventos-service` no es consumido por el frontend.

#### APIs REST internas

Prefijo: `/internal/v1/eventos/`. Restringido por service token y por rol de superadmin.

- `GET    /audit/?event_type=&tenant_id=&from=&to=` — consulta del audit log.
- `GET    /queue/{name}/stats/` — métricas de cola (profundidad, edad del más antiguo).
- `GET    /dlq/?service=` — listado de eventos en DLQ.
- `POST   /dlq/{event_id}/replay/` — reinyección controlada de un evento fallido.
- `GET    /health/` — salud del dispatcher y conexión RabbitMQ.

#### Dependencias

- RabbitMQ (todos los exchanges y queues).
- Acceso de lectura a las tablas `domain_events` de los servicios productores (modo a definir en §6; la opción preferida es **poller en cada servicio + bus**, lo que reduce este acceso a cero y deja a `eventos-service` como consumer puro del bus).
- PostgreSQL propio (audit store).

#### Anti-acoplamiento

- No conoce semántica de los eventos más allá del esquema base (`event_id`, `event_type`, `version`, `occurred_at`, `tenant_id`, `payload`).
- No transforma payloads.
- No es punto único de fallo para la operación: si `eventos-service` cae, los eventos siguen fluyendo entre productores y consumidores; solo se detiene el audit y el replay. Esta propiedad es deseada y se documenta en §11 (observabilidad) y §13 (riesgos).

---

### 2.9. Tabla resumen de propiedad de entidades

Esta tabla cristaliza el principio "un agregado, un servicio". Solo aparece la entidad raíz (los detalles y value objects siguen al agregado raíz).

| Entidad | Servicio dueño | Notas |
|---------|----------------|-------|
| `PeriodoNomina`, `Liquidacion`, `Novedad`, `ConceptoNomina`, `Empleado`, `Prestacion`, `Retroactivo`, `Desprendible` | `nomina-service` | `Empleado` puede migrar parcialmente a `beneficiarios-service` en fases posteriores. |
| `RubroPresupuestal`, `VigenciaFiscal`, `CDP`, `RP`, `OP`, `PP`, `ModificacionPresupuestal` | `presupuesto-service` | `VigenciaFiscal` se mantiene aquí (no en `core-platform`) en alcance F8. |
| `PlanDeCuentas`, `ComprobanteContable`, `LibroDiario`, `LibroMayor`, `LibroAuxiliar`, `CierreContable`, `TerceroContable` | `contabilidad-service` | `TerceroContable` es proyección mínima; el maestro lo tendrá `beneficiarios-service`. |
| `NominaElectronica`, `CertificadoDigital`, `LogEnvioDIAN`, `ConfiguracionDIAN` | `dian-service` | Certificados gestionados como secretos. |
| `EventoAuditado`, `IntentoFallido`, `ConfiguracionDispatcher` | `eventos-service` | Sin equivalente en monolito. |
| `Empresa`, `Tenant`, `Festivos`, `Ubicacion`, `Parametros` | `core-platform` (fuera F8) | Asumido disponible. |
| `Usuario`, `Rol`, `Permiso`, `TokenRecuperacion` | `iam-service` (fuera F8) | Asumido disponible. |

### 2.10. Tabla resumen de eventos por servicio

| Servicio | Publica | Consume |
|----------|---------|---------|
| `nomina-service` | `nomina.calculada.v1`, `nomina.revisada.v1`, `nomina.aprobada.v1`, `nomina.pagada.v1`, `nomina.retroactivo_generado.v1`, `nomina.prestaciones_generadas.v1` | `nomina.documentos_presupuestales_generados.v1`, `nomina.comprobantes_contables_generados.v1`, `nomina.electronica_generada.v1`, `nomina.electronica_enviada.v1` |
| `presupuesto-service` | `nomina.documentos_presupuestales_generados.v1` | `nomina.aprobada.v1`, `nomina.pagada.v1`, `nomina.retroactivo_generado.v1`, `nomina.prestaciones_generadas.v1` |
| `contabilidad-service` | `nomina.comprobantes_contables_generados.v1` | `nomina.aprobada.v1` (opcional), `nomina.pagada.v1`, `nomina.prestaciones_generadas.v1`, `nomina.retroactivo_generado.v1`, `nomina.documentos_presupuestales_generados.v1` (opcional) |
| `dian-service` | `nomina.electronica_generada.v1`, `nomina.electronica_enviada.v1` | `nomina.aprobada.v1`, `nomina.retroactivo_generado.v1` |
| `eventos-service` | (operacionales, fuera del alcance F8 contractual) | Todos los `nomina.*` para audit |

### 2.11. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Cinco servicios, no menos ni más, dentro del alcance F8.
2. `dian-service` es servicio separado de `nomina-service` (no submódulo). Razón: ciclo regulatorio propio, dependencia externa (SOAP DIAN), gestión de certificados.
3. `VigenciaFiscal` vive en `presupuesto-service` (no en `core-platform`) durante F8.
4. `eventos-service` es plano de control + audit, **no** broker. RabbitMQ es el broker.
5. Los 10 eventos del alcance F8 son únicamente del prefijo `nomina.*` (representan el ciclo de vida de una nómina aunque algunos los publiquen servicios auxiliares).

**Decisiones diferidas a secciones posteriores:**

- Patrón exacto de dispatcher (poller por servicio vs dispatcher central) → §6.
- Estructura de exchanges y queues en RabbitMQ → §6.
- Esquema JSON exacto de cada evento → §3 + anexo A.
- Endpoints REST detallados con request/response y códigos de error → §4 + anexo B.
- Modelo de datos por tabla → §5.

---

## 3. Contratos de eventos v1

Esta sección fija el contrato de los **diez eventos** del alcance F8. Para cada evento se define: productor, consumidores y acción al recibir, trigger exacto, agregado al que pertenece (clave de orden e idempotencia), payload con tipos y semántica, tamaño esperado y notas operativas. Los JSON Schema completos se publican en el **Anexo A** y se mantienen versionados en el repositorio bajo `contracts/events/v1/*.json`.

### 3.1. Principios de diseño

1. **Eventos describen hechos del pasado.** Nombrados en participio (`nomina.calculada`, `nomina.aprobada`). Nunca imperativos (`calcular_nomina`). El nombre afirma que algo ocurrió y es inmutable.
2. **Cada evento es autocontenido.** El consumidor debe poder actuar sin consultar al productor para los datos críticos del flujo. Los IDs por sí solos no bastan; se incluyen los agregados necesarios para la acción esperada.
3. **Payload con la información indispensable, no la representación completa.** Si un consumidor necesita el detalle completo del agregado, lo pide por REST al productor con el `aggregate_id`. El evento transporta lo que la mayoría de consumidores necesita.
4. **Inmutabilidad y versionado estricto.** Un evento `v1` publicado nunca cambia su forma. Cambios incompatibles requieren `v2`. Cambios compatibles (campo opcional añadido) se permiten dentro de `v1`. Detalle en §3.7.
5. **Idempotencia por `event_id`.** Cualquier consumidor debe poder recibir el mismo evento dos veces y producir el mismo efecto que recibiéndolo una sola vez. Esto se asegura con la tabla `processed_events` (ver §6).
6. **Multi-tenant explícito.** El `tenant_id` está siempre en el envelope y en el payload (redundante a propósito). Ningún consumidor procesa un evento sin filtrar por `tenant_id`.
7. **Sin PII innecesaria.** Nombres, correos y números de documento solo se incluyen cuando el consumidor los necesita para actuar (p. ej. `nomina-service` los incluye en `nomina.aprobada.v1` para dispersión bancaria; `dian-service` los necesita para el XML). Cualquier evento que incluya PII se documenta como tal y se aplica la política de retención reducida (§3.8).
8. **Decimal serializado como string.** Todo valor monetario viaja como string decimal (`"1234567.89"`) para preservar precisión. Nunca como float JSON. Esta regla es invariante en el codebase (`CLAUDE.md`).

### 3.2. Envelope común

Todos los eventos comparten el siguiente envelope. Los campos del envelope son obligatorios salvo indicación contraria. El `payload` es específico de cada evento.

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `event_id` | UUID v4 (string) | Sí | Identificador único global del evento. Clave de idempotencia. Generado por el productor en el momento del INSERT al outbox. |
| `event_type` | string | Sí | Nombre canónico, p. ej. `nomina.aprobada.v1`. Incluye versión mayor al final. |
| `event_version` | int | Sí | Versión mayor del esquema. Empieza en `1`. Aumenta en cambios incompatibles. |
| `schema_uri` | string (URI) | Opcional | URL del JSON Schema correspondiente. Útil para validadores externos. Ej. `https://schemas.gesprecon.local/events/nomina.aprobada/v1.json`. |
| `occurred_at` | string (ISO 8601 con offset) | Sí | Momento exacto del hecho. Siempre en UTC (`...Z` o `+00:00`). El consumidor lo trata como UTC y lo localiza a `America/Bogota` solo para presentación. |
| `tenant_id` | UUID (string) | Sí | Identificador del tenant dueño del agregado. |
| `aggregate_type` | string | Sí | Tipo del agregado raíz al que pertenece el evento, p. ej. `PeriodoNomina`. |
| `aggregate_id` | UUID (string) | Sí | ID del agregado raíz. Clave de partición y orden. |
| `correlation_id` | UUID (string) | Sí | ID de la "saga" o flujo lógico. Se genera al iniciar el flujo (p. ej. al crear el periodo) y se propaga a todos los eventos derivados, sin excepción. |
| `causation_id` | UUID (string) | Opcional | `event_id` del evento que disparó este. Cadena causal completa para reconstruir el flujo. |
| `producer` | object | Sí | `{ "service": "nomina-service", "version": "1.4.2", "instance": "nomina-7b9..." }`. Sirve para trazabilidad y debug. |
| `idempotency_hint` | string | Opcional | Clave de negocio cuando `event_id` no basta (p. ej. para reconciliación cross-service). Formato `<tenant_id>:<aggregate_id>:<event_type>`. |
| `payload` | object | Sí | Específico del evento. Definido en §3.5. |

**Reglas adicionales:**

- El envelope se serializa como JSON UTF-8 sin BOM.
- Tamaño máximo total del evento (envelope + payload) **1 MB**. Si un evento natural excede 1 MB (p. ej. una nómina con 5.000 empleados), se publica el evento con resumen y se incluye `aggregate_id` para que el consumidor traiga el detalle por REST.
- Las fechas sin componente de hora viajan como string ISO `YYYY-MM-DD`.
- Los enums viajan como string en `UPPER_SNAKE_CASE`.

### 3.3. Convenciones de nombrado y versionado

#### Naming

Formato: `<dominio>.<recurso>.<accion_en_participio>.<vN>`.

- `dominio` — área de negocio. En F8 siempre `nomina` (los 10 eventos describen el ciclo de vida de una nómina, incluso cuando los publica un servicio auxiliar).
- `recurso` — entidad o concepto. Se omite cuando el participio ya lo implica (`nomina.calculada` en lugar de `nomina.periodo.calculada`).
- `accion_en_participio` — verbo en pasado.
- `vN` — versión mayor explícita.

#### Versionado

- **`v1` es inmutable** salvo para añadir campos **opcionales** al payload. Esto significa: los consumidores existentes siguen funcionando sin cambios; consumidores nuevos pueden leer los campos añadidos.
- Cambios incompatibles obligan a **`v2`**, publicado en paralelo a `v1` durante una **ventana de deprecación de 90 días**. Detalle en §3.7.
- El número de versión jamás se reutiliza ni se baja.
- El JSON Schema de cada evento se versiona en el repositorio. Cada versión es un archivo separado: `contracts/events/v1/nomina.aprobada.json`, `contracts/events/v2/nomina.aprobada.json`.

### 3.4. Idempotencia y orden

#### Idempotencia

- Clave: `event_id`. Cada consumidor mantiene una tabla `processed_events(consumer_name, event_id, processed_at)` con índice único `(consumer_name, event_id)`.
- Antes de procesar, el consumidor hace `INSERT ... ON CONFLICT DO NOTHING`. Si el insert no produjo fila, se descarta el evento (ya procesado) y se hace ack al broker.
- Si el consumo falla a mitad, se hace rollback de todo (incluyendo el insert al `processed_events`) y se hace nack al broker para reintento.

#### Clave de orden

- RabbitMQ **no garantiza orden global** entre queues. F8 garantiza orden **por `aggregate_id`**.
- Mecanismo: exchange tipo `topic` + `consistent_hash` (plugin `rabbitmq_consistent_hash_exchange`) usando `aggregate_id` como clave de hash. Esto enruta todos los eventos de un mismo agregado al mismo queue/consumer.
- Consecuencia: si un consumidor tiene varias réplicas, cada `aggregate_id` cae siempre en la misma réplica, evitando carreras.
- Excepción: `eventos-service` (consumer pasivo de audit) **no** requiere orden; se suscribe a un fanout y procesa con concurrencia.

#### Garantías de entrega

- **At-least-once**. El consumidor puede recibir el mismo evento múltiples veces; debe ser idempotente.
- No se persigue exactly-once (innecesariamente costoso). La combinación at-least-once + idempotencia es suficiente para el dominio financiero, ya que el procesamiento siempre genera el mismo efecto.

### 3.5. Eventos en detalle

Para cada evento se documenta: productor, trigger, agregado, consumidores y acción, payload, tamaño esperado, notas. Los esquemas JSON completos viven en el Anexo A; aquí se presenta una tabla de campos por payload.

> **Convención de tipos:**
> - `decimal_string` = string que representa un Decimal (p. ej. `"1234567.89"`).
> - `date` = string `YYYY-MM-DD`.
> - `datetime` = string ISO 8601 con offset (`2026-05-18T14:30:00-05:00` o `...Z`).
> - `uuid` = string UUID v4.
> - `enum<...>` = string con valores permitidos enumerados.

#### 3.5.1. `nomina.calculada.v1`

- **Productor:** `nomina-service`.
- **Trigger:** transición de un `PeriodoNomina` de estado `BORRADOR` → `CALCULADO`, dentro de la misma transacción que persiste el cálculo.
- **Agregado:** `PeriodoNomina` / `aggregate_id` = `periodo_id`.
- **Consumidores:**
  - `eventos-service`: audit log (sin acción de negocio).
- **Tamaño esperado:** 2-20 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `periodo_id` | uuid | Sí | Igual a `aggregate_id`. |
| `tenant_id` | uuid | Sí | Igual al del envelope. |
| `tipo_periodo` | enum<`MENSUAL`,`QUINCENAL`,`PRIMA`,`CESANTIAS`,`INTERESES_CESANTIAS`,`VACACIONES`,`LIQUIDACION_DEFINITIVA`> | Sí | Tipo del periodo. |
| `vigencia_anio` | int | Sí | Año de la vigencia fiscal. |
| `mes` | int | Sí | 1-12. |
| `quincena` | int \| null | Opcional | 1 o 2, solo si `tipo_periodo` lo amerita. |
| `fecha_inicio` | date | Sí | Inclusive. |
| `fecha_fin` | date | Sí | Inclusive. |
| `num_empleados` | int | Sí | Empleados con liquidación. |
| `totales` | object | Sí | `{ devengado, deducido, neto, aportes_patronales }` (todos `decimal_string`). |
| `calculado_at` | datetime | Sí | Idéntico o ligeramente anterior a `occurred_at`. |
| `calculado_por_usuario_id` | uuid | Sí | Usuario humano que disparó el cálculo. |
| `parametros_calculo` | object | Opcional | Snapshot de parámetros usados (UVT, SMMLV, factores). Útil para reproducir cálculo. |

- **Notas:** evento informativo. No dispara acciones de negocio en otros servicios; sirve para auditoría, dashboards y trazabilidad.

#### 3.5.2. `nomina.revisada.v1`

- **Productor:** `nomina-service`.
- **Trigger:** transición `CALCULADO` → `REVISADO`.
- **Agregado:** `PeriodoNomina` / `periodo_id`.
- **Consumidores:** `eventos-service` (audit).
- **Tamaño esperado:** < 2 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `periodo_id` | uuid | Sí | |
| `tenant_id` | uuid | Sí | |
| `revisado_at` | datetime | Sí | |
| `revisado_por_usuario_id` | uuid | Sí | |
| `observaciones` | string | Opcional | Comentarios del revisor (máx. 2000 caracteres). |

- **Notas:** evento de control. Su única utilidad operativa es habilitar el botón "Aprobar" en el frontend y dejar traza del revisor.

#### 3.5.3. `nomina.aprobada.v1`

- **Productor:** `nomina-service`.
- **Trigger:** transición `REVISADO` → `APROBADO`. Previo a publicar, el servicio valida con `presupuesto-service` (REST puntual) que la vigencia no esté `CERRADA` y que haya saldo suficiente en cada rubro afectado.
- **Agregado:** `PeriodoNomina` / `periodo_id`.
- **Consumidores:**
  - `presupuesto-service`: crea CDP + RP por rubro afectado dentro de `transaction.atomic()` con `select_for_update` sobre el rubro. Al terminar publica `nomina.documentos_presupuestales_generados.v1`.
  - `contabilidad-service`: (opcional según política contable del tenant) genera asiento de provisión.
  - `dian-service`: encola generación de XML por empleado. Al terminar publica `nomina.electronica_generada.v1`.
  - `eventos-service`: audit.
- **Tamaño esperado:** 50 KB - 500 KB según número de empleados. Si excede 1 MB se reemplaza por payload reducido + REST para detalle (ver §3.2).
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `periodo_id` | uuid | Sí | |
| `tenant_id` | uuid | Sí | |
| `vigencia_anio` | int | Sí | Año fiscal al que pertenece. Consumidores deben validar `ABIERTA`. |
| `tipo_periodo` | enum (mismo set de 3.5.1) | Sí | |
| `fecha_inicio` | date | Sí | |
| `fecha_fin` | date | Sí | |
| `aprobado_at` | datetime | Sí | |
| `aprobado_por_usuario_id` | uuid | Sí | |
| `totales` | object | Sí | `{ devengado, deducido, neto, aportes_patronales }`. |
| `distribucion_por_rubro` | array<object> | Sí | Cada item: `{ rubro_codigo, centro_costos_codigo, valor (decimal_string), num_empleados }`. Base para CDP/RP. |
| `distribucion_por_concepto` | array<object> | Sí | Cada item: `{ concepto_codigo, tipo (DEVENGO/DEDUCCION/APORTE_PATRONAL/PROVISION), valor }`. Base para asiento contable. |
| `empleados` | array<object> | Sí | Cada item: `{ empleado_id, identificacion_tipo, identificacion_numero, nombre_completo, banco_codigo, cuenta_tipo, cuenta_numero, valor_neto, conceptos: [{concepto_codigo, valor}] }`. Necesario para dispersión bancaria y XML DIAN. |
| `referencia_calculo` | object | Sí | `{ event_id_calculo, occurred_at_calculo }` — apunta al evento `nomina.calculada.v1` correspondiente. |

- **Notas:**
  - Evento más grande del alcance. Es la "fuente de verdad" del flujo derivado.
  - Contiene PII (`identificacion_*`, `cuenta_numero`). Retención ajustada a la política de PII (ver §3.8). El audit log de `eventos-service` aplica enmascarado al persistir.
  - `correlation_id` se propaga obligatoriamente a los 4 eventos hijos (`documentos_presupuestales`, `comprobantes_contables`, `electronica_generada`, `electronica_enviada`).

#### 3.5.4. `nomina.pagada.v1`

- **Productor:** `nomina-service`.
- **Trigger:** transición `APROBADO` → `PAGADO`, tras confirmación del egreso (manual o por archivo bancario).
- **Agregado:** `PeriodoNomina` / `periodo_id`.
- **Consumidores:**
  - `presupuesto-service`: crea OP + PP asociados al RP de la nómina (referenciado por `rp_referencias`). Publica `nomina.documentos_presupuestales_generados.v1` con tipo `OP_PP`.
  - `contabilidad-service`: genera comprobante de egreso nómina. Publica `nomina.comprobantes_contables_generados.v1`.
  - `eventos-service`: audit.
- **Tamaño esperado:** 5-50 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `periodo_id` | uuid | Sí | |
| `tenant_id` | uuid | Sí | |
| `pagado_at` | datetime | Sí | |
| `pagado_por_usuario_id` | uuid | Sí | |
| `metodo_pago` | enum<`TRANSFERENCIA`,`CHEQUE`,`EFECTIVO`,`COMPENSACION`> | Sí | |
| `referencia_bancaria` | string | Opcional | Número de archivo/lote bancario. Máx 100 caracteres. |
| `fecha_pago` | date | Sí | Fecha contable del egreso. |
| `totales` | object | Sí | `{ devengado, deducido, neto, aportes_patronales }`. |
| `distribucion_por_rubro` | array<object> | Sí | Igual estructura que `nomina.aprobada.v1`. |
| `rp_referencias` | array<object> | Sí | `[{ rp_id, rp_numero, rubro_codigo, valor }]`. Devueltas por el evento `documentos_presupuestales_generados` previo. |

- **Notas:** evento que cierra el ciclo presupuestal y contable.

#### 3.5.5. `nomina.retroactivo_generado.v1`

- **Productor:** `nomina-service`.
- **Trigger:** confirmación de un retroactivo calculado (ajuste salarial, corrección retroactiva).
- **Agregado:** `Retroactivo` / `retroactivo_id`.
- **Consumidores:**
  - `presupuesto-service`: crea CDP/RP de ajuste o modificación presupuestal según corresponda.
  - `contabilidad-service`: genera asiento de ajuste.
  - `dian-service`: emite nota de ajuste DIAN si la regulación lo exige.
  - `eventos-service`: audit.
- **Tamaño esperado:** 10-100 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `retroactivo_id` | uuid | Sí | Igual a `aggregate_id`. |
| `tenant_id` | uuid | Sí | |
| `periodo_origen_id` | uuid | Sí | Periodo al que se ajusta. |
| `tipo` | enum<`AJUSTE_SALARIAL`,`CORRECCION`,`REINTEGRO`,`DESCUENTO`> | Sí | |
| `vigencia_anio` | int | Sí | |
| `generado_at` | datetime | Sí | |
| `generado_por_usuario_id` | uuid | Sí | |
| `totales` | object | Sí | Mismo formato. |
| `distribucion_por_rubro` | array<object> | Sí | |
| `distribucion_por_concepto` | array<object> | Sí | |
| `empleados_afectados` | array<object> | Sí | `[{ empleado_id, identificacion_numero, valor_total }]`. |

#### 3.5.6. `nomina.prestaciones_generadas.v1`

- **Productor:** `nomina-service`.
- **Trigger:** cierre de un cálculo de prestaciones sociales (lote completo).
- **Agregado:** `LotePrestaciones` / `lote_id`.
- **Consumidores:**
  - `presupuesto-service`: crea CDP/RP de prestaciones.
  - `contabilidad-service`: genera comprobante de provisión.
  - `eventos-service`: audit.
- **Tamaño esperado:** 30-300 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `lote_id` | uuid | Sí | |
| `tenant_id` | uuid | Sí | |
| `tipo_prestacion` | enum<`PRIMA`,`CESANTIAS`,`INTERESES_CESANTIAS`,`VACACIONES`,`LIQUIDACION_DEFINITIVA`> | Sí | |
| `vigencia_anio` | int | Sí | |
| `periodo_referencia` | object | Sí | `{ anio, semestre (1\|2\|null), mes (1-12\|null) }` según el tipo. |
| `generado_at` | datetime | Sí | |
| `generado_por_usuario_id` | uuid | Sí | |
| `totales` | object | Sí | |
| `distribucion_por_rubro` | array<object> | Sí | |
| `distribucion_por_concepto` | array<object> | Sí | |
| `empleados` | array<object> | Sí | `[{ empleado_id, identificacion_numero, valor }]`. |

#### 3.5.7. `nomina.documentos_presupuestales_generados.v1`

- **Productor:** `presupuesto-service`.
- **Trigger:** tras consumir un evento de origen (`nomina.aprobada`, `nomina.pagada`, `nomina.retroactivo_generado`, `nomina.prestaciones_generadas`) y crear los documentos presupuestales correspondientes.
- **Agregado:** mismo agregado del evento causante (`periodo_id` o `retroactivo_id` o `lote_id`). El `causation_id` apunta al evento de origen.
- **Consumidores:**
  - `nomina-service`: anota el `cdp_numero` / `rp_numero` / `op_numero` / `pp_numero` en su modelo local para mostrar en frontend.
  - `contabilidad-service`: opcionalmente registra la referencia presupuestal en el comprobante.
  - `eventos-service`: audit.
- **Tamaño esperado:** 5-30 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `origen_aggregate_id` | uuid | Sí | ID del agregado causante. |
| `origen_aggregate_type` | enum<`PeriodoNomina`,`Retroactivo`,`LotePrestaciones`> | Sí | |
| `origen_evento_tipo` | string | Sí | `event_type` del evento causante. |
| `origen_evento_id` | uuid | Sí | `event_id` del evento causante. |
| `tenant_id` | uuid | Sí | |
| `tipo_documentos` | enum<`CDP_RP`,`OP_PP`,`MODIFICACION`> | Sí | |
| `vigencia_anio` | int | Sí | |
| `generado_at` | datetime | Sí | |
| `documentos` | array<object> | Sí | Cada item: `{ tipo: 'CDP'\|'RP'\|'OP'\|'PP', id, numero, valor, rubro_codigo, centro_costos_codigo, fecha }`. |

- **Notas:**
  - El `causation_id` del envelope **debe** ser igual a `origen_evento_id`. Duplicación intencional: el envelope sirve a herramientas genéricas (audit), el payload sirve al consumidor de negocio.
  - Este evento cierra el ciclo síncrono Nómina → Presupuesto desde el punto de vista de Nómina.

#### 3.5.8. `nomina.comprobantes_contables_generados.v1`

- **Productor:** `contabilidad-service`.
- **Trigger:** tras consumir un evento de origen y crear el comprobante contable correspondiente.
- **Agregado:** mismo agregado del evento causante. `causation_id` apunta al evento de origen.
- **Consumidores:**
  - `nomina-service`: anota la referencia al comprobante en el periodo/retroactivo/lote.
  - `eventos-service`: audit.
- **Tamaño esperado:** 3-20 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `origen_aggregate_id` | uuid | Sí | |
| `origen_aggregate_type` | enum (mismo set de 3.5.7) | Sí | |
| `origen_evento_id` | uuid | Sí | |
| `tenant_id` | uuid | Sí | |
| `tipo_origen_contable` | enum<`EGRESO_NOMINA`,`PROVISION_NOMINA`,`PROVISION_PRESTACIONES`,`AJUSTE_RETROACTIVO`,`PILA`> | Sí | |
| `generado_at` | datetime | Sí | |
| `comprobantes` | array<object> | Sí | Cada item: `{ comprobante_id, numero, tipo, fecha, total_debe (decimal_string), total_haber (decimal_string), referencia_periodo_contable }`. |

#### 3.5.9. `nomina.electronica_generada.v1`

- **Productor:** `dian-service`.
- **Trigger:** tras generar y firmar el XML DIAN para uno o más empleados de un periodo. Se publica **un evento por periodo** con el agregado de documentos generados (no uno por empleado, para evitar volumen).
- **Agregado:** `PeriodoNomina` / `periodo_id` (del evento causante). `causation_id` = `event_id` de `nomina.aprobada.v1` (o `nomina.retroactivo_generado.v1`).
- **Consumidores:**
  - `nomina-service`: marca el periodo como "DIAN lista para envío" y muestra el estado en frontend.
  - `eventos-service`: audit.
- **Tamaño esperado:** 5-100 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `periodo_id` | uuid | Sí | |
| `tenant_id` | uuid | Sí | |
| `ambiente` | enum<`PRUEBAS`,`PRODUCCION`> | Sí | |
| `generado_at` | datetime | Sí | |
| `documentos` | array<object> | Sí | Cada item: `{ nomina_electronica_id, empleado_id, identificacion_numero, numero_secuencial, xml_hash_sha256, xml_uri (opcional, URL al storage interno) }`. |

- **Notas:**
  - El XML completo **no** se incluye en el evento (puede ser muy grande). Se almacena en el storage de `dian-service` y se referencia por `xml_uri` o por `nomina_electronica_id` consumido por REST.

#### 3.5.10. `nomina.electronica_enviada.v1`

- **Productor:** `dian-service`.
- **Trigger:** terminado el envío SOAP por documento (éxito o fallo definitivo tras agotar reintentos). Se publica **un evento por periodo** consolidando el resultado de todos los empleados.
- **Agregado:** `PeriodoNomina` / `periodo_id`. `causation_id` = `event_id` de `nomina.electronica_generada.v1`.
- **Consumidores:**
  - `nomina-service`: marca cada documento como `ACEPTADA` o `RECHAZADA`, registra CUNE y errores; expone en frontend.
  - `eventos-service`: audit.
- **Tamaño esperado:** 10-200 KB.
- **Payload:**

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|-------------|-------------|
| `periodo_id` | uuid | Sí | |
| `tenant_id` | uuid | Sí | |
| `ambiente` | enum<`PRUEBAS`,`PRODUCCION`> | Sí | |
| `enviado_at` | datetime | Sí | Cierre del lote. |
| `resumen` | object | Sí | `{ total: int, aceptadas: int, rechazadas: int }`. |
| `documentos` | array<object> | Sí | Cada item: `{ nomina_electronica_id, empleado_id, estado: 'ACEPTADA'\|'RECHAZADA', cune (opcional), mensaje_error (opcional), enviado_at, intentos: int }`. |

- **Notas:**
  - Es el evento de cierre del flujo DIAN.
  - `cune` solo presente cuando el estado es `ACEPTADA`.
  - `mensaje_error` máx 2000 caracteres; mensajes más largos se guardan completos en `dian-service` y se referencian por `nomina_electronica_id`.

### 3.6. Retención y purga del audit log

- Retención por defecto en `eventos-service`: **1 año** (alineado con plazos de auditoría de entes de control).
- Excepción **PII**: eventos que contienen PII (`nomina.aprobada.v1`, `nomina.retroactivo_generado.v1`, `nomina.prestaciones_generadas.v1`, `nomina.pagada.v1`, `nomina.electronica_*`) se persisten con **enmascarado** de los campos sensibles (`identificacion_numero` → últimos 4 dígitos; `cuenta_numero` → últimos 4 dígitos). El payload completo solo lo conserva el productor en su DB durante el tiempo legalmente requerido.
- Purga automática mensual con job programado. La purga genera un resumen estadístico antes de borrar (eventos por tipo, por tenant, por mes).
- Backup del audit log antes de cada purga, retenido fuera de banda durante 7 años (requisito habitual para entidades públicas, a confirmar por entidad).

### 3.7. Compatibilidad y deprecación

#### Cambios compatibles (no incrementan versión)

- Añadir un campo **opcional** al payload.
- Añadir un valor nuevo a un enum (siempre que ningún consumidor falle al recibirlo; los consumidores deben implementar política "ignorar valores desconocidos").
- Hacer un campo opcional que antes era opcional pero solía estar presente (sin cambio de tipo).
- Añadir un campo opcional al envelope (con valor default explícito).

Estos cambios no requieren `v2`. Se documentan en el changelog del schema y el `schema_uri` puede seguir apuntando a `v1`.

#### Cambios incompatibles (requieren `v2`)

- Eliminar un campo del payload o del envelope.
- Renombrar un campo.
- Cambiar el tipo de un campo (incluyendo cambio de cardinalidad, p. ej. `object` → `array<object>`).
- Hacer obligatorio un campo que era opcional, o viceversa cuando los consumidores dependen de la obligatoriedad.
- Cambiar la semántica de un campo manteniendo su forma.

#### Procedimiento de deprecación

1. Se publica `v2` con el cambio. El productor empieza a publicar **simultáneamente** `v1` y `v2` (dos eventos por hecho).
2. Ventana de migración de **90 días**. Durante este periodo, los consumidores migran a `v2` a su ritmo.
3. Al cierre de la ventana, el productor deja de publicar `v1` previo aviso al equipo (`eventos-service` reporta en dashboard cuántos consumidores siguen suscritos a `v1`).
4. Pasados 30 días adicionales sin consumidores activos en `v1`, el productor elimina la rama de código que publicaba `v1`.

#### Política de errores en eventos no soportados

Si un consumidor recibe un `event_type` que no soporta (p. ej. quedó atrás en deprecación), descarta el evento y registra warning. No falla. Esto evita que un consumidor desactualizado bloquee el flujo.

### 3.8. Anti-patrones a evitar

Esta sub-sección está dedicada a errores comunes en diseño de eventos que F8 explícitamente prohíbe.

1. **Eventos en imperativo.** Nada de `nomina.calcular`, `presupuesto.crear_cdp`. Esos son comandos, no eventos. Si en algún caso se necesita un comando entre servicios, va por REST, no por bus.
2. **Eventos genéricos.** Prohibido `entidad_actualizada` con un campo `tipo`. Cada evento tiene un nombre específico que describe el hecho.
3. **Eventos con punteros vacíos.** Un evento que solo dice "el periodo X cambió" fuerza al consumidor a hacer REST para enterarse de qué cambió. Diseño deficiente; en F8 los eventos llevan el cambio explícito.
4. **Eventos con la representación completa del agregado.** El otro extremo: dump completo de la tabla. Inútil, costoso, viola la cohesión. Solo lo que el consumidor necesita.
5. **Eventos sintéticos derivados por el consumidor.** Si `presupuesto-service` deduce un evento "presupuesto_consumido" a partir de un evento de Nómina, no lo publica como `nomina.*`. Publica un evento propio (`presupuesto.*`) cuando ese contexto se extraiga.
6. **Eventos con PII innecesaria.** Si el consumidor no necesita el número de cédula, no lo lleva.
7. **Floats en montos.** Cero excepciones.
8. **Timestamps locales sin offset.** Cero excepciones; siempre con offset, idealmente UTC.
9. **Eventos sin `tenant_id`.** Imposible filtrar; abre la puerta a fugas cross-tenant.
10. **Eventos que dependen de orden global.** Solo se garantiza orden por `aggregate_id`. Cualquier consumidor que asuma orden global está mal diseñado.

### 3.9. Resumen de los 10 eventos

| # | Evento | Productor | Tamaño típico | PII | Detiene flujo si falla |
|---|--------|-----------|---------------|-----|------------------------|
| 1 | `nomina.calculada.v1` | nomina | 2-20 KB | No | No |
| 2 | `nomina.revisada.v1` | nomina | < 2 KB | No | No |
| 3 | `nomina.aprobada.v1` | nomina | 50-500 KB | Sí | Sí (presupuesto/contab/dian dependen) |
| 4 | `nomina.pagada.v1` | nomina | 5-50 KB | Bajo | Sí (presupuesto/contab dependen) |
| 5 | `nomina.retroactivo_generado.v1` | nomina | 10-100 KB | Sí | Sí |
| 6 | `nomina.prestaciones_generadas.v1` | nomina | 30-300 KB | Bajo | Sí |
| 7 | `nomina.documentos_presupuestales_generados.v1` | presupuesto | 5-30 KB | No | No (callback) |
| 8 | `nomina.comprobantes_contables_generados.v1` | contabilidad | 3-20 KB | No | No (callback) |
| 9 | `nomina.electronica_generada.v1` | dian | 5-100 KB | Bajo | No (callback) |
| 10 | `nomina.electronica_enviada.v1` | dian | 10-200 KB | Bajo | No (callback) |

"Detiene flujo si falla" = si el consumidor no procesa, el ciclo de nómina queda incompleto y requiere intervención manual (alertas + DLQ).

### 3.10. Próximos pasos (vinculados a otras secciones)

- §4 detalla los endpoints REST que cierran el contrato externo de cada servicio.
- §5 define el modelo de datos por servicio, incluyendo cómo se materializan los IDs lógicos transportados por los eventos.
- §6 cierra el debate `poller en cada servicio` vs `dispatcher central`, define exchanges/queues de RabbitMQ y la estructura de DLQ.
- §11 define las métricas operativas sobre el bus (profundidad de cola, edad del más antiguo, throughput, tasa de DLQ).
- **Anexo A** publica los JSON Schemas completos de los diez eventos (uno por archivo).

---

## 4. APIs REST

Esta sección define el contrato REST de los cinco servicios F8: convenciones transversales, autenticación, los endpoints públicos que consume el frontend y los endpoints internos que consumen otros servicios. El detalle por endpoint (parámetros exactos, schemas de request/response, códigos de error) se genera con **drf-spectacular** en cada servicio y se publica en el **Anexo B** como OpenAPI 3.1. Aquí se fija la estructura y la semántica.

### 4.1. Convenciones generales

#### 4.1.1. Versionado de URLs

- Prefijo público: `/api/v1/<dominio>/...` (p. ej. `/api/v1/nomina/periodos/`).
- Prefijo interno: `/internal/v1/<dominio>/...` (p. ej. `/internal/v1/presupuesto/rubros/{id}/saldo/`).
- `v1` es el contrato estable inicial. `v2` se publica en paralelo a `v1` durante una ventana de deprecación de **180 días** (más larga que la de eventos porque los clientes REST son humanos y máquinas externas).
- La versión nunca se omite. Llamadas sin versión retornan `308 Permanent Redirect` a `v1` solo en el primer release; luego retornan `400 Bad Request`.
- Los endpoints internos jamás se exponen al exterior; Traefik los bloquea explícitamente (ver §9).

#### 4.1.2. Formato de payload

- **Content-Type:** `application/json; charset=utf-8` para request y response.
- Codificación UTF-8 sin BOM.
- **Decimal como string** en todos los montos (`"1234567.89"`). Idéntica regla que en eventos (§3.1).
- **Datetime ISO 8601** con offset (preferentemente UTC: `"2026-05-18T19:30:00Z"`).
- **Date** sin componente de hora: `"2026-05-18"`.
- **Enums** en `UPPER_SNAKE_CASE`.
- **null** se permite explícitamente; campos omitidos se interpretan como ausentes (no como `null`).
- Tamaño máximo de request body: **2 MB**. Operaciones que requieren más (cargas masivas) usan endpoints de **upload** específicos con `multipart/form-data` o subida a storage interno + referencia por evento.

#### 4.1.3. Paginación

Se mantiene el mecanismo del monolito (`FlexiblePageNumberPagination`) por compatibilidad con el frontend actual y consistencia interna.

- Query params: `?page=<int>&page_size=<int>`.
- `page_size` por defecto: **25**. Máximo: **100** (configurable por endpoint).
- Respuesta estándar:

```json
{
  "count": 1234,
  "next": "https://api.../?page=3&page_size=25",
  "previous": "https://api.../?page=1&page_size=25",
  "results": [ ... ]
}
```

- Endpoints que retornan datasets grandes ofrecen además un modo **cursor** opt-in (`?cursor=<opaque>`) para clientes que iteran sobre cientos de miles de filas (p. ej. exportadores). El cursor es opaco para el cliente.

#### 4.1.4. Filtrado y ordenamiento

- Filtrado vía query params: `?estado=APROBADO&vigencia_anio=2026`.
- Filtros de rango: `?fecha_creacion_gte=2026-01-01&fecha_creacion_lte=2026-06-30`.
- Filtrado por texto libre: `?search=<termino>` (solo donde tiene sentido; cada endpoint declara qué campos indexa).
- Ordenamiento: `?ordering=campo` o `?ordering=-campo` (con `-` para descendente). Múltiples campos separados por coma.
- Lista de filtros permitidos por endpoint: documentada en OpenAPI. Cualquier filtro no declarado retorna `400 Bad Request`.

#### 4.1.5. Manejo de errores (RFC 7807)

Todas las respuestas de error siguen el formato **Problem Details for HTTP APIs** (RFC 7807) con extensiones del proyecto.

```json
{
  "type": "https://errors.gesprecon.local/vigencia-cerrada",
  "title": "Vigencia fiscal cerrada",
  "status": 422,
  "detail": "No se pueden crear CDPs en la vigencia 2025 (estado CERRADA).",
  "instance": "/api/v1/presupuesto/cdps/",
  "code": "PRESUPUESTO_VIGENCIA_CERRADA",
  "errors": [
    { "field": "vigencia_anio", "code": "INVALID_STATE", "message": "Estado actual: CERRADA" }
  ],
  "correlation_id": "0a3f2b1c-...-..."
}
```

Campos:

- `type`: URI canónica del tipo de error (servible o no, pero estable).
- `title`: descripción corta legible.
- `status`: igual al código HTTP.
- `detail`: explicación específica de la instancia.
- `instance`: path de la petición.
- `code`: identificador de error programático (`UPPER_SNAKE_CASE`), único por servicio.
- `errors`: array de errores de campo (validación). Opcional.
- `correlation_id`: el `X-Correlation-ID` de la petición (ver §4.1.7).

#### 4.1.6. Códigos HTTP

| Código | Cuándo |
|--------|--------|
| `200 OK` | Lectura exitosa o acción exitosa que retorna recurso. |
| `201 Created` | Creación exitosa. `Location` apunta al recurso. |
| `202 Accepted` | Petición aceptada para procesamiento asíncrono (p. ej. cálculo masivo). |
| `204 No Content` | Acción exitosa sin cuerpo (p. ej. delete). |
| `400 Bad Request` | Payload malformado, filtros inválidos. |
| `401 Unauthorized` | Falta o expiró el JWT. |
| `403 Forbidden` | JWT válido pero sin permiso. |
| `404 Not Found` | Recurso no existe **o no pertenece al tenant** (no se diferencia, anti-IDOR). |
| `409 Conflict` | Conflicto de estado (p. ej. estado inválido para la transición). |
| `422 Unprocessable Entity` | Validación de reglas de negocio (vigencia cerrada, saldo insuficiente). |
| `423 Locked` | Recurso bloqueado por otra operación concurrente. |
| `429 Too Many Requests` | Rate limit excedido. |
| `500 Internal Server Error` | Error no esperado. Solo si el servicio no pudo clasificar el fallo. |
| `503 Service Unavailable` | Dependencia caída (p. ej. broker, DB). |

Regla anti-IDOR: **un objeto que existe en otro tenant retorna `404`, no `403`**, para no revelar su existencia.

#### 4.1.7. Headers obligatorios y opcionales

| Header | Dirección | Obligatorio | Descripción |
|--------|-----------|-------------|-------------|
| `Authorization: Bearer <JWT>` | request | Sí (público) | JWT humano emitido por `iam-service`. |
| `Authorization: Bearer <service-token>` | request | Sí (interno) | Service token (ver §4.2.2). |
| `X-Tenant-ID` | request | Opcional | UUID del tenant. Si está presente y el JWT no es superadmin, debe coincidir con el del JWT o se rechaza con `403`. |
| `X-Vigencia-Id` | request | Opcional | UUID de la vigencia activa. Si se omite, el servicio usa la vigencia abierta del tenant. |
| `X-Correlation-ID` | request | Opcional | UUID v4. Si no viene, Traefik o el servicio lo generan y lo propagan. Se devuelve en la respuesta. |
| `X-Correlation-ID` | response | Sí | Eco del header de request, generado si faltaba. |
| `X-Request-ID` | response | Sí | UUID v4 único por petición HTTP (distinto al correlation, útil para distinguir reintentos). |
| `Idempotency-Key` | request | Opcional | UUID v4 generado por el cliente para reintentos seguros de POST/PUT (ver §4.1.8). |
| `Accept-Language` | request | Opcional | `es-CO` por defecto. Algunos mensajes de error se localizan. |

#### 4.1.8. Idempotencia en POST/PUT

Los endpoints que crean documentos financieros aceptan el header `Idempotency-Key`. Si el servicio recibe dos peticiones con la misma combinación `(tenant_id, Idempotency-Key, ruta)` dentro de **24 h**, la segunda devuelve la respuesta de la primera sin re-ejecutar la lógica.

- El servicio guarda la respuesta indexada por `(tenant_id, idempotency_key, path_hash)` en su tabla local `idempotency_keys`.
- Si la segunda petición trae el mismo key pero un body distinto, retorna `409 Conflict` con `code = "IDEMPOTENCY_CONFLICT"`.
- Endpoints afectados: creación de CDP/RP/OP/PP, aprobación/pago de nómina, envío DIAN, replay de DLQ.

#### 4.1.9. Rate limiting

Dos niveles:

1. **En Traefik (perimetral):** por IP, 100 req/s burst, 50 req/s sostenido. Detiene escaneos y ataques.
2. **En cada servicio (por tenant):** límites finos por endpoint, declarados en el servicio. Ejemplos:
   - Login (`iam-service`): 3 intentos/min por IP.
   - Aprobación de nómina (`nomina-service`): 5/min por tenant.
   - Cálculo masivo (`nomina-service`): 1 en vuelo por tenant.

Cuando se excede el límite el servicio retorna `429` con header `Retry-After: <segundos>`.

#### 4.1.10. CORS

- Origen permitido: el frontend de Gesprecon (`https://app.gesprecon.local` en cada entorno).
- Cabeceras permitidas: `Authorization`, `Content-Type`, `X-Tenant-ID`, `X-Vigencia-Id`, `X-Correlation-ID`, `Idempotency-Key`, `Accept-Language`.
- Cabeceras expuestas: `X-Correlation-ID`, `X-Request-ID`.
- Credenciales: `Access-Control-Allow-Credentials: true` (cookies HttpOnly siguen siendo el medio por defecto para el JWT humano).
- Preflight cache: `Access-Control-Max-Age: 600`.

CORS lo aplica Traefik, no cada servicio. Los servicios confían en que Traefik ya filtró.

### 4.2. Autenticación y autorización

Hay dos perfiles de cliente. Cada uno usa su propio tipo de token y su propio juego de permisos.

#### 4.2.1. Endpoints públicos — JWT humano

- Token emitido por `iam-service` tras login. Algoritmo **RS256**. Vigencia del access token: 15 min. Refresh token: 7 días (HttpOnly cookie).
- Claims principales: `sub` (user_id), `tenant_id`, `email`, `rol_codigo`, `permisos` (lista de scopes), `iat`, `exp`, `iss = "iam-service"`, `aud = "<servicio>"`.
- Validación en cada servicio: clave pública obtenida vía **JWKS** publicado por `iam-service` (`GET /.well-known/jwks.json`), cacheada con TTL de 1 h.
- El JWT viaja en cookie HttpOnly (default) o en header `Authorization` (caso especial: tooling interno). El frontend usa cookie; cualquier herramienta CLI usa header.
- El servicio jamás emite tokens humanos por sí mismo; siempre delega en `iam-service`.

#### 4.2.2. Endpoints internos — service tokens

- Token emitido por `iam-service` mediante **OAuth 2.0 Client Credentials Grant**.
- Algoritmo **RS256** (misma clave que tokens humanos).
- Claims: `sub = "<servicio-cliente>"` (p. ej. `"presupuesto-service"`), `aud = "<servicio-destino>"`, `scope` (lista de scopes específicos), `iat`, `exp`, `iss = "iam-service"`, **sin `tenant_id`** (los service tokens son cross-tenant; el tenant llega por header `X-Tenant-ID` o en el payload del request).
- TTL del service token: **15 min**. Cada servicio cliente refresca proactivamente cada 10 min con `client_id` + `client_secret`.
- `client_secret` se inyecta como variable de entorno por el sistema de secretos (ver §12). Rotación trimestral programada; rotación inmediata ante incidente.
- Los service tokens **no** pueden llegar a endpoints públicos (`/api/v1/`). Los servicios validan que un token con `sub = "<servicio>"` solo accede a `/internal/v1/`.

#### 4.2.3. Mapa de scopes mínimos

Los scopes son granulares por (servicio, recurso, acción). Formato: `<servicio>:<recurso>:<accion>` o agregado `<servicio>:<accion>`. Ejemplos:

| Scope | Tipo de cliente | Uso típico |
|-------|-----------------|------------|
| `nomina:periodos:read` | humano + interno | Listar/leer periodos. |
| `nomina:periodos:write` | humano | Crear, calcular, revisar. |
| `nomina:periodos:approve` | humano | Aprobar. |
| `nomina:periodos:pay` | humano | Pagar. |
| `presupuesto:rubros:read` | humano + interno | Consulta saldo. |
| `presupuesto:documentos:write` | humano + interno | Crear CDP/RP/OP/PP. |
| `contabilidad:comprobantes:write` | humano + interno | Crear comprobantes. |
| `dian:nominas:read` | humano + interno | Consultar estado DIAN. |
| `dian:nominas:send` | humano | Reenviar manualmente. |
| `eventos:audit:read` | superadmin | Consultar audit log. |
| `eventos:dlq:manage` | superadmin | Replay de DLQ. |

Los scopes humanos se mapean desde el catálogo de permisos actual del monolito (15 niveles); los scopes internos son aditivos y se asignan por servicio.

#### 4.2.4. Permisos a nivel de objeto

Algunos endpoints aplican filtros adicionales por rol o por agregado:

- Un usuario con `nomina:periodos:read` solo ve periodos del tenant del JWT.
- Un usuario con `nomina:periodos:approve` solo puede aprobar si su rol lo habilita; el chequeo es responsabilidad del servicio y va más allá del scope.
- Endpoints sensibles (cierre contable, anulación de PP) requieren scope **y** rol específico (`CONTADOR`, `JEFE_PRESUPUESTO`).

### 4.3. Endpoints por servicio

Para cada servicio se listan los endpoints **públicos** (consumidos por frontend) e **internos** (consumidos por otros servicios) con descripción funcional y scope requerido. El detalle (parámetros, request body, response body) va al Anexo B.

> **Convención de tablas:**
> - `METHOD /path/` describe el endpoint.
> - `Scope` indica el scope mínimo requerido.
> - `Idem` (sí/no) indica si soporta `Idempotency-Key`.
> - `Async` (sí/no) indica si retorna `202 Accepted` y procesa en background.

#### 4.3.1. `nomina-service`

##### Endpoints públicos (`/api/v1/nomina/`)

**Periodos**

| Endpoint | Descripción | Scope | Idem | Async |
|----------|-------------|-------|------|-------|
| `GET    /periodos/` | Listar periodos del tenant con filtros (estado, vigencia, tipo). | `nomina:periodos:read` | — | — |
| `POST   /periodos/` | Crear periodo en `BORRADOR`. | `nomina:periodos:write` | sí | — |
| `GET    /periodos/{id}/` | Detalle del periodo. | `nomina:periodos:read` | — | — |
| `PATCH  /periodos/{id}/` | Editar metadata mientras está `BORRADOR`. | `nomina:periodos:write` | — | — |
| `DELETE /periodos/{id}/` | Borrar periodo `BORRADOR` (solo este estado). | `nomina:periodos:write` | — | — |
| `POST   /periodos/{id}/calcular/` | Disparar cálculo. Publica `nomina.calculada.v1`. | `nomina:periodos:write` | sí | sí |
| `POST   /periodos/{id}/revisar/` | Marcar como `REVISADO`. Publica `nomina.revisada.v1`. | `nomina:periodos:write` | sí | — |
| `POST   /periodos/{id}/aprobar/` | Marcar como `APROBADO`. Publica `nomina.aprobada.v1`. | `nomina:periodos:approve` | sí | — |
| `POST   /periodos/{id}/pagar/` | Marcar como `PAGADO`. Publica `nomina.pagada.v1`. | `nomina:periodos:pay` | sí | — |
| `POST   /periodos/{id}/anular/` | Anular con motivo. Publica eventos de compensación (ver §6). | `nomina:periodos:approve` | sí | — |
| `GET    /periodos/{id}/liquidaciones/` | Listar liquidaciones por empleado. | `nomina:periodos:read` | — | — |
| `GET    /periodos/{id}/liquidaciones/{empleado_id}/` | Detalle de una liquidación. | `nomina:periodos:read` | — | — |
| `GET    /periodos/{id}/desprendibles/{empleado_id}/` | PDF del desprendible. | `nomina:periodos:read` | — | — |
| `GET    /periodos/{id}/reportes/{tipo}/` | Reportes: `RESUMEN`, `LIBRO_NOMINA`, `ARCHIVO_PILA`, `DISPERSION_BANCARIA`. | `nomina:periodos:read` | — | sí (los grandes) |

**Empleados, conceptos, novedades**

| Endpoint | Descripción | Scope |
|----------|-------------|-------|
| `GET    /empleados/` | Listar empleados del tenant con filtros. | `nomina:empleados:read` |
| `POST   /empleados/` | Crear empleado. | `nomina:empleados:write` |
| `GET    /empleados/{id}/` | Detalle (datos laborales). | `nomina:empleados:read` |
| `PATCH  /empleados/{id}/` | Editar datos laborales. | `nomina:empleados:write` |
| `DELETE /empleados/{id}/` | Inactivar (no borra histórico). | `nomina:empleados:write` |
| `GET    /conceptos/` | Catálogo de conceptos del tenant. | `nomina:conceptos:read` |
| `POST   /conceptos/` | Crear concepto. | `nomina:conceptos:write` |
| `PATCH  /conceptos/{id}/` | Editar concepto. | `nomina:conceptos:write` |
| `GET    /novedades/` | Listar novedades. | `nomina:novedades:read` |
| `POST   /novedades/` | Registrar novedad (incapacidad, horas extra, comisión). | `nomina:novedades:write` |
| `PATCH  /novedades/{id}/` | Editar novedad pendiente. | `nomina:novedades:write` |

**Prestaciones, liquidaciones definitivas, retroactivos**

| Endpoint | Descripción | Scope | Async |
|----------|-------------|-------|-------|
| `POST   /prestaciones/calcular/` | Disparar cálculo de prestaciones. Publica `nomina.prestaciones_generadas.v1`. | `nomina:prestaciones:write` | sí |
| `GET    /prestaciones/{lote_id}/` | Detalle de lote. | `nomina:prestaciones:read` | — |
| `POST   /liquidaciones-definitivas/` | Liquidación de un empleado. Genera prestaciones individuales. | `nomina:liquidaciones:write` | — |
| `GET    /liquidaciones-definitivas/{id}/` | Detalle de liquidación definitiva. | `nomina:liquidaciones:read` | — |
| `POST   /retroactivos/` | Generar retroactivo. Publica `nomina.retroactivo_generado.v1`. | `nomina:retroactivos:write` | sí |
| `GET    /retroactivos/{id}/` | Detalle de retroactivo. | `nomina:retroactivos:read` | — |

##### Endpoints internos (`/internal/v1/nomina/`)

| Endpoint | Descripción | Consumidor | Scope |
|----------|-------------|------------|-------|
| `GET /periodos/{id}/resumen/` | Resumen ejecutivo (totales por rubro y por concepto). | `presupuesto-service`, `contabilidad-service` | `nomina:periodos:read` |
| `GET /periodos/{id}/empleados-detalle/` | Detalle de empleados para enriquecer XML DIAN. | `dian-service` | `nomina:empleados:read` |
| `GET /empleados/{id}/` | Datos laborales de un empleado. | `dian-service` | `nomina:empleados:read` |
| `POST /periodos/{id}/callbacks/documentos-presupuestales/` | Endpoint alternativo a evento para servicios que no se suscriben al bus durante migración. **Solo activo durante F8.4-F8.5.** | `presupuesto-service` | `nomina:periodos:write` |

##### Operacionales

| Endpoint | Descripción | Scope |
|----------|-------------|-------|
| `GET /health/live` | Liveness (proceso vivo). | público |
| `GET /health/ready` | Readiness (DB, broker accesibles). | público |
| `GET /health/info` | Versión, build, uptime. | interno |
| `GET /metrics` | Prometheus scrape. | interno (red privada) |

#### 4.3.2. `presupuesto-service`

##### Endpoints públicos (`/api/v1/presupuesto/`)

**Rubros y vigencias**

| Endpoint | Descripción | Scope |
|----------|-------------|-------|
| `GET    /rubros/` | Listar rubros con filtros (vigencia, tipo, código). | `presupuesto:rubros:read` |
| `GET    /rubros/{id}/` | Detalle con saldo. | `presupuesto:rubros:read` |
| `POST   /rubros/` | Crear rubro (solo administrador presupuestal). | `presupuesto:rubros:write` |
| `PATCH  /rubros/{id}/` | Editar rubro. | `presupuesto:rubros:write` |
| `GET    /rubros/{id}/saldo/` | Saldo actualizado (lectura ligera, cacheada). | `presupuesto:rubros:read` |
| `GET    /vigencias/` | Listar vigencias del tenant. | `presupuesto:vigencias:read` |
| `POST   /vigencias/` | Crear vigencia. | `presupuesto:vigencias:write` |
| `POST   /vigencias/{id}/cerrar/` | Cerrar vigencia (estado `CERRADA`). | `presupuesto:vigencias:close` |

**Ciclo CDP → RP → OP → PP**

| Endpoint | Descripción | Scope | Idem |
|----------|-------------|-------|------|
| `GET    /cdps/` | Listar CDPs con filtros. | `presupuesto:documentos:read` | — |
| `POST   /cdps/` | Crear CDP en `ELABORADO`. | `presupuesto:documentos:write` | sí |
| `GET    /cdps/{id}/` | Detalle. | `presupuesto:documentos:read` | — |
| `POST   /cdps/{id}/certificar/` | Pasar a `CERTIFICADO`. | `presupuesto:documentos:write` | sí |
| `POST   /cdps/{id}/anular/` | Anular CDP. | `presupuesto:documentos:write` | sí |
| `GET    /rps/`, `POST /rps/`, `POST /rps/{id}/expedir/`, `POST /rps/{id}/anular/` | Idem para Registros Presupuestales. | `presupuesto:documentos:write` | sí |
| `GET    /ops/`, `POST /ops/`, `POST /ops/{id}/causar/`, `POST /ops/{id}/anular/` | Idem para Obligaciones. | `presupuesto:documentos:write` | sí |
| `GET    /pps/`, `POST /pps/`, `POST /pps/{id}/pagar/`, `POST /pps/{id}/anular/` | Idem para Pagos Presupuestales. | `presupuesto:documentos:write` | sí |

**Modificaciones**

| Endpoint | Descripción | Scope | Idem |
|----------|-------------|-------|------|
| `GET    /modificaciones/` | Listar modificaciones (traslados, adiciones, reducciones). | `presupuesto:modificaciones:read` | — |
| `POST   /modificaciones/` | Crear modificación. | `presupuesto:modificaciones:write` | sí |
| `POST   /modificaciones/{id}/aprobar/` | Aprobar modificación. | `presupuesto:modificaciones:approve` | sí |

##### Endpoints internos (`/internal/v1/presupuesto/`)

| Endpoint | Descripción | Consumidor | Scope |
|----------|-------------|------------|-------|
| `GET /rubros/{id}/saldo/` | Saldo en tiempo real (no cacheado). | `nomina-service` antes de calcular | `presupuesto:rubros:read` |
| `GET /vigencias/{anio}/estado/` | Estado de la vigencia (`ABIERTA`/`CERRADA`). | Todos los productores antes de crear documentos | `presupuesto:vigencias:read` |
| `GET /cdps/{id}/` y `GET /rps/{id}/` | Consulta puntual de documentos. | `nomina-service`, `contabilidad-service` | `presupuesto:documentos:read` |

##### Operacionales

Mismos `/health/*` y `/metrics` que `nomina-service`.

#### 4.3.3. `contabilidad-service`

##### Endpoints públicos (`/api/v1/contabilidad/`)

| Endpoint | Descripción | Scope | Idem |
|----------|-------------|-------|------|
| `GET    /plan-cuentas/` | Plan de cuentas del tenant (NICSP/CGN). | `contabilidad:plan:read` | — |
| `POST   /plan-cuentas/` | Crear cuenta. | `contabilidad:plan:write` | — |
| `PATCH  /plan-cuentas/{id}/` | Editar cuenta. | `contabilidad:plan:write` | — |
| `GET    /comprobantes/` | Listar comprobantes con filtros. | `contabilidad:comprobantes:read` | — |
| `POST   /comprobantes/` | Crear comprobante manual. | `contabilidad:comprobantes:write` | sí |
| `GET    /comprobantes/{id}/` | Detalle con asientos. | `contabilidad:comprobantes:read` | — |
| `POST   /comprobantes/{id}/anular/` | Anular comprobante. | `contabilidad:comprobantes:write` | sí |
| `GET    /libros/diario/` | Libro Diario con filtros (fecha, cuenta). | `contabilidad:libros:read` | — |
| `GET    /libros/mayor/` | Libro Mayor con filtros. | `contabilidad:libros:read` | — |
| `GET    /libros/auxiliar/` | Libro Auxiliar. | `contabilidad:libros:read` | — |
| `GET    /cierres/` | Listar cierres (mensual, anual). | `contabilidad:cierres:read` | — |
| `POST   /cierres/` | Iniciar cierre. Retorna `202`, ejecución asíncrona. | `contabilidad:cierres:write` | sí |
| `GET    /cierres/{id}/` | Estado del cierre. | `contabilidad:cierres:read` | — |
| `POST   /cierres/{id}/aprobar/` | Aprobar cierre tras revisión. | `contabilidad:cierres:approve` | sí |

##### Endpoints internos (`/internal/v1/contabilidad/`)

| Endpoint | Descripción | Consumidor | Scope |
|----------|-------------|------------|-------|
| `GET /comprobantes/{id}/` | Detalle del comprobante. | `nomina-service`, frontend cross-modulo | `contabilidad:comprobantes:read` |
| `GET /periodos-contables/{anio}/{mes}/estado/` | Estado del periodo contable. | Productores antes de generar comprobantes | `contabilidad:periodos:read` |

##### Operacionales

Igual que servicios anteriores.

#### 4.3.4. `dian-service`

##### Endpoints públicos (`/api/v1/dian/`)

| Endpoint | Descripción | Scope | Idem |
|----------|-------------|-------|------|
| `GET    /nominas/` | Listar nóminas electrónicas con filtros (periodo, estado, ambiente). | `dian:nominas:read` | — |
| `GET    /nominas/{id}/` | Detalle de un documento DIAN. | `dian:nominas:read` | — |
| `GET    /nominas/{id}/xml/` | Descarga del XML firmado. | `dian:nominas:read` | — |
| `GET    /nominas/{id}/respuesta/` | Descarga de la respuesta DIAN. | `dian:nominas:read` | — |
| `POST   /nominas/{id}/reintentar/` | Reintento manual de envío. | `dian:nominas:send` | sí |
| `GET    /configuracion/` | Configuración DIAN del tenant (ambiente, URLs). | `dian:configuracion:read` | — |
| `PATCH  /configuracion/` | Editar configuración (no certificados). | `dian:configuracion:write` | — |
| `POST   /configuracion/certificado/` | Subir certificado digital. Body `multipart/form-data`. | `dian:configuracion:certificado` | — |
| `GET    /reportes/lote/{periodo_id}/` | Reporte consolidado del envío por periodo. | `dian:nominas:read` | — |

##### Endpoints internos (`/internal/v1/dian/`)

| Endpoint | Descripción | Consumidor | Scope |
|----------|-------------|------------|-------|
| `GET /nominas/?periodo_id={id}` | Listado de documentos DIAN de un periodo. | `nomina-service` para frontend cruzado | `dian:nominas:read` |
| `GET /nominas/{id}/` | Detalle. | `nomina-service` | `dian:nominas:read` |

##### Operacionales

Igual que servicios anteriores.

#### 4.3.5. `eventos-service`

##### Endpoints públicos

**Ninguno.** `eventos-service` no es consumido por el frontend de usuarios finales. Si en el futuro hay un panel de operaciones interno (admin), se conectará a los endpoints `/internal/v1/eventos/` con un rol superadmin.

##### Endpoints internos (`/internal/v1/eventos/`)

| Endpoint | Descripción | Scope |
|----------|-------------|-------|
| `GET    /audit/` | Consultar audit log con filtros: `event_type`, `tenant_id`, `aggregate_id`, `correlation_id`, `from`, `to`, `producer`. Paginación cursor. | `eventos:audit:read` |
| `GET    /audit/{event_id}/` | Detalle de un evento (con payload completo si no es PII; si es PII, enmascarado). | `eventos:audit:read` |
| `GET    /audit/{event_id}/payload-raw/` | Payload completo sin enmascarar. Acceso muy restringido. Cada lectura se audita. | `eventos:audit:full` |
| `GET    /queue/{name}/stats/` | Métricas de cola: profundidad, edad del más antiguo, tasa de consumo. | `eventos:queue:read` |
| `GET    /dlq/` | Listado de eventos en DLQ con filtros (servicio consumidor, tipo). | `eventos:dlq:manage` |
| `POST   /dlq/{event_id}/replay/` | Reinyectar evento al consumidor original. `Idempotency-Key` obligatorio. | `eventos:dlq:manage` |
| `DELETE /dlq/{event_id}/` | Descartar evento de la DLQ sin reintentar (con motivo obligatorio). Cada uso queda registrado. | `eventos:dlq:manage` |
| `GET    /flow/{correlation_id}/` | Reconstrucción de una saga: todos los eventos vinculados por `correlation_id` ordenados por `occurred_at`. | `eventos:audit:read` |

##### Operacionales

Igual que servicios anteriores. Adicionalmente:

| Endpoint | Descripción |
|----------|-------------|
| `GET /health/dispatcher/` | Estado del dispatcher (lag del poller, conexión a RabbitMQ). |
| `GET /health/audit/` | Espacio en disco, antigüedad del registro más viejo. |

### 4.4. Healthchecks y endpoints operacionales

Todos los servicios exponen el mismo set base, escaneado por Traefik y por la solución de observabilidad (§11):

| Endpoint | Propósito | Sin autenticación | Sin tenant |
|----------|-----------|-------------------|------------|
| `GET /health/live` | Liveness probe (Traefik, Docker). | Sí | Sí |
| `GET /health/ready` | Readiness probe. Verifica DB, broker. | Sí | Sí |
| `GET /health/info` | Versión, build, uptime, dependencias. | Sí (interno) | Sí |
| `GET /metrics` | Prometheus exposition format. | Sí (red privada) | Sí |
| `GET /api/schema/openapi.json` | OpenAPI generado con drf-spectacular. | Sí | Sí |
| `GET /api/schema/swagger-ui/` | Swagger UI (solo entornos no productivos). | Sí (gated) | Sí |

Reglas:

- `/health/*` jamás cae aunque haya errores: si la DB está abajo, `/health/live` sigue respondiendo `200` (el proceso está vivo) pero `/health/ready` retorna `503`.
- `/metrics` solo se expone en la red interna (no enrutado por Traefik al exterior).
- Swagger UI se desactiva en producción para reducir superficie. El OpenAPI JSON crudo sigue accesible para tooling interno.

### 4.5. Notas hacia el Anexo B

El Anexo B publica el contrato detallado de cada endpoint en OpenAPI 3.1. Para cada servicio se generará un archivo separado:

- `contracts/openapi/nomina-service.v1.json`
- `contracts/openapi/presupuesto-service.v1.json`
- `contracts/openapi/contabilidad-service.v1.json`
- `contracts/openapi/dian-service.v1.json`
- `contracts/openapi/eventos-service.v1.json`

Reglas de generación:

- Cada servicio usa **drf-spectacular** (ya en el stack) para generar el OpenAPI automáticamente desde los serializers y los view sets.
- Las descripciones largas de los endpoints están en docstrings en código; no se duplican aquí.
- Los esquemas de error siguen el formato RFC 7807 documentado en §4.1.5.
- Las referencias a esquemas comunes (paginación, problem details, identificadores) se centralizan en un archivo `contracts/openapi/_common.v1.json` referenciado por cada servicio con `$ref`.
- Versionado: cualquier cambio incompatible al contrato OpenAPI requiere `v2` y respeta la ventana de deprecación (180 días, §4.1.1).
- CI valida que el OpenAPI generado por cada servicio sea **compatible hacia atrás** respecto al publicado en `main` antes de mezclar (herramienta: `openapi-diff` o equivalente).

### 4.6. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Versionado de URL `/api/v1/` y `/internal/v1/`; ventana de deprecación 180 días.
2. Errores RFC 7807 con extensiones (`code`, `correlation_id`, `errors`).
3. Paginación page-based (`page`, `page_size`) con opción cursor para datasets grandes.
4. JWT humano vía cookie HttpOnly con clave pública vía JWKS de `iam-service`.
5. Service tokens vía OAuth 2.0 Client Credentials (RS256, TTL 15 min, rotación trimestral del secret).
6. Rate limiting en dos niveles (Traefik perimetral + por tenant en servicio).
7. CORS centralizado en Traefik.
8. Idempotencia opcional por header `Idempotency-Key` en POST sensibles, ventana 24 h.
9. Endpoints internos `/internal/v1/` jamás expuestos al exterior.
10. `/health/live` y `/health/ready` siempre disponibles; `/metrics` solo en red interna.

**Decisiones diferidas a secciones posteriores:**

- Modelo exacto de tablas `idempotency_keys` y `processed_events` → §5 + §6.
- Mecanismo concreto de service token rotation y storage de secretos → §12.
- Configuración exacta de Traefik (middlewares, rate limit, CORS) → §9.
- SLOs por endpoint (latencia p95, p99, error rate) → §11.

---

## 5. Modelo de datos por servicio

Esta sección describe el modelo conceptual de datos de cada uno de los cinco servicios F8. No se redacta SQL ni migraciones; el objetivo es fijar **qué tablas existen, qué propiedad de datos tiene cada servicio, cómo se reemplazan las FK cross-app del monolito y cómo se materializan los IDs lógicos transportados por eventos y REST**. Cuando los servicios se construyan, la implementación seguirá los lineamientos de `CLAUDE.md` (modelos Django ORM en `infrastructure/models/`, migraciones generadas por `makemigrations`).

### 5.1. Principios del modelo de datos

1. **Una base de datos PostgreSQL física por servicio.** Sin acceso cruzado. Si `contabilidad-service` necesita un dato de `presupuesto-service`, lo pide por REST o lo recibe por evento; **nunca** se conecta a la DB del otro.
2. **Sin foreign keys cross-service.** Las referencias entre servicios viajan como **identificadores lógicos** (UUID v4 o códigos de negocio cuando son estables, p. ej. `rubro_codigo`). La integridad referencial cross-service no la garantiza la base de datos; la garantizan los contratos (§3, §4) y la idempotencia.
3. **Las FK internas siguen siendo FK reales.** Dentro de cada servicio se mantienen las FKs Django/PostgreSQL con `ON DELETE` apropiado. La cohesión local no se sacrifica.
4. **Cada tabla incluye `tenant_id`.** Sin excepciones (ni siquiera tablas de catálogo: cada tenant tiene su propio catálogo o, si es global, vive en `core-platform`). Todos los índices que cubren consultas frecuentes empiezan por `tenant_id`.
5. **Decimal en todos los montos.** Tipo `NUMERIC(18,2)` por defecto, `NUMERIC(18,4)` solo para factores y tasas. Nunca `DOUBLE PRECISION` para dinero.
6. **Timestamps con timezone (`TIMESTAMPTZ`).** Almacenados en UTC, localizados solo para presentación.
7. **Soft-delete en agregados de negocio; hard-delete en tablas técnicas.** Los documentos financieros nunca se borran físicamente; se marcan `ANULADO` con motivo y fecha. Las tablas `processed_events`, `idempotency_keys` se purgan por TTL.
8. **Mínimo necesario de proyecciones.** Una proyección local cross-service se justifica solo cuando la latencia, el volumen o la disponibilidad del REST hacen impráctico consultar al dueño. Por defecto se prefiere REST puntual.
9. **Esquemas y nombres en `snake_case`.** Tablas en plural (`periodos_nomina`), columnas en singular (`fecha_inicio`).

### 5.2. Convenciones transversales

#### 5.2.1. `tenant_id` y aislamiento

- Cada tabla declara `tenant_id UUID NOT NULL`.
- Cada índice que cubre listados, filtros o joins se ancla en `tenant_id` como primer campo.
- A nivel ORM se aplica el patrón anti-IDOR de `CLAUDE.md`: queryset filtrado por `tenant_id` antes de leer por PK.
- Para queries operativas (cron, reconciliaciones) que necesitan recorrer todos los tenants se usa un manager explícito `objects.all_tenants()` que escribe un warning estructurado al log para que cualquier uso sea visible.
- Se evalúa Row-Level Security (RLS) de PostgreSQL en una fase posterior; F8 mantiene el filtrado a nivel de aplicación, igual que el monolito actual.

#### 5.2.2. IDs lógicos vs FKs

| Tipo de referencia | Mecanismo | Ejemplo |
|--------------------|-----------|---------|
| Dentro del mismo servicio | FK PostgreSQL real | `liquidacion.periodo_id` → `periodos_nomina.periodo_id` |
| Hacia otro servicio | UUID lógico, sin FK | `nomina.rp_referencia_id` referencia un `rp_id` de `presupuesto-service` |
| Hacia catálogos estables externos | Código de negocio (string) | `rubro_codigo`, `concepto_codigo`, `centro_costos_codigo`, `cuenta_contable_codigo` |
| Hacia tenant y usuarios | UUID, lógico | `tenant_id`, `usuario_id` |

Reglas:

- Cualquier columna con sufijo `_ref` o que apunta a un agregado de otro servicio no lleva constraint FK.
- Donde se usen códigos de negocio (no UUID) se documenta el formato y se valida en aplicación.
- Cuando una columna de referencia lógica es opcional, se declara como nullable y se documenta el ciclo de vida.

#### 5.2.3. Snapshot vs proyección vs REST lookup

Tres patrones para resolver "necesito un dato que pertenece a otro servicio". Cada uso explícito de uno de estos patrones se documenta en el modelo del servicio.

- **REST lookup (por defecto):** consultar al servicio dueño cuando se necesita el detalle. Aplica cuando el dato cambia con frecuencia, el volumen de consultas es bajo o el costo de mantener una copia local supera el beneficio. Ejemplo: `nomina-service` consulta `presupuesto-service /internal/v1/rubros/{id}/saldo/` antes de iniciar un cálculo.
- **Snapshot embebido en el evento o documento:** copia inmutable del dato al momento del hecho. Aplica cuando el documento necesita preservar el estado exacto en ese instante para auditoría o reproducibilidad. Ejemplo: el `Comprobante` guarda `tercero_identificacion` y `tercero_nombre` tal como estaban al emitirse; aunque el tercero cambie luego en `beneficiarios-service`, el comprobante no se altera.
- **Proyección local read-only:** tabla `snapshot_*` mantenida por suscripción a eventos del servicio dueño. Aplica cuando se consulta muchas veces, la latencia debe ser baja y la consistencia eventual es aceptable. Ejemplo: `dian-service.snapshot_empleados_dian` se refresca con eventos `nomina.empleado.actualizado.v1` (fuera del alcance F8 contractual, pero parte del modelo).

Tabla resumen:

| Patrón | Latencia | Consistencia | Costo de mantener | Cuándo elegir |
|--------|----------|--------------|-------------------|---------------|
| REST lookup | media | inmediata | nula | dato volátil, lectura baja, sí se tolera latencia |
| Snapshot embebido | nula (ya está en el doc) | foto en el tiempo | nula (no se refresca) | auditoría, documentos financieros |
| Proyección local | nula | eventual (segundos a minutos) | media (suscripción + reconciliación) | catálogos consultados frecuentemente |

#### 5.2.4. Soft-delete y estados terminales

- Documentos financieros (CDP, RP, OP, PP, comprobante, periodo de nómina, retroactivo): nunca se borran. Estado terminal `ANULADO` con `anulado_at`, `anulado_por_usuario_id`, `anulado_motivo`.
- Catálogos (rubros, conceptos, cuentas, empleados): no se borran; se marcan `activo = false`. Las consultas operativas filtran por `activo = true` por defecto.
- Tablas técnicas (`processed_events`, `idempotency_keys`, `domain_events` ya publicadas): hard-delete por TTL.

#### 5.2.5. Columnas de auditoría obligatorias

Cada tabla de negocio incluye:

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `created_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | Momento de creación. |
| `created_by_user_id` | `UUID NOT NULL` | Usuario humano o, para acciones del sistema, `00000000-0000-0000-0000-000000000000`. |
| `updated_at` | `TIMESTAMPTZ NOT NULL DEFAULT now()` | Última actualización. Se refresca con trigger o en código. |
| `updated_by_user_id` | `UUID NOT NULL` | Último editor. |
| `version` | `INT NOT NULL DEFAULT 1` | Optimistic locking. Incrementa en cada `UPDATE`. |

Las tablas técnicas tienen su propio juego mínimo (sin `updated_by_user_id` porque el responsable es el dispatcher).

#### 5.2.6. Tablas técnicas obligatorias

Las cuatro tablas siguientes existen en **todos** los servicios. Su detalle estructural se desarrolla en §5.9; aquí solo el propósito.

| Tabla | Propósito | Retención |
|-------|-----------|-----------|
| `domain_events` (outbox) | Eventos publicados por el servicio aún pendientes de despachar al broker. | Eventos `published_at IS NOT NULL` se purgan a las 24 h. Eventos no publicados nunca se purgan (alertan). |
| `processed_events` | Idempotencia de consumidores: registra cada `event_id` consumido. | TTL 90 días. |
| `idempotency_keys` | Idempotencia HTTP: caché de respuestas para `Idempotency-Key`. | TTL 24 h. |
| `audit_actions` | Bitácora interna de acciones humanas sensibles (anulaciones, cambios de configuración). | Retención 7 años. |

#### 5.2.7. Decimal, datetime, JSON

- `NUMERIC(18,2)` para montos. `NUMERIC(18,4)` para tasas, factores, porcentajes.
- `TIMESTAMPTZ` siempre. `DATE` cuando no hay hora.
- `JSONB` solo para payloads inmutables (snapshot de cálculo, payload de evento, parámetros de configuración). Nunca para datos consultables como columnas de primer nivel. Índices GIN parciales cuando se consulta `JSONB` con frecuencia.

#### 5.2.8. Índices y consultas comunes

Cada servicio publica en su README un mapa de los índices declarados y de las consultas que los justifican. Como mínimo:

- `(tenant_id, <PK_o_clave_externa>)` para listados.
- `(tenant_id, estado, fecha_creacion DESC)` para tableros operativos.
- Índices parciales por estado: `WHERE estado = 'BORRADOR'` para acelerar filtros frecuentes sobre subconjuntos pequeños.
- Índices funcionales para búsquedas (`LOWER(nombre)`, `unaccent(nombre)`).

### 5.3. Reemplazo de FKs cross-app del monolito

Tabla de mapeo de las FKs cross-app actuales (de `docs/architecture/MASTER_PLAN_SEPARACION_MODULAR.md` §1.4 y de auditorías F4.x) y cómo se reemplazan en F8.

| Origen (servicio destino F8) | Destino actual (servicio destino F8) | FK actual | Reemplazo en F8 | Patrón |
|------------------------------|--------------------------------------|-----------|------------------|--------|
| Todas las tablas → `comun.Empresa` | (todas) → core-platform | `empresa_id` | `tenant_id UUID` lógico, sin FK | ID lógico universal |
| Todas → `autenticacion.Usuario` | (todas) → iam-service | `created_by_id`, `updated_by_id`, `..._por_id` | `..._user_id UUID` lógico, sin FK | ID lógico universal |
| `nomina.*` → `presupuestal.RubroPresupuestal` | nomina → presupuesto | `rubro_id` FK | `rubro_codigo` (string) + proyección `snapshot_rubros` | Código + proyección |
| `nomina.*` → `presupuestal.{CDP,RP,OP,PP}` | nomina → presupuesto | `rp_id`, `cdp_id` FK | UUID lógico recibido por evento `nomina.documentos_presupuestales_generados.v1` | Snapshot embebido |
| `contratacion.*` → `presupuestal.{CDP,RP}` | (fuera de F8) | — | (se resolverá en su fase) | — |
| `contratacion.*` → `beneficiarios.Beneficiario` | (fuera de F8) | — | — | — |
| `comercial.*` → `deudores.Deudor` | (fuera de F8) | — | — | — |
| `centros_costos.*` → `comun.*` | centros_costos → core-platform | FK | `tenant_id` lógico | ID lógico |
| `viaticos.*` → `nomina/beneficiarios.*` | (fuera de F8) | — | — | — |
| `nomina.*` → `contabilidad.ComprobanteContable` | nomina → contabilidad | (en monolito vía signal) | UUID lógico recibido por `nomina.comprobantes_contables_generados.v1` | Snapshot embebido |
| `nomina/dian.*` → `nomina.PeriodoNomina` | dian → nomina | FK | UUID lógico (`periodo_id`) + REST `nomina /internal/v1/periodos/{id}/empleados-detalle/` | REST lookup |

### 5.4. Modelo de `nomina-service`

#### 5.4.1. Diagrama conceptual

```
nomina-service · PostgreSQL · esquema 'nomina'

┌─────────────────────────────────────────────────────────────────────┐
│  AGREGADOS DE NEGOCIO                                                │
│                                                                       │
│   empleados ◄────────────┐                                            │
│       ▲                  │                                            │
│       │                  │                                            │
│   liquidaciones ─► detalle_liquidacion ─► conceptos_nomina            │
│       ▲                                                                │
│       │                                                                │
│   periodos_nomina                                                      │
│       ▲                                                                │
│       │                                                                │
│   novedades        desprendibles        retroactivos                   │
│       │                                       │                        │
│       │                                       ▼                        │
│       │                                detalle_retroactivo             │
│       │                                                                │
│   prestaciones_lotes ─► prestaciones_empleado                          │
│                                                                        │
├─────────────────────────────────────────────────────────────────────┤
│  PROYECCIONES LOCALES (read-only)                                    │
│                                                                       │
│   snapshot_rubros          ← suscripción a presupuesto-service        │
│   snapshot_centros_costos  ← suscripción a core-platform              │
│                                                                       │
├─────────────────────────────────────────────────────────────────────┤
│  TABLAS TÉCNICAS                                                     │
│                                                                       │
│   domain_events  ·  processed_events  ·  idempotency_keys  ·  audit_actions │
└─────────────────────────────────────────────────────────────────────┘
```

#### 5.4.2. Agregados raíz y tablas principales

| Tabla | Agregado | Campos clave de negocio | Notas |
|-------|----------|--------------------------|-------|
| `empleados` | `Empleado` | `empleado_id (PK)`, `tenant_id`, `identificacion_tipo`, `identificacion_numero`, `nombres`, `apellidos`, `fecha_ingreso`, `fecha_retiro`, `salario_base`, `tipo_contrato`, `dependencia_codigo`, `banco_codigo`, `cuenta_tipo`, `cuenta_numero`, `estado`, `activo` | PII. Unique `(tenant_id, identificacion_tipo, identificacion_numero)`. |
| `conceptos_nomina` | `ConceptoNomina` | `concepto_id (PK)`, `tenant_id`, `codigo`, `nombre`, `tipo`, `categoria`, `formula`, `base_calculo`, `activo` | Unique `(tenant_id, codigo)`. |
| `novedades` | `Novedad` | `novedad_id (PK)`, `tenant_id`, `empleado_id (FK)`, `periodo_id (FK nullable)`, `tipo`, `fecha_inicio`, `fecha_fin`, `valor`, `estado`, `observaciones` | |
| `periodos_nomina` | `PeriodoNomina` (raíz) | `periodo_id (PK)`, `tenant_id`, `tipo_periodo`, `vigencia_anio`, `mes`, `quincena`, `fecha_inicio`, `fecha_fin`, `estado`, `totales (JSONB)`, `cdp_ref_uuid`, `rp_ref_uuid`, `op_ref_uuid`, `pp_ref_uuid`, `comprobante_egreso_ref_uuid`, `comprobante_pila_ref_uuid`, `dian_estado_consolidado`, `fecha_pago` | Estados: `BORRADOR`/`CALCULADO`/`REVISADO`/`APROBADO`/`PAGADO`/`ANULADO`. Las columnas `*_ref_uuid` son IDs lógicos hacia presupuesto/contabilidad. |
| `liquidaciones` | `Liquidacion` | `liquidacion_id (PK)`, `tenant_id`, `periodo_id (FK)`, `empleado_id (FK)`, `total_devengado`, `total_deducido`, `total_neto`, `total_aportes_patronales` | Unique `(periodo_id, empleado_id)`. |
| `detalle_liquidacion` | (detalle) | `id (PK)`, `liquidacion_id (FK)`, `concepto_id (FK)`, `valor`, `base_calculo`, `parametros (JSONB)` | |
| `desprendibles` | `Desprendible` | `desprendible_id (PK)`, `tenant_id`, `liquidacion_id (FK)`, `pdf_storage_uri`, `pdf_hash_sha256`, `generado_at` | |
| `prestaciones_lotes` | `LotePrestaciones` (raíz) | `lote_id (PK)`, `tenant_id`, `tipo_prestacion`, `vigencia_anio`, `periodo_referencia (JSONB)`, `estado`, `totales (JSONB)`, `cdp_ref_uuid`, `rp_ref_uuid`, `comprobante_ref_uuid` | |
| `prestaciones_empleado` | (detalle) | `id (PK)`, `lote_id (FK)`, `empleado_id (FK)`, `tipo`, `valor`, `base`, `parametros (JSONB)` | |
| `retroactivos` | `Retroactivo` (raíz) | `retroactivo_id (PK)`, `tenant_id`, `periodo_origen_id (FK)`, `tipo`, `totales (JSONB)`, `estado`, `cdp_ref_uuid`, `comprobante_ref_uuid`, `dian_estado_consolidado` | |
| `detalle_retroactivo` | (detalle) | `id (PK)`, `retroactivo_id (FK)`, `empleado_id (FK)`, `concepto_id (FK)`, `valor`, `mes_origen`, `mes_destino` | |

#### 5.4.3. Proyecciones locales

| Tabla | Origen | Refresco | Campos |
|-------|--------|----------|--------|
| `snapshot_rubros` | `presupuesto-service` | suscripción a eventos `presupuesto.rubro.creado/actualizado/desactivado` (fuera del alcance contractual F8, parte del modelo) + reconciliación nocturna vía REST | `rubro_codigo (PK)`, `tenant_id`, `vigencia_anio`, `nombre`, `tipo` (`C`/`D`), `activo`, `ultimo_sync` |
| `snapshot_centros_costos` | `core-platform` | suscripción + reconciliación | `centro_costos_codigo (PK)`, `tenant_id`, `nombre`, `activo`, `ultimo_sync` |

Ambas proyecciones son **opcionales para la corrección**: `nomina-service` siempre puede validar contra el servicio dueño vía REST. Existen solo por rendimiento (consulta de catálogo en frontend, formularios de creación).

#### 5.4.4. Referencias lógicas hacia otros servicios

- `tenant_id` (de `core-platform`).
- `created_by_user_id`, `updated_by_user_id`, `aprobado_por_user_id`, `pagado_por_user_id` (de `iam-service`).
- `rubro_codigo` (de `presupuesto-service`).
- `centro_costos_codigo` (de `core-platform`).
- `cdp_ref_uuid`, `rp_ref_uuid`, `op_ref_uuid`, `pp_ref_uuid` (de `presupuesto-service`).
- `comprobante_egreso_ref_uuid`, `comprobante_pila_ref_uuid`, `comprobante_ref_uuid` (de `contabilidad-service`).
- `dian_nomina_ref_uuid` (en una tabla auxiliar de detalle por empleado-periodo, opcional, hacia `dian-service`).

### 5.5. Modelo de `presupuesto-service`

#### 5.5.1. Diagrama conceptual

```
presupuesto-service · PostgreSQL · esquema 'presupuesto'

┌─────────────────────────────────────────────────────────────────────┐
│  AGREGADOS DE NEGOCIO                                                │
│                                                                       │
│   vigencias_fiscales                                                  │
│        ▲                                                              │
│        │                                                              │
│   rubros_presupuestales (jerárquico: padre_id)                        │
│        ▲                                                              │
│        │                                                              │
│   ┌────┴──── cdps ─────┐                                              │
│   │            │        │                                             │
│   │            ▼        ▼                                             │
│   │       cdp_detalles  rp_cdps (M:N)                                 │
│   │                       │                                           │
│   │                       ▼                                           │
│   │                      rps ──► rp_detalles                          │
│   │                       │                                           │
│   │                       ▼                                           │
│   │                      ops ──► pps                                  │
│   │                                                                   │
│   └────────────► modificaciones ─► modificacion_detalles              │
│                                                                       │
├─────────────────────────────────────────────────────────────────────┤
│  PROYECCIONES LOCALES                                                │
│                                                                       │
│   snapshot_beneficiarios        ← (cuando exista beneficiarios-svc)   │
│   snapshot_centros_costos       ← core-platform                       │
│                                                                       │
├─────────────────────────────────────────────────────────────────────┤
│  TÉCNICAS                                                            │
│                                                                       │
│   domain_events · processed_events · idempotency_keys · audit_actions │
└─────────────────────────────────────────────────────────────────────┘
```

#### 5.5.2. Agregados raíz y tablas principales

| Tabla | Agregado | Campos clave | Notas |
|-------|----------|--------------|-------|
| `vigencias_fiscales` | `VigenciaFiscal` | `vigencia_id (PK)`, `tenant_id`, `anio`, `estado` (`ABIERTA`/`CERRADA`), `fecha_apertura`, `fecha_cierre` | Unique `(tenant_id, anio)`. |
| `rubros_presupuestales` | `RubroPresupuestal` | `rubro_id (PK)`, `tenant_id`, `vigencia_id (FK)`, `codigo`, `nombre`, `tipo` (`C`/`D`), `padre_id (FK self)`, `presupuesto_inicial`, `modificaciones`, `presupuesto_actual`, `ejecutado`, `cdps_certificados`, `disponible`, `activo` | Unique `(tenant_id, vigencia_id, codigo)`. Saldos siempre vía `transaction.atomic` + `select_for_update` (`CLAUDE.md`). |
| `cdps` | `CDP` (raíz) | `cdp_id (PK)`, `tenant_id`, `vigencia_id (FK)`, `numero`, `fecha_expedicion`, `valor`, `estado` (`ELABORADO`/`CERTIFICADO`/`ANULADO`/`EXPIRADO`), `beneficiario_ref_uuid`, `centro_costos_codigo`, `origen_aggregate_type`, `origen_aggregate_id`, `origen_evento_id (idempotencia)` | `origen_evento_id` indexa unique para asegurar idempotencia al consumir eventos. |
| `cdp_detalles` | detalle | `id (PK)`, `cdp_id (FK)`, `rubro_id (FK)`, `valor` | |
| `rps` | `RP` (raíz) | `rp_id (PK)`, `tenant_id`, `vigencia_id (FK)`, `numero`, `fecha`, `valor`, `beneficiario_ref_uuid`, `beneficiario_snapshot (JSONB)`, `estado`, `origen_aggregate_type`, `origen_aggregate_id`, `origen_evento_id` | `beneficiario_snapshot` preserva la identidad al momento de expedir. |
| `rp_cdps` | M:N | `rp_id (FK)`, `cdp_id (FK)`, `valor` | PK compuesta `(rp_id, cdp_id)`. |
| `rp_detalles` | detalle | `id (PK)`, `rp_id (FK)`, `rubro_id (FK)`, `valor` | |
| `ops` | `OP` (raíz) | `op_id (PK)`, `tenant_id`, `rp_id (FK)`, `numero`, `fecha_causacion`, `valor`, `estado` (`ELABORADA`/`CAUSADA`/`PAGADA`/`ANULADA`), `origen_evento_id` | |
| `pps` | `PP` (raíz) | `pp_id (PK)`, `tenant_id`, `op_id (FK)`, `numero`, `fecha_pago`, `valor`, `estado`, `metodo_pago`, `referencia_bancaria`, `origen_evento_id` | |
| `modificaciones` | `Modificacion` (raíz) | `modificacion_id (PK)`, `tenant_id`, `vigencia_id (FK)`, `tipo` (`TRASLADO`/`ADICION`/`REDUCCION`), `valor_total`, `fecha_aprobacion`, `estado` | |
| `modificacion_detalles` | detalle | `id (PK)`, `modificacion_id (FK)`, `rubro_origen_id (FK nullable)`, `rubro_destino_id (FK)`, `valor` | |

#### 5.5.3. Proyecciones locales

| Tabla | Origen | Refresco | Justificación |
|-------|--------|----------|----------------|
| `snapshot_beneficiarios` | `beneficiarios-service` (cuando exista) | suscripción a eventos | Validar identidad al expedir CDP/RP sin un round-trip por documento. Durante F8 el snapshot se hidrata desde el monolito vía script de migración. |
| `snapshot_centros_costos` | `core-platform` | suscripción | Validar `centro_costos_codigo` en formularios y en consumo de eventos. |

#### 5.5.4. Referencias lógicas hacia otros servicios

- `tenant_id`, `usuario_id` (lógicos).
- `beneficiario_ref_uuid` (de `beneficiarios-service`, fuera de F8; mientras tanto se hidrata desde monolito o se mantiene local).
- `centro_costos_codigo` (de `core-platform`).
- `origen_aggregate_id` y `origen_evento_id`: identifican el evento de Nómina que originó el CDP/RP/OP/PP. Permite reconciliación y debugging end-to-end.

### 5.6. Modelo de `contabilidad-service`

#### 5.6.1. Diagrama conceptual

```
contabilidad-service · PostgreSQL · esquema 'contabilidad'

┌─────────────────────────────────────────────────────────────────────┐
│  AGREGADOS DE NEGOCIO                                                │
│                                                                       │
│   plan_cuentas (jerárquico: padre_id)                                 │
│        ▲                                                              │
│        │                                                              │
│   comprobantes ─► detalles_comprobante ◄── tercero_snapshot (embebido)│
│        ▲                                                              │
│        │                                                              │
│   cierres_contables                                                   │
│                                                                       │
│   mapeo_concepto_cuenta   (parametrización local)                     │
│   mapeo_rubro_cuenta      (parametrización local)                     │
│                                                                       │
│   libros_mensuales  (materialización para reportes)                   │
│                                                                       │
├─────────────────────────────────────────────────────────────────────┤
│  PROYECCIONES LOCALES                                                │
│                                                                       │
│   snapshot_terceros        ← beneficiarios-service                    │
│   snapshot_centros_costos  ← core-platform                            │
│                                                                       │
├─────────────────────────────────────────────────────────────────────┤
│  TÉCNICAS                                                            │
│   domain_events · processed_events · idempotency_keys · audit_actions │
└─────────────────────────────────────────────────────────────────────┘
```

#### 5.6.2. Agregados raíz y tablas principales

| Tabla | Agregado | Campos clave | Notas |
|-------|----------|--------------|-------|
| `plan_cuentas` | `CuentaContable` | `cuenta_id (PK)`, `tenant_id`, `codigo`, `nombre`, `naturaleza` (`DEBITO`/`CREDITO`), `nivel`, `padre_id (FK self)`, `activo` | Unique `(tenant_id, codigo)`. |
| `comprobantes` | `ComprobanteContable` (raíz) | `comprobante_id (PK)`, `tenant_id`, `numero`, `tipo` (`EGRESO`/`INGRESO`/`CONTABLE`/`PILA`/`PROVISION`/`AJUSTE`), `fecha`, `total_debe`, `total_haber`, `estado`, `origen_aggregate_type`, `origen_aggregate_id`, `origen_evento_id (unique)` | `total_debe = total_haber` se valida a nivel de transacción. |
| `detalles_comprobante` | detalle | `id (PK)`, `comprobante_id (FK)`, `cuenta_id (FK)`, `debe`, `haber`, `tercero_ref_uuid`, `tercero_identificacion (snapshot)`, `tercero_nombre (snapshot)`, `centro_costos_codigo`, `descripcion` | Snapshot del tercero preserva la identidad al momento. |
| `libros_mensuales` | proyección | `id (PK)`, `tenant_id`, `anio`, `mes`, `cuenta_id (FK)`, `saldo_inicial`, `debitos`, `creditos`, `saldo_final` | Reconstruible desde comprobantes. Refresco al cierre mensual o por job. Acelera reportes de libro mayor. |
| `cierres_contables` | `CierreContable` (raíz) | `cierre_id (PK)`, `tenant_id`, `anio`, `mes (nullable)`, `tipo` (`MENSUAL`/`ANUAL`), `estado`, `fecha_inicio_proceso`, `fecha_aprobacion`, `aprobado_por_user_id`, `totales (JSONB)` | |
| `mapeo_concepto_cuenta` | parametrización | `id (PK)`, `tenant_id`, `concepto_codigo`, `cuenta_id (FK)`, `tipo_movimiento` (`DEBITO`/`CREDITO`), `prioridad`, `activo` | Resuelve qué cuenta usar para cada concepto de nómina al construir el comprobante. Semilla inicial migrada del monolito. |
| `mapeo_rubro_cuenta` | parametrización | `id (PK)`, `tenant_id`, `rubro_codigo`, `cuenta_id (FK)`, `tipo_movimiento`, `activo` | Análogo para rubros presupuestales. |

#### 5.6.3. Proyecciones locales

| Tabla | Origen | Refresco | Justificación |
|-------|--------|----------|----------------|
| `snapshot_terceros` | `beneficiarios-service` (cuando exista) | suscripción + reconciliación | Resolver identificación/nombre al crear comprobante sin REST por línea. Snapshot del momento se preserva en `detalles_comprobante`. |
| `snapshot_centros_costos` | `core-platform` | suscripción | Validar y mostrar nombres en reportes. |

#### 5.6.4. Referencias lógicas hacia otros servicios

- `tenant_id`, `usuario_id` (lógicos).
- `tercero_ref_uuid` (de `beneficiarios-service`, fuera de F8).
- `concepto_codigo` (de `nomina-service`).
- `rubro_codigo` (de `presupuesto-service`).
- `centro_costos_codigo` (de `core-platform`).
- `origen_aggregate_id`, `origen_evento_id`: idempotencia y trazabilidad.

### 5.7. Modelo de `dian-service`

#### 5.7.1. Diagrama conceptual

```
dian-service · PostgreSQL · esquema 'dian'

┌─────────────────────────────────────────────────────────────────────┐
│  AGREGADOS DE NEGOCIO                                                │
│                                                                       │
│   configuracion_dian (por tenant)                                     │
│        ▲                                                              │
│        │                                                              │
│   certificados (referencia a vault; nunca el binario en DB)           │
│                                                                       │
│   nominas_electronicas ─► logs_envio_dian                             │
│                                                                       │
├─────────────────────────────────────────────────────────────────────┤
│  PROYECCIONES LOCALES                                                │
│                                                                       │
│   snapshot_empleados_dian  ← nomina-service                           │
│   snapshot_tenant_dian     ← core-platform (NIT, razón social, DANE)  │
│                                                                       │
├─────────────────────────────────────────────────────────────────────┤
│  TÉCNICAS                                                            │
│   domain_events · processed_events · idempotency_keys · audit_actions │
└─────────────────────────────────────────────────────────────────────┘
```

#### 5.7.2. Agregados raíz y tablas principales

| Tabla | Agregado | Campos clave | Notas |
|-------|----------|--------------|-------|
| `configuracion_dian` | `ConfiguracionDIAN` | `id (PK)`, `tenant_id (unique)`, `ambiente` (`PRUEBAS`/`PRODUCCION`), `url_servicio`, `nit_software`, `numero_software`, `rangos_secuencial (JSONB)`, `activo` | Una fila por tenant. |
| `certificados` | `CertificadoDigital` | `certificado_id (PK)`, `tenant_id`, `alias`, `fecha_inicio_validez`, `fecha_fin_validez`, `huella_sha256`, `vault_key`, `activo` | El binario `.p12` no se guarda en la DB; `vault_key` referencia al secret manager (§12). |
| `nominas_electronicas` | `NominaElectronica` (raíz) | `nomina_id (PK)`, `tenant_id`, `periodo_ref_uuid`, `empleado_ref_uuid`, `empleado_identificacion (snapshot)`, `numero_secuencial`, `estado` (`PENDIENTE`/`GENERADA`/`FIRMADA`/`ENVIADA`/`ACEPTADA`/`RECHAZADA`), `ambiente`, `xml_storage_uri`, `xml_hash_sha256`, `cune`, `intentos`, `ultimo_error`, `origen_evento_id (unique)` | XML completo en storage interno (filesystem o object storage); en DB solo metadatos. |
| `logs_envio_dian` | log | `id (PK)`, `nomina_id (FK)`, `fecha_envio`, `request_hash`, `response_status`, `response_xml_storage_uri`, `mensaje_error`, `duracion_ms`, `intento_numero` | Para diagnóstico. |

#### 5.7.3. Proyecciones locales

| Tabla | Origen | Refresco | Justificación |
|-------|--------|----------|----------------|
| `snapshot_empleados_dian` | `nomina-service` | suscripción a eventos de actualización de empleado + REST puntual al generar XML | Construir XML por empleado sin REST por documento. |
| `snapshot_tenant_dian` | `core-platform` | suscripción | NIT, razón social, dirección, código DANE, datos requeridos por la DIAN. |

#### 5.7.4. Referencias lógicas hacia otros servicios

- `tenant_id`.
- `periodo_ref_uuid`, `empleado_ref_uuid` (de `nomina-service`).
- `usuario_id` (de `iam-service`).
- `vault_key` (de la solución de secretos, no de un servicio).

### 5.8. Modelo de `eventos-service`

#### 5.8.1. Diagrama conceptual

```
eventos-service · PostgreSQL · esquema 'eventos'

┌─────────────────────────────────────────────────────────────────────┐
│  AGREGADOS DEL PLANO DE CONTROL                                      │
│                                                                       │
│   eventos_auditados (audit log)                                       │
│        ▲                                                              │
│        │                                                              │
│   intentos_fallidos ─► dlq_eventos ─► replays                         │
│                                                                       │
│   saga_index  (agregado por correlation_id, denormalizado)            │
│                                                                       │
│   configuracion_dispatcher                                            │
│                                                                       │
├─────────────────────────────────────────────────────────────────────┤
│  TÉCNICAS                                                            │
│   idempotency_keys                                                    │
│                                                                       │
│   (no tiene 'domain_events' propio porque no publica eventos de       │
│    dominio; sí emite eventos operacionales fuera del alcance F8)      │
└─────────────────────────────────────────────────────────────────────┘
```

#### 5.8.2. Agregados raíz y tablas principales

| Tabla | Agregado | Campos clave | Notas |
|-------|----------|--------------|-------|
| `eventos_auditados` | `EventoAuditado` | `event_id (PK)`, `event_type`, `event_version`, `tenant_id`, `aggregate_type`, `aggregate_id`, `correlation_id`, `causation_id`, `producer_service`, `producer_instance`, `occurred_at`, `published_at`, `payload_jsonb`, `payload_size_bytes`, `payload_pii_masked` (`bool`), `retencion_hasta` | Tabla más grande del servicio. Particionada por `occurred_at` (mensual). |
| `intentos_fallidos` | log | `id (PK)`, `event_id (FK)`, `consumer_service`, `intento_numero`, `error_mensaje`, `error_stack (text)`, `fallo_at`, `estado` (`PENDIENTE`/`REPROCESADO`/`DESCARTADO`) | |
| `dlq_eventos` | `EventoEnDLQ` | `id (PK)`, `event_id (FK)`, `consumer_service`, `motivo`, `encolado_at`, `replay_at`, `descartado_at`, `descartado_motivo`, `descartado_por_user_id` | Una fila por (event_id, consumer_service). |
| `replays` | log | `id (PK)`, `event_id (FK)`, `consumer_service`, `solicitado_por_user_id`, `solicitado_at`, `ejecutado_at`, `resultado` | |
| `saga_index` | proyección | `correlation_id (PK)`, `tenant_id`, `primer_evento_at`, `ultimo_evento_at`, `total_eventos`, `estado_consolidado`, `aggregate_root_id`, `aggregate_root_type` | Reconstruible. Acelera `GET /internal/v1/eventos/flow/{correlation_id}/`. |
| `configuracion_dispatcher` | configuración | `id (PK)`, `servicio`, `batch_size`, `poll_interval_ms`, `max_reintentos`, `backoff_inicial_ms`, `backoff_factor`, `activo` | Parámetros operacionales modificables sin redeploy. |

#### 5.8.3. Notas particulares

- El `payload_jsonb` está sujeto a la política de PII (§3.6): los campos sensibles se enmascaran al insertar; el payload original solo lo conserva el productor.
- El particionado por `occurred_at` permite purgar particiones antiguas con `DROP PARTITION`, mucho más rápido que `DELETE`.
- `eventos-service` no expone los datos del audit por tenant a usuarios humanos; solo a superadmins con scope `eventos:audit:read` (ver §4.2).

#### 5.8.4. Referencias lógicas

- `tenant_id`: aparece en el envelope de cada evento. `eventos-service` lo persiste pero no valida pertenencia (los productores ya lo hicieron).
- `usuario_id`: solo en tablas operacionales (`replays`, `dlq_eventos.descartado_por_user_id`).

### 5.9. Tablas técnicas comunes (detalle estructural)

Las cuatro tablas existen en cada servicio salvo donde se indique. Su forma es idéntica para que herramientas de plataforma (dispatcher, scripts de mantenimiento, dashboards) puedan operar uniformemente.

#### 5.9.1. `domain_events` (outbox)

Existe en `nomina-service`, `presupuesto-service`, `contabilidad-service`, `dian-service`. **No** existe en `eventos-service` (no produce eventos de dominio).

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `event_id` | `UUID PK` | Idempotencia global. |
| `event_type` | `VARCHAR(200)` | P. ej. `nomina.aprobada.v1`. |
| `event_version` | `INT` | Versión mayor. |
| `tenant_id` | `UUID` | |
| `aggregate_type` | `VARCHAR(100)` | |
| `aggregate_id` | `UUID` | Clave de orden / partición. |
| `correlation_id` | `UUID` | |
| `causation_id` | `UUID nullable` | |
| `occurred_at` | `TIMESTAMPTZ` | |
| `payload_jsonb` | `JSONB` | Envelope + payload completos. |
| `published_at` | `TIMESTAMPTZ nullable` | Marca de éxito de publicación. |
| `publish_attempts` | `INT DEFAULT 0` | |
| `last_publish_error` | `TEXT nullable` | |
| `next_attempt_at` | `TIMESTAMPTZ nullable` | Para backoff. |

Índices:

- `(published_at NULLS FIRST, next_attempt_at)` para que el poller barra rápidamente lo pendiente.
- `(tenant_id, aggregate_id, occurred_at)` para reconstrucción de orden por agregado.

Retención: filas con `published_at IS NOT NULL` se purgan 24 h después de publicado. Filas pendientes nunca se purgan; el dashboard de operaciones alerta si una fila supera 15 min sin publicar.

#### 5.9.2. `processed_events`

Existe en **todos** los servicios consumidores (los cinco). Garantiza idempotencia: ningún evento se procesa dos veces para el mismo consumidor lógico.

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `consumer_name` | `VARCHAR(100)` | Nombre del consumidor lógico (p. ej. `nomina_service.actualizar_estado_cdp`). Un servicio puede tener múltiples consumidores. |
| `event_id` | `UUID` | Idempotencia. |
| `processed_at` | `TIMESTAMPTZ DEFAULT now()` | |
| `result` | `VARCHAR(20)` | `OK` o `SKIPPED` (cuando el evento aplica pero no requiere acción). |

PK compuesta `(consumer_name, event_id)`. TTL: 90 días (la ventana protege contra reentregas del broker; 90 días deja margen suficiente).

#### 5.9.3. `idempotency_keys`

Existe en todos los servicios que aceptan POST con `Idempotency-Key` (los cinco).

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `tenant_id` | `UUID` | |
| `idempotency_key` | `VARCHAR(100)` | Header `Idempotency-Key` (UUID v4 recomendado). |
| `path_hash` | `VARCHAR(64)` | SHA-256 del path normalizado para evitar colisión cross-endpoint. |
| `request_body_hash` | `VARCHAR(64)` | SHA-256 del request body. |
| `response_status` | `SMALLINT` | |
| `response_body` | `JSONB` | |
| `response_headers` | `JSONB` | Headers relevantes para reproducir la respuesta. |
| `created_at` | `TIMESTAMPTZ DEFAULT now()` | |
| `expires_at` | `TIMESTAMPTZ` | `created_at + 24 hours` por defecto. |

PK compuesta `(tenant_id, idempotency_key, path_hash)`. TTL: 24 h.

#### 5.9.4. `audit_actions`

Existe en todos los servicios. Registra acciones humanas sensibles.

| Columna | Tipo | Descripción |
|---------|------|-------------|
| `audit_id` | `UUID PK` | |
| `tenant_id` | `UUID` | |
| `user_id` | `UUID` | |
| `accion` | `VARCHAR(100)` | P. ej. `CDP_ANULADO`, `CIERRE_APROBADO`, `CERTIFICADO_DIAN_SUBIDO`. |
| `aggregate_type` | `VARCHAR(100)` | |
| `aggregate_id` | `UUID` | |
| `payload_jsonb` | `JSONB` | Estado antes/después o motivo. |
| `created_at` | `TIMESTAMPTZ DEFAULT now()` | |
| `ip_origen` | `INET nullable` | |
| `user_agent` | `TEXT nullable` | |
| `correlation_id` | `UUID nullable` | |

Retención: 7 años.

### 5.10. Migraciones y semilla inicial

Cada servicio nace con su propia base vacía y con datos iniciales extraídos del monolito.

#### 5.10.1. Estrategia de bootstrap por servicio

- **Esquema:** se crea con `python manage.py migrate` del proyecto Django del servicio. Las migraciones se versionan en el repositorio del servicio bajo `<service>/apps/<modulo>/migrations/`.
- **Semilla de catálogos:** comandos `python manage.py importar_catalogos_*` adaptados del monolito (`importar_catalogos_presupuestales`, `cargar_conceptos`, etc.) se mueven al servicio dueño.
- **Snapshots iniciales:** las proyecciones (`snapshot_rubros`, `snapshot_terceros`, etc.) se hidratan con un comando `python manage.py hidratar_snapshots_iniciales` que lee del monolito vía REST autenticado durante la ventana de migración.
- **Migración de datos históricos:** se cubre en §8 (estrategia de migración); aquí solo se asume su existencia.

#### 5.10.2. Comandos Django de mantenimiento

Cada servicio expone como mínimo:

- `purgar_outbox` — purga `domain_events` publicados con > 24 h.
- `purgar_processed_events` — purga `processed_events` con > 90 días.
- `purgar_idempotency_keys` — purga `idempotency_keys` expirados.
- `reconciliar_snapshots` — refresca proyecciones contra el servicio dueño.
- `verificar_invariantes` — chequeo de integridad (saldos cuadrados, comprobantes con `total_debe = total_haber`, etc.).

Estos comandos se ejecutan vía cron (ver §11) y emiten métricas Prometheus.

### 5.11. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Una DB física PostgreSQL por servicio. Esquema dedicado dentro de la DB para aislar lógicamente las tablas del servicio del resto (p. ej. `public.` reservado para extensiones, `nomina.*` para el dominio).
2. Sin FKs cross-service. Referencias lógicas con UUID v4 o códigos de negocio.
3. `tenant_id` en cada tabla. Filtrado a nivel de aplicación (RLS evaluado en fase posterior).
4. Soft-delete con estado `ANULADO` para documentos financieros; `activo = false` para catálogos; hard-delete con TTL para tablas técnicas.
5. Particionado por `occurred_at` (mensual) en `eventos_auditados`.
6. XML DIAN y PDFs en storage interno (filesystem u object storage), no en la DB. Solo metadatos y hash en la DB.
7. Certificados digitales `.p12` no se almacenan en la DB; solo referencia al secret manager.
8. Auditoría humana en `audit_actions` con retención 7 años; auditoría de eventos en `eventos_auditados` con retención 1 año + backup off-band 7 años.
9. Proyecciones locales (`snapshot_*`) son opcionales para corrección; el servicio dueño es siempre la fuente de verdad.
10. Cuatro tablas técnicas comunes (`domain_events`, `processed_events`, `idempotency_keys`, `audit_actions`) con forma idéntica entre servicios.

**Decisiones diferidas a secciones posteriores:**

- Mecanismo exacto del dispatcher (poller en cada servicio vs central) y de exchanges/queues RabbitMQ → §6.
- Solución concreta de secret manager (Doppler / SOPS / Vault) y su contrato con `dian-service.certificados.vault_key` → §12.
- Plan de migración de datos del monolito a cada servicio (ETL, cutover, doble escritura) → §8.
- Tooling de monitoreo de la outbox (alertas por filas pendientes > 15 min) → §11.
- Decisión sobre Row-Level Security de PostgreSQL como capa adicional → posterior a F8.

---

## 6. Outbox + dispatcher (eventos-service)

Esta sección cierra los detalles del transporte de eventos entre los servicios F8: el patrón outbox que usa cada productor, el dispatcher que publica al broker, la topología RabbitMQ (exchanges, queues, routing), el protocolo de consumo idempotente, los reintentos con backoff, la dead-letter queue (DLQ) y el rol de `eventos-service` como plano de control. Aquí se resuelve la decisión diferida desde §2.8 sobre el modelo de dispatch.

### 6.1. Patrón outbox: por qué

El patrón outbox resuelve un problema clásico: **un servicio quiere cambiar su estado en DB y publicar un evento, y necesita que ambas operaciones sean atómicas**. Sin outbox, hay dos escenarios de fallo:

1. Se commitea el cambio en DB pero el publish al broker falla → estado divergente; consumidores nunca se enteran.
2. Se publica al broker antes del commit y el commit luego rompe → eventos sin correspondencia con el estado real.

Outbox resuelve esto en tres pasos:

1. Dentro de la **misma transacción local** del cambio de negocio, el servicio inserta una fila en `domain_events` con el evento serializado completo (envelope + payload).
2. Un proceso separado (el **outbox relay** o **dispatcher**) lee filas pendientes y las publica al broker.
3. Cuando el broker confirma recepción durable, el relay marca la fila como `published_at = now()`.

Garantía resultante: el evento se publica **al menos una vez** (at-least-once) si y solo si el cambio de estado se persistió. Combinado con idempotencia en consumidores (§6.5), el efecto neto es equivalente a una entrega exactly-once observada por el consumidor.

### 6.2. Decisión: poller por servicio (no dispatcher central)

La opción diferida desde §2.8 se cierra aquí: **cada servicio productor ejecuta su propio outbox relay como proceso o thread interno**. `eventos-service` **no** lee las tablas `domain_events` de los demás servicios.

#### Justificación

| Criterio | Poller por servicio (elegido) | Dispatcher central (descartado) |
|----------|------------------------------|--------------------------------|
| Aislamiento de DB por servicio | ✅ Mantenido | ❌ `eventos-service` necesita conexión a cada DB |
| Acoplamiento operativo | ✅ Mínimo: si `eventos-service` cae, el flujo sigue | ❌ Punto único de fallo del transporte |
| Esquema cross-service | ✅ Cada `domain_events` puede evolucionar | ❌ Cambios coordinados |
| Complejidad del servicio común | ✅ `eventos-service` es solo consumer | ❌ Conecta a N DBs, parsea N esquemas |
| Latencia de publish | ✅ In-process: ms | ❌ Poll inter-servicio: cientos de ms |
| Failover | ✅ Postgres advisory lock para instancias múltiples | ❌ Necesita líder elegido global |
| Backpressure | ✅ Cada servicio controla su throughput | ❌ Un servicio lento bloquea a otros si dispatcher comparte queue |

#### Rol de `eventos-service` en este modelo

`eventos-service` queda como **consumer pasivo** que se suscribe a todos los eventos del bus para:

- Audit log (`eventos_auditados`).
- Saga index (`saga_index`).
- DLQ control plane (lectura, replay manual, descarte con motivo).
- Observabilidad (métricas y dashboards).

No participa en el camino crítico de entrega. Si cae, los productores siguen publicando y los consumidores siguen consumiendo. Solo se detiene el audit y el replay manual; ambas son funciones de plataforma, no de negocio.

### 6.3. Anatomía del outbox relay

Cada uno de los cuatro servicios productores (`nomina-service`, `presupuesto-service`, `contabilidad-service`, `dian-service`) ejecuta un componente interno con el siguiente comportamiento.

#### 6.3.1. Flujo

```
       ┌──────────────────────────────────────────────┐
       │     Servicio productor (Django + DRF)        │
       │                                              │
       │   1. ViewSet/Use Case ejecuta cambio          │
       │      dentro de transaction.atomic()           │
       │                                              │
       │   2. INSERT INTO domain_events                │
       │      (event_id, type, version, ...,          │
       │       payload_jsonb, published_at = NULL)    │
       │                                              │
       │   3. COMMIT  ◄──── garantiza atomicidad      │
       └────────────────────┬─────────────────────────┘
                            │
                            ▼
       ┌──────────────────────────────────────────────┐
       │       Outbox relay (proceso / thread)        │
       │                                              │
       │   loop:                                      │
       │     pg_try_advisory_lock(POLLER_LOCK_ID)     │
       │     if lock held by otra instancia: sleep    │
       │                                              │
       │     SELECT * FROM domain_events              │
       │       WHERE published_at IS NULL             │
       │         AND (next_attempt_at IS NULL         │
       │              OR next_attempt_at <= now())    │
       │       ORDER BY occurred_at                   │
       │       LIMIT batch_size                       │
       │       FOR UPDATE SKIP LOCKED                 │
       │                                              │
       │     for each row:                            │
       │       publish_with_confirm(row.payload)      │
       │       if ok:                                 │
       │         UPDATE row SET published_at = now()  │
       │       else:                                  │
       │         UPDATE row SET                       │
       │           publish_attempts = +1,             │
       │           last_publish_error = msg,          │
       │           next_attempt_at = now() + backoff  │
       │                                              │
       │     COMMIT; sleep(poll_interval_ms)          │
       └────────────────────┬─────────────────────────┘
                            │ AMQP publisher confirm
                            ▼
                       ┌─────────┐
                       │RabbitMQ │
                       └─────────┘
```

#### 6.3.2. Forma de despliegue

- **Mismo contenedor que el servicio** o **sidecar/worker dedicado**, configurable por servicio.
  - `nomina-service`: worker separado (mismo image, `command: python manage.py run_outbox_relay`) para no compartir el bucle de eventos del web server.
  - Servicios más pequeños (`dian-service`, `contabilidad-service`): puede correr en el mismo proceso del web server vía thread arrancado en `apps.py`.
- En ambos casos, el relay reusa la misma conexión PostgreSQL (pool) y la misma conexión AMQP del servicio. Las credenciales se inyectan por variables de entorno (§12).

#### 6.3.3. Concurrencia y exclusión mutua

Si un servicio escala horizontalmente (varias réplicas Docker), todas las réplicas tienen el relay activo. Para evitar publicación duplicada:

- Cada relay intenta tomar un **advisory lock global** en PostgreSQL: `pg_try_advisory_lock(hash('<servicio>:outbox-relay'))`.
- Solo el holder del lock procesa filas. Los demás esperan (`sleep(poll_interval_ms)`) y reintentan.
- Si el holder se cae, su sesión Postgres termina y el lock se libera automáticamente; otra réplica lo toma en el siguiente ciclo.
- Alternativa equivalente: `SELECT ... FOR UPDATE SKIP LOCKED` permite múltiples relays trabajando en paralelo sin lock global, pero rompe el orden global por `occurred_at`. Se elige **advisory lock + un único productor activo** porque el throughput esperado (decenas a cientos de eventos/seg pico) cabe holgadamente en una sola instancia y porque preserva el orden simple.

#### 6.3.4. Parámetros configurables

Por servicio, persistidos en `eventos-service.configuracion_dispatcher` y replicados al servicio por sync periódico o por variable de entorno (decidir en §9):

| Parámetro | Default | Descripción |
|-----------|---------|-------------|
| `batch_size` | 100 | Filas por lote. |
| `poll_interval_ms` | 250 | Tiempo entre lotes cuando hay trabajo; backoff exponencial cuando no hay. |
| `max_publish_attempts` | 10 | Tras superar, alerta operativa y deja la fila parada con `last_publish_error` poblado. |
| `backoff_inicial_ms` | 1000 | Backoff tras fallo de publish. |
| `backoff_factor` | 2.0 | Multiplicador exponencial. |
| `backoff_max_ms` | 300000 | Tope (5 min). |

### 6.4. Topología RabbitMQ

#### 6.4.1. Exchanges

| Exchange | Tipo | Durable | Propósito |
|----------|------|---------|-----------|
| `gesprecon.events.topic` | topic | sí | Punto de entrada de **todos** los eventos publicados por relays. Routing key = `event_type` (p. ej. `nomina.aprobada.v1`). |
| `gesprecon.events.hash.<consumer>` | x-consistent-hash | sí | Uno por consumidor que requiere orden por `aggregate_id`. Binding desde `events.topic` con patrón de eventos relevantes. Routing key de hashing = `aggregate_id`. |
| `gesprecon.events.audit.fanout` | fanout | sí | Espejo de todo lo publicado, consumido por `eventos-service`. Binding desde `events.topic` con `#`. |
| `gesprecon.events.dlx` | topic | sí | Dead-letter exchange. Recibe eventos rechazados por consumidores. Routing key = `<consumer>.<event_type>`. |
| `gesprecon.events.retry.<n>` | topic | sí | Exchange de reintento con TTL escalonada (`60s`, `300s`, `900s`, `3600s`). Detalle en §6.7. |

#### 6.4.2. Queues por consumidor

Convención de nombrado: `<consumer-service>.<lógica>`.

| Queue | Bound a | Routing key | Consumidor lógico |
|-------|---------|-------------|-------------------|
| `presupuesto-svc.nomina-aprobada` | `events.hash.presupuesto` | (hash de `aggregate_id`) | Crea CDP/RP al recibir `nomina.aprobada.v1`. |
| `presupuesto-svc.nomina-pagada` | `events.hash.presupuesto` | idem | Crea OP/PP al recibir `nomina.pagada.v1`. |
| `presupuesto-svc.nomina-retroactivo` | `events.hash.presupuesto` | idem | `nomina.retroactivo_generado.v1`. |
| `presupuesto-svc.nomina-prestaciones` | `events.hash.presupuesto` | idem | `nomina.prestaciones_generadas.v1`. |
| `contabilidad-svc.nomina-pagada` | `events.hash.contabilidad` | idem | `nomina.pagada.v1`. |
| `contabilidad-svc.nomina-prestaciones` | `events.hash.contabilidad` | idem | `nomina.prestaciones_generadas.v1`. |
| `contabilidad-svc.nomina-retroactivo` | `events.hash.contabilidad` | idem | `nomina.retroactivo_generado.v1`. |
| `dian-svc.nomina-aprobada` | `events.hash.dian` | idem | `nomina.aprobada.v1`. |
| `dian-svc.nomina-retroactivo` | `events.hash.dian` | idem | `nomina.retroactivo_generado.v1`. |
| `nomina-svc.callbacks` | `events.topic` | `nomina.documentos_presupuestales_generados.v1`, `nomina.comprobantes_contables_generados.v1`, `nomina.electronica_*.v1` | Anota referencias devueltas. |
| `eventos-svc.audit-all` | `events.audit.fanout` | (todos) | Audit log. |
| `eventos-svc.dlq-watch` | `events.dlx` | `#` | Persiste eventos que terminan en DLQ. |
| `<consumer>.dlq` | `events.dlx` | `<consumer>.#` | DLQ propia por servicio consumidor. |

Reglas:

- Todas las queues son **durables** (`durable=true`).
- Todos los mensajes se publican como **persistentes** (`delivery_mode=2`).
- Cada queue declara `x-dead-letter-exchange = gesprecon.events.dlx` y `x-dead-letter-routing-key = <consumer>.<event_type>` para enrutar fallos a la DLQ correspondiente.
- `eventos-svc.audit-all` no tiene DLQ propia; si `eventos-service` cae, los mensajes se encolan hasta su tope (`x-max-length = 1e6` mensajes, `x-overflow = drop-head` con alerta crítica).

#### 6.4.3. Routing keys

- En `events.topic`: `<event_type>` literal (p. ej. `nomina.aprobada.v1`).
- En `events.hash.<consumer>`: routing key del header `x-aggregate-id` (configurado en el publish). El plugin `rabbitmq_consistent_hash_exchange` hace hash de ese valor.
- En `events.dlx`: `<consumer>.<event_type>` (p. ej. `presupuesto-svc.nomina-aprobada.v1`).

#### 6.4.4. Ordering por `aggregate_id`

Garantía formal: para un mismo `aggregate_id`, los consumidores reciben los eventos en el orden en que fueron publicados.

Mecanismo:

1. El relay incluye `x-aggregate-id` en los headers del mensaje al publicar.
2. La bind entre `events.topic` y `events.hash.<consumer>` propaga el mensaje a un shard determinístico del consumer.
3. Cada shard del consumidor es una queue separada; un solo consumidor activo por queue (prefetch = 1 cuando el orden importa, > 1 cuando no).
4. Resultado: dos eventos del mismo `aggregate_id` van siempre a la misma queue y se procesan en serie por el mismo worker.

Número de shards por consumidor: 4 inicialmente (configurable). Se ajusta tras observar throughput.

#### 6.4.5. Límites y TTL

- Tamaño máximo de mensaje: **2 MB** (alineado con el límite de payload de eventos en §3.2, 1 MB, más overhead del envelope AMQP).
- `x-max-length-bytes` por queue: 5 GB. Si una queue se llena, alerta crítica y `drop-head` con notificación.
- TTL por defecto en queues operativas: ninguno (no expiran). TTL en queues de retry: el valor de su escalón.

### 6.5. Protocolo de consumo idempotente

Cada consumidor sigue exactamente el mismo flujo. La forma es estándar para que herramientas comunes de plataforma puedan operar uniformemente.

```
on_message(envelope):
  parse y validar schema
  open db transaction:
    INSERT INTO processed_events (consumer_name, event_id, result='OK')
      VALUES (...) ON CONFLICT DO NOTHING

    if rows_affected == 0:
      # ya fue procesado
      COMMIT
      ack(envelope)
      return

    try:
      apply_business_logic(envelope.payload)
      # (puede escribir cambios + insertar nuevos eventos al outbox)
    except RetryableError:
      ROLLBACK
      nack(envelope, requeue=false)  # va a DLX → retry chain
      return
    except FatalError:
      ROLLBACK
      nack(envelope, requeue=false, headers += {dlq-final=true})
      return

    COMMIT
  ack(envelope)
```

Reglas:

- La inserción en `processed_events` está **dentro de la misma transacción** que el cambio de negocio. Idempotencia garantizada incluso si el ack se pierde (el broker reentrega; al reintentar, el insert falla por unique → ack y descarta).
- `consumer_name` distingue distintos consumidores lógicos dentro del mismo servicio. Permite que un mismo evento sea consumido por dos lógicas del mismo servicio sin colisión.
- `RetryableError`: error transitorio (timeout DB, network blip). Va a la retry chain.
- `FatalError`: error de validación, dato inconsistente, regla violada. Va directo a DLQ para revisión humana, sin reintentos.
- Tras `max_consume_attempts` (default 5) sin éxito en la retry chain, el mensaje se mueve a la DLQ definitiva del consumidor.

### 6.6. Reintentos con backoff escalonado

Los reintentos no se hacen en memoria del consumidor: cada fallo retornable manda el mensaje al DLX, que lo enruta a la siguiente queue de retry con TTL. Cuando la TTL expira, RabbitMQ re-encola en la queue original.

#### 6.6.1. Cadena de retry

```
   Queue original   (rechazo retryable)   DLX
        ▲                                  │
        │                                  ▼
        │      ┌──────────────────────────────────────────────┐
        │      │ retry-60s   →  TTL 60s   →  bind a queue orig │
        │      │ retry-300s  →  TTL 300s  →  bind a queue orig │
        │      │ retry-900s  →  TTL 900s  →  bind a queue orig │
        │      │ retry-3600s →  TTL 3600s →  bind a queue orig │
        │      └──────────────────────────────────────────────┘
        │
        │  el header x-retry-count crece en cada vuelta
        │  cuando x-retry-count > max → DLQ definitiva
        │
        └─────────────────────────────────────────────────────
```

Header `x-retry-count` se incrementa en cada paso. La lógica de seleccionar el escalón está en el consumidor al rechazar (decide TTL siguiente). Patrón conocido como "delayed retry via TTL + dead lettering".

#### 6.6.2. Escalones por defecto

| Intento | TTL antes del próximo intento |
|---------|-------------------------------|
| 1 | inmediato |
| 2 | 60 s |
| 3 | 300 s (5 min) |
| 4 | 900 s (15 min) |
| 5 | 3 600 s (1 h) |
| > 5 | → DLQ definitiva, alerta operativa |

Configurable por servicio en `configuracion_dispatcher.max_reintentos` y `backoff_factor`.

### 6.7. Dead-letter queue (DLQ)

Cuando un mensaje agota reintentos o un consumidor lo marca como fatal, termina en `<consumer>.dlq`. Reglas:

- DLQ es durable y persistente. No expira.
- `eventos-service` también se suscribe (`eventos-svc.dlq-watch`) para registrar la fila en `dlq_eventos` con metadatos (motivo, consumer, intentos, error_mensaje).
- Cada vez que un mensaje entra a DLQ se incrementa un counter Prometheus `dlq_event_total{consumer, event_type, reason}` y se dispara una alerta si el rate supera el umbral configurado (§11).

#### 6.7.1. Inspección y replay

A través de la API interna de `eventos-service` (§4.3.5):

- `GET /internal/v1/eventos/dlq/?service=<consumer>` lista los pendientes.
- `POST /internal/v1/eventos/dlq/{event_id}/replay/` re-publica el evento al exchange original con `x-retry-count = 0` (el operador asume la responsabilidad).
- `DELETE /internal/v1/eventos/dlq/{event_id}/` descarta con motivo obligatorio; queda registrado en `dlq_eventos.descartado_*`.

Replay tiene `Idempotency-Key` obligatorio para evitar duplicar acción humana en caso de doble click.

### 6.8. Compensación y anulaciones

El bus no soporta transacciones distribuidas. Las anulaciones se modelan como **eventos de compensación**.

#### 6.8.1. Política general

Cuando un agregado en `nomina-service` se anula:

1. `nomina-service` publica un evento de anulación (p. ej. `nomina.anulada.v1` — no parte del alcance contractual F8 pero forma parte de la realidad operativa; se especifica cuando se requiera).
2. Cada consumidor que actuó sobre el evento original (CDP/RP, comprobante, XML DIAN) responde anulando su propio agregado.
3. Cada anulación local publica su propio evento (`presupuesto.cdp.anulado.v1`, etc.) para cerrar el ciclo.

No hay rollback distribuido. Cada servicio mantiene su consistencia interna y reacciona a la compensación con su propia lógica de anulación (que sí puede tener reglas: p. ej. no se puede anular un CDP si ya hay RP/OP/PP encima).

#### 6.8.2. Idempotencia de la compensación

Aplica la misma regla: el `event_id` del evento de anulación es la clave de idempotencia. Si el consumidor recibe la anulación dos veces, el segundo intento ve la fila ya marcada como `ANULADO` y la operación es no-op (no falla).

### 6.9. `eventos-service` como plano de control

Reiteración formal del rol, ya esbozado en §2.8 y §5.8:

1. **Consumer pasivo** del fanout `events.audit.fanout`. Persiste cada evento en `eventos_auditados` con enmascarado de PII (§3.6). Indexa por `correlation_id` en `saga_index`.
2. **Consumer pasivo** de `events.dlx`. Persiste cada llegada a DLQ en `dlq_eventos`. Dispara alertas.
3. **Control plane** vía API interna (§4.3.5):
   - Consulta del audit log y de sagas.
   - Inspección de DLQ.
   - Replay manual de eventos en DLQ.
   - Descarte explícito con motivo.
4. **Sin participación en el camino crítico de entrega.** Su caída no detiene productores ni consumidores. Solo se detiene el audit (encolado retenido) y el replay manual.

### 6.10. Garantías formales del transporte

| Garantía | Mecanismo |
|----------|-----------|
| At-least-once de publicación | Outbox transaccional + publisher confirms |
| At-least-once de entrega al consumidor | Persistent messages, durable queues, manual ack |
| Idempotencia en consumidor | Tabla `processed_events` con `event_id` único por consumer |
| Orden por `aggregate_id` | Consistent-hash exchange + queue serializada por shard |
| Retención hasta entrega | Mensajes persistentes en disco; relays no purgan filas pendientes |
| Fail-safe ante caída de `eventos-service` | El audit se atrasa, el flujo de negocio sigue |
| Fail-safe ante caída de RabbitMQ | El outbox acumula filas; los relays reintentan; los servicios siguen aceptando peticiones HTTP |
| Fail-safe ante caída de un consumidor | Su queue acumula; el flujo de su consumer se atrasa pero no se pierde |

No se garantiza:

- Orden global de eventos cross-aggregate (no necesario para el dominio).
- Exactly-once (innecesario; at-least-once + idempotencia produce el mismo efecto observable).
- Latencia máxima absoluta. Se monitorea con SLOs (§11) pero no es contractual.

### 6.11. Métricas operativas (detalladas en §11)

Cada componente expone métricas Prometheus mínimas:

| Métrica | Origen | Etiquetas |
|---------|--------|-----------|
| `outbox_pending_total` | productor | `service`, `event_type` |
| `outbox_oldest_seconds` | productor | `service` |
| `outbox_publish_attempts_total` | productor | `service`, `result` |
| `consumer_processed_total` | consumidor | `consumer`, `event_type`, `result` |
| `consumer_processing_seconds` | consumidor | `consumer`, `event_type` (histograma) |
| `dlq_event_total` | broker + eventos-service | `consumer`, `event_type`, `reason` |
| `queue_depth` | broker | `queue` |
| `queue_oldest_seconds` | broker | `queue` |

Alertas críticas (umbrales propuestos, refinables en §11):

- `outbox_oldest_seconds > 900` → alerta P1: relay caído o RabbitMQ inaccesible.
- `queue_oldest_seconds > 1800` en queue de negocio → alerta P1.
- `dlq_event_total{reason="fatal"}` por consumer > 5 en 10 min → alerta P2.

### 6.12. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Outbox transaccional en cada servicio productor (`domain_events` ya definida en §5.9.1).
2. **Poller por servicio** (no dispatcher central). `eventos-service` es consumer pasivo + plano de control.
3. RabbitMQ como broker. Topología: `events.topic` + `events.hash.<consumer>` + `events.audit.fanout` + `events.dlx` + cadena de retry por TTL.
4. Mensajes y queues **durables y persistentes**.
5. Orden por `aggregate_id` con consistent-hash exchange (4 shards por consumidor inicialmente).
6. Idempotencia obligatoria vía `processed_events` con PK `(consumer_name, event_id)`.
7. Reintentos vía TTL escalonada (60s, 300s, 900s, 3600s); 5 intentos máximos por defecto.
8. DLQ por consumer; `eventos-service` espeja en `dlq_eventos`.
9. Concurrencia del relay controlada por advisory lock de PostgreSQL (un único relay activo por servicio).
10. Sin transacciones distribuidas; compensación por eventos.

**Decisiones diferidas a secciones posteriores:**

- Configuración exacta de Traefik para el management UI de RabbitMQ (acceso restringido) → §9.
- Backups del broker (mirroring, quorum queues, federación) → §9.
- SLOs precisos y umbrales finales de alerta → §11.
- Rotación de credenciales AMQP por servicio → §12.
- Procedimientos operativos para incidentes de DLQ → §13 y §14.

---

## 7. Comunicación REST síncrona entre servicios

Esta sección fija las reglas para las llamadas REST que un servicio F8 hace a otro: cuándo se permite, cuándo se prohíbe, cómo se autentica el cliente, cómo se configura el cliente HTTP (timeouts, pool, DNS), cómo se reintenta, cómo se protege con circuit breaker y qué patrones de uso quedan vetados. El contrato de los endpoints REST en sí se fijó en §4; aquí se diseña el **lado consumidor** y la disciplina de uso.

### 7.1. Filosofía: eventos por default

La regla maestra es la misma que se enunció en §0 y §2: **eventos asíncronos como default; REST solo cuando esté justificado**. La razón es doble:

1. **Aislamiento de fallos.** Una llamada REST síncrona acopla la disponibilidad del cliente a la del servidor durante la ventana de la petición. Si el servidor está caído, el cliente sufre. Los eventos desacoplan en el tiempo.
2. **Escalabilidad.** REST en cadena ("A llama a B que llama a C que llama a D") multiplica latencias y empeora el peor caso de forma combinatoria. Los eventos permiten paralelismo natural.

Cuando se elige REST, se hace con tres compromisos explícitos: timeout duro, circuit breaker activo y degradación elegante si la dependencia no responde.

### 7.2. Regla de decisión REST vs evento

| Situación | Mecanismo correcto | Por qué |
|-----------|--------------------|---------|
| El servicio necesita un **dato actual** del dueño para tomar una decisión inmediata | REST | El consumidor no puede actuar sin la respuesta. |
| El servicio necesita **disparar una acción** que cambia el estado de otro servicio | Evento | Las acciones cross-service no se ordenan por RPC; se modelan como reacción asíncrona. |
| Lectura masiva (listados, reportes) para presentación en frontend | REST al servicio dueño | El frontend ya sabe a qué servicio preguntar; no se cachea cross-service. |
| Proyección de un catálogo consultado con alta frecuencia | Proyección local + suscripción a evento de cambio + REST de reconciliación | Latencia y costo justifican copia local. |
| Notificación de un hecho que ya ocurrió | Evento | Por definición. |
| Validación de invariante antes de crear documento (vigencia abierta, saldo suficiente) | REST | Decisión atómica que el cliente toma; no puede esperar consistencia eventual. |
| Búsqueda interactiva por texto en un catálogo grande | REST con paginación | Datos volátiles y consulta puntual. |
| Reconciliación nocturna o por demanda de datos derivados | REST por lotes | Operación masiva controlada. |

Resumen heurístico:

- **Acción → evento.**
- **Pregunta → REST.**

Excepción a la heurística: si la pregunta se hace muy seguido sobre el mismo dato y la latencia importa, se acepta proyección local refrescada por eventos.

### 7.3. Casos donde REST es obligatorio en F8

Lista cerrada de llamadas REST síncronas entre servicios definidas como parte del alcance F8. Cualquier llamada cross-service que no esté aquí se considera no autorizada hasta documentarla en una versión posterior de este documento.

| # | Cliente | Servidor | Endpoint | Cuándo se invoca | SLA esperado |
|---|---------|----------|----------|------------------|--------------|
| 1 | `nomina-service` | `presupuesto-service` | `GET /internal/v1/presupuesto/rubros/{id}/saldo/` | Antes de iniciar cálculo del periodo. | p95 < 200 ms |
| 2 | `nomina-service` | `presupuesto-service` | `GET /internal/v1/presupuesto/vigencias/{anio}/estado/` | Antes de crear periodo o disparar cálculo. | p95 < 100 ms |
| 3 | `dian-service` | `nomina-service` | `GET /internal/v1/nomina/periodos/{id}/empleados-detalle/` | Construcción del XML DIAN del periodo (post-consumo de `nomina.aprobada.v1`, si el payload no trajo todo el detalle). | p95 < 500 ms |
| 4 | `dian-service` | `nomina-service` | `GET /internal/v1/nomina/empleados/{id}/` | Refresco puntual de empleado al reintentar envío DIAN tras corrección. | p95 < 200 ms |
| 5 | Frontend (vía gateway) | `contabilidad-service` | `GET /internal/v1/contabilidad/comprobantes/{id}/` (en realidad expuesto como público vía `/api/v1/.../detalle-completo`) | Detalle cruzado en pantalla de un periodo de nómina (link al comprobante). | p95 < 400 ms |
| 6 | `contabilidad-service` | `nomina-service` | `GET /internal/v1/nomina/periodos/{id}/resumen/` | Conciliación nocturna para validar que el comprobante refleja el total del periodo. | p95 < 1 s (job batch) |
| 7 | `presupuesto-service` | `nomina-service` | `GET /internal/v1/nomina/periodos/{id}/resumen/` | Conciliación nocturna saldo de rubros vs nóminas pagadas. | p95 < 1 s (job batch) |
| 8 | Todos los servicios | `iam-service` | `GET /.well-known/jwks.json` | Validación de JWT (humano o service). Resultado cacheado 1 h. | p95 < 50 ms |
| 9 | Todos los servicios | `iam-service` | `POST /oauth/token` (Client Credentials) | Obtener service token, cada 10 min por servicio. | p95 < 200 ms |
| 10 | Todos los servicios | `core-platform` | `GET /internal/v1/tenants/{id}/` | Verificar tenant activo (cuando no hay proyección local). | p95 < 100 ms |

Esta tabla es **la única superficie REST cross-service del alcance F8**. Cualquier ampliación requiere actualización formal de este documento.

### 7.4. Casos prohibidos

Las siguientes formas de uso están vetadas. Aparición en código se rechaza en revisión.

1. **REST que cambia estado en otro servicio.** Prohibido `POST /api/...` o `PATCH /api/...` cross-service para disparar acciones de negocio. Se modela como evento.
2. **REST en cascada N→1→1→1.** Un servicio que llama a otro para que llame a otro es un anti-patrón. Si se necesita ese encadenamiento, se rediseña con eventos.
3. **REST dentro del handler de un evento.** Un consumidor de evento que necesita datos extra los pide **antes** de la transacción que persiste el cambio. Hacer REST mientras se sostiene una fila bloqueada con `select_for_update` está prohibido.
4. **REST en bucle sobre listas largas.** Un servicio que itera sobre N empleados y hace `GET .../empleados/{id}/` por cada uno está mal diseñado. Se cambia por un endpoint de lote (`POST .../empleados/batch-fetch/`) o por proyección local.
5. **REST sin timeout duro.** Cliente HTTP que use el default del sistema operativo o de la librería. Cada cliente declara su timeout.
6. **REST sin circuit breaker.** Una falla en cadena de un servicio puede cascadear a los demás si no hay circuit breaker. Obligatorio en todos los clientes inter-servicio.
7. **REST sin propagación de `correlation_id`.** Imposibilita debugging. Cada cliente propaga el `X-Correlation-ID` del request entrante; si no hay (entrada por job), genera uno y lo logea.
8. **REST que retorna datos cross-tenant.** Aunque el JWT humano garantiza filtrado por tenant, los service tokens son cross-tenant. Cada endpoint interno valida el `X-Tenant-ID` recibido y filtra. Si el header no llega, retorna `400`.

### 7.5. Autenticación entre servicios

Modelo ya esbozado en §4.2.2; aquí se completa el lado cliente y el lifecycle del token.

#### 7.5.1. Emisión

- `iam-service` expone `POST /oauth/token` (OAuth 2.0 Client Credentials Grant).
- Cada servicio tiene un par `client_id` + `client_secret` por entorno (desarrollo, staging, producción). Almacenado en el secret manager (§12).
- Request: `grant_type=client_credentials`, `scope=<scopes-solicitados>`, `audience=<servicio-destino>`.
- Response: `access_token` (JWT RS256, TTL 15 min), `token_type=Bearer`, `expires_in=900`.

#### 7.5.2. Validación en el servidor

- El servicio destino valida la firma del JWT con la clave pública obtenida de `iam-service /.well-known/jwks.json` (cacheada 1 h).
- Validaciones obligatorias:
  - Firma criptográfica (RS256).
  - `iss == "iam-service"`.
  - `aud` incluye al servicio destino.
  - `exp > now`.
  - `sub` corresponde a un servicio conocido.
  - `scope` contiene el scope requerido por el endpoint.
- El servicio destino rechaza service tokens en rutas `/api/v1/` (públicas). Solo los acepta en `/internal/v1/`.
- El `tenant_id` no viene en el token (los service tokens son cross-tenant); viene en el header `X-Tenant-ID` del request y el servicio destino lo usa para filtrar.

#### 7.5.3. Cache y refresco del lado cliente

Cada cliente mantiene un singleton (`ServiceTokenCache`) por servicio destino que:

- Almacena el token vigente y su `exp`.
- Refresca **proactivamente** cuando faltan ≤ 5 min para `exp` (es decir, cada 10 min con TTL de 15 min).
- En caso de `401` desde el destino, descarta el token cacheado y refresca una vez antes de devolver el error al caller.
- Es thread-safe.

#### 7.5.4. Identidad del usuario humano en llamadas internas

Cuando una llamada interna ocurre porque el frontend disparó la acción que terminó llamando a otro servicio (p. ej. frontend → `nomina-service` → `presupuesto-service`), el servicio cliente propaga el `usuario_id` del JWT humano como header adicional `X-On-Behalf-Of: <user_id>`. El servicio destino:

- Lo persiste en `created_by_user_id` / `updated_by_user_id` si crea/edita.
- Lo incluye en logs y métricas para correlación.
- **No** lo usa para autorización; la autorización ya la hizo el servicio cliente con su scope.

### 7.6. Cliente HTTP: configuración estándar

Cada servicio publica una librería interna mínima (`gesprecon_http_client` o equivalente) que aplica todas las disciplinas de esta sección. Los servicios la usan en lugar de instanciar `httpx`/`requests` libremente.

#### 7.6.1. Timeouts

Todos los timeouts son **duros**. Si se exceden, el cliente aborta y deja que el circuit breaker y la lógica de degradación decidan qué hacer.

| Categoría de llamada | Connect timeout | Read timeout | Total budget |
|----------------------|-----------------|--------------|--------------|
| Lookup ligero (saldo, estado vigencia, tenant) | 1 s | 2 s | 3 s |
| Detalle puntual (empleado, comprobante, periodo resumen) | 1 s | 5 s | 6 s |
| Batch interno (resumen masivo, reconciliación) | 2 s | 30 s | 32 s |
| Operacional (JWKS, OAuth token) | 1 s | 3 s | 4 s |

Reglas adicionales:

- Sin retries dentro del read timeout: el timeout es por intento, no por solicitud lógica.
- En el header `Connection`, se respeta keep-alive del pool (ver §7.6.3).

#### 7.6.2. Cliente: librería y disciplina

- Stack base: **`httpx`** (Python) con cliente sincronizado para servicios Django + DRF y cliente async donde haya consumers async (workers de outbox/consumers de bus).
- Razón: API moderna, soporte async, HTTP/2 opcional, timeouts granulares.
- La librería interna envuelve `httpx.Client` y aplica:
  - Timeouts configurados por categoría.
  - Inyección de headers (`Authorization`, `X-Correlation-ID`, `X-Tenant-ID`, `X-On-Behalf-Of`, `Idempotency-Key` cuando aplica).
  - Circuit breaker (§7.8).
  - Métricas Prometheus (§7.11).
  - Logging estructurado.

#### 7.6.3. Connection pool

- Pool por proceso, por servicio destino. Tamaño inicial: 20 conexiones, máximo 100.
- Keep-alive habilitado.
- DNS resuelto en cada apertura de conexión inicial; TTL respetado.
- Lifetime máximo de conexión: 60 s, para que rotaciones del destino (deploy, IP nueva) se reflejen rápido.

#### 7.6.4. Service discovery

- En Docker Compose, los servicios se descubren por nombre DNS interno: `http://presupuesto-service:8000`, `http://nomina-service:8000`, etc.
- La URL base se inyecta por variable de entorno (`PRESUPUESTO_SERVICE_URL`). Sin hardcoding.
- TLS interno **no obligatorio** en F8 (la red Docker es privada); se evalúa para fase posterior junto con mTLS opcional. Comunicación con servicios fuera de la red Docker (DIAN, terceros) sí pasa por HTTPS.

#### 7.6.5. Headers inyectados automáticamente

Por cada llamada saliente, la librería añade:

| Header | Valor | Cuándo |
|--------|-------|--------|
| `Authorization: Bearer <service-token>` | service token vigente | Siempre |
| `X-Correlation-ID` | el correlation_id del request entrante o de la operación | Siempre |
| `X-Tenant-ID` | el tenant del flujo | Cuando el flujo es por tenant |
| `X-On-Behalf-Of` | `usuario_id` del JWT humano original | Cuando el flujo nace de una acción humana |
| `Idempotency-Key` | UUID v4 generado por el cliente | Solo en POST/PUT/DELETE retryables (§7.7) |
| `User-Agent` | `<servicio>/<version>` | Siempre |
| `Accept` | `application/json` | Siempre |

### 7.7. Idempotencia y reintentos

#### 7.7.1. Política por método

| Método | Reintento automático | Requisitos |
|--------|----------------------|------------|
| `GET` | Sí | — |
| `HEAD` | Sí | — |
| `OPTIONS` | Sí | — |
| `PUT` | Sí | Servidor declara idempotencia o cliente envía `Idempotency-Key`. |
| `DELETE` | Sí | Idem. |
| `POST` | Solo con `Idempotency-Key` | Cliente genera UUID v4 por intento lógico. |
| `PATCH` | Solo con `Idempotency-Key` | Idem. |

#### 7.7.2. Condiciones para reintentar

Se reintenta cuando ocurre **uno** de los siguientes:

- Error de red: connect timeout, read timeout, connection reset, DNS failure.
- Respuesta `502 Bad Gateway`, `503 Service Unavailable`, `504 Gateway Timeout`.
- Respuesta `408 Request Timeout`.
- Respuesta `429 Too Many Requests` (respetando `Retry-After`).

No se reintenta nunca en:

- Cualquier `4xx` excepto `408` y `429`.
- `500 Internal Server Error` sin más contexto (es ambiguo; se trata como fatal).
- `409 Conflict` con `code=IDEMPOTENCY_CONFLICT` (significa que el cliente envió un key reutilizado con body distinto; no se reintenta).

#### 7.7.3. Backoff

Backoff exponencial con jitter completo (full jitter):

```
delay_n = random(0, min(backoff_max, backoff_inicial * factor^n))
```

Defaults:

- `backoff_inicial = 200 ms`
- `factor = 2`
- `backoff_max = 2 s`
- `max_retries = 3`

Tope absoluto: el budget total de la llamada (§7.6.1) no se excede. Si el budget se agota a mitad de un retry, se aborta.

#### 7.7.4. Respeto al `Retry-After`

Cuando la respuesta es `429` o `503` con header `Retry-After`, el cliente espera **exactamente** ese tiempo en lugar del backoff calculado. Si excede el budget, aborta.

### 7.8. Circuit breaker

Obligatorio en cada cliente HTTP inter-servicio. Patrón estándar de tres estados.

#### 7.8.1. Estados

| Estado | Comportamiento |
|--------|----------------|
| **Cerrado** | Las llamadas pasan. Se cuentan éxitos y fallos. |
| **Abierto** | Las llamadas fallan inmediatamente sin tocar la red (`CircuitOpen` excepción local). Se evita martillar al destino caído. |
| **Semi-abierto** | Tras un cooldown, se permite un número limitado de llamadas trial. Si suficientes prueban éxito, el breaker se cierra; si fallan, vuelve a abierto. |

#### 7.8.2. Umbrales por defecto

| Parámetro | Valor |
|-----------|-------|
| Ventana de evaluación | últimas 20 llamadas (ventana deslizante) |
| Umbral para abrir | ≥ 50 % de fallos en la ventana **y** ≥ 5 fallos absolutos |
| Tiempo en abierto antes de pasar a semi-abierto | 30 s |
| Llamadas trial en semi-abierto | 3 |
| Éxitos requeridos para cerrar | 3 de 3 |
| Métricas que cuentan como "fallo" | timeout, 5xx, error de conexión |
| Métricas que NO cuentan | 4xx (decisión del cliente, no falla del servidor) |

Cada combinación `(servicio cliente, servicio destino, endpoint)` tiene su propio breaker. Esto evita que un endpoint lento del destino abra el breaker para endpoints sanos del mismo destino.

#### 7.8.3. Comportamiento al estar abierto

Cuando el breaker está abierto, el cliente **debe** elegir una de tres rutas explícitas:

1. **Fallar la operación con error de negocio.** Aplica cuando la dependencia es crítica (p. ej. `nomina-service` no puede aprobar sin validar vigencia con `presupuesto-service`). El error retorna al frontend con `code=DEPENDENCIA_NO_DISPONIBLE`.
2. **Degradar elegantemente.** Aplica cuando hay proyección local o caché razonable (p. ej. resolver `rubro_codigo` con `snapshot_rubros` aunque esté algo desactualizada).
3. **Encolar para reintento posterior.** Aplica en jobs batch que no son críticos en tiempo (reconciliación). Se persiste un pendiente y se reintenta cuando el breaker cierre.

Cuál de las tres se elige es decisión por endpoint, documentada en el código.

#### 7.8.4. Librería

`pybreaker` para clientes sincronizados. Para async se evalúa `purgatory` o un wrapper propio.

### 7.9. Caché local de respuestas seguras

Para reducir presión y latencia sobre endpoints de lectura, se permite caché local **acotado**:

| Recurso | TTL caché | Justificación |
|---------|-----------|----------------|
| JWKS de `iam-service` | 1 h | Llaves cambian con baja frecuencia; revocación es rara. |
| Estado de tenant (`GET /tenants/{id}/`) | 5 min | Cambia muy poco. |
| Estado de vigencia (`GET /vigencias/{anio}/estado/`) | 60 s | Cambia raramente. El consumidor crítico (creación de docs) acepta lag corto. |
| Saldo de rubro (`GET /rubros/{id}/saldo/`) | **0 s** (nunca) | Datos volátiles; cachear introduce riesgo de doble compromiso. |
| Detalle de empleado | 60 s | Atributos laborales cambian con baja frecuencia. |

Reglas:

- El cliente honra el header `Cache-Control` del servidor cuando está presente; los TTLs de la tabla son defaults solo si el servidor no lo dice.
- Los datos cacheados se invalidan al recibir el evento de cambio correspondiente (si lo hay). En ausencia de evento, expiran por TTL.
- El caché vive en proceso (LRU). No hay caché compartido por red para datos cross-service en F8.

### 7.10. Anti-acoplamiento

Reglas de uso disciplinado del cliente HTTP. Cualquier diseño que las viole se rechaza en revisión.

1. **Sin cadenas REST de profundidad > 2.** Si un servicio A llama a B y B necesita llamar a C **para responder a A**, el diseño está mal. B debe tener los datos localmente o el flujo debe ser asíncrono.
2. **Sin REST dentro de transacciones DB.** Una conexión PostgreSQL con `select_for_update` activo no espera por una respuesta HTTP. Hacer las llamadas REST antes y luego abrir la transacción con los datos ya en mano.
3. **Sin lookup individual en loops.** Endpoints de batch siempre que se itere sobre listas. Si el destino no tiene batch, se diseña antes de usarlo en cliente.
4. **Sin REST en handlers de evento.** Los handlers de evento pueden ser invocados con N segundos de delay; agregar REST en ese camino añade latencia y un nuevo punto de fallo. Solo se permite REST en handler de evento cuando es estrictamente necesario y el caller ha tomado el budget en cuenta.
5. **Cliente versionado.** El cliente HTTP de un destino tiene una versión semántica explícita y se compila contra el OpenAPI publicado del destino. Cambios incompatibles en el destino son detectados por CI antes de mergear (§10).
6. **Errores estructurados, no genéricos.** Cuando una llamada falla, el cliente devuelve una excepción de dominio (`PresupuestoUnavailable`, `VigenciaNotFound`, `SaldoInsuficiente`), no un `HTTPError` genérico. Los caller deciden con la excepción de dominio.
7. **Sin propagación silenciosa de excepciones del cliente.** Si `httpx.HTTPError` brota al ViewSet, se registra como bug. Toda excepción de cliente se traduce a excepción de dominio en la capa de servicio.

### 7.11. Observabilidad de llamadas REST internas

Cada llamada saliente emite:

| Métrica | Tipo | Etiquetas |
|---------|------|-----------|
| `http_client_requests_total` | counter | `service_cliente`, `service_destino`, `endpoint`, `method`, `status` |
| `http_client_request_duration_seconds` | histograma | idem |
| `http_client_retries_total` | counter | `service_cliente`, `service_destino`, `endpoint`, `reason` |
| `http_client_circuit_state` | gauge | `service_cliente`, `service_destino`, `endpoint` (valores: 0=cerrado, 1=semi-abierto, 2=abierto) |
| `http_client_circuit_transitions_total` | counter | idem + `from`, `to` |

Cada llamada se loguea con `correlation_id`, `service_destino`, `endpoint`, `method`, `status`, `duration_ms`, `retry_count`, `circuit_state` al concluir.

Span OpenTelemetry por llamada, hijo del span del request entrante (§11).

### 7.12. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Eventos por default; REST solo en los 10 casos listados en §7.3.
2. Service tokens OAuth 2.0 Client Credentials, RS256, TTL 15 min, refresco proactivo a los 10 min.
3. Los service tokens no llevan `tenant_id`; el tenant llega por header `X-Tenant-ID` (cross-tenant explícito).
4. `X-On-Behalf-Of` propaga la identidad del usuario humano original.
5. Cliente HTTP estándar `httpx` con librería interna `gesprecon_http_client`.
6. Timeouts duros por categoría (ligero/detalle/batch/operacional).
7. Reintentos solo para métodos idempotentes o con `Idempotency-Key`, máx 3, backoff exponencial con full jitter, tope 2 s entre reintentos.
8. Circuit breaker obligatorio por `(cliente, destino, endpoint)`, umbral 50 % / 20 llamadas / 5 fallos, 30 s en abierto, 3 trials para cerrar.
9. Cache local acotado con TTLs explícitos; saldo de rubro nunca se cachea.
10. Sin TLS obligatorio en red Docker interna durante F8; HTTPS para llamadas fuera de la red (DIAN, terceros).
11. Errores de cliente se traducen a excepciones de dominio antes de salir de la capa de servicio.

**Decisiones diferidas a secciones posteriores:**

- mTLS interno (evaluar para fase posterior a F8) → fuera de F8.
- Rotación operativa de `client_secret` y secret manager concreto → §12.
- Configuración exacta de Traefik / red Docker para resolución DNS y namespacing → §9.
- SLOs precisos por endpoint interno (latencia objetivo, error budget) → §11.

---

## 8. Estrategia de migración (strangler)

Esta sección define cómo se pasa del monolito Gesprecon actual a los cinco microservicios F8 **sin ventana de downtime grande**, sin perder eventos ni datos y con rollback explícito disponible en cada paso. Se aplica el patrón **strangler fig**: el monolito sigue operando mientras el servicio nuevo asume responsabilidades incrementales hasta que la rama del monolito puede desconectarse.

### 8.1. Filosofía: strangler fig pattern

El nombre proviene del higo estrangulador (Martin Fowler, 2004): una planta que crece alrededor de un árbol hasta reemplazarlo, sin tumbarlo en un solo evento. Aplicado al software:

1. **Nunca un big-bang.** No se apaga el monolito una noche y se enciende el microservicio la mañana siguiente. Esa estrategia no admite rollback realista cuando las pruebas son insuficientes.
2. **Coexistencia controlada.** Durante un periodo, ambos sistemas operan al mismo tiempo. El tráfico se desvía gradualmente.
3. **Reversibilidad por defecto.** Cada paso tiene un mecanismo de rollback documentado, probado y rápido.
4. **Tests E2E como red de seguridad.** Antes de cualquier movimiento, hay una batería automatizada que ejercita el flujo completo. Es el detector de regresiones.
5. **Una fase a la vez.** No se ejecutan dos extracciones en paralelo. Si F8.3 falla, no hay simultaneidad con F8.4 que complique el diagnóstico.

### 8.2. Vocabulario común a todas las fases

Conceptos que se repiten en cada fase. Se definen una sola vez aquí.

| Concepto | Definición |
|----------|------------|
| **Anti-corruption layer (ACL)** | Capa interna en el monolito que adapta su modelo y código existente al contrato del servicio nuevo. Aísla los modelos viejos del modelo nuevo y permite migrar sin reescribir el monolito completo. |
| **Doble escritura (dual-write)** | Durante una ventana acotada, una operación se aplica simultáneamente en el monolito **y** en el servicio nuevo. Permite que el servicio nuevo acumule estado equivalente al monolito sin tomar el control aún. |
| **Shadow mode** | Variante de doble escritura donde el servicio nuevo recibe el tráfico (lee/escribe en su DB) pero su respuesta **no se devuelve al cliente**; el cliente sigue recibiendo la respuesta del monolito. Sirve para validar correctitud sin riesgo de regresión visible. |
| **Cutover** | Momento en que el tráfico real pasa del monolito al servicio nuevo. Puede ser progresivo (por tenant, por porcentaje) o instantáneo (todos al tiempo). |
| **Backfill / hidratación** | Carga única que copia datos históricos del monolito al servicio nuevo antes del cutover. |
| **Reconciliación** | Job programado que compara estado del monolito y del servicio nuevo, reporta discrepancias y, según política, las corrige automáticamente o las alerta. |
| **Feature flag** | Bandera por tenant o global que decide si una petición la atiende el monolito o el servicio nuevo. Permite rollouts y rollbacks instantáneos sin redeploy. |
| **Criterios de listo** | Lista cerrada de condiciones que deben cumplirse para avanzar de etapa o cerrar la fase. Sin checklist verde, no se avanza. |

### 8.3. Visión general de las seis fases

Resumen ya esbozado en §0.3, ampliado aquí con dependencias y mecanismos clave.

| Fase | Servicio extraído | Mecanismo clave | Dependencias previas | Duración estimada |
|------|-------------------|-----------------|----------------------|-------------------|
| F8.0 | (ninguno) Preparación | Red de seguridad E2E, infra base, snapshot | — | 1 semana |
| F8.1 | `eventos-service` | Outbox relay añadido al monolito + bus consumer nuevo | F8.0 | 1 semana |
| F8.2 | `dian-service` | Shadow → cutover progresivo por tenant | F8.0, F8.1 | 2 semanas |
| F8.3 | `contabilidad-service` | ACL en monolito + shadow + reconciliación nocturna + cutover | F8.0, F8.1 | 3 semanas |
| F8.4 | `presupuesto-service` | ACL + doble escritura + reconciliación + cutover | F8.0, F8.1, F8.3 | 3-4 semanas |
| F8.5 | `nomina-service` | ACL + doble escritura + cutover por tenant | F8.0–F8.4 | 4 semanas |

Total: 14-16 semanas. Hito final: monolito sin lógica de cálculo de nómina ni de presupuesto/contabilidad/DIAN, solo módulos no financieros (contratación, comercial, beneficiarios, viáticos, comun, iam — esos viven o se extraen en fases posteriores fuera de F8).

### 8.4. Patrón aplicable a cualquier fase

Cada fase F8.X sigue las mismas cinco **etapas** y atraviesa las mismas cuatro **puertas de calidad** (gates). Las puertas no son ceremonia: cada una se aprueba con artefactos concretos y, si no pasa, se devuelve a la etapa anterior.

```
   ┌───────────┐   gate-1   ┌─────────┐   gate-2   ┌─────────┐   gate-3   ┌─────────┐   gate-4   ┌──────────────┐
   │ snapshot  │ ─────────► │  build  │ ─────────► │  shadow │ ─────────► │ cutover │ ─────────► │ decommission │
   └───────────┘            └─────────┘            └─────────┘            └─────────┘            └──────────────┘
        │                        │                      │                      │                       │
        │                        │                      │                      │                       │
        ▼                        ▼                      ▼                      ▼                       ▼
   foto del estado           servicio nuevo         doble escritura       tráfico real          ramas viejas
   actual + tests E2E        operativo, sin         + reconciliación      al servicio nuevo,    eliminadas del
   verdes en monolito        tráfico real           sin reflejarse al     monolito en standby   monolito; ACL
                                                    cliente                                     desmantelado
```

#### 8.4.1. Etapas

| Etapa | Qué pasa | Artefactos producidos |
|-------|----------|------------------------|
| **Snapshot** | Rama dedicada en monolito (`f8.X/snapshot-pre-split`). Fixtures y volcado de DB de referencia. Tests E2E verdes en CI. | Tag git, dump de DB, reporte de cobertura. |
| **Build** | El nuevo servicio queda funcional en aislamiento: contenedor levanta, migraciones aplicadas, semillas cargadas, suite de tests del servicio verde. Aún no recibe tráfico real. | Imagen Docker, registro en registry privado, OpenAPI publicado, JSON Schemas de eventos, dashboard de salud. |
| **Shadow** | Espejo del tráfico real. El servicio nuevo procesa lo mismo que el monolito, pero su resultado se compara, no se devuelve. Diferencias se loguean. | Reporte diario de divergencia (≤ 0,1 % aceptable). |
| **Cutover** | Feature flag por tenant flipa hacia el servicio nuevo. Comienza con 1 tenant piloto, sigue por cohortes, termina con el 100 %. Cada cohorte espera 48 h estables antes de avanzar. | Bitácora de cohortes con fecha de cutover, métricas, incidentes. |
| **Decommission** | Una vez 100 % en el servicio nuevo durante 14 días sin incidentes, se eliminan las rutas viejas del monolito, el ACL y los modelos no usados (`managed=False`). | PR de limpieza, reducción de tamaño de imagen, ADR actualizado. |

#### 8.4.2. Puertas de calidad

| Gate | Criterio mínimo |
|------|-----------------|
| **Gate-1: snapshot → build** | Tests E2E verdes, dump reproducible, plan de fase aprobado por owner. |
| **Gate-2: build → shadow** | Servicio levanta en 2 entornos (staging, sandbox prod), publica OpenAPI y JSON Schemas en repo, tests propios > 95 % cobertura. |
| **Gate-3: shadow → cutover** | < 0,1 % divergencia durante 7 días consecutivos, reconciliación nocturna sin alertas, rollback probado. |
| **Gate-4: cutover → decommission** | 100 % tráfico durante 14 días sin incidentes P1, métricas estables, dashboard verde. |

Cualquier gate que no pase devuelve al equipo a la etapa anterior. **No se "avanza con caveats"**.

### 8.5. F8.0 — Preparación

#### 8.5.1. Objetivo

Construir la red de seguridad y la infraestructura común antes de mover un solo servicio.

#### 8.5.2. Entregables

1. **Suite E2E de la nómina completa.** Ejercita: crear empleado → crear periodo → calcular → revisar → aprobar → ver CDP+RP creados → pagar → ver OP+PP+comprobante de egreso → consumir XML DIAN → validar comprobante PILA. Una corrida toma < 10 min y corre en CI en cada PR.
2. **Snapshot reproducible del monolito.** Rama `f8/snapshot-pre-split`, dump de DB con 1 tenant de referencia con datos representativos (12 meses de nómina, 50 empleados, prestaciones). Restauración a cero en < 15 min.
3. **Infraestructura base en VPS staging:**
   - RabbitMQ con management UI, queues durables.
   - Traefik con TLS Let's Encrypt y rutas placeholder.
   - Registry privado Docker (Harbor o equivalente, decisión en §9).
   - Postgres separado del de producción, listo para servicios nuevos.
   - Solución de logs centralizados (Loki o ELK, decisión en §11).
   - Prometheus + Grafana con dashboards base.
4. **Convenciones documentadas.** Estructura de exchanges/queues (§6), naming de service tokens (§7), versionado de eventos (§3), de APIs (§4) y de imágenes Docker (§10).
5. **Plantilla de servicio.** Skeleton Django listo para clonar: estructura DDD, settings por entorno, dockerfile multi-stage, makefile, GitHub Actions base, healthchecks, OpenAPI, métricas Prometheus, librería interna `gesprecon_http_client`.

#### 8.5.3. Criterios de listo

- E2E corre verde diariamente durante 5 días seguidos.
- Restaurar snapshot a entorno limpio toma < 15 min.
- RabbitMQ, Traefik, Postgres, registry, observabilidad accesibles vía DNS interno.
- Plantilla de servicio genera un "hola mundo" desplegable en < 1 h.

#### 8.5.4. Riesgos y mitigación

| Riesgo | Mitigación |
|--------|-----------|
| Tests E2E flakey | Pareo de tester + dev en F8.0; se documenta cada flake con root cause y se cierra. |
| Infra de staging diverge de producción | Compose declarativo idéntico en ambos entornos; solo cambian variables. |
| Demoras en provisión del VPS | Provisión iniciada en paralelo a F8.0 día 1. |

#### 8.5.5. Rollback

No aplica: F8.0 no modifica nada productivo. En el peor caso, se descarta el trabajo y se reinicia.

### 8.6. F8.1 — Extraer `eventos-service`

#### 8.6.1. Objetivo

Levantar `eventos-service` operativo en producción consumiendo el bus, sin tocar la lógica de negocio del monolito.

#### 8.6.2. Estado inicial

El monolito ya tiene tabla `domain_events` (introducida en F4.9) que recibe eventos durante las transacciones de negocio. Hoy se drenan in-process. Tras F8.1, se drenan al bus.

#### 8.6.3. Cambios concretos

1. **En el monolito:** se añade un componente nuevo `outbox_relay` (worker Django) que reemplaza al drenado in-process. Lee `domain_events` con advisory lock, publica a `gesprecon.events.topic` con publisher confirms y marca `published_at`. Idéntico al patrón §6.3, pero ejecutado dentro del monolito.
2. **Servicio nuevo:** `eventos-service` se suscribe a `gesprecon.events.audit.fanout` y a `gesprecon.events.dlx`, persiste en `eventos_auditados` y `dlq_eventos`. Expone API `/internal/v1/eventos/` (§4.3.5).

#### 8.6.4. ACL en el monolito

Mínimo: el outbox relay es el único componente nuevo. La lógica de negocio que genera eventos no se toca; sigue insertando en `domain_events` igual que hoy. El consumidor in-process previo (`process_outbox_jobs`) queda desactivado por flag.

#### 8.6.5. Etapas

- **Snapshot:** rama `f8.1/eventos-service-snapshot`, dump.
- **Build:** `eventos-service` corre en staging, consume audit fanout, expone API.
- **Shadow:** el monolito sigue drenando in-process **y** publica al bus en paralelo durante 72 h. Se compara que cada evento llegue tanto al drenado interno como al audit del servicio nuevo. Divergencia objetivo: 0.
- **Cutover:** se desactiva el drenado in-process. Solo el outbox relay publica al bus.
- **Decommission:** se elimina el código del drenado in-process.

#### 8.6.6. Criterios de listo

- 100 % de los eventos del monolito visibles en `eventos_auditados` durante 7 días.
- DLQ vacía o con eventos explicados.
- API de consulta funcional con < 200 ms p95.

#### 8.6.7. Rollback

Bandera `OUTBOX_PUBLISH_TO_BUS` apagada → el monolito vuelve al drenado in-process. `eventos-service` sigue corriendo en idle.

### 8.7. F8.2 — Extraer `dian-service`

#### 8.7.1. Objetivo

Mover la generación y el envío de nómina electrónica DIAN del monolito a `dian-service`, sin afectar el ciclo de nómina del monolito ni de los demás módulos.

#### 8.7.2. Estado inicial

El submódulo `apps/nomina/dian/` del monolito construye XML, firma, envía SOAP y guarda CUNE/errores. Está bien delimitado, con poca dependencia hacia el resto del monolito (consume periodos + empleados, produce documentos DIAN).

#### 8.7.3. Cambios concretos

1. **En el monolito:**
   - Se introduce un ACL en `apps/nomina/dian/acl/` que envuelve las llamadas a la lógica DIAN actual. Inicialmente delega en el código antiguo (no cambia comportamiento).
   - El consumidor del evento `nomina.aprobada.v1` (hoy un signal interno) se duplica: además de invocar la lógica DIAN local, espera a que `dian-service` la procese también (shadow).
2. **`dian-service`:** consume `nomina.aprobada.v1` del bus, hidrata su DB con la información del periodo (REST `/internal/v1/nomina/periodos/{id}/empleados-detalle/` al monolito durante migración; reemplaza por servicio nuevo cuando esté), genera XML, firma, envía, publica `nomina.electronica_generada.v1` y `nomina.electronica_enviada.v1`.

#### 8.7.4. Hidratación

- **Backfill:** comando `python manage.py hidratar_dian_desde_monolito` copia configuración DIAN por tenant, certificados (referenciados al vault), nóminas electrónicas históricas con sus CUNE.
- Plazo de ejecución previo al shadow: 1 día por tenant grande.

#### 8.7.5. ACL en el monolito

- Las funciones públicas `apps.nomina.dian.servicios.*` se redirigen al ACL.
- ACL traduce el formato de modelo Django del monolito al payload del evento o del REST al servicio nuevo.
- Tras decommission, las clases del monolito se eliminan y queda solo el consumidor del callback (`nomina.electronica_*.v1`).

#### 8.7.6. Doble escritura

Sí: durante shadow (semana 1), tanto el monolito como `dian-service` generan y envían XML. Para evitar duplicar el envío real a la DIAN, **el servicio nuevo opera contra el ambiente PRUEBAS de la DIAN** durante shadow, mientras el monolito sigue contra PRODUCCION. Tras el cutover, `dian-service` se conmuta a PRODUCCION y el monolito a no-op.

#### 8.7.7. Cutover

Progresivo por tenant. Bandera `DIAN_USA_SERVICIO_NUEVO[tenant_id]`. Orden: tenants pequeños → medianos → grandes. Mín. 48 h estables por cohorte.

#### 8.7.8. Criterios de listo

- < 0,1 % divergencia entre XML del monolito y XML del servicio nuevo durante 7 días.
- 100 % de tenants en cutover durante 14 días sin incidentes P1.
- `dian-service` con métricas verdes (latencia, error rate, DLQ vacía).

#### 8.7.9. Rollback

Flip de la bandera por tenant. El monolito retoma la generación.

### 8.8. F8.3 — Extraer `contabilidad-service`

#### 8.8.1. Objetivo

Mover toda la lógica de comprobantes contables, libros, plan de cuentas y cierres del monolito a `contabilidad-service`. Es la primera fase con doble escritura completa de datos transaccionales financieros.

#### 8.8.2. Estado inicial

El monolito genera comprobantes contables por signals síncronos disparados desde `apps/nomina`, `apps/presupuestal`, `apps/comercial`. F8.3 mueve la generación a `contabilidad-service` que reacciona a eventos.

#### 8.8.3. Cambios concretos

1. **En el monolito:**
   - Se introduce ACL en `apps/contabilidad/acl/`.
   - Los signals que crean comprobantes se redirigen al ACL.
   - El ACL, durante shadow, **también** publica un evento de "modelo viejo" al bus para que el servicio nuevo lo materialice en paralelo.
2. **`contabilidad-service`:** consume `nomina.pagada.v1`, `nomina.prestaciones_generadas.v1`, `nomina.retroactivo_generado.v1`, eventos `presupuesto.*` y `comercial.*`. Crea comprobantes idempotentemente por `origen_evento_id`. Mantiene libros, plan de cuentas, cierres.

#### 8.8.4. Hidratación

- Backfill de plan de cuentas, mapeo concepto→cuenta, mapeo rubro→cuenta, terceros contables.
- Backfill de comprobantes históricos: 12 meses por defecto. Para libros mayores se reconstruye al cargar.

#### 8.8.5. ACL en el monolito

- Los modelos `ComprobanteContable`, `DetalleComprobante`, `LibroDiario`, etc. quedan en el monolito como `managed=False` durante shadow (lectura desde la misma tabla, pero sin migraciones nuevas).
- Tras cutover, el monolito ya no escribe en esas tablas. Tras decommission, el ACL se borra y las clases también.

#### 8.8.6. Doble escritura

Sí: durante shadow, el monolito crea comprobantes en sus tablas y `contabilidad-service` crea los equivalentes en su DB. Reconciliación nocturna compara:

- Por `origen_aggregate_id` debe existir comprobante en ambos lados.
- Totales `total_debe`, `total_haber` deben coincidir centavo a centavo.
- Las cuentas usadas deben mapear (con el `mapeo_concepto_cuenta` del servicio nuevo).

Si hay divergencia, alerta y bug-fix en el ACL o en el servicio nuevo. El monolito sigue siendo la fuente de verdad hasta el cutover.

#### 8.8.7. Cutover

Big-bang por tenant (no progresivo intra-tenant) en una ventana de bajo tráfico (sábado madrugada). Razón: los libros y cierres requieren consistencia transaccional dentro del tenant. Tras el flip:

- Monolito ya no genera comprobantes; los signals viejos quedan apagados por bandera `CONTAB_USA_SERVICIO_NUEVO[tenant_id]`.
- `contabilidad-service` retoma escritura.

#### 8.8.8. Criterios de listo

- Reconciliación nocturna en 0 durante 7 noches.
- Libros del servicio nuevo reproducen los del monolito al centavo.
- Cierre mensual ejecutado al menos una vez en el servicio nuevo con paridad.

#### 8.8.9. Rollback

Flip de la bandera por tenant. El servicio nuevo se queda como audit. El monolito retoma la escritura. Documentos creados solo en el servicio nuevo se "reenvían" al monolito vía script de reconciliación inversa (parte de los entregables de la fase).

### 8.9. F8.4 — Extraer `presupuesto-service`

#### 8.9.1. Objetivo

Mover el ciclo presupuestal CDP → RP → OP → PP y los rubros/vigencias/modificaciones del monolito a `presupuesto-service`.

#### 8.9.2. Estado inicial

`apps/presupuestal` es el módulo más amplio (~90 modelos) y el más acoplado: lo consumen Nómina, Contratación (fuera de F8) y se enlaza con Contabilidad. Tras F8.3, Contabilidad ya consume eventos; aquí los productores de esos eventos cambian.

#### 8.9.3. Cambios concretos

1. **En el monolito:**
   - ACL en `apps/presupuestal/acl/`.
   - Las llamadas internas que crean CDP/RP/OP/PP por nómina se redirigen al ACL. Durante shadow, el ACL escribe en el monolito **y** publica eventos hacia `presupuesto-service`.
   - Contratación (que sigue en monolito) sigue creando CDPs vía ACL.
2. **`presupuesto-service`:** consume `nomina.aprobada.v1`, `nomina.pagada.v1`, `nomina.retroactivo_generado.v1`, `nomina.prestaciones_generadas.v1`. Crea/modifica rubros (vía endpoint público desde frontend, sin paso por monolito). Publica `nomina.documentos_presupuestales_generados.v1`.

#### 8.9.4. Hidratación

- Backfill de catálogo de rubros, vigencias, CDP/RP/OP/PP del año fiscal actual + el anterior. Vigencias cerradas se importan en read-only.
- Saldos se recalculan con el comando `recalcular_presupuesto_actual` del servicio nuevo.

#### 8.9.5. ACL en el monolito

- Modelos `RubroPresupuestal`, `CDP`, `RP`, `OP`, `PP`, `Modificacion` quedan en monolito como `managed=False` durante shadow.
- Operaciones lectoras (saldo, listado) viajan al servicio nuevo vía REST a partir del cutover.
- Operaciones escritoras desde Contratación (fuera de F8) pasan por el ACL que ahora delega al servicio nuevo vía REST.

#### 8.9.6. Doble escritura

Sí: igual mecanismo que F8.3. Reconciliación nocturna compara saldos, documentos por número, totales. Tolerancia: 0.

#### 8.9.7. Cutover

Big-bang por tenant en ventana de bajo tráfico. Después del cutover:

- `nomina-service` y `dian-service` y `contabilidad-service` ya consultan a `presupuesto-service` vía REST en lugar del monolito.
- El frontend redirige sus llamadas presupuestales al gateway → `presupuesto-service`.

#### 8.9.8. Criterios de listo

- Saldos reconciliados al centavo durante 14 días.
- Cierres de vigencia ejecutados en el servicio nuevo (al menos uno simulado).
- Latencia de `/internal/v1/presupuesto/rubros/{id}/saldo/` p95 < 200 ms.

#### 8.9.9. Rollback

Flip de la bandera por tenant. Igual mecanismo que F8.3. Riesgo más alto porque la cadena de dependientes es más larga.

### 8.10. F8.5 — Extraer `nomina-service`

#### 8.10.1. Objetivo

Última fase. Mover toda la lógica de nómina, prestaciones, liquidaciones, retroactivos del monolito a `nomina-service`. Cierre del alcance F8.

#### 8.10.2. Estado inicial

`apps/nomina` es la mayor cantidad de modelos (~160) y la pieza más crítica del dominio. Tras F8.4, todos los servicios que necesita ya están disponibles. El monolito ya no contiene presupuesto, contabilidad ni DIAN; nómina queda como única isla financiera.

#### 8.10.3. Cambios concretos

1. **En el monolito:**
   - ACL completo en `apps/nomina/acl/`.
   - Los endpoints públicos de nómina (calcular, revisar, aprobar, pagar) se redirigen al ACL. Inicialmente el ACL ejecuta la lógica vieja. Tras shadow, delega vía REST al servicio nuevo.
2. **`nomina-service`:** API completa de §4.3.1. Publica los 6 eventos del ciclo de nómina. Consume los 4 eventos de callback.

#### 8.10.4. Hidratación

- Catálogo de conceptos por tenant.
- Empleados activos + retirados de los últimos 5 años (por consulta de prestaciones).
- Periodos de los últimos 24 meses con sus liquidaciones, novedades, prestaciones, retroactivos.
- Desprendibles históricos se referencian por URI del storage; no se duplica el PDF.

#### 8.10.5. ACL en el monolito

- Modelos `PeriodoNomina`, `Empleado`, `Liquidacion`, `ConceptoNomina`, etc. quedan `managed=False` durante shadow.
- Las URLs `/api/nomina/*` del monolito redirigen al gateway → `nomina-service` tras cutover.

#### 8.10.6. Doble escritura

Sí, pero con un matiz: durante shadow el cálculo se ejecuta en ambos sistemas, se comparan **liquidación por empleado** (no solo totales) y la divergencia se loguea con detalle. Esta es la validación más estricta de todo F8 porque la sensibilidad de errores es la más alta (afecta sueldos individuales).

Tolerancia de divergencia: 0 centavos en producción. Cualquier diferencia se trata como bug crítico antes de avanzar.

#### 8.10.7. Cutover

Progresivo por tenant. Cohorte 1: tenants pequeños (< 20 empleados). Cohorte 2: medianos. Cohorte 3: grandes. Cada cohorte: 14 días estables antes de avanzar.

#### 8.10.8. Criterios de listo

- 14 días de cada cohorte sin divergencia.
- Liquidaciones de prestaciones (junio/diciembre) reproducidas al centavo.
- Liquidación definitiva de al menos un empleado en cutover.
- DIAN aceptando los XML generados por el servicio nuevo desde el ambiente PRODUCCION sin diferencias.

#### 8.10.9. Rollback

Flip de la bandera por tenant. Si ya hubo nóminas pagadas en el servicio nuevo, se reescriben en el monolito mediante script de reconciliación inversa documentado en la fase. Riesgo: el rollback en F8.5 es el más caro; por eso la barra de aceptación es la más alta.

### 8.11. Plan de rollback general

Resumen transversal. El detalle por fase está en cada §8.X.9; aquí se consolida la lógica común.

#### 8.11.1. Mecanismo de rollback

Tres herramientas, en orden de complejidad creciente:

1. **Feature flag por tenant.** Apaga la nueva ruta. Inmediato (< 5 min). Disponible en todas las fases. Es el preferido.
2. **Redeploy del monolito a versión previa.** Si la nueva ruta del monolito (ACL nuevo) introduce un bug. Tiempo: 5-15 min.
3. **Reconciliación inversa.** Si el servicio nuevo escribió datos no reflejados en el monolito, scripts dedicados los reescriben en el monolito antes de volver a confiar en él.

#### 8.11.2. Punto de no-retorno por fase

| Fase | Punto de no-retorno | Razón |
|------|---------------------|-------|
| F8.0 | No aplica | Solo preparación. |
| F8.1 | Tras eliminar drenado in-process del monolito | Ya no hay path alterno; volver requiere redeploy. Mitigable en <30 min. |
| F8.2 | Tras desactivar generación DIAN en monolito | Reinstalar requiere redeploy + replay de eventos perdidos. Plazo: horas. |
| F8.3 | Tras 14 días sin incidentes y eliminación de signals en monolito | Reconciliación inversa de comprobantes nuevos. Plazo: 1 día. |
| F8.4 | Tras 14 días sin incidentes y eliminación de modelos `managed=False` | Reescribir documentos presupuestales en monolito. Plazo: 1-2 días. |
| F8.5 | Tras 14 días sin incidentes en última cohorte | Reescribir nóminas pagadas. Plazo: 2-3 días. |

#### 8.11.3. Ensayo de rollback

Cada fase incluye un **drill de rollback** en staging antes del cutover de producción. No se permite cutover sin haber probado el rollback al menos una vez en datos reales del entorno de pruebas. El drill se documenta en la bitácora de la fase.

### 8.12. Riesgos operativos transversales

Lista de riesgos que pueden aparecer en cualquier fase. Mitigación cubierta en §13 a nivel de riesgo top-10; aquí se documentan los específicos a migración.

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Divergencia silenciosa entre monolito y servicio nuevo en shadow | media | alto | Reconciliación nocturna con alerta; tolerancia 0; runbook de diagnóstico. |
| Eventos perdidos durante cutover | baja | alto | Outbox + at-least-once + replay desde audit log (§6.7). |
| ACL crece descontroladamente y queda permanente | media | medio | Decommission obligatorio dentro de los 30 días post-cutover; se mide en métricas. |
| Doble escritura genera latencia que rompe SLA del monolito | media | medio | ACL escribe asíncronamente al bus; nunca espera al servicio nuevo en línea crítica. |
| Pérdida de cobertura E2E durante refactor | media | alto | Tests E2E se mantienen verdes en cada PR; bloqueo de merge si fallan. |
| Cutover en pleno cierre contable | alta | crítico | Calendarios de cutover prohíben últimos 5 y primeros 5 días hábiles del mes. |
| Personal único conoce un dominio | alta | medio | Pair programming + doc por cada fase; bitácora de aprendizaje. |
| Disparidad de zonas horarias / festivos | baja | bajo | Servicios reusan librería `gesprecon_commons` con `festivos_colombianos.py` (sin cambios). |
| Migración del catálogo de conceptos | media | medio | Backfill validado vs monolito con script `diff_catalogos`. |
| Cambio regulatorio DIAN durante F8.2 | baja | alto | Versión del XML congelada durante shadow; si la DIAN publica nueva resolución, se pausa el avance hasta absorber el cambio en ambos lados. |

### 8.13. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Strangler fig con cinco etapas (snapshot → build → shadow → cutover → decommission) y cuatro gates entre ellas.
2. Orden de fases: F8.0 → F8.1 → F8.2 → F8.3 → F8.4 → F8.5. Sin paralelismo entre fases.
3. Tests E2E como red de seguridad obligatoria, verdes en CI antes de cualquier movimiento.
4. Feature flag por tenant como mecanismo primario de cutover y rollback.
5. Doble escritura con reconciliación nocturna a tolerancia 0 en F8.3, F8.4, F8.5.
6. Cutover progresivo por cohortes en F8.2 y F8.5; big-bang por tenant en F8.3 y F8.4 (con ventana controlada).
7. ACL temporal con vida útil máxima 30 días post-cutover; decommission obligatorio.
8. Drill de rollback obligatorio en staging antes de cutover de producción.
9. Calendarios de cutover prohíben últimos 5 y primeros 5 días hábiles del mes (evitar interferir con cierres).
10. Outbox del monolito se conecta al bus en F8.1 con el mismo patrón que los servicios nuevos.

**Decisiones diferidas a secciones posteriores:**

- Solución concreta de registry privado (Harbor / GitLab / GHCR) → §10.
- Tooling de reconciliación (script propio vs producto) → §11.
- Calendario absoluto por fase con fechas → bitácora del documento tras aprobación.
- Procedimiento operativo detallado de cada incidente posible → §13 y §14.

---

## 9. Infraestructura

Esta sección define la topología de despliegue de los cinco servicios F8 sobre **Docker Compose + Traefik en un VPS único** (decisión cerrada desde §0). Cubre red interna, gateway, contenedores, bases de datos por servicio, RabbitMQ, storage de archivos, variables de entorno, secretos, recursos del VPS, alta disponibilidad "light" dentro de un solo host y backups. No incluye archivos YAML completos; se documentan fragmentos ilustrativos solo cuando son inevitables.

### 9.1. Visión general de la topología

- **Un VPS único** por entorno (`staging`, `production`). Cada entorno corre su propio Compose stack.
- **Una red Docker bridge interna** llamada `gesprecon-net` que conecta todos los contenedores.
- **Traefik** como único entrypoint público (puertos 80/443). Termina TLS, hace routing por host/path, aplica middlewares (CORS, rate limit, autenticación de borde), bloquea rutas internas.
- **Cinco servicios aplicativos** (`nomina-service`, `presupuesto-service`, `contabilidad-service`, `dian-service`, `eventos-service`). Cada uno con al menos un contenedor `web` (Gunicorn) y, en los productores, un contenedor `worker` (outbox relay + consumidores de bus).
- **Cinco instancias de PostgreSQL**, una por servicio, en su propio contenedor con volumen persistente.
- **Un RabbitMQ** con plugins `management` y `rabbitmq_consistent_hash_exchange` habilitados, volumen persistente.
- **Un volumen `gesprecon-storage`** para archivos binarios (PDFs de desprendibles, XML DIAN, respuestas DIAN, dumps temporales). Montado como subdirectorios en los servicios que lo requieren.
- **Servicios externos al alcance F8** (`iam-service`, `core-platform`) consumidos por DNS interno o por hostname externo según el entorno.

### 9.2. Diagrama de red y flujo de tráfico

```
                                Internet
                                   │
                                   ▼ HTTPS:443 / HTTP:80→443
                       ┌───────────────────────┐
                       │       Traefik         │
                       │  TLS · routing · ACME │
                       │  CORS · rate limit    │
                       │  /internal/* → DROP   │
                       └────────────┬──────────┘
                                    │
            ════════════════════════╪════════════════════════════
                       gesprecon-net (bridge interno)
            ════════════════════════╪════════════════════════════
                                    │
   ┌──────────────┬─────────────────┼─────────────────┬──────────────┐
   ▼              ▼                 ▼                 ▼              ▼
 nomina-       presupto-         contab-           dian-          eventos-
  web (x2)      web (x2)          web (x2)         web (x1)        web (x1)
 + worker      + worker          + worker         + worker        + consumer
   │              │                 │                │              │
   ▼              ▼                 ▼                ▼              ▼
 pg-nomina    pg-presupto       pg-contab        pg-dian         pg-eventos
  + vol         + vol             + vol            + vol           + vol
   │              │                 │                │              │
   └──────────────┴────────┬────────┴────────────────┴──────────────┘
                           │ AMQP:5672
                           ▼
                      ┌──────────┐
                      │ RabbitMQ │ + vol
                      │ mgmt UI  │ (puerto solo interno)
                      └──────────┘

                      ┌─────────────────────────────────────────┐
                      │  Volumen compartido: gesprecon-storage   │
                      │   /xml-dian   /pdf-desprendibles         │
                      │   /respuestas-dian   /tmp                │
                      │  (montado read/write donde corresponde)  │
                      └─────────────────────────────────────────┘

                      ┌─────────────────────────────────────────┐
                      │  Stack de observabilidad (§11)           │
                      │   Prometheus · Grafana · Loki · Tempo   │
                      └─────────────────────────────────────────┘
```

#### 9.2.1. Flujos típicos

1. **Petición pública**: navegador → DNS → IP del VPS → Traefik (TLS, CORS, rate limit) → servicio destino vía red `gesprecon-net`.
2. **Llamada interna REST**: servicio A → DNS interno (`http://presupuesto-service-web:8000`) → servicio B. Traefik **no participa** en tráfico interno; los servicios se hablan directo por la red Docker.
3. **Publicación de evento**: servicio productor → AMQP a `rabbitmq:5672` → exchange `gesprecon.events.topic` → queues de consumidores.
4. **Lectura de archivo**: servicio (`dian-service` o `nomina-service`) → volumen `gesprecon-storage` montado en su contenedor.
5. **Backup nocturno**: cron en el host → contenedor efímero con `pg_dump` por DB + snapshot del volumen RabbitMQ + snapshot del storage → upload a object storage off-site (S3 o equivalente).

### 9.3. Convenciones de nombrado

#### 9.3.1. Contenedores

Formato: `<servicio>-<rol>-<entorno>` o `<servicio>-<rol>` cuando el entorno se desprende del stack.

| Tipo | Patrón | Ejemplos |
|------|--------|----------|
| Servicio aplicativo web | `<servicio>-web` | `nomina-web`, `presupuesto-web` |
| Worker del servicio | `<servicio>-worker` | `nomina-worker`, `contabilidad-worker` |
| Base de datos | `pg-<servicio>` | `pg-nomina`, `pg-presupuesto` |
| Broker | `rabbitmq` | (único) |
| Gateway | `traefik` | (único) |
| Stack observabilidad | `prometheus`, `grafana`, `loki`, `tempo` | (uno cada uno) |

Cada contenedor declara explícitamente `container_name` para evitar nombres generados por Compose y para que los logs sean predecibles.

#### 9.3.2. Redes

| Red | Tipo | Propósito |
|-----|------|-----------|
| `gesprecon-net` | bridge | Comunicación entre todos los servicios y la infraestructura. |
| `traefik-net` | bridge (externa) | Conexión entre Traefik y los servicios web (alternativa a `gesprecon-net`; se decide en §9.13 si se separa o no). |

Por defecto F8 usa una sola red `gesprecon-net` para simplicidad. La separación en dos redes (frontend/backend) se evalúa cuando el número de servicios crezca.

#### 9.3.3. Volúmenes

| Volumen | Montado por | Propósito |
|---------|-------------|-----------|
| `pg-nomina-data` | `pg-nomina` | Datos PostgreSQL del servicio nómina. |
| `pg-presupto-data` | `pg-presupuesto` | Datos PostgreSQL del servicio presupuesto. |
| `pg-contab-data` | `pg-contabilidad` | Datos PostgreSQL del servicio contabilidad. |
| `pg-dian-data` | `pg-dian` | Datos PostgreSQL del servicio DIAN. |
| `pg-eventos-data` | `pg-eventos` | Datos PostgreSQL del servicio eventos. |
| `rabbitmq-data` | `rabbitmq` | Definiciones, queues persistentes, mnesia. |
| `gesprecon-storage` | `nomina-*`, `dian-*` | XML DIAN, PDFs, respuestas. |
| `traefik-certs` | `traefik` | Certificados Let's Encrypt. |
| `prometheus-data` | `prometheus` | Series temporales. |
| `loki-data` | `loki` | Logs estructurados. |

Todos son **named volumes** gestionados por Docker. No se usan bind mounts en producción (excepto para configuración como Traefik file provider y certificados).

#### 9.3.4. Labels de Traefik

Cada servicio aplicativo expone su routing via labels Docker estándar de Traefik. Convención mínima:

```
traefik.enable=true
traefik.http.routers.<servicio>.rule=Host(`api.gesprecon.local`) && PathPrefix(`/api/v1/<dominio>/`)
traefik.http.routers.<servicio>.entrypoints=websecure
traefik.http.routers.<servicio>.tls.certresolver=letsencrypt
traefik.http.routers.<servicio>.middlewares=cors@file,ratelimit@file,deny-internal@file
traefik.http.services.<servicio>.loadbalancer.server.port=8000
```

Reglas:

- Cada servicio declara **solo** sus rutas públicas (`/api/v1/`).
- Las rutas `/internal/v1/` **no se enrutan** desde Traefik. La regla `Host && PathPrefix` no las incluye y, por defensa en profundidad, un middleware global `deny-internal@file` retorna 404 si alguna petición externa intenta acceder.
- `/health/live` y `/health/ready` se exponen sin autenticación a través de Traefik solo para herramientas de monitoreo externo (rate limit estricto).
- `/metrics` **no** se expone vía Traefik; queda accesible solo en la red interna desde Prometheus.

### 9.4. Traefik como gateway

#### 9.4.1. Responsabilidades

| Responsabilidad | Detalle |
|-----------------|---------|
| Terminación TLS | Cert resolver Let's Encrypt (HTTP-01 challenge). Renovación automática. |
| Routing por host + path | `api.<entorno>.gesprecon.local` para API pública; `app.<entorno>.gesprecon.local` para frontend; `rabbitmq.<entorno>...` y `grafana.<entorno>...` para tooling restringido (IP allowlist + basic auth). |
| CORS | Middleware global con orígenes explícitos por entorno (§4.1.10). |
| Rate limit perimetral | 100 req/s burst, 50 sostenido por IP (§4.1.9). |
| Bloqueo de paths internos | Middleware que retorna 404 si la URL contiene `/internal/v1/`. |
| Inyección de `X-Correlation-ID` | Si el request no trae el header, Traefik lo genera. |
| Logs de acceso estructurados | JSON, enviados a Loki. |

#### 9.4.2. Middlewares definidos

| Middleware | Tipo | Ámbito |
|------------|------|--------|
| `cors@file` | `headers` | global, configuración por entorno |
| `ratelimit@file` | `rateLimit` | global |
| `deny-internal@file` | `replacePathRegex` + `errors` o `headers` con condición | global |
| `auth-rabbitmq-ui@file` | `basicAuth` | solo para el management UI de RabbitMQ |
| `ipallow-tooling@file` | `ipWhiteList` | restringe Grafana / RabbitMQ UI a IPs del equipo |
| `correlation-id@file` | `plugin` o configuración propia con `headers` | global |

#### 9.4.3. Healthcheck del propio Traefik

- Traefik expone `:8080/ping` para que el orquestador detecte caídas.
- Métricas Prometheus expuestas en endpoint dedicado, solo accesible internamente.

### 9.5. Servicios aplicativos

#### 9.5.1. Forma de cada servicio

Cada servicio se compone de al menos dos contenedores:

| Contenedor | Imagen | Comando | Propósito |
|------------|--------|---------|-----------|
| `<servicio>-web` | imagen del servicio | `gunicorn config.wsgi --bind 0.0.0.0:8000 --workers <N>` | API HTTP (REST). |
| `<servicio>-worker` | misma imagen | `python manage.py run_workers` (engloba outbox relay + consumers de bus) | Trabajo asíncrono. |

Servicios pequeños (`dian-service`, `eventos-service`) pueden fusionar `web` y `worker` en un solo contenedor con threading interno; el patrón estándar es separar.

#### 9.5.2. Healthchecks Docker

| Endpoint | Frecuencia | Timeout | Retries | Acción |
|----------|------------|---------|---------|--------|
| `/health/live` | 10 s | 2 s | 3 | Restart si falla. |
| `/health/ready` | 5 s | 2 s | 3 | Marca unhealthy → Traefik deja de enrutar. |

El worker expone un endpoint similar en un puerto dedicado (`:9000/health`) que reporta estado del relay y de los consumers AMQP.

#### 9.5.3. Restart policy

`restart: unless-stopped` por defecto. En el plano de gestión se documenta que apagar un contenedor con `docker stop` es la única forma de impedir su reinicio automático.

#### 9.5.4. Logging driver

`json-file` con `max-size: 10m`, `max-file: 3` por contenedor. Un sidecar **Promtail** (parte de Loki) recolecta los logs JSON y los envía al agregador. Detalle en §11.

#### 9.5.5. Límites de recursos (orientativos)

Tamaños iniciales pensados para un VPS único bien dimensionado (ver §9.10). Se ajustan tras observar carga real.

| Contenedor | CPU límite | Memoria límite | Réplicas |
|------------|------------|----------------|----------|
| `nomina-web` | 1.0 | 1 GB | 2 |
| `nomina-worker` | 0.5 | 768 MB | 1 |
| `presupuesto-web` | 1.0 | 1 GB | 2 |
| `presupuesto-worker` | 0.5 | 512 MB | 1 |
| `contabilidad-web` | 1.0 | 1 GB | 2 |
| `contabilidad-worker` | 0.5 | 512 MB | 1 |
| `dian-web` | 0.5 | 512 MB | 1 |
| `dian-worker` | 0.5 | 512 MB | 1 |
| `eventos-web` | 0.5 | 512 MB | 1 |
| `eventos-consumer` | 0.5 | 768 MB | 1 |
| `traefik` | 0.5 | 256 MB | 1 |
| `rabbitmq` | 1.0 | 2 GB | 1 |
| `pg-nomina` | 2.0 | 4 GB | 1 |
| `pg-presupuesto` | 2.0 | 4 GB | 1 |
| `pg-contabilidad` | 2.0 | 4 GB | 1 |
| `pg-dian` | 1.0 | 2 GB | 1 |
| `pg-eventos` | 1.0 | 2 GB | 1 |

Los límites se declaran como `deploy.resources.limits` y `deploy.resources.reservations`. El reservation es el mínimo garantizado y se usa típicamente al 50 % del límite.

### 9.6. PostgreSQL por servicio

#### 9.6.1. Una instancia por servicio

Decisión cerrada desde §0. Cinco contenedores PG, cada uno con su volumen, su usuario propietario y su backup independiente. La aislación operativa supera el costo adicional de RAM.

Versión: **PostgreSQL 16** (o última LTS al momento del despliegue; criterio: igual a la que use el monolito en producción).

#### 9.6.2. Esquemas dentro de cada DB

Aunque cada DB es exclusiva de un servicio, se mantiene la convención de §5.1: cada servicio crea un esquema explícito (`nomina`, `presupuesto`, etc.) y deja `public` para extensiones. Esto facilita herramientas comunes (vista de pg_stat) y migraciones.

#### 9.6.3. Configuración base

Valores iniciales para servicios web típicos. Cada DB ajusta según carga observada.

| Parámetro | Valor inicial |
|-----------|---------------|
| `max_connections` | 100 |
| `shared_buffers` | 25 % de la memoria del contenedor |
| `effective_cache_size` | 50 % de la memoria del contenedor |
| `work_mem` | 16 MB |
| `maintenance_work_mem` | 256 MB |
| `wal_level` | `replica` (habilita PITR) |
| `archive_mode` | `on` |
| `archive_command` | script que copia WAL a `gesprecon-storage/pg-wal/<servicio>/` (luego se sube a object storage) |
| `checkpoint_timeout` | 10 min |
| `random_page_cost` | 1.1 (SSD) |
| `track_io_timing` | `on` |
| `track_functions` | `pl` |

`pg_stat_statements` habilitado por defecto.

#### 9.6.4. Volumen y persistencia

Cada `pg-<servicio>-data` es un volumen nombrado. La estructura interna sigue el default de la imagen oficial.

### 9.7. RabbitMQ

#### 9.7.1. Modo

**Single-node** durante F8. Cluster multi-nodo se evalúa post-F8 si la carga lo justifica o si se requiere HA real.

Versión: **RabbitMQ 3.13+** (compatible con quorum queues, aunque en F8 se usan classic queues durables; se evalúa migración a quorum queues post-F8).

#### 9.7.2. Plugins habilitados

- `rabbitmq_management` (UI + API). Acceso solo desde IPs allowlisted vía Traefik con basic auth.
- `rabbitmq_consistent_hash_exchange` (necesario para `events.hash.<consumer>` en §6.4).
- `rabbitmq_prometheus` (métricas).

#### 9.7.3. Definiciones

Las definiciones (exchanges, queues, bindings, vhosts, usuarios, permisos) se versionan en el repositorio como JSON (`rabbitmq/definitions.json`) y se cargan al arrancar el contenedor con `--load-definitions`. Cambios se aplican vía:

1. PR en el repo con el JSON actualizado.
2. CI valida sintaxis y aplica diff en staging.
3. Promoción a producción tras smoke test.

#### 9.7.4. Vhosts y usuarios

| Vhost | Propósito |
|-------|-----------|
| `/gesprecon` | Único en F8. Aloja todos los exchanges/queues. |

Usuarios:

| Usuario | Permisos | Uso |
|---------|----------|-----|
| `admin` | full | Solo operación humana. Acceso vía management UI. |
| `nomina-svc`, `presupuesto-svc`, `contabilidad-svc`, `dian-svc`, `eventos-svc` | publish/consume restringido a sus exchanges y queues | Producción y consumo. Credenciales en secret manager. |
| `monitoring` | read-only métricas | Prometheus. |

#### 9.7.5. Volumen y persistencia

`rabbitmq-data` aloja `mnesia` (metadatos) y los mensajes persistentes en disco. Tamaño inicial: 20 GB. Las queues `audit-all` con tope alto (`x-max-length=1e6`) consumen la mayor parte.

#### 9.7.6. Backups

- Definiciones: exportadas diariamente vía `rabbitmqctl export_definitions` al `gesprecon-storage/rabbitmq-backups/` y luego a object storage.
- Mensajes persistentes: snapshot del volumen cada 6 h. RPO efectivo: 6 h.
- Restore: restaurar volumen + cargar definiciones. Tiempo objetivo de recuperación: 30 min.

### 9.8. Storage de archivos

#### 9.8.1. Volumen `gesprecon-storage`

Estructura de directorios:

```
gesprecon-storage/
├── xml-dian/<tenant_id>/<periodo_id>/<empleado_id>.xml
├── xml-dian-respuestas/<tenant_id>/<nomina_electronica_id>.xml
├── pdf-desprendibles/<tenant_id>/<periodo_id>/<empleado_id>.pdf
├── pdf-reportes/<tenant_id>/<reporte_id>.pdf
├── pg-wal/<servicio>/            (WAL archivos antes de subir a object storage)
├── rabbitmq-backups/             (export de definiciones)
└── tmp/                          (scratch space, limpiado por cron)
```

Se monta en los servicios que escriben/leen archivos con paths específicos:

- `nomina-web`, `nomina-worker`: `pdf-desprendibles`, `pdf-reportes`, `tmp`.
- `dian-web`, `dian-worker`: `xml-dian`, `xml-dian-respuestas`, `tmp`.
- Backups (jobs cron): acceso completo.

#### 9.8.2. Object storage off-site

Cada archivo que se considera "definitivo" (XML DIAN aceptado, PDF de desprendible aprobado) se replica a object storage externo (S3, Backblaze B2 o equivalente). Decisión específica del proveedor se cierra en la operacionalización; F8 fija solo la interfaz:

- Una librería interna `gesprecon_storage` con dos backends (`local`, `object_storage`).
- En desarrollo: solo backend local. En producción: ambos (escribe local + replica async).

#### 9.8.3. Certificados DIAN

Caso especial. Los `.p12` **no se almacenan** en el volumen general. Viven en el secret manager (§9.9.3) y se montan en `dian-service` como archivo tmpfs cuando se necesita firmar; nunca se persiste el binario en disco del contenedor.

### 9.9. Variables de entorno y secretos

#### 9.9.1. Separación obligatoria

| Categoría | Ejemplos | Cómo se inyecta |
|-----------|----------|-----------------|
| Configuración no sensible | `DEBUG`, `LOG_LEVEL`, `PRESUPUESTO_SERVICE_URL`, `RABBITMQ_HOST` | Variables de entorno en Compose (`environment:`). Se versionan en el repo en archivos `.env.<entorno>.example`. |
| Secretos | `DATABASE_URL` (con password), `JWT_SIGNING_KEY`, `RABBITMQ_PASSWORD`, `CLIENT_SECRET_*`, `DIAN_VAULT_KEY` | Secret manager. **Nunca** en git. Se inyectan en runtime al arrancar el contenedor. |

#### 9.9.2. Decisión propuesta de secret manager

Tres alternativas evaluadas. Cada una se documenta con pros/contras; la **propuesta primaria** es **SOPS + age**, refinable según la operación.

| Opción | Pros | Contras |
|--------|------|---------|
| **SOPS + age** (propuesta) | Secretos cifrados se versionan en git. Cero infra adicional. Llaves personales por operador. CLI estándar. Bien con Compose. | Rotación manual. Operador debe tener la clave age. Fugas locales si la clave del operador se compromete. |
| **Doppler** | Gestionado, UI web, integración con Compose mediante `doppler run`. Audit log central. | Dependencia de servicio externo. Costo recurrente. Acoplamiento a vendor. |
| **HashiCorp Vault** | Estándar industria, rotación automática, secretos dinámicos. Auditoría granular. | Operación compleja. Justifica su costo solo con muchos secretos y equipos grandes. |

Criterio para revisión: si en el futuro hay > 3 operadores con rotaciones frecuentes o auditoría legal estricta, se reevalúa hacia Vault.

#### 9.9.3. Inyección en runtime

Con SOPS + age, el flujo es:

1. Repositorio contiene `secrets/<entorno>.enc.yaml` cifrado.
2. Operador con clave age ejecuta `sops -d secrets/<entorno>.enc.yaml > .env.runtime` justo antes de `docker compose up -d` (se borra el archivo claro tras arrancar).
3. Alternativa más robusta para F8 final: un sidecar `secrets-loader` corre antes del servicio, monta los secretos como variables de entorno o como archivos tmpfs, y termina.
4. Certificados DIAN (`.p12`): cifrados con sops, descifrados a tmpfs montado solo en `dian-service`, eliminados al stop.

#### 9.9.4. Rotación

- Tokens AMQP por servicio: rotación cada 6 meses o ante incidente.
- `JWT_SIGNING_KEY` de `iam-service`: rotación cada 12 meses (con JWKS soporta múltiples llaves activas).
- `client_secret` OAuth (service tokens): rotación trimestral.
- Passwords de PostgreSQL: rotación cada 6 meses, coordinada con downtime planeado.
- Certificados DIAN: vigencia regulatoria (la DIAN dicta).

Toda rotación queda registrada en bitácora.

### 9.10. Recursos del VPS

#### 9.10.1. Total estimado

Sumando los límites de §9.5.5:

| Recurso | Suma de límites | Holgura (40 %) | Recomendado para el VPS |
|---------|-----------------|----------------|--------------------------|
| CPU | ~14 vCPU | +6 | **16 vCPU** |
| RAM | ~22 GB | +10 | **32 GB** |
| Disco | ~300 GB | +200 | **500 GB SSD NVMe** |
| Red | 1 Gbps | — | 1 Gbps |

Espacio en disco se reparte aprox. así: 5 × 50 GB PG = 250 GB; RabbitMQ 30 GB; storage 100 GB; observabilidad 50 GB; sistema 50 GB; holgura 20 GB.

#### 9.10.2. Crecimiento

El plan asume hasta 50 tenants pequeños/medianos. Cuando el VPS se queda corto, las opciones son:

1. Escalado vertical (subir vCPU/RAM del VPS) — preferible mientras sea simple.
2. Sacar PostgreSQL a un servidor dedicado.
3. Sacar RabbitMQ a un cluster dedicado.
4. Múltiples VPS con un servicio por host.

F8 no implementa (1)-(4); deja la arquitectura preparada para hacerlas en fase posterior sin redesplegar el modelo.

### 9.11. Alta disponibilidad "light" dentro de un solo VPS

#### 9.11.1. Qué sí cubre F8

- **Réplicas múltiples de servicios web sin estado.** `nomina-web` corre con 2 réplicas; si una cae, Traefik enruta a la otra mientras Docker reinicia la caída.
- **Healthchecks que sacan del balanceo** servicios no listos.
- **Restart policy `unless-stopped`** en todos los contenedores.
- **Outbox como buffer** ante caídas del broker (el servicio sigue aceptando peticiones; los eventos se acumulan en la tabla y se publican cuando RabbitMQ vuelve).
- **DLQ + replay manual** ante caídas de consumidores (§6.7).
- **Backups regulares** (§9.12) con recuperación documentada.

#### 9.11.2. Qué NO cubre F8

- **HA multi-VPS o multi-region.** El VPS es punto único de fallo. Recuperación en caso de pérdida total del VPS es por **restore desde backups** en un VPS nuevo, no por failover automático.
- **PostgreSQL en modo réplica activa.** Hay archivado WAL para PITR, pero no hay réplica en hot standby. Justificable post-F8.
- **RabbitMQ en cluster.** Single-node con persistencia y backups.
- **Zero-downtime upgrades sin perder peticiones en vuelo.** Hay rolling restart del servicio web por réplicas, pero el worker tiene una sola instancia y su restart es ventana corta de no-procesamiento (mitigado por outbox + queues).

#### 9.11.3. Objetivos de continuidad (informales hasta §11)

| Indicador | Objetivo en F8 | Comentario |
|-----------|----------------|------------|
| RPO (Recovery Point Objective) | 1 h en BD; 6 h en RabbitMQ; 1 h en storage | Limitado por frecuencia de backups. |
| RTO (Recovery Time Objective) | 2 h tras pérdida total del VPS | Si los backups están off-site y el operador tiene runbook. |
| Disponibilidad mensual objetivo | 99,5 % por servicio | Equivalente a ~3,6 h de downtime al mes. SLOs formales en §11. |

### 9.12. Estrategia de backups

#### 9.12.1. Frecuencias y retención

| Recurso | Frecuencia | Herramienta | Retención local | Retención off-site |
|---------|------------|-------------|------------------|---------------------|
| PostgreSQL (cada servicio) | `pg_dump` cada 6 h + WAL archiving continuo | `pg_dump`, `archive_command` | 7 días | 30 días, mensual a 1 año |
| RabbitMQ definiciones | diaria | `rabbitmqctl export_definitions` | 30 días | 90 días |
| RabbitMQ datos (volumen) | snapshot cada 6 h | `docker run --rm` con tar | 24 h | 7 días |
| `gesprecon-storage` (archivos) | sync incremental cada 1 h | `restic` o `rclone` | 7 días | indefinido por documento |
| Configuración (compose, traefik) | versionada en git | git | — | — |
| Secretos cifrados | versionada en git con sops | git | — | — |

#### 9.12.2. Object storage off-site

Cada backup local se replica a object storage externo (S3-compatible). Los archivos viajan cifrados en reposo y en tránsito.

#### 9.12.3. Pruebas de restore

Restore se prueba mensualmente en un VPS sandbox: restaurar las 5 DBs, RabbitMQ y storage desde los backups del día anterior, luego ejecutar la suite E2E del monolito completa. Si la prueba falla, alerta P1 y se itera.

#### 9.12.4. Cron y orquestación

Cron del host VPS dispara los jobs. Cada job:

1. Se ejecuta en contenedor efímero.
2. Loguea inicio y fin a Loki.
3. Reporta éxito/fallo a Prometheus (`backup_last_success_timestamp`).
4. Alerta P1 si no se ha registrado éxito en 2× el periodo esperado.

### 9.13. Despliegue y operación

#### 9.13.1. Estructura de archivos del repo de infra

```
infra/
├── compose/
│   ├── docker-compose.base.yml          # servicios comunes (Traefik, RabbitMQ, observabilidad)
│   ├── docker-compose.services.yml      # los 5 microservicios
│   ├── docker-compose.dev.yml           # overrides para desarrollo local
│   ├── docker-compose.staging.yml       # overrides para staging
│   └── docker-compose.production.yml    # overrides para producción
├── traefik/
│   ├── traefik.yml                      # static config
│   └── dynamic/*.yml                    # middlewares, certs, routers extra
├── rabbitmq/
│   └── definitions.json
├── postgres/
│   └── postgresql.conf.template
├── secrets/
│   ├── staging.enc.yaml
│   └── production.enc.yaml
└── scripts/
    ├── backup-postgres.sh
    ├── backup-rabbitmq.sh
    ├── restore.sh
    └── deploy.sh
```

Composición: `docker compose -f compose/docker-compose.base.yml -f compose/docker-compose.services.yml -f compose/docker-compose.<entorno>.yml up -d`.

#### 9.13.2. Comandos operativos clave

- `make deploy ENV=production` — pull de imágenes + up -d + healthcheck wait.
- `make rollback ENV=production VERSION=<tag>` — re-deploy con tag previo.
- `make logs SERVICE=nomina-web` — tail de logs.
- `make backup-now` — fuerza backup inmediato.
- `make restore-drill` — corre el drill de restore en sandbox.

#### 9.13.3. Entornos

| Entorno | VPS | DBs | Frontend URL | Propósito |
|---------|-----|-----|--------------|-----------|
| `development` | local del desarrollador | locales | localhost:5173 | Desarrollo |
| `staging` | VPS staging | PG en VPS | staging.gesprecon.local | QA, E2E, drills |
| `production` | VPS producción | PG en VPS | app.gesprecon.local | Producción |

### 9.14. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Docker Compose + Traefik en VPS único como mecanismo de despliegue.
2. Red única `gesprecon-net` (bridge); separación frontend/backend evaluada post-F8.
3. Traefik termina TLS, hace routing, aplica CORS, rate limit, CORS, bloquea `/internal/v1/` externo.
4. Servicio aplicativo = contenedor `web` + contenedor `worker` (con excepción fusionable para servicios chicos).
5. PostgreSQL 16, una instancia por servicio, con WAL archiving habilitado.
6. RabbitMQ 3.13+ single-node con plugins `management`, `consistent_hash_exchange`, `prometheus`.
7. Volumen único `gesprecon-storage` para archivos (XML, PDF, WAL temporal, dumps).
8. SOPS + age como secret manager primario propuesto; alternativas documentadas (Doppler, Vault).
9. Backups con tabla de frecuencias y retención; drill mensual obligatorio; off-site a object storage cifrado.
10. HA "light": réplicas múltiples web + healthchecks + restart automático + outbox como buffer. **No** HA multi-VPS en F8.
11. Tamaño VPS recomendado: 16 vCPU / 32 GB RAM / 500 GB SSD por entorno.
12. Compose dividido en `base + services + <entorno>` con overrides.

**Decisiones diferidas a secciones posteriores:**

- Stack de observabilidad concreto (Prometheus + Grafana + Loki + Tempo vs alternativas) → §11.
- Configuración detallada de pipelines CI/CD que construyen y despliegan a este stack → §10.
- SLOs por servicio y alertmanager → §11.
- Procedimientos paso a paso de incident response → §13 y §14.
- Política de rotación de claves age del operador y custodia → §12.

---

## 10. CI/CD

Esta sección fija la estrategia de integración y despliegue continuos para los cinco servicios F8: organización del repositorio, pipelines por servicio, validaciones automáticas, versionado de imágenes y contratos, promoción entre entornos y rollback. El alcance es **diseño conceptual y operativo**; no se publican workflows YAML completos.

### 10.1. Estrategia de repositorio: monorepo con paths-filter

#### 10.1.1. Decisión

**Monorepo** con paths-filter en CI para activar pipelines solo de los servicios tocados. **Sin polyrepo**.

#### 10.1.2. Comparativa

| Criterio | Monorepo con paths-filter (elegido) | Polyrepo (descartado) |
|----------|--------------------------------------|------------------------|
| Cambios atómicos cross-service | ✅ Un único PR para refactor que toca varios | ❌ N PRs coordinados |
| Refactorización de contratos compartidos | ✅ Cambio + consumidores en un commit | ❌ Riesgo de divergencia temporal |
| Librerías compartidas (`gesprecon_commons`, `gesprecon_http_client`) | ✅ Importadas como subpath | ❌ Necesitan publicación y versionado |
| Aislamiento de pipelines | ✅ Con `paths-filter` solo corre lo afectado | ✅ Por construcción |
| Permisos granulares | ⚠️ CODEOWNERS por carpeta | ✅ Permisos por repo |
| Onboarding de un desarrollador nuevo | ✅ Un único clone | ❌ Múltiples repos |
| Tooling de búsqueda y refactor | ✅ `grep` global, IDE indexa todo | ❌ Salta de repo |
| Riesgo de "todo o nada" en producción | ⚠️ Mitigado por imágenes versionadas independientes | ✅ Cada servicio aislado |
| Tamaño del repo | ⚠️ Crece, pero manejable con shallow clones y sparse checkout | ✅ Cada repo pequeño |
| Tiempo de CI en cambios chicos | ✅ Equivalente con paths-filter | ✅ Por construcción |

#### 10.1.3. Justificación

- Equipo único (Eduardo + IA + colaboradores ocasionales). Polyrepo no aporta aislamiento que no tengamos.
- Cambios cross-service son frecuentes durante F8 (ACLs, contratos, eventos). Monorepo elimina la fricción de coordinar N PRs.
- Tooling de paths-filter (GitHub Actions `dorny/paths-filter`, GitLab `rules:changes`) está maduro y permite que CI ignore servicios no tocados.
- Las imágenes Docker se versionan y publican **independientemente por servicio**, así que el "todo o nada" de despliegue no aplica: cada servicio se despliega con su tag.

### 10.2. Estructura del monorepo

```
gesprecon/
├── README.md
├── CLAUDE.md                            # ya existente
├── docs/                                # ya existente (incluye F8_*.md)
├── contracts/
│   ├── events/
│   │   ├── v1/
│   │   │   ├── nomina.calculada.json
│   │   │   ├── nomina.aprobada.json
│   │   │   └── ... (10 archivos)
│   │   └── v2/                          # cuando aparezca
│   ├── openapi/
│   │   ├── _common.v1.json
│   │   ├── nomina-service.v1.json
│   │   ├── presupuesto-service.v1.json
│   │   ├── contabilidad-service.v1.json
│   │   ├── dian-service.v1.json
│   │   └── eventos-service.v1.json
│   └── README.md
├── shared/
│   ├── gesprecon_commons/               # librería compartida (festivos, decimales, datetime)
│   ├── gesprecon_http_client/           # cliente REST con circuit breaker, etc.
│   └── gesprecon_storage/               # backends local + object storage
├── services/
│   ├── nomina-service/
│   │   ├── apps/                        # estructura DDD
│   │   ├── config/
│   │   ├── tests/
│   │   ├── pyproject.toml
│   │   ├── Dockerfile
│   │   └── Makefile
│   ├── presupuesto-service/
│   ├── contabilidad-service/
│   ├── dian-service/
│   └── eventos-service/
├── frontend/                            # ya existente (monorepo de UI)
├── infra/                               # estructura definida en §9.13
├── monolito/                            # el monolito Django actual mientras F8 avanza
├── .github/
│   └── workflows/
│       ├── service-pipeline.yml         # plantilla reutilizable
│       ├── nomina-service.yml
│       ├── presupuesto-service.yml
│       ├── contabilidad-service.yml
│       ├── dian-service.yml
│       ├── eventos-service.yml
│       ├── monolito.yml
│       ├── frontend.yml
│       ├── infra.yml
│       └── contracts.yml
└── tools/
    ├── openapi-diff.sh
    ├── jsonschema-diff.sh
    └── release.sh
```

Reglas:

- `services/<servicio>/` es **autocontenido**: tiene su `Dockerfile`, su `pyproject.toml`, sus migraciones, su test suite. Puede ser desarrollado en aislamiento.
- `shared/` se consume vía `pip install -e ../../shared/<paquete>` en desarrollo y se embebe en la imagen final por COPY en el `Dockerfile`.
- `contracts/` es la **fuente de verdad** del contrato. Cualquier cambio en eventos u OpenAPI ahí dispara validaciones (§10.6).
- `monolito/` convive con los servicios durante F8. Se elimina tras F8.5 + decommission.

### 10.3. Pipeline por servicio: etapas

Cada servicio tiene un workflow propio (en `.github/workflows/<servicio>.yml`) que invoca la plantilla reutilizable `service-pipeline.yml`. La plantilla ejecuta las siguientes etapas en orden:

```
   ┌───────┐   ┌──────┐   ┌──────────┐   ┌──────────────┐   ┌──────────┐   ┌──────┐   ┌────────┐
   │ setup │ → │ lint │ → │  tests   │ → │ contract     │ → │  build   │ → │ scan │ → │ publish│
   │       │   │      │   │ + cov.   │   │ validations  │   │  image   │   │      │   │  +tag  │
   └───────┘   └──────┘   └──────────┘   └──────────────┘   └──────────┘   └──────┘   └────────┘
                                                                                            │
                                                                                            ▼
                                                                                  ┌──────────────┐
                                                                                  │   deploy     │
                                                                                  │  (staging)   │
                                                                                  └──────────────┘
                                                                                            │ (manual approval)
                                                                                            ▼
                                                                                  ┌──────────────┐
                                                                                  │   deploy     │
                                                                                  │ (production) │
                                                                                  └──────────────┘
```

#### 10.3.1. setup

- Checkout (shallow clone).
- Cache de dependencias (`~/.cache/pip`, `~/.cache/uv`, capas Docker BuildKit).
- Paths-filter: si no hubo cambios en `services/<servicio>/`, `shared/`, `contracts/` ni en el propio workflow, el pipeline corta aquí con success.

#### 10.3.2. lint

- `ruff check` (estilo + bugs).
- `black --check` (formato).
- `pyright` (type checking estricto).
- Reporte JSON adjunto al PR.

Tiempo objetivo: < 60 s.

#### 10.3.3. tests + cobertura

- `pytest --cov=apps --cov-report=xml --cov-report=term` con plugins relevantes.
- Cobertura mínima por servicio: **80 %** global, **95 %** en módulos críticos (`domain/services/*`, `application/use_cases/*`).
- Tests de integración con DB y RabbitMQ ephemeros (servicios levantados por `pytest-docker` o `testcontainers-python`).
- Reportes adjuntos al PR con badge de cobertura.

Tiempo objetivo: < 8 min.

#### 10.3.4. contract validations

Detalle en §10.6. Aquí se ejecuta:

- `openapi-diff` contra `main` para detectar cambios incompatibles.
- `jsonschema-diff` para los eventos.
- Validación de que el OpenAPI generado por `drf-spectacular` coincide con el publicado en `contracts/openapi/<servicio>.v1.json`.
- Si hay desalineación o cambio incompatible no documentado, el pipeline falla.

Tiempo objetivo: < 30 s.

#### 10.3.5. build image

- `docker buildx build` multi-arquitectura opcional (en F8 solo `linux/amd64`).
- Multi-stage: stage de build con dependencias completas; stage final con runtime mínimo.
- Etiquetado en este paso: `gesprecon/<servicio>:sha-<gitsha7>` (siempre) + tag SemVer si el commit tiene tag git (release).
- Capas cacheadas con `--cache-from` desde la última build de `main`.

Tiempo objetivo: < 3 min con cache, < 7 min sin cache.

#### 10.3.6. scan (seguridad)

- **Trivy** (o **Grype**) escanea la imagen contra CVEs y misconfiguraciones.
- **Bandit** sobre el código Python.
- **detect-secrets** sobre el árbol (paranoid: garantiza que no se filtró ningún token).
- Política: bloqueo en CVE **High** o **Critical** sin justificación documentada en `security/exceptions.yml`.

Tiempo objetivo: < 90 s.

#### 10.3.7. publish + tag

- Push de la imagen al **registry privado** (decisión final en §10.4.4, propuesta GHCR o registry self-hosted).
- Si el commit es un **release** (tag git `nomina-service-v1.2.3`), se etiqueta también con SemVer.
- En `main`, además se etiqueta como `<servicio>:main` (tracking branch).
- Manifest firmado con **cosign** (opcional en F8, recomendado).

#### 10.3.8. deploy (staging)

- Automático tras éxito en `main`.
- Compose en VPS staging recibe el nuevo tag vía mecanismo de deploy de §10.7.
- Tras deploy, se ejecuta **smoke test** automático (3-5 endpoints clave) y se publica el resultado.
- Si smoke falla → rollback automático al tag anterior y alerta.

#### 10.3.9. deploy (production)

- **Manual approval** obligatorio (reviewer distinto al autor del PR si hay más de un operador).
- Misma mecánica que staging.
- Smoke test obligatorio post-deploy.
- Cualquier fallo del smoke dispara rollback automático.

### 10.4. Versionado de imágenes Docker

#### 10.4.1. Formato de tag

| Tag | Cuándo se aplica | Mutabilidad |
|-----|------------------|-------------|
| `gesprecon/<servicio>:sha-<gitsha7>` | Cada build exitosa | inmutable |
| `gesprecon/<servicio>:<major>.<minor>.<patch>` | Release (tag git) | inmutable |
| `gesprecon/<servicio>:<major>.<minor>` | Release | mutable: apunta al último patch |
| `gesprecon/<servicio>:<major>` | Release | mutable: apunta a la última minor.patch |
| `gesprecon/<servicio>:main` | Merge a `main` | mutable: apunta al último build de `main` |
| `gesprecon/<servicio>:staging` | Tras deploy a staging exitoso | mutable |
| `gesprecon/<servicio>:production` | Tras deploy a producción exitoso | mutable |

Reglas:

- En staging y producción **se pinea siempre por sha o SemVer exacto**, nunca por tag mutable. Los tags mutables existen solo para tooling humano (ver qué hay en staging).
- El registry guarda imágenes durante un mínimo de 90 días o las últimas 30 builds por servicio, lo que sea mayor.

#### 10.4.2. SemVer del servicio

Se aplica SemVer 2.0.0 a cada servicio independientemente:

- `MAJOR` — cambio incompatible en API REST pública o en eventos publicados (ventana de deprecación según §3.7 y §4.1.1).
- `MINOR` — feature compatible (campo opcional añadido, endpoint nuevo).
- `PATCH` — bug fix, refactor interno, mejora sin cambio de contrato.

Cada release crea un tag git `<servicio>-v<MAJOR>.<MINOR>.<PATCH>` que dispara el pipeline de release.

#### 10.4.3. Changelogs

Cada servicio mantiene `services/<servicio>/CHANGELOG.md` en formato Keep-a-Changelog. Actualizado en el PR de release.

#### 10.4.4. Registry privado

Decisión propuesta: **GHCR (GitHub Container Registry)** mientras el repo viva en GitHub, con `imagePullSecrets` configurados en el VPS. Alternativa para self-host: **Harbor** en el mismo VPS o en uno auxiliar.

Criterio para revisión:

- Si el costo de GHCR crece o se requiere total soberanía → migrar a Harbor.
- Si en algún momento se separa el código en repos distintos sin GitHub, GHCR ya no aplica.

### 10.5. Versionado de contratos (eventos y OpenAPI)

#### 10.5.1. Origen único

`contracts/events/v<N>/*.json` y `contracts/openapi/<servicio>.v<N>.json` son la **fuente de verdad** del contrato. Cualquier cambio:

- Pasa por PR.
- Dispara el workflow `contracts.yml`.
- Valida compatibilidad hacia atrás según las reglas de §3.7 (eventos) y §4.1.1 (REST).
- Si rompe compatibilidad y el cambio es por `v2`, se exige actualizar `MIGRATION_NOTES.md` en el mismo PR.

#### 10.5.2. Sincronización servicio ↔ contrato

- En cada build del servicio, el pipeline ejecuta `python manage.py spectacular --file /tmp/openapi.yaml` y compara con `contracts/openapi/<servicio>.v1.json`. Si hay diferencia, el pipeline falla obligando a actualizar el contrato en el mismo PR.
- Para eventos, cada productor declara en su código (`apps/<modulo>/domain/events/`) los esquemas Pydantic que generan los eventos; un test los serializa, los valida contra el JSON Schema correspondiente en `contracts/events/v1/` y falla si hay desfase.

### 10.6. Validaciones automáticas

Resumen consolidado de todas las validaciones que CI corre, además de tests unitarios e integración.

| Validación | Herramienta | Cuándo se ejecuta | Bloquea merge |
|------------|-------------|--------------------|----------------|
| Estilo y bugs Python | `ruff` | Cada PR | sí |
| Formato | `black --check` | Cada PR | sí |
| Tipado | `pyright` (modo estricto) | Cada PR | sí |
| Tests + cobertura | `pytest --cov` | Cada PR | sí |
| Compatibilidad OpenAPI | `openapi-diff` vs `main` | Cada PR que toca `contracts/openapi/` o el servicio | sí (si rompe) |
| Schema generado vs publicado | `drf-spectacular` + diff | Cada PR del servicio | sí |
| Compatibilidad JSON Schema de eventos | `jsonschema-diff` | Cada PR que toca `contracts/events/` o productor de eventos | sí (si rompe) |
| Validación de payload Pydantic vs Schema | Test integrado | Cada PR del productor | sí |
| Imagen Docker (CVEs) | `trivy image` | Tras build | sí en High/Critical sin excepción documentada |
| Seguridad estática Python | `bandit` | Cada PR | sí en High |
| Detección de secretos | `detect-secrets` | Pre-commit + CI | sí |
| Linter de Dockerfile | `hadolint` | Cada PR | warn |
| Linter de Compose | `docker compose config` | PR a `infra/` | sí |
| Linter de Traefik dynamic | `traefik schema --validate` o equivalente | PR a `infra/traefik/` | warn |
| Linter de migraciones Django | `python manage.py makemigrations --check --dry-run` | PR del servicio | sí |
| Smoke E2E post-deploy | Suite curada de tests | Tras cada deploy a staging y producción | sí (rollback automático) |

#### 10.6.1. Política sobre fallos de validación

Ningún PR se mergea con validación bloqueante en rojo. Excepciones requieren:

- Justificación en el PR (descripción del por qué).
- Aprobación explícita de un revisor con permiso de override.
- Issue de seguimiento abierto que corrija la causa raíz dentro de 14 días.

### 10.7. Pipeline del repo `infra/`

`infra/` tiene su propio pipeline (`infra.yml`) con etapas distintas a las de un servicio.

#### 10.7.1. Etapas

| Etapa | Validación |
|-------|------------|
| Lint | `docker compose config` validates each entorno, `traefik schema`, `yamllint` |
| Plan | Genera "diff de despliegue": qué tags cambiarán al aplicar este commit. Sin efectos. |
| Apply staging | Conecta al VPS staging vía SSH (clave en secret), ejecuta `make deploy ENV=staging` |
| Smoke | Suite reducida post-deploy |
| Apply production | Manual approval. Idéntico a staging con `ENV=production` |
| Smoke production | Igual. Si falla, `make rollback ENV=production VERSION=<previo>` automático |

#### 10.7.2. Integración con `make`

Los comandos definidos en §9.13.2 (`make deploy`, `make rollback`, `make backup-now`, `make restore-drill`) son invocados desde CI. Mismo comando ejecutado por el operador localmente y por CI: cero divergencia.

### 10.8. Promoción entre entornos

#### 10.8.1. Flujo

```
   PR → main (CI verde, contratos validados)
            │
            ▼
   build + scan + publish (imagen :sha-<gitsha7> + :main)
            │
            ▼
   deploy automático a staging
            │
            ▼
   smoke test staging
            │
   [verde]  │  [rojo → rollback automático + alerta]
            ▼
   tag SemVer (manual o por release-please)
            │
            ▼
   publish con tag :<MAJOR>.<MINOR>.<PATCH>
            │
            ▼
   PR de promoción a producción (cambia el tag pineado en infra/)
            │
            ▼
   manual approval
            │
            ▼
   deploy a producción
            │
            ▼
   smoke test producción
            │
   [verde]  │  [rojo → rollback automático + alerta P1]
            ▼
   merge cerrado, registro en bitácora
```

#### 10.8.2. Tagging de imagen en producción

El archivo `infra/compose/docker-compose.production.yml` referencia las imágenes con SemVer exacto:

```
image: gesprecon/nomina-service:1.4.2
```

Promover a una versión nueva es un PR sobre este archivo (revisable, auditable). Nunca se promueve cambiando un tag mutable.

#### 10.8.3. Window de despliegue

- Staging: cualquier hora.
- Producción: ventanas declaradas (martes a jueves, 10:00 a 16:00 hora Bogotá). Fuera de ventana solo emergencias.
- Bloqueos automáticos: el pipeline rechaza deploy a producción durante:
  - Últimos 5 días hábiles del mes.
  - Primeros 5 días hábiles del mes.
  - Periodo declarado de cierre fiscal anual.

Reglas alineadas con §8.12.

### 10.9. Estrategia de rollback

#### 10.9.1. Mecanismo

Rollback = redeploy con un tag SemVer anterior. Tres herramientas:

1. **`make rollback ENV=production VERSION=<tag-anterior>`** ejecutado por operador → expone el tag y aplica.
2. **Rollback automático tras smoke test fallido**: el pipeline detecta el fallo y aplica el tag previo (almacenado en `infra/compose/.last-known-good`).
3. **Feature flag por tenant** del §8.11 — para casos donde el problema no se ataca a nivel de servicio sino de tenant específico.

#### 10.9.2. Datos detrás del rollback

Rollback de imagen **no implica rollback de migraciones**. Cada cambio de esquema debe ser **forward-compatible** dentro de la misma `MINOR`:

- Añadir tablas o columnas opcionales: sí.
- Eliminar columnas/tablas: pasa por ventana `MINOR` con feature flag (`old_column` deprecated; eliminada en la siguiente `MINOR`).
- Migración destructiva: solo en `MAJOR`, coordinada con plan de §8.

Esto garantiza que rollback de imagen no requiere `migrate --backward` (operación frágil).

#### 10.9.3. Bitácora obligatoria

Cada rollback queda registrado en `infra/ROLLBACK_LOG.md` con: fecha, servicio, tag origen, tag destino, motivo, persona que lo ejecutó. La bitácora se revisa mensualmente.

### 10.10. Secretos en CI

#### 10.10.1. Qué necesita CI

| Secreto | Uso |
|---------|-----|
| Token al registry (`GHCR_TOKEN` o equivalente) | Push de imágenes |
| Clave SSH al VPS (staging y producción) | Deploy |
| Clave **age** del entorno | Descifrar `secrets/<entorno>.enc.yaml` para inyectar al Compose |
| Token a object storage | Subir backups en pipelines de mantenimiento |
| Token a cosign (opcional) | Firma de imágenes |

#### 10.10.2. Cómo se guardan

- En **GitHub Actions Secrets** (o equivalente del proveedor de CI). Cifrados en reposo, accesibles solo por workflows aprobados.
- Sin secretos en el código, sin secretos en el log (los runners aplican masking automático; CI redobla con `set-secret-mask`).
- Rotación de cada secreto coordinada con la rotación operacional (§9.9.4). Cada rotación dispara una corrida exitosa en staging antes de promover.

#### 10.10.3. Aislamiento entre entornos

- Workflow de staging no tiene acceso a secretos de producción.
- Workflow de producción protegido por entornos GitHub (`environments`) con reviewers obligatorios.
- Cualquier flag o configuración que mezcle entornos en el mismo job está prohibida.

### 10.11. Caching y aceleración

Para mantener tiempos de CI bajos:

- **Cache de dependencias Python** keyed por `pyproject.toml` y `uv.lock`.
- **Docker BuildKit cache** apuntando al registry (`--cache-from type=registry,ref=...`).
- **Cache de mypy/pyright** keyed por contenido + dependencias.
- **Cache de pytest**: solo en jobs de PR donde el reuse aporta; en `main` y release los tests corren limpios.
- **Concurrency groups** por rama: cancela builds obsoletos cuando llega un push nuevo en el mismo PR.

Tiempo objetivo total por servicio en un PR sin tocar dependencias: **< 6 min**. Sin cache: **< 12 min**.

### 10.12. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Monorepo con paths-filter; sin polyrepo en F8.
2. Estructura del repo definida en §10.2.
3. Pipeline por servicio en 9 etapas: setup, lint, tests, contract validations, build, scan, publish, deploy staging, deploy production (manual).
4. SemVer por servicio independiente; tags inmutables `sha-<gitsha7>` y mutables auxiliares (`main`, `staging`, `production`) solo para tooling humano.
5. Producción se pinea por SemVer exacto en `infra/compose/docker-compose.production.yml`. Nunca tags mutables.
6. Registry propuesto GHCR; alternativa Harbor.
7. Contratos (`contracts/events/`, `contracts/openapi/`) como fuente de verdad; CI valida sincronización con el código.
8. Validaciones bloqueantes: lint, tipos, tests, cobertura, openapi-diff, jsonschema-diff, scan de imagen, detect-secrets, makemigrations --check.
9. Smoke test obligatorio post-deploy en staging y producción, con rollback automático ante fallo.
10. Migraciones siempre forward-compatible dentro de la misma `MINOR`; sin `migrate --backward` en rollback.
11. Ventanas de despliegue: martes a jueves 10:00-16:00 Bogotá; bloqueos automáticos en últimos/primeros 5 días hábiles del mes.
12. Bitácora `ROLLBACK_LOG.md` obligatoria con revisión mensual.

**Decisiones diferidas a secciones posteriores:**

- Política completa de firma de imágenes con cosign y verificación en pull → fase posterior, opcional en F8.
- Alertas y métricas detalladas de salud de pipelines → §11.
- Procedimiento granular de incident response cuando un deploy a producción falla → §13.
- Lista exacta de smoke tests por servicio → §14.

---

## 11. Observabilidad

Esta sección define cómo se observa el sistema en producción: los **tres pilares** (logs, métricas, trazas), el stack concreto, la correlación cross-service, los SLOs, las alertas y la organización de los dashboards. El objetivo es que, ante cualquier incidente, una sola persona pueda llegar de "algo falló" a "esta línea de código en este servicio para este tenant" en minutos, no en horas.

### 11.1. Pilares y stack

Los tres pilares se tratan como **complementarios**, no como alternativas:

| Pilar | Pregunta que responde | Herramienta |
|-------|------------------------|-------------|
| **Logs** | *¿Qué pasó exactamente en este request o en este job?* | **Loki** (almacén) + **Promtail** (recolección) + **Grafana** (consulta) |
| **Métricas** | *¿Cómo se comporta el sistema en agregado a lo largo del tiempo?* | **Prometheus** (almacén + scrape) + **Grafana** (visualización) + **Alertmanager** (alertas) |
| **Trazas** | *¿Cómo viajó este request a través de los servicios?* | **Tempo** (almacén) + **OpenTelemetry SDK** (instrumentación) + **Grafana** (visualización) |

Stack consolidado: **Grafana LGTM** (Loki + Grafana + Tempo + Mimir-compatible Prometheus). Razones:

- Stack único, integrable, open source.
- Grafana correlaciona los tres pilares en una misma vista (clic en panel de métrica → trazas relevantes → logs).
- Operable en un solo VPS dentro de Docker Compose (§9).

Alternativas evaluadas y descartadas para F8:

- **Datadog / New Relic / Honeycomb**: costo recurrente sustancial; deps de vendor; valor real sólo a escala mayor.
- **ELK (Elasticsearch + Logstash + Kibana)**: heavyweight para un VPS; Loki ofrece coste de almacenamiento mucho menor (index sobre labels, no sobre texto completo).
- **Jaeger** en lugar de Tempo: posible, pero Tempo se integra de forma nativa con Grafana y comparte stack con Loki.

### 11.2. Correlation IDs y propagación

La columna vertebral de la observabilidad cross-service es el **correlation_id**. Su tratamiento es invariante en todo el sistema.

| Caso | Quién lo genera | Cómo viaja |
|------|------------------|------------|
| Petición HTTP entrante con `X-Correlation-ID` | El cliente | Traefik propaga el header al servicio destino. |
| Petición HTTP entrante sin `X-Correlation-ID` | Traefik | Inyecta UUID v4 y lo añade al request antes de enrutar. |
| Llamada HTTP entre servicios | Cliente | Propaga el correlation_id activo (§7.6.5). |
| Job/cron interno | El job | Genera nuevo correlation_id al arrancar y lo asocia a su ejecución. |
| Consumidor de evento | El consumidor | **No genera**: extrae `correlation_id` del envelope del evento (§3.2) y lo usa. |
| Publicación de evento | El productor | Persiste el `correlation_id` del request entrante en `domain_events.correlation_id`. |

Reglas:

- Todo log incluye `correlation_id` como campo top-level.
- Toda métrica con dimensión de alta cardinalidad evita usar `correlation_id` como label (cardinalidad infinita); se usa solo como **exemplar** en histogramas Prometheus.
- Todo span OpenTelemetry usa el W3C TraceContext (`traceparent`/`tracestate`), del que se deriva el `trace_id`; el `correlation_id` se añade como atributo del span para mantener la equivalencia entre el ID humano-leíble y el técnico.

### 11.3. Logs estructurados

#### 11.3.1. Formato

JSON una línea por evento, UTF-8 sin BOM. Campos top-level mínimos:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `timestamp` | string ISO 8601 con offset | Momento del log. |
| `level` | string | `DEBUG`/`INFO`/`WARNING`/`ERROR`/`CRITICAL`. |
| `service` | string | Servicio que emite (`nomina-service`). |
| `service_version` | string | SemVer de la imagen en ejecución. |
| `service_instance` | string | Hostname del contenedor o ID corto. |
| `environment` | string | `development`/`staging`/`production`. |
| `correlation_id` | string UUID | Siempre presente cuando hay request o evento. |
| `trace_id` | string | Si hay span OTel activo. |
| `span_id` | string | Idem. |
| `tenant_id` | string UUID | Cuando aplica. |
| `user_id` | string UUID | Cuando es acción humana. |
| `category` | string | Categoría lógica (ver §11.3.3). |
| `message` | string | Mensaje legible corto. |
| `event` | object | Estructura del evento de log (campos específicos del caso). |
| `error` | object | Solo cuando `level >= ERROR`: `type`, `message`, `stack`. |
| `duration_ms` | number | Si aplica (operaciones medidas). |

Convención: el **mensaje** es legible para humanos; los datos estructurados van en `event`. Nunca interpolar variables dentro del `message` cuando se puede dejarlas en `event`.

#### 11.3.2. Niveles

| Nivel | Uso | Volumen esperado |
|-------|-----|------------------|
| `DEBUG` | Diagnóstico fino; **desactivado en producción**. | alto |
| `INFO` | Hitos de negocio (periodo aprobado, comprobante creado) y operativos (servidor arrancado). | medio |
| `WARNING` | Condiciones inusuales que no detienen el flujo (proyección obsoleta, retry). | bajo |
| `ERROR` | Operación fallida observable por el cliente. | bajo |
| `CRITICAL` | Indicador de problema sistémico (broker caído, DB inaccesible). Dispara alerta P1 directa. | muy bajo |

Política: `INFO` por defecto en producción, ajustable por servicio mediante variable de entorno `LOG_LEVEL`. Ningún `DEBUG` activo en producción salvo flag temporal explícito para troubleshooting.

#### 11.3.3. Categorías

Cada log declara una `category` para facilitar filtrado y dashboards. Categorías estándar:

| Categoría | Cuándo |
|-----------|--------|
| `http.access` | Acceso HTTP (request entrante o saliente). |
| `http.error` | Error HTTP. |
| `business.action` | Acción de dominio (creación, cambio de estado). |
| `business.invariant` | Violación de regla de negocio (vigencia cerrada, saldo insuficiente). |
| `event.published` | Evento publicado al outbox. |
| `event.delivered` | Evento confirmado por broker. |
| `event.consumed` | Evento consumido y procesado. |
| `event.skipped` | Evento descartado por idempotencia. |
| `event.failed` | Fallo en consumo (retryable o fatal). |
| `outbox.relay` | Actividad del outbox relay. |
| `db.slow_query` | Query > umbral. |
| `db.error` | Error de DB. |
| `auth` | Autenticación humana o de servicio. |
| `security` | Indicadores de seguridad (ratelimit hit, intento bloqueado). |
| `job.cron` | Jobs programados (backups, reconciliación). |
| `infra` | Eventos del proceso (arranque, shutdown, healthcheck). |

#### 11.3.4. PII y enmascarado

- **Nunca** loguear contraseñas, tokens, `client_secret`, contenido de certificados.
- Identificaciones (cédula, NIT) se **enmascaran** dejando solo los últimos 4 dígitos (`****1234`) en `INFO`. En `DEBUG`, si se necesita el valor completo para troubleshooting, vive máximo 1 h tras activación.
- Correos electrónicos se loguean por dominio (`user@gesprecon.local` → `***@gesprecon.local`) en `INFO`.
- Cuentas bancarias: solo últimos 4 dígitos.
- Cualquier filtro adicional por tenant o servicio se declara en código en una función única (`mask_pii(record)`).

#### 11.3.5. Recolección

- Cada contenedor escribe a `stdout`. Docker captura con driver `json-file` (§9.5.4).
- **Promtail** sidecar lee los archivos JSON, parsea, añade labels Docker (`container`, `service`, `environment`) y envía a Loki.
- Labels en Loki: `service`, `environment`, `level`, `category`. Cualquier campo con cardinalidad alta (`correlation_id`, `tenant_id`, `user_id`) queda en el cuerpo del log, no como label, para no inflar el índice.

#### 11.3.6. Retención

| Entorno | Retención de logs |
|---------|-------------------|
| development | 24 h |
| staging | 7 días |
| production | 30 días en Loki + archivo mensual a object storage durante 1 año |

### 11.4. Métricas

#### 11.4.1. Convenciones de nombrado

- Formato Prometheus: `snake_case`, sufijo `_total` para counters, `_seconds` para histogramas/gauges de tiempo, `_bytes` para tamaños.
- Prefijo por dominio:
  - `http_*` para HTTP server/client.
  - `outbox_*` para outbox relay.
  - `consumer_*` para consumidores de bus.
  - `dlq_*` para dead-letter queue.
  - `db_*` para métricas de DB de aplicación.
  - `business_*` para métricas de negocio (opcional, recomendado en hitos críticos).
- Labels obligatorios donde aplique: `service`, `environment`. Label `tenant_id` **solo** cuando la cardinalidad de tenants es controlada (decenas, no miles).

#### 11.4.2. Métricas por servicio aplicativo

Cada servicio Django expone `/metrics` para Prometheus. Set mínimo:

| Métrica | Tipo | Labels |
|---------|------|--------|
| `http_requests_total` | counter | `method`, `route`, `status` |
| `http_request_duration_seconds` | histogram (buckets: 5ms..30s) | `method`, `route` |
| `http_inflight_requests` | gauge | `method`, `route` |
| `db_pool_in_use` | gauge | `db` |
| `db_pool_available` | gauge | `db` |
| `db_query_duration_seconds` | histogram | `operation` |
| `db_errors_total` | counter | `kind` |
| `business_action_total` | counter | `action`, `result` (`OK`/`INVARIANT_VIOLATED`/`ERROR`) |
| `auth_login_attempts_total` | counter | `result` |
| `circuit_state` | gauge (0/1/2) | `service_destino`, `endpoint` |
| `process_uptime_seconds` | gauge | — |
| `app_info` | gauge fijo a 1 | `version`, `git_sha`, `build_date` |

#### 11.4.3. Métricas del outbox y consumidores (de §6.11)

Listadas en §6.11. Repetidas aquí solo para inventario consolidado:

| Métrica | Tipo |
|---------|------|
| `outbox_pending_total` | gauge |
| `outbox_oldest_seconds` | gauge |
| `outbox_publish_attempts_total` | counter |
| `consumer_processed_total` | counter |
| `consumer_processing_seconds` | histogram |
| `dlq_event_total` | counter |

#### 11.4.4. Métricas del cliente HTTP (de §7.11)

Listadas en §7.11. Inventario consolidado:

| Métrica | Tipo |
|---------|------|
| `http_client_requests_total` | counter |
| `http_client_request_duration_seconds` | histogram |
| `http_client_retries_total` | counter |
| `http_client_circuit_state` | gauge |
| `http_client_circuit_transitions_total` | counter |

#### 11.4.5. Métricas de infraestructura

| Componente | Exporter | Métricas clave |
|------------|----------|----------------|
| PostgreSQL (cada DB) | `postgres_exporter` | `pg_stat_database_*`, `pg_stat_statements_*`, `pg_stat_replication_*`, `pg_stat_user_tables_*`, `pg_database_size_bytes`, deadlocks, locks |
| RabbitMQ | plugin `rabbitmq_prometheus` | `rabbitmq_queue_messages`, `rabbitmq_queue_messages_ready`, `rabbitmq_queue_messages_unacknowledged`, `rabbitmq_queue_consumer_utilisation`, `rabbitmq_channel_*`, `rabbitmq_connection_*` |
| Traefik | endpoint Prometheus nativo | `traefik_service_requests_total`, `traefik_service_request_duration_seconds`, `traefik_router_*`, `traefik_entrypoint_*` |
| Docker host | `node_exporter` + `cadvisor` | CPU, RAM, disco, red por contenedor |
| Backups | exporter propio (textfile collector) | `backup_last_success_timestamp`, `backup_size_bytes`, `backup_duration_seconds` |

#### 11.4.6. Cardinalidad

Reglas anti-explosión:

- **Nunca** usar identificadores únicos como label (`correlation_id`, `event_id`, `aggregate_id`, `user_id`).
- `tenant_id` permitido si el conteo total de tenants en el entorno es < 200.
- `route` en métricas HTTP usa el patrón del router (`/api/v1/nomina/periodos/{id}/`), no la URL expandida.
- Histogramas tienen buckets explícitos pensados para los percentiles a observar (`5ms, 10ms, 25ms, 50ms, 100ms, 250ms, 500ms, 1s, 2.5s, 5s, 10s, 30s`).

### 11.5. Trazas distribuidas (OpenTelemetry)

#### 11.5.1. Modelo

- Estándar: **W3C TraceContext** (`traceparent`, `tracestate`) propagado en todos los headers HTTP entrantes y salientes.
- En eventos AMQP, el contexto se propaga vía headers del mensaje (`traceparent` en headers AMQP, mapeo automático por la librería OTel).
- Cada request HTTP crea un span root. Cada llamada interna, query DB, publicación de evento crea spans hijos.

#### 11.5.2. Instrumentación

| Componente | Forma de instrumentación |
|------------|--------------------------|
| Django + DRF | Auto-instrumentación con `opentelemetry-instrumentation-django` |
| `httpx` | `opentelemetry-instrumentation-httpx` |
| `psycopg` / Django ORM | `opentelemetry-instrumentation-psycopg2` o equivalente |
| RabbitMQ (publish/consume) | `opentelemetry-instrumentation-pika` o wrapper propio |
| Outbox relay | spans manuales en torno a la transacción (`outbox.poll`, `outbox.publish`) |
| Jobs cron | span root manual al inicio del job |

Cada span lleva atributos:

- `service.name`, `service.version`, `service.instance.id`.
- `tenant.id`, `correlation.id` (cuando aplican).
- Atributos específicos del operador (`http.method`, `http.route`, `http.status_code`, `db.statement` truncado, `messaging.system=rabbitmq`, `messaging.destination`).

#### 11.5.3. Sampling

- **Head-based** en producción: 10 % de las trazas. Configurable.
- **Always-on** para spans marcados con error (`status=ERROR`) o con header `X-Force-Trace: 1` (uso por operador puntual).
- **100 %** en staging y development.
- Tail-based sampling (decidir tras ver toda la traza) **diferido** post-F8. Requiere un colector dedicado como `otel-collector` con buffer.

#### 11.5.4. Retención

| Entorno | Retención |
|---------|-----------|
| development | 24 h |
| staging | 7 días |
| production | 7 días en Tempo + archivado de "trazas críticas" (con error o > 5 s) durante 30 días |

### 11.6. Dashboards Grafana

Los dashboards se versionan en `infra/observability/dashboards/*.json`. Cargados por provisioning de Grafana al arrancar. Cualquier cambio pasa por PR.

#### 11.6.1. Estructura propuesta

| Dashboard | Audiencia | Paneles principales |
|-----------|-----------|---------------------|
| **Vista general (Overview)** | todos | Tráfico total, error rate global, latencia p95 por servicio, queue depth global, DLQ rate. |
| **Por servicio: `nomina-service`** | dev/ops nómina | RPS por endpoint, error rate, latencia (p50/p95/p99), inflight, DB pool, outbox pending/oldest, eventos publicados/consumidos, business actions (periodo aprobado, pagado), circuit state hacia presupuesto. |
| **Por servicio: `presupuesto-service`** | dev/ops presupuesto | Idéntica estructura, métricas propias del dominio (CDP/RP creados, saldo reconciliado, vigencia cerrada). |
| **Por servicio: `contabilidad-service`** | dev/ops contab | Idem. Comprobantes generados por tipo, totales debe/haber por minuto. |
| **Por servicio: `dian-service`** | dev/ops DIAN | XML generados por minuto, envíos SOAP (ok/error), latencia SOAP, CUNE recibidos, errores DIAN clasificados. |
| **Por servicio: `eventos-service`** | platform | Tasa de audit insert, lag de audit, DLQ por consumer, replays, saga durations. |
| **Bus de eventos** | platform | Queue depth por queue, oldest message age, throughput por exchange, ratio publish/confirm, DLQ tasa. |
| **PostgreSQL** | platform | Conexiones por DB, slow queries, deadlocks, replicación (no aplica en F8), tamaño por DB. |
| **Traefik** | platform | RPS por router, latencia por servicio, status codes, CORS rechazos, rate limit hits. |
| **Infraestructura** | platform | CPU/RAM/disco por contenedor, red, swap, IO. |
| **Backups y mantenimiento** | platform | Estado del último backup por recurso, duración, tamaño, edad. |
| **SLOs** | management | Error budget restante por servicio, burn rate, breach history. |
| **Saga / flujo de nómina** | dominio | Reconstrucción visual de una saga (`correlation_id` filtro): eventos publicados, consumidos, latencia end-to-end por periodo. |

#### 11.6.2. Convenciones de paneles

- Cada panel declara un **threshold** explícito (verde/amarillo/rojo) cuando aplica.
- Cada dashboard tiene un **link a runbook** en la descripción (cuando hay alerta asociada).
- Variables filtro estándar: `environment`, `service`, `tenant`. Las queries usan variables, no valores hardcodeados.

### 11.7. SLOs por servicio

Los SLOs (Service Level Objectives) son los compromisos cuantificables de salud por servicio. Una vez fijados, los breaches consumen **error budget**; si se agota, se priorizan correcciones sobre nuevas features.

#### 11.7.1. Definiciones por servicio

| Servicio | SLI principal | SLO | Ventana |
|----------|---------------|-----|---------|
| `nomina-service` (API) | % de requests con status < 500 y latencia < SLA del endpoint | **99,5 %** | 30 días |
| `nomina-service` (cálculo periodo) | p95 duración cálculo periodo (tamaño normal) | < 30 s | 30 días |
| `presupuesto-service` (API) | % requests con éxito | **99,7 %** | 30 días |
| `presupuesto-service` (saldo) | p95 latencia `GET .../rubros/{id}/saldo/` | < 200 ms | 30 días |
| `contabilidad-service` (API) | % requests con éxito | **99,5 %** | 30 días |
| `contabilidad-service` (comprobante) | p95 latencia creación comprobante | < 500 ms | 30 días |
| `dian-service` (API) | % requests con éxito | **99,0 %** (depende DIAN externa) | 30 días |
| `dian-service` (XML generado) | p95 duración generación + firma | < 5 s | 30 días |
| `dian-service` (envío) | % de envíos aceptados al primer intento | **95 %** | 30 días |
| `eventos-service` | p99 audit insert | < 100 ms | 30 días |
| Bus | Edad del más viejo en cualquier queue de negocio | < 15 min | 30 días |
| Bus | Tasa de eventos en DLQ | < 0,1 % | 30 días |

#### 11.7.2. Error budget

Para 99,5 % en 30 días: ~3,6 h de downtime tolerable por mes. Reglas:

- 50 % del budget consumido → revisión semanal del causa raíz.
- 75 % consumido → freeze de features no críticas; foco en estabilidad.
- 100 % consumido → freeze total y postmortem obligatorio.

#### 11.7.3. Burn rate

Alertas multi-window multi-burn-rate (Google SRE) para detectar:

- **Fast burn**: 2 % del budget en 1 h → P1.
- **Slow burn**: 10 % del budget en 6 h → P2.

### 11.8. Alertas

#### 11.8.1. Severidades

| Severidad | Definición | Tiempo de respuesta | Canal |
|-----------|------------|---------------------|-------|
| **P1 — Crítica** | Pérdida de servicio, pérdida o riesgo de datos, breach SLO en burn rápido. | Inmediata (15 min) | Llamada/SMS al on-call + Slack #alerts-p1 + email |
| **P2 — Alta** | Degradación, breach SLO en burn lento, sub-funcionalidad caída. | 1 h (hora laboral) | Slack #alerts-p2 + email |
| **P3 — Media** | Anomalía sin impacto cliente, capacidad creciente, drift de configuración. | Día hábil siguiente | Slack #alerts-p3 |

#### 11.8.2. Reglas de alerta (extracto representativo)

| Alerta | Métrica | Condición | Severidad |
|--------|---------|-----------|-----------|
| Servicio sin healthcheck OK | `up{job="<servicio>"}` | == 0 durante 2 min | P1 |
| Error rate alto | `rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])` | > 5 % durante 5 min | P1 |
| Latencia degradada | `histogram_quantile(0.95, http_request_duration_seconds_bucket)` | > 2× SLO durante 10 min | P2 |
| Outbox atascada | `outbox_oldest_seconds` | > 900 durante 5 min | P1 |
| Queue acumulando | `rabbitmq_queue_messages_ready` | > 10000 durante 10 min | P2 |
| DLQ creciente | `rate(dlq_event_total[5m])` por consumer | > 0,1/s durante 5 min | P2 |
| DB conexiones saturadas | `db_pool_in_use / db_pool_max` | > 0,9 durante 5 min | P2 |
| Disco lleno | `node_filesystem_free_bytes / node_filesystem_size_bytes` | < 15 % | P2 |
| Disco crítico | idem | < 5 % | P1 |
| Backup obsoleto | `time() - backup_last_success_timestamp` | > 2× periodo | P1 |
| Circuit breaker abierto | `http_client_circuit_state` | == 2 durante 5 min | P2 |
| Smoke test post-deploy fallido | señal de pipeline | inmediato | P1 |
| SLO burn rápido | burn rate fórmula multi-window | > 14,4 (2 %/1 h) | P1 |
| SLO burn lento | idem | > 1 (10 %/6 h) | P2 |

#### 11.8.3. Alertmanager

- Routing por severidad + servicio.
- Inhibición (silenciar P2 cuando P1 del mismo servicio está activa).
- Agrupación por `service` para no inundar.
- Deduplicación.
- Notificación a Slack vía webhook; SMS/llamada vía proveedor (Twilio o equivalente) para P1.

#### 11.8.4. Rotación on-call

Para F8 con un único operador (Eduardo), el on-call es de facto 24/7. Una vez haya equipo, se documenta rotación semanal con handover en lunes. Cada handover incluye:

- Lista de alertas activas heredadas.
- Postmortems pendientes.
- Cambios de configuración no comunicados.

### 11.9. Buenas prácticas

1. **Cada log incluye `correlation_id`**. Sin excepciones.
2. **Cada métrica nace con su panel y, si lo amerita, su alerta**. Métricas sin uso son ruido.
3. **Cada alerta lleva un runbook**. Si nadie sabe qué hacer al sonar, la alerta no debería existir.
4. **Una alerta por causa**. No diez alertas por el mismo síntoma; agrupar y alertar sobre la causa raíz cuando se conoce.
5. **Page someone, don't fluff**: las alertas que paguen on-call deben implicar acción humana inmediata. Las informativas van a paneles, no a SMS.
6. **Dashboards de dominio vs paneles operativos**: separados. Dueños distintos.
7. **Logs e indicadores son arquitectura, no afterthought**. Se diseñan junto con la lógica, no después.

### 11.10. Anti-patrones

1. **Logs con texto interpolado y sin estructura**. Difíciles de filtrar y agregar.
2. **Métricas con labels de alta cardinalidad** (`correlation_id`, `event_id`). Inflan Prometheus hasta romperlo.
3. **Alertas en `WARNING` por cualquier cosa**. Generan fatiga y bloquean el ruido que sí importa.
4. **Trazas sin atributos de negocio** (`tenant.id`, `aggregate.id`). Imposibilita filtrar por contexto.
5. **Logs de PII completa** en `INFO`. Riesgo de cumplimiento. Solo en `DEBUG` temporal.
6. **Dashboards sin thresholds**. Quien los abre no sabe si lo que ve es bueno o malo.
7. **Healthchecks que solo retornan 200 sin verificar nada**. Engañosos: el container "está vivo" pero la DB es inaccesible.
8. **Errores silenciados** (`except Exception: pass` o equivalente). Tapa la causa raíz; ya prohibido por `CLAUDE.md`.
9. **Mismo nivel de log para todo**. Sin discriminación, no se filtra; con mucho DEBUG, no se ve la señal.
10. **Alertas sin owner**. Suenan, nadie las atiende, se silencian, se vuelven incidente.

### 11.11. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Stack Grafana **LGTM** (Loki + Grafana + Tempo + Prometheus) en Docker Compose dentro del mismo VPS.
2. Formato de log JSON con campos mínimos obligatorios y categorías estandarizadas.
3. Política de PII: enmascarado en `INFO`; valor completo solo en `DEBUG` temporal con caducidad.
4. Logs recogidos por Promtail → Loki; retención 30 días en producción + 1 año archivado mensual.
5. Métricas Prometheus con convenciones de nombrado y labels controlados (sin alta cardinalidad).
6. Trazas OpenTelemetry con W3C TraceContext; sampling head-based 10 % en prod, 100 % en staging.
7. SLOs definidos por servicio con ventana 30 días.
8. Severidades P1/P2/P3 con canales y tiempos de respuesta declarados.
9. Burn rate multi-window multi-burn-rate (Google SRE) como detector primario de SLO at-risk.
10. Dashboards versionados en `infra/observability/dashboards/`.
11. Runbook obligatorio por cada alerta. Sin runbook, no se publica la alerta.
12. Sin `WARNING`-as-alert: las alertas tienen severidad explícita declarada.

**Decisiones diferidas a secciones posteriores:**

- Política operativa concreta de incident response y postmortems → §13 y §14.
- Lista exacta de runbooks por alerta → §14.
- Tail-based sampling de trazas con `otel-collector` → fuera de F8, evaluable post-F8.
- Estructura del equipo on-call cuando crezca → fuera de F8.

---

## 12. Seguridad

Esta sección consolida las reglas de seguridad para los cinco servicios F8. Algunos puntos ya se enunciaron parcialmente en §4 (auth REST), §6 (transporte de eventos) y §9 (secret manager); aquí se cierra el marco completo: modelo de amenazas, multi-tenant, autenticación, autorización, secretos, transporte, endurecimiento de HTTP, auditoría e incident response. Las reglas son **invariantes**: cualquier código que las viole se rechaza en revisión.

### 12.1. Modelo de amenazas (alcance F8)

#### 12.1.1. Qué se protege

- **Datos financieros y nóminas** de los tenants: cálculos, saldos presupuestales, asientos contables, archivos XML DIAN, identificaciones y datos bancarios de empleados.
- **Continuidad del servicio** durante el ciclo de vida de la nómina (cálculo, aprobación, pago, envío DIAN).
- **Integridad** del audit log y de la cadena de eventos (no manipulación posterior).
- **Confidencialidad** entre tenants: cero fuga cross-tenant.
- **Credenciales y certificados** (passwords, tokens, claves de firma DIAN).

#### 12.1.2. Contra qué amenazas

| Categoría | Ejemplos | Mitigación principal |
|-----------|----------|----------------------|
| Atacante externo no autenticado | escaneo, exploit de OWASP Top 10, fuerza bruta de login | TLS, rate limit, validación de entrada, autenticación obligatoria |
| Usuario autenticado de tenant A intentando ver/operar datos de tenant B | IDOR, parámetros manipulados, scope ampliado | `tenant_id` obligatorio en queryset, anti-IDOR (§12.2.3), scopes mínimos |
| Insider con credenciales legítimas | mal uso, abuso de privilegios | scopes, registros de auditoría, principio de mínimo privilegio |
| Compromiso de un servicio | un servicio comprometido intenta abusar de otro | service tokens con scope acotado, bloqueo de `/internal/` desde exterior, rotación de credenciales |
| Compromiso de un secreto | password o token filtrado | rotación periódica, alerta ante uso anómalo, detect-secrets en CI |
| Manipulación de eventos | un atacante inserta o altera eventos | autenticación AMQP, integridad del audit log, payload firmado opcional |
| DIAN como vector | respuesta maliciosa, XXE | parser XML endurecido (`CLAUDE.md`), validación de respuesta firmada |
| Pérdida física del VPS | hardware o vendor comprometido | backups off-site cifrados, plan de restore (§9.12) |

#### 12.1.3. Fuera del alcance

- Defensa contra atacante estatal con capacidad de tap de red en infraestructura del proveedor del VPS. F8 asume red interna del VPS como **zona de confianza**.
- Defensa contra atacante físico con acceso al hardware.
- Privacidad diferencial / anonimización (los datos son nominativos por naturaleza regulatoria).
- Compliance específico tipo SOC 2 / ISO 27001: arquitectura es compatible, certificación está fuera del alcance.

### 12.2. Multi-tenant

Multi-tenant es la propiedad **más crítica** del sistema: un solo error que mezcle datos entre tenants es un incidente P1.

#### 12.2.1. Regla universal `tenant_id`

- Cada tabla de cada servicio incluye `tenant_id UUID NOT NULL` (§5.1).
- Cada consulta que retorna datos a un usuario humano filtra por `tenant_id`.
- Cada consulta interna (jobs, reconciliaciones, exports masivos) también filtra por `tenant_id`, salvo uso explícito de manager `objects.all_tenants()` que escribe warning estructurado.
- Cada evento publicado incluye `tenant_id` en envelope y en payload (§3.2).
- Cada llamada REST interna lleva header `X-Tenant-ID`. Si no llega, el servidor responde `400`.

#### 12.2.2. Origen del `tenant_id` por flujo

| Flujo | De dónde viene |
|-------|-----------------|
| Petición HTTP humana | claim `tenant_id` del JWT. Header `X-Tenant-ID` opcional debe coincidir (caso contrario `403`). |
| Petición HTTP service-to-service | header `X-Tenant-ID` obligatorio. El service token **no lleva** `tenant_id`. |
| Consumidor de evento | envelope `tenant_id`. Si falta o es inválido, evento va a DLQ con `reason=invalid_tenant`. |
| Job programado | resuelve la lista de tenants activos al iniciar; itera; cada iteración tiene su contexto. |

#### 12.2.3. Anti-IDOR

Patrón obligatorio: **filtrar por `tenant_id` en el queryset antes de leer por PK**.

- Prohibido `Modelo.objects.get(id=...)` sin filtrar.
- Prohibido leer el objeto y validar el tenant después.
- Excepción única documentada: usuarios con scope superadmin de plataforma; aún así requieren paso por `objects.all_tenants()` con auditoría.

Adicionalmente, recursos de otro tenant retornan **`404` no `403`** (no se revela existencia, §4.1.6).

#### 12.2.4. Validación en serializers

Los serializers de DRF reciben `context={'request': request}` y validan dentro de cada `validate_<campo>` que los IDs referenciados pertenezcan al tenant. Una FK no validada se considera bug crítico.

#### 12.2.5. Cross-tenant explícito en service tokens

Los service tokens son cross-tenant por diseño (un servicio actúa para muchos tenants). Reglas:

- Endpoints `/internal/v1/` validan el header `X-Tenant-ID` recibido y filtran por él.
- Si un service token llega a `/api/v1/`, el servidor responde `403` con `code=SERVICE_TOKEN_ON_PUBLIC_ROUTE`.
- Cada llamada interna queda en log con `tenant_id` para análisis posterior.

### 12.3. Autenticación

#### 12.3.1. Usuarios humanos

- **JWT RS256** emitido por `iam-service`.
- Access token: 15 min de vida. Refresh token: 7 días.
- Tokens viajan en **cookie HttpOnly** por defecto. Header `Authorization` solo para tooling CLI.
- Refresh por rotación (cada uso del refresh genera uno nuevo; el viejo entra a blacklist).
- Claves de firma rotables vía JWKS (§12.5.5). Soporta múltiples llaves activas simultáneamente.

Reglas para JWT humanos:

- Validar firma + `iss` + `aud` + `exp` + `tenant_id` en cada request.
- Cachear JWKS de `iam-service` máximo 1 h.
- Tras logout, el refresh token entra a blacklist; el access token vence por TTL (15 min como límite superior de exposición).
- Login rate-limited (3/min por IP) + auditoría de intentos.

#### 12.3.2. Servicios (service tokens)

- **OAuth 2.0 Client Credentials Grant** emitido por `iam-service` (§4.2.2, §7.5).
- RS256, TTL 15 min, refresco proactivo a los 10 min.
- Sin `tenant_id` en el claim.
- `client_id` + `client_secret` por servicio y por entorno; almacenados en secret manager (§12.5).
- Validación en el servidor: firma + `iss` + `aud` + `exp` + `sub` corresponde a servicio conocido + `scope` requerido.
- Rechazo automático si el token aparece en endpoint público.

#### 12.3.3. JWKS

- `iam-service` expone `GET /.well-known/jwks.json` con todas las llaves activas (la actual + la(s) previa(s) durante rotación).
- Cada llave tiene `kid`. Los tokens incluyen `kid` en el header JWT para resolver la llave correcta.
- Rotación: se introduce nueva llave; tras 24 h (cubre todos los tokens vigentes), la llave vieja se retira de JWKS.

#### 12.3.4. Sesiones y revocación

- Logout invalida el refresh token (blacklist).
- Revocación masiva: rotar la clave de firma. Todos los tokens con `kid` anterior dejan de validar.
- Cambio de password fuerza revocación de refresh tokens del usuario.

### 12.4. Autorización

#### 12.4.1. Modelo

- **RBAC + scopes**. El usuario humano tiene rol (`ADMIN`, `CONTADOR`, `JEFE_PRESUPUESTO`, etc.) que se traduce a una lista de scopes en el JWT.
- Cada endpoint declara el scope mínimo requerido (§4.3).
- Permisos a nivel objeto **encima del scope** cuando aplica (p. ej. solo el revisor del periodo puede aprobarlo, regla de negocio adicional al scope).

#### 12.4.2. Inventario de scopes

Se mantiene la convención de §4.2.3 (`<servicio>:<recurso>:<accion>`). Inventario consolidado por servicio:

| Servicio | Scope típico humano | Scope service-token interno |
|----------|---------------------|------------------------------|
| `nomina-service` | `nomina:periodos:read/write/approve/pay`, `nomina:empleados:read/write`, `nomina:conceptos:*`, `nomina:novedades:*`, `nomina:prestaciones:*`, `nomina:retroactivos:*` | `nomina:periodos:read`, `nomina:empleados:read` |
| `presupuesto-service` | `presupuesto:rubros:read/write`, `presupuesto:vigencias:read/write/close`, `presupuesto:documentos:read/write`, `presupuesto:modificaciones:*` | `presupuesto:rubros:read`, `presupuesto:vigencias:read`, `presupuesto:documentos:read` |
| `contabilidad-service` | `contabilidad:plan:*`, `contabilidad:comprobantes:read/write`, `contabilidad:libros:read`, `contabilidad:cierres:*` | `contabilidad:comprobantes:read`, `contabilidad:periodos:read` |
| `dian-service` | `dian:nominas:read/send`, `dian:configuracion:read/write/certificado` | `dian:nominas:read` |
| `eventos-service` | (solo superadmin) `eventos:audit:read`, `eventos:audit:full`, `eventos:queue:read`, `eventos:dlq:manage` | — |

#### 12.4.3. Separación humano / servicio

- **Endpoints públicos** (`/api/v1/`) aceptan **solo** JWT humanos. Service tokens son rechazados explícitamente.
- **Endpoints internos** (`/internal/v1/`) aceptan **solo** service tokens. JWT humanos son rechazados.
- Esta separación se aplica en middleware antes de los permisos. Ningún ViewSet la duplica.

#### 12.4.4. Permisos a nivel objeto

Algunos endpoints aplican reglas adicionales más allá del scope:

- Aprobar nómina: el aprobador no puede ser quien la creó (separación de funciones).
- Cerrar vigencia: requiere scope `presupuesto:vigencias:close` **y** rol específico.
- Anular comprobante contable: requiere registro de motivo + auditoría enriquecida.
- Subir certificado DIAN: solo administrador del tenant; cada subida queda auditada.

Las reglas a nivel objeto viven en el servicio y se documentan en la lógica de dominio.

#### 12.4.5. Principio de mínimo privilegio

- Cada servicio obtiene service tokens con **el mínimo scope** necesario. No se piden scopes "por si acaso".
- Cada rol humano se diseña con la lista mínima de scopes.
- Cambios de scopes se revisan en PR con la misma rigurosidad que cambios de código.

### 12.5. Secretos

#### 12.5.1. Categorías

| Categoría | Ejemplos | Sensibilidad |
|-----------|----------|--------------|
| Credenciales de servicio externas | password de DB, password AMQP, API keys de DIAN | Alta |
| Claves de firma | `JWT_SIGNING_KEY` (RS256), claves age del operador | Crítica |
| Client secrets OAuth | `CLIENT_SECRET_<servicio>` para service tokens | Alta |
| Certificados digitales DIAN (`.p12`) | un certificado por tenant | Crítica |
| Tokens de tooling | token al registry, token a object storage, token Slack | Media-Alta |
| Configuración sensible no-secreto | URLs internas, nombres de tenants | Baja (no se versiona pública pero no requiere cifrado) |

#### 12.5.2. Almacenamiento

- **SOPS + age** (decisión §9.9.2) es el almacén primario. Archivos cifrados en el repo: `infra/secrets/<entorno>.enc.yaml`.
- Llave age del operador se guarda en gestor personal de credenciales del operador (no en el repo). Custodia documentada.
- Para producción se mantienen al menos **dos** custodios de la llave age (operador + respaldo) para evitar pérdida total.
- Los certificados DIAN se almacenan cifrados con la misma estrategia, pero su descifrado en runtime monta el archivo en `tmpfs` del contenedor `dian-service` (no persiste en disco).

#### 12.5.3. Inyección en runtime

Tres modos según componente:

1. **Variables de entorno** del contenedor: `DATABASE_URL`, `RABBITMQ_PASSWORD`, `CLIENT_SECRET_*`. Inyectadas al `docker compose up` desde un `.env.runtime` generado tras descifrar con sops.
2. **Archivo montado en tmpfs**: certificados DIAN. Montado solo en el contenedor que los necesita, con permisos `0600`.
3. **Volumen secret** (Docker secrets, futuro): se evalúa si se moviera a Swarm o k8s post-F8.

#### 12.5.4. Versiones y rotación

| Secreto | Frecuencia base | Disparadores de rotación inmediata |
|---------|------------------|-------------------------------------|
| Password PostgreSQL por servicio | 6 meses | Filtración sospechada, salida de operador |
| Password AMQP por servicio | 6 meses | Idem |
| `JWT_SIGNING_KEY` | 12 meses | Acceso no autorizado a llave |
| `CLIENT_SECRET_*` | 3 meses | Compromiso de servicio |
| Llave age del operador | 12 meses | Cambio de operador, compromiso |
| Tokens al registry | 6 meses | Salida de operador |
| Certificados DIAN | Vigencia regulatoria DIAN | Compromiso o expiración natural |

Cada rotación queda registrada en `infra/SECRETS_ROTATION_LOG.md` con: secreto, fecha, motivo, persona.

#### 12.5.5. Detección de fuga

- `detect-secrets` en pre-commit y CI (§10.6).
- Alertas operacionales: uso anómalo de token (service token en endpoint público, intentos repetidos de validación con `kid` antiguo).
- Procedimiento de fuga (§12.9): rotación inmediata + auditoría + reporte.

#### 12.5.6. Logs y secretos

- **Nunca** loguear secretos. Aplica filtro automático en la librería de logging (`mask_pii` + lista negra de nombres de campos).
- En config de runtime, los secretos llegan vía env; los frameworks (Django) no los serializan a logs por defecto si están en `SECRET_*`/`*_PASSWORD`/`*_KEY` etc., pero se valida con tests.

### 12.6. Transporte

#### 12.6.1. HTTPS externo

- Todo tráfico hacia y desde Internet pasa por TLS 1.2+ (preferentemente TLS 1.3).
- Certificados Let's Encrypt vía Traefik (ACME HTTP-01).
- Renovación automática 30 días antes de la expiración.
- Cipher suites restringidas a recomendadas por Mozilla "Intermediate".
- `Strict-Transport-Security` con `max-age=31536000; includeSubDomains; preload`.

#### 12.6.2. Sin TLS interno en F8

- La red Docker `gesprecon-net` se considera **zona de confianza** dentro del VPS. Tráfico HTTP entre servicios va sin TLS.
- Riesgos asumidos:
  - Un atacante con acceso root al host puede escuchar tráfico interno. Mitigación: hardening del host (firewall, SSH-only, no exposición de puertos innecesarios).
  - Otro contenedor comprometido en la misma red puede esnifear. Mitigación: imágenes pinneadas + scan en CI + no se ejecutan contenedores no controlados.

#### 12.6.3. mTLS interno: evaluación post-F8

- Justificable si:
  - F8 + fases siguientes amplían el número de servicios a > 10.
  - Se introducen consumidores externos del bus o de las APIs internas.
  - Compliance exige cifrado en tránsito completo.
- Implementación propuesta cuando se haga: emisión de certs por CA propia (cfssl o Vault), `traefik` y/o sidecar `linkerd-style` para mTLS automático.

#### 12.6.4. Tráfico con DIAN

- HTTPS obligatorio.
- Validación estricta del certificado del servidor DIAN.
- Pinning del CN del endpoint DIAN documentado en configuración (`dian-service.configuracion_dian.url_servicio`).

### 12.7. Endurecimiento de HTTP

#### 12.7.1. Headers de seguridad

Aplicados por Traefik en todas las respuestas públicas:

| Header | Valor |
|--------|-------|
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains; preload` |
| `Content-Security-Policy` | declarado en función del frontend; restrictivo, sin `unsafe-inline` ni `unsafe-eval` |
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | restringido a las features que el frontend usa |
| `Cross-Origin-Opener-Policy` | `same-origin` |
| `Cross-Origin-Resource-Policy` | `same-site` |

#### 12.7.2. CORS

Configurado centralmente en Traefik (§4.1.10). Reglas:

- Lista explícita de orígenes permitidos por entorno.
- Credenciales habilitadas (`Access-Control-Allow-Credentials: true`) solo en endpoints que las requieren (cookies).
- Preflight cache 600 s.

#### 12.7.3. Rate limiting

Dos niveles (§4.1.9 y §9.4):

- Traefik perimetral: 100 req/s burst, 50 sostenido por IP.
- Servicio interno: límites finos por endpoint y por tenant. Para login: 3/min por IP.

Excesos retornan `429` con `Retry-After`.

#### 12.7.4. Protección de endpoints internos

Defensa en profundidad obligatoria:

1. **Traefik** bloquea cualquier path `/internal/v1/` desde el exterior (router solo a `/api/v1/`).
2. **Middleware del servicio** confirma que la petición no llegó desde Traefik público (chequeo de header `X-Forwarded-Host` y comparación con red interna).
3. **Auth** rechaza JWT humano en `/internal/v1/`.
4. **CORS** no contempla `/internal/v1/`; cualquier preflight desde browser falla.

#### 12.7.5. Validación de entrada

- Todos los serializers DRF declaran tipos y rangos. Cualquier campo no declarado se descarta.
- Cadenas con tamaño máximo explícito.
- Listas con tamaño máximo (por defecto 1000 elementos por request).
- Decimales validados con precisión y escala (`max_digits=18`, `decimal_places=2` o `4` según uso).
- Identificadores UUID validados como tales (no aceptan cualquier string).
- XML entrante (respuestas DIAN) parseado con parser endurecido contra XXE (regla `CLAUDE.md`).

#### 12.7.6. Otras prácticas

- Sin `DEBUG=True` en producción jamás (validado en arranque).
- Sin reflejo de stack traces al cliente. Errores 500 retornan respuesta RFC 7807 mínima con `correlation_id`.
- Endpoints administrativos (Django admin) bloqueados a la red interna o detrás de IP allowlist.

### 12.8. Auditoría

#### 12.8.1. Capas

| Capa | Qué registra | Dónde |
|------|-------------|-------|
| **Acciones humanas sensibles** | anulaciones, aprobaciones críticas, cambios de configuración, subida de certificado | tabla `audit_actions` por servicio (§5.9.4) |
| **Eventos de dominio** | todo cambio de estado significativo | `eventos_auditados` en `eventos-service` (§5.8) |
| **Accesos HTTP** | quién pidió qué, cuándo | logs estructurados Loki (§11.3) |
| **Cambios de seguridad** | logins, fallos de login, rotaciones, alteraciones de scopes | logs `category=auth` o `category=security` |

#### 12.8.2. Eventos auditables (lista mínima)

| Evento | Capa | Retención |
|--------|------|-----------|
| Login exitoso y fallido | logs `auth` | 30 días local + 1 año archivo |
| Cambio de password | `audit_actions` | 7 años |
| Cambio de rol o scopes de usuario | `audit_actions` (en `iam-service`) | 7 años |
| Aprobación de nómina | `audit_actions` (`nomina-service`) | 7 años |
| Anulación de cualquier documento financiero | `audit_actions` | 7 años |
| Cierre de vigencia | `audit_actions` (`presupuesto-service`) | 7 años |
| Subida o reemplazo de certificado DIAN | `audit_actions` (`dian-service`) | 7 años |
| Replay manual de evento desde DLQ | `audit_actions` (`eventos-service`) | 7 años |
| Descarte explícito de evento en DLQ | `audit_actions` (`eventos-service`) | 7 años |
| Rotación de cualquier secreto | `infra/SECRETS_ROTATION_LOG.md` | indefinido |
| Cambio en `infra/compose/docker-compose.production.yml` | git history del repo | indefinido |

#### 12.8.3. Correlación

- Cada fila de `audit_actions` lleva `correlation_id` que permite cruzar con logs y eventos.
- Una acción humana de alto impacto (aprobar nómina) deja rastro en: `audit_actions`, `eventos_auditados` (evento publicado), logs HTTP, span OTel.

#### 12.8.4. Inmutabilidad

- `audit_actions` y `eventos_auditados` se tratan como tablas append-only.
- Sin UPDATE ni DELETE en código de aplicación.
- DELETE solo en jobs de purga controlados, bajo política de retención declarada.
- Backups específicos de tablas de auditoría se mantienen separados de los backups operativos (frecuencia menor, retención mayor).

#### 12.8.5. Acceso al audit log

- Lectura de `audit_actions`: solo administradores del tenant o auditores.
- Lectura del audit log global (`eventos-service`): solo superadmin de plataforma con scope `eventos:audit:read`.
- Cada acceso a `eventos:audit:full` (payload sin enmascarar) queda registrado.

### 12.9. Manejo de incidentes de seguridad

#### 12.9.1. Detección

Indicadores que disparan investigación inmediata:

- Spike de fallos de autenticación.
- Service token usado con `aud` distinto al servicio destino.
- JWT con `kid` desconocido.
- Volumen anormal de `/internal/v1/*` desde IP externa.
- Token aparecido en logs (capturado por filtro automático).
- Detect-secrets activado en CI.

#### 12.9.2. Respuesta inmediata

1. **Aislar el componente comprometido** (apagar contenedor afectado, rotar credenciales).
2. **Rotación inmediata** de cualquier secreto plausiblemente expuesto (no esperar al ciclo regular).
3. **Bloqueo de cuenta** comprometida (refresh tokens a blacklist, password reset forzado).
4. **Notificar** a los stakeholders (operador + dueño del tenant si aplica).
5. **Preservar evidencia** (snapshots de logs, métricas, trazas, audit log).

#### 12.9.3. Análisis y postmortem

- Postmortem obligatorio en menos de 7 días.
- Sin atribución de culpa individual; foco en proceso y mitigación.
- Resultado: acciones correctivas documentadas + cambios en arquitectura o procesos.

#### 12.9.4. Comunicación

- Incidentes que afecten datos de tenants: notificación a los tenants afectados según plazos legales (Ley de Habeas Data colombiana).
- Bitácora pública del incidente en `infra/INCIDENT_LOG.md` (con datos sensibles redactados).

### 12.10. Anti-patrones

1. **`Modelo.objects.get(id=...)` sin filtrar por tenant.** Vector IDOR.
2. **Service token en endpoint público.** Romper la separación humano/servicio.
3. **`DEBUG=True` en producción.** Expone stack y configuración.
4. **`SECRET_KEY` hardcodeada en código o en imagen.** Riesgo crítico.
5. **Logs con PII sin enmascarar.** Compliance y privacidad.
6. **Validación de tenant después de leer el objeto.** Anti-IDOR violado.
7. **Confianza ciega en headers `X-Forwarded-*` sin validar origen.** Spoofing.
8. **`except: pass` en flujos financieros o de auth.** Oculta bugs y fallas de seguridad.
9. **Tokens vivos > 1 h sin rotación.** Ventana de exposición excesiva.
10. **CORS `Access-Control-Allow-Origin: *` con credenciales.** Combinación insegura.
11. **TLS desactivado en algún endpoint externo.** No hay excepciones; ni `/health/live`.
12. **Permitir reflejo de input en mensajes de error sin sanitizar.** Riesgo de XSS y de filtrado.
13. **Almacenar `.p12` en DB o en imagen.** Cero excepciones.
14. **Token sin verificación de `aud`.** Permite reuso cross-servicio.
15. **Audit log con UPDATE/DELETE desde código de aplicación.** Rompe la invariante append-only.

### 12.11. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Multi-tenant es invariante: `tenant_id` en cada tabla, cada query, cada evento, cada request. Anti-IDOR obligatorio con filtrado en queryset antes de leer por PK.
2. Recurso de otro tenant retorna `404`, no `403` (sin revelar existencia).
3. JWT humanos RS256, cookie HttpOnly, JWKS de `iam-service`, rotación con `kid`.
4. Service tokens OAuth 2.0 Client Credentials, cross-tenant, sin acceso a `/api/v1/`.
5. Separación humano/servicio aplicada en middleware antes de permisos.
6. RBAC + scopes; mínimo privilegio obligatorio.
7. SOPS + age como secret manager primario; certificados DIAN en tmpfs.
8. Rotación: passwords/AMQP 6 meses; client_secret 3 meses; JWT signing 12 meses.
9. HTTPS externo TLS 1.2+; sin TLS interno en F8 (mTLS evaluado post-F8).
10. Headers de seguridad globales en Traefik; CORS centralizado; rate limit dos niveles.
11. Auditoría en cuatro capas (acciones humanas, eventos, HTTP, seguridad). Tablas append-only.
12. Postmortem obligatorio en 7 días tras incidente de seguridad.
13. Comunicación a tenants afectados según Ley de Habeas Data.

**Decisiones diferidas a secciones posteriores:**

- mTLS interno con CA propia → fuera de F8.
- Compliance formal (SOC 2 / ISO 27001) → fuera de F8.
- Procedimientos detallados por tipo de incidente y por servicio → §13 y §14.
- Estructura del equipo de seguridad cuando crezca el headcount → fuera de F8.

---

## 13. Riesgos y mitigaciones

Esta sección consolida los riesgos materiales del proyecto F8. No repite los ya mitigados estructuralmente en secciones previas (anti-IDOR, idempotencia, outbox, etc.) sino que se enfoca en los **riesgos residuales** que persisten incluso con los mecanismos definidos en §1 a §12. Cada riesgo trae descripción, impacto, probabilidad, severidad combinada, mitigación específica, dueño y señales tempranas para detección.

### 13.1. Metodología

#### 13.1.1. Escala

| Eje | Niveles | Comentario |
|-----|---------|------------|
| Probabilidad | `baja` / `media` / `alta` | Evaluada para el horizonte de F8 (14-16 semanas). |
| Impacto | `bajo` / `medio` / `alto` / `crítico` | `crítico` reserva para pérdida de datos, fuga cross-tenant, incumplimiento regulatorio. |
| Severidad | `B`/`M`/`A`/`C` (combinada) | Función conservadora: el peor de los dos ejes domina en zona alta. |

Matriz severidad (referencial):

```
Impacto →     bajo    medio   alto    crítico
Probabilidad
  baja        B       B       M       A
  media       B       M       A       C
  alta        M       A       C       C
```

#### 13.1.2. Estructura por riesgo

Cada riesgo se documenta con: ID, título, descripción, impacto, probabilidad, severidad combinada, mitigación primaria, controles complementarios, dueño, señales tempranas (lo que detecta el problema antes de que se materialice) y enlaces a secciones donde se trata el control concreto.

### 13.2. Top-10 riesgos del alcance F8

Vista resumida:

| ID | Riesgo | Eje principal | Probabilidad | Impacto | Severidad |
|----|--------|---------------|--------------|---------|-----------|
| R1 | Divergencia silenciosa en doble escritura | migración | media | crítico | **C** |
| R2 | Eventos en vuelo perdidos durante cutover | migración | baja | alto | **A** |
| R3 | Pérdida total del VPS (SPOF de infraestructura) | infraestructura | baja | crítico | **A** |
| R4 | Bus factor: conocimiento concentrado en un operador | equipo | alta | alto | **C** |
| R5 | DLQ creciente sin atención humana | operativo | media | alto | **A** |
| R6 | Cambio regulatorio DIAN durante la migración | externo / compliance | media | alto | **A** |
| R7 | Capacidad VPS insuficiente en cierre mensual | performance | media | alto | **A** |
| R8 | Compromiso de credenciales o certificado DIAN | seguridad | baja | crítico | **A** |
| R9 | ACL temporal se vuelve permanente (deuda técnica) | técnico | alta | medio | **A** |
| R10 | Fuga cross-tenant + incumplimiento Habeas Data | seguridad / compliance | baja | crítico | **A** |

Severidades **C** = atención permanente con plan activo; **A** = atención periódica con métricas.

### 13.3. Detalle por riesgo

#### R1. Divergencia silenciosa en doble escritura

| Atributo | Valor |
|----------|-------|
| Descripción | En F8.3, F8.4 y F8.5 se opera simultáneamente sobre monolito y servicio nuevo. Una divergencia centavo a centavo en saldos, totales o asientos contables puede pasar inadvertida si la reconciliación nocturna falla o si los datos comparados no son exhaustivos. |
| Impacto | crítico (datos financieros incorrectos en producción, ajustes manuales, riesgo regulatorio) |
| Probabilidad | media (es la naturaleza del enfoque strangler) |
| Severidad | **C** |
| Mitigación primaria | Reconciliación nocturna a tolerancia 0 (§8.3, §8.8.6). Comparación incluye totales, saldos por rubro, asientos por comprobante, liquidaciones por empleado. |
| Controles complementarios | Tests E2E previos al cutover, drill de rollback (§8.11.3), métricas `reconciliation_diff_count`, alertas P1 ante cualquier diff. |
| Dueño | Eduardo (operador) |
| Señales tempranas | `reconciliation_diff_count > 0`, divergencia en panel de SLO contable, reportes de cierre desactualizados, queja de tenant. |

#### R2. Eventos en vuelo perdidos durante cutover

| Atributo | Valor |
|----------|-------|
| Descripción | Durante el flip de un feature flag, eventos que estaban siendo procesados por el sistema viejo pueden no haber sido entregados al nuevo. Si no se replay-an correctamente, el flujo (CDP, comprobante, DIAN) queda incompleto. |
| Impacto | alto (documentos faltantes, intervención manual) |
| Probabilidad | baja (outbox + at-least-once + audit + replay manuales mitigan el riesgo) |
| Severidad | **A** |
| Mitigación primaria | Outbox transaccional + at-least-once + idempotencia por `event_id` (§6). Replay desde audit log de `eventos-service` (§6.7.1). |
| Controles complementarios | Cutover en ventana de bajo tráfico (§10.8.3), pausa del relay segundos antes del flip, verificación de que `outbox_pending_total == 0` antes de continuar. |
| Dueño | Eduardo |
| Señales tempranas | `outbox_oldest_seconds > 60` durante cutover, queue depth anómala, `dlq_event_total` repuntando, audit log con gaps. |

#### R3. Pérdida total del VPS (SPOF de infraestructura)

| Atributo | Valor |
|----------|-------|
| Descripción | El despliegue F8 corre en un único VPS por entorno. Pérdida del VPS (vendor incident, disco fundido, intrusión) implica downtime hasta restaurar en uno nuevo. |
| Impacto | crítico (downtime extenso si los backups no están al día o el plan de restore no está probado) |
| Probabilidad | baja |
| Severidad | **A** |
| Mitigación primaria | Backups regulares con replicación off-site cifrada (§9.12). Drill mensual de restore en VPS sandbox (§9.12.3). |
| Controles complementarios | RTO objetivo 2 h (§9.11.3), runbook de DR (§14), monitoreo `backup_last_success_timestamp`. |
| Dueño | Eduardo |
| Señales tempranas | Alerta `backup obsoleto`, drill mensual fallido, métricas de host degradadas (disco, IO). |

#### R4. Bus factor: conocimiento concentrado

| Atributo | Valor |
|----------|-------|
| Descripción | Eduardo es el único operador con visibilidad completa del sistema. Una indisponibilidad (enfermedad, viaje sin acceso) durante una fase crítica (cutover, incidente P1) puede bloquear la operación. |
| Impacto | alto |
| Probabilidad | alta |
| Severidad | **C** |
| Mitigación primaria | Documentación exhaustiva (este documento + `CLAUDE.md` + runbooks). Todas las acciones operativas tienen comando `make` reproducible (§9.13.2). Custodio secundario de llave age (§12.5.2). |
| Controles complementarios | Bitácoras públicas (`ROLLBACK_LOG.md`, `SECRETS_ROTATION_LOG.md`, `INCIDENT_LOG.md`). Pareo eventual con segundo desarrollador en fases F8.4 y F8.5. |
| Dueño | Eduardo |
| Señales tempranas | Acumulación de tareas atrasadas, ausencia de actualizaciones en bitácoras, drill de restore atrasado. |

#### R5. DLQ creciente sin atención humana

| Atributo | Valor |
|----------|-------|
| Descripción | Eventos que entran en la DLQ tras agotar reintentos requieren intervención humana (`POST /dlq/{event_id}/replay/` o descarte con motivo). Si nadie revisa la DLQ regularmente, se acumulan eventos y el flujo se desincroniza (CDP no creados, comprobantes faltantes). |
| Impacto | alto |
| Probabilidad | media |
| Severidad | **A** |
| Mitigación primaria | Alerta P2 cuando `dlq_event_total` crece por encima del umbral (§11.8.2). Revisión diaria de la DLQ como parte de la rutina operativa. |
| Controles complementarios | Dashboard "Bus de eventos" con DLQ destacada (§11.6.1). Runbook de gestión de DLQ (§14). Métricas de tiempo medio de resolución por evento. |
| Dueño | Eduardo |
| Señales tempranas | DLQ con > 5 eventos sin atender, conteo por consumer subiendo, alertas P2 acumuladas. |

#### R6. Cambio regulatorio DIAN durante la migración

| Atributo | Valor |
|----------|-------|
| Descripción | La DIAN puede publicar nuevas resoluciones (cambios al XML, nuevos campos obligatorios, cambios de URL del servicio) durante F8. Si la migración está en fase shadow o cutover, hay riesgo de divergencia entre monolito y servicio nuevo por desfase de implementación. |
| Impacto | alto |
| Probabilidad | media |
| Severidad | **A** |
| Mitigación primaria | Versión del XML congelada durante shadow (§8.7.6); si la DIAN publica cambio, se pausa el avance y se absorbe el cambio simultáneamente en ambos lados antes de cualquier cutover. |
| Controles complementarios | Suscripción al canal oficial de la DIAN, revisión legal de cambios, validador automático contra schemas DIAN. |
| Dueño | Eduardo + asesor contable/tributario |
| Señales tempranas | Publicación de borrador DIAN, alerta de schema validation en CI tras pull de schemas oficiales actualizados. |

#### R7. Capacidad VPS insuficiente en cierre mensual

| Atributo | Valor |
|----------|-------|
| Descripción | El pico de carga del cierre mensual combina cálculo de nómina + generación masiva de XML DIAN + comprobantes + reportes. Puede saturar CPU/RAM/IO del VPS y degradar la disponibilidad de todos los servicios. |
| Impacto | alto |
| Probabilidad | media |
| Severidad | **A** |
| Mitigación primaria | Dimensionado conservador del VPS (16 vCPU / 32 GB / 500 GB SSD, §9.10) con 40 % holgura. Réplicas múltiples del web (§9.5.5). Workers en colas separadas. |
| Controles complementarios | Pruebas de carga previas al primer cierre en producción del servicio nuevo. Métricas de saturación con alertas P2 antes del 80 % de uso sostenido. Plan de escalado vertical documentado (§9.10.2). |
| Dueño | Eduardo |
| Señales tempranas | CPU > 70 % sostenido, swap usado, latencia degradada en endpoints comunes, queue depth creciendo durante el cierre. |

#### R8. Compromiso de credenciales o certificado DIAN

| Atributo | Valor |
|----------|-------|
| Descripción | Fuga de un secreto (password DB, AMQP, `JWT_SIGNING_KEY`, `client_secret`, certificado DIAN). Implica capacidad de actuar como el sistema o como un servicio, comprometiendo datos o emitiendo documentos fraudulentos. |
| Impacto | crítico |
| Probabilidad | baja |
| Severidad | **A** |
| Mitigación primaria | SOPS + age (§9.9.2, §12.5), tmpfs para certs DIAN, rotación periódica con disparadores ante sospecha (§12.5.4), detect-secrets en CI + pre-commit (§10.6). |
| Controles complementarios | Alertas operacionales por uso anómalo (§12.9.1). Procedimiento de respuesta inmediata (§12.9.2). Audit log de subida de certificados. |
| Dueño | Eduardo |
| Señales tempranas | Spike de fallos auth, `kid` desconocido, token con `aud` extraño, secret detectado en CI, alerta de la DIAN por uso inesperado. |

#### R9. ACL temporal se vuelve permanente

| Atributo | Valor |
|----------|-------|
| Descripción | Los ACL agregados al monolito en F8.2-F8.5 deben desmantelarse en la fase decommission. La presión operativa o la falta de tiempo puede llevar a posponer indefinidamente esa limpieza, dejando el monolito con código muerto, complejidad acumulada y dificultad para evolucionar. |
| Impacto | medio |
| Probabilidad | alta |
| Severidad | **A** |
| Mitigación primaria | Plazo máximo declarado de 30 días post-cutover para decommission (§8.4.1, §8.13). Métrica de cobertura ACL versus servicio nuevo. PR de limpieza explícito como criterio de listo (§8.4.2 gate-4). |
| Controles complementarios | Revisión mensual del backlog de decommission. Auditoría arquitectónica trimestral. |
| Dueño | Eduardo |
| Señales tempranas | Plazo de 30 días vencido sin PR de limpieza, métricas de uso del código viejo siguen > 0 después de cutover. |

#### R10. Fuga cross-tenant + incumplimiento Habeas Data

| Atributo | Valor |
|----------|-------|
| Descripción | Un bug en filtrado por `tenant_id` o una consulta service-to-service sin header `X-Tenant-ID` puede exponer datos de un tenant a otro. Bajo legislación colombiana (Ley 1581 de 2012, Habeas Data), esto implica notificación obligatoria y posibles sanciones de la SIC. |
| Impacto | crítico |
| Probabilidad | baja (las invariantes de §12.2 reducen mucho el riesgo, pero no a cero) |
| Severidad | **A** |
| Mitigación primaria | Multi-tenant invariante (§12.2), anti-IDOR (§12.2.3), `tenant_id` obligatorio en service tokens vía header (§12.2.5), tests específicos cross-tenant. |
| Controles complementarios | Code review enfocado en filtros de tenant en PRs de servicios financieros. Auditoría periódica de queries cross-tenant en logs. Plan de comunicación a tenants (§12.9.4). |
| Dueño | Eduardo + asesor legal |
| Señales tempranas | Queries de un servicio con `tenant_id` distinto al header en logs, lecturas anómalas detectadas por tenant, queja del tenant. |

### 13.4. Riesgos menores pero atendidos

Lista breve de riesgos por debajo del top-10 pero seguidos en métricas y dashboards:

| ID | Riesgo | Mitigación clave |
|----|--------|-------------------|
| R11 | Migración de catálogo de conceptos genera datos inconsistentes | Script `diff_catalogos` antes de cada cutover (§8.12). |
| R12 | DNS interno de Docker resuelve mal tras restart | Reintento con backoff en cliente HTTP (§7.7.3). |
| R13 | Pico de almacenamiento por XML DIAN no purgados | Política de retención + replicación off-site + alertas de espacio (§9.10). |
| R14 | Versionado de eventos genera incompatibilidad accidental | Validación CI con `jsonschema-diff` (§10.6). |
| R15 | Latencia inesperada del cliente OAuth `iam-service` | Cache de service token + circuit breaker (§7.5.3, §7.8). |
| R16 | Reconciliación nocturna se vuelve lenta a medida que crecen datos | Paralelización por tenant + métricas de duración. |
| R17 | Backup off-site con vendor falla silenciosamente | Métrica `backup_last_success_timestamp` por destino + drill mensual. |
| R18 | Cambios en el frontend asumen API monolito tras cutover | OpenAPI diff en CI bloquea merges incompatibles (§10.6). |
| R19 | Operador olvida bloqueo de cutover en cierre fiscal | Pipeline rechaza deploy automáticamente en ventanas prohibidas (§10.8.3). |
| R20 | Acumulación de `processed_events` degrada inserts del consumidor | Comando `purgar_processed_events` con TTL 90 días + métricas (§5.9.2). |

### 13.5. Indicadores agregados de salud de la migración

Estos indicadores agregan visibilidad cross-riesgo y se vigilan en el dashboard ejecutivo de F8.

| Indicador | Fórmula informal | Umbral verde | Umbral rojo |
|-----------|------------------|--------------|-------------|
| Avance de fases | (fases completadas / 6) | ≥ 1/6 por mes | sin avance > 4 semanas |
| Cobertura E2E | % de flujos críticos cubiertos por tests automáticos | ≥ 95 % | < 90 % |
| `reconciliation_diff_count` (24 h) | conteo de divergencias en últimas 24 h | 0 | > 0 sostenido |
| `outbox_pending_total` p95 | percentil 95 de profundidad de outbox | < 100 | > 1000 |
| `dlq_event_total` (24 h) | eventos en DLQ últimas 24 h | 0 | > 5 sin atender > 1 h |
| Edad del último backup | `now() - backup_last_success_timestamp` | < 1× periodo | > 2× periodo |
| Cobertura runbooks | runbooks publicados / alertas declaradas | ≥ 95 % | < 80 % |
| Ratio ACL viva | LOCs de ACL activos por fase decommissioned | 0 fases > 30 días post-cutover | 1+ fase con ACL > 30 días |
| Pendiente de scopes/permisos | scopes sin documentar / total | 0 | > 5 |

### 13.6. Revisión periódica de riesgos

- **Semanal:** revisión de R1, R5, R7 (operativo cercano). Bitácora del operador.
- **Quincenal:** revisión de R2, R3, R6 durante fases activas; mensual fuera de fase.
- **Mensual:** revisión completa del top-10 + R11..R20. Postmortem si algún riesgo se materializó.
- **Por fase F8.X:** revisión del riesgo específico de la fase antes de cada gate (§8.4.2).

Cada revisión registra: estado, cambios desde la revisión anterior, acciones tomadas, dueño responsable.

### 13.7. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Top-10 riesgos consolidados con severidad declarada (C/A).
2. Cada riesgo tiene mitigación primaria + controles complementarios + dueño + señales tempranas.
3. Lista de riesgos menores (R11-R20) mantenida en dashboards.
4. Indicadores agregados de salud de la migración con umbrales verde/rojo.
5. Cadencia de revisión declarada: semanal, quincenal, mensual, por gate.
6. Dueño primario de la mayoría de riesgos en F8: Eduardo (por bus factor R4 explícito).

**Decisiones diferidas a secciones posteriores:**

- Runbooks por riesgo y por alerta → §14.
- Procedimiento exhaustivo de incident response por categoría → §14.
- Plan de rotación operativa cuando haya equipo mayor a una persona → fuera de F8.
- Acciones correctivas tras postmortems → bitácoras del proyecto, fuera del alcance del documento maestro.

---

## 14. Plan de despliegue

Esta sección operacionaliza el despliegue de los servicios F8: orden por fase, ventanas válidas, checklists pre y post-deploy, procedimientos staging→smoke→producción, coordinación con cutover, roles y señales de abortar. El detalle de rollback formal vive en §15; aquí se cubren los rollbacks **inmediatos** durante la propia ventana de despliegue.

### 14.1. Filosofía operativa

1. **Un despliegue, una intención.** Un mismo deploy no acumula múltiples cambios no relacionados. Si hace falta combinar, se documenta y se mide el impacto por separado.
2. **Staging primero, siempre.** Producción nunca recibe nada que no haya pasado por staging y smoke verdes.
3. **Reversibilidad como precondición.** Antes de pulsar deploy a producción, el tag previo está identificado y el comando de rollback ensayado.
4. **Cutover y despliegue son eventos distintos.** Un despliegue solo cambia binario y configuración. Un cutover cambia el tráfico real entre monolito y servicio nuevo (feature flags, §8). Pueden coincidir en el mismo día pero se gestionan como pasos separados.
5. **El operador no improvisa.** Cada paso del despliegue está en el checklist. Si una situación no está en el checklist, se detiene y se documenta.

### 14.2. Roles y responsabilidades

Durante F8, con un único operador, la persona en cada rol puede ser la misma pero los roles se nombran explícitamente para que la responsabilidad sea consciente.

| Rol | Responsabilidades durante el despliegue |
|-----|------------------------------------------|
| **Operador (deploy lead)** | Ejecuta el procedimiento. Decide go/no-go en cada gate. Mantiene la bitácora del deploy. |
| **Revisor (release reviewer)** | Aprueba el PR de promoción a producción. Verifica que el checklist pre-deploy esté completo. En F8 unipersonal, el revisor es la misma persona en un slot horario separado o asistido por IA con doble verificación. |
| **Custodio de secretos** | Disponible para descifrar/rotar secretos si el deploy lo requiere. Es Eduardo o el custodio secundario (§12.5.2). |
| **Observador de métricas** | Vigila dashboards y alertas durante y después del deploy. Decide abortar si alguna señal de §14.11 dispara. |
| **Stakeholder de negocio** | Notificado del cutover, no del deploy técnico. Avisado si el deploy afecta capacidades funcionales. |

Reglas:

- Todo deploy queda registrado con: timestamp, servicio, tag origen, tag destino, ejecutor, resultado, comentarios. Bitácora `infra/DEPLOY_LOG.md`.
- Toda promoción a producción pasa por el PR de §10.8.2 con `environment: production` y aprobación humana explícita.

### 14.3. Ventanas de despliegue

Consolidación de §10.8.3 y §8.12.

#### 14.3.1. Ventanas permitidas

| Entorno | Días | Horas (America/Bogota) |
|---------|------|------------------------|
| development | siempre | siempre |
| staging | cualquier día laboral | 08:00 – 20:00 |
| production | martes, miércoles, jueves | 10:00 – 16:00 |

Excepciones:

- Despliegue de seguridad crítica (P1): cualquier ventana, autorizado por operador.
- Hotfix de incidente activo: cualquier ventana, con bitácora obligatoria.

#### 14.3.2. Ventanas bloqueadas

Producción está **automáticamente bloqueada** durante:

| Bloqueo | Periodo |
|---------|---------|
| Cierre mensual previo | últimos 5 días hábiles del mes |
| Cierre mensual posterior | primeros 5 días hábiles del mes |
| Cierre fiscal anual | declarado por configuración: típicamente diciembre 20 – enero 20 |
| Festivos colombianos | día festivo + día siguiente |
| Periodos de freeze por error budget agotado (§11.7.2) | hasta restauración de presupuesto |

El pipeline rechaza promoción a producción durante estos bloqueos. Override solo por incidente activo con justificación en el PR.

### 14.4. Orden de despliegue por fase F8

Resumen integrador con §8.

| Fase | Despliegues productivos esperados | Servicios afectados | Cutover asociado |
|------|------------------------------------|---------------------|-------------------|
| F8.0 | infraestructura base (Traefik, RabbitMQ, observabilidad, registry, plantillas) | infra | — |
| F8.1 | monolito (relay outbox) + `eventos-service` v0.x | monolito, eventos | sí (drenado in-process → bus) |
| F8.2 | `dian-service` v0.x → v1.0 | dian-service | sí, progresivo por tenant |
| F8.3 | monolito (ACL contab) + `contabilidad-service` v0.x → v1.0 | monolito, contabilidad | sí, big-bang por tenant |
| F8.4 | monolito (ACL presupuesto) + `presupuesto-service` v0.x → v1.0 | monolito, presupuesto | sí, big-bang por tenant |
| F8.5 | monolito (ACL nómina) + `nomina-service` v0.x → v1.0 | monolito, nomina | sí, progresivo por cohorte |

Reglas de orden:

- Dentro de una fase, **se despliega el servicio nuevo primero** y luego el monolito con su ACL apuntando al servicio nuevo. El servicio nuevo debe estar listo para recibir tráfico shadow antes de que el ACL lo invoque.
- El cutover (flip de feature flag por tenant) **no es un deploy**; ocurre con servicios ya estables en shadow durante > 7 días (gate-3, §8.4.2).
- Durante una fase F8.X, las demás fases no reciben deploys de feature; solo bugfixes urgentes.

### 14.5. Checklist pre-deploy genérico

Lista de verificación obligatoria antes de promover cualquier servicio a producción. Marcas obligatorias en el PR de promoción.

| # | Item | Verifica |
|---|------|----------|
| 1 | Ventana permitida | El día/hora está en §14.3.1 y no hay bloqueo activo. |
| 2 | CI verde en `main` | Pipeline del servicio en último commit verde, sin warnings de seguridad sin justificar. |
| 3 | Cobertura tests ≥ 80 % global / 95 % módulos críticos | Reporte adjunto al PR. |
| 4 | Contratos validados | `openapi-diff` y `jsonschema-diff` sin breaking changes no documentados. |
| 5 | Migraciones forward-compatible | Si hay migración: solo añade (tablas, columnas opcionales). Sin DROP en este deploy. |
| 6 | Imagen escaneada sin CVE crítico sin excepción documentada | Trivy report adjunto. |
| 7 | Smoke test definido | Lista de endpoints/flujos a verificar post-deploy, declarada en `services/<servicio>/SMOKE_TESTS.md`. |
| 8 | Tag previo identificado | El SemVer actual de producción está anotado en el PR de promoción para rollback inmediato. |
| 9 | Rollback ensayado | `make rollback ENV=production VERSION=<tag-previo>` ejecutado al menos una vez en staging. |
| 10 | Dashboards en pantalla | Operador tiene abiertos los dashboards del servicio y de bus durante el deploy. |
| 11 | Bitácora abierta | Plantilla rellena en `infra/DEPLOY_LOG.md` con timestamp y motivo. |
| 12 | Comunicación de cambio | Si el deploy implica cambios visibles para usuarios (no típico en F8 estricto), notificación enviada antes. |

El PR de promoción no se mergea si algún ítem no está marcado.

### 14.6. Checklist pre-deploy por servicio

Items específicos adicionales al genérico.

#### 14.6.1. `nomina-service`

- Catálogo de conceptos vigente reconciliado con monolito (`diff_catalogos` sin diferencias).
- `snapshot_rubros` y `snapshot_centros_costos` con `ultimo_sync` reciente (< 1 h).
- Tabla `processed_events` purgada hasta TTL.
- Cobertura específica de cálculo de nómina > 95 %.
- Periodo de prueba en staging calculado al centavo igual que monolito en 24 h previas.

#### 14.6.2. `presupuesto-service`

- Vigencia activa abierta en el servicio (`estado=ABIERTA`).
- Saldos por rubro reconciliados con monolito a tolerancia 0 (job nocturno anterior verde).
- Tabla `processed_events` y `idempotency_keys` purgadas.
- Tests de invariante de saldo (`presupuesto_actual = disponible + ejecutado + cdps_certificados`) en verde.

#### 14.6.3. `contabilidad-service`

- Plan de cuentas idéntico al monolito (hash MD5 comparado).
- Mapeos `concepto→cuenta` y `rubro→cuenta` cargados y validados.
- `libros_mensuales` recalculados hasta el mes anterior.
- Periodo contable abierto en el servicio.

#### 14.6.4. `dian-service`

- Configuración DIAN (ambiente, URL, NIT software, número software) verificada y firmada por operador.
- Certificado digital vigente con > 30 días para expirar.
- Conectividad a la URL DIAN comprobada (`/health/ready` valida ping al endpoint DIAN).
- En despliegues durante F8.2 shadow: ambiente operativo es `PRUEBAS`; el flip a `PRODUCCION` se hace explícitamente y queda registrado.

#### 14.6.5. `eventos-service`

- Tabla `eventos_auditados` con particiones del mes actual + siguiente creadas.
- Conexión a fanout `events.audit.fanout` verificada.
- Espacio en disco para `eventos_auditados` > 30 % libre.
- Job de purga programado y verificado.

#### 14.6.6. Monolito (durante F8.1–F8.5)

- Feature flags relevantes con valor por defecto definido (sin cambiar comportamiento por sí solos).
- ACL activo apunta al servicio nuevo o al código viejo según flag.
- Tests de regresión del monolito verdes.

### 14.7. Procedimiento de despliegue: staging

Disparado automáticamente tras merge a `main` con paths-filter (§10.3.8).

1. **Etapa de imagen** del servicio publica `gesprecon/<servicio>:sha-<gitsha7>` al registry.
2. **Pipeline staging** ejecuta `make deploy ENV=staging` que:
   - Pulls de la imagen.
   - Migra esquema (`python manage.py migrate`) si hay migración (forward-compatible siempre).
   - Hace `docker compose up -d <servicio>` con la nueva imagen, manteniendo healthcheck del previo durante 60 s antes de matar (rolling restart por réplica).
   - Carga semillas/parametrizaciones nuevas si las hay (idempotente).
3. **Smoke test staging** (§14.9.1).
4. **Resultado**:
   - Verde: tag mutable `gesprecon/<servicio>:staging` apunta a la nueva imagen.
   - Rojo: rollback automático al tag anterior, alerta al operador.

Tiempo objetivo total: < 8 min desde merge hasta smoke verde.

### 14.8. Procedimiento de despliegue: producción

#### 14.8.1. Pre-deploy

1. **Operador** abre PR de promoción modificando `infra/compose/docker-compose.production.yml` con el SemVer destino (no tag mutable).
2. **Revisor** valida checklist genérico (§14.5) + específico (§14.6).
3. **CI** del PR ejecuta:
   - Lint del Compose.
   - Plan de cambios (qué tags cambiarán).
   - Validación de ventana (rechazado si bloqueada).
4. **Aprobación humana** en GitHub environment `production`.

#### 14.8.2. Deploy

1. **Operador** ejecuta `make deploy ENV=production` desde su entorno con acceso al VPS (SSH key del secret manager).
2. Pasos automáticos del comando:
   - Descifrar secretos con sops + age.
   - SSH al VPS.
   - `docker compose pull <servicio>`.
   - Migraciones forward-compatible (idempotentes).
   - Rolling restart del servicio (réplica por réplica para `web`; el `worker` para un instante, mitigado por outbox + colas).
   - Espera healthcheck `ready` < 60 s por réplica.
3. Timeout total del deploy: 10 min. Si excede, abortar y rollback (§14.11).

#### 14.8.3. Post-deploy

1. **Smoke test producción** (§14.9.2).
2. **Sustained check** de 30 min (§14.9.3).
3. Si verde:
   - Promoción del tag mutable `gesprecon/<servicio>:production` apunta a la nueva imagen.
   - Cierre de bitácora con métricas observadas.
4. Si rojo:
   - Rollback inmediato (§14.11) usando tag previo registrado en el PR.

### 14.9. Validaciones post-deploy

#### 14.9.1. Smoke staging

Suite por servicio definida en `services/<servicio>/SMOKE_TESTS.md`. Cobertura mínima:

| Servicio | Endpoints/flujos verificados |
|----------|-------------------------------|
| `nomina-service` | `GET /health/ready`, `GET /api/v1/nomina/periodos/?page_size=1`, crear periodo BORRADOR, listar empleados, generar evento `nomina.calculada.v1` de prueba en sandbox tenant. |
| `presupuesto-service` | `GET /health/ready`, `GET /api/v1/presupuesto/rubros/?page_size=1`, `GET /internal/v1/presupuesto/vigencias/2026/estado/`, crear CDP en sandbox tenant. |
| `contabilidad-service` | `GET /health/ready`, listar plan de cuentas, crear comprobante manual en sandbox, leer libro diario del día. |
| `dian-service` | `GET /health/ready` (incluye ping a DIAN PRUEBAS), generar XML de un periodo de prueba, validar firma, validar contra schema DIAN local. |
| `eventos-service` | `GET /health/ready`, query audit con filtro de últimos 5 min, lectura de queue stats. |

Todas en menos de 5 min. Si alguna falla → rollback automático.

#### 14.9.2. Smoke producción

Misma suite que staging pero contra producción y contra el tenant sandbox marcado para tests sintéticos (tenant `test-prod-canary` con datos representativos). No corre sobre tenants reales.

#### 14.9.3. Sustained check (30 min post-deploy)

Vigilancia activa de 30 min tras smoke verde, sin rollback automático pero con criterios para abortar manualmente:

| Indicador | Valor verde | Acción si rojo |
|-----------|-------------|----------------|
| Error rate del servicio | < 1 % | rollback inmediato |
| Latencia p95 vs baseline (24 h previas) | desviación < 30 % | investigación; si > 2× rollback |
| `outbox_pending_total` | estable o decreciente | si crece sostenido > 10 min → rollback |
| `dlq_event_total` | sin nuevas entradas | si aparecen → rollback |
| Circuit breaker hacia dependencias | cerrado | rollback si abierto > 5 min |
| Métricas de DB (conexiones, deadlocks) | sin desviaciones | rollback si saturación |
| Logs `ERROR` y `CRITICAL` | volumen baseline | rollback si spike sostenido |

El operador permanece atento durante los 30 min. Tras el sustained check verde, el deploy se considera estable.

#### 14.9.4. Validaciones específicas según fase F8

Durante las fases de migración, se añaden:

- **F8.1**: comprobar que cada evento publicado por el monolito aparece en `eventos_auditados` (cobertura 100 % durante 1 h).
- **F8.2**: en shadow, comparar XML generado por monolito vs servicio nuevo (`xml-diff` reporta 0 diferencias). En cutover, monitorear envíos exitosos a DIAN.
- **F8.3 / F8.4 / F8.5**: tras deploy del servicio nuevo, verificar que la reconciliación nocturna siguiente cierra a tolerancia 0.

### 14.10. Coordinación con cutover y doble escritura

El despliegue **no es** el cutover. Esquema típico de una fase de migración:

```
   Día D    deploy del servicio nuevo en shadow (sin tráfico real)
       ↓
   D + 1   smoke staging + smoke producción + sustained check
       ↓
   D+1..D+7  shadow activo: reconciliación nocturna, comparación
       ↓ gate-3 OK
   Día C   cutover (flip de feature flag) — NO es un deploy
       ↓
   C+1..C+14  observación intensiva, métricas estables, métricas de negocio
       ↓ gate-4 OK
   C + 14  decommission (PR de limpieza del monolito) — sí es un deploy
```

Reglas de coordinación:

- Un **cutover no se hace el mismo día que un deploy**. Mínimo 24 h de separación para que el deploy se estabilice antes del flip.
- El cutover de F8.3, F8.4 y F8.5 (big-bang por tenant) se hace en **sábado madrugada** (Bogotá), fuera de ventanas de cierre, con el operador presente.
- Durante la doble escritura previa al cutover, los deploys del servicio nuevo siguen su cadencia normal pero **no se despliega el monolito sin coordinar con el servicio nuevo** (cambios incompatibles del modelo).

### 14.11. Señales de abortar y rollback inmediato

Lista cerrada de condiciones que disparan **rollback inmediato** dentro de la ventana de deploy. El rollback inmediato es `make rollback ENV=production VERSION=<tag-previo>` ejecutado por el operador, o automático tras smoke fallido.

| Señal | Detección | Acción |
|-------|-----------|--------|
| Healthcheck `ready` no pasa en 60 s tras restart de réplica | Compose/Traefik | Rollback automático |
| Smoke test post-deploy falla | Pipeline | Rollback automático |
| Error rate del servicio > 5 % en los primeros 5 min | Prometheus | Rollback manual inmediato |
| Latencia p95 > 3× baseline en los primeros 5 min | Prometheus | Rollback manual inmediato |
| Aparición de `outbox_pending_total` > 1000 sin tendencia decreciente | Prometheus | Rollback manual |
| DLQ recibe > 5 eventos en 5 min | Prometheus | Rollback manual |
| Logs `CRITICAL` aparecen ≥ 3 veces en los primeros 10 min | Loki + alerta | Rollback manual + investigación |
| Migración falla a mitad | Pipeline | Rollback de imagen; estado de DB queda forward-compatible por diseño |
| Pérdida de conectividad a dependencia crítica (DB, RabbitMQ) | Healthcheck | Rollback manual + escalamiento R3/R7 |
| Aparece alerta P1 nueva en otro servicio coincidente con el deploy | Alertmanager | Rollback manual aunque el smoke del servicio desplegado esté verde |

Tras rollback inmediato:

1. Se confirma con smoke contra la imagen previa.
2. Bitácora documenta señal, hora exacta, decisión.
3. Se abre incidente para análisis y postmortem (R1..R10 según aplique).
4. No se intenta re-deploy hasta entender la causa raíz.

### 14.12. Runbooks asociados

Cada alerta crítica (§11.8) y cada señal de abortar (§14.11) tiene un runbook en `infra/runbooks/`. Lista mínima:

| Runbook | Cuándo se usa |
|---------|---------------|
| `runbooks/deploy-failed.md` | Despliegue interrumpido a mitad. |
| `runbooks/healthcheck-failing.md` | Healthcheck no se recupera. |
| `runbooks/outbox-stuck.md` | `outbox_oldest_seconds > 900`. |
| `runbooks/dlq-spike.md` | DLQ crece anómalamente. |
| `runbooks/dian-rejection.md` | DIAN rechaza envíos masivos. |
| `runbooks/db-saturated.md` | Conexiones DB al límite. |
| `runbooks/broker-down.md` | RabbitMQ inaccesible. |
| `runbooks/secret-leaked.md` | Detección de fuga de secreto. |
| `runbooks/cross-tenant-data.md` | Sospecha de fuga cross-tenant (R10). |
| `runbooks/total-vps-loss.md` | Pérdida del VPS (R3) — disaster recovery completo. |
| `runbooks/cutover-rollback.md` | Rollback de cutover por tenant. |

Cada runbook tiene la misma estructura: síntomas, comprobaciones rápidas, acciones de mitigación, escalamiento, validación post-mitigación.

### 14.13. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Cada despliegue trae **una intención única**; combinar cambios independientes está prohibido.
2. Roles del despliegue declarados (operador, revisor, custodio, observador, stakeholder), aunque coincidan en una sola persona durante F8.
3. Ventanas de producción: martes a jueves, 10:00–16:00 hora Bogotá; bloqueos automáticos en cierres y festivos.
4. Orden por fase F8.X: servicio nuevo primero, monolito con ACL después.
5. Cutover **no coincide** el mismo día que el deploy; separación mínima 24 h.
6. Cutover big-bang en sábado madrugada para F8.3, F8.4, F8.5.
7. Checklist pre-deploy genérico de 12 items + específico por servicio.
8. Procedimiento staging→smoke→producción con manual approval en producción.
9. Sustained check de **30 min** post-smoke en producción, con criterios verde/rojo declarados.
10. Smoke en producción contra **tenant sandbox** dedicado, nunca contra tenants reales.
11. Lista cerrada de **señales de abortar** con rollback inmediato.
12. Cada alerta y cada señal de abortar lleva runbook en `infra/runbooks/`.

**Decisiones diferidas a la siguiente sección:**

- Detalle del plan de rollback formal (más allá del rollback inmediato dentro de la ventana) → §15.
- Procedimientos paso a paso de cada runbook → fuera del documento maestro (los runbooks viven en `infra/runbooks/` y evolucionan con la operación).
- Estructura del equipo on-call cuando crezca → fuera de F8.

---

> **Fin de la sección 14.** La sección 15 se redacta a continuación; los anexos A-D se redactan en iteraciones siguientes tras revisión del owner.

---

## 15. Plan de rollback

### 15.1. Filosofía operativa del rollback

Un rollback no es un fracaso del despliegue; es una **cláusula de salida ensayada** que mantiene a Gesprecon en un estado consistente cuando un cambio se comporta peor de lo esperado en producción. La sección §14 cubre el rollback inmediato dentro de la ventana de despliegue (revertir imagen, abortar deploy, reabrir tráfico al monolito). Esta sección §15 cubre el rollback formal en sus cuatro dimensiones — despliegue, infraestructura, datos y cutover — y declara, fase a fase, el **punto de no-retorno** a partir del cual revertir deja de ser una opción trivial y pasa a ser una operación de recuperación.

Cinco principios rigen todo el plan:

1. **El rollback se diseña antes del cambio, no después.** Cada deploy y cada cutover se aprueba sólo si su procedimiento de rollback existe escrito, está enlazado en el ticket y se ha simulado al menos una vez en staging.
2. **No hay rollback destructivo de datos por defecto.** Toda migración es forward-compatible (§10.7): se prohíbe el `migrate --backward`, los `DROP COLUMN` inmediatos y los renames sin alias. Si una migración requiere acción inversa, se modela como una nueva migración **forward** (`drop_columna_x.py`), nunca como un revert estructural.
3. **At-least-once + idempotencia hacen el rollback de eventos seguro.** Los consumidores se diseñan para tolerar reentregas (`processed_events`, §6.7), así que revertir un consumidor a una versión anterior nunca pierde eventos: la nueva versión los reprocesa de forma idempotente.
4. **Doble escritura es el contrato de reversibilidad del cutover.** Mientras un tenant está en cutover, el monolito y los servicios nuevos contienen el mismo estado canónico. Apagar el cutover y reabrir el monolito es siempre posible **hasta el punto de no-retorno declarado**.
5. **El rollback se ejecuta con la misma disciplina que el deploy.** Mismos roles (§14.2), misma bitácora, misma validación post-acción. Un rollback mal ejecutado puede ser peor que el incidente original.

### 15.2. Taxonomía: cuatro tipos de rollback

F8 distingue cuatro tipos de rollback, con triggers, alcances y procedimientos distintos. Mezclarlos es la principal fuente de error operativo.

| Tipo | Qué revierte | Cuándo se aplica | Reversibilidad |
|------|--------------|------------------|----------------|
| **A. Rollback de despliegue** | Versión de imagen Docker de un servicio (de `vX.Y.Z` a `vX.Y.Z-1`). | Bug detectado dentro de la ventana de despliegue antes de cutover. | Trivial: cambiar tag, redeploy. |
| **B. Rollback de migración / infraestructura** | Esquema DB, configuración de broker, secretos, storage. | Migración rompió clientes en producción; broker mal configurado; secreto comprometido. | Forward-compatible para DB; reconfiguración para broker/secretos; restauración desde backup para storage. |
| **C. Rollback de cutover** | Enrutamiento de un tenant: vuelve del servicio nuevo al monolito. | El servicio nuevo presenta degradación funcional o de datos en un tenant ya cutoveado. | Posible mientras la doble escritura siga activa y el monolito no haya sido apagado. |
| **D. Rollback de datos** | Estado de filas en una BD afectadas por un bug o por un evento mal procesado. | Bug de cálculo escribió valores incorrectos; consumidor procesó eventos defectuosos; corrupción detectada. | Costoso: requiere restauración parcial desde backup + reproyección desde eventos. |

Cada tipo se trata en una subsección dedicada (15.5 → 15.9). Una incidencia real puede combinar varios tipos: por ejemplo, un bug en `presupuesto-service` puede requerir **A** (revertir imagen), **D** (corregir saldos) y **C** (devolver al monolito tenants impactados).

### 15.3. Triggers: cuándo activar qué rollback

La decisión de hacer rollback nunca es libre: se rige por las señales declaradas en §14.11 y por el catálogo de riesgos de §13. Esta tabla cierra el mapeo señal → tipo de rollback.

| Señal observada | Tipo de rollback | Decisor primario | Tiempo máximo para decidir |
|-----------------|------------------|------------------|----------------------------|
| Healthcheck del servicio nuevo no estabiliza en 10 min. | A | Operador | 10 min tras inicio del deploy |
| Error rate > 5% en `/v1/...` durante 5 min sostenidos. | A | Operador | 15 min |
| Latencia p99 degradada > 3× baseline por 10 min. | A | Operador + revisor | 20 min |
| Migración DB falla a mitad o deja la BD en estado inválido. | B | Custodio + DBA | Inmediato |
| Outbox no progresa en ningún servicio productor (`outbox_oldest_seconds > 1800`). | A o B | Operador | 30 min |
| DLQ crece > 10% del tráfico normal en ventana de 30 min. | A | Operador | 30 min |
| DIAN rechaza > 30% de envíos por causa atribuible al deploy. | A | Operador + dueño DIAN | 1 h |
| Discrepancia entre saldo en `presupuesto-service` y monolito > 1 centavo en cualquier tenant. | C + D | Custodio + Eduardo | Inmediato (incidente P1) |
| Datos cross-tenant en queries de un servicio nuevo (R10). | A + investigación forense | Eduardo | Inmediato; tráfico cortado al servicio antes del rollback |
| Secreto filtrado / clave comprometida. | B (rotación) | Eduardo | Inmediato |
| Pérdida total del VPS (R3). | Disaster recovery completo (fuera de §15, ver `runbooks/total-vps-loss.md`). | Eduardo | Inmediato |

Regla complementaria: ante señales ambiguas, se aplica **rollback primero, análisis después**. La bitácora del incidente registra hora, señal observada, tipo de rollback ejecutado y resultado. La causa raíz se investiga en el postmortem (§13.13), no en caliente.

### 15.4. Roles y responsabilidades durante el rollback

Los roles son los mismos declarados para el despliegue (§14.2). En F8 los cinco roles pueden recaer en una sola persona (Eduardo); aún así, las responsabilidades se enumeran por separado porque el orden de las acciones depende de ellas.

| Rol | Responsabilidad durante el rollback |
|-----|-------------------------------------|
| **Operador** | Ejecuta los pasos técnicos (revert de tag, redeploy, toggle de feature flag, ejecución de scripts de reconciliación inversa). |
| **Revisor** | Verifica cada paso antes de su ejecución. Si el operador y el revisor son la misma persona, se exige checklist físico tachado paso a paso. |
| **Custodio de datos** | Aprueba todo rollback que toque datos (tipo B con migración, tipo C, tipo D). Decide si se restaura desde backup, se reproyecta desde eventos o se corrige manualmente con script de compensación. |
| **Observador** | Mira Grafana / Loki / colas durante y después del rollback. Confirma que las señales que motivaron el rollback se apagan. |
| **Stakeholder** | Eduardo. Decide rollback de cutover (tipo C) y cualquier rollback que afecte a más de un tenant a la vez. |

Bitácora obligatoria: cada rollback abre una entrada en el log de incidentes con timestamp de inicio, tipo, alcance, decisores, pasos ejecutados, validaciones post-rollback y timestamp de cierre.

### 15.5. Rollback tipo A — Despliegue

**Aplicabilidad:** cualquier servicio (nomina, presupuesto, contabilidad, dian, eventos, monolito).

**Precondición:** la versión `N-1` está disponible como imagen inmutable `sha-<gitsha7>` en el registry (garantía dada por §10.3 — toda imagen se publica con tag inmutable además del tag semver).

**Procedimiento:**

| Paso | Acción | Decisor | Verificación |
|------|--------|---------|--------------|
| A.1 | Detener despliegue en curso si aún corre (Compose, abortar) o congelar tráfico nuevo al servicio si el deploy ya completó (Traefik weight 0). | Operador | Estado del despliegue en bitácora; tráfico congelado en métricas. |
| A.2 | Identificar tag inmutable de la versión anterior estable (`sha-<gitsha7>` correspondiente al commit previamente verde en producción). | Operador + revisor | Tag confirmado en bitácora; coincide con el commit-hash registrado en el último deploy exitoso. |
| A.3 | Actualizar `docker-compose.yml` del entorno para fijar la imagen al tag inmutable de N-1. Commit explícito en el repo de infra con mensaje `rollback(<servicio>): <versión> → <versión N-1> por <causa>`. | Operador | PR creado y mergeado en infra; CI verifica sintaxis. |
| A.4 | Pull de la imagen N-1 en todos los nodos / réplicas. | Operador | `docker images` muestra la imagen disponible. |
| A.5 | Rolling restart de las réplicas del servicio. Healthcheck de cada réplica debe pasar antes de pasar a la siguiente. | Operador | Healthcheck verde, métricas vuelven a baseline. |
| A.6 | Smoke test post-rollback (los mismos del checklist §14.6 para ese servicio). | Operador + revisor | Smoke pasa en tenant sandbox. |
| A.7 | Reabrir tráfico (Traefik weight 100) si se había cerrado. | Operador | Tráfico fluye, métricas estables. |
| A.8 | Sustained check 30 min (§14.9). | Observador | Sin nuevas alertas; señales originales apagadas. |
| A.9 | Cierre formal del rollback en bitácora. | Revisor | Entrada cerrada con timestamp. |

**Tiempo objetivo:** < 30 min desde decisión a cierre. Si excede 1 h, el rollback se reclasifica como incidente P1.

**Caso especial — outbox del servicio revertido:** la versión N-1 del servicio leerá la tabla `domain_events` con su propio esquema. Si la versión N introdujo columnas nuevas en `domain_events`, N-1 las ignora siempre y cuando sean **aditivas** (forward-compatible por contrato §10.7). Si la versión N introdujo cambios incompatibles en el esquema de eventos (caso prohibido por §3.4), el rollback A se vuelve inviable y debe escalarse a rollback B (esquema) + recuperación.

### 15.6. Rollback tipo B — Migraciones de datos e infraestructura

#### 15.6.1. Migraciones de BD: la regla forward-compatible

F8 prohíbe `python manage.py migrate --backward` en producción. Toda migración cumple las reglas de §10.7:

- Las migraciones **siempre son aditivas** (añaden columnas, índices, tablas) o **rellenan** datos.
- Las columnas viejas se conservan vivas hasta que dos versiones de aplicación posteriores hayan dejado de leerlas.
- Los drops y los renames se modelan como **dos despliegues separados**: primero el código deja de usar la columna, luego una migración posterior la elimina.

Consecuencia: un rollback de aplicación tipo A casi nunca requiere rollback de esquema, porque la migración deja la BD compatible con N y N-1.

#### 15.6.2. Cuando la migración fracasa a mitad

Escenarios y respuesta:

| Escenario | Estado de la BD | Procedimiento de rollback B |
|-----------|----------------|------------------------------|
| Migración falló antes de modificar datos (error de DDL detectado por Django en `pre_migrate`). | Esquema intacto. | Eliminar el archivo de migración del despliegue, redeploy de imagen N-1 (rollback A normal). |
| Migración añadió columna nueva pero el backfill falló a mitad. | Esquema con columna `NULL` parcial. | Mantener la columna; ejecutar script idempotente de backfill **forward** (`python manage.py backfill_<columna>`); reintentar deploy. No revertir el esquema. |
| Migración renombró una columna sin alias (violación de §10.7 que llegó a producción). | Esquema incompatible con N-1. | Restaurar la BD desde el backup pre-deploy más reciente. Tipo D combinado con tipo B. Eduardo decide. |
| Migración bloqueó la tabla > 30 s en producción. | Esquema migrado pero servicio degradado. | Abortar despliegue de aplicación N (rollback A). El esquema migrado queda en producción; la versión N-1 lo tolera por forward-compat. |

#### 15.6.3. Rollback de RabbitMQ

| Cambio | Procedimiento de rollback |
|--------|---------------------------|
| Nuevo exchange o queue mal configurado en producción. | Definir corrección como nueva configuración forward. Si la queue rota no se está consumiendo, eliminarla manualmente vía management UI con autorización del custodio. |
| TTL o DLQ mal definidos para una queue. | Modificar la queue con la API de RabbitMQ; los mensajes en vuelo siguen el TTL antiguo hasta vaciarse, los nuevos toman el correcto. |
| Pérdida total del broker (R5). | Levantar el broker desde backup (volumen persistente). Mientras está caído, los productores acumulan en `domain_events` (outbox no publica). Al volver, el outbox drena. No se pierden eventos. |

#### 15.6.4. Rollback de storage de adjuntos y XML DIAN

XML enviados a DIAN, PDFs generados y otros adjuntos viven en almacenamiento persistente (volumen montado). Procedimiento:

- **Adjuntos corrompidos por un bug:** restaurar la ruta afectada desde el último backup nocturno. Re-emitir los documentos perdidos desde la BD (que conserva el contenido lógico).
- **Pérdida total del storage:** restaurar desde backup. RPO objetivo: 24 h (backup nocturno).

#### 15.6.5. Rollback de secretos

Rotación es el rollback. Procedimiento:

1. Generar el nuevo secreto fuera de banda (Eduardo, nunca en el chat).
2. Actualizar el secreto cifrado con SOPS + age en el repo de infra. Commit firmado.
3. Redeploy de los servicios que consumen el secreto (recargan vars de entorno).
4. Invalidar el secreto antiguo en el proveedor (rotar clave RSA, revocar token DIAN, cambiar credencial DB).
5. Auditar logs por intentos de uso del secreto antiguo.

Plazo de rotación tras detección de fuga: **< 1 hora** para secretos críticos (claves DIAN, JWT RSA privada, credenciales DB de servicios productores).

### 15.7. Rollback tipo C — Cutover

El cutover de un tenant es la acción de §8 que pasa el enrutamiento de las operaciones nuevas del monolito al servicio nuevo. Su rollback **es posible mientras la doble escritura siga activa**. Es la dimensión más sensible de §15 porque afecta a un tenant productivo en operación.

#### 15.7.1. Precondiciones para que el rollback C sea posible

Tres condiciones simultáneas:

1. **La doble escritura del cutover sigue activa.** El monolito recibió escrituras espejo durante toda la ventana de cutover (§8.4) y conserva el estado actualizado.
2. **El feature flag por tenant es operable.** El flag `tenant.routing.target = service|monolith` se puede cambiar sin redeploy.
3. **El monolito sigue desplegado y saludable.** El rollback C se vuelve inviable cuando el monolito se ha apagado o desinstalado (punto de no-retorno, §15.10).

#### 15.7.2. Procedimiento de rollback de cutover

| Paso | Acción | Decisor | Verificación |
|------|--------|---------|--------------|
| C.1 | Eduardo declara incidente P1; abrir bitácora del rollback. | Eduardo | Bitácora abierta. |
| C.2 | Identificar tenants afectados (puede ser 1, varios o todos los cutoveados de la fase). | Eduardo + custodio | Lista de tenants en bitácora. |
| C.3 | Toggle del feature flag a `target = monolith` para los tenants afectados. Surte efecto en el siguiente request. | Operador | Métricas: tráfico de `/v1/...` del servicio nuevo a 0 para esos tenants; tráfico del monolito sube. |
| C.4 | El servicio nuevo continúa publicando eventos para las operaciones ya iniciadas (no se cancela en caliente; las saga abiertas terminan). El monolito reanuda las operaciones **nuevas** del tenant. | Custodio | Conteo de operaciones abiertas en servicio nuevo decrece a 0 en la siguiente hora. |
| C.5 | Activar **reconciliación inversa**: comparar estado del servicio nuevo y del monolito para cada agregado del tenant. Diferencias = bugs del cutover original. | Custodio + Eduardo | Reporte de diferencias en bitácora. Sólo deberían existir diferencias en operaciones de la ventana de cutover, no históricas. |
| C.6 | Para cada diferencia detectada, decidir: (a) aplicar al monolito la operación faltante con script de compensación; (b) anular en el monolito una operación duplicada; (c) ignorar si es campo derivado regenerable. | Custodio + Eduardo | Decisión registrada por diferencia. |
| C.7 | Una vez monolito = estado canónico, mantener la doble escritura inversa (monolito → servicio nuevo) hasta entender la causa raíz del rollback, para no perder la posibilidad de re-cutover. | Custodio | Doble escritura inversa activa, métricas confirman. |
| C.8 | Cierre formal del rollback C; nuevo cutover queda pendiente de análisis. | Eduardo | Bitácora cerrada. |

#### 15.7.3. Reconciliación inversa: criterios

La reconciliación inversa compara para cada agregado del tenant:

| Dimensión | Tolerancia | Acción si excede |
|-----------|-----------|------------------|
| Saldos de rubro presupuestal | 0 (centavo exacto) | Compensación manual obligatoria; incidente P1. |
| Estados de documento (CDP/RP/OP/PP, periodo nómina) | 0 (estado idéntico) | Forzar transición en monolito por script o por SQL controlado. |
| Sumas de devengos/deducciones de nómina | 0 (centavo exacto) | Recálculo en monolito para el periodo afectado. |
| Eventos publicados | El monolito debe haber recibido o re-emitido un equivalente | Si no, re-emitir desde el monolito tras volver. |
| Adjuntos / XML DIAN | Hash SHA256 idéntico | Si hash diverge, copiar el adjunto del servicio nuevo al monolito. |

#### 15.7.4. Comunicación con stakeholders durante rollback C

El rollback de cutover impacta a usuarios reales. Se exige aviso explícito por canal interno antes del paso C.3, indicando:

- Tenants afectados.
- Ventana esperada de degradación parcial (las operaciones abiertas en el servicio nuevo pueden tardar en confirmarse).
- Que los datos están seguros y que la doble escritura garantiza la integridad.

### 15.8. Rollback tipo D — Datos

Tipo D es la dimensión más cara y la última opción. Se aplica cuando un bug ha escrito datos incorrectos en producción y ni A, ni B, ni C los corrigen automáticamente.

#### 15.8.1. Decisión: backup vs. reproyección vs. compensación

Tres estrategias mutuamente excluyentes por agregado afectado:

| Estrategia | Cuándo | Riesgos |
|------------|--------|---------|
| **Restauración desde backup** | Bug afectó muchos agregados de un tenant en una ventana corta; el backup pre-bug existe y es reciente (< 24 h). | Pérdida de operaciones legítimas posteriores al backup; deben re-aplicarse desde eventos. |
| **Reproyección desde eventos** | Los eventos en `eventos-service` están íntegros; el bug afectó sólo la **proyección** (estado materializado), no la fuente de la verdad. | El log de eventos debe ser completo y no contaminado por el bug. |
| **Script de compensación forward** | Bug afectó pocos agregados, identificables, con corrección determinista. | Riesgo de introducir un nuevo bug en el script; obligatorio dry-run + revisión por el custodio. |

#### 15.8.2. Procedimiento general tipo D

| Paso | Acción | Decisor | Verificación |
|------|--------|---------|--------------|
| D.1 | Identificar el universo afectado: qué tenants, qué agregados, qué ventana temporal. Congelar escrituras al universo afectado (feature flag o lock en BD). | Custodio | Universo declarado en bitácora; escrituras congeladas verificadas en logs. |
| D.2 | Si rollback A es necesario (el bug está en código), ejecutarlo primero para impedir que el universo crezca. | Operador | Versión revertida. |
| D.3 | Elegir estrategia (15.8.1). Aprobación de Eduardo obligatoria. | Eduardo | Estrategia documentada. |
| D.4 | Ejecutar en **staging** un dry-run de la corrección con copia de los datos productivos del universo afectado. Comparar antes/después. | Custodio | Dry-run pasa todas las validaciones. |
| D.5 | Ejecutar en producción dentro de una transacción (`transaction.atomic()`); si la estrategia es restauración, cargar el backup en una BD lateral y migrar registro a registro, no reemplazar la BD completa. | Operador + custodio | Conteos antes/después coinciden con el dry-run. |
| D.6 | Re-aplicar las operaciones legítimas perdidas (paso D.5 con backup) reproyectando desde `eventos-service` los eventos posteriores al timestamp del backup, sólo para los agregados afectados. | Custodio | Eventos reprocesados; idempotencia garantizada por `processed_events`. |
| D.7 | Reactivar escrituras (D.1 inversa). | Operador | Tráfico normaliza. |
| D.8 | Notificación a stakeholders con resumen del incidente, alcance, datos corregidos, ventana de degradación. | Eduardo | Comunicación enviada. |
| D.9 | Postmortem obligatorio dentro de 5 días hábiles. | Eduardo | Postmortem publicado. |

**Tiempo objetivo (RTO):** varía con el alcance — minutos para compensación, horas para reproyección, hasta 8 h para restauración masiva. **Punto de pérdida de datos (RPO):** 24 h en el peor caso (último backup), 0 en el mejor (compensación o reproyección sin pérdida).

### 15.9. Rollback de despliegue del eventos-service

`eventos-service` merece tratamiento separado porque es **consumidor central** (§6.2) y porque las tablas `processed_events` y el broker dependen de su versión.

| Escenario | Tipo | Procedimiento |
|-----------|------|---------------|
| Nueva versión introdujo bug en un consumidor (auditoría, métricas, DLQ handling). | A | Rollback estándar a imagen N-1. Eventos en cola se reprocesan idempotentemente. Sin pérdida. |
| Nueva versión introdujo migración aditiva en su propia BD. | B | No requiere acción; forward-compatible. |
| Nueva versión cambió el esquema de `processed_events` (caso prohibido). | B + recuperación | Restaurar BD del eventos-service desde backup; reconstruir `processed_events` reprocesando desde el broker — los consumidores no productores son idempotentes por diseño, no causan daño al reentregar. |
| eventos-service cae completamente. | Disaster recovery | Los productores siguen escribiendo en sus tablas `domain_events`; el outbox per-servicio (§6.2) publica al broker; los consumidores que vivan en otros servicios siguen procesando. Sólo se pierde la **auditoría y métricas centralizadas** mientras eventos-service esté caído. Levantar nuevo eventos-service desde su backup; reanuda consumo. |

### 15.10. Punto de no-retorno por fase F8.X

Cada fase del plan de cutover (§8) tiene un punto a partir del cual el rollback tipo C deja de ser una operación trivial. El plan declara estos puntos de forma explícita para que ningún despliegue futuro los cruce por accidente.

| Fase | Acción que marca el punto de no-retorno | Estado posterior | Vía de retorno si se cruza |
|------|------------------------------------------|------------------|----------------------------|
| **F8.0 — Infra base** | Ninguna (sólo levanta broker, registry, observabilidad). | Reversible siempre. | N/A. |
| **F8.1 — eventos-service productivo** | Empezar a borrar eventos antiguos de `domain_events` del monolito tras 30 días de retención. | Antes: rollback total al monolito puro es posible. Después: la auditoría de eventos antiguos sólo vive en eventos-service. | Restaurar desde backup del eventos-service. |
| **F8.2 — Primer servicio (presupuesto-service) en lectura** | El frontend empieza a leer queries de catálogo desde `presupuesto-service` y el monolito deja de exponer esos endpoints. | Antes: rollback trivial — frontend vuelve al monolito. Después: hay que restaurar los endpoints en el monolito o redeploy de la versión anterior del monolito que aún los expone. | Mientras el código del monolito siga con los endpoints (sólo desactivados por flag), volverlos a habilitar. |
| **F8.3 — Cutover de un tenant a presupuesto-service en escritura** | Apagar la doble escritura del tenant tras ≥ 7 días sin discrepancias. | Antes: rollback C trivial (15.7). Después: rollback C exige reconstruir el monolito reproyectando desde eventos. Costo: horas. | Reproyección masiva desde eventos-service hacia el monolito; sólo si el monolito sigue desplegado y con código capaz de aplicar las proyecciones. |
| **F8.4 — Migración del esquema de nómina al nomina-service** | Truncar las tablas de nómina del monolito tras ≥ 30 días de cutover estable de todos los tenants. | Antes: rollback C posible. Después: el monolito ya no puede operar nómina. | Cutover inverso sólo posible si se restaura el esquema de nómina del monolito desde backup y se reproyecta desde eventos; costo: días. |
| **F8.5 — Apagado del monolito para el dominio financiero-laboral** | Desplegar versión del monolito sin los módulos `apps/nomina`, `apps/presupuestal`, `apps/contabilidad`, `apps/dian` (o quitar el deploy entero si no quedan otros módulos). | Antes: rollback C aún posible si el monolito sigue arriba aunque sin tráfico. Después: rollback C **inviable** sin restaurar todo el monolito desde backup. | Disaster recovery del monolito completo. F8 considera este escenario aceptable sólo si el monolito ha estado off-traffic ≥ 30 días sin incidentes. |

Regla derivada: ningún punto de no-retorno se cruza sin **decisión explícita y firmada en bitácora** por Eduardo, y sin haber transcurrido el período mínimo de estabilidad declarado. La tentación de "limpiar" el monolito antes de tiempo es la principal amenaza a la reversibilidad.

### 15.11. Tiempos objetivo: RTO y RPO

Los tiempos se declaran por tipo de rollback y por gravedad del trigger.

| Tipo | RTO objetivo | RPO objetivo | Escalado si excede |
|------|--------------|--------------|--------------------|
| A — Despliegue | 30 min | 0 (sin pérdida) | Incidente P1 si > 1 h. |
| B — Migración fallida (caso normal) | 15 min | 0 | Incidente P1 si > 30 min. |
| B — Restauración storage / secreto crítico | 1 h | 24 h | Incidente P0 si afecta DIAN. |
| C — Cutover de un tenant | 2 h | 0 (doble escritura activa) | Incidente P1 siempre. |
| C — Cutover masivo (varios tenants) | 4 h | 0 | Incidente P0; Eduardo dirige. |
| D — Compensación con script | 1 h | 0 | Incidente P1. |
| D — Reproyección desde eventos | 4 h | 0 (si eventos íntegros) | Incidente P1. |
| D — Restauración desde backup | 8 h | 24 h | Incidente P0. |

Las pérdidas de RPO > 0 (estrategia de backup) implican comunicación explícita a usuarios sobre las operaciones que deberán re-capturar.

### 15.12. Checklist post-rollback

Toda ejecución de rollback se cierra sólo cuando este checklist está verde. Es obligatorio independientemente del tipo de rollback.

| # | Comprobación | Quién valida |
|---|--------------|--------------|
| 1 | La señal que disparó el rollback se ha apagado (métrica, alerta o evento) durante al menos 30 min. | Observador |
| 2 | Healthchecks de todos los servicios afectados verdes. | Operador |
| 3 | Outbox de cada productor: `outbox_oldest_seconds` dentro del SLA (< 60 s). | Observador |
| 4 | DLQ en niveles normales (< 0.1 % del tráfico de la queue). | Observador |
| 5 | Para rollback C: saldos y estados de los tenants afectados consistentes con el monolito (0 centavo de diferencia). | Custodio |
| 6 | Para rollback D: conteos esperados de filas en las tablas afectadas; integridad referencial restaurada. | Custodio |
| 7 | Smoke tests post-rollback de los servicios afectados (los del checklist §14.6) pasan en sandbox y en tenant real. | Operador |
| 8 | DIAN: no hay envíos pendientes huérfanos ni envíos duplicados. Idempotencia confirmada. | Custodio |
| 9 | Bitácora del incidente completa: timestamps, decisores, pasos, validaciones, link al postmortem programado. | Revisor |
| 10 | Comunicación a stakeholders enviada (interna y, si aplica, a usuarios afectados). | Eduardo |
| 11 | Backups recientes verificados como válidos (último restore-drill). | Custodio |
| 12 | Tickets de seguimiento creados: causa raíz, fix definitivo, mejora del proceso si el rollback reveló una brecha. | Revisor |

Sin los 12 items verdes, el rollback se considera **en curso**, no cerrado. Eduardo puede aprobar excepciones documentadas (por ejemplo, postergar #12 a la mañana siguiente), pero la excepción queda en bitácora.

### 15.13. Decisiones explícitas y abiertas

**Decisiones cerradas en esta sección:**

1. Cuatro tipos de rollback declarados (A despliegue, B infra/migración, C cutover, D datos), con triggers y procedimientos distintos.
2. Prohibición de `migrate --backward` en producción; toda corrección de esquema es una nueva migración forward.
3. Imágenes Docker con tag inmutable `sha-<gitsha7>` además del semver, garantiza rollback A trivial.
4. Doble escritura del cutover se conserva hasta ≥ 7 días sin discrepancias antes de apagar; mientras esté activa, rollback C es trivial.
5. Doble escritura inversa (monolito ← servicio) se activa automáticamente tras rollback C exitoso para no perder la opción de re-cutover.
6. Punto de no-retorno explícito por fase F8.0 → F8.5, con período mínimo de estabilidad antes de cruzarse y firma de Eduardo.
7. Reconciliación inversa con tolerancia 0 en saldos y estados; tolerancia 0 en hashes de adjuntos DIAN.
8. Estrategia D escoge entre backup / reproyección / compensación, con aprobación de Eduardo obligatoria.
9. Dry-run en staging exigido antes de toda corrección tipo D.
10. RTO y RPO declarados por tipo y por gravedad; excesos disparan reclasificación a P1 o P0.
11. Checklist post-rollback de 12 items obligatorio para cerrar el rollback.
12. Bitácora del incidente y postmortem son artefactos exigidos, no opcionales.

**Decisiones diferidas a fases siguientes:**

- Catálogo concreto de scripts de compensación tipo D — se construirá caso a caso a medida que aparezcan; cada script queda versionado en `infra/scripts/compensation/<incidente>.py`.
- Política de retención de backups más allá de 24 h (¿7 días? ¿30 días?) — se afina al levantar F8.0.
- Automatización del rollback C vía feature flag — el flag existe (§8); su UI/CLI de operación se diseña en la fase F8.3 cuando se haga el primer cutover real.
- Restore-drills calendarizados (frecuencia y alcance) — se declaran como ritual operativo en F8.0; no en este documento maestro.

---

> **Fin de la sección 15.** Los anexos A–D se redactan a continuación.

---

## Anexo A. Esquemas JSON de eventos v1

Este anexo materializa los contratos descritos en §3 como **JSON Schemas Draft 2020-12**. Sirve de referencia para los productores (al construir el evento) y para los consumidores (al validarlo). Los esquemas vivirán físicamente en `contracts/events/v1/<event_name>.json` dentro del repo de contratos, y se sirven en runtime vía `schema_uri` del envelope.

### A.0. Convenciones de los schemas

| Convención | Regla |
|------------|-------|
| Versión JSON Schema | `https://json-schema.org/draft/2020-12/schema` |
| Modo | `unevaluatedProperties: false` en `data` (estricto). El envelope tolera `additionalProperties: true` sólo para nuevos campos aditivos en el wrapper. |
| Tipos numéricos | Importes monetarios siempre como `string` con `pattern: "^-?[0-9]+\\.[0-9]{2}$"`. Cantidades enteras como `integer`. Nunca `number` para dinero. |
| Fechas y timestamps | `string`, `format: date-time` (RFC 3339) para timestamps; `format: date` (YYYY-MM-DD) para fechas. |
| UUIDs | `string`, `format: uuid` (lowercase, hyphenated). |
| Enumeraciones cerradas | `enum: [...]` con valores en MAYÚSCULAS_SNAKE_CASE. |
| Identificadores opacos | `string`, sin formato salvo longitud mínima/máxima. |
| Idiomas | Todos los nombres de propiedad en `snake_case` español del dominio (`periodo_id`, `valor_neto`, no `payrollPeriodId`). |
| Referencias internas | Vía `$ref` a `#/$defs/<def>` dentro del mismo archivo, o a `../common/<envelope|money|etc>.json` para el envelope común. |

### A.1. Envelope común — `contracts/events/v1/_envelope.json`

Estructura del wrapper único que envuelve todo evento del bus. Validado en el ingestor de cada consumidor antes de procesar `data`.

```jsonc
// contracts/events/v1/_envelope.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/_envelope.json",
  "title": "Domain Event Envelope v1",
  "type": "object",
  "required": [
    "event_id",
    "event_type",
    "event_version",
    "occurred_at",
    "tenant_id",
    "aggregate_type",
    "aggregate_id",
    "producer_service",
    "data"
  ],
  "properties": {
    "event_id": {
      "type": "string",
      "format": "uuid",
      "description": "UUID v4 inmutable del evento. Clave de idempotencia primaria."
    },
    "event_type": {
      "type": "string",
      "pattern": "^[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*\\.v[0-9]+$",
      "description": "Nombre canónico del evento, incluye versión mayor. Ej. nomina.aprobada.v1."
    },
    "event_version": {
      "type": "integer",
      "minimum": 1,
      "description": "Versión mayor del schema del payload data. Coincide con sufijo de event_type."
    },
    "schema_uri": {
      "type": "string",
      "format": "uri",
      "description": "URL absoluta del JSON Schema del evento concreto."
    },
    "occurred_at": {
      "type": "string",
      "format": "date-time",
      "description": "Timestamp UTC del hecho de dominio. Inmutable."
    },
    "recorded_at": {
      "type": "string",
      "format": "date-time",
      "description": "Timestamp UTC en que el outbox publicó al broker. Útil para latencia."
    },
    "tenant_id": {
      "type": "string",
      "format": "uuid",
      "description": "Tenant lógico del evento. Multi-tenant row-level."
    },
    "aggregate_type": {
      "type": "string",
      "description": "Tipo del agregado emisor. Ej. PeriodoNomina, NominaElectronica."
    },
    "aggregate_id": {
      "type": "string",
      "description": "ID del agregado. Determina la partición para consistent-hash."
    },
    "producer_service": {
      "type": "string",
      "enum": [
        "nomina-service",
        "presupuesto-service",
        "contabilidad-service",
        "dian-service",
        "eventos-service",
        "monolito"
      ],
      "description": "Nombre canónico del servicio que publicó el evento."
    },
    "correlation_id": {
      "type": "string",
      "format": "uuid",
      "description": "Identificador de la transacción de negocio que enlaza eventos derivados."
    },
    "causation_id": {
      "type": "string",
      "format": "uuid",
      "description": "event_id del evento causal directo. Construye la cadena de causalidad."
    },
    "trace_id": {
      "type": "string",
      "pattern": "^[0-9a-f]{32}$",
      "description": "W3C TraceContext (§11): 32 hex chars."
    },
    "data": {
      "type": "object",
      "description": "Payload del evento. Forma y restricciones definidas por el schema específico."
    }
  },
  "additionalProperties": true
}
```

> **Regla operativa:** todo consumidor valida el envelope **antes** de despachar al handler concreto. Si el envelope falla, el mensaje va a la DLQ con motivo `envelope_invalid`. Nunca se intenta interpretar `data` cuando el envelope es inválido.

### A.2. Tipos comunes — `contracts/events/v1/_common.json`

Definiciones reutilizables vía `$ref`:

```jsonc
// contracts/events/v1/_common.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/_common.json",
  "$defs": {
    "money": {
      "type": "string",
      "pattern": "^-?[0-9]+\\.[0-9]{2}$",
      "description": "Decimal-as-string con 2 decimales. Nunca number para dinero."
    },
    "moneda_iso": {
      "type": "string",
      "pattern": "^[A-Z]{3}$",
      "default": "COP",
      "description": "Código ISO-4217. Para Gesprecon siempre COP en F8."
    },
    "periodo_corto": {
      "type": "string",
      "pattern": "^[0-9]{4}-(0[1-9]|1[0-2])$",
      "description": "Periodo YYYY-MM."
    },
    "tipo_periodo_nomina": {
      "type": "string",
      "enum": [
        "MENSUAL",
        "QUINCENAL",
        "PRIMA",
        "CESANTIAS",
        "LIQUIDACION",
        "VACACIONES"
      ]
    },
    "estado_periodo_nomina": {
      "type": "string",
      "enum": ["ABIERTO", "CALCULADO", "REVISADO", "APROBADO", "PAGADO", "ANULADO"]
    },
    "rubro_referencia": {
      "type": "object",
      "required": ["rubro_id", "valor"],
      "properties": {
        "rubro_id": { "type": "string", "format": "uuid" },
        "rubro_codigo": { "type": "string" },
        "valor": { "$ref": "#/$defs/money" }
      },
      "unevaluatedProperties": false
    },
    "empleado_resumen": {
      "type": "object",
      "required": ["empleado_id", "valor_neto"],
      "properties": {
        "empleado_id": { "type": "string", "format": "uuid" },
        "identificacion_tipo": {
          "type": "string",
          "enum": ["CC", "TI", "PAS", "CE", "DNI", "NIT", "OTRO"]
        },
        "identificacion_numero_masked": {
          "type": "string",
          "description": "Últimos 4 dígitos. PII enmascarada."
        },
        "valor_devengado": { "$ref": "#/$defs/money" },
        "valor_deducido": { "$ref": "#/$defs/money" },
        "valor_neto": { "$ref": "#/$defs/money" }
      },
      "unevaluatedProperties": false
    },
    "documento_presupuestal_ref": {
      "type": "object",
      "required": ["tipo", "id", "numero"],
      "properties": {
        "tipo": {
          "type": "string",
          "enum": ["CDP", "RP", "OP", "PP", "MODIFICACION"]
        },
        "id": { "type": "string", "format": "uuid" },
        "numero": { "type": "string" },
        "valor": { "$ref": "#/$defs/money" }
      },
      "unevaluatedProperties": false
    }
  }
}
```

### A.3. Esquemas de los 10 eventos del alcance F8

Cada esquema describe sólo el contenido de `data`. El wrapper es siempre el de A.1. Las restricciones detalladas de payload viven en §3.5; este anexo formaliza el contrato como JSON Schema.

#### A.3.1. `nomina.calculada.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.calculada/v1.json",
  "title": "nomina.calculada.v1",
  "type": "object",
  "required": [
    "periodo_id",
    "periodo",
    "tipo_periodo",
    "fecha_inicio",
    "fecha_fin",
    "totales",
    "conteos"
  ],
  "properties": {
    "periodo_id": { "type": "string", "format": "uuid" },
    "periodo": { "$ref": "_common.json#/$defs/periodo_corto" },
    "tipo_periodo": { "$ref": "_common.json#/$defs/tipo_periodo_nomina" },
    "fecha_inicio": { "type": "string", "format": "date" },
    "fecha_fin": { "type": "string", "format": "date" },
    "estado_resultante": {
      "type": "string",
      "const": "CALCULADO"
    },
    "totales": {
      "type": "object",
      "required": ["devengado", "deducido", "neto"],
      "properties": {
        "devengado": { "$ref": "_common.json#/$defs/money" },
        "deducido": { "$ref": "_common.json#/$defs/money" },
        "neto": { "$ref": "_common.json#/$defs/money" }
      },
      "unevaluatedProperties": false
    },
    "conteos": {
      "type": "object",
      "required": ["empleados_incluidos"],
      "properties": {
        "empleados_incluidos": { "type": "integer", "minimum": 0 },
        "empleados_excluidos": { "type": "integer", "minimum": 0 }
      },
      "unevaluatedProperties": false
    }
  },
  "unevaluatedProperties": false
}
```

**Ejemplo de envelope completo (referencia única para todos los eventos):**

```jsonc
{
  "event_id": "8f3c7a1b-0d52-4f71-9b40-bb15f3a2d1e6",
  "event_type": "nomina.calculada.v1",
  "event_version": 1,
  "schema_uri": "https://schemas.gesprecon.local/events/nomina.calculada/v1.json",
  "occurred_at": "2026-05-31T22:14:08Z",
  "recorded_at": "2026-05-31T22:14:09Z",
  "tenant_id": "7b1c0d10-3e60-4d11-a401-3b6f0e1f2a90",
  "aggregate_type": "PeriodoNomina",
  "aggregate_id": "f17a2d8c-0c4a-4a3e-8e51-0d8d3f1e2c10",
  "producer_service": "nomina-service",
  "correlation_id": "1a4b0a1c-3e60-4d11-a401-3b6f0e1f2aaa",
  "causation_id": null,
  "trace_id": "0af7651916cd43dd8448eb211c80319c",
  "data": {
    "periodo_id": "f17a2d8c-0c4a-4a3e-8e51-0d8d3f1e2c10",
    "periodo": "2026-05",
    "tipo_periodo": "MENSUAL",
    "fecha_inicio": "2026-05-01",
    "fecha_fin": "2026-05-31",
    "estado_resultante": "CALCULADO",
    "totales": {
      "devengado": "180450000.00",
      "deducido": "32100500.00",
      "neto": "148349500.00"
    },
    "conteos": {
      "empleados_incluidos": 124,
      "empleados_excluidos": 3
    }
  }
}
```

#### A.3.2. `nomina.revisada.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.revisada/v1.json",
  "title": "nomina.revisada.v1",
  "type": "object",
  "required": ["periodo_id", "revisado_por_user_id", "estado_resultante"],
  "properties": {
    "periodo_id": { "type": "string", "format": "uuid" },
    "revisado_por_user_id": { "type": "string", "format": "uuid" },
    "observaciones": { "type": "string", "maxLength": 2000 },
    "estado_resultante": { "type": "string", "const": "REVISADO" }
  },
  "unevaluatedProperties": false
}
```

#### A.3.3. `nomina.aprobada.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.aprobada/v1.json",
  "title": "nomina.aprobada.v1",
  "type": "object",
  "required": [
    "periodo_id",
    "aprobado_por_user_id",
    "totales",
    "distribucion_por_rubro",
    "empleados",
    "referencia_calculo",
    "estado_resultante"
  ],
  "properties": {
    "periodo_id": { "type": "string", "format": "uuid" },
    "aprobado_por_user_id": { "type": "string", "format": "uuid" },
    "estado_resultante": { "type": "string", "const": "APROBADO" },
    "totales": {
      "type": "object",
      "required": ["devengado", "deducido", "neto"],
      "properties": {
        "devengado": { "$ref": "_common.json#/$defs/money" },
        "deducido": { "$ref": "_common.json#/$defs/money" },
        "neto": { "$ref": "_common.json#/$defs/money" }
      },
      "unevaluatedProperties": false
    },
    "distribucion_por_rubro": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "_common.json#/$defs/rubro_referencia" }
    },
    "empleados": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "_common.json#/$defs/empleado_resumen" }
    },
    "referencia_calculo": {
      "type": "object",
      "required": ["event_id_calculo", "occurred_at_calculo"],
      "properties": {
        "event_id_calculo": { "type": "string", "format": "uuid" },
        "occurred_at_calculo": { "type": "string", "format": "date-time" }
      },
      "unevaluatedProperties": false
    }
  },
  "unevaluatedProperties": false
}
```

> **Nota PII:** `empleados[*].identificacion_numero_masked` solo contiene los últimos 4 dígitos. El documento completo nunca viaja por el bus.

#### A.3.4. `nomina.pagada.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.pagada/v1.json",
  "title": "nomina.pagada.v1",
  "type": "object",
  "required": [
    "periodo_id",
    "fecha_pago",
    "totales",
    "rp_referencias",
    "distribucion_por_rubro",
    "estado_resultante"
  ],
  "properties": {
    "periodo_id": { "type": "string", "format": "uuid" },
    "fecha_pago": { "type": "string", "format": "date" },
    "estado_resultante": { "type": "string", "const": "PAGADO" },
    "totales": { "$ref": "nomina.aprobada/v1.json#/properties/totales" },
    "rp_referencias": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["rp_id", "rp_numero"],
        "properties": {
          "rp_id": { "type": "string", "format": "uuid" },
          "rp_numero": { "type": "string" },
          "valor": { "$ref": "_common.json#/$defs/money" }
        },
        "unevaluatedProperties": false
      }
    },
    "distribucion_por_rubro": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "_common.json#/$defs/rubro_referencia" }
    }
  },
  "unevaluatedProperties": false
}
```

#### A.3.5. `nomina.retroactivo_generado.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.retroactivo_generado/v1.json",
  "title": "nomina.retroactivo_generado.v1",
  "type": "object",
  "required": [
    "retroactivo_id",
    "periodo_origen_id",
    "periodos_afectados",
    "totales_ajuste",
    "motivo"
  ],
  "properties": {
    "retroactivo_id": { "type": "string", "format": "uuid" },
    "periodo_origen_id": { "type": "string", "format": "uuid" },
    "periodos_afectados": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "_common.json#/$defs/periodo_corto" }
    },
    "totales_ajuste": {
      "type": "object",
      "required": ["devengado", "deducido", "neto"],
      "properties": {
        "devengado": { "$ref": "_common.json#/$defs/money" },
        "deducido": { "$ref": "_common.json#/$defs/money" },
        "neto": { "$ref": "_common.json#/$defs/money" }
      },
      "unevaluatedProperties": false
    },
    "motivo": {
      "type": "string",
      "enum": ["AUMENTO_SALARIO", "RECLASIFICACION", "AJUSTE_LEGAL", "CORRECCION", "OTRO"]
    },
    "observaciones": { "type": "string", "maxLength": 2000 }
  },
  "unevaluatedProperties": false
}
```

#### A.3.6. `nomina.prestaciones_generadas.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.prestaciones_generadas/v1.json",
  "title": "nomina.prestaciones_generadas.v1",
  "type": "object",
  "required": [
    "lote_id",
    "tipo_prestacion",
    "periodo_provision",
    "totales",
    "rubros_provision"
  ],
  "properties": {
    "lote_id": { "type": "string", "format": "uuid" },
    "tipo_prestacion": {
      "type": "string",
      "enum": ["CESANTIAS", "INTERESES_CESANTIAS", "PRIMA_SERVICIOS", "VACACIONES", "PROVISION_MENSUAL"]
    },
    "periodo_provision": { "$ref": "_common.json#/$defs/periodo_corto" },
    "totales": { "$ref": "nomina.aprobada/v1.json#/properties/totales" },
    "rubros_provision": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "_common.json#/$defs/rubro_referencia" }
    }
  },
  "unevaluatedProperties": false
}
```

#### A.3.7. `nomina.documentos_presupuestales_generados.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.documentos_presupuestales_generados/v1.json",
  "title": "nomina.documentos_presupuestales_generados.v1",
  "type": "object",
  "required": [
    "periodo_id",
    "evento_origen",
    "documentos",
    "estado"
  ],
  "properties": {
    "periodo_id": { "type": "string", "format": "uuid" },
    "evento_origen": {
      "type": "object",
      "required": ["event_id", "event_type"],
      "properties": {
        "event_id": { "type": "string", "format": "uuid" },
        "event_type": { "type": "string" }
      },
      "unevaluatedProperties": false
    },
    "documentos": {
      "type": "array",
      "minItems": 1,
      "items": { "$ref": "_common.json#/$defs/documento_presupuestal_ref" }
    },
    "estado": {
      "type": "string",
      "enum": ["GENERADOS", "PARCIALES", "ERROR"]
    },
    "error_detalle": { "type": "string", "maxLength": 4000 }
  },
  "unevaluatedProperties": false
}
```

#### A.3.8. `nomina.comprobantes_contables_generados.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.comprobantes_contables_generados/v1.json",
  "title": "nomina.comprobantes_contables_generados.v1",
  "type": "object",
  "required": [
    "periodo_id",
    "evento_origen",
    "comprobantes",
    "estado"
  ],
  "properties": {
    "periodo_id": { "type": "string", "format": "uuid" },
    "evento_origen": {
      "type": "object",
      "required": ["event_id", "event_type"],
      "properties": {
        "event_id": { "type": "string", "format": "uuid" },
        "event_type": { "type": "string" }
      },
      "unevaluatedProperties": false
    },
    "comprobantes": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["tipo", "id", "numero", "fecha"],
        "properties": {
          "tipo": {
            "type": "string",
            "enum": ["EGRESO_NOMINA", "PROVISION", "AJUSTE", "PILA"]
          },
          "id": { "type": "string", "format": "uuid" },
          "numero": { "type": "string" },
          "fecha": { "type": "string", "format": "date" },
          "valor_total": { "$ref": "_common.json#/$defs/money" }
        },
        "unevaluatedProperties": false
      }
    },
    "estado": {
      "type": "string",
      "enum": ["GENERADOS", "PARCIALES", "ERROR"]
    },
    "error_detalle": { "type": "string", "maxLength": 4000 }
  },
  "unevaluatedProperties": false
}
```

#### A.3.9. `nomina.electronica_generada.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.electronica_generada/v1.json",
  "title": "nomina.electronica_generada.v1",
  "type": "object",
  "required": [
    "nomina_electronica_id",
    "periodo_id",
    "ambiente",
    "xml_hash_sha256",
    "estado_resultante"
  ],
  "properties": {
    "nomina_electronica_id": { "type": "string", "format": "uuid" },
    "periodo_id": { "type": "string", "format": "uuid" },
    "ambiente": { "type": "string", "enum": ["PRUEBAS", "PRODUCCION"] },
    "xml_hash_sha256": { "type": "string", "pattern": "^[a-f0-9]{64}$" },
    "tamano_bytes": { "type": "integer", "minimum": 0 },
    "estado_resultante": { "type": "string", "const": "GENERADA" }
  },
  "unevaluatedProperties": false
}
```

#### A.3.10. `nomina.electronica_enviada.v1`

```jsonc
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://schemas.gesprecon.local/events/nomina.electronica_enviada/v1.json",
  "title": "nomina.electronica_enviada.v1",
  "type": "object",
  "required": [
    "nomina_electronica_id",
    "ambiente",
    "resultado",
    "fecha_envio"
  ],
  "properties": {
    "nomina_electronica_id": { "type": "string", "format": "uuid" },
    "ambiente": { "type": "string", "enum": ["PRUEBAS", "PRODUCCION"] },
    "fecha_envio": { "type": "string", "format": "date-time" },
    "resultado": {
      "type": "string",
      "enum": ["ACEPTADA", "ACEPTADA_CON_OBSERVACIONES", "RECHAZADA", "ERROR_TRANSPORTE"]
    },
    "cufe": {
      "type": "string",
      "description": "Código único asignado por DIAN cuando el resultado es ACEPTADA*."
    },
    "rechazos": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["codigo", "mensaje"],
        "properties": {
          "codigo": { "type": "string" },
          "mensaje": { "type": "string", "maxLength": 4000 }
        },
        "unevaluatedProperties": false
      }
    },
    "intentos": { "type": "integer", "minimum": 1 }
  },
  "allOf": [
    {
      "if": { "properties": { "resultado": { "const": "ACEPTADA" } } },
      "then": { "required": ["cufe"] }
    }
  ],
  "unevaluatedProperties": false
}
```

### A.4. Versionado y compatibilidad

| Cambio | ¿Mismo `v1` o nuevo `v2`? | Razón |
|--------|---------------------------|-------|
| Añadir propiedad opcional en `data`. | `v1` (parche o minor en `event_version` no se incrementa). | Aditivo; consumidores antiguos la ignoran. |
| Añadir nuevo valor a un `enum`. | **`v2`**. | Breaking para consumidores que validen estrictamente. |
| Renombrar una propiedad. | **`v2`**. | Breaking. |
| Eliminar una propiedad obligatoria. | **`v2`**. | Breaking. |
| Cambiar el tipo de una propiedad. | **`v2`**. | Breaking. |
| Endurecer un pattern (más restrictivo). | **`v2`**. | Breaking para eventos límite válidos. |
| Aflojar un pattern. | `v1` con notas en el changelog. | Aditivo. |

Política operativa: cuando aparece un `vN+1`, el productor publica **ambos** durante el periodo declarado en §3.7. El esquema retirado se mueve a `contracts/events/deprecated/` y se conserva como referencia histórica indefinidamente.

### A.5. Validación en runtime

| Actor | Cómo valida | Acción ante fallo |
|-------|------------|-------------------|
| Productor (al construir) | Pydantic v2 model con `model_validate_json` antes de escribir en `domain_events`. | `RuntimeError`; el evento nunca llega al outbox; alarma `event_construction_invalid`. |
| Outbox dispatcher | Valida envelope antes de publicar. | Marca el row `failed`; reintenta; tras 5 fallos, DLQ-internal. |
| Consumidor | Pydantic v2 + JSON Schema canónico (cargado del repo de contratos). | DLQ con `validation_failed_<schema_id>`. |
| eventos-service (audit) | Valida envelope, ignora `data` (lo persiste tal cual). | DLQ con `envelope_invalid`. |

---

## Anexo B. OpenAPI por servicio

Este anexo declara **la estructura** del contrato OpenAPI 3.1 que cada servicio publicará bajo `/openapi.json` (servido por `drf-spectacular` en backend Django o equivalente). No se enumeran todos los paths — la fuente de la verdad es el código generador. Aquí se fijan las convenciones que todo servicio cumple para que los contratos sean homogéneos y auto-descubribles.

### B.1. Layout físico

Cada repo de servicio aloja:

```
<service-repo>/
├── openapi/
│   ├── openapi.yaml             # generado por CI a partir del código
│   └── changelog.md             # diffs por versión
├── apps/<modulo>/presentation/api/
└── ...
```

CI publica `openapi.yaml` como artefacto firmado tras cada merge a `main` y lo sube al **contract registry** (§10.3.2) bajo `contracts/openapi/<service>/<version>.yaml`.

### B.2. Cabecera estándar de `openapi.yaml`

```yaml
openapi: 3.1.0
info:
  title: <service-name> API
  version: 1.0.0          # SemVer del contrato, independiente del SemVer del servicio
  description: |
    Contrato REST del <service-name> de Gesprecon. Sólo expone queries de lectura
    y endpoints administrativos. Las escrituras de dominio ocurren vía comandos
    autenticados con service tokens (§4.2.2) o vía consumo de eventos (§3).
  contact:
    name: Equipo Gesprecon
    email: ops@gesprecon.local
servers:
  - url: https://{tenant_id}.gesprecon.local/api/v1
    variables:
      tenant_id:
        default: example
        description: Tenant lógico
security:
  - cookieAuth: []     # JWT humano por cookie HttpOnly
  - serviceToken: []   # OAuth2 client credentials para llamadas entre servicios
tags:
  - name: <recurso-principal>
  - name: admin
  - name: health
```

### B.3. Paths principales por servicio

Convenciones obligatorias:

- **Plural y kebab-case** en colecciones: `/v1/periodos-nomina`, `/v1/registros-presupuestales`.
- **Singular para acción**: `POST /v1/periodos-nomina/{id}/aprobar` (verbo de dominio).
- **Sin verbos en GET**: las queries usan recursos + filtros.
- **Versión en path**: `/v1/...`. Cambios breaking suben a `/v2/...`.
- **Health y meta**: `/healthz`, `/readyz`, `/openapi.json`, `/metrics` (este último sólo para Prometheus, no público).

#### B.3.1. nomina-service

| Método | Path | Propósito |
|--------|------|-----------|
| GET | `/v1/periodos-nomina` | Listado paginado, filtros: estado, periodo, tipo. |
| GET | `/v1/periodos-nomina/{id}` | Detalle. |
| POST | `/v1/periodos-nomina` | Crear periodo (estado `ABIERTO`). |
| POST | `/v1/periodos-nomina/{id}/calcular` | Acción de dominio. |
| POST | `/v1/periodos-nomina/{id}/revisar` | Acción. |
| POST | `/v1/periodos-nomina/{id}/aprobar` | Acción. |
| POST | `/v1/periodos-nomina/{id}/pagar` | Acción. |
| GET | `/v1/empleados` | Listado de empleados activos del tenant. |
| GET | `/v1/conceptos` | Catálogo de conceptos. |
| GET | `/v1/retroactivos` | Listado de retroactivos. |
| POST | `/v1/retroactivos` | Crear y generar retroactivo. |
| GET | `/v1/prestaciones` | Provisiones generadas. |

#### B.3.2. presupuesto-service

| Método | Path | Propósito |
|--------|------|-----------|
| GET | `/v1/rubros` | Plan de rubros del tenant. |
| GET | `/v1/rubros/{id}/saldo` | Saldo disponible (read-through cache §10.4). |
| GET | `/v1/cdps`, `/v1/rps`, `/v1/ops`, `/v1/pps` | Listados. |
| POST | `/v1/cdps`, `/v1/rps`, `/v1/ops`, `/v1/pps` | Comandos de creación (humanos vía cookie). |
| POST | `/v1/{tipo}/{id}/anular` | Anulación. |
| GET | `/v1/vigencias` | Vigencias fiscales del tenant. |
| GET | `/v1/modificaciones` | Modificaciones presupuestales. |

#### B.3.3. contabilidad-service

| Método | Path | Propósito |
|--------|------|-----------|
| GET | `/v1/comprobantes` | Listado. |
| GET | `/v1/comprobantes/{id}` | Detalle (cabecera + detalle). |
| POST | `/v1/comprobantes` | Crear manualmente (administrativo). |
| GET | `/v1/plan-cuentas` | Plan único de cuentas vigente. |
| GET | `/v1/libros/mayor` | Libro mayor por cuenta y periodo. |
| GET | `/v1/cierres` | Cierres mensuales y anuales. |

#### B.3.4. dian-service

| Método | Path | Propósito |
|--------|------|-----------|
| GET | `/v1/nominas-electronicas` | Listado por periodo, estado. |
| GET | `/v1/nominas-electronicas/{id}` | Detalle (incluye `xml_hash_sha256`, no el XML). |
| GET | `/v1/nominas-electronicas/{id}/xml` | Descarga del XML firmado (auditoría). |
| POST | `/v1/nominas-electronicas/{id}/reintentar-envio` | Acción administrativa. |
| GET | `/v1/configuracion-dian` | Configuración por tenant (sin secretos). |

#### B.3.5. eventos-service

| Método | Path | Propósito |
|--------|------|-----------|
| GET | `/v1/audit-events` | Audit log de eventos persistidos (filtros: tenant, tipo, rango). |
| GET | `/v1/audit-events/{event_id}` | Detalle de un evento. |
| GET | `/v1/dlq` | Listado de mensajes en DLQ. |
| POST | `/v1/dlq/{id}/replay` | Reenvío manual con autorización. |
| GET | `/v1/health/outbox` | Estado de outboxes de productores (vía métricas remotas). |

### B.4. Componentes comunes (`components.schemas`)

| Schema | Significado |
|--------|-------------|
| `Money` | String con patrón `^-?[0-9]+\.[0-9]{2}$`. |
| `PaginatedResponse<T>` | `{ count, next, previous, results: T[] }` (mismo wrapper que la app actual). |
| `ProblemDetails` | RFC 7807: `{ type, title, status, detail, instance, errors? }`. |
| `Identificable` | Mixin con `{ id, created_at, updated_at, empresa_id }`. |
| `EstadoDocumento` | Enum reusable según el módulo. |
| `Pagination` | Query params: `page`, `page_size`. |
| `Ordering` | Query param: `ordering=campo,-campo`. |
| `TenantHeader` | Encabezado `X-Tenant-ID` (cuando aplica). |
| `VigenciaHeader` | Encabezado `X-Vigencia-Id` (servicios financieros). |
| `Idempotency` | Encabezado `Idempotency-Key` para POSTs de comando. |
| `RateLimitHeaders` | `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`. |

### B.5. Esquemas de seguridad

```yaml
components:
  securitySchemes:
    cookieAuth:
      type: apiKey
      in: cookie
      name: access_token
      description: |
        JWT humano firmado por iam-service (RS256). Cookie HttpOnly,
        SameSite=Strict, Secure, dominio del tenant.
    serviceToken:
      type: oauth2
      description: |
        Client credentials OAuth 2.0 RS256 con TTL ≤ 15 min y rotación
        automática (§12). Header Authorization: Bearer <token>.
      flows:
        clientCredentials:
          tokenUrl: https://iam.gesprecon.local/oauth/token
          scopes:
            nomina:read: Lectura de nómina
            presupuesto:write: Escritura presupuestal
            contabilidad:read: Lectura de comprobantes
            dian:read: Lectura de envíos DIAN
```

### B.6. Convenciones de errores

| Campo | Tipo | Significado |
|-------|------|-------------|
| `type` | URI | URL estable de la categoría del error (`https://gesprecon.local/problems/validation`). |
| `title` | string | Resumen estable y legible (no varía por instancia). |
| `status` | integer | HTTP status. |
| `detail` | string | Mensaje específico de esta instancia. |
| `instance` | URI | Path del request que originó el error. |
| `correlation_id` | string | UUID propagado en logs y bus. |
| `errors[]` | array | Errores por campo: `{ field, code, message }`. |

Códigos de error de dominio canónicos:

| HTTP | type slug | Significado |
|------|-----------|-------------|
| 400 | `validation` | Payload mal formado o reglas de dominio violadas. |
| 401 | `unauthenticated` | Token ausente, expirado o inválido. |
| 403 | `forbidden` | Sin permiso para el recurso. |
| 404 | `not-found` | Recurso no existe **o** existe en otro tenant (anti-IDOR §12). |
| 409 | `conflict` | Estado actual no permite la transición pedida. |
| 422 | `business-rule` | Regla de negocio: vigencia cerrada, saldo insuficiente, fecha no hábil. |
| 423 | `locked` | Cutover en curso para el tenant. |
| 429 | `rate-limited` | Throttling. |
| 503 | `service-degraded` | Dependencia caída (DIAN, broker). |

### B.7. Validación contractual en CI

| Validación | Herramienta | Falla CI si |
|------------|-------------|-------------|
| Sintaxis OpenAPI 3.1 | `redocly lint` | Cualquier warning con severidad `error`. |
| Diff entre versiones | `oasdiff` | Detecta breaking sin bump de `info.version`. |
| Coherencia frontend | `openapi-typescript` | El cliente TS generado falla `tsc`. |
| Contract tests | Schemathesis o Dredd | Endpoint vivo difiere del schema declarado. |

---

## Anexo C. Diagramas C4 ASCII

Notación C4 simplificada (Brown, 2018). Cuatro niveles: **C1 Contexto**, **C2 Contenedores**, **C3 Componentes**, **C4 Flujos**. ASCII para que vivan junto al código y se mantengan con un editor de texto.

### C.1. Diagrama C1 — Contexto del sistema

```
                  ┌────────────────────────────────────────────────────────┐
                  │                                                        │
                  │                    USUARIOS HUMANOS                    │
                  │                                                        │
                  │  ┌────────────────┐ ┌────────────────┐ ┌────────────┐  │
                  │  │ Tesorero       │ │ Contador       │ │ Talento    │  │
                  │  │ (presupuesto)  │ │ (NICSP/CGN)    │ │ Humano     │  │
                  │  └────────┬───────┘ └────────┬───────┘ └─────┬──────┘  │
                  └───────────┼──────────────────┼───────────────┼──────────┘
                              │  HTTPS  (cookie HttpOnly JWT)    │
                              ▼                  ▼               ▼
              ┌────────────────────────────────────────────────────────────┐
              │                                                            │
              │                     GESPRECON F8 (sistema)                 │
              │                                                            │
              │  Plataforma multi-tenant para gestión presupuestal,        │
              │  contable y nómina electrónica de entidades públicas       │
              │  colombianas. Multi-microservicio con event-driven core.   │
              │                                                            │
              └─────┬─────────────────┬─────────────────┬───────────┬──────┘
                    │                 │                 │           │
        HTTPS/SOAP  │   SMTP/REST     │   OAuth2 JWKS   │  API REST │
                    ▼                 ▼                 ▼           ▼
              ┌──────────┐      ┌──────────┐      ┌──────────┐ ┌──────────┐
              │   DIAN   │      │ Bancos   │      │  IAM     │ │ Sistemas │
              │ (SOAP    │      │ (archivo │      │  externo │ │ externos │
              │ nómina   │      │ disper.) │      │ opcional │ │  del     │
              │ electr.) │      │          │      │          │ │ tenant   │
              └──────────┘      └──────────┘      └──────────┘ └──────────┘

  Leyenda: ▶ = HTTPS REST  ▷ = SOAP/XML firmado  ░ = batch (archivos)
```

### C.2. Diagrama C2 — Contenedores

```
┌─────────────────────────────────────── GESPRECON F8 — boundary lógico ────────────────────────────────────────┐
│                                                                                                                │
│   ┌─────────────────────────────┐                                                                              │
│   │ Frontend SPA (React 19)     │                                                                              │
│   │ - Vite                      │                                                                              │
│   │ - shadcn/ui + Tailwind      │                                                                              │
│   │ - TanStack Query            │                                                                              │
│   └────────────┬────────────────┘                                                                              │
│                │ HTTPS (cookie HttpOnly)                                                                       │
│                ▼                                                                                               │
│   ┌─────────────────────────────────────────── Traefik (edge router) ────────────────────────────────────┐    │
│   │  TLS 1.3 / HSTS / mTLS interna / rate limit por tenant                                               │    │
│   └─────┬───────────┬─────────────┬───────────────┬───────────────┬───────────────┬────────────┬─────────┘    │
│         │           │             │               │               │               │            │              │
│         ▼           ▼             ▼               ▼               ▼               ▼            ▼              │
│   ┌──────────┐ ┌──────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────┐ ┌──────────┐ ┌────────────┐        │
│   │ Monolito │ │  nomina  │ │ presupuesto  │ │ contabilidad │ │  dian    │ │  eventos │ │   iam      │        │
│   │ Django   │ │ -service │ │ -service     │ │ -service     │ │ -service │ │ -service │ │ (opcional) │        │
│   │ (residual│ │ Django   │ │ Django       │ │ Django       │ │ Django   │ │ FastAPI  │ │            │        │
│   │  durante │ │ DDD      │ │ DDD          │ │ DDD          │ │ DDD      │ │ + Pydantic│ │           │        │
│   │  F8.x)   │ │          │ │              │ │              │ │ (lxml,   │ │ + workers│ │            │        │
│   │          │ │          │ │              │ │              │ │ signxml) │ │          │ │            │        │
│   └────┬─────┘ └────┬─────┘ └──────┬───────┘ └──────┬───────┘ └────┬─────┘ └────┬─────┘ └────────────┘        │
│        │            │              │                 │              │            │                            │
│        ▼            ▼              ▼                 ▼              ▼            ▼                            │
│   ┌──────────┐ ┌──────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────┐ ┌──────────┐                       │
│   │  PG      │ │  PG      │ │  PG          │ │  PG          │ │  PG      │ │  PG      │                       │
│   │ monolito │ │ nomina   │ │ presupuesto  │ │ contabilidad │ │ dian     │ │ eventos  │                       │
│   └──────────┘ └────┬─────┘ └──────┬───────┘ └──────┬───────┘ └────┬─────┘ └──────────┘                       │
│                    │              │                 │              │                                          │
│                    │     domain_events (tabla local outbox por servicio)                                      │
│                    ▼              ▼                 ▼              ▼                                          │
│   ┌──────────────────────────────────────── RabbitMQ ────────────────────────────────────────────┐            │
│   │  Exchanges: nomina.events (topic) · consistent-hash por aggregate_id                          │            │
│   │  Queues por consumidor + DLQ                                                                  │            │
│   └────────────────────────────────────────────┬──────────────────────────────────────────────────┘            │
│                                                │                                                              │
│                                                ▼                                                              │
│   ┌──────────────────────────────────────── Observabilidad ───────────────────────────────────┐               │
│   │ Grafana / Loki / Tempo / Prometheus · OpenTelemetry collector                              │               │
│   └────────────────────────────────────────────────────────────────────────────────────────────┘               │
│                                                                                                                │
│   ┌────────────────────────────────────── Secretos & registro ──────────────────────────────────┐              │
│   │ SOPS + age (repo infra)            ·   Container registry privado (sha-<gitsha7>)            │              │
│   └────────────────────────────────────────────────────────────────────────────────────────────┘               │
│                                                                                                                │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### C.3. Diagrama C3 — Componentes por servicio (vista DDD canónica)

Estructura repetida en cada servicio (`nomina-service`, `presupuesto-service`, `contabilidad-service`, `dian-service`). Cambian los nombres del agregado y los eventos, no la silueta.

```
┌────────────────────────────── <servicio>-service ───────────────────────────────┐
│                                                                                  │
│  ┌─────────── presentation/api ─────────────┐                                    │
│  │ ViewSets DRF · Serializers · Permisos    │                                    │
│  │ Endpoints REST (/v1/...)  + Healthcheck  │                                    │
│  └─────────────┬─────────────────────────────┘                                   │
│                │ inyecta                                                          │
│                ▼                                                                  │
│  ┌─────────── application/use_cases ────────┐    ┌──────────────────────────┐    │
│  │ CrearXUseCase  · CalcularYUseCase ·       │◀───│  application/event_      │    │
│  │ AprobarZUseCase · AnularUseCase           │    │  handlers/<consumer>.py  │    │
│  │ (DTO in/out · sin Django ORM directo)    │    │  (handler por event_type)│    │
│  └─────────────┬─────────────────────────────┘    └────────────┬─────────────┘    │
│                │ delega                                         │ consume          │
│                ▼                                                ▼                  │
│  ┌─────────── domain/services ──────────────┐    ┌──────────────────────────┐    │
│  │ Reglas de negocio puras (Decimal,        │    │  application/queries     │    │
│  │ política de redondeo, validadores de     │    │  (lectura, cacheables)   │    │
│  │ vigencia, fecha hábil, transiciones)     │    └────────────┬─────────────┘    │
│  └─────────────┬─────────────────────────────┘                 │                  │
│                │ usa                                            │                  │
│                ▼                                                ▼                  │
│  ┌─────────── domain/entities + value objects ───────────────────────────────┐   │
│  │ Entidades de dominio sin Django (Periodo, RP, Comprobante, NominaElec.)   │   │
│  └────────────────────────────────────┬───────────────────────────────────────┘   │
│                                       │                                            │
│                                       ▼                                            │
│  ┌─────────── infrastructure/repositories ───────────────────────────────────┐    │
│  │ Mapper modelo Django ↔ entidad. select_for_update en saldos.              │    │
│  │ Multi-tenant: filtros por tenant_id obligatorios.                         │    │
│  └────────────┬───────────────────────────────────────────────────┬─────────┘    │
│               │                                                      │             │
│               ▼                                                      ▼             │
│  ┌─────── infrastructure/models ──────┐         ┌──── infrastructure/outbox ───┐  │
│  │ Modelos Django ORM                  │         │ Tabla domain_events local    │  │
│  │ (sólo persistencia)                 │         │ + dispatcher in-process      │  │
│  └────────────────────────────────────┘         │ (lock advisory)              │  │
│                                                  └────────────┬─────────────────┘  │
│                                                               │ publish            │
│                                                               ▼                    │
│                                                       ┌──────────────────┐         │
│                                                       │ RabbitMQ         │         │
│                                                       └──────────────────┘         │
│                                                                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
```

Especialización por servicio (sólo las **piezas adicionales** que no son genéricas):

```
nomina-service · piezas extra:
  domain/services/
    ├── calculo_nomina.py
    ├── retroactivo.py
    └── prestaciones.py
  infrastructure/integrations/
    └── dispersion_bancaria.py

dian-service · piezas extra:
  infrastructure/dian/
    ├── soap_client.py        (zeep, lxml)
    ├── xml_builder.py        (etree.Element, escape automático)
    ├── signer.py             (signxml RSA-SHA256)
    └── secure_parser.py      (XMLParser endurecido contra XXE)

eventos-service · piezas extra:
  infrastructure/consumers/
    ├── audit_consumer.py
    ├── dlq_handler.py
    └── replay_api.py
```

### C.4. Diagramas C4 — Flujos clave

Flujos representados como diagramas de secuencia ASCII compactos. Cada uno corresponde a una saga del dominio.

#### C.4.1. Cierre de nómina mensual feliz

```
Tesorero          nomina-svc        RabbitMQ        presup-svc       contab-svc       dian-svc
   │                  │                 │                │                │               │
   ├─POST /aprobar───▶│                 │                │                │               │
   │                  ├─tx local: estado=APROBADO        │                │               │
   │                  ├─INSERT domain_events: nomina.aprobada.v1          │               │
   │◀────201 Accepted │                 │                │                │               │
   │                  │                 │                │                │               │
   │                  ├─outbox-poll────▶│                │                │               │
   │                  │                 ├─routing────────▶                │               │
   │                  │                 ├─routing─────────────────────────▶               │
   │                  │                 ├─routing──────────────────────────────────────────▶
   │                  │                 │                │                │               │
   │                  │                 │                ├─tx: crear CDP+RP                │
   │                  │                 │                ├─INSERT nomina.documentos...v1   │
   │                  │                 │                ├─outbox─────────▶                │
   │                  │                 │                │                │               │
   │                  │                 │                │                ├─tx: comprob.   │
   │                  │                 │                │                ├─INSERT nomina.compr...v1
   │                  │                 │                │                ├─outbox──▶     │
   │                  │                 │                │                │               │
   │                  │                 │                │                │               ├─tx: gen XML, firmar
   │                  │                 │                │                │               ├─INSERT nomina.electronica_generada.v1
   │                  │                 │                │                │               ├─SOAP DIAN
   │                  │                 │                │                │               ├─INSERT nomina.electronica_enviada.v1
   │                  │                 │                │                │               │
   │                  ◀─consumer audit─────────────────────────────────────────────────────┤
   │                  │   (eventos-service persiste todo)                                  │
```

#### C.4.2. Reintento idempotente de DIAN tras timeout

```
nomina-svc        RabbitMQ         dian-svc          DIAN
   │                  │                │                │
   ├─publish aprobada▶│                │                │
   │                  ├──delivery 1────▶                │
   │                  │                ├─SOAP envío─────▶
   │                  │                │                ✗ timeout
   │                  │                ├─backoff exponencial
   │                  │                ├─SOAP envío─────▶
   │                  │                │                ✓ 200 OK + CUFE
   │                  │                ├─INSERT electronica_enviada.v1
   │                  │                ├─ack ───────────┤
   │                  ◀─ack delivery 1 │                │
   │                                   │                │
   (si segunda copia llega por at-least-once:           )
   │                  ├──delivery 2────▶                │
   │                  │                ├─SELECT processed_events
   │                  │                ├─ya procesado: ack inmediato
   │                  ◀─ack delivery 2 │                │
```

#### C.4.3. Rollback de cutover por reconciliación inversa (C.7)

```
Eduardo           feature-flag      monolito       nomina-svc      reconc-job
   │                  │                │                │              │
   ├─decisión rollback                 │                │              │
   ├─toggle target=monolito (tenant X)                  │              │
   │                  │                │                │              │
   │  (siguiente request del tenant X aterriza en monolito)            │
   │                  │                │                │              │
   ├──────────────────────────────run reconcile─────────────────────────▶
   │                                                                   │
   │                                                                   ├─lee monolito (estado canónico)
   │                                                                   ├─lee nomina-svc (estado servicio)
   │                                                                   ├─diff → diferencias por agregado
   │◀──────────────────────────────reporte diffs──────────────────────┤
   │                                                                   │
   ├─decisiones por diff: aplicar/anular/ignorar                       │
   ├──────────────────────────────run compensación──────────────────────▶
   │                                                                   │
   │                                                                   ├─tx por agregado, escribe monolito
   ├──ack rollback completo y bitácora cerrada                         │
```

#### C.4.4. Outbox por servicio (interno)

```
   Service request handler            domain_events (tabla)            Dispatcher (in-process)
            │                                  │                                │
            ├─BEGIN tx                         │                                │
            ├─UPDATE entidad de dominio        │                                │
            ├─INSERT INTO domain_events ───────▶                                │
            ├─COMMIT                           │                                │
            │                                  │                                │
            │                                  │   poll cada 1 s (advisory lock)│
            │                                  ◀────────────────────────────────┤
            │                                  ├─SELECT FOR UPDATE SKIP LOCKED  │
            │                                  ├─publish a RabbitMQ ────────────▶ RabbitMQ
            │                                  ◀─ack publisher confirm─────────┤
            │                                  ├─UPDATE status=published       │
```

---

## Anexo D. Glosario

Términos del dominio (D), arquitectura (A), eventos (E), migración (M) y operación (O). Orden alfabético. Cada entrada indica categoría.

| Término | Cat | Definición |
|---------|-----|------------|
| **Aggregate** | A | Conjunto de entidades de dominio que comparten una transacción de consistencia. En F8 cada evento referencia su agregado vía `aggregate_type` y `aggregate_id`. |
| **At-least-once** | E | Garantía del broker: cada evento se entrega ≥ 1 vez. Exige idempotencia en consumidores. |
| **Audit log** | O | Tabla de `eventos-service` que persiste todos los eventos del bus para auditoría y replay. |
| **Bitácora** | O | Registro cronológico de un despliegue, cutover, incidente o rollback. Artefacto obligatorio. |
| **Bounded context** | A | Frontera lógica donde un modelo de dominio tiene sentido único. En F8 cada microservicio = un bounded context. |
| **Broker** | A | RabbitMQ. Sistema de mensajería que enruta eventos del productor a uno o varios consumidores. |
| **CDP** | D | Certificado de Disponibilidad Presupuestal (Decreto 111/1996 Art. 71). |
| **Centavo exacto** | D | Tolerancia 0 en la reconciliación de saldos y totales. Usar `Decimal.quantize(Decimal('0.01'), ROUND_HALF_UP)`. |
| **Circuit breaker** | O | Patrón que abre el flujo a un upstream cuando supera un ratio de fallos. F8 usa `pybreaker` por `(cliente, destino, endpoint)`. |
| **Consistent-hash exchange** | A | Tipo de exchange RabbitMQ que enruta por hash del header (`aggregate_id`), garantizando orden por agregado dentro de un mismo consumidor. |
| **Contract registry** | M | Repositorio interno donde se publican y versionan contratos OpenAPI y JSON Schemas de eventos. |
| **Correlation ID** | E | UUID que enlaza eventos derivados de una misma transacción de negocio. |
| **Causation ID** | E | `event_id` del evento causal directo. Construye la cadena de causalidad. |
| **CUFE** | D | Código Único de Facturación Electrónica DIAN, devuelto en eventos `nomina.electronica_enviada.v1` aceptados. |
| **Cutover** | M | Acto de cambiar el enrutamiento de un tenant del monolito al servicio nuevo. |
| **Cutover inverso** | M | Devolver un tenant del servicio nuevo al monolito por rollback. |
| **DDD** | A | Domain Driven Design. Patrón de organización en capas `domain / application / infrastructure / presentation`. |
| **Deadline / TTL** | A | Tiempo máximo que un mensaje vive en una queue antes de ir a DLQ. |
| **Decimal-as-string** | E | Convención: importes monetarios en JSON viajan como string con 2 decimales. Nunca `number`. |
| **DLQ** | O | Dead Letter Queue. Cola de mensajes que no pudieron procesarse. |
| **DIAN** | D | Dirección de Impuestos y Aduanas Nacionales. Receptor de nómina electrónica vía SOAP/XML firmado. |
| **Doble escritura** | M | Durante el cutover, todo cambio se aplica al monolito y al servicio nuevo. Garantiza reversibilidad. |
| **Domain event** | E | Hecho del pasado en el dominio, modelado como mensaje inmutable. En F8 viajan por RabbitMQ. |
| **Empresa / tenant** | D | Cliente lógico del SaaS. Multi-tenant row-level por `tenant_id`. |
| **Endurecido (parser)** | A | XML parser configurado contra XXE y billion-laughs: `resolve_entities=False`, `no_network=True`, `huge_tree=False`. |
| **Envelope** | E | Wrapper común JSON de todo evento del bus. Definido en A.1. |
| **Event sourcing** | E | No usado como almacenamiento primario en F8; los servicios tienen estado relacional canónico. Eventos = integración + audit. |
| **Eventos-service** | A | Servicio central que consume todos los eventos para audit, DLQ y replay. **No** es dispatcher; cada productor publica con su propio outbox in-process. |
| **Feature flag por tenant** | O | Bandera que permite encender/apagar cutover de un tenant sin redeploy. |
| **Festivo trasladable** | D | Festivo colombiano que se traslada al lunes siguiente por Ley Emiliani 51/1983. |
| **Forward-compatible** | M | Migración aditiva que la versión N-1 del servicio puede tolerar sin romperse. Prerequisito de rollback A trivial. |
| **Gunicorn** | O | WSGI server productivo para los servicios Django. |
| **Habeas Data** | O | Ley 1581/2012 (Colombia). Marco para PII en el dominio nómina. |
| **HSTS** | A | HTTP Strict Transport Security. Cabecera obligatoria en producción (§12). |
| **HttpOnly cookie** | A | Cookie de sesión inaccesible desde JS. Vehículo del JWT humano en F8. |
| **Idempotencia** | E | Aplicar el mismo evento N veces ≡ aplicarlo 1 vez. Implementada por `processed_events`. |
| **IDOR** | A | Insecure Direct Object Reference. Bug donde se lee un objeto por ID sin filtrar tenant. Prohibido en F8: filtrar `tenant_id` en el queryset antes de `get(pk=...)`. |
| **JWKS** | A | JSON Web Key Set. Endpoint del iam-service que publica claves públicas para verificar JWTs. |
| **JWT** | A | JSON Web Token. F8 usa RS256 para tokens humanos (15 min) y service tokens (15 min). |
| **LGTM stack** | O | Loki + Grafana + Tempo + Mimir/Prometheus. Stack de observabilidad estándar. |
| **lxml.etree** | A | Librería obligatoria para construir y parsear XML/SOAP. Prohibido f-string. |
| **mTLS interno** | A | TLS mutuo entre servicios dentro del VPS, gestionado por Traefik con certificados internos. |
| **Monolito** | A | Aplicación Django actual (`backend/`). Origen del strangler pattern de F8. |
| **N+1 query** | A | Anti-patrón de ORM: 1 query del listado + N queries por fila. F8 obliga `select_related/prefetch_related` en ViewSets. |
| **NICSP / CGN** | D | Normas Internacionales de Contabilidad del Sector Público / Contaduría General de la Nación. Marco de `contabilidad-service`. |
| **Observador** | O | Rol que vigila Grafana/Loki/colas durante deploy o rollback. |
| **OpenAPI 3.1** | A | Contrato HTTP de cada servicio. Publicado en `/openapi.json` y CI registry. |
| **OP / PP** | D | Obligación / Pago Presupuestal. Etapas finales del ciclo CDP→RP→OP→PP. |
| **OpenTelemetry** | O | Estándar de telemetría adoptado en F8 (W3C TraceContext). |
| **Outbox** | E | Tabla `domain_events` local a cada servicio productor. El dispatcher in-process la lee y publica al broker. |
| **Outbox dispatcher** | E | Hilo/worker que lee `domain_events` con `SELECT FOR UPDATE SKIP LOCKED` y publica al broker. |
| **PILA** | D | Planilla Integrada de Liquidación de Aportes a seguridad social. |
| **Point of no return** | M | Acción que cruza la reversibilidad trivial de una fase F8.X (15.10). |
| **Postmortem** | O | Documento obligatorio tras cualquier incidente P1 o P0. |
| **Problem Details** | A | RFC 7807. Formato canónico de errores HTTP en F8. |
| **Processed_events** | E | Tabla local del consumidor (`(consumer_name, event_id)`) que materializa idempotencia at-least-once. |
| **Provisión** | D | Reconocimiento contable anticipado de prestaciones (cesantías, prima, vacaciones). |
| **RabbitMQ** | A | Broker de mensajería elegido (decisión §0). |
| **Read-through cache** | O | Patrón: el consumidor lee de Redis; si falla, calcula y persiste. F8 lo usa en `presupuesto-service`. |
| **Reconciliación inversa** | M | Comparación monolito ↔ servicio tras un rollback de cutover, con tolerancia 0 en saldos y estados. |
| **Replay** | O | Reentrega manual de mensajes desde la DLQ o desde el audit log. |
| **Retroactivo** | D | Ajuste de nómina que afecta periodos cerrados (`nomina.retroactivo_generado.v1`). |
| **Rolling restart** | O | Reinicio gradual réplica por réplica. Healthcheck verde antes de pasar a la siguiente. |
| **RP** | D | Registro Presupuestal (Decreto 111/1996 Arts. 76-80). |
| **RPO** | O | Recovery Point Objective. Máxima pérdida de datos tolerable. En F8 el peor caso es 24 h (backup). |
| **RTO** | O | Recovery Time Objective. Tiempo máximo de recuperación. Declarado por tipo de rollback en 15.11. |
| **SemVer** | O | Versionado X.Y.Z. F8 usa SemVer independiente por servicio. |
| **Service token** | A | JWT de OAuth 2.0 client credentials. Identifica al servicio llamante; **no contiene** `tenant_id`. |
| **Signing key** | A | Clave privada RSA usada para firmar XMLs DIAN. Custodiada con SOPS + age. |
| **signxml** | A | Librería para firma XMLDSig de XMLs DIAN. |
| **SOAP** | A | Protocolo HTTP+XML del receptor DIAN. F8 lo aísla en `dian-service`. |
| **SOPS + age** | O | Cifrado de secretos versionados en el repo de infra. |
| **Strangler pattern** | M | Migración gradual: extraer funcionalidad al servicio nuevo mientras el monolito sigue vivo (Fowler, 2004). |
| **Tag inmutable** | O | `sha-<gitsha7>`. Garantía de que la imagen Docker no cambia. Rollback A trivial. |
| **Tenant** | D | Cliente lógico. Sinónimo de empresa en F8. Identificado por UUID `tenant_id`. |
| **TenantMiddleware** | A | Middleware que expone `request.tenant` a partir del JWT humano. |
| **Tipo de rollback (A/B/C/D)** | O | Despliegue / Infra+Migración / Cutover / Datos (15.2). |
| **Traefik** | A | Edge router en el VPS. Termina TLS, enruta a contenedores, hace rate limit. |
| **Traza distribuida** | O | Conjunto de spans correlacionados por `trace_id` (W3C). Almacenada en Tempo. |
| **Vigencia fiscal** | D | Año fiscal del tenant. Estados: ABIERTA / CERRADA. F8 prohíbe escribir en CERRADA. |
| **XML firmado** | D | XML de nómina electrónica DIAN con firma XMLDSig RSA-SHA256. |
| **XXE** | A | XML External Entity. Vector de ataque mitigado con parser endurecido. |

---

> **Fin de los anexos A–D.** Documento F8 completo: secciones 0–15 + anexos A, B, C, D. Próxima iteración: revisión integral del owner Eduardo y consolidación a versión `0.2.0` tras feedback.
