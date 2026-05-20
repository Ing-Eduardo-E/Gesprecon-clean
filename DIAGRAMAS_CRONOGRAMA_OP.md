# Diagrama de Flujo - Sistema de Cronograma de Pagos

```mermaid
graph TB
    A[Usuario accede a Crear OP] --> B[Hook: useRPDisponibles]
    B --> C{RPs disponibles?}
    C -->|No| D[Mostrar: Sin RPs]
    C -->|Sí| E[Listar 108 RPs vigencia 2025]
    
    E --> F[Usuario selecciona RP-2025-0001]
    F --> G[FormularioCrearDesdeRP.tsx]
    G --> H[FormularioObligacion.tsx]
    
    H --> I[SelectorCuotaCronograma]
    I --> J[useQuery: obtenerCuotasDisponibles]
    J --> K[Backend: RPViewSet.cuotas_disponibles]
    
    K --> L[Filtrar CronogramaPago]
    L --> M{estado IN PENDIENTE,PLANIFICADO<br/>AND obligacion_id IS NULL}
    M -->|No hay cuotas| N[Mostrar: Sin cronograma]
    M -->|Hay cuotas| O[Retornar 12 cuotas]
    
    O --> P[Renderizar Radio Buttons]
    P --> Q[Usuario selecciona Cuota 3]
    Q --> R[onSeleccionarCuota callback]
    R --> S[Auto-llenar campos]
    S --> T[valor_obligacion: $1,600,000]
    S --> U[periodo_causacion: marzo 2025]
    S --> V[cuota_cronograma_id: 867]
    
    V --> W[Usuario completa formulario]
    W --> X[Submit: Crear OP]
    X --> Y[Backend: Crear ObligacionPresupuestal]
    Y --> Z[Actualizar CronogramaPago]
    Z --> AA[obligacion_id = nueva_op]
    Z --> AB[estado = OP_GENERADA]
    
    AB --> AC[✅ OP creada y vinculada]
```

## Estados del Cronograma

```
┌─────────────────────────────────────────────────────────────┐
│                    CICLO DE VIDA DE CUOTA                   │
└─────────────────────────────────────────────────────────────┘

  PLANIFICADO/PENDIENTE
         │
         │ (Usuario crea OP desde esta cuota)
         ▼
    OP_GENERADA ─────┐
         │           │
         │           │ (OP se anula)
         │           │
         │           ▼
         │      PENDIENTE
         │
         │ (OP se paga)
         ▼
      PAGADA
         
  VENCIDA ◄─── (Fecha vencimiento pasa sin generar OP)
  ANULADA ◄─── (Se anula manualmente)
```

## Arquitectura del Sistema

```
┌────────────────────────────────────────────────────────────────┐
│                         FRONTEND                                │
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│  FormularioCrearDesdeRP.tsx                                    │
│  ┌─────────────────────────────────────────────────────┐      │
│  │ Estado:                                              │      │
│  │  - rpSeleccionado: RPDisponible | null              │      │
│  │  - cuotaSeleccionada: CuotaDisponible | null        │      │
│  │                                                       │      │
│  │  useRPDisponibles() ──► [108 RPs vigencia 2025]     │      │
│  └─────────────────────────────────────────────────────┘      │
│                          │                                      │
│                          ▼                                      │
│  FormularioObligacion.tsx                                      │
│  ┌─────────────────────────────────────────────────────┐      │
│  │ Props:                                               │      │
│  │  - rpSeleccionado                                    │      │
│  │  - cuotaSeleccionada                                 │      │
│  │  - onSeleccionarCuota                                │      │
│  │  - form (React Hook Form)                            │      │
│  └─────────────────────────────────────────────────────┘      │
│                          │                                      │
│                          ▼                                      │
│  SelectorCuotaCronograma.tsx                                   │
│  ┌─────────────────────────────────────────────────────┐      │
│  │ Props:                                               │      │
│  │  - rpId: 588                                         │      │
│  │  - onSeleccionarCuota: (cuota) => void              │      │
│  │  - cuotaSeleccionadaId?: 867                         │      │
│  │                                                       │      │
│  │ useQuery('rp-cuotas', rpService.obtenerCuotas)      │      │
│  └─────────────────────────────────────────────────────┘      │
│                          │                                      │
└──────────────────────────┼──────────────────────────────────────┘
                           │
                           │ HTTP GET
                           ▼
┌────────────────────────────────────────────────────────────────┐
│                          BACKEND                                │
├────────────────────────────────────────────────────────────────┤
│                                                                 │
│  /api/v1/registros-presupuestales/588/cuotas-disponibles/     │
│  ┌─────────────────────────────────────────────────────┐      │
│  │ RPViewSet.cuotas_disponibles()                       │      │
│  │                                                       │      │
│  │ Query:                                                │      │
│  │   rp.cronograma_pagos.filter(                        │      │
│  │     obligacion_id__isnull=True,                      │      │
│  │     estado__in=['PENDIENTE', 'PLANIFICADO']          │      │
│  │   ).order_by('numero_cuota')                         │      │
│  └─────────────────────────────────────────────────────┘      │
│                          │                                      │
│                          ▼                                      │
│  ┌─────────────────────────────────────────────────────┐      │
│  │         PostgreSQL Database                          │      │
│  │                                                       │      │
│  │  presupuestal_cronograma_pago                        │      │
│  │  ├── id: 865                                         │      │
│  │  ├── rp_id: 588                                      │      │
│  │  ├── numero_cuota: 1                                 │      │
│  │  ├── valor_cuota: 1600000.00                         │      │
│  │  ├── fecha_pago_programada: 2025-01-25              │      │
│  │  ├── estado: PLANIFICADO                             │      │
│  │  └── obligacion_id: NULL                             │      │
│  │                                                       │      │
│  │  [... 11 cuotas más ...]                             │      │
│  └─────────────────────────────────────────────────────┘      │
│                                                                 │
└────────────────────────────────────────────────────────────────┘
```

## Flujo de Datos

```
Usuario             Frontend                  Backend                Database
  │                    │                        │                      │
  │  Accede a form     │                        │                      │
  ├───────────────────►│                        │                      │
  │                    │  GET /rps?vigencia=2025│                      │
  │                    ├───────────────────────►│                      │
  │                    │                        │  SELECT * FROM rp... │
  │                    │                        ├─────────────────────►│
  │                    │                        │◄─────────────────────┤
  │                    │◄───────────────────────┤                      │
  │                    │  [108 RPs]             │                      │
  │  Selecciona RP-001 │                        │                      │
  ├───────────────────►│                        │                      │
  │                    │  GET /rps/588/cuotas   │                      │
  │                    ├───────────────────────►│                      │
  │                    │                        │  SELECT * FROM       │
  │                    │                        │  cronograma_pago...  │
  │                    │                        ├─────────────────────►│
  │                    │                        │◄─────────────────────┤
  │                    │◄───────────────────────┤                      │
  │                    │  [12 cuotas]           │                      │
  │  Ve 12 cuotas      │                        │                      │
  │◄───────────────────┤                        │                      │
  │  Selecciona Cuota3 │                        │                      │
  ├───────────────────►│                        │                      │
  │  Ve valor auto     │                        │                      │
  │  $1,600,000        │                        │                      │
  │◄───────────────────┤                        │                      │
  │  Completa form     │                        │                      │
  ├───────────────────►│                        │                      │
  │  Submit            │                        │                      │
  ├───────────────────►│  POST /ops             │                      │
  │                    ├───────────────────────►│                      │
  │                    │  { cuota_id: 867 }     │  INSERT INTO op...   │
  │                    │                        ├─────────────────────►│
  │                    │                        │  UPDATE cronograma   │
  │                    │                        │  SET obligacion_id=X │
  │                    │                        ├─────────────────────►│
  │                    │                        │◄─────────────────────┤
  │                    │◄───────────────────────┤                      │
  │  ✅ OP Creada      │                        │                      │
  │◄───────────────────┤                        │                      │
```
