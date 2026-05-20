# Análisis: Modelo Estándar de Responsables del Sistema (v2)

> Fecha: 2026-04 · App propuesta: `configuracion` (transversal a todos los módulos)
> **v2 — Corrige diagnóstico, preserva granularidad documento×rol, unifica con `FirmanteComprobanteEgreso`, y añade ADR + plan de testing/rollback.**

---

## 0. Cambios respecto a v1

| Aspecto | v1 (anterior) | v2 (este documento) |
|---|---|---|
| Diagnóstico | Listaba 7 tipos y 4 roles | Refleja los **10 tipos** y **18 campos `rol_en_X`** que **ya existen** en código |
| Granularidad | Solo `modulos_aplicables` (lista) → pérdida de info | Tabla **M:N documento×rol** (preserva granularidad existente) |
| Snapshot | `AsignacionResponsableDocumento` mutable | Snapshot inmutable con hash SHA-256 + override `save` |
| `FirmanteComprobanteEgreso` | Mencionado pero no integrado | Plan explícito: el nuevo snapshot **lo reemplaza** |
| Mapping de migración | Mapeo 1:1 ingenuo | Tabla de mapping **completa** con conversión de `SUPERVISOR`/`GERENTE`/`JEFE_NOMINA`/`ORDENADOR` |
| Multi-tenant | No mencionado | Manager `for_request()` que fuerza filtro por empresa |
| Performance | No mencionado | Índices GIN, `select_related`, caché Redis |
| Estructura de app | `configuracion/infrastructure/...` (incoherente) | **ADR-001** elige `models.py` plano (estilo actual de `configuracion`) |
| Rollback | Ausente | `RunPython` con `reverse_code` + estrategia de feature flag |
| Tests | Ausente | Sección 11 con suite completa |

---

## 1. Diagnóstico real (verificado contra código)

### 1.1 Modelo actual — `apps/presupuestal/infrastructure/models/responsable_documento.py`

**Tipos existentes (10):**
```python
ORDENADOR, CONTADOR, TESORERO, JEFE_PRESUPUESTO, REVISOR_FISCAL,
SECRETARIO_GENERAL, SUPERVISOR, JEFE_NOMINA, GERENTE, OTRO
```

**Roles existentes (4):** `ELABORO`, `REVISO`, `APROBO`, `VISTO_BUENO`.

**Campos `rol_en_X` existentes (18) — la matriz documento×rol ya está modelada (en columnas):**

| Módulo | Campos |
|---|---|
| Presupuestal | `rol_en_cdp`, `rol_en_rp`, `rol_en_obligacion`, `rol_en_pago` |
| Contabilidad | `rol_en_comprobante_egreso`, `rol_en_comprobante_pila` |
| Nómina | `rol_en_nomina`, `rol_en_liquidacion_laboral`, `rol_en_prima_cesantias` |
| Contratación | `rol_en_estudio_previo`, `rol_en_contrato`, `rol_en_acta_inicio`, `rol_en_informe_supervision`, `rol_en_acta_liquidacion_contrato` |
| Comercial | `rol_en_factura_comercial`, `rol_en_acuerdo_pago` |

> **Conclusión clave**: el modelo actual **no es minimalista**. Su problema no es la falta de granularidad sino **la ubicación incorrecta** (vive en `presupuestal` pero lo importan nómina, contabilidad y contratación). Cualquier rediseño que pierda esos `rol_en_X` introduce regresión.

### 1.2 Estado real de cada módulo

| Módulo | Mecanismo (verificado) | Archivos | Diagnóstico |
|---|---|---|---|
| Presupuestal | `ResponsableDocumento` (dueño del modelo) | [responsable_documento.py](backend/apps/presupuestal/infrastructure/models/responsable_documento.py), [responsables/views.py](backend/apps/presupuestal/presentation/api/responsables/views.py) | ✅ Funcional, mal ubicado |
| Nómina | Importa `ResponsableDocumento` desde `presupuestal` | [nomina_views.py L1323](backend/apps/nomina/presentation/api/nomina_views.py#L1323), [L2791](backend/apps/nomina/presentation/api/nomina_views.py#L2791), [L3148](backend/apps/nomina/presentation/api/nomina_views.py#L3148) | ❌ Dependencia cruzada |
| Contabilidad | `FirmanteComprobanteEgreso` (snapshot dedicado al comprobante de egreso) | [comprobante_egreso_nomina_model.py L144](backend/apps/contabilidad/infrastructure/models/comprobante_egreso_nomina_model.py#L144) | ⚠️ Bueno como snapshot, pero solo cubre comprobante egreso |
| Contratación | `getattr(empresa, 'representante_legal', '')` | [documento_context_builder.py L326](backend/apps/contratacion/application/services/documento_context_builder.py#L326), [L363](backend/apps/contratacion/application/services/documento_context_builder.py#L363) | ❌ Solo 1 firmante posible |
| Comercial | Sin manejo explícito | — | ❌ No implementado |
| Deudores | Sin manejo explícito | — | ❌ No implementado |

### 1.3 Lo que falta funcionalmente

- **Tipos**: agregar `REPRESENTANTE_LEGAL`, `JEFE_JURIDICO`, `JEFE_CARTERA`, `RESPONSABLE_COMERCIAL`. (`SUPERVISOR`, `GERENTE` y `JEFE_NOMINA` ya existen y se reasignan según mapping de §7.)
- **Tipo de vínculo** (planta / OPS / provisional): no existe.
- **Campos OPS** (n° contrato, fechas): no existen.
- **Tarjeta profesional** (para contadores firmando estados financieros): no existe.
- **Snapshot inmutable** con hash de integridad: solo parcial en `FirmanteComprobanteEgreso`, no estandarizado.

---

## 2. Investigación normativa

> Se mantiene íntegra de v1 (validada): Decreto 111/1996, Resolución DIAN 0013/2021, Ley 43/1990 art. 35, Ley 80/1993, Decreto 1082/2015 art. 2.2.1.1.2.1.1, Ley 142/1994, Ley 1066/2006. Resumida en §8 (matriz maestra).

**Conclusión normativa relevante para el modelo**:
1. Una persona puede ostentar varios roles institucionales simultáneamente (municipios pequeños).
2. Un OPS puede aparecer firmando en la práctica; el sistema **no debe bloquearlo**, pero sí marcarlo visualmente.
3. Documentos legales (CDP, RP, contratos, nómina DIAN) requieren **trazabilidad inmutable** del firmante en el momento de la generación.

---

## 3. Decisiones de arquitectura (ADRs)

### ADR-001 · Ubicación del modelo: `apps/configuracion/models.py` (flat)

**Contexto**: la app `configuracion` no usa estructura DDD; tiene `models.py` plano. El resto de apps (`presupuestal`, `nomina`, …) sí usan DDD (`domain/`, `application/`, `infrastructure/`, `presentation/`).

**Decisión**: ubicar `ResponsableSistema` en `apps/configuracion/models.py` siguiendo el estilo actual de la app. **No** introducir DDD parcial.

**Justificación**: el modelo es de configuración (sin lógica de dominio compleja). Migrar `configuracion` entera a DDD está fuera del alcance de este cambio. Mezclar dos arquitecturas dentro de la misma app aumentaría la deuda técnica.

**Consecuencia**: si en el futuro se decide migrar `configuracion` a DDD, este modelo se moverá junto con el resto.

---

### ADR-002 · Granularidad: tabla M:N documento×rol (no array de módulos)

**Contexto**: v1 propuso `modulos_aplicables: JSONField`. Eso pierde granularidad (un responsable puede ser `APROBO` en CDP y `REVISO` en RP simultáneamente).

**Decisión**: dos modelos:
- `ResponsableSistema`: persona + tipo institucional + datos de vínculo.
- `ResponsableRolDocumento`: M:N (responsable, tipo_documento, rol). Reemplaza los 18 campos `rol_en_X` por filas.

**Justificación**: data, no schema. Permite agregar nuevos tipos de documento sin migración. Soporta múltiples roles del mismo responsable en el mismo documento.

---

### ADR-003 · Snapshot inmutable: `AsignacionResponsableDocumento` reemplaza `FirmanteComprobanteEgreso`

**Contexto**: ya existe `FirmanteComprobanteEgreso` (solo para comprobante de egreso de nómina). Es el patrón correcto pero no generalizado.

**Decisión**: el nuevo `AsignacionResponsableDocumento` es **el único** modelo de snapshot. `FirmanteComprobanteEgreso` se migra a este modelo y se deprecia.

**Justificación**: un solo lugar para auditoría legal. Hash SHA-256 calculado en `save()`. Override que prohíbe UPDATE/DELETE. Trigger PostgreSQL adicional como defensa en profundidad.

---

### ADR-004 · Sin `enum TODOS` en módulos aplicables

**Contexto**: v1 mezclaba "lista vacía = todos los módulos" con un valor explícito `TODOS` en el enum.

**Decisión**: con M:N (ADR-002), el problema desaparece. Si no hay filas en `ResponsableRolDocumento` → no aplica a ningún documento. Si hay filas → aplica a esos documentos. Sin valores especiales.

---

## 4. Modelo de datos (versión final)

> Ubicación: `backend/apps/configuracion/models.py` (siguiendo ADR-001).

### 4.1 Enums

```python
from django.db import models


class TipoVinculo(models.TextChoices):
    EMPLEADO_PLANTA    = 'PLANTA',             'Empleado de Planta'
    PROVISIONAL        = 'PROVISIONAL',        'Empleado Provisional'
    TRABAJADOR_OFICIAL = 'TRABAJADOR_OFICIAL', 'Trabajador Oficial'
    OPS                = 'OPS',                'Contratista OPS'
    COMISION           = 'COMISION',           'Funcionario en Comisión'
    OTRO               = 'OTRO',               'Otro'


class TipoResponsable(models.TextChoices):
    # Autoridad
    REPRESENTANTE_LEGAL  = 'REPRESENTANTE_LEGAL',  'Representante Legal'
    ORDENADOR_GASTO      = 'ORDENADOR_GASTO',      'Ordenador del Gasto'
    ORDENADOR_DELEGADO   = 'ORDENADOR_DELEGADO',   'Ordenador del Gasto (Delegado)'
    # Financieros
    JEFE_PRESUPUESTO     = 'JEFE_PRESUPUESTO',     'Jefe de Presupuesto'
    CONTADOR             = 'CONTADOR',             'Contador'
    TESORERO             = 'TESORERO',             'Tesorero'
    REVISOR_FISCAL       = 'REVISOR_FISCAL',       'Revisor Fiscal'
    # Administrativos
    SECRETARIO_GENERAL   = 'SECRETARIO_GENERAL',   'Secretario General'
    JEFE_JURIDICO        = 'JEFE_JURIDICO',        'Jefe Jurídico / Contratación'
    SUPERVISOR_CONTRATOS = 'SUPERVISOR_CONTRATOS', 'Supervisor de Contratos'
    JEFE_NOMINA          = 'JEFE_NOMINA',          'Jefe de Nómina'
    # Comerciales / SS.PP.
    JEFE_CARTERA         = 'JEFE_CARTERA',         'Jefe de Cartera'
    RESPONSABLE_COMERCIAL = 'RESPONSABLE_COMERCIAL', 'Responsable Comercial'
    OTRO                 = 'OTRO',                 'Otro'


class RolEnDocumento(models.TextChoices):
    ELABORO     = 'ELABORO',     'Elaboró'
    REVISO      = 'REVISO',      'Revisó'
    APROBO      = 'APROBO',      'Aprobó'
    VISTO_BUENO = 'VISTO_BUENO', 'Visto Bueno'
    FIRMO       = 'FIRMO',       'Firmó'  # Contratos / actos legales


class TipoDocumentoFirmable(models.TextChoices):
    """Catálogo de tipos de documento sobre los que se firma. Extender libremente."""
    # Presupuestal
    CDP = 'CDP', 'Certificado Disponibilidad Presupuestal'
    RP  = 'RP',  'Registro Presupuestal'
    OP  = 'OP',  'Obligación Presupuestal'
    PP  = 'PP',  'Pago Presupuestal'
    # Contabilidad
    COMPROBANTE_EGRESO = 'COMPROBANTE_EGRESO', 'Comprobante de Egreso'
    COMPROBANTE_PILA   = 'COMPROBANTE_PILA',   'Comprobante PILA'
    ESTADO_FINANCIERO  = 'ESTADO_FINANCIERO',  'Estado Financiero'
    INFORME_SSPD       = 'INFORME_SSPD',       'Informe SSPD'
    # Nómina
    COLILLA_NOMINA       = 'COLILLA_NOMINA',       'Colilla de Nómina'
    LIQUIDACION_LABORAL  = 'LIQUIDACION_LABORAL',  'Liquidación Laboral'
    PRIMA_CESANTIAS      = 'PRIMA_CESANTIAS',      'Prima / Cesantías'
    NOMINA_DIAN          = 'NOMINA_DIAN',          'Nómina Electrónica DIAN'
    # Contratación
    ESTUDIO_PREVIO          = 'ESTUDIO_PREVIO',          'Estudio Previo'
    CONTRATO                = 'CONTRATO',                'Contrato / Minuta'
    ACTA_INICIO             = 'ACTA_INICIO',             'Acta de Inicio'
    INFORME_SUPERVISION     = 'INFORME_SUPERVISION',     'Informe de Supervisión'
    ACTA_LIQUIDACION_CTO    = 'ACTA_LIQUIDACION_CTO',    'Acta de Liquidación de Contrato'
    # Comercial / Deudores
    FACTURA_COMERCIAL = 'FACTURA_COMERCIAL', 'Factura de Servicios'
    ACUERDO_PAGO      = 'ACUERDO_PAGO',      'Acuerdo de Pago'
    RESOLUCION_TARIFARIA = 'RESOLUCION_TARIFARIA', 'Resolución Tarifaria'
```

### 4.2 `ResponsableSistema` (configuración mutable)

```python
from django.contrib.postgres.indexes import GinIndex
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class ResponsableSistemaManager(models.Manager):
    """Manager que fuerza el filtro multi-tenant."""
    def for_request(self, request):
        empresa_id = getattr(getattr(request, 'user', None), 'empresa_id', None)
        if not empresa_id:
            raise PermissionDenied("Usuario sin empresa asignada")
        return self.filter(empresa_id=empresa_id)

    def activos_de(self, empresa, tipo_documento=None):
        qs = self.filter(empresa=empresa, es_activo=True).select_related('beneficiario')
        if tipo_documento:
            qs = qs.filter(roles_documento__tipo_documento=tipo_documento).distinct()
        return qs.order_by('orden_visualizacion', 'tipo_responsable')


class ResponsableSistema(models.Model):
    """
    Persona institucional autorizada para firmar documentos.
    Una misma persona puede tener varios registros (uno por rol institucional).
    """
    empresa = models.ForeignKey(
        'comun.Empresa', on_delete=models.CASCADE,
        related_name='responsables_sistema',
    )
    tipo_responsable = models.CharField(max_length=40, choices=TipoResponsable.choices)
    tipo_vinculo = models.CharField(
        max_length=30, choices=TipoVinculo.choices,
        default=TipoVinculo.EMPLEADO_PLANTA,
    )

    # Persona: vinculada a Beneficiarios o manual (XOR)
    beneficiario = models.ForeignKey(
        'beneficiarios.Beneficiario', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='roles_responsable',
    )
    nombre_manual = models.CharField(max_length=200, blank=True)
    cargo_manual = models.CharField(max_length=200, blank=True)

    # Datos profesionales (PII — ver §5 Seguridad)
    numero_tarjeta_profesional = models.CharField(max_length=30, blank=True)

    # OPS
    numero_contrato_ops = models.CharField(max_length=50, blank=True)
    fecha_inicio_ops    = models.DateField(null=True, blank=True)
    fecha_fin_ops       = models.DateField(null=True, blank=True)

    # Control
    es_activo = models.BooleanField(default=True)
    orden_visualizacion = models.PositiveIntegerField(default=0)
    observaciones = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ResponsableSistemaManager()

    class Meta:
        db_table = 'configuracion_responsable_sistema'
        verbose_name = 'Responsable del Sistema'
        verbose_name_plural = 'Responsables del Sistema'
        ordering = ['orden_visualizacion', 'tipo_responsable']
        indexes = [
            models.Index(fields=['empresa', 'es_activo', 'tipo_responsable']),
            models.Index(fields=['empresa', 'tipo_vinculo']),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(beneficiario__isnull=False) | ~Q(nombre_manual=''),
                name='responsable_tiene_persona',
            ),
        ]

    # ---- Validaciones de dominio ----
    def clean(self):
        if not self.beneficiario and not self.nombre_manual:
            raise ValidationError('Debe especificar un beneficiario o un nombre manual')
        if self.tipo_vinculo == TipoVinculo.OPS:
            if self.fecha_inicio_ops and self.fecha_fin_ops \
               and self.fecha_inicio_ops > self.fecha_fin_ops:
                raise ValidationError('fecha_inicio_ops > fecha_fin_ops')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    # ---- Display helpers ----
    @property
    def nombre_completo(self) -> str:
        if self.beneficiario:
            return self.beneficiario.nombre_completo
        return self.nombre_manual or self.get_tipo_responsable_display()

    @property
    def cargo(self) -> str:
        if self.cargo_manual:
            return self.cargo_manual
        if self.beneficiario and getattr(self.beneficiario, 'cargo', None):
            return self.beneficiario.cargo
        return self.get_tipo_responsable_display()

    @property
    def contrato_ops_vigente(self) -> bool:
        if self.tipo_vinculo != TipoVinculo.OPS:
            return True
        hoy = timezone.localdate()  # zona horaria del settings
        if self.fecha_inicio_ops and hoy < self.fecha_inicio_ops:
            return False
        if self.fecha_fin_ops and hoy > self.fecha_fin_ops:
            return False
        return True

    def __str__(self):
        return f'{self.get_tipo_responsable_display()} — {self.nombre_completo}'
```

### 4.3 `ResponsableRolDocumento` (M:N documento×rol — preserva granularidad existente)

```python
class ResponsableRolDocumento(models.Model):
    """
    Asignación: este responsable cumple este rol en este tipo de documento.
    Reemplaza los 18 campos `rol_en_X` del modelo viejo por filas.
    """
    responsable = models.ForeignKey(
        ResponsableSistema, on_delete=models.CASCADE,
        related_name='roles_documento',
    )
    tipo_documento = models.CharField(max_length=40, choices=TipoDocumentoFirmable.choices)
    rol = models.CharField(max_length=20, choices=RolEnDocumento.choices)
    orden = models.PositiveIntegerField(
        default=0,
        help_text='Orden de aparición de este rol en el documento (0 = primero)',
    )

    class Meta:
        db_table = 'configuracion_responsable_rol_documento'
        ordering = ['tipo_documento', 'orden']
        constraints = [
            models.UniqueConstraint(
                fields=['responsable', 'tipo_documento', 'rol'],
                name='uniq_responsable_doc_rol',
            ),
        ]
        indexes = [
            models.Index(fields=['tipo_documento', 'rol']),
        ]
```

### 4.4 `AsignacionResponsableDocumento` (snapshot inmutable — reemplaza `FirmanteComprobanteEgreso`)

```python
import hashlib


class AsignacionResponsableDocumentoManager(models.Manager):
    def crear_snapshot(self, *, responsable, modulo, tipo_documento,
                       documento_numero, documento_id, rol, empresa):
        """Único punto de creación — fuerza snapshot consistente."""
        return self.create(
            responsable=responsable,
            empresa=empresa,
            nombre=responsable.nombre_completo,
            cargo=responsable.cargo,
            tipo_responsable=responsable.tipo_responsable,
            tipo_vinculo=responsable.tipo_vinculo,
            modulo=modulo,
            tipo_documento=tipo_documento,
            documento_numero=documento_numero,
            documento_id=documento_id,
            rol=rol,
        )


class AsignacionResponsableDocumento(models.Model):
    """
    Registro inmutable de quién firmó qué documento.
    Snapshot del responsable al momento de la generación.
    Hash SHA-256 garantiza integridad. UPDATE/DELETE bloqueados.
    """
    responsable = models.ForeignKey(
        ResponsableSistema, on_delete=models.SET_NULL,
        null=True, related_name='asignaciones_documentos',
    )
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.PROTECT)

    # Snapshot
    nombre = models.CharField(max_length=200)
    cargo = models.CharField(max_length=200)
    tipo_responsable = models.CharField(max_length=40)
    tipo_vinculo = models.CharField(max_length=30, blank=True)

    # Documento
    modulo = models.CharField(max_length=30)
    tipo_documento = models.CharField(max_length=40, choices=TipoDocumentoFirmable.choices)
    documento_numero = models.CharField(max_length=50)
    documento_id = models.IntegerField(null=True, blank=True)

    rol = models.CharField(max_length=20, choices=RolEnDocumento.choices)

    hash_integridad = models.CharField(max_length=64, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AsignacionResponsableDocumentoManager()

    class Meta:
        db_table = 'configuracion_asignacion_responsable_doc'
        ordering = ['-created_at']
        default_permissions = ('add', 'view')  # ni change ni delete
        indexes = [
            models.Index(fields=['empresa', 'modulo', 'tipo_documento', 'documento_numero']),
            models.Index(fields=['responsable', '-created_at']),
        ]

    def _payload_hash(self) -> str:
        partes = [
            self.nombre, self.cargo, self.tipo_responsable, self.tipo_vinculo,
            self.modulo, self.tipo_documento, self.documento_numero,
            str(self.documento_id or ''), self.rol,
        ]
        return hashlib.sha256('|'.join(partes).encode('utf-8')).hexdigest()

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionDenied('AsignacionResponsableDocumento es inmutable')
        self.hash_integridad = self._payload_hash()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied('AsignacionResponsableDocumento es inmutable')

    def verificar_integridad(self) -> bool:
        return self.hash_integridad == self._payload_hash()
```

**Defensa en profundidad — trigger PostgreSQL** (en migración de creación):

```sql
CREATE OR REPLACE FUNCTION asignacion_responsable_inmutable()
RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'configuracion_asignacion_responsable_doc es inmutable';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_asignacion_no_update
BEFORE UPDATE OR DELETE ON configuracion_asignacion_responsable_doc
FOR EACH ROW EXECUTE FUNCTION asignacion_responsable_inmutable();
```

---

## 5. Seguridad (consolidada)

| Riesgo | Mitigación |
|---|---|
| Snapshot mutable usado como evidencia legal | Hash SHA-256 + override `save`/`delete` + trigger PostgreSQL |
| PII (tarjeta profesional) sin proteger | Campo serializado **redactado** por defecto (`***1234`); sin redacción solo con permiso `responsables.ver_tarjeta_completa` |
| XSS via PDF (Jinja2 sin autoescape) | Validar `nombre_manual` con regex `^[A-Za-zÁ-ÿ0-9 .,'\-]+$`; auditar plantillas Jinja2 con `autoescape=True` |
| Inyección lógica via query param `tipo_documento=` vacío | ViewSet: validar contra `TipoDocumentoFirmable.values`, rechazar vacío en endpoints filtrables |
| Cross-tenant leak | Manager `for_request()` obligatorio; lint que prohíbe `ResponsableSistema.objects.filter(...)` sin pasar por manager |
| Logs con PII | Filtros de logging para no emitir `nombre_manual`, `numero_tarjeta_profesional` |

---

## 6. Performance

| Optimización | Implementación | Mejora estimada |
|---|---|---|
| Evitar N+1 en `_obtener_firmantes` | `select_related('beneficiario')` en manager `activos_de()` | -90% queries por cierre |
| Evitar full scan en filtros por documento | Índice compuesto en `ResponsableRolDocumento(tipo_documento, rol)` | seq scan → index scan |
| Cierres mensuales con miles de PDFs | Caché Redis 5 min (key `responsables:e{id}:d{tipo_documento}`); invalidar en signal post_save | -90% reads en cierres |
| Auditoría histórica creciendo | Índices compuestos + plan de archivado >5 años | Mantiene <50ms |

**Ejemplo de uso optimizado**:

```python
# Reemplaza el _obtener_firmantes actual de nomina_views.py
from django.core.cache import cache
from apps.configuracion.models import ResponsableSistema, TipoDocumentoFirmable

def obtener_firmantes(empresa, tipo_documento: str, limite: int = 3):
    cache_key = f'responsables:e{empresa.id}:d{tipo_documento}'
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    qs = ResponsableSistema.objects.activos_de(empresa, tipo_documento=tipo_documento)[:limite]
    firmantes = [
        {'nombre': r.nombre_completo, 'cargo': r.cargo,
         'tipo': r.get_tipo_responsable_display(),
         'es_ops': r.tipo_vinculo == 'OPS'}
        for r in qs
    ]
    cache.set(cache_key, firmantes, 300)
    return firmantes
```

---

## 7. Plan de migración

### 7.1 Mapping de tipos (completo, no 1:1 ingenuo)

```python
TIPO_MAP = {
    'ORDENADOR':         'ORDENADOR_GASTO',
    'CONTADOR':          'CONTADOR',
    'TESORERO':          'TESORERO',
    'JEFE_PRESUPUESTO':  'JEFE_PRESUPUESTO',
    'REVISOR_FISCAL':    'REVISOR_FISCAL',
    'SECRETARIO_GENERAL':'SECRETARIO_GENERAL',
    'SUPERVISOR':        'SUPERVISOR_CONTRATOS',
    'JEFE_NOMINA':       'JEFE_NOMINA',          # mantenido como tipo propio
    'GERENTE':           'REPRESENTANTE_LEGAL',  # con observación
    'OTRO':              'OTRO',
}
```

### 7.2 Mapping de campos `rol_en_X` → filas en `ResponsableRolDocumento`

```python
ROL_FIELDS_MAP = {
    'rol_en_cdp':                       'CDP',
    'rol_en_rp':                        'RP',
    'rol_en_obligacion':                'OP',
    'rol_en_pago':                      'PP',
    'rol_en_comprobante_egreso':        'COMPROBANTE_EGRESO',
    'rol_en_comprobante_pila':          'COMPROBANTE_PILA',
    'rol_en_nomina':                    'COLILLA_NOMINA',
    'rol_en_liquidacion_laboral':       'LIQUIDACION_LABORAL',
    'rol_en_prima_cesantias':           'PRIMA_CESANTIAS',
    'rol_en_estudio_previo':            'ESTUDIO_PREVIO',
    'rol_en_contrato':                  'CONTRATO',
    'rol_en_acta_inicio':               'ACTA_INICIO',
    'rol_en_informe_supervision':       'INFORME_SUPERVISION',
    'rol_en_acta_liquidacion_contrato': 'ACTA_LIQUIDACION_CTO',
    'rol_en_factura_comercial':         'FACTURA_COMERCIAL',
    'rol_en_acuerdo_pago':              'ACUERDO_PAGO',
}
```

### 7.3 Data migration con idempotencia + reverse + transacción

```python
# apps/configuracion/migrations/00XX_migrar_responsables.py
from django.db import migrations, transaction


def forwards(apps, schema_editor):
    Old = apps.get_model('presupuestal', 'ResponsableDocumento')
    Sis = apps.get_model('configuracion', 'ResponsableSistema')
    Rol = apps.get_model('configuracion', 'ResponsableRolDocumento')

    if Sis.objects.exists():
        return  # idempotente

    TIPO_MAP = { ... }     # como en 7.1
    ROL_FIELDS_MAP = { ... } # como en 7.2

    with transaction.atomic():
        for r in Old.objects.all().iterator(chunk_size=200):
            nuevo_tipo = TIPO_MAP.get(r.tipo_responsable, 'OTRO')
            obs = r.observaciones or ''
            if r.tipo_responsable not in TIPO_MAP:
                obs = f'[migrado: tipo original {r.tipo_responsable}] ' + obs

            sis = Sis.objects.create(
                empresa_id=r.empresa_id,
                tipo_responsable=nuevo_tipo,
                tipo_vinculo='PLANTA',
                beneficiario_id=r.beneficiario_id,
                nombre_manual=r.nombre_manual or '',
                cargo_manual=r.cargo_manual or '',
                es_activo=r.es_activo,
                orden_visualizacion=r.orden_visualizacion,
                observaciones=obs,
            )
            for campo_old, tipo_doc in ROL_FIELDS_MAP.items():
                rol = getattr(r, campo_old, None)
                if rol:
                    Rol.objects.create(
                        responsable=sis,
                        tipo_documento=tipo_doc,
                        rol=rol,
                    )


def reverse(apps, schema_editor):
    apps.get_model('configuracion', 'ResponsableRolDocumento').objects.all().delete()
    apps.get_model('configuracion', 'ResponsableSistema').objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ('configuracion', '00XX_responsables_modelo'),
        ('presupuestal', '<última migración>'),
    ]
    operations = [migrations.RunPython(forwards, reverse, atomic=False)]
```

### 7.4 Migración de `FirmanteComprobanteEgreso` → `AsignacionResponsableDocumento`

```python
def migrar_firmantes_comp_egreso(apps, _):
    Firm = apps.get_model('contabilidad', 'FirmanteComprobanteEgreso')
    Asig = apps.get_model('configuracion', 'AsignacionResponsableDocumento')
    for f in Firm.objects.select_related('comprobante').iterator():
        Asig.objects.create(
            responsable=None,   # original puede no apuntar a un ResponsableSistema
            empresa_id=f.comprobante.empresa_id,
            nombre=f.nombre,
            cargo=f.cargo,
            tipo_responsable=f.tipo or 'OTRO',
            tipo_vinculo='',
            modulo='CONTABILIDAD',
            tipo_documento='COMPROBANTE_EGRESO',
            documento_numero=f.comprobante.numero,
            documento_id=f.comprobante_id,
            rol=f.rol or 'FIRMO',
        )
```

> El `save()` con hash se ejecuta vía signal en migrations o se replica el cálculo aquí (mejor: usar `RunPython` que invoca `Asig(...).save()` mediante el modelo real, no el histórico, para que el override aplique).

### 7.5 Etapas de despliegue (feature flag)

| Etapa | Cambio | Riesgo |
|---|---|---|
| **E1** | Crear modelos nuevos + data migration. `ResponsableDocumento` sigue activo. | Mínimo |
| **E2** | Doble escritura: cuando se crea/edita `ResponsableDocumento`, se sincroniza a `ResponsableSistema`. Lecturas siguen del viejo. | Bajo |
| **E3** | Switch lectura: `_obtener_firmantes` y `documento_context_builder` leen del nuevo. Settings: `USE_NEW_RESPONSABLES = True`. | Medio (rollback = flag a False) |
| **E4** | Frontend: `ResponsablesConfigPage.tsx` migra al nuevo endpoint. URL vieja redirige. | Bajo |
| **E5** | Tras 1 sprint estable: marcar `ResponsableDocumento` como deprecado (warning en uso). | Mínimo |
| **E6** | Tras 1 release más: eliminar `ResponsableDocumento` y `FirmanteComprobanteEgreso`. | Bajo (backups) |

### 7.6 Actualizaciones en código

**Nómina** ([nomina_views.py](backend/apps/nomina/presentation/api/nomina_views.py) líneas 1323, 2791, 3148): reemplazar `_obtener_firmantes` por la función cacheada de §6.

**Contratación** ([documento_context_builder.py L326, L363](backend/apps/contratacion/application/services/documento_context_builder.py#L326)):

```python
from apps.configuracion.models import ResponsableSistema, TipoResponsable

rep = (ResponsableSistema.objects
       .filter(empresa=empresa, es_activo=True,
               tipo_responsable=TipoResponsable.REPRESENTANTE_LEGAL)
       .first())
representante = rep.nombre_completo if rep else getattr(empresa, 'representante_legal', '') or ''
```

**Contabilidad**: el snapshot ahora se crea con `AsignacionResponsableDocumento.objects.crear_snapshot(...)` en el momento de generar el comprobante.

---

## 8. Matriz maestra firmantes (data, no doc)

> **Importante**: esta tabla **se carga como seed** en `apps/configuracion/management/commands/seed_responsables_default.py`, no se mantiene en Markdown. Cada empresa puede editarla.

```python
DEFAULTS = [
    # (tipo_responsable, tipo_documento, rol, orden)
    ('JEFE_PRESUPUESTO',     'CDP', 'ELABORO', 0),
    ('ORDENADOR_GASTO',      'CDP', 'APROBO',  1),
    ('JEFE_PRESUPUESTO',     'RP',  'ELABORO', 0),
    ('ORDENADOR_GASTO',      'RP',  'APROBO',  1),
    ('CONTADOR',             'OP',  'ELABORO', 0),
    ('ORDENADOR_GASTO',      'OP',  'APROBO',  1),
    ('TESORERO',             'PP',  'ELABORO', 0),
    ('CONTADOR',             'PP',  'REVISO',  1),
    ('ORDENADOR_GASTO',      'PP',  'APROBO',  2),
    ('CONTADOR',             'COMPROBANTE_EGRESO', 'ELABORO', 0),
    ('TESORERO',             'COMPROBANTE_EGRESO', 'REVISO',  1),
    ('ORDENADOR_GASTO',      'COMPROBANTE_EGRESO', 'APROBO',  2),
    ('CONTADOR',             'ESTADO_FINANCIERO',  'FIRMO',   0),
    ('REPRESENTANTE_LEGAL',  'ESTADO_FINANCIERO',  'FIRMO',   1),
    ('REVISOR_FISCAL',       'ESTADO_FINANCIERO',  'FIRMO',   2),
    ('JEFE_JURIDICO',        'ESTUDIO_PREVIO',     'ELABORO', 0),
    ('ORDENADOR_GASTO',      'CONTRATO',           'FIRMO',   0),
    ('SUPERVISOR_CONTRATOS', 'INFORME_SUPERVISION','FIRMO',   0),
    ('REPRESENTANTE_LEGAL',  'RESOLUCION_TARIFARIA','FIRMO',  0),
    ('JEFE_CARTERA',         'ACUERDO_PAGO',       'ELABORO', 0),
    ('REPRESENTANTE_LEGAL',  'ACUERDO_PAGO',       'FIRMO',   1),
    ('REPRESENTANTE_LEGAL',  'NOMINA_DIAN',        'FIRMO',   0),
]
```

---

## 9. API REST

### 9.1 Endpoints

| Método | URL | Acción |
|---|---|---|
| GET | `/api/configuracion/responsables/` | Lista paginada filtrable por `tipo`, `tipo_documento`, `tipo_vinculo` |
| POST | `/api/configuracion/responsables/` | Crear |
| GET/PATCH/DELETE | `/api/configuracion/responsables/{id}/` | Detalle |
| GET | `/api/configuracion/responsables/firmantes/?tipo_documento=CDP` | Firmantes ordenados para un documento |
| POST | `/api/configuracion/responsables/{id}/roles/` | Asignar rol en tipo_documento |
| DELETE | `/api/configuracion/responsables/{id}/roles/{rol_id}/` | Quitar rol |
| GET | `/api/configuracion/asignaciones/` | Auditoría: filtrar por documento_numero / responsable / fechas |

### 9.2 Validación obligatoria de query params

```python
class FirmantesView(APIView):
    def get(self, request):
        tipo = request.query_params.get('tipo_documento', '').strip().upper()
        if not tipo:
            return Response({'detail': "tipo_documento requerido"}, status=400)
        if tipo not in TipoDocumentoFirmable.values:
            return Response({'detail': f"tipo_documento inválido: {tipo}"}, status=400)
        empresa = request.user.empresa
        firmantes = obtener_firmantes(empresa, tipo)
        return Response(firmantes)
```

---

## 10. Frontend

Cambios en [`ResponsablesConfigPage.tsx`](frontend/src/...):

1. Cambiar URL de admin: `/dashboard/presupuestal/responsables` → `/dashboard/configuracion/responsables`.
2. `TIPO_LABELS`: agregar 5 nuevos valores; mantener `JEFE_NOMINA`; `GERENTE` ya no aparece (mapeado en backend).
3. Nuevo selector multi-checkbox **"Documentos donde firma + rol"** (matriz documento × rol).
4. Selector de tipo de vínculo; campos OPS condicionales (`tipo_vinculo === 'OPS'`).
5. Badge visual amarillo cuando `tipo_vinculo === 'OPS'` en firmantes.

---

## 11. Estrategia de testing

### 11.1 Backend (pytest)

```python
# tests/configuracion/test_responsable_sistema.py
def test_constraint_persona_obligatoria():
    with pytest.raises(IntegrityError):
        ResponsableSistema.objects.create(empresa=e, tipo_responsable='OTRO')

def test_manager_for_request_filtra_empresa():
    # crear 2 empresas, request con user de empresa A → no ve empresa B

def test_asignacion_inmutable_save_doble_falla():
    a = AsignacionResponsableDocumento.objects.crear_snapshot(...)
    a.nombre = 'Otro'
    with pytest.raises(PermissionDenied):
        a.save()

def test_asignacion_hash_se_calcula_y_verifica():
    a = AsignacionResponsableDocumento.objects.crear_snapshot(...)
    assert a.verificar_integridad()

def test_contrato_ops_vigente_respeta_zona_horaria():
    # con TIME_ZONE='America/Bogota'

def test_data_migration_idempotente():
    # correr forwards 2 veces → no duplica

def test_data_migration_mapea_supervisor_a_supervisor_contratos():
    ...

def test_data_migration_preserva_rol_en_X():
    # crear ResponsableDocumento con rol_en_cdp=APROBO → tras migrar,
    # ResponsableRolDocumento(tipo_documento=CDP, rol=APROBO) existe

def test_obtener_firmantes_no_n_plus_1(django_assert_num_queries):
    with django_assert_num_queries(2):  # 1 SELECT + 1 cache
        obtener_firmantes(empresa, 'CDP')
```

### 11.2 Frontend (Vitest + Playwright)

- Vitest: form muestra/oculta campos OPS según `tipo_vinculo`.
- Playwright e2e: crear responsable → asignar rol en CDP → generar CDP → ver el responsable en el PDF.

### 11.3 Migración (manual, en stage)

1. Backup de `presupuestal_responsable_documento` y `contabilidad_firmante_comprobante_egreso`.
2. Correr migración en stage con datos reales.
3. Verificar conteos: `count(old) == count(new)` y `sum(rol_en_X != null) == count(ResponsableRolDocumento)`.
4. Verificar hashes: `Asignacion.verificar_integridad()` para todos los snapshots.
5. Tests e2e completos (cierre presupuestal + generación de nómina).

---

## 12. Plan de rollback

| Si falla en | Acción |
|---|---|
| **E1** (creación de modelos) | Migración reversa estándar (`migrate configuracion 00XX-1`) |
| **E2** (doble escritura) | Desactivar signals; datos viejos quedan canónicos |
| **E3** (switch lectura) | Setting `USE_NEW_RESPONSABLES = False` revierte sin redeploy |
| **E5** (post-deprecación) | Restore desde backup pre-E5 |

**Criterios de rollback automático**: error rate del endpoint `/firmantes/` > 1% en 5 min, o errores de hash en `verificar_integridad()` > 0.

---

## 13. Estimación de esfuerzo

| Tarea | Archivos | Complejidad | Esfuerzo |
|---|---|---|---|
| Modelos + migración inicial | 3 | Media | M |
| Data migration con tests | 2 | Alta | M |
| Adaptar `_obtener_firmantes` (3 sitios en nómina) | 1 | Baja | S |
| Adaptar `documento_context_builder` | 1 | Media | S |
| Migrar `FirmanteComprobanteEgreso` | 2 | Media | M |
| ViewSet + serializers + caché | 4 | Media | M |
| Frontend (matriz documento×rol + OPS) | 3 | Alta | L |
| Tests backend (pytest) | 5 | Media | M |
| Tests e2e (Playwright) | 2 | Media | S |
| Seed defaults | 1 | Baja | S |

> S=horas, M=día(s), L=varios días.

---

## 14. Decisión

**Recomendación**: aprobar el diseño v2 e implementar en las 6 etapas del §7.5 con feature flag `USE_NEW_RESPONSABLES`. La etapa E1 (crear modelos + data migration) se puede ejecutar en paralelo a otras tareas porque no impacta el código en uso.

**Próximo paso sugerido**: si el diseño se aprueba, abrir issues para E1 y E2 en el tracker; bloquear E3 hasta que E1+E2 estén verdes en stage por 1 sprint.

---

*Última actualización: 2026-04-30 (v2)*
