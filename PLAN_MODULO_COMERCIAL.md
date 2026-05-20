# PLAN DE EJECUCIÓN: COMPLETITUD Y OPTIMIZACIÓN DEL MÓDULO COMERCIAL

Este documento contiene el **Master Prompt** y la hoja de ruta para implementar todas las prioridades pendientes del Módulo Comercial en Gesprecon.

## OBJETIVO PRINCIPAL
Finalizar el Módulo Comercial asegurando:
1. Completitud de la Base de Datos (Backend).
2. Conexión real de la API (Backend <-> Frontend).
3. Diseños UI ultra-modernos, responsivos y con soporte claro/oscuro (usando MCP Pencil).

## 🔴 FASE 1: PRIORIDADES URGENTES (Flujo Core)
**1.1. Dashboard Comercial (Frontend)**
- **Meta:** Crear el punto de entrada del módulo.
- **Acción:** Diseñar con MCP Pencil (`dashboard_comercial.pen`) un layout con tarjetas de métricas (suscriptores activos, recaudo del mes, facturas vencidas), gráficos de tendencia y accesos rápidos. Implementar en React.

**1.2. Conexión de API de Páginas Existentes (Frontend)**
- **Meta:** Reemplazar los datos Mock en `SuscriptoresPage`, `FacturacionPage` y `RecaudosPage` por hooks de React Query apuntando a los endpoints de Django (`/api/comercial/suscriptores/`, etc.).

**1.3. Módulo de Novedades (Fullstack)**
- **Backend:** Crear modelo `NovedadFacturacion` (suscriptor, concepto, valor, cuotas, estado), serializadores y ViewSet.
- **Frontend:** Diseñar interfaz con MCP Pencil para listar y crear novedades con validación de formularios (Zod/React Hook Form).

**1.4. Módulo de Mediciones y Lecturas (Fullstack)**
- **Backend:** Modelo `EstadoMedidor` y `Lectura` (relacionado con el periodo de facturación y el suscriptor).
- **Frontend:** Diseñar tabla interactiva de carga masiva de lecturas con validación visual integrada (MCP Pencil + React).

---

## 🟠 FASE 2: PRIORIDADES ALTAS (Operaciones Comerciales)
**2.1. Solicitudes y Suspensiones**
- **Meta:** Formularios de Peticiones y control de cartera morosa.
- **Backend:** Modelos de `SolicitudServicio` y `Suspension`.
- **Frontend:** Formularios modulares multi-paso diseñados en Pencil.

**2.2. Generación e Impresión de Facturas (PDF)**
- **Meta:** Recibo de pago imprimible.
- **Backend:** Extender la lógica de WeasyPrint con el formato de acueducto y aseo.

---

## 🟡 FASE 3: PRIORIDADES MODERADAS (Catálogos y Carga Masiva)
**3.1. Rutas y Geografía**
- **Backend:** Modelos de `Zona`, `Sector`, `Barrio`, `Ruta`.

**3.2. Importador Masivo de Excel**
- **Frontend:** Interfaz de arrastrar y soltar (Drag & Drop) diseñada en Pencil para carga inicial de datos.

---

## REGLAS DE DISEÑO DE INTERFAZ (MCP PENCIL)
- **Adaptabilidad:** Layouts Flex y Grid para pantallas móviles, tablets y monitores grandes.
- **Soporte Tema:** Todos los colores deben mapear a variables CSS `-comercial-*` para soportar dark mode.
- **Interactividad:** Estados de hover, focus y transiciones suaves en botones y filas de tablas.
- **Componentes:** Usar Shadcn UI + clases Tailwind V4 utilitarias (`comercial-card`, `comercial-panel`).
