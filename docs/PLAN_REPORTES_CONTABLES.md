# Plan de Implementación: Reportes Contables del Módulo de Contabilidad

## Gesprecon — Módulo Contable: Generación Automática de Reportes para Plataformas de Control

**Fecha:** Febrero 2026  
**Versión:** 1.0  
**Alcance:** Exclusivamente módulo contable  
**Normativa base:** Resolución 138/2025 (CGN), Decreto 1693/2023, Resolución 356/2022, Ley 142/1994

---

## Índice

1. [Visión General](#1-visión-general)
2. [Plataforma 1: CHIP — Categoría ICPC](#2-plataforma-1-chip--categoría-icpc)
3. [Plataforma 2: CHIP — Categoría BDME](#3-plataforma-2-chip--categoría-bdme)
4. [Plataforma 3: CHIP — Categoría ECIC](#4-plataforma-3-chip--categoría-ecic)
5. [Plataforma 4: CHIP — Categoría CUIPO](#5-plataforma-4-chip--categoría-cuipo)
6. [Plataforma 5: SIA Contralorías](#6-plataforma-5-sia-contralorías)
7. [Plataforma 6: SUI — Superservicios](#7-plataforma-6-sui--superservicios)
8. [Plataforma 7: Publicación Web](#8-plataforma-7-publicación-web)
9. [Arquitectura Técnica de Exportación](#9-arquitectura-técnica-de-exportación)
10. [Plan de Fases y Cronograma](#10-plan-de-fases-y-cronograma)
11. [Dependencias del Módulo Contable](#11-dependencias-del-módulo-contable)

---

## 1. Visión General

Una entidad pública prestadora de servicios públicos domiciliarios debe generar y presentar reportes contables ante **6 plataformas distintas**, cada una con formatos, periodicidad y normativa diferente.

### Mapa de Reportes

```
MÓDULO CONTABLE (Gesprecon)
│
├── 📊 CHIP (Contaduría General de la Nación)
│   ├── ICPC — Saldos, Movimientos, Operaciones Recíprocas  (Trimestral)
│   ├── BDME — Deudores Morosos del Estado                   (Semestral)
│   ├── ECIC — Evaluación Control Interno Contable           (Anual)
│   └── CUIPO — Presupuesto Ordinario (*)                    (Trimestral)
│
├── 🏛️ SIA Contralorías (Contraloría Territorial)
│   ├── F01 — Catálogo de Cuentas (Balance CGN)
│   ├── F02A/B — Caja Menor / Gastos de Caja
│   ├── F03 — Cuentas Bancarias
│   ├── F06A — Relación de Ingresos
│   └── F07/F08 — Ejecución Presupuestal / Modificaciones (*)
│
├── 📡 SUI (Superintendencia de Servicios Públicos)
│   ├── Estados Financieros XBRL por servicio (Anual)
│   ├── IFE — Informe Financiero Especial (Trimestral)
│   ├── FC01 — Gastos operativos por servicio
│   ├── FC03 — Cuentas por cobrar con deterioro
│   ├── FC04 — Subsidios y Contribuciones
│   ├── FC09 — Detalle costo de ventas
│   └── FC15 — Variables cálculo IUS
│
├── 🌐 Publicación Web (Ciudadanía)
│   ├── Estado de Situación Financiera     (Trimestral)
│   ├── Estado de Resultados               (Trimestral)
│   ├── Notas a los EE.FF.                 (Trimestral)
│   ├── Estado Cambios en el Patrimonio    (Anual)
│   ├── Estado de Flujos de Efectivo       (Anual)
│   └── Notas con estructura uniforme      (Anual, desde 2025)
│
└── (*) CUIPO y F07/F08 son mayormente presupuestales,
    pero requieren datos contables para conciliación.
```

---

## 2. Plataforma 1: CHIP — Categoría ICPC

### 2.1 Descripción
La **Información Contable Pública Convergencia (ICPC)** es la categoría principal de reporte contable ante la CGN. Se reporta a través del aplicativo **CHIP Local** mediante archivos planos delimitados por tabulaciones (.txt).

### 2.2 Normativa
- **Resolución 138 de 2025** (CGN) — Vigente, deroga Res. 411/2023 y 038/2024
- **Resolución 533 de 2015** — Marco normativo para entidades bajo convergencia

### 2.3 Formularios

#### 2.3.1 CGN2015_001_SALDOS_Y_MOVIMIENTOS_CONVERGENCIA

**Propósito:** Reportar saldos y movimientos contables por cuenta del catálogo CGN.

**Periodicidad:** Trimestral (acumulativo)

**Plazos:**
| Corte | Plazo máximo |
|-------|-------------|
| 31 Marzo | 30 Abril |
| 30 Junio | 31 Julio |
| 30 Septiembre | 31 Octubre |
| 31 Diciembre | 15 Febrero (año siguiente) |

**Formato del archivo plano:**
```
Tipo: Texto delimitado por tabulaciones (.txt)
Codificación: ANSI
Separador decimal: Punto (.)
Sin separador de miles
Valores vacíos numéricos: 0
```

**Estructura registros:**
```
Tipo "S" = Registro de cabecera (encabezamiento)
Tipo "D" = Registro de detalle (datos)
```

**Campos del formulario:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `CODIGO` | Texto | Código contable CGN (separado por puntos, ej: 1.1.05.01) |
| 2 | `DESCRIPCION` | Texto | Nombre de la cuenta según catálogo CGN |
| 3 | `SALDO_INICIAL` | Decimal | Saldo al inicio del período |
| 4 | `MOVIMIENTO_DEBITO` | Decimal | Total movimientos al débito en el período |
| 5 | `MOVIMIENTO_CREDITO` | Decimal | Total movimientos al crédito en el período |
| 6 | `SALDO_FINAL` | Decimal | Saldo al cierre del período |
| 7 | `SALDO_FINAL_CORRIENTE` | Decimal | Porción corriente del saldo final |
| 8 | `SALDO_FINAL_NO_CORRIENTE` | Decimal | Porción no corriente del saldo final |

**Validaciones del CHIP:**
- `SALDO_FINAL = SALDO_INICIAL + MOVIMIENTO_DEBITO - MOVIMIENTO_CREDITO` (para cuentas de naturaleza débito)
- `SALDO_FINAL = SALDO_INICIAL - MOVIMIENTO_DEBITO + MOVIMIENTO_CREDITO` (para cuentas de naturaleza crédito)
- `SALDO_FINAL = SALDO_FINAL_CORRIENTE + SALDO_FINAL_NO_CORRIENTE`
- El saldo final del trimestre anterior debe coincidir con el saldo inicial del trimestre actual
- Los códigos deben corresponder al Catálogo General de Cuentas (CGC) vigente

**Datos fuente en Gesprecon:**
- Modelo `LibroMayor` → saldos por cuenta y período
- Modelo `AsientoContable` → movimientos débito/crédito
- Catálogo de cuentas → códigos CGN

---

#### 2.3.2 CGN2015_002_OPERACIONES_RECIPROCAS_CONVERGENCIA

**Propósito:** Reportar transacciones entre entidades públicas para permitir la consolidación y eliminación de operaciones reciprocas.

**Periodicidad:** Trimestral (mismos plazos que saldos y movimientos)

**Campos del formulario:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `CODIGO_REGLA` | Texto | Número de la regla de eliminación |
| 2 | `DESCRIPCION_REGLA` | Texto | Descripción de la regla de eliminación |
| 3 | `CUENTA_FUENTE` | Texto | Código de la cuenta en la entidad reportante |
| 4 | `CUENTA_DESTINO` | Texto | Código contable de la contrapartida |
| 5 | `CODIGO_ENTIDAD_RECIPROCA` | Texto | Código CGN de la entidad con la que se tiene operación |
| 6 | `NOMBRE_ENTIDAD_RECIPROCA` | Texto | Nombre de la entidad recíproca |
| 7 | `VALOR_REPORTADO` | Decimal | Valor de la operación recíproca |

**Datos fuente en Gesprecon:**
- Modelo `AsientoContable`/`ComprobanteContable` → Filtrado por contraparte pública
- Requiere un **catálogo de entidades públicas** con códigos CGN
- Requiere **reglas de eliminación** parametrizables

---

#### 2.3.3 CGN2016C01_VARIACIONES_TRIMESTRALES_SIGNIFICATIVAS

**Propósito:** Explicar variaciones significativas (>10% o >$500M) en saldos contables entre trimestres.

**Periodicidad:** Trimestral

**Campos del formulario:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `CODIGO_CUENTA` | Texto | Código CGN de la cuenta |
| 2 | `DESCRIPCION_CUENTA` | Texto | Nombre de la cuenta |
| 3 | `SALDO_TRIMESTRE_ANTERIOR` | Decimal | Saldo al cierre del trimestre anterior |
| 4 | `SALDO_TRIMESTRE_ACTUAL` | Decimal | Saldo al cierre del trimestre actual |
| 5 | `VARIACION_ABSOLUTA` | Decimal | Diferencia absoluta |
| 6 | `VARIACION_PORCENTUAL` | Porcentaje | Porcentaje de variación |
| 7 | `EXPLICACION` | Texto | Justificación de la variación significativa |

**Lógica de detección automática:**
```
SI (|VARIACION_PORCENTUAL| > 10%) O (|VARIACION_ABSOLUTA| > 500,000,000):
    → Incluir la cuenta y solicitar explicación al usuario
```

---

#### 2.3.4 CGN2025_005_CAMBIOS_RELEVANTES_ESTADISTICAS_GFP (Nuevo 2025)

**Propósito:** Reportar cambios relevantes en estadísticas de gestión financiera pública.

**Periodicidad:** Trimestral (desde 2do trimestre 2025)

**Nota:** Este es un formulario nuevo introducido por la Resolución 138/2025. La estructura detallada se obtiene del protocolo de importación del CHIP Local.

---

#### 2.3.5 Estados Financieros con Notas (PDF)

**Propósito:** Juego completo de estados financieros anuales en PDF.

**Periodicidad:** Anual — Plazo: 28 de febrero del año siguiente

**Contenido del PDF:**
1. Estado de Situación Financiera (Balance General)
2. Estado de Resultados
3. Estado de Cambios en el Patrimonio
4. Estado de Flujos de Efectivo
5. Estado de Actividad Financiera, Económica, Social y Ambiental
6. **Notas con estructura uniforme** (Plantilla CGN — Resolución 138/2025)

**Estructura de las Notas (según plantilla CGN):**
```
NOTA 1.  ENTIDAD REPORTANTE
NOTA 2.  BASES DE PREPARACIÓN
NOTA 3.  PRINCIPALES POLÍTICAS CONTABLES
NOTA 4.  JUICIOS Y ESTIMACIONES CONTABLES
NOTA 5.  EFECTIVO Y EQUIVALENTE AL EFECTIVO
NOTA 6.  INVERSIONES E INSTRUMENTOS DERIVADOS
NOTA 7.  CUENTAS POR COBRAR
NOTA 8.  PRÉSTAMOS POR COBRAR
NOTA 9.  INVENTARIOS
NOTA 10. PROPIEDADES, PLANTA Y EQUIPO
NOTA 11. BIENES DE USO PÚBLICO E HISTÓRICOS Y CULTURALES
NOTA 12. ACTIVOS INTANGIBLES
NOTA 13. OTROS ACTIVOS
NOTA 14. EMISIÓN Y COLOCACIÓN DE TÍTULOS DE DEUDA
NOTA 15. PRÉSTAMOS POR PAGAR
NOTA 16. CUENTAS POR PAGAR
NOTA 17. BENEFICIOS A LOS EMPLEADOS
NOTA 18. PROVISIONES
NOTA 19. OTROS PASIVOS
NOTA 20. PATRIMONIO
NOTA 21. INGRESOS
NOTA 22. GASTOS
NOTA 23. COSTOS
NOTA 24. CUENTAS DE ORDEN
NOTA 25. HECHOS OCURRIDOS DESPUÉS DEL PERÍODO CONTABLE
NOTA 26. OTRA INFORMACIÓN RELEVANTE
```

**Formato obligatorio:**
- PDF habilitado para búsqueda de texto (NO imagen)
- Firmado por el representante legal y el contador público
- Comparativo con el período anterior

---

### 2.4 Implementación en Gesprecon

#### Backend — Servicios necesarios:

```python
# Nuevo servicio: apps/contabilidad/domain/services/chip_export_service.py

class ChipExportService:
    """Genera archivos planos para importación al CHIP Local"""
    
    def generar_saldos_movimientos(empresa, periodo) -> bytes:
        """CGN2015_001 — Archivo plano .txt delimitado por tabs"""
        
    def generar_operaciones_reciprocas(empresa, periodo) -> bytes:
        """CGN2015_002 — Archivo plano .txt"""
        
    def generar_variaciones_significativas(empresa, periodo) -> dict:
        """CGN2016C01 — Detecta variaciones >10% o >$500M"""
        
    def generar_estados_financieros_pdf(empresa, vigencia) -> bytes:
        """Juego completo de EE.FF. con notas (PDF)"""
```

#### Modelos adicionales necesarios:

```python
# Catálogo de entidades públicas para operaciones recíprocas
class EntidadPublicaCGN(models.Model):
    codigo_cgn = CharField(max_length=20, unique=True)
    nombre = CharField(max_length=200)
    nit = CharField(max_length=20)
    activa = BooleanField(default=True)

# Reglas de eliminación para reciprocas
class ReglaEliminacionReciproca(models.Model):
    codigo_regla = CharField(max_length=10)
    descripcion = CharField(max_length=200)
    cuenta_fuente = CharField(max_length=20)
    cuenta_destino = CharField(max_length=20)
    
# Registro de operaciones recíprocas en comprobantes
class OperacionReciproca(models.Model):
    comprobante = ForeignKey(ComprobanteContable)
    asiento = ForeignKey(AsientoContable)
    entidad_reciproca = ForeignKey(EntidadPublicaCGN)
    valor = DecimalField(max_digits=18, decimal_places=2)
```

---

## 3. Plataforma 2: CHIP — Categoría BDME

### 3.1 Descripción
El **Boletín de Deudores Morosos del Estado (BDME)** consolida la relación de personas naturales y jurídicas con deudas pendientes ante entidades públicas.

### 3.2 Normativa
- **Ley 901 de 2004** (modifica Ley 716/2001)
- **Ley 1066 de 2006**

### 3.3 Criterios de Inclusión

Un deudor se incluye cuando:
- La deuda es con una entidad pública
- La cuantía supera **5 SMMLV** (incluyendo intereses, comisiones, sanciones)
- La mora es superior a **6 meses**
- O ha incumplido un **acuerdo de pago**

### 3.4 Formularios

#### CGN2009_BDME_REPORTE_SEMESTRAL

**Periodicidad:** Semestral

**Plazos:**
| Corte | Plazo |
|-------|-------|
| 31 Mayo | Primeros 10 días de Junio |
| 30 Noviembre | Primeros 10 días de Diciembre |

**Campos:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `CONDICION_DEUDOR` | Texto | Natural/Jurídica |
| 2 | `NATURALEZA_DEUDOR` | Texto | Pública/Privada |
| 3 | `TIPO_IDENTIFICACION` | Texto | CC, NIT, CE, etc. |
| 4 | `NUMERO_IDENTIFICACION` | Texto | Número del documento |
| 5 | `NOMBRE_RAZON_SOCIAL` | Texto | Nombre completo o razón social |
| 6 | `NUMERO_OBLIGACION` | Texto | Identificador de la obligación |
| 7 | `VALOR_OBLIGACION` | Decimal | Valor total (>5 SMMLV) con intereses |
| 8 | `ESTADO_DEUDA` | Texto | Vigente/En acuerdo/Incumplido |
| 9 | `FECHA_VENCIMIENTO` | Fecha | Fecha en que se generó la mora |
| 10 | `CODIGO_ENTIDAD` | Texto | Código CGN de la entidad reportante |

#### CGN2009_BDME_RETIROS
Para remover deudores que han pagado o suscrito acuerdo de pago.

#### CGN2009_BDME_CANCELACION_ACUERDOS_DE_PAGO
Para reportar acuerdos de pago incumplidos.

#### CGN2011_BDME_ACTUALIZACION
Para actualizar el estado de las deudas.

### 3.5 Datos fuente en Gesprecon

- Modelo `CuentaPorCobrar` → identificar deudas vencidas > 6 meses y > 5 SMMLV
- Modelo `Beneficiario` (módulo beneficiarios) → datos del tercero
- Se requiere calcular el SMMLV vigente dinámicamente

### 3.6 Implementación

```python
class BDMEExportService:
    """Genera reportes BDME para CHIP"""
    
    def generar_reporte_semestral(empresa, fecha_corte) -> bytes:
        """Identifica automáticamente deudores morosos"""
        
    def generar_retiros(empresa, deudores_ids) -> bytes:
        """Genera archivo de retiros"""
        
    def generar_cancelacion_acuerdos(empresa, acuerdos_ids) -> bytes:
        """Genera archivo de cancelaciones de acuerdos"""
```

---

## 4. Plataforma 3: CHIP — Categoría ECIC

### 4.1 Descripción
La **Evaluación de Control Interno Contable (ECIC)** mide la efectividad del control interno en el proceso contable.

### 4.2 Normativa
- **Resolución 193 de 2016** (CGN) — Procedimiento ECIC
- **Resolución 347 de 2025** — Nuevo procedimiento PCIC (aplicable desde 2026)

### 4.3 Formulario: CGN2016_EVALUACIÓN_CONTROL_INTERNO_CONTABLE

**Periodicidad:** Anual — Corte 31 Dic, plazo 28 Feb

**Estructura del formulario:**

#### Sección 1: Elementos del Marco Normativo (Cuantitativa)
~32 preguntas con valoración:

| Aspecto evaluado | Ponderación |
|-----------------|-------------|
| Existencia del control | 30% |
| Efectividad del control | 70% |

**Opciones de respuesta:** SI / PARCIALMENTE / NO

**Categorías evaluadas:**
1. **Políticas Contables** (ej: ¿Existen políticas contables formalmente adoptadas?)
2. **Etapas del Proceso Contable** (ej: ¿Se realiza depuración de cuentas periódicamente?)
3. **Rendición de Cuentas** (ej: ¿Se publican estados financieros oportunamente?)
4. **Gestión del Riesgo Contable** (ej: ¿Se identifican y evalúan riesgos?)

#### Sección 2: Valoración Cualitativa
- Fortalezas del proceso contable
- Debilidades identificadas
- Avances y mejoras implementadas
- Recomendaciones

### 4.4 Implementación

**Nota:** Este formulario es mayormente **manual/asistido** — no se genera automáticamente de la data contable, sino que es una evaluación de cumplimiento. El módulo contable puede:

1. **Pre-llenar** respuestas basándose en la existencia de datos (ej: si hay políticas registradas → respuesta "SÍ")
2. **Calcular** la calificación automáticamente según las ponderaciones
3. **Generar** el archivo plano para CHIP

```python
class ECICService:
    """Evaluación de Control Interno Contable"""
    
    def obtener_preguntas_ecic() -> list:
        """Retorna el cuestionario con 32 preguntas"""
        
    def calcular_calificacion(respuestas) -> dict:
        """Calcula puntaje con ponderaciones 30%/70%"""
        
    def generar_reporte_chip(empresa, vigencia, respuestas) -> bytes:
        """Genera archivo plano para CHIP"""
```

---

## 5. Plataforma 4: CHIP — Categoría CUIPO

### 5.1 Descripción
La **Categoría Única de Información del Presupuesto Ordinario (CUIPO)** reporta la programación y ejecución del presupuesto ordinario.

### 5.2 Nota: Módulo Presupuestal con dato contable

⚠️ **CUIPO es primariamente un reporte presupuestal**, pero requiere datos contables para:
- Conciliación presupuesto vs. contabilidad
- Verificación de registros de ejecución
- Datos de operaciones con terceros recíprocos

### 5.3 Formularios (con componente contable)

| Formulario | Descripción | Periodicidad |
|-----------|------------|--------------|
| `A_PROGRAMACION_DE_INGRESOS` | Estimaciones de ingresos | Trimestral |
| `B_EJECUCION_DE_INGRESOS` | Ejecución presupuestal de ingresos | Trimestral |
| `C_PROGRAMACION_DE_GASTOS` | Programación de gastos | Trimestral |
| `D_EJECUCION_DE_GASTOS` | Ejecución presupuestal de gastos | Trimestral |
| `E_ID_SECCIONES_PRESUPUESTALES` | Secciones presupuestales adicionales | Trimestral |

**Formato:** Texto delimitado por tabulaciones (.txt) para CHIP Local

### 5.4 Rol del módulo contable

El módulo contable debe proveer un **endpoint de conciliación** que permita:

```python
class ConciliacionPresupuestoContableService:
    """Conciliación entre datos presupuestales y contables"""
    
    def conciliar_ingresos(empresa, periodo) -> dict:
        """Compara ejecución de ingresos presupuestales vs. registros contables"""
        
    def conciliar_gastos(empresa, periodo) -> dict:
        """Compara ejecución de gastos presupuestales vs. registros contables"""
        
    def generar_informe_diferencias(empresa, periodo) -> dict:
        """Identifica diferencias para ajuste"""
```

---

## 6. Plataforma 5: SIA Contralorías

### 6.1 Descripción
El **Sistema Integral de Auditoría (SIA Contralorías)** es la plataforma para rendición de cuentas anuales ante la Contraloría territorial.

### 6.2 Normativa
- Varía según la Contraloría Departamental/Municipal
- Resoluciones reglamentarias de cada Contraloría

### 6.3 Formato General de Archivos CSV

```
Tipo: CSV (valores separados por coma)
Extensión: .csv
Nomenclatura: Formato_aaaamm_ididid.csv
   → aaaamm = vigencia (año y mes)
   → ididid = identificador del formato
Sin espacios en el nombre del archivo
Tamaño máximo: 2,000 - 5,000 KB
Configuración regional: Fecha aaaa/MM/dd
```

**Tipos de datos aceptados:**

| Tipo | Código | Descripción | Vacío se reemplaza por |
|------|--------|-------------|----------------------|
| Numérico entero | N | Hasta 15 dígitos, sin decimales | 0 |
| Numérico decimal | D | Hasta 15+4 dígitos (punto decimal) | 0 |
| Fecha | F | Formato AAAA/MM/DD | ND |
| Porcentaje | J | Rango 0-10000.0000, sin símbolo % | 0 |
| Código gastos | G | Código de cuenta presupuestal gastos | — |
| Texto | T | Alfanumérico | — |

### 6.4 Formularios con Componente Contable

#### F01_AGR — Catálogo de Cuentas / Balance General

**Propósito:** Reportar el balance general siguiendo la estructura del catálogo CGN.

**Periodicidad:** Anual consolidada (corte 31 de Diciembre)

**Archivos soporte requeridos (adjuntos):**
- Balance General Comparativo
- Estado de Actividad Financiera, Económica y Social (comparativo)
- Estado de Cambios en el Patrimonio
- Estado de Tesorería
- Notas explicativas y anexos contables

**Campos CSV:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `CODIGO_CUENTA` | T | Código contable CGN |
| 2 | `DESCRIPCION` | T | Nombre de la cuenta |
| 3 | `SALDO_VIGENCIA_ANTERIOR` | D | Saldo al cierre del año anterior |
| 4 | `MOVIMIENTO_DEBITO` | D | Total débitos del año |
| 5 | `MOVIMIENTO_CREDITO` | D | Total créditos del año |
| 6 | `SALDO_VIGENCIA_ACTUAL` | D | Saldo al cierre del año actual |

**Datos fuente:** `LibroMayor` + `CatalogoContable`

---

#### F02A_AGR — Resumen Caja Menor

**Campos CSV:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `NUMERO_CAJA_MENOR` | N | Identificador de la caja menor |
| 2 | `TOTAL_INGRESOS` | D | Ingresos recibidos |
| 3 | `TOTAL_GASTOS` | D | Gastos ejecutados |
| 4 | `SALDO_EFECTIVO` | D | Saldo en caja |

---

#### F02B_AGR — Relación de Gastos de Caja

**Campos CSV:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `NUMERO_CAJA` | N | ID de la caja menor |
| 2 | `NOMBRE_GASTO` | T | Categoría (COMPRA EQUIPOS, MATERIALES, SERVICIOS, etc.) |
| 3 | `VALOR_EJECUTADO` | D | Valor del gasto realizado |
| 4 | `VALOR_AUTORIZADO` | D | Valor autorizado/presupuestado |

---

#### F03_AGR — Cuentas Bancarias

**Campos CSV:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `BANCO` | T | Nombre del banco/entidad financiera |
| 2 | `CODIGO_CONTABLE` | T | Código contable de la cuenta en libros |
| 3 | `NUMERO_CUENTA` | T | Número de cuenta bancaria |
| 4 | `DESTINACION` | T | Propósito de la cuenta |

**Datos fuente:** `LibroAuxiliarBancos` + configuración bancaria

---

#### F06A — Relación de Ingresos (Contable)

**Campos CSV:**

| # | Campo | Tipo | Descripción |
|---|-------|------|-------------|
| 1 | `CODIGO_CONCEPTO` | T | Código de ingreso |
| 2 | `DESCRIPCION` | T | Descripción del concepto de ingreso |
| 3 | `PRESUPUESTO_INICIAL` | D | Presupuesto inicial aprobado |
| 4 | `PRESUPUESTO_DEFINITIVO` | D | Presupuesto con modificaciones |
| 5 | `RECAUDO` | D | Valor efectivamente recaudado |
| 6 | `PORCENTAJE_EJECUCION` | J | % de ejecución |

---

### 6.5 Implementación

```python
class SIAContraloriasExportService:
    """Genera archivos CSV para SIA Contralorías"""
    
    def generar_f01_catalogo_cuentas(empresa, vigencia) -> bytes:
        """F01 — Balance General formato CGN"""
        
    def generar_f02a_caja_menor(empresa, vigencia) -> bytes:
        """F02A — Resumen cajas menores"""
        
    def generar_f02b_gastos_caja(empresa, vigencia) -> bytes:
        """F02B — Detalle gastos de caja"""
        
    def generar_f03_cuentas_bancarias(empresa, vigencia) -> bytes:
        """F03 — Relación de cuentas bancarias"""
        
    def generar_f06a_ingresos(empresa, vigencia) -> bytes:
        """F06A — Relación de ingresos"""
        
    def generar_paquete_completo(empresa, vigencia) -> dict:
        """Genera todos los formularios contables para SIA"""
```

---

## 7. Plataforma 6: SUI — Superservicios

### 7.1 Descripción
El **Sistema Único de Información (SUI)** de la Superintendencia de Servicios Públicos Domiciliarios exige reportes financieros detallados, especialmente para empresas que prestan acueducto, alcantarillado y/o aseo.

### 7.2 Normativa
- **Ley 142 de 1994** — Régimen de servicios públicos domiciliarios
- **Resolución SSPD 20161300013475** — Reporte en formato XBRL
- **Resolución SSPD 20231000215345** — Requisitos mínimos calidad información financiera
- **Resolución SSPD 20201000055775** — IFE trimestral
- **Resolución 414 de 2014 (CGN)** — Marco contable aplicable

### 7.3 Requisito Fundamental: Contabilidad Separada por Servicio

> **Ley 142/1994:** Las empresas con objeto social múltiple deben llevar **contabilidad separada** para cada servicio que prestan.

Para Gesprecon esto significa implementar la separación contable por:
- 💧 **Acueducto**
- 🚿 **Alcantarillado**  
- 🗑️ **Aseo**
- 🏢 **Administración** (gastos compartidos)

### 7.4 Reportes XBRL Anuales

**Formato:** XBRL (eXtensible Business Reporting Language)
**Herramienta:** XBRL Express (gratuita de Superservicios)
**Taxonomía:** Varía según grupo contable (Grupo 1, 2, 3, Res. 414/2014)

**Contenido del archivo XBRL:**

```
ARCHIVO 1: Instancia XBRL
├── Estado de Situación Financiera (por servicio)
├── Estado de Resultados Integral (por servicio)
├── Estado de Flujos de Efectivo (por servicio)
├── Estado de Cambios en el Patrimonio (por servicio)
├── Notas y Revelaciones
└── Cifras redondeadas, totales coherentes

ARCHIVO 2: PDF firmado
├── Los 4 estados financieros firmados
│   (Rep. Legal + Contador + Revisor Fiscal)
├── Comparativo con período anterior
├── Notas a los Estados Financieros
├── Acta de Aprobación
└── Dictamen del Revisor Fiscal (si aplica)
```

### 7.5 Formularios Específicos SUI

#### FC01 — Gastos Operativos y Administrativos por Servicio

| # | Campo | Descripción |
|---|-------|-------------|
| 1 | `SERVICIO` | Acueducto / Alcantarillado / Aseo |
| 2 | `CONCEPTO_GASTO` | Categoría del gasto |
| 3 | `GASTO_OPERATIVO` | Valor gasto operacional |
| 4 | `GASTO_ADMINISTRATIVO` | Valor gasto administrativo |
| 5 | `TOTAL` | Total del concepto |

#### FC03 — Cuentas por Cobrar con Deterioro

| # | Campo | Descripción |
|---|-------|-------------|
| 1 | `SERVICIO` | Acueducto / Alcantarillado / Aseo |
| 2 | `ANTIGUEDAD` | Rango de antigüedad |
| 3 | `VALOR_CARTERA` | Valor bruto de la cartera |
| 4 | `DETERIORO` | Provisión por deterioro |
| 5 | `VALOR_NETO` | Valor neto de cartera |

#### FC04 — Subsidios y Contribuciones

| # | Campo | Descripción |
|---|-------|-------------|
| 1 | `SERVICIO` | Acueducto / Alcantarillado / Aseo |
| 2 | `ESTRATO` | Estrato socioeconómico |
| 3 | `SUBSIDIO_OTORGADO` | Valor de subsidio entregado |
| 4 | `CONTRIBUCION_RECAUDADA` | Valor de contribución cobrada |
| 5 | `DIFERENCIA` | Balance subsidio vs. contribución |

#### FC09 — Detalle Costo de Ventas

| # | Campo | Descripción |
|---|-------|-------------|
| 1 | `SERVICIO` | Acueducto / Alcantarillado / Aseo |
| 2 | `COMPONENTE_COSTO` | Componente del costo |
| 3 | `VALOR` | Valor del componente |

#### FC15 — Variables para Cálculo IUS

| # | Campo | Descripción |
|---|-------|-------------|
| 1 | `VARIABLE` | Variable del indicador |
| 2 | `VALOR` | Valor de la variable |
| 3 | `PERIODO` | Período de reporte |

### 7.6 IFE — Informe Financiero Especial (Trimestral)

**Periodicidad:** Trimestral
**Formato:** XBRL (taxonomía específica por servicio)

**Contenido por servicio:**
1. Estado de Situación Financiera (comparativo)
2. Estado de Resultados Integral (comparativo)

### 7.7 Implementación

```python
class SUIExportService:
    """Genera reportes para el SUI de Superservicios"""
    
    def generar_xbrl_anual(empresa, servicio, vigencia) -> bytes:
        """Genera instancia XBRL por servicio"""
        
    def generar_ife_trimestral(empresa, servicio, trimestre) -> bytes:
        """Genera IFE trimestral en XBRL"""
        
    def generar_fc01(empresa, vigencia) -> bytes:
        """FC01 — Gastos operativos y administrativos"""
        
    def generar_fc03(empresa, vigencia) -> bytes:
        """FC03 — Cartera con deterioro"""
        
    def generar_fc04(empresa, vigencia) -> bytes:
        """FC04 — Subsidios y contribuciones"""
        
    def generar_fc09(empresa, vigencia) -> bytes:
        """FC09 — Costo de ventas por servicio"""
        
    def generar_fc15(empresa, vigencia) -> bytes:
        """FC15 — Variables IUS"""
        
    def generar_pdf_estados_financieros(empresa, servicio, vigencia) -> bytes:
        """PDF con estados financieros firmados"""
```

#### Modelo adicional necesario: Centro de Servicio

```python
class CentroServicio(models.Model):
    """Separación contable por servicio público"""
    SERVICIOS = [
        ('ACU', 'Acueducto'),
        ('ALC', 'Alcantarillado'),
        ('ASE', 'Aseo'),
        ('ADM', 'Administración'),
    ]
    empresa = ForeignKey(Empresa)
    codigo = CharField(max_length=3, choices=SERVICIOS)
    nombre = CharField(max_length=100)
    
class AsientoContable(models.Model):
    # ... campos existentes ...
    centro_servicio = ForeignKey(CentroServicio, null=True, blank=True)
    # Permite separar contabilidad por servicio
```

---

## 8. Plataforma 7: Publicación Web

### 8.1 Descripción
Las entidades públicas deben publicar sus estados financieros en su **página web institucional** para control social.

### 8.2 Normativa
- **Resolución 356 de 2022** (CGN)
- **Resolución 138 de 2025** (CGN)

### 8.3 Contenido y Plazos

| Contenido | Periodicidad | Plazo publicación |
|-----------|-------------|-------------------|
| Estado de Situación Financiera | Trimestral | 2 meses después del corte |
| Estado de Resultados | Trimestral | 2 meses después del corte |
| Notas explicativas | Trimestral | 2 meses después del corte |
| Estado Cambios en el Patrimonio | Anual | 2 meses después del cierre |
| Estado de Flujos de Efectivo | Anual | 2 meses después del cierre |
| Estado de Actividad Financiera | Anual | 2 meses después del cierre |

### 8.4 Implementación

El módulo ya tiene componentes frontend para estos estados:
- `BalanceGeneral` ✅
- `EstadoResultados` ✅
- `EstadoCambiosPatrimonio` ✅
- `EstadoFlujosEfectivo` ✅

**Se necesita agregar:**
- Exportación a PDF con formato formal
- Generación automática con marca de tiempo y firmas digitales
- Endpoint público (sin autenticación) para consulta ciudadana

```python
class PublicacionWebService:
    """Genera informes financieros para publicación web"""
    
    def generar_estados_financieros_pdf(empresa, periodo) -> bytes:
        """PDF formal para publicación web"""
        
    def obtener_estados_financieros_publicos(empresa, periodo) -> dict:
        """Datos para endpoint público de consulta"""
```

---

## 9. Arquitectura Técnica de Exportación

### 9.1 Estructura de Servicios

```
apps/contabilidad/domain/services/
├── motor_contabilidad.py          ← YA EXISTE
├── libros_service.py              ← YA EXISTE
├── cierre_anual_service.py        ← YA EXISTE
├── informes_trimestrales_service.py ← YA EXISTE
├── xbrl_generator_service.py      ← YA EXISTE
├── configuracion_helper.py        ← YA EXISTE
│
├── exportacion/                   ← NUEVO PAQUETE
│   ├── __init__.py
│   ├── chip_icpc_service.py       ← Exportar saldos, reciprocas, variaciones
│   ├── chip_bdme_service.py       ← Exportar deudores morosos
│   ├── chip_ecic_service.py       ← Evaluación control interno
│   ├── cuipo_service.py           ← Conciliación presupuesto-contabilidad
│   ├── sia_contralorias_service.py ← Formularios F01-F08
│   ├── sui_export_service.py      ← XBRL y formularios FC
│   ├── estados_financieros_pdf.py ← Generación de PDFs
│   └── publicacion_web_service.py ← Endpoint público
│
├── utils/                         ← NUEVO PAQUETE
│   ├── formato_plano.py           ← Generador de formato .txt tab-delimited
│   ├── formato_csv.py             ← Generador de formato CSV para SIA
│   ├── xbrl_builder.py            ← Constructor de instancias XBRL
│   └── pdf_generator.py           ← Generador de PDFs con WeasyPrint/ReportLab
```

### 9.2 API REST (Endpoints)

```python
# apps/contabilidad/presentation/api/views/exportacion_views.py

# CHIP - ICPC
POST /api/contabilidad/exportar/chip/saldos-movimientos/
POST /api/contabilidad/exportar/chip/operaciones-reciprocas/
POST /api/contabilidad/exportar/chip/variaciones-significativas/

# CHIP - BDME
POST /api/contabilidad/exportar/chip/bdme/reporte-semestral/
POST /api/contabilidad/exportar/chip/bdme/retiros/

# CHIP - ECIC
GET  /api/contabilidad/exportar/chip/ecic/cuestionario/
POST /api/contabilidad/exportar/chip/ecic/generar/

# SIA Contralorías
POST /api/contabilidad/exportar/sia/f01-catalogo/
POST /api/contabilidad/exportar/sia/f02-caja-menor/
POST /api/contabilidad/exportar/sia/f03-cuentas-bancarias/
POST /api/contabilidad/exportar/sia/f06-ingresos/
POST /api/contabilidad/exportar/sia/paquete-completo/

# SUI
POST /api/contabilidad/exportar/sui/xbrl-anual/
POST /api/contabilidad/exportar/sui/ife-trimestral/
POST /api/contabilidad/exportar/sui/fc01/
POST /api/contabilidad/exportar/sui/fc03/
POST /api/contabilidad/exportar/sui/fc04/
POST /api/contabilidad/exportar/sui/fc09/
POST /api/contabilidad/exportar/sui/fc15/

# Estados Financieros PDF
POST /api/contabilidad/exportar/estados-financieros/pdf/
GET  /api/contabilidad/publicacion/estados-financieros/  # Público
```

### 9.3 Frontend — Página de Exportación

Se necesita una nueva página: `ExportacionReportesPage`

```
ContabilidadDashboardPage (a reconstruir)
├── Panel de Estado de Reportes
│   ├── Calendario de plazos (próximos vencimientos)
│   ├── Estado de cada reporte (Pendiente/Generado/Enviado)
│   └── Alertas de vencimiento (amarillo <15 días, rojo <5 días)
│
├── Sección: CHIP
│   ├── Botón: Generar ICPC (Saldos y Movimientos)
│   ├── Botón: Generar Operaciones Recíprocas
│   ├── Botón: Generar Variaciones Significativas
│   ├── Botón: Generar BDME
│   └── Botón: Generar ECIC
│
├── Sección: SIA Contralorías
│   ├── Botón: Generar F01 (Balance)
│   ├── Botón: Generar F02 (Caja Menor)
│   ├── Botón: Generar F03 (Cuentas Bancarias)
│   ├── Botón: Generar F06 (Ingresos)
│   └── Botón: Generar Paquete Completo
│
├── Sección: SUI
│   ├── Botón: Generar XBRL Anual (por servicio)
│   ├── Botón: Generar IFE Trimestral
│   └── Botones: FC01, FC03, FC04, FC09, FC15
│
└── Sección: Publicación Web
    ├── Previsualización de Estados Financieros
    ├── Botón: Generar PDF
    └── Botón: Publicar en página web
```

---

## 10. Plan de Fases y Cronograma

### Fase 1: Infraestructura Base (2-3 semanas)
**Prioridad: ALTA**

| Tarea | Descripción | Estimación |
|-------|-------------|------------|
| 1.1 | Habilitar API contabilidad en `config/urls.py` (descomentar) | 1 hora |
| 1.2 | Verificar migraciones y sincronización con BD | 1 día |
| 1.3 | Crear paquete `exportacion/` y `utils/` | 1 día |
| 1.4 | Implementar `formato_plano.py` (generador .txt tab-delimited) | 2 días |
| 1.5 | Implementar `formato_csv.py` (generador CSV para SIA) | 2 días |
| 1.6 | Implementar `pdf_generator.py` (base con WeasyPrint/ReportLab) | 3 días |
| 1.7 | Crear modelos: `EntidadPublicaCGN`, `CentroServicio` | 2 días |

### Fase 2: CHIP — ICPC (3-4 semanas)
**Prioridad: CRÍTICA** — Es el reporte principal y más frecuente

| Tarea | Descripción | Estimación |
|-------|-------------|------------|
| 2.1 | Implementar `chip_icpc_service.py` — Saldos y Movimientos | 5 días |
| 2.2 | Implementar validaciones CGN (cuadratura, continuidad saldos) | 3 días |
| 2.3 | Implementar Operaciones Recíprocas + modelos auxiliares | 5 días |
| 2.4 | Implementar Variaciones Significativas (detección automática) | 3 días |
| 2.5 | Implementar generación de EE.FF. en PDF con notas estructura uniforme | 5 días |
| 2.6 | Crear ViewSets y endpoints | 2 días |
| 2.7 | Tests unitarios y de integración | 3 días |

### Fase 3: Estados Financieros y Publicación Web (2-3 semanas)
**Prioridad: ALTA**

| Tarea | Descripción | Estimación |
|-------|-------------|------------|
| 3.1 | Plantilla PDF formal para cada estado financiero | 5 días |
| 3.2 | Generación de notas con estructura uniforme CGN (26 notas) | 5 días |
| 3.3 | Endpoint público para consulta ciudadana | 2 días |
| 3.4 | Componente frontend para previsualización y descarga | 3 días |

### Fase 4: SIA Contralorías (2-3 semanas)
**Prioridad: MEDIA-ALTA** — Reporte anual

| Tarea | Descripción | Estimación |
|-------|-------------|------------|
| 4.1 | Implementar `sia_contralorias_service.py` | 3 días |
| 4.2 | F01 — Catálogo de cuentas / Balance | 3 días |
| 4.3 | F02A/B — Caja menor y gastos | 2 días |
| 4.4 | F03 — Cuentas bancarias | 1 día |
| 4.5 | F06A — Relación de ingresos | 2 días |
| 4.6 | Generación de paquete completo | 2 días |
| 4.7 | Tests y validaciones | 2 días |

### Fase 5: SUI — Reportes Financieros (4-6 semanas)
**Prioridad: CRÍTICA** (para empresas de servicios públicos)

| Tarea | Descripción | Estimación |
|-------|-------------|------------|
| 5.1 | Implementar modelo `CentroServicio` y migración | 3 días |
| 5.2 | Modificar `AsientoContable` para incluir `centro_servicio` | 2 días |
| 5.3 | Mejorar `xbrl_builder.py` (ya existe base) | 5 días |
| 5.4 | Implementar `sui_export_service.py` | 5 días |
| 5.5 | Generación XBRL anual por servicio | 5 días |
| 5.6 | IFE trimestral por servicio | 3 días |
| 5.7 | Formularios FC01, FC03, FC04, FC09, FC15 | 5 días |
| 5.8 | Tests y validación con XBRL Express | 5 días |

### Fase 6: BDME y ECIC (1-2 semanas)
**Prioridad: MEDIA**

| Tarea | Descripción | Estimación |
|-------|-------------|------------|
| 6.1 | Implementar detección automática de deudores morosos | 3 días |
| 6.2 | Implementar `chip_bdme_service.py` | 3 días |
| 6.3 | Implementar cuestionario ECIC con cálculo automático | 3 días |
| 6.4 | Tests | 2 días |

### Fase 7: Dashboard y Frontend (2-3 semanas)
**Prioridad: ALTA**

| Tarea | Descripción | Estimación |
|-------|-------------|------------|
| 7.1 | Reconstruir `ContabilidadDashboardPage` | 5 días |
| 7.2 | Crear `ExportacionReportesPage` | 5 días |
| 7.3 | Calendario de vencimientos con alertas | 3 días |
| 7.4 | Historial de reportes generados | 2 días |
| 7.5 | Integración y pruebas end-to-end | 3 días |

### Fase 8: CUIPO y Conciliación (1-2 semanas)
**Prioridad: MEDIA** — Componente de soporte al módulo presupuestal

| Tarea | Descripción | Estimación |
|-------|-------------|------------|
| 8.1 | Servicio de conciliación presupuesto-contabilidad | 5 días |
| 8.2 | Informe de diferencias para ajuste | 3 días |
| 8.3 | Tests | 2 días |

---

### Resumen de Cronograma

```
Fase 1: Infraestructura        ████░░░░░░░░░░░░░░░░░░  Sem 1-2
Fase 2: CHIP ICPC               ░░░████████░░░░░░░░░░░  Sem 3-6
Fase 3: EE.FF. y Web            ░░░░░░░░░░████░░░░░░░░  Sem 7-9
Fase 4: SIA Contralorías        ░░░░░░░░░░░░░████░░░░░  Sem 10-12
Fase 5: SUI                     ░░░░░░░░░░░░░░░░██████  Sem 13-18
Fase 6: BDME/ECIC               ░░░░░░░░░░░░░░░░░░░░██  Sem 19-20
Fase 7: Dashboard/Frontend      ░░░░░░░░░░░░░░░░░░░░██  Sem 21-23
Fase 8: CUIPO Conciliación      ░░░░░░░░░░░░░░░░░░░░░█  Sem 24

Tiempo estimado total: 20-24 semanas (5-6 meses)
```

---

## 11. Dependencias del Módulo Contable

### 11.1 Dependencias internas (otros módulos Gesprecon)

| Dependencia | Módulo fuente | Uso |
|------------|---------------|-----|
| Datos de beneficiarios/terceros | `apps.beneficiarios` | BDME, operaciones recíprocas |
| Ejecución presupuestal | `apps.presupuestal` | CUIPO, conciliación, SIA F06/F07 |
| Datos de nómina | `apps.nomina` | Asientos de nómina, ECIC |
| Datos de empresa | `apps.empresas` | Código CGN, NIT, configuración |

### 11.2 Dependencias de software (Python)

| Paquete | Uso | Estado |
|---------|-----|--------|
| `WeasyPrint` o `ReportLab` | Generación de PDFs | Por instalar |
| `python-xbrl` o librería custom | Generación de instancias XBRL | Ya existe base |
| `lxml` | Manipulación XML para XBRL | Posiblemente ya instalado |
| `openpyxl` | Exportación Excel auxiliar | Posiblemente ya instalado |

### 11.3 Modelos nuevos requeridos

| Modelo | Descripción |
|--------|-------------|
| `EntidadPublicaCGN` | Catálogo de entidades públicas con código CGN |
| `ReglaEliminacionReciproca` | Reglas para operaciones recíprocas |
| `OperacionReciproca` | Registro de operaciones con otras entidades |
| `CentroServicio` | Separación contable por servicio público |
| `ReporteGenerado` | Historial de reportes exportados |
| `CalendarioReportes` | Plazos y vencimientos por plataforma |
| `CuestionarioECIC` | Respuestas a la evaluación ECIC |

### 11.4 Modificaciones a modelos existentes

| Modelo | Cambio |
|--------|--------|
| `AsientoContable` | Agregar FK a `CentroServicio` (nullable) |
| `ComprobanteContable` | Agregar campo de operación recíproca |
| `CuentaPorCobrar` | Agregar campos para control de morosidad BDME |

---

## Notas Finales

1. **Los reportes CUIPO y F07/F08 son primariamente presupuestales** — el módulo contable solo participa en la conciliación y verificación.

2. **La contabilidad separada por servicio (SUI)** es el cambio más significativo y estructural, ya que afecta la forma en que se registran todos los asientos contables.

3. **La estructura uniforme de notas (Res. 138/2025)** es nueva y obligatoria desde la vigencia 2025. Requiere una plantilla predefinida con 26 notas.

4. **El BDME se puede automatizar** casi completamente a partir del modelo de `CuentaPorCobrar` existente.

5. **La ECIC es mayormente manual** — el sistema puede asistir con pre-llenado y cálculo de calificaciones.

6. **Se recomienda empezar por CHIP ICPC** ya que es el reporte más frecuente (trimestral) y el más crítico regulatoriamente.
