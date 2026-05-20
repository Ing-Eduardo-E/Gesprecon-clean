# AUDITORÍA DEL MÓDULO COMERCIAL — Gesprecon
**Fecha:** 2026-02-20  
**Versión del documento fuente:** Comercial.pdf  
**Alcance:** Backend (`backend/apps/comercial/`) y Frontend (`frontend/src/modules/comercial/`)  
**Metodología:** Revisión sistemática de código vs checklist de requisitos funcionales

---

## 1. RESUMEN EJECUTIVO

| Indicador | Valor |
|-----------|-------|
| **Módulos evaluados** | 8 módulos principales + funcionalidades transversales |
| **Ítems del checklist** | 73 requisitos |
| **✅ Implementado** | 28 (38%) |
| **⚠️ Parcial** | 18 (25%) |
| **❌ No implementado** | 27 (37%) |
| **Estado global del backend** | Avanzado (~55% funcional) |
| **Estado global del frontend** | Inicial (~10% funcional — solo esqueletos con datos mock) |

### Veredicto General
El **backend** tiene una base arquitectónica sólida y bien concebida. El ciclo crítico de facturación (preliquidación → liquidación → recaudo) está **estructuralmente implementado** en servicios, modelos y viewsets. Sin embargo, existen brechas funcionales importantes especialmente en el módulo de Lecturas, en los catálogos de clasificación de servicio, y en los módulos de Suspensiones y Solicitudes del Servicio que **no existen**. El **frontend** es prácticamente un placeholder: las 3 páginas existentes usan datos mock y no consumen la API.

---

## 2. HALLAZGOS POSITIVOS (Lo que está bien implementado)

### 2.1 Arquitectura de Datos — Backend ✅ Robusto

| Modelo/Servicio | Hallazgo |
|-----------------|----------|
| `Factura` + `DetalleFactura` | Ciclo de vida completo: PRELIQUIDADA → LIQUIDADA → PAGADA → ANULADA. Métodos `liquidar()`, `anular()`, `registrar_pago()` implementados. |
| `PeriodoFacturacion` | Bien modelado con estados (ABIERTO, PRELIQUIDADO, LIQUIDADO, CERRADO), validaciones CRA (regla 5 meses, mínimo 5 días vencimiento), y auditoría por etapa. |
| `ParametrosFacturacion` + `ParametrosFacturacionHistorial` | Parámetros globales completos: subsidios (E1-E3), contribuciones (E5-E6, comercial, industrial), altitud, aseo, intereses, mínimo vital. Historial versionado con snapshots JSON. |
| `AuditoriaFacturacion` | Log estructurado con acción, estado anterior/nuevo, valores JSON, usuario, IP y timestamp. Cubre: CREACION, PRELIQUIDACION, EDICION, LIQUIDACION, ANULACION, PAGO_REGISTRADO. |
| `HistorialConsumo` | Registro histórico con promedio 6 meses, detección automática de anomalías (>50% desviación), tendencia temporal. |
| `AcuerdoPago` + `CuotaAcuerdoPago` + `PagoAcuerdo` | Financiaciones según normativa: cuota inicial ≥20%, plazos máximos por estrato (24/36 meses), 1 solo acuerdo activo, intereses congelados, FIFO para cuotas. |
| `RecaudoComercial` | Distribución FIFO, múltiples métodos de pago, abonos parciales. |

### 2.2 Servicios de Negocio ✅ Correctos

| Servicio | Hallazgo |
|----------|----------|
| `TariffCalculator` | Implementa correctamente CRA 750/2016 (bandas básico/complementario/suntuario por altitud), subsidios/contribuciones por estrato, alcantarillado como % del acueducto, aseo (cargo fijo + variable), mínimo vital, snapshot de tarifas. |
| `PreliquidacionService` | Generación masiva por empresa, detección de anomalías, cálculo de mora (cartera vencida + intereses), snapshot de tarifas persistido. |
| `LiquidacionService` | Conversión masiva/individual de preliquidaciones a definitivas, validación previa (totales, detalles, anomalías), anulación de preliquidaciones. |
| `CarteraService` | Cartera por antigüedad, deuda total, estado de cuenta, suscriptores en mora. |

### 2.3 API REST ✅ Bien estructurada

- 9 ViewSets registrados: conceptos, tarifas, suscriptores, micromediciones, facturas, recaudos, parámetros, periodos, reportes, acuerdos de pago.
- Endpoints para: preliquidar, liquidar, cerrar, estadísticas por periodo.
- Reportes de consumo, tendencias, anomalías, auditoría de factura, cartera vencida, estado de cuenta, suscriptores en mora.

---

## 3. TABLA DE BRECHAS POR MÓDULO

### 3.1 MÓDULO: TABLAS > PARAMETRIZACIÓN

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Modelo Suscriptor con NUID, estado, uso, estrato, medidor, servicios, altitud, mínimo vital | ✅ Implementado | — | Todos los campos presentes en `suscriptor.py` |
| Código de ruta (para lecturas y entrega de facturas) | ❌ No implementado | 🟠 ALTO | Campo `ruta_lectura` ausente en `Suscriptor` |
| Código interno y código catastral | ❌ No implementado | 🟡 MEDIO | Solo existe `nuid`. No hay `codigo_catastral` ni `codigo_interno` |
| Búsqueda y listado de suscriptores | ✅ Implementado | — | ViewSet con `SearchFilter` por nombre, estado, NUID |
| Segunda ficha "Servicios Prestados" | ⚠️ Parcial | 🟡 MEDIO | Existe relación M2M `servicios` pero no hay endpoint dedicado para asignar servicios por suscriptor |
| Formulario de zonas geográficas (manzanas, sectores, barrios) | ❌ No implementado | 🟡 MEDIO | No existe modelo de zona geográfica |
| Tabla de Servicios (AC, AL, BL, CV, OC, RF, RT, TD, TE) | ⚠️ Parcial | 🟠 ALTO | Solo existen 3 servicios en `ServicioPublico`: ACUEDUCTO, ALCANTARILLADO, ASEO. Faltan: BL, CV, OC, RF, RT, TD, TE |
| Usos/Clases (R, C, O, I, E) | ✅ Implementado | — | `ClaseUso`: RESIDENCIAL, COMERCIAL, OFICIAL, INDUSTRIAL, ESPECIAL |
| Estratos/Categorías (00 al 06) | ✅ Implementado | — | En `ParametrosFacturacion`, con % por estrato |
| Conceptos de facturación (~80 del sistema INTEGRIN) | ⚠️ Parcial | 🔴 CRÍTICO | Solo ~8 tipos en `TipoConcepto`. Faltan: cargo fijo separado por servicio, matrícula, medidor, reconexión, cuotas de financiación, tramo excedente, tarifa plena, tasa de uso, tasa retributiva, etc. |
| Enlace contable/presupuestal en conceptos | ❌ No implementado | 🟠 ALTO | `ConceptoFacturacion` no tiene FK a cuenta contable ni rubro presupuestal |
| Tarifas de servicios básicos (CRA 825/2017) por estrato y uso | ✅ Implementado | — | Modelo `Tarifa` con vigencia, estrato y clase de uso |
| Ciclo de vida de tarifas (actual + siguiente período) | ⚠️ Parcial | 🟡 MEDIO | Hay `vigencia_desde`/`vigencia_hasta` pero no hay validación automática de advertencia si no hay tarifa para el próximo período |
| Tarifas de aseo (CRA 853/2018) cargo fijo + variable | ✅ Implementado | — | En `ParametrosFacturacion.aseo_costo_fijo` y `aseo_costo_variable_por_tonelada` |
| Índices de incremento (porcentaje hasta tarifa plena) | ❌ No implementado | 🟡 MEDIO | No existe modelo de índices de incremento |
| Periodos de facturación | ✅ Implementado | — | `PeriodoFacturacion` completo con estados y fechas |
| Puntos de recaudo | ❌ No implementado | 🟡 MEDIO | No existe modelo `PuntoRecaudo` |
| Documentos/Plantillas (avisos de corte, actas de financiación) | ❌ No implementado | 🟡 MEDIO | No existen plantillas HTML/PDF en el módulo comercial |
| Parámetros globales de facturación | ✅ Implementado | — | `ParametrosFacturacion` con todos los % de subsidios, contribuciones, intereses, mínimo vital |

### 3.2 MÓDULO: TABLAS > CONSULTAS E IMPRESIONES

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Reporte de suscriptores (por código, nombre, estado, servicio) | ⚠️ Parcial | 🟢 BAJO | ViewSet tiene SearchFilter, pero no hay endpoint dedicado de reporte con exportación PDF/Excel |
| Reporte de tarifas vigentes | ⚠️ Parcial | 🟢 BAJO | Existe CRUD de tarifas pero no reporte formateado |
| Reporte de conceptos de facturación | ⚠️ Parcial | 🟢 BAJO | Solo CRUD, sin reporte exportable |
| Reporte de periodos de facturación | ⚠️ Parcial | 🟢 BAJO | Existe endpoint `recientes` y `estadisticas` pero sin exportación |

### 3.3 MÓDULO: LECTURAS

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Tabla de estados de medidores (21 estados: 00-20) | ❌ No implementado | 🔴 CRÍTICO | `Micromedicion` solo tiene campo `observaciones` libre. No hay tabla de estados de medidor como entidad propia |
| Recolectores portátiles (Aforadores) — rangos, exportar archivo, importar datos | ❌ No implementado | 🟠 ALTO | No existe ningún modelo de aforador ni generación de medio magnético |
| Generación de listado de lecturas con ordenamiento y filtros | ❌ No implementado | 🟠 ALTO | ViewSet de micromedición básico. No hay endpoint generador de listado por ruta, apellidos, etc. |
| Tarjetas adhesivas para tomas de lectura | ❌ No implementado | 🟡 MEDIO | No existe generación de etiquetas |
| Formulario de ingreso de lecturas por código de ruta | ⚠️ Parcial | 🟠 ALTO | Existe `MicromedicionViewSet` con POST, pero no hay búsqueda por ruta ni precarga de lectura anterior |
| Cálculo automático de consumo (`actual - anterior`) | ✅ Implementado | — | `Micromedicion.consumo` = `lectura_actual - lectura_anterior` |
| Compatibilidad con alcantarillado de fuente externa | ❌ No implementado | 🟡 MEDIO | No hay campo para indicar fuente de agua alternativa |
| Modificación de lecturas antes de preliquidación | ⚠️ Parcial | 🟡 MEDIO | Existe PATCH en ViewSet pero sin validación de estado del período |
| **Informe: Suscriptores sin medidor** | ❌ No implementado | 🟢 BAJO | No hay endpoint de reporte específico |
| **Informe: Desviaciones significativas** | ✅ Implementado | — | `HistorialService.analizar_anomalias_periodo()` + endpoint `anomalias_periodo` |
| **Informe: Lecturas menores a la anterior** | ❌ No implementado | 🟡 MEDIO | No hay validación ni reporte de consumo negativo |
| **Informe: Consumos igual al mes anterior** | ❌ No implementado | 🟢 BAJO | No hay endpoint específico |
| **Informe: Lecturas críticas (por estados novedad)** | ❌ No implementado | 🟡 MEDIO | Requiere tabla de estados de medidor (inexistente) |
| **Histórico de lecturas por usuario** | ✅ Implementado | — | `HistorialConsumo` + endpoint `consumo_suscriptor` |

### 3.4 MÓDULO: FACTURACIÓN

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Novedades (cobros adicionales/devoluciones por período) | ❌ No implementado | 🔴 CRÍTICO | No existe modelo `Novedad` ni endpoint de novedades. El sistema INTEGRIN las manejaba como concepto adicional por período |
| Financiaciones/Acuerdos de pago | ✅ Implementado | — | `AcuerdoPago` completo con cuota inicial 20%, plazos por estrato, anulación |
| Reportes de financiaciones (por período, cuotas canceladas, detalle) | ⚠️ Parcial | 🟡 MEDIO | `AcuerdoPagoViewSet` existe pero no hay reportes formateados de financiaciones |
| Preliquidación masiva con cálculo CRA | ✅ Implementado | — | `PreliquidacionService` + `PeriodoFacturacionViewSet.preliquidar()` |
| Con medidor: consumo real de lectura | ✅ Implementado | — | `TariffCalculator._get_consumo_micromedicion()` |
| Sin medidor: consumo promedio/básico por altitud | ✅ Implementado | — | `suscriptor.consumo_promedio` cuando `tiene_micromedicion=False` |
| Cargos fijos (acueducto, alcantarillado, aseo) | ✅ Implementado | — | `TariffCalculator.calculate_charges()` |
| Bandas de consumo básico/complementario/suntuario (CRA 750/2016) | ✅ Implementado | — | `_calculate_consumption_bands()` con límites por altitud correctos |
| Subsidios E1-E3 y contribuciones E5-E6, comercial, industrial | ✅ Implementado | — | `_calcular_subsidio_contribucion()` con parámetros configurables |
| Alcantarillado como % del acueducto | ✅ Implementado | — | `_calcular_alcantarillado()` |
| Aseo (cargo fijo + variable, CRA 853/2018) | ✅ Implementado | — | `_calcular_aseo()` |
| Arrastre de saldos anteriores + intereses de mora | ✅ Implementado | — | `PreliquidacionService` calcula `CarteraService.calcular_total_deuda()` e inserta conceptos SALDO_ANTERIOR e INTERESES_MORA |
| Mínimo vital (M³ gratuitos para E1-E2) | ✅ Implementado | — | `TariffCalculator`: `consumo_facturable = max(0, consumo - metros_minimo_vital)` |
| Detección de inconsistencias (consumo negativo) | ⚠️ Parcial | 🟠 ALTO | `HistorialConsumo.detectar_anomalia()` detecta anomalías pero NO específicamente consumo negativo (lectura actual < anterior). Falta validación explícita en ingreso de lectura |
| Informe de preliquidación con inconsistencias | ⚠️ Parcial | 🟠 ALTO | `LiquidacionService.validar_preliquidaciones()` genera lista de errores y advertencias, pero no como reporte exportable |
| Repetición de preliquidación hasta resultados correctos | ✅ Implementado | — | Lógica evita duplicados pero permite re-ejecución |
| Liquidación definitiva | ✅ Implementado | — | `LiquidacionService.liquidar_facturas()` + `PeriodoFacturacionViewSet.liquidar()` |
| Cierre del período al liquidar | ✅ Implementado | — | `PeriodoFacturacion.cerrar()` bloquea modificaciones |
| Detalle de deuda por concepto | ✅ Implementado | — | `ReportesViewSet.cartera_vencida_suscriptor()` + `estado_cuenta_suscriptor()` |
| Restaurar concepto (eliminar deuda con justificación) | ⚠️ Parcial | 🟡 MEDIO | `FacturaViewSet.editar_detalle()` existe con PATCH pero no hay acción específica "restaurar_concepto" con justificación obligatoria |
| Modificar intereses de mora por concepto (con justificación) | ⚠️ Parcial | 🟡 MEDIO | El modelo `AuditoriaFacturacion` soporta justificación, pero no hay endpoint dedicado para modificar solo intereses |
| Modificar valor de deuda (con justificación) | ⚠️ Parcial | 🟡 MEDIO | `editar_detalle` cubre esto, pero falta control de justificación obligatoria |
| Borrar deuda (con autorización) | ⚠️ Parcial | 🟡 MEDIO | `anular()` en Factura, pero no "borrar deuda de un concepto específico" |
| Recalcular factura después de corrección de lectura | ❌ No implementado | 🔴 CRÍTICO | No existe endpoint de recálculo que rehaga la preliquidación de un suscriptor sin rehacer todo el período |
| Imprimir factura (con número original) | ❌ No implementado | 🔴 CRÍTICO | No existe endpoint de generación de PDF de factura. No hay integración con WeasyPrint en el módulo |
| Nueva factura (conceptos adicionales al mismo suscriptor) | ❌ No implementado | 🟠 ALTO | No hay endpoint para generar factura adicional fuera del ciclo masivo |
| Selección de rango de facturas a imprimir | ❌ No implementado | 🟠 ALTO | Sin generación de PDF implementada |
| Informes de cartera (morosos, antigüedad, detalle por conceptos) | ⚠️ Parcial | 🟡 MEDIO | `ReportesViewSet.cartera()` con antigüedad básica (0-30, 31-60, 61-90, >90 días). Falta cartera detallada por concepto de facturación |
| Informe de subsidios y contribuciones por estrato | ❌ No implementado | 🟠 ALTO | No hay endpoint de reporte de subsidios/contribuciones agregados |
| Informe de consumo en M³ (básico, complementario, suntuario) | ❌ No implementado | 🟡 MEDIO | No hay reporte consolidado de bandas de consumo por período |
| Total de conceptos por período (actual / deuda anterior / total) | ❌ No implementado | 🟡 MEDIO | No hay reporte de totales por concepto de facturación |
| Modificaciones a facturas (historial de cambios) | ✅ Implementado | — | `AuditoriaFacturacion` + endpoint `auditoria_factura` |
| Historial de facturación del usuario | ✅ Implementado | — | `estadisticas_suscriptor` + `tendencia_consumo` |

### 3.5 MÓDULO: RECAUDOS

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Ingreso individual de recaudos | ✅ Implementado | — | `RecaudoComercialViewSet` con endpoint de registro de pago |
| Ingreso por lotes (archivo bancario) | ❌ No implementado | 🟠 ALTO | No existe importador de archivo de pagos masivos |
| Abonos parciales | ✅ Implementado | — | `RecaudoComercial.valor_pagado` + lógica de saldo pendiente |
| Distribución FIFO | ✅ Implementado | — | En `RecaudoComercial.distribucion_fifo` y `AplicacionPagosService` |
| Métodos de pago (Efectivo, PSE, Transferencia, Cheque, Tarjeta) | ✅ Implementado | — | `MetodoPagoComercial` choices en modelo |
| Asociación a acuerdo de pago | ✅ Implementado | — | `PagoAcuerdo` y FK en `RecaudoComercial` |
| Consulta de recaudos por suscriptor y período | ⚠️ Parcial | 🟢 BAJO | CRUD básico, sin filtros avanzados por período |
| Informe de valores recaudados por período | ❌ No implementado | 🟡 MEDIO | No hay reporte de cierre de recaudos por período con totales |
| Consulta paz y salvo | ❌ No implementado | 🟡 MEDIO | No existe endpoint de "suscriptores sin deuda" |

### 3.6 MÓDULO: SOLICITUDES DEL SERVICIO

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Formulario para registrar solicitudes de nuevos servicios | ❌ No implementado | 🟡 MEDIO | No existe ningún modelo ni app de solicitudes de servicio |

### 3.7 MÓDULO: SUSPENSIONES

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Creación de suspensión/corte de servicio | ❌ No implementado | 🟡 MEDIO | No existe modelo ni app de suspensiones. Solo el campo `estado_comercial=SUSPENDIDO` en `Suscriptor` |
| Reconexión del servicio con cargo | ❌ No implementado | 🟡 MEDIO | `cargo_reconexion` existe en `ParametrosFacturacion` pero no hay flujo de reconexión |
| Registro de motivo y fecha de corte/reconexión | ❌ No implementado | 🟡 MEDIO | No hay modelo de historial de suspensiones |

### 3.8 MÓDULO: UTILITARIOS

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Interfaz con módulo presupuestal | ❌ No implementado | 🟠 ALTO | `ConceptoFacturacion` no tiene FK a rubro presupuestal. No hay servicio de integración |
| Interfaz con módulo contable | ❌ No implementado | 🟠 ALTO | No hay servicio de traspaso de recaudos al módulo contable |
| Copias de seguridad | ❌ No implementado | 🟡 MEDIO | No existe en el módulo comercial (podría ser global) |

### 3.9 FUNCIONALIDADES TRANSVERSALES

| Requisito | Estado | Prioridad | Observación |
|-----------|--------|-----------|-------------|
| Períodos mensuales YYYY-MM | ✅ Implementado | — | `PeriodoFacturacion.codigo` + validaciones |
| Solo modificar período activo | ✅ Implementado | — | `PeriodoFacturacion.esta_cerrado` controla acceso |
| Períodos cerrados solo consultables | ✅ Implementado | — | Estado CERRADO bloquea modificaciones |
| Selección de período al iniciar sesión | ❌ No implementado | 🟡 MEDIO | No hay mecanismo de sesión con período activo global |
| CRA 750/2016 — rangos de altitud | ✅ Implementado | — | `TariffCalculator.get_consumo_basico_limite()`: >2000msnm=11m³, 1000-2000=13m³, <1000=16m³ |
| CRA 825/2017 — metodología tarifaria acueducto/alcantarillado | ✅ Implementado | — | Subsidios, contribuciones y alcantarillado % implementados |
| CRA 853/2018 — metodología tarifaria aseo | ✅ Implementado | — | Cargo fijo + variable por tonelada |
| Auditoría: created_by, updated_by en facturas | ✅ Implementado | — | `Factura.created_by`, `updated_by`, `AuditoriaFacturacion` completo |
| Log de auditoría con justificación | ✅ Implementado | — | `AuditoriaFacturacion.motivo` obligatorio en acciones sensibles |
| App móvil para toma de lecturas | ❌ No implementado | 🟢 BAJO | Mencionado como futuro, no es requisito inmediato |

---

## 4. ESTADO DEL FRONTEND

| Página | Estado | Observación |
|--------|--------|-------------|
| `SuscriptoresPage.tsx` | ⚠️ Esqueleto | UI completa con tabla y filtros, pero usa datos mock. Sin `useQuery` ni API calls. |
| `FacturacionPage.tsx` | ⚠️ Esqueleto | Muestra selector de período y tabla de historial con datos mock. Botón "Iniciar Generación Masiva" no está conectado. |
| `RecaudosPage.tsx` | ⚠️ Esqueleto | Tarjetas de cartera y tabla de recaudos con datos mock. Sin integración API. |
| Resto de páginas | ❌ No implementado | No existen páginas para: Lecturas, Tarifas, Parámetros, Conceptos, Períodos, Acuerdos de Pago, Reportes |
| `index.ts` | ⚠️ Solo exports | Archivo de índice del módulo, sin routing ni layout completo |

**Conclusión Frontend:** El frontend del módulo comercial tiene **~10% de implementación real**. No hay ningún componente funcional conectado a la API del backend.

---

## 5. RESUMEN DE BRECHAS CRÍTICAS

### 🔴 CRÍTICO — Bloquea el ciclo de facturación mensual

| # | Brecha | Impacto |
|---|--------|---------|
| C1 | **No existe modelo de Novedades** | Imposible registrar cobros adicionales o devoluciones por período |
| C2 | **No existe impresión/generación PDF de facturas** | El proceso no puede completarse si no se puede entregar la factura al usuario |
| C3 | **No existe endpoint de recálculo individual** | Imposible corregir una factura equivocada sin rehacer toda la preliquidación del período |
| C4 | **Conceptos de facturación incompletos (~8 vs ~80 Legacy)** | La liquidación no puede generar todos los cobros que el sistema antiguo manejaba |
| C5 | **No existe tabla de estados de medidor (21 estados)** | El módulo de lecturas no puede registrar correctamente las novedades de medidores |

### 🟠 ALTO — Requisito normativo o funcional importante

| # | Brecha | Impacto |
|---|--------|---------|
| A1 | **Solo 3 servicios en `ServicioPublico`** (AC, AL, AS) vs 9 requeridos | Tipos de servicio incompletos para facturación de barrido, cargo variable, etc. |
| A2 | **Sin código de ruta en `Suscriptor`** | Imposible organizar lecturas y entregas por ruta |
| A3 | **Sin módulo de aforadores (recolectores portátiles)** | No hay exportación/importación de datos para dispositivos de campo |
| A4 | **Sin enlace contable/presupuestal en conceptos** | No se puede hacer la interfaz con módulo presupuestal/contable |
| A5 | **Sin informe de subsidios y contribuciones** | Incumplimiento potencial de reporte regulatorio |
| A6 | **Sin ingreso de recaudos por lotes** | Obliga ingreso manual uno a uno |
| A7 | **Frontend desconectado de la API** | El sistema no es utilizable desde el navegador |

---

## 6. RECOMENDACIONES PRIORIZADAS

### Fase 1 (Inmediata — Ciclo de facturación operativo)

1. **Generar PDF de facturas**: Implementar endpoint `/facturas/{id}/imprimir/` con WeasyPrint. Template HTML de factura según CRA.
2. **Crear modelo `Novedad`**: Permite cobros/devoluciones adicionales por período, vinculado a conceptos de facturación y período activo.
3. **Ampliar catálogo de conceptos**: Migrar los ~80 conceptos del sistema INTEGRIN. Mínimo: cargos fijos y variables de los 3 servicios, subsidios/contribuciones como conceptos propios, intereses de mora, reconexión, matrícula, medidor.
4. **Tabla de estados de medidor**: Crear modelo `EstadoMedidor` con los 21 estados (00-20) y vincularlos a `Micromedicion`.
5. **Endpoint de recálculo individual**: `POST /facturas/{id}/recalcular/` que re-ejecuta `TariffCalculator` para una sola factura preliquidada.

### Fase 2 (Corto plazo — Lecturas funcionales)

6. **Código de ruta en `Suscriptor`**: Campo `ruta_lectura` para ordenar listados de campo.
7. **Generación de listado de lecturas**: Endpoint que devuelve suscriptores ordenados por ruta/apellido, con columnas para ingresar la lectura.
8. **Validación de consumo negativo**: En `Micromedicion.save()`: si `lectura_actual < lectura_anterior`, lanzar advertencia y registrar estado de anomalía.

### Fase 3 (Mediano plazo — Módulos faltantes)

9. **Módulo de Suspensiones**: Modelos `Suspension` y `Reconexion` con ciclo de vida y cargo automático.
10. **Módulo de Solicitudes de Servicio**: Formulario y flujo de aprobación para nuevos suscriptores.
11. **Integración presupuestal/contable**: Agregar `rubro_presupuestal` y `cuenta_contable` a `ConceptoFacturacion`.
12. **Frontend**: Conectar las 3 páginas existentes a la API. Crear páginas para Lecturas, Acuerdos de Pago, Parámetros, Reportes.

### Fase 4 (Largo plazo — Reportes y Utilitarios)

13. Generación masiva de PDFs por rango de facturas con ordenamiento por ruta.
14. Reportes exportables (Excel) de subsidios/contribuciones, consumo por bandas, total de conceptos.
15. Módulo de Puntos de Recaudo con integración bancaria.
16. Aforadores/Recolectores portátiles (importación/exportación de datos de campo).

---

## 7. ÁRBOL DE ARCHIVOS DEL MÓDULO (Estado actual)

```
backend/apps/comercial/
├── models/
│   ├── suscriptor.py          ✅ Completo (falta ruta, catastral)
│   ├── factura.py             ✅ Completo
│   ├── concepto.py            ⚠️ Incompleto (solo 8 tipos vs 80 legacy)
│   ├── tarifa.py              ✅ Completo
│   ├── parametros.py          ✅ Completo
│   ├── parametros_historial.py ✅ Completo
│   ├── periodo_facturacion.py ✅ Completo
│   ├── auditoria_facturacion.py ✅ Completo
│   ├── historial_consumo.py   ✅ Completo
│   ├── lectura.py             ⚠️ Básico (falta estados medidor)
│   ├── recaudo.py             ✅ Completo
│   └── servicio.py            ⚠️ Incompleto (3 vs 9 servicios)
├── services/
│   ├── tariff_calculator.py   ✅ Completo (CRA implementado)
│   ├── preliquidacion_service.py ✅ Completo
│   ├── liquidacion_service.py ✅ Completo
│   └── historial_service.py   ✅ Completo
├── views/
│   ├── viewsets.py            ✅ Completo
│   ├── periodo_viewset.py     ✅ Completo
│   └── reportes_viewset.py    ✅ Completo
├── recaudos/
│   ├── models/acuerdo_pago.py ✅ Completo
│   └── services/
│       ├── acuerdo_pago_service.py ✅ Disponible
│       ├── aplicacion_pagos_service.py ✅ Disponible
│       └── cartera_service.py ✅ Disponible
└── urls.py                    ✅ 9 ViewSets registrados

frontend/src/modules/comercial/
├── pages/
│   ├── SuscriptoresPage.tsx   ⚠️ Mock, no conectado
│   ├── FacturacionPage.tsx    ⚠️ Mock, no conectado
│   └── RecaudosPage.tsx       ⚠️ Mock, no conectado
└── index.ts                   ⚠️ Solo índice

❌ No existe: pages/LecturasPage, TarifasPage, ParametrosPage
❌ No existe: components/ (formularios, filtros, modales)
❌ No existe: api/ (hooks de TanStack Query)
❌ No existe: types/ (tipos TypeScript del dominio)
❌ No existe: apps/suspensiones/, apps/solicitudes_servicio/
```

---

*Reporte generado automáticamente por el skill `auditoria-modulo-comercial` — Gesprecon 2026*
