# COMPARATIVA: Comercial_App (Original) vs Gesprecon (Réplica)
**Fecha:** 2026-02-20  
**Original:** `I:\Proyectos2025\Comercial_App`  
**Réplica:** `I:\Proyectos2025\Gesprecon\backend\apps\comercial` + `frontend\src\modules\comercial`

---

## 1. ARQUITECTURA — DIFERENCIAS FUNDAMENTALES

| Aspecto | Comercial_App (Original) | Gesprecon (Réplica) |
|---------|--------------------------|----------------------|
| **Stack** | React + tRPC + Drizzle ORM + MySQL | Django REST + React (TSX) |
| **Frontend** | React con ~28 páginas funcionales conectadas a API | React con 3 páginas con **datos mock** |
| **Backend** | tRPC monolítico de 500 líneas (routers.ts) con todo el sistema | DRF robusto con servicios de negocio correctamente implementados |
| **BD Schema** | Drizzle (MySQL) con 26 tablas explícitas | Django ORM con ~12 modelos |
| **Auth** | OAuth (Google/Microsoft/Apple) + Cloudflare Turnstile | JWT + sistema propio |

---

## 2. TABLA MAESTRA: Módulo por Módulo

### 2.1 ENTIDADES / MODELOS DE BASE DE DATOS

| Entidad | Original (schema.ts) | Gesprecon | Brecha en Gesprecon |
|---------|----------------------|-----------|---------------------|
| `zones` | ✅ Zonas geográficas con altitud | ❌ No existe | **FALTA** |
| `sectors` | ✅ Sectores → FK zones | ❌ No existe | **FALTA** |
| `neighborhoods` | ✅ Barrios → FK sectors | ❌ No existe | **FALTA** |
| `populated_centers` | ✅ Centros poblados | ❌ No existe | **FALTA** |
| `services` | ✅ Tabla configurable (9+ servicios, `isSystem`, `rateType`) | ⚠️ Solo 3 services como TextChoices fijo | Incompleto |
| `usage_types` | ✅ Catálogo configurable con subsidios/contribuciones | ⚠️ `ClaseUso`: 5 fijos, sin subsidio/contribución por uso | Incompleto |
| `strata` | ✅ Estratos configurables con intereses por servicio | ⚠️ En `ParametrosFacturacion`, no como entidad | Incompleto |
| `billing_concepts` | ✅ Catálogo rico: cuenta débito/crédito, rubros presupuestales, `isFinanceable`, `isSubsidy`, `appliesLateFee`, orden de cobro | ⚠️ Solo 8 tipos enum sin ninguno de esos campos | **CRÍTICO** |
| `billing_periods` | ✅ Con fechas de pronto pago y recargo | ✅ Completo (con más estados que el original) | ✅ |
| `collection_points` | ✅ Puntos de recaudo configurables | ❌ No existe | **FALTA** |
| `basic_rates` | ✅ Tarifas con CMO/CMI/CMT, bandas de consumo explícitas, subsidio/contribución % | ⚠️ Tarifa básica existe pero sin CMO/CMI/CMT ni bandas de límite | Incompleto |
| `cleaning_rates` | ✅ Tarifas aseo desglosadas en 7 componentes | ⚠️ Parámetros globales, no tabla por período/estrato/uso | Incompleto |
| `special_rates` | ✅ Tarifas especiales para otros servicios | ❌ No existe entidad separada | **FALTA** |
| `increment_indexes` | ✅ Índices de incremento hacia tarifa plena | ❌ No existe | **FALTA** |
| `subscribers` | ✅ Con `code` + `internalCode` + `cadastralCode` + `route` | ⚠️ Existe pero sin `internalCode`, `cadastralCode`, `route` | Incompleto |
| `subscriber_services` | ✅ Tabla M2M con fechas de inicio/fin | ⚠️ M2M existe pero sin fechas por servicio | Parcial |
| `meter_states` | ✅ Tabla de estados de medidor con tipo (C/N/R/P/V) | ❌ No existe | **CRÍTICO** |
| `readings` | ✅ Con FK a `meter_states`, nombre del lector, fecha | ⚠️ `Micromedicion` existe pero sin FK a estado medidor | Parcial |
| `invoices` | ✅ Con `totalSubsidy`, `totalSurcharge`, `previousBalance`, `currentCharges`, `lateFees` | ✅ Completo (ciclo de vida más avanzado que el original) | ✅ |
| `invoice_details` | ✅ Con `periodsPending`, `subsidyValue` | ✅ Equivalente (`DetalleFactura`) | ✅ |
| `invoice_modifications` | ✅ Con `justification`, modificaciones con log | ✅ Equivalente (`AuditoriaFacturacion`) | ✅ |
| `billing_novelties` | ✅ Novedades por período (cobros/créditos) | ❌ No existe | **CRÍTICO** |
| `payments` | ✅ Con `batchId` para lotes, `paymentType`, FK collectionPoint | ⚠️ Existe pero sin `batchId` (sin soporte por lotes) | Parcial |
| `installment_plans` | ✅ Planes de financiación con cuotas individuales | ✅ `AcuerdoPago` completo (más detallado que original) | ✅ |
| `installment_payments` | ✅ Cuotas individuales con estado | ✅ `CuotaAcuerdoPago` equivalente | ✅ |
| `suspensions` | ✅ Con motivo (nonpayment/request/fraud/other), costo reconexión | ❌ No existe modelo ni flujo (solo campo `status`) | **FALTA** |
| `service_requests` | ✅ Solicitudes con tipo, estado, datos de solicitante, financiación | ❌ No existe en absoluto | **FALTA** |
| `system_config` | ✅ Configuración del sistema (KV store) | ❌ No existe (usa ParametrosFacturacion) | Diferente |
| `routes` | ✅ Tabla de rutas de lectura configurable | ❌ Solo campo `route` en subscriber, sin tabla | **FALTA** |
| `meter_brands` | ✅ Marcas de medidores catálogo | ❌ Solo texto libre en `Suscriptor.medidor_marca` | **FALTA** |

### 2.2 PÁGINAS FRONTEND

| Página/Ruta Original | Existe en Comercial_App | Existe en Gesprecon |
|---------------------|------------------------|---------------------|
| `/clientes` — Suscriptores | ✅ Funcional + búsqueda + filtros + paginación | ⚠️ Mock, conectado pero **estilos UI aplicados** |
| `/clientes/nuevo` — Crear suscriptor | ✅ Formulario completo (5 secciones) | ❌ No existe |
| `/clientes/:id` — Detalle suscriptor | ✅ Fichas: info, facturas, pagos, servicios | ❌ No existe |
| `/clientes/solicitudes` — Solicitudes | ✅ Funcional con flujo completo | ❌ No existe |
| `/clientes/suspensiones` — Suspensiones | ✅ Funcional con reconexión | ❌ No existe |
| `/clientes/importar` — Importar Excel | ✅ Wizard 3 pasos (upload → preview → result) | ❌ No existe |
| `/operaciones/ordenes` — Órdenes de trabajo | ✅ Funcional | ❌ No existe |
| `/mediciones` — Lecturas | ✅ Funcional por período con estado medidor | ❌ No existe |
| `/facturacion` — Facturas | ✅ Funcional con preliquidación/liquidación | ⚠️ Mock, pero **estilos UI aplicados** |
| `/facturacion/periodos` — Períodos | ✅ Funcional | ⚠️ Mock |
| `/facturacion/novedades` — Novedades | ✅ Funcional (cobros/créditos adicionales) | ❌ No existe |
| `/tesoreria` — Pagos/Recaudos | ✅ Funcional | ⚠️ Mock, pero **estilos UI aplicados** |
| `/tesoreria/nuevo` — Formulario pago | ✅ Funcional | ❌ No existe |
| `/cartera` — Cartera vencida | ✅ Funcional | ❌ No existe |
| `/acuerdos` — Acuerdos de pago | ✅ Funcional | ❌ No existe |
| `/tarifas/basicas` — Tarifas básicas | ✅ Funcional | ❌ No existe |
| `/tarifas/aseo` — Tarifas aseo | ✅ Funcional | ❌ No existe |
| `/tarifas/especiales` — Tarifas especiales | ✅ Funcional | ❌ No existe |
| `/tarifas/indices` — Índices incremento | ✅ Funcional | ❌ No existe |
| `/configuracion/servicios` | ✅ Funcional | ❌ No existe |
| `/configuracion/usos-estratos` | ✅ Funcional | ❌ No existe |
| `/configuracion/localizacion` | ✅ Funcional | ❌ No existe |
| `/configuracion/conceptos` | ✅ Funcional con cuenta contable y presupuestal | ❌ No existe |
| `/configuracion/puntos-recaudo` | ✅ Funcional | ❌ No existe |
| `/configuracion/rutas` | ✅ Funcional | ❌ No existe |
| `/reportes` | ✅ Funcional | ❌ No existe |

**Resultado: Gesprecon tiene 3 páginas mock de 26 páginas funcionales → ~12% del frontend** *(Nota: Las 3 páginas `FacturacionPage`, `RecaudosPage` y `SuscriptoresPage` han sido refactorizadas y aplican el nuevo sistema de estilos CSS modular de "Comercial").*

### 2.3 ENDPOINTS API

| Router/módulo | Comercial_App (tRPC) | Gesprecon (DRF) |
|---------------|----------------------|-----------------|
| dashboard.stats | ✅ | ✅ (parcial) |
| zones, sectors, neighborhoods, populatedCenters | ✅ CRUD completo | ❌ No existe |
| services | ✅ CRUD + seed | ❌ No existe (solo enum fijo) |
| usageTypes, strata | ✅ CRUD + seed | ⚠️ Parcial (sin CRUD UI) |
| billingConcepts | ✅ CRUD con todos los campos contables | ⚠️ CRUD básico sin campos contables |
| billingPeriods | ✅ CRUD + active | ✅ Completo |
| collectionPoints | ✅ CRUD | ❌ No existe |
| basicRates, cleaningRates, specialRates | ✅ CRUD | ⚠️ Solo básico |
| incrementIndexes | ✅ CRUD | ❌ No existe |
| subscribers | ✅ list+get+create+update+services+addService+removeService | ✅ Completo |
| meterStates | ✅ list+create | ❌ No existe |
| readings | ✅ list+create+update+lastReading | ✅ Parcial |
| invoices | ✅ list+get+details+create+update+addDetail+addModification | ✅ Completo (más avanzado) |
| billingNovelties | ✅ list+create | ❌ No existe |
| payments | ✅ list+create+void | ✅ Parcial |
| installmentPlans | ✅ CRUD completo con cuotas | ✅ Completo (AcuerdoPago) |
| suspensions | ✅ list+create+reconnect | ❌ No existe |
| import | ✅ template Excel + validate + execute | ❌ No existe |
| subscriberCode | ✅ Gestión de formato de código | ❌ No existe |
| serviceRequests | ✅ CRUD + linkSubscriber + generación de financiación | ❌ No existe |
| routes | ✅ CRUD + seed | ❌ No existe |
| meterBrands | ✅ CRUD + seed | ❌ No existe |

---

## 3. LO QUE GESPRECON TIENE MÁS (ventajas de la réplica)

| Funcionalidad extra en Gesprecon | Observación |
|----------------------------------|-------------|
| **Motor de cálculo CRA** (`TariffCalculator`) | La app original NO calcula tarifas automáticamente (las ingresa manualmente). Gesprecon tiene el motor completo CRA 750/825/853. |
| **PreliquidacionService masivo** | La app original no tiene preliquidación automática masiva; Gesprecon sí. |
| **LiquidacionService** | El ciclo preliquidado → liquidado → cerrado está más formalizado en Gesprecon. |
| **HistorialConsumo** | Análisis de anomalías, tendencias, promedios. La app original no existe. |
| **AuditoriaFacturacion** | Log de auditoría detallado con IP, usuario, valores previos. Original solo tiene `invoice_modifications`. |
| **Multi-empresa** | Gesprecon tiene soporte multi-tenant. Original es single-tenant. |
| **ParametrosFacturacionHistorial** | Versionado automático de parámetros. El original no tiene. |
| **CarteraService** | Análisis de cartera por antigüedad vencida. Más elaborado que el original. |

---

## 4. ACTUALIZACIÓN DEL REPORTE DE AUDITORÍA

La auditoría anterior identificó correctamente todas las brechas. La comparación con el original las **confirma y amplía**:

### Brechas CRÍTICAS confirmadas (presentes en original, ausentes en Gesprecon)

| # | Brecha | En original | En Gesprecon |
|---|--------|-------------|--------------|
| **C1** | Modelo `billing_novelties` (Novedades) | ✅ Completo | ❌ |
| **C2** | Impresión PDF (`ReceiptPrint.tsx`, `ServiceRequestPdf.tsx`) | ✅ Componentes PDF | ❌ |
| **C3** | Recálculo individual de factura | ✅ Via UI de novedades | ❌ |
| **C4** | Tabla `billing_concepts` rica (con cuentas contables) | ✅ 8 columnas | ⚠️ Solo 8 tipos |
| **C5** | Tabla `meter_states` (estados de medidor tipados) | ✅ Con tipo C/N/R/P/V | ❌ |

### Brechas nuevas detectadas en la comparación

| # | Brecha nueva | En original | En Gesprecon |
|---|--------------|-------------|--------------|
| **N1** | Tabla de Zonas/Sectores/Barrios/Centros poblados | ✅ 4 tablas | ❌ Ninguna |
| **N2** | Catálogo de Rutas de lectura | ✅ `routes` tabla | ❌ Solo campo string libre |
| **N3** | Catálogo de Marcas de medidor | ✅ `meter_brands` | ❌ Solo texto |
| **N4** | Módulo de importación masiva de suscriptores (Excel) | ✅ Wizard completo | ❌ |
| **N5** | Catálogo de Puntos de Recaudo | ✅ `collection_points` | ❌ |
| **N6** | Índices de incremento tarifario | ✅ `increment_indexes` | ❌ |
| **N7** | Tarifas especiales (otros servicios) | ✅ `special_rates` | ❌ |
| **N8** | Órdenes de trabajo | ✅ `ordenes-trabajo` feature | ❌ |
| **N9** | Detalles de suscriptor (fichas por tabs) | ✅ InvoicesTab, PaymentsTab | ❌ |
| **N10** | `batchId` en pagos (soporte recaudos por lotes) | ✅ Campo en tabla | ❌ |

---

## 5. CONCLUSIÓN EJECUTIVA

### El backend de Gesprecon **supera** al original en lógica de negocio
El motor de cálculo tarifario (TariffCalculator), los servicios de preliquidación/liquidación y el historial de auditoría de Gesprecon **son significativamente más avanzados** que la app original, que solo hace CRUD sin ningún motor de cálculo automático.

### El frontend de Gesprecon **está en 12%** del original
La app original tiene 26 páginas funcionales completamente conectadas a la API. Gesprecon tiene 3 páginas con datos mock. Esta es la brecha más grande y urgente.

### La base de datos de Gesprecon **está incompleta** en catálogos
Le faltan 10+ tablas de catálogo que el original ya tiene: zonas, barrios, sectores, rutas, marcas de medidor, estados de medidor, puntos de recaudo, novedades, solicitudes de servicio, suspensiones.

### Prioridad de implementación sugerida

```
URGENTE (bloquea el uso):
  1. Frontend: conectar SuscriptoresPage, FacturacionPage, RecaudosPage a la API
  2. Frontend: crear página de Mediciones/Lecturas
  3. Modelo: billing_novelties (Novedades de facturación)
  4. Modelo: meter_states + FK en readings
  5. Modelo: suspensions
  6. Modelo: service_requests

IMPORTANTE (completa los catálogos):
  7. Modelos: zones, sectors, neighborhoods, populatedCenters  
  8. Modelo: routes (tabla) + collection_points
  9. Frontend: Acuerdos, Cartera, Tarifas, Configuración (12+ páginas)
  10. Campos faltantes en billing_concepts (cuentas contables, presupuestales)

VALOR AGREGADO (Gesprecon ya tiene ventaja):
  11. Motor CRA ya está implementado ✅
  12. Preliquidación masiva automática ✅
  13. Auditoría detallada ✅
  14. Multi-tenancy ✅
```

---

*Reporte generado el 2026-02-20 — skill `auditoria-modulo-comercial`*
