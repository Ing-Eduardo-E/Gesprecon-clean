# Análisis de Brechas: SIA OBSERVA vs. Gesprecon Actual
## Módulo de Contratación

**Fecha:** 2026-02-14  
**Fuente:** Investigación SIA OBSERVA (Circular Externa 003/2025 AGR) + Código actual Gesprecon  

---

## 1. MODALIDADES DE SELECCIÓN (ModalidadSeleccion)

### Estado Actual (5 valores):
```python
LICITACION_PUBLICA, SELECCION_ABREVIADA, CONCURSO_MERITOS, MINIMA_CUANTIA, CONTRATACION_DIRECTA
```

### Lo que requiere SIA OBSERVA (Matriz de Clasificación Contractual):

| # | Modalidad | Procedimiento/Causal | Código Propuesto | Estado |
|---|-----------|---------------------|------------------|--------|
| 1 | Licitación Pública | General | `LICITACION_PUBLICA` | ✅ Existe |
| 2 | Licitación Pública | Subasta Inversa (en LP) | `LP_SUBASTA_INVERSA` | ❌ Falta |
| 3 | Licitación Pública | Declaratoria de desierto | `LP_DESIERTA` | ❌ Falta |
| 4 | Selección Abreviada | Menor Cuantía | `SA_MENOR_CUANTIA` | ❌ Falta |
| 5 | Selección Abreviada | Subasta Inversa | `SA_SUBASTA_INVERSA` | ❌ Falta |
| 6 | Selección Abreviada | Enajenación Bienes del Estado | `SA_ENAJENACION_BIENES` | ❌ Falta |
| 7 | Selección Abreviada | Prestación Servicios de Salud | `SA_SERVICIOS_SALUD` | ❌ Falta |
| 8 | Selección Abreviada | Productos Agropecuarios | `SA_PRODUCTOS_AGROPECUARIOS` | ❌ Falta |
| 9 | Selección Abreviada | Bolsa de Productos | `SA_BOLSA_PRODUCTOS` | ❌ Falta |
| 10 | Selección Abreviada | Protección Personas/DDHH | `SA_PROTECCION_PERSONAS` | ❌ Falta |
| 11 | Concurso de Méritos | Abierto | `CM_ABIERTO` | ❌ Falta |
| 12 | Concurso de Méritos | Con Precalificación | `CM_PRECALIFICACION` | ❌ Falta |
| 13 | Concurso de Méritos | Proyectos Arquitectónicos | `CM_PROYECTOS_ARQUITECTONICOS` | ❌ Falta |
| 14 | Contratación Directa | Servicios Profesionales | `CD_SERVICIOS_PROFESIONALES` | ❌ Falta |
| 15 | Contratación Directa | Urgencia Manifiesta | `CD_URGENCIA_MANIFIESTA` | ❌ Falta |
| 16 | Contratación Directa | Contratos Interadministrativos | `CD_CONTRATOS_INTERADMIN` | ❌ Falta |
| 17 | Contratación Directa | Convenios Interadministrativos | `CD_CONVENIOS_INTERADMIN` | ❌ Falta |
| 18 | Contratación Directa | Convenios Cooperación | `CD_CONVENIOS_COOPERACION` | ❌ Falta |
| 19 | Contratación Directa | Arrendamiento/Inmuebles | `CD_ARRENDAMIENTO_INMUEBLES` | ❌ Falta |
| 20 | Contratación Directa | Ciencia y Tecnología | `CD_CIENCIA_TECNOLOGIA` | ❌ Falta |
| 21 | Contratación Directa | Empréstitos | `CD_EMPRESTITOS` | ❌ Falta |
| 22 | Contratación Directa | Encargos Fiduciarios | `CD_ENCARGOS_FIDUCIARIOS` | ❌ Falta |
| 23 | Contratación Directa | Trabajos Artísticos | `CD_TRABAJOS_ARTISTICOS` | ❌ Falta |
| 24 | Contratación Directa | Admin. Espacio Público | `CD_ESPACIO_PUBLICO` | ❌ Falta |
| 25 | Contratación Directa | Comodatos | `CD_COMODATOS` | ❌ Falta |
| 26 | Mínima Cuantía | - | `MINIMA_CUANTIA` | ✅ Existe |
| 27 | ESAL Art. 355 | Convenios de Asociación | `ESAL_CONVENIOS_ASOCIACION` | ❌ Falta |
| 28 | ESAL Art. 355 | Selección con múltiples ESAL | `ESAL_SELECCION_MULTIPLE` | ❌ Falta |
| 29 | Acuerdo Marco de Precios | TVEC | `ACUERDO_MARCO_PRECIOS` | ❌ Falta |
| 30 | APP | Iniciativa Pública | `APP_INICIATIVA_PUBLICA` | ❌ Falta |
| 31 | APP | Iniciativa Privada | `APP_INICIATIVA_PRIVADA` | ❌ Falta |
| 32 | Régimen Especial (Der. Público) | Manual con ofertas | `RE_PUBLICO_CON_OFERTAS` | ❌ Falta |
| 33 | Régimen Especial (Der. Público) | Manual sin ofertas | `RE_PUBLICO_SIN_OFERTAS` | ❌ Falta |
| 34 | Régimen Especial (Der. Privado) | Invitación Pública | `RE_PRIVADO_INVITACION_PUBLICA` | ❌ Falta |
| 35 | Régimen Especial (Der. Privado) | Invitación Cerrada | `RE_PRIVADO_INVITACION_CERRADA` | ❌ Falta |
| 36 | Régimen Especial (Der. Privado) | Invitación Directa | `RE_PRIVADO_INVITACION_DIRECTA` | ❌ Falta |

### 🔑 Decisión de Diseño Propuesta:

En lugar de un solo enum plano, necesitamos una **estructura jerárquica de 3 niveles** que refleje la Matriz SIA OBSERVA:

```
Modalidad → Procedimiento → Causal
```

**Opción A (Recomendada):** Separar en 2 enums + 1 tabla de relación:
- `ModalidadSeleccion` (7-9 valores: LP, SA, CM, CD, MC, ESAL, AMP, APP, RE)
- `ProcedimientoCausal` (36+ valores: los sub-procedimientos)
- Tabla `ModalidadProcedimiento` que valide combinaciones válidas

**Opción B:** Un solo enum expandido (36+ valores con prefijo de modalidad)

---

## 2. TIPOS DE CONTRATO (TipoContratacion)

### Estado Actual (10 valores):
```python
OBRA_PUBLICA, CONSULTORIA, PRESTACION_SERVICIOS, COMPRAVENTA, 
SUMINISTRO, CONCESION, ENCARGO_FIDUCIARIO, FIDUCIA_PUBLICA, 
ARRENDAMIENTO, INTERVENTORIA
```

### Lo que requiere SIA OBSERVA:

| # | Tipo de Contrato | Código | Estado |
|---|-----------------|--------|--------|
| 1 | Obra Pública | `OBRA_PUBLICA` | ✅ Existe |
| 2 | Consultoría | `CONSULTORIA` | ✅ Existe |
| 3 | Prestación de Servicios | `PRESTACION_SERVICIOS` | ✅ Existe |
| 4 | Compraventa | `COMPRAVENTA` | ✅ Existe |
| 5 | Suministro | `SUMINISTRO` | ✅ Existe |
| 6 | Concesión | `CONCESION` | ✅ Existe |
| 7 | Encargo Fiduciario | `ENCARGO_FIDUCIARIO` | ✅ Existe |
| 8 | Fiducia Pública | `FIDUCIA_PUBLICA` | ✅ Existe |
| 9 | Arrendamiento | `ARRENDAMIENTO` | ✅ Existe |
| 10 | Interventoría | `INTERVENTORIA` | ✅ Existe |
| 11 | Comodato | `COMODATO` | ❌ Falta |
| 12 | Convenio Interadministrativo | `CONVENIO_INTERADMIN` | ❌ Falta |
| 13 | Convenio de Cooperación | `CONVENIO_COOPERACION` | ❌ Falta |
| 14 | Convenio de Asociación ESAL | `CONVENIO_ASOCIACION_ESAL` | ❌ Falta |
| 15 | Empréstito/Deuda Pública | `EMPRESTITO` | ❌ Falta |
| 16 | Seguros | `SEGUROS` | ❌ Falta |
| 17 | Apoyo a la Gestión | `APOYO_GESTION` | ❌ Falta |
| 18 | Orden de Compra (AMP) | `ORDEN_COMPRA_AMP` | ❌ Falta |
| 19 | APP | `ASOCIACION_PUBLICO_PRIVADA` | ❌ Falta |

---

## 3. DOCUMENTOS POR ETAPA (TipoDocumentoSIA)

### Estado Actual: 27 tipos de documento

### Lo que requiere SIA OBSERVA (documentos adicionales faltantes):

#### Etapa Precontractual - FALTAN:
| # | Documento | Código Propuesto | Estado |
|---|-----------|-----------------|--------|
| 1 | Matriz de Riesgos | `MATRIZ_RIESGOS` | ❌ Falta |
| 2 | Invitación Pública | `INVITACION_PUBLICA` | ❌ Falta |
| 3 | Certificado de Idoneidad/Inexistencia | `CERTIFICADO_IDONEIDAD` | ❌ Falta |
| 4 | Acto Administrativo Urgencia Manifiesta | `ACTO_URGENCIA_MANIFIESTA` | ❌ Falta |
| 5 | Solicitud Cotización TVEC | `SOLICITUD_COTIZACION_TVEC` | ❌ Falta |
| 6 | Hoja de Vida del Contratista | `HOJA_VIDA_CONTRATISTA` | ❌ Falta |
| 7 | Soportes de Idoneidad | `SOPORTES_IDONEIDAD` | ❌ Falta |
| 8 | Antecedentes (Disciplinarios/Fiscales/Judiciales) | `ANTECEDENTES_CONTRATISTA` | ❌ Falta |
| 9 | Declaración de Bienes y Rentas | `DECLARACION_BIENES_RENTAS` | ❌ Falta |
| 10 | Examen de Salud Ocupacional | `EXAMEN_SALUD_PREOCUPACIONAL` | ❌ Falta |
| 11 | Propuesta/Cotización del Oferente | `PROPUESTA_OFERENTE` | ❌ Falta |
| 12 | Evaluación de Propuestas | `EVALUACION_PROPUESTAS` | ❌ Falta |
| 13 | Aceptación de Oferta | `ACEPTACION_OFERTA` | ❌ Falta |

#### Etapa Contractual - FALTAN:
| # | Documento | Código Propuesto | Estado |
|---|-----------|-----------------|--------|
| 14 | Designación de Supervisor/Interventor | `DESIGNACION_SUPERVISOR` | ❌ Falta |
| 15 | Afiliación ARL | `AFILIACION_ARL` | ❌ Falta |
| 16 | Publicación SECOP (enlace + fecha) | `PUBLICACION_SECOP` | ❌ Falta |
| 17 | Aprobación de Garantías (Acta) | `ACTA_APROBACION_GARANTIAS` | ❌ Falta |

#### Etapa de Ejecución (Soportes de Pago) - FALTAN:
| # | Documento | Código Propuesto | Estado |
|---|-----------|-----------------|--------|
| 18 | Informe de Actividades del Contratista | `INFORME_ACTIVIDADES` | ❌ Falta |
| 19 | Planilla Seguridad Social | `PLANILLA_SEGURIDAD_SOCIAL` | ❌ Falta |
| 20 | Cuenta de Cobro | `CUENTA_COBRO` | ❌ Falta |
| 21 | Comprobante de Egreso | `COMPROBANTE_EGRESO` | ❌ Falta |
| 22 | Entrada a Almacén | `ENTRADA_ALMACEN` | ❌ Falta |
| 23 | Factura Comercial | `FACTURA_COMERCIAL` | ❌ Falta |
| 24 | Cert. Parafiscales Revisor Fiscal | `CERTIFICACION_PARAFISCALES` | ❌ Falta |

#### Etapa Postcontractual - FALTAN:
| # | Documento | Código Propuesto | Estado |
|---|-----------|-----------------|--------|
| 25 | Informe Final de Supervisión | `INFORME_FINAL_SUPERVISION` | ❌ Falta |
| 26 | Acta de Cierre del Expediente | `ACTA_CIERRE_EXPEDIENTE` | ❌ Falta |
| 27 | Acta de Terminación | `ACTA_TERMINACION` | ❌ Falta |

---

## 4. NOVEDADES CONTRACTUALES (ModificacionContrato)

### Estado Actual (7 tipos):
```python
ADICION, PRORROGA, SUSPENSION, REINICIO, CESION, TERMINACION, OTRA
```

### Lo que requiere SIA OBSERVA:

| # | Novedad | Código | Estado |
|---|---------|--------|--------|
| 1 | Adición | `ADICION` | ✅ Existe |
| 2 | Prórroga | `PRORROGA` | ✅ Existe |
| 3 | Suspensión | `SUSPENSION` | ✅ Existe |
| 4 | Reinicio | `REINICIO` | ✅ Existe |
| 5 | Cesión | `CESION` | ✅ Existe |
| 6 | Terminación Anticipada | `TERMINACION` | ✅ Existe |
| 7 | Caducidad | `CADUCIDAD` | ❌ Falta |
| 8 | OtroSí | `OTROSI` | ❌ Falta (parcial: "OTRA") |
| 9 | Anulación | `ANULACION` | ❌ Falta |
| 10 | Adición + Prórroga (simultánea) | `ADICION_PRORROGA` | ❌ Falta |

---

## 5. ETAPA DE PROCESO (EtapaProceso) - NUEVO ENUM REQUERIDO

SIA OBSERVA organiza todo por etapas. Necesitamos un enum que no existe:

| # | Etapa | Código | Estado |
|---|-------|--------|--------|
| 1 | Precontractual (Planeación) | `PRECONTRACTUAL` | ❌ No existe |
| 2 | Contractual (Legalización) | `CONTRACTUAL` | ❌ No existe |
| 3 | Ejecución | `EJECUCION` | ❌ No existe |
| 4 | Postcontractual (Cierre) | `POSTCONTRACTUAL` | ❌ No existe |

---

## 6. MODELOS NUEVOS REQUERIDOS

### 6.1 MatrizDocumentosRequeridos
Tabla que define qué documentos son obligatorios/opcionales por cada combinación de modalidad+procedimiento+etapa.

```python
class MatrizDocumentosRequeridos(models.Model):
    modalidad = CharField(choices=ModalidadSeleccion)
    procedimiento_causal = CharField(choices=ProcedimientoCausal)
    tipo_documento = CharField(choices=TipoDocumentoSIA)
    etapa = CharField(choices=EtapaProceso)
    obligatorio = BooleanField(default=True)  # True=Obligatorio, False=Opcional
    orden = IntegerField()  # Orden de presentación
    nota = TextField(blank=True)  # Ej: "Urgencia Manifiesta reemplaza EP"
```

### 6.2 ChecklistProcesoContratacion
Seguimiento de cumplimiento documental por cada proceso.

```python
class ChecklistProcesoContratacion(models.Model):
    proceso = ForeignKey(ProcesoContratacion)
    tipo_documento = CharField(choices=TipoDocumentoSIA)
    etapa = CharField(choices=EtapaProceso)
    obligatorio = BooleanField()
    estado = CharField()  # PENDIENTE, CARGADO, APROBADO, NO_APLICA
    documento = ForeignKey(DocumentoContractual, null=True)
    fecha_cargue = DateTimeField(null=True)
    fecha_limite = DateTimeField(null=True)  # 3 días hábiles
    observaciones = TextField(blank=True)
```

### 6.3 RendicionCuentas
Para el proceso de rendición a la Contraloría.

```python
class RendicionCuentas(models.Model):
    empresa = ForeignKey(Empresa)
    periodo = CharField()  # "2026-01", "2026-02"
    estado = CharField()  # PENDIENTE, MARCADO, RENDIDO, CERTIFICADO_NO_RENDICION
    fecha_rendicion = DateTimeField(null=True)
    contratos_marcados = ManyToManyField(Contrato)
    certificacion_no_rendicion = FileField(null=True)  # Si no hubo contratación
    observaciones = TextField(blank=True)
```

### 6.4 PagoContractual (Soportes de ejecución)
Para registrar los pagos y sus soportes durante la ejecución.

```python
class PagoContractual(models.Model):
    contrato = ForeignKey(Contrato)
    numero_pago = IntegerField()
    valor = DecimalField()
    fecha_pago = DateField()
    # Soportes requeridos
    informe_actividades = FileField(null=True)
    planilla_seguridad_social = FileField(null=True)
    cuenta_cobro = FileField(null=True)
    comprobante_egreso = FileField(null=True)
    # Para bienes
    factura_comercial = FileField(null=True)
    entrada_almacen = FileField(null=True)
    # Estado
    aprobado_supervisor = BooleanField(default=False)
```

---

## 7. CAMPOS FALTANTES EN MODELOS EXISTENTES

### ProcesoContratacionModel - Campos faltantes:
- `procedimiento_causal` → Sub-procedimiento de la modalidad
- `etapa_actual` → Etapa actual del proceso (PRECONTRACTUAL, CONTRACTUAL, etc.)
- `enlace_secop` → URL de publicación en SECOP
- `fecha_publicacion_secop` → Fecha de publicación SECOP
- `plan_adquisiciones_referencia` → Referencia al Plan Anual de Adquisiciones

### ContratoModel - Campos faltantes:
- `lugar_ejecucion` → Municipio/departamento de ejecución
- `forma_pago` → Descripción de forma de pago
- `obligaciones_contratista` → Texto de obligaciones
- `obligaciones_contratante` → Texto de obligaciones
- `clausulas_especiales` → JSON con cláusulas adicionales

---

## 8. RESUMEN DE BRECHAS

| Componente | Actual | Requerido SIA | Brecha |
|-----------|--------|---------------|--------|
| Modalidades/Procedimientos | 5 | 36+ | **31+ faltantes** |
| Tipos de Contrato | 10 | 19+ | **9+ faltantes** |
| Tipos de Documento | 27 | 54+ | **27+ faltantes** |
| Novedades/Modificaciones | 7 | 10 | **3 faltantes** |
| Enums nuevos | 0 | 2+ (EtapaProceso, ProcedimientoCausal) | **2 faltantes** |
| Modelos nuevos | 0 | 4 (Matriz, Checklist, Rendición, Pagos) | **4 faltantes** |
| Campos en modelos | - | - | **10+ faltantes** |

---

## 9. PLAN DE ACCIÓN PROPUESTO

### PRIORIDAD 1 (Fundamento - Hacer primero):
1. ✏️ Crear enum `ProcedimientoCausal` (36 valores)
2. ✏️ Actualizar enum `ModalidadSeleccion` (añadir ESAL, AMP, APP, RE)
3. ✏️ Actualizar enum `TipoContratacion` (+9 tipos)
4. ✏️ Crear enum `EtapaProceso` (4 valores) 
5. ✏️ Actualizar enum `TipoDocumentoSIA` (+27 tipos)
6. ✏️ Actualizar `TipoModificacion` (+3 novedades)
7. ✏️ Agregar campos faltantes a `ProcesoContratacionModel` y `ContratoModel`
8. 🗄️ Migración de datos

### PRIORIDAD 2 (Lógica de negocio):
1. 🆕 Crear modelo `MatrizDocumentosRequeridos`
2. 🆕 Crear modelo `ChecklistProcesoContratacion`
3. 🔧 Servicio `MatrizDocumentosService`
4. 🔧 Servicio `ChecklistService`
5. 📊 Seed data: popular la matriz con las combinaciones obligatorio/opcional

### PRIORIDAD 3 (Frontend + UX):
1. 🖥️ Dashboard de proceso con línea de tiempo (4 etapas)
2. 🖥️ Checklist interactivo de documentos por etapa
3. 🖥️ Formularios adaptados por modalidad/procedimiento
4. 🖥️ Indicadores de cumplimiento (semáforo, porcentaje)

### PRIORIDAD 4 (Rendición de cuentas):
1. 🆕 Modelo `RendicionCuentas`
2. 🆕 Modelo `PagoContractual`
3. 🔧 Servicio de marcación y rendición
4. 🖥️ Dashboard de rendición

---

**Estado:** Listo para implementar Fase 1
