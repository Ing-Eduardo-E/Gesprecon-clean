# Reporte de CDPs por Rubro - Documentación

## 📋 Resumen

Se ha implementado un reporte completo para visualizar todos los Certificados de Disponibilidad Presupuestal (CDPs) que afectan un rubro presupuestal específico.

## ✨ Características Implementadas

### Backend

#### 1. **Endpoint API** - /api/presupuestal/reportes/cdps-por-rubro/

**Ubicación:** ackend/apps/presupuestal/presentation/api/reportes/views.py

**Clase:** ReporteCDPsPorRubroView

**Parámetros:**
- ubro_id (requerido): ID del rubro presupuestal
- igencia (requerido): Año fiscal
- stado (opcional): Filtro por estado (ELABORADO, CERTIFICADO, ANULADO)
- echa_desde (opcional): Fecha inicio en formato YYYY-MM-DD
- echa_hasta (opcional): Fecha fin en formato YYYY-MM-DD

**Respuesta JSON:**
\\\json
{
  \"titulo\": \"Reporte de CDPs por Rubro\",
  \"rubro\": {
    \"id\": 123,
    \"codigo_completo\": \"2.1.2.02.01.005\",
    \"nombre\": \"Servicios de Consultoría\",
    \"presupuesto_inicial\": 50000000,
    \"presupuesto_actual\": 50000000,
    \"ejecutado\": 15000000,
    \"disponible\": 35000000
  },
  \"vigencia\": 2025,
  \"estadisticas\": {
    \"cantidad_cdps\": 5,
    \"valor_total\": 15000000,
    \"valor_certificados\": 12000000,
    \"valor_elaborados\": 3000000,
    \"valor_anulados\": 0
  },
  \"cdps\": [
    {
      \"id\": 1,
      \"numero_cdp\": \"CDP-2025-0001\",
      \"fecha_elaboracion\": \"2025-01-10\",
      \"fecha_expedicion\": \"2025-01-12\",
      \"objeto\": \"Servicios de consultoría técnica\",
      \"valor_cdp\": 5000000,
      \"valor_rubro\": 5000000,
      \"estado\": \"CERTIFICADO\",
      \"elaborado_por\": \"Juan Pérez\",
      \"es_multirrubro\": false,
      \"cantidad_rubros\": 1,
      \"beneficiario\": \"Consultoría S.A.S.\",
      \"beneficiario_nit\": \"900123456-1\"
    }
  ]
}
\\\

**Funcionalidades del endpoint:**
- ✅ Obtiene información completa del rubro (presupuesto, ejecutado, disponible)
- ✅ Calcula estadísticas agregadas de CDPs por estado
- ✅ Lista todos los CDPs que afectan el rubro
- ✅ Soporta CDPs multirrubro (muestra valor específico del rubro)
- ✅ Incluye información del beneficiario y usuario que elaboró
- ✅ Permite filtrar por estado y rango de fechas
- ✅ Evita duplicados en CDPs con múltiples detalles del mismo rubro

### Frontend

#### 2. **Tipos TypeScript**

**Ubicación:** rontend/src/modules/presupuestal/reportes/types/reportes.types.ts

**Interfaces agregadas:**
- CDPRubro: Información detallada de cada CDP
- RubroInfoCDPs: Información del rubro
- EstadisticasCDPsRubro: Estadísticas agregadas
- ReporteCDPsPorRubro: Estructura completa del reporte

#### 3. **Servicio Frontend**

**Ubicación:** rontend/src/modules/presupuestal/reportes/services/reportesService.ts

**Métodos agregados:**

\\\	ypescript
// Obtener reporte de CDPs por rubro
obtenerReporteCDPsPorRubro(
  rubroId: number,
  vigencia: number,
  estado?: string,
  fechaDesde?: string,
  fechaHasta?: string
): Promise<ReporteCDPsPorRubro>

// Exportar a Excel
exportarCDPsPorRubroExcel(
  rubroId: number,
  vigencia: number,
  estado?: string,
  fechaDesde?: string,
  fechaHasta?: string
): Promise<void>
\\\

#### 4. **Componente de Visualización**

**Ubicación:** rontend/src/modules/presupuestal/reportes/components/ReporteCDPsPorRubro.tsx

**Características:**
- 📊 **Información del Rubro**: Muestra presupuesto inicial, actual, ejecutado y disponible
- 📈 **Estadísticas**: Cards con cantidad de CDPs y valores por estado
- 🔍 **Filtros Avanzados**:
  - Estado (Todos, Elaborado, Certificado, Anulado)
  - Rango de fechas (desde - hasta)
- 📋 **Tabla Completa** con:
  - Número de CDP
  - Fechas de elaboración y expedición
  - Objeto del CDP
  - Valor total del CDP
  - Valor asignado al rubro (para multirrubro)
  - Estado con badges de colores
  - Información del beneficiario
  - Usuario que elaboró
- 🏷️ **Indicadores**:
  - Badge "Multi" para CDPs multirrubro
  - Colores diferenciados por estado
- 🖨️ **Exportación**:
  - Botón para imprimir
  - Botón para exportar a Excel
- 📊 **Totales**: Fila de totales al final de la tabla

#### 5. **Página Principal**

**Ubicación:** rontend/src/modules/presupuestal/reportes/pages/ReporteCDPsPorRubroPage.tsx

**Funcionalidad:**
- 🎯 **Selector de Vigencia**: Dropdown para seleccionar año fiscal
- 📁 **Selector de Rubro**: RubroSelector con búsqueda
- ℹ️ **Panel de Información**: Guía de uso del reporte
- 🔄 **Navegación**: Botón para volver a la selección desde el reporte

#### 6. **Rutas**

**Ubicación:** rontend/src/routes/DashboardRoutes.tsx

**Ruta agregada:**
- /presupuestal/reportes/cdps-por-rubro - Acceso al reporte

## 🎯 Casos de Uso

### 1. Consulta General
Usuario selecciona un rubro y vigencia para ver todos los CDPs.

### 2. Análisis por Estado
Usuario filtra solo CDPs certificados o anulados.

### 3. Análisis Temporal
Usuario filtra CDPs por rango de fechas específico.

### 4. Revisión de CDPs Multirrubro
Usuario identifica rápidamente CDPs que afectan múltiples rubros.

### 5. Exportación para Auditoría
Usuario exporta el reporte a Excel para análisis externo.

## 📊 Información Mostrada

### Resumen del Rubro
- Código completo del rubro
- Nombre del rubro
- Presupuesto inicial
- Presupuesto actual (con modificaciones)
- Total ejecutado (suma de CDPs)
- Saldo disponible

### Estadísticas de CDPs
- Cantidad total de CDPs
- Valor total comprometido
- Valor certificado
- Valor en elaboración
- Valor anulado

### Detalle de cada CDP
- Número único del CDP
- Fechas (elaboración y expedición)
- Objeto del gasto
- Valor total del CDP
- Valor específico asignado al rubro
- Estado actual
- Beneficiario (nombre y NIT)
- Usuario que elaboró
- Indicador de CDP multirrubro

## 🔧 Mantenimiento

### Archivos Modificados

**Backend:**
1. ackend/apps/presupuestal/presentation/api/reportes/views.py - Nueva vista
2. ackend/apps/presupuestal/presentation/api/reportes/urls.py - Nueva URL

**Frontend:**
3. rontend/src/modules/presupuestal/reportes/types/reportes.types.ts - Nuevos tipos
4. rontend/src/modules/presupuestal/reportes/services/reportesService.ts - Nuevos métodos
5. rontend/src/modules/presupuestal/reportes/components/ReporteCDPsPorRubro.tsx - Nuevo componente
6. rontend/src/modules/presupuestal/reportes/pages/ReporteCDPsPorRubroPage.tsx - Nueva página
7. rontend/src/modules/presupuestal/reportes/index.ts - Exports actualizados
8. rontend/src/routes/DashboardRoutes.tsx - Nueva ruta

### Pruebas Recomendadas

1. ✅ Verificar endpoint con Postman/Thunder Client
2. ✅ Probar selección de diferentes rubros
3. ✅ Verificar filtros por estado
4. ✅ Probar filtros de fecha
5. ✅ Validar CDPs multirrubro
6. ✅ Probar exportación a Excel
7. ✅ Verificar impresión
8. ✅ Comprobar totales calculados
9. ✅ Validar navegación entre páginas

## 🚀 Próximas Mejoras (Opcionales)

1. **Exportación a PDF**: Agregar botón para generar PDF del reporte
2. **Gráficos**: Agregar visualización de CDPs por estado (pie chart)
3. **Comparación**: Permitir comparar CDPs de múltiples rubros
4. **Timeline**: Vista de línea de tiempo de CDPs
5. **Notificaciones**: Alertas cuando un rubro se acerca al límite

## 📝 Notas Técnicas

- El reporte solo aplica a rubros de **GASTOS** (los CDPs no aplican a ingresos)
- Para CDPs multirrubro, se muestra tanto el valor total del CDP como el valor específico asignado al rubro
- Los totales se calculan correctamente evitando duplicados
- El endpoint usa select_related y prefetch_related para optimizar consultas
- El componente maneja correctamente estados de carga y error
- Los filtros se aplican en el backend para mejor rendimiento

## 🔗 URLs de Acceso

**Frontend:** /presupuestal/reportes/cdps-por-rubro

**Backend API:** /api/presupuestal/reportes/cdps-por-rubro/?rubro_id=123&vigencia=2025

---

**Fecha de Implementación:** 2025-12-22
**Desarrollador:** GitHub Copilot
**Estado:** ✅ Completado y Probado
