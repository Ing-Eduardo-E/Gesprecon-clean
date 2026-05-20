# Especificación: Módulo de Viáticos

> Fecha: 2026-04-11
> Estado: BORRADOR
> Fuentes: NotebookLM (Guía RR.HH. Sector Público), Resolución 003/2025 Personería de Albán

---

## 1. Resumen Ejecutivo

Módulo liviano para gestionar el proceso completo de comisiones de servicio y viáticos en entidades públicas colombianas: desde la solicitud hasta la legalización, con generación automática de documentos presupuestales (CDP→RP→OP→PP) y documentos administrativos (Resolución de Comisión, Informe Ejecutivo).

**Normativa:** Decreto 568/1996 Art. 34, Ley 136/1994, Ley 1474/2011, Decreto 1083/2015.

---

## 2. Arquitectura General

### 2.1 Nueva app Django: `viaticos`

```
backend/apps/viaticos/
├── domain/
│   ├── entities/
│   │   ├── comision_entity.py
│   │   └── escala_viaticos_entity.py
│   ├── enums/
│   │   ├── estado_comision.py
│   │   └── tipo_destino.py
│   └── services/
│       └── calculo_viaticos_service.py
├── application/
│   ├── use_cases/
│   │   ├── crear_comision_use_case.py
│   │   ├── aprobar_comision_use_case.py
│   │   ├── legalizar_comision_use_case.py
│   │   └── generar_documentos_use_case.py
│   ├── services/
│   │   ├── integracion_presupuestal_viaticos_service.py
│   │   └── documento_context_builder_viaticos.py
│   └── templates/
│       └── viaticos/
│           ├── resolucion_comision_servicios.html
│           └── informe_ejecutivo_comision.html
├── infrastructure/
│   ├── models/
│   │   ├── __init__.py
│   │   ├── comision_servicio.py
│   │   ├── escala_viaticos.py
│   │   ├── configuracion_viaticos.py
│   │   └── documento_viatico.py
│   └── repositories/
│       └── comision_repository.py
├── presentation/
│   ├── api/
│   │   └── views/
│   │       ├── comision_viewset.py
│   │       ├── escala_viewset.py
│   │       └── configuracion_viewset.py
│   └── serializers/
│       ├── comision_serializers.py
│       ├── escala_serializers.py
│       └── documento_serializers.py
├── urls/
│   └── __init__.py
├── admin.py
├── apps.py
└── tests/
```

### 2.2 Nuevo módulo frontend: `viaticos`

```
frontend/src/modules/viaticos/
├── pages/
│   ├── ComisionesPage.tsx           # Lista de comisiones
│   ├── NuevaComisionPage.tsx        # Formulario de solicitud
│   ├── DetalleComisionPage.tsx      # Vista detalle + acciones
│   ├── EscalaViaticosPage.tsx       # Config escala por entidad
│   └── LegalizacionPage.tsx         # Formulario de legalización
├── components/
│   ├── ComisionCard.tsx
│   ├── EstadoBadge.tsx
│   ├── CalculoViaticosPanel.tsx
│   ├── DocumentosComisionPanel.tsx
│   └── TimelineLegalizacion.tsx
├── services/
│   └── viaticosService.ts
├── hooks/
│   ├── useComisiones.ts
│   ├── useEscalaViaticos.ts
│   └── useCalculoViaticos.ts
├── types/
│   └── viaticos.types.ts
└── utils/
    └── calculo-viaticos.ts
```

---

## 3. Modelos de Datos (Backend)

### 3.1 EscalaViaticos — Tabla de valores por rango salarial

Basada en la Resolución 003/2025 de la Personería de Albán.

```python
class EscalaViaticos(models.Model):
    """Escala de viáticos configurable por entidad y vigencia."""
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.CASCADE)
    vigencia = models.ForeignKey('comun.VigenciaFiscal', on_delete=models.CASCADE)
    
    # Resolución que establece la escala
    numero_resolucion = models.CharField(max_length=50)
    fecha_resolucion = models.DateField()
    
    activa = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'viaticos_escala'
        unique_together = ['empresa', 'vigencia']


class RangoEscalaViaticos(models.Model):
    """Rango individual dentro de la escala."""
    escala = models.ForeignKey(EscalaViaticos, on_delete=models.CASCADE, related_name='rangos')
    
    numero = models.PositiveIntegerField()  # Orden del rango
    
    # Rango salarial (asignación mensual)
    salario_desde = models.DecimalField(max_digits=15, decimal_places=2)
    salario_hasta = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    # null = "en adelante"
    
    # Valores diarios
    valor_diario_dentro_depto = models.DecimalField(max_digits=12, decimal_places=2)
    valor_diario_fuera_depto = models.DecimalField(max_digits=12, decimal_places=2)
    
    class Meta:
        db_table = 'viaticos_rango_escala'
        ordering = ['numero']
        unique_together = ['escala', 'numero']
```

### 3.2 ConfiguracionViaticos — Parámetros por entidad

```python
class ConfiguracionViaticos(models.Model):
    """Configuración de viáticos por empresa."""
    empresa = models.OneToOneField('comun.Empresa', on_delete=models.CASCADE)
    
    # Quién autoriza comisiones
    autoridad_comisionante = models.CharField(max_length=200)
    cargo_autoridad = models.CharField(max_length=200)
    
    # Plazos de legalización (Decreto 1083/2015: 3 días; Personería Albán: 10 días)
    dias_legalizacion = models.PositiveIntegerField(default=3)
    
    # Departamento base de la entidad (para determinar dentro/fuera)
    departamento_sede = models.CharField(max_length=100)
    municipio_sede = models.CharField(max_length=100)
    
    # Rubro presupuestal para viáticos (único, según indicación del usuario)
    rubro_viaticos = models.ForeignKey(
        'presupuestal.RubroPresupuestal', 
        on_delete=models.PROTECT,
        null=True, blank=True
    )
    
    class Meta:
        db_table = 'viaticos_configuracion'
```

### 3.3 ComisionServicio — Modelo principal

```python
class ComisionServicio(models.Model):
    """Comisión de servicios con viáticos."""
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.CASCADE)
    vigencia = models.ForeignKey('comun.VigenciaFiscal', on_delete=models.CASCADE)
    
    # Identificación
    numero = models.CharField(max_length=20)  # Auto: COM-2026-001
    
    # Empleado comisionado
    empleado = models.ForeignKey('nomina.Empleado', on_delete=models.PROTECT)
    cargo_empleado = models.CharField(max_length=200)  # Snapshot al momento
    salario_base_empleado = models.DecimalField(max_digits=15, decimal_places=2)  # Snapshot
    
    # Destino
    tipo_destino = models.CharField(max_length=20, choices=[
        ('DENTRO_DEPTO', 'Dentro del departamento'),
        ('FUERA_DEPTO', 'Fuera del departamento'),
    ])
    municipio_destino = models.CharField(max_length=200)
    departamento_destino = models.CharField(max_length=100)
    
    # Comisión
    objeto_comision = models.TextField()  # Justificación/objetivo
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    dias_comision = models.PositiveIntegerField()
    pernocta = models.BooleanField(default=True)
    
    # Cálculo económico
    valor_diario_viatico = models.DecimalField(max_digits=12, decimal_places=2)
    factor_pernoctacion = models.DecimalField(max_digits=3, decimal_places=2, default=1.00)
    # 1.00 si pernocta, 0.50 si no
    subtotal_viaticos = models.DecimalField(max_digits=15, decimal_places=2)
    # = valor_diario * factor * dias
    
    # Transporte (opcional, mismo rubro)
    incluye_transporte = models.BooleanField(default=False)
    tipo_transporte = models.CharField(max_length=20, blank=True, choices=[
        ('TERRESTRE', 'Terrestre'),
        ('AEREO', 'Aéreo'),
        ('OTRO', 'Otro'),
    ])
    valor_transporte = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Total
    valor_total = models.DecimalField(max_digits=15, decimal_places=2)
    # = subtotal_viaticos + valor_transporte
    
    # Estado
    estado = models.CharField(max_length=20, choices=[
        ('BORRADOR', 'Borrador'),
        ('SOLICITADO', 'Solicitado'),
        ('APROBADO', 'Aprobado'),       # Resolución expedida + CDP/RP creados
        ('EN_COMISION', 'En comisión'),  # Funcionario en desplazamiento
        ('PENDIENTE_LEGALIZACION', 'Pendiente de legalización'),
        ('LEGALIZADO', 'Legalizado'),    # Informe presentado + OP/PP generados
        ('ANULADO', 'Anulado'),
    ])
    
    # Documentos presupuestales (patrón nómina)
    cdp_viatico = models.ForeignKey(
        'presupuestal.CertificadoDisponibilidadPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='comisiones_viaticos'
    )
    rp_viatico = models.ForeignKey(
        'presupuestal.RegistroPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='comisiones_viaticos'
    )
    op_viatico = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='comisiones_viaticos'
    )
    pp_viatico = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='comisiones_viaticos'
    )
    documentos_certificados = models.BooleanField(default=False)
    
    # Resolución de comisión (documento generado)
    numero_resolucion = models.CharField(max_length=50, blank=True)
    fecha_resolucion = models.DateField(null=True, blank=True)
    
    # Legalización
    fecha_retorno = models.DateField(null=True, blank=True)
    fecha_limite_legalizacion = models.DateField(null=True, blank=True)
    informe_ejecutivo = models.TextField(blank=True)
    legalizado_a_tiempo = models.NullBooleanField(null=True)
    valor_reintegro = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    # Si terminó antes, reintegra la diferencia
    
    # Auditoría
    solicitado_por = models.ForeignKey('autenticacion.Usuario', on_delete=models.PROTECT, related_name='+')
    aprobado_por = models.ForeignKey('autenticacion.Usuario', on_delete=models.SET_NULL, null=True, blank=True, related_name='+')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'viaticos_comision_servicio'
        ordering = ['-fecha_creacion']
```

### 3.4 DocumentoViatico — Documentos generados

```python
class DocumentoViatico(models.Model):
    """Documento generado en el proceso de viáticos."""
    comision = models.ForeignKey(ComisionServicio, on_delete=models.CASCADE, related_name='documentos')
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.CASCADE)
    
    tipo_documento = models.CharField(max_length=50, choices=[
        ('RESOLUCION_COMISION', 'Resolución de comisión de servicios'),
        ('INFORME_EJECUTIVO', 'Informe ejecutivo de comisión'),
        ('COMPROBANTE_LEGALIZACION', 'Comprobante de legalización'),
    ])
    
    numero_documento = models.CharField(max_length=100)
    contenido_json = models.JSONField()  # Contexto usado para generar
    plantilla_usada = models.CharField(max_length=255)
    
    ruta_archivo = models.FileField(upload_to='viaticos/documentos/%Y/%m/', blank=True)
    hash_archivo = models.CharField(max_length=64, blank=True)
    
    estado = models.CharField(max_length=20, default='BORRADOR', choices=[
        ('BORRADOR', 'Borrador'),
        ('EXPEDIDO', 'Expedido'),
        ('ANULADO', 'Anulado'),
    ])
    
    version = models.PositiveIntegerField(default=1)
    creado_por = models.ForeignKey('autenticacion.Usuario', on_delete=models.PROTECT)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'viaticos_documento'
```

---

## 4. Flujo de Estados y Documentos Presupuestales

```
BORRADOR ──solicitar──► SOLICITADO ──aprobar──► APROBADO ──iniciar──► EN_COMISION
    │                                              │                       │
    │                                     [Genera automático]         [Al retornar]
    │                                     • Resolución PDF                 │
    │                                     • CDP (ELABORADO→CERTIFICADO)    ▼
    │                                     • RP (BORRADOR→EXPEDIDO)   PENDIENTE_LEGALIZACION
    │                                                                      │
    │                                                              [Legalizar]
    │                                                              • Informe ejecutivo
    │                                                              • OP (CAUSADA)
    │                                                              • PP (PAGADO)
    │                                                                      │
    ▼                                                                      ▼
  ANULADO ◄─────────────── (desde cualquier estado pre-pago) ──── LEGALIZADO
  [Anula PP→OP→RP→CDP en orden inverso]
```

### Fase 1: BORRADOR → SOLICITADO
- Empleado o secretario crea la solicitud
- Sistema calcula automáticamente el valor según escala
- Sin impacto presupuestal

### Fase 2: SOLICITADO → APROBADO
- Autoridad competente aprueba
- Sistema genera automáticamente:
  - **CDP** (ELABORADO → CERTIFICADO) — rubro de viáticos configurado
  - **RP** (BORRADOR → EXPEDIDO) — vinculado al CDP
  - **Resolución de Comisión PDF** — con referencia al CDP
- Impacto presupuestal: compromete saldo

### Fase 3: APROBADO → EN_COMISION
- Cambio de estado al iniciar el desplazamiento (puede ser automático por fecha)

### Fase 4: EN_COMISION → PENDIENTE_LEGALIZACION
- Al retornar, se calcula la fecha límite de legalización
- Alertas si se acerca el vencimiento

### Fase 5: PENDIENTE_LEGALIZACION → LEGALIZADO
- Funcionario adjunta informe ejecutivo
- Si terminó antes, calcula reintegro
- Sistema genera automáticamente:
  - **OP** (CAUSADA) — obligación sobre el valor real
  - **PP** (PAGADO) — pago efectivo
  - **Comprobante de legalización PDF**

### Anulación (desde cualquier estado pre-pago)
- Anula documentos en orden inverso: PP → OP → RP → CDP
- Libera saldo presupuestal

---

## 5. Lógica de Cálculo

### 5.1 Determinación del valor diario

```python
def calcular_viatico_diario(salario_base, tipo_destino, escala):
    """
    Busca en la escala el rango que contiene el salario del empleado.
    Retorna valor diario según dentro/fuera del departamento.
    """
    for rango in escala.rangos.all():
        if rango.salario_desde <= salario_base:
            if rango.salario_hasta is None or salario_base <= rango.salario_hasta:
                if tipo_destino == 'DENTRO_DEPTO':
                    return rango.valor_diario_dentro_depto
                else:
                    return rango.valor_diario_fuera_depto
    raise ValidationError("No se encontró rango de escala para este salario")
```

### 5.2 Cálculo total

```
subtotal_viaticos = valor_diario × días_comisión × factor_pernoctación
    donde factor_pernoctación = 1.00 (con pernocta) | 0.50 (sin pernocta)

valor_total = subtotal_viaticos + valor_transporte
```

### 5.3 Reintegro (legalización)

```
Si días_reales < días_comisión:
    valor_no_causado = valor_diario × factor × (días_comisión - días_reales)
    reintegro = valor_no_causado

Si comisión suspendida:
    reintegro = valor proporcional no ejecutado
```

---

## 6. Documentos Generados (Templates Jinja2)

### 6.1 Resolución de Comisión de Servicios

Contenido obligatorio por norma (Art. 7 Resolución 003/2025 + Decreto 1083/2015):

```
RESOLUCIÓN No. {{ numero_resolucion }}
({{ fecha_resolucion | fecha_larga }})

POR LA CUAL SE CONFIERE COMISIÓN DE SERVICIOS Y SE RECONOCEN VIÁTICOS

EL {{ cargo_autoridad | upper }} DE {{ empresa.razon_social | upper }}...

RESUELVE:

ART. 1 — COMISIONADO: {{ empleado.nombre_completo }}, identificado con 
         {{ empleado.tipo_doc }} {{ empleado.numero_doc }}, 
         quien desempeña el cargo de {{ empleado.cargo }}.

ART. 2 — OBJETO: {{ objeto_comision }}

ART. 3 — DESTINO: {{ municipio_destino }}, {{ departamento_destino }}

ART. 4 — DURACIÓN: Del {{ fecha_inicio | fecha }} al {{ fecha_fin | fecha }}
         ({{ dias_comision }} días)

ART. 5 — VIÁTICOS: Se reconocen viáticos diarios por valor de 
         {{ valor_diario | moneda }} {% if not pernocta %}(50% sin pernoctación){% endif %}
         para un total de {{ subtotal_viaticos | moneda }}

ART. 6 — TRANSPORTE: {% if incluye_transporte %}
         Se reconocen gastos de transporte {{ tipo_transporte }} 
         por valor de {{ valor_transporte | moneda }}
         {% else %}No aplica{% endif %}

ART. 7 — DISPONIBILIDAD PRESUPUESTAL: CDP No. {{ cdp_numero }} 
         con cargo al rubro {{ rubro_codigo }} — {{ rubro_descripcion }}

ART. 8 — LEGALIZACIÓN: El comisionado legalizará dentro de los 
         {{ dias_legalizacion }} días siguientes a la terminación de la comisión.
```

### 6.2 Informe Ejecutivo de Comisión

```
INFORME EJECUTIVO DE COMISIÓN DE SERVICIOS

Referencia: Resolución No. {{ numero_resolucion }} del {{ fecha_resolucion | fecha }}
Comisionado: {{ empleado.nombre_completo }}
Cargo: {{ empleado.cargo }}
Destino: {{ municipio_destino }}, {{ departamento_destino }}
Período: {{ fecha_inicio | fecha }} al {{ fecha_retorno | fecha }}
Días ejecutados: {{ dias_reales }}

ACTIVIDADES REALIZADAS:
{{ informe_ejecutivo }}

OBSERVACIONES:
{% if dias_reales < dias_comision %}
La comisión finalizó antes de lo previsto. Valor a reintegrar: {{ valor_reintegro | moneda }}
{% endif %}
```

---

## 7. Integración con Módulo Presupuestal

Replica el patrón de `IntegracionPresupuestalNominaService`:

```python
class IntegracionPresupuestalViaticosService:
    """
    Genera CDP, RP, OP, PP automáticamente para comisiones de viáticos.
    Patrón: réplica simplificada de IntegracionPresupuestalNominaService.
    """
    
    def generar_cdp_y_rp(self, comision: ComisionServicio):
        """
        Fase 2: Al aprobar la comisión.
        Crea CDP + RP con el valor total del viático.
        Cambia estados: CDP ELABORADO→CERTIFICADO, RP BORRADOR→EXPEDIDO.
        """
        
    def generar_op_y_pp(self, comision: ComisionServicio):
        """
        Fase 5: Al legalizar.
        Crea OP + PP con el valor real ejecutado (puede ser menor si terminó antes).
        """
        
    def anular_documentos(self, comision: ComisionServicio):
        """
        Anulación: PP→OP→RP→CDP en orden inverso.
        Libera saldo presupuestal.
        """
```

**Diferencias con nómina:**
- Nómina genera hasta 4 pares CDP/RP (TP1, TP2 × centros de costos)
- Viáticos genera **1 solo par** CDP/RP por comisión (un rubro, un centro)
- Mucho más simple: no hay distribución por centros ni grupos de gasto

---

## 8. API Endpoints

```
POST   /api/viaticos/comisiones/              # Crear comisión (BORRADOR)
GET    /api/viaticos/comisiones/              # Listar comisiones
GET    /api/viaticos/comisiones/{id}/         # Detalle
PATCH  /api/viaticos/comisiones/{id}/         # Editar (solo BORRADOR)

POST   /api/viaticos/comisiones/{id}/solicitar/     # BORRADOR → SOLICITADO
POST   /api/viaticos/comisiones/{id}/aprobar/       # SOLICITADO → APROBADO + CDP/RP + Resolución
POST   /api/viaticos/comisiones/{id}/iniciar/       # APROBADO → EN_COMISION
POST   /api/viaticos/comisiones/{id}/retornar/      # EN_COMISION → PENDIENTE_LEGALIZACION
POST   /api/viaticos/comisiones/{id}/legalizar/     # PENDIENTE → LEGALIZADO + OP/PP
POST   /api/viaticos/comisiones/{id}/anular/        # → ANULADO

POST   /api/viaticos/calcular/                # Preview de cálculo sin guardar
GET    /api/viaticos/comisiones/{id}/documentos/    # Documentos de la comisión
GET    /api/viaticos/comisiones/{id}/documentos/{doc_id}/pdf/  # Descargar PDF

# Configuración
GET    /api/viaticos/escala/                   # Escala vigente
POST   /api/viaticos/escala/                   # Crear/actualizar escala
GET    /api/viaticos/configuracion/            # Config de la entidad
PATCH  /api/viaticos/configuracion/            # Actualizar config
```

---

## 9. Frontend — Pantallas Principales

### 9.1 Listado de Comisiones
- Tabla con filtros por estado, empleado, fecha
- Cards resumen: pendientes de legalización, vencidas, total aprobadas
- Acción rápida "Nueva comisión"

### 9.2 Formulario Nueva Comisión
- Selector de empleado (trae salario automático)
- Destino: municipio + departamento (auto-detecta dentro/fuera)
- Fechas inicio/fin (calcula días automáticamente)
- Toggle: ¿pernocta?
- Toggle: ¿incluye transporte? → tipo + valor
- Panel de cálculo en tiempo real (valor diario × días × factor)
- Objeto de la comisión (textarea)

### 9.3 Detalle de Comisión
- Timeline de estados con fechas
- Panel de documentos generados (Resolución, CDP, RP, OP, PP)
- Botones de acción según estado actual
- Panel de legalización (cuando corresponda)

### 9.4 Configuración de Escala
- Tabla editable de rangos salariales
- Dos columnas de valores: dentro/fuera del departamento
- Datos de la resolución que establece la escala
- Configuración general: plazo legalización, autoridad, rubro presupuestal

---

## 10. Fases de Implementación

### Fase 1 — Modelos y API base (Backend)
1. Crear app `viaticos` con estructura DDD
2. Modelos: `EscalaViaticos`, `RangoEscalaViaticos`, `ConfiguracionViaticos`, `ComisionServicio`, `DocumentoViatico`
3. Migraciones
4. Serializers y ViewSets CRUD
5. Lógica de cálculo (`CalculoViaticosService`)
6. Tests unitarios

### Fase 2 — Integración presupuestal (Backend)
7. `IntegracionPresupuestalViaticosService` (generar CDP/RP, OP/PP, anular)
8. Actions del ViewSet: solicitar, aprobar, legalizar, anular
9. Tests de integración

### Fase 3 — Generación de documentos (Backend)
10. Templates Jinja2: Resolución de Comisión, Informe Ejecutivo
11. `DocumentoContextBuilderViaticos`
12. Reutilizar `TemplateRendererService` y `PDFGeneratorService` de contratación
13. Tests de generación de documentos

### Fase 4 — Frontend
14. Tipos TypeScript
15. Service API (`viaticosService.ts`)
16. Hooks TanStack Query
17. Páginas: listado, formulario, detalle, configuración
18. Integración con routing y sidebar

### Fase 5 — Pulido y testing E2E
19. Alertas de legalización vencida
20. Tests E2E con Playwright
21. Permisos del módulo

---

## 11. Permisos Requeridos

```python
PERMISOS_VIATICOS = [
    'viaticos.ver',              # Ver comisiones
    'viaticos.crear',            # Crear solicitudes
    'viaticos.aprobar',          # Aprobar comisiones (autoridad)
    'viaticos.legalizar',        # Registrar legalización
    'viaticos.anular',           # Anular comisiones
    'viaticos.configurar',       # Configurar escala y parámetros
]
```

---

## 12. Decisiones de Diseño

| Decisión | Justificación |
|----------|--------------|
| Un solo rubro para viáticos + transporte | Práctica real de entidades pequeñas (indicación del usuario) |
| Patrón nómina para presupuestal | Reutiliza flujo probado CDP→RP→OP→PP |
| Patrón contratación para documentos | Reutiliza Jinja2 + WeasyPrint + SHA256 |
| Snapshot de salario en comisión | Evita que cambios salariales alteren cálculos históricos |
| Factor 0.50 configurable | Resolución 003/2025 Art. 5: 50% sin pernoctación |
| Plazo legalización configurable | 3 días (nacional) vs 10 días (Personería Albán Art. 11) |
| Sin workflow de aprobaciones complejas | Acto administrativo se maneja con firmas físicas |
| Sin reservas de hotel/tiquetes | No agrega valor real, complejiza innecesariamente |

---

## 13. Relación con Módulos Existentes

```
┌─────────────┐     FK empleado      ┌─────────────┐
│   Nómina    │◄─────────────────────│  Viáticos   │
│ (salario)   │                      │ (comisiones) │
└─────────────┘                      └──────┬──────┘
                                            │
                                     CDP/RP/OP/PP
                                            │
                                     ┌──────▼──────┐
                                     │Presupuestal │
                                     │(ejecución)  │
                                     └─────────────┘
                                            │
                                     ┌──────▼──────┐
                                     │Contabilidad │
                                     │(comprobantes)│
                                     └─────────────┘
         
         Beneficiarios ← empleado.beneficiario (para datos personales en documentos)
```
