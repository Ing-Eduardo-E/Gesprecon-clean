# ANÁLISIS DEL MÓDULO DE NÓMINA Y SU INTEGRACIÓN CON EL MÓDULO PRESUPUESTAL

**Fecha:** 2026-02-24
**Objetivo:** Revisar estado actual del módulo de nómina y su integración con presupuestal, enfocado en soporte para Entidades Públicas y EICE.

---

## 1. RESUMEN EJECUTIVO

### Estado Actual: **PARCIALMENTE IMPLEMENTADO**

El módulo de nómina tiene una estructura de datos sólida que soporta tanto Entidades Públicas como EICE. El caso de uso `CrearDocumentosPresupuestalesNominaUseCase` ya implementa:

✅ **COMPLETADO:**
1. Diferenciación entre PÚBLICA (1 centro de costos) y EICE (4 centros)
2. Configuración de rubros por `(grupo, centro_costos)` para EICE
3. Prorrateo de empleados PRORRATEADA según `ProrrateoCentroCostos`
4. Asignación DIRECTA de empleados a un centro específico
5. Cálculo de totales desagregados por `(grupo, centro_costos)`
6. Creación de CDP con detalles por cada combinación
7. Creación de RP (actualmente 1 por período)

⚠️ **PENDIENTE:**
1. Para EICE, el modelo actual crea **UN solo RP por período** en lugar de **12 RPs** (3 tipos × 4 centros)
2. No hay vista previa de distribución por centro de costos antes de generar CDP/RP
3. El RP único para EICE no permite trazabilidad individual por servicio

---

## 2. ESTRUCTURA DE DATOS ACTUAL

### 2.1. Tipos de Empresa

| Tipo | Descripción | Centros de Costos |
|------|-------------|-------------------|
| **PÚBLICA** | Empresa Pública Descentralizada | 1 solo (sin centro_costos) |
| **EICE** | Empresa Industrial y Comercial del Estado | 4: ACU, ALC, ASE, ADM |

**Fuente:** `backend/apps/comun/models/empresa.py`

```python
class TipoEmpresa(models.TextChoices):
    PUBLICA = 'PUBLICA', 'Empresa Pública Descentralizada'
    EICE = 'EICE', 'Empresa Industrial y Comercial del Estado'

@property
def es_eice(self):
    return self.tipo == TipoEmpresa.EICE
```

### 2.2. Centros de Costos Definidos

```python
# apps/nomina/infrastructure/models/configuracion_rubros.py
CC_CHOICES = [
    ('ACU', 'Acueducto'),
    ('ALC', 'Alcantarillado'),
    ('ASE', 'Aseo'),
    ('ADM', 'Administrativo'),
]
```

### 2.3. Configuración de Rubros (Mapeo Nómina → Presupuesto)

```python
class ConfiguracionRubroNomina(models.Model):
    empresa = models.ForeignKey(Empresa, ...)
    vigencia = models.PositiveIntegerField()
    grupo = models.CharField(choices=GrupoGasto.choices)  # Ej: SALARIOS, CESANTIAS, etc.
    centro_costos = models.CharField(choices=CC_CHOICES, null=True, blank=True)
    rubro = models.ForeignKey('presupuestal.RubroPresupuestal', ...)
    activo = models.BooleanField(default=True)

    class Meta:
        unique_together = [['empresa', 'vigencia', 'grupo', 'centro_costos']]
```

**Clave:** `centro_costos = None` para PÚBLICA, `ACU|ALC|ASE|ADM` para EICE

### 2.4. Prorrateo de Centros de Costos (Solo EICE)

```python
class ProrrateoCentroCostos(models.Model):
    empresa = models.OneToOneField(Empresa, ...)
    porcentaje_acueducto = models.DecimalField(max_digits=5, decimal_places=2)
    porcentaje_alcantarillado = models.DecimalField(max_digits=5, decimal_places=2)
    porcentaje_aseo = models.DecimalField(max_digits=5, decimal_places=2)
    porcentaje_administrativo = models.DecimalField(max_digits=5, decimal_places=2)

    def distribucion_activa(self):
        """Retorna dict {cc_code: porcentaje_decimal} solo para servicios con pct > 0"""
        return {cc: pct for cc, pct in mapping.items() if pct and pct > 0}

    def clean(self):
        total = porcentaje_acueducto + porcentaje_alcantarillado + porcentaje_aseo + porcentaje_administrativo
        if total != Decimal('100'):
            raise ValidationError('Los porcentajes deben sumar exactamente 100%')
```

### 2.5. Empleado con Asignación de Centro de Costos

```python
class Empleado(models.Model):
    class TipoAsignacionCC(models.TextChoices):
        DIRECTA = 'DIRECTA', 'Directo a un servicio (operativo)'
        PRORRATEADA = 'PRORRATEADA', 'Prorrateo entre servicios (administrativo)'

    centro_costo = models.CharField(choices=CC_CHOICES, null=True, blank=True)
    tipo_asignacion_cc = models.CharField(choices=TipoAsignacionCC.choices, null=True, blank=True)

    def clean(self):
        if self.empresa.es_eice and self.tipo_asignacion_cc == 'DIRECTA' and not self.centro_costo:
            raise ValidationError('Obligatorio para empleados con asignación directa en EICE')
```

### 2.6. Período de Nómina con Documentos Presupuestales

```python
class PeriodoNomina(models.Model):
    cdp = models.ForeignKey('presupuestal.CDP', null=True, ...)
    rp = models.ForeignKey('presupuestal.RP', null=True, ...)
    op = models.ForeignKey('presupuestal.OP', null=True, ...)

    # Campos retroactivos para documentos físicos
    fecha_cdp = models.DateField(null=True, blank=True)
    fecha_rp = models.DateField(null=True, blank=True)
    fecha_op = models.DateField(null=True, blank=True)
    numero_cdp_nomina = models.CharField(max_length=30, null=True, blank=True)
    numero_rp_nomina = models.CharField(max_length=30, null=True, blank=True)
    numero_op_nomina = models.CharField(max_length=30, null=True, blank=True)
```

---

## 3. INCONVENIENTE IDENTIFICADO

### Problema Principal: RP Único para EICE

**Estado actual:** Cuando se calcula una nómina para una EICE, el sistema crea:
- 1 CDP con ~52 detalles (13 grupos × 4 centros)
- **1 RP único** con ~52 detalles (agregando todos los centros)

**Problema:** Según el modelo de presupuesto EICE analizado (`Presupuesto_Gastos.xlsx`), cada servicio (ACU, ALC, ASE, ADM) debe tener sus propios documentos presupuestales para trazabilidad contable.

**Análisis del modelo EICE:**
```
Estructura del presupuesto (desde Presupuesto_Gastos.xlsx):
┌─────────────────────────────────────────────────────────────────┐
│ P.GASTOS                                                   │
│                                                              │
│ CUENTA   CODIGO            Centro Costos   NOMBRE            │
│ ─────────────────────────────────────────────────────────────    │
│ M        2                  -          GASTOS              │
│ M        2.1                -          FUNCIONAMIENTO       │
│ M        2.1.1              -          GASTOS DE PERSONAL  │
│ A        2.1.1.01.01.01.01  ac        Sueldo básico-ACU  │
│ A        2.1.1.01.01.01.02  al        Sueldo básico-ALC  │
│ A        2.1.1.01.01.01.03  as        Sueldo básico-ASE  │
│ ...                                                       │
└─────────────────────────────────────────────────────────────────┘
```

**Distribución observada en el modelo:**
- ACU: $940,777,194 (41.28%)
- ALC: $509,341,804 (22.35%)
- ASE: $829,160,916 (36.38%)
- ADM: distribuido entre los 3 servicios (no como centro independiente en el presupuesto)

**Nota importante:** En el modelo EICE analizado, el centro **ADM (Administrativo)** NO existe como tal. Los costos administrativos se prorratean entre ACU, ALC y ASE.

### Necesidad del Negocio:

Para una EICE, se requiere:

```
Período de Nómina EICE (Febrero 2025)
    │
    ├── CDP Principal (agrupa TODOS los rubros de TODOS los servicios)
    │       └── Detalles por (grupo, cc):
    │           - SALARIOS-ACU
    │           - SALARIOS-ALC
    │           - SALARIOS-ASE
    │           - CESANTIAS-ACU
    │           - CESANTIAS-ALC
    │           - CESANTIAS-ASE
    │           - ... (13 grupos × 3 servicios = 39 detalles)
    │
    └── RPs por (tipo_gasto, servicio) [3 tipos × 3 servicios = 9 RPs]
            │
            ├── Salarios
            │   ├── RP-SALARIOS-ACU
            │   ├── RP-SALARIOS-ALC
            │   └── RP-SALARIOS-ASE
            │
            ├── Prestaciones
            │   ├── RP-PRESTACIONES-ACU
            │   ├── RP-PRESTACIONES-ALC
            │   └── RP-PRESTACIONES-ASE
            │
            └── Parafiscales
                ├── RP-PARAFISCALES-ACU
                ├── RP-PARAFISCALES-ALC
                └── RP-PARAFISCALES-ASE
```

**Nota sobre ADM:** El centro ADM en el modelo de nómina representa empleados con `tipo_asignacion_cc = PRORRATEADA`. Sus costos se distribuyen entre ACU, ALC y ASE según el `ProrrateoCentroCostos`. Por lo tanto, no se crea un RP-ADM separado; el valor del ADM ya está prorrateado en los 3 servicios.

---

## 4. ANÁLISIS DEL CASO DE USO ACTUAL

### Código: `crear_documentos_presupuestales_use_case.py`

#### Parte que funciona correctamente:

```python
def _calcular_totales_eice(self, empresa, vigencia: int, configs, nominas):
    """Entidad EICE: agrupa por (GrupoGasto, centro_costos)."""
    config_map = {(c.grupo, c.centro_costos): c for c in configs}
    prorrateo = getattr(empresa, 'prorrateo_centro_costos', None)
    distribucion_admin = prorrateo.distribucion_activa() if prorrateo else {}
    totales: dict = {}

    for nomina in nominas:
        empleado = nomina.empleado
        tipo_cc = getattr(empleado, 'tipo_asignacion_cc', None)
        cc_emp = getattr(empleado, 'centro_costo', None)

        for grupo, calc_fn in GRUPO_CAMPOS.items():
            valor_nomina = calc_fn(nomina)
            if not valor_nomina or valor_nomina <= 0:
                continue

            if tipo_cc == 'DIRECTA' and cc_emp:
                clave = (grupo, cc_emp)
                if clave in config_map:
                    totales[clave] = totales.get(clave, Decimal('0')) + valor_nomina

            elif tipo_cc == 'PRORRATEADA' and distribucion_admin:
                # Distribuye según prorrateo
                for cc, pct in distribucion_admin.items():
                    clave = (grupo, cc)
                    if clave in config_map:
                        fraccion = (valor_nomina * Decimal(str(pct)) / Decimal('100'))
                        totales[clave] = totales.get(clave, Decimal('0')) + fraccion
```

#### Parte que necesita modificación (creación de RPs):

```python
# ACTUAL (línea 213-237): Crea UN SOLO RP
rp = RegistroPresupuestal(
    empresa=empresa,
    vigencia_fiscal=vigencia,
    valor_cdp_total=valor_total,
    valor_contrato=valor_total,
    objeto_contrato=f"Nómina {periodo.get_tipo_periodo_display()} {periodo.mes:02d}/{vigencia}",
    # ...
)

# RPDetalleRubro por clave (agrega todos los detalles al único RP)
for clave, valor in totales_activos.items():
    config = config_map[clave]
    RPDetalleRubro.objects.create(
        rp=rp,
        rubro_presupuestal=config.rubro,
        valor=valor,
        porcentaje=(valor / valor_total * 100),
        created_by=self.usuario if hasattr(self.usuario, 'pk') else None,
    )
```

---

## 5. SOLUCIÓN PROPUESTA

### 5.1. Cambios en el Modelo de Datos

#### Opción A: Múltiples RPs con tabla intermedia

**Nuevo modelo:**
```python
# apps/nomina/infrastructure/models/nomina.py (adicionar)

class PeriodoNominaRP(models.Model):
    """Tabla intermedia para vincular múltiples RPs a un período."""
    periodo = models.ForeignKey(
        PeriodoNomina,
        on_delete=models.CASCADE,
        related_name='rps_asociados',
    )
    rp = models.ForeignKey(
        'presupuestal.RegistroPresupuestal',
        on_delete=models.CASCADE,
        related_name='periodo_nomina',
    )
    centro_costos = models.CharField(
        max_length=3,
        choices=CC_CHOICES,
        null=True,
        blank=True,
        help_text='Centro de costos asociado a este RP (solo para EICE)',
    )
    tipo_gasto_nomina = models.CharField(
        max_length=20,
        choices=[('SALARIOS', 'Salarios'), ('PRESTACIONES', 'Prestaciones'), ('PARAFISCALES', 'Parafiscales')],
        help_text='Tipo de gasto de nómina que representa este RP',
    )

    class Meta:
        db_table = 'nomina_periodo_rp'
        unique_together = [['periodo', 'rp']]
        indexes = [
            models.Index(fields=['periodo', 'centro_costos', 'tipo_gasto_nomina']),
        ]

    def __str__(self):
        return f"{self.periodo.codigo} - RP {self.rp.numero_rp} - {self.centro_costos or 'GLOBAL'}"
```

**Modificación a PeriodoNomina:**
```python
class PeriodoNomina(models.Model):
    # ... campos existentes ...

    # Reemplazar campos simples por relación muchos-a-muchos
    # cdp = models.ForeignKey(...)  # MANTENER (solo 1 CDP)
    # rp = models.ForeignKey(...)  # ELIMINAR
    # op = models.ForeignKey(...)  # MANTENER (solo 1 OP)

    # Nueva relación con RPs
    rps = models.ManyToManyField(
        'presupuestal.RegistroPresupuestal',
        through='PeriodoNominaRP',
        through_fields=('periodo', 'rp'),
        related_name='periodos_nomina',
        blank=True,
    )
```

#### Opción B: Múltiples RPs sin tabla intermedia (más simple)

**Modificación a PeriodoNomina:**
```python
class PeriodoNomina(models.Model):
    # ... campos existentes ...

    # MANTENER campos principales
    cdp = models.ForeignKey('presupuestal.CDP', null=True, blank=True, ...)
    rp_principal = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_principales', ...)
    op = models.ForeignKey('presupuestal.OP', null=True, blank=True, ...)

    # Nuevos campos para EICE
    rp_salarios_acu = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_salarios_acu', ...)
    rp_salarios_alc = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_salarios_alc', ...)
    rp_salarios_ase = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_salarios_ase', ...)

    rp_prestaciones_acu = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_prestaciones_acu', ...)
    rp_prestaciones_alc = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_prestaciones_alc', ...)
    rp_prestaciones_ase = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_prestaciones_ase', ...)

    rp_parafiscales_acu = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_parafiscales_acu', ...)
    rp_parafiscales_alc = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_parafiscales_alc', ...)
    rp_parafiscales_ase = models.ForeignKey('presupuestal.RP', null=True, blank=True, related_name='periodos_parafiscales_ase', ...)
```

**Recomendación:** Usar **Opción A** (tabla intermedia) porque:
1. Más escalable (si en el futuro se agregan más servicios)
2. Cumple principios de diseño DDD
3. No requiere modificación masiva de la estructura existente

### 5.2. Modificaciones al Caso de Uso

**Archivo:** `apps/nomina/application/use_cases/crear_documentos_presupuestales_use_case.py`

```python
@transaction.atomic
def ejecutar(self) -> PeriodoNomina:
    # ... código existente hasta crear CDP ...

    # Crear RPs
    if empresa.es_eice:
        # EICE: Un RP por (tipo_gasto, centro_costos)
        rps = self._crear_rps_eice(periodo, cdp, totales_activos, config_map)
    else:
        # Pública: Un RP por tipo_gasto
        rps = self._crear_rps_publica(periodo, cdp, totales_activos, config_map)

    return periodo

def _crear_rps_eice(self, periodo, cdp, totales, config_map):
    """Crea RPs separados para EICE: 3 tipos × 3 servicios = 9 RPs"""
    created_rps = []
    centros_servicios = ['ACU', 'ALC', 'ASE']  # ADM no crea RP, está prorrateado
    tipos_gasto = ['SALARIOS', 'PRESTACIONES', 'PARAFISCALES']

    # Agrupar totales por (tipo_gasto, centro_costos)
    # Primero mapear grupos a tipos
    grupos_por_tipo = {
        'SALARIOS': ['SALARIOS', 'HORAS_EXTRAS'],
        'PRESTACIONES': ['CESANTIAS', 'INT_CESANTIAS', 'PRIMA_SERVICIOS',
                        'PRIMA_NAVIDAD', 'PRIMA_VAC', 'VACACIONES',
                        'BONO_SERVICIOS', 'BONO_RECREACION'],
        'PARAFISCALES': ['SS_SALUD', 'SS_PENSION', 'SS_ARL',
                         'PARA_CAJA', 'PARA_ICBF', 'PARA_SENA',
                         'PARA_ESAP', 'PARA_MEN'],
    }

    for tipo in tipos_gasto:
        grupos = grupos_por_tipo[tipo]

        for cc in centros_servicios:
            # Calcular total para este tipo y servicio
            total_tipo_cc = Decimal('0')
            detalles_por_cc = []

            for grupo in grupos:
                clave = (grupo, cc)
                if clave in totales:
                    valor = totales[clave]
                    total_tipo_cc += valor
                    config = config_map[clave]

                    # Crear RPDetalleRubro
                    detalle = RPDetalleRubro.objects.create(
                        # Se creará cuando el RP exista
                        rubro_presupuestal=config.rubro,
                        valor=valor,
                        created_by=self.usuario,
                    )
                    detalles_por_cc.append(detalle)

            if total_tipo_cc > 0:
                # Crear RP
                rp = RegistroPresupuestal.objects.create(
                    empresa=periodo.empresa,
                    vigencia_fiscal=periodo.anio,
                    valor_cdp_total=total_tipo_cc,
                    valor_contrato=total_tipo_cc,
                    objeto_contrato=f"Nómina {periodo.codigo} - {tipo} - {cc}",
                    tipo_contrato='NOMINA',
                    tipo_compromiso='NO_CONTRACTUAL',
                    es_nomina=True,
                    fecha_inicio_contrato=periodo.fecha_inicio,
                    fecha_fin_contrato=periodo.fecha_fin,
                )

                # Vincular RP al CDP
                RPDetalleCDP.objects.create(
                    rp=rp,
                    cdp=cdp,
                    valor_comprometido=total_tipo_cc,
                    valor_disponible_cdp=total_tipo_cc,
                    created_by=self.usuario,
                )

                # Asignar detalles al RP
                for detalle in detalles_por_cc:
                    detalle.rp = rp
                    detalle.save()

                # Crear PeriodoNominaRP
                PeriodoNominaRP.objects.create(
                    periodo=periodo,
                    rp=rp,
                    centro_costos=cc,
                    tipo_gasto_nomina=tipo,
                )

                created_rps.append(rp)

    return created_rps

def _crear_rps_publica(self, periodo, cdp, totales, config_map):
    """Crea RPs para entidad pública: 1 por tipo_gasto"""
    tipos_gasto = {
        'SALARIOS': ['SALARIOS', 'HORAS_EXTRAS'],
        'PRESTACIONES': ['CESANTIAS', 'INT_CESANTIAS', 'PRIMA_SERVICIOS',
                        'PRIMA_NAVIDAD', 'PRIMA_VAC', 'VACACIONES',
                        'BONO_SERVICIOS', 'BONO_RECREACION'],
        'PARAFISCALES': ['SS_SALUD', 'SS_PENSION', 'SS_ARL',
                         'PARA_CAJA', 'PARA_ICBF', 'PARA_SENA',
                         'PARA_ESAP', 'PARA_MEN'],
    }

    created_rps = []

    for tipo, grupos in tipos_gasto.items():
        total_tipo = Decimal('0')
        detalles_por_tipo = []

        for grupo in grupos:
            clave = grupo  # Para pública, clave es solo el grupo
            if clave in totales:
                valor = totales[clave]
                total_tipo += valor
                config = config_map[clave]

                detalle = RPDetalleRubro.objects.create(
                    rubro_presupuestal=config.rubro,
                    valor=valor,
                    created_by=self.usuario,
                )
                detalles_por_tipo.append(detalle)

        if total_tipo > 0:
            rp = RegistroPresupuestal.objects.create(
                empresa=periodo.empresa,
                vigencia_fiscal=periodo.anio,
                valor_cdp_total=total_tipo,
                valor_contrato=total_tipo,
                objeto_contrato=f"Nómina {periodo.codigo} - {tipo}",
                tipo_contrato='NOMINA',
                es_nomina=True,
                fecha_inicio_contrato=periodo.fecha_inicio,
                fecha_fin_contrato=periodo.fecha_fin,
            )

            RPDetalleCDP.objects.create(
                rp=rp,
                cdp=cdp,
                valor_comprometido=total_tipo,
                valor_disponible_cdp=total_tipo,
                created_by=self.usuario,
            )

            for detalle in detalles_por_tipo:
                detalle.rp = rp
                detalle.save()

            PeriodoNominaRP.objects.create(
                periodo=periodo,
                rp=rp,
                centro_costos=None,  # Pública sin centro específico
                tipo_gasto_nomina=tipo,
            )

            created_rps.append(rp)

    return created_rps
```

### 5.3. Cambios en el Frontend

**Archivo:** `frontend/src/modules/nomina/pages/PeriodoNominaPage.tsx`

**Cambios requeridos:**

1. Mostrar múltiples RPs cuando la empresa es EICE
2. Agregar una sección de "Distribución por Centros de Costos"
3. Mostrar vista previa antes de generar documentos

```typescript
// Agregar al componente
interface RPInfo {
  id: number;
  numero: string;
  estado: string;
  centro_costos?: string;
  tipo_gasto?: string;
  valor: number;
}

// En el detalle del período
{periodo.empresa.tipo === 'EICE' && (
  <Card>
    <CardHeader>
      <CardTitle>RPs por Centro de Costos</CardTitle>
    </CardHeader>
    <CardContent>
      {/* Grid con 3 columnas: ACU, ALC, ASE */}
      {/* Cada columna muestra los 3 RPs (Salarios, Prestaciones, Parafiscales) */}
    </CardContent>
  </Card>
)}
```

**Archivo:** `frontend/src/modules/nomina/pages/ConfiguracionRubrosPage.tsx`

**Estado actual:** ✅ CORRECTO - El grid EICE ya existe y funciona adecuadamente.

El componente actual ya muestra:
- Una tabla con filas por concepto de nómina
- Columnas por centro de costos (ACU, ALC, ASE, ADM)
- Selector de rubro en cada celda
- Validación de que todos los conceptos estén configurados

---

## 6. MATRIZ DE REQUERIMIENTOS

| Requerimiento | Estado | Notas |
|---------------|---------|--------|
| Modelo Empleado con centro_costo | ✅ COMPLETO | Soporta DIRECTA y PRORRATEADA |
| ProrrateoCentroCostos | ✅ COMPLETO | Con validación suma 100% |
| ConfiguracionRubroNomina por (grupo, cc) | ✅ COMPLETO | Soporta EICE |
| Distribución de valores por (grupo, cc) | ✅ COMPLETO | Implementado en _calcular_totales_eice |
| CDP con detalles por (grupo, cc) | ✅ COMPLETO | CDP único con múltiples detalles |
| Múltiples RPs por período (EICE) | ❌ PENDIENTE | Actual: 1 RP, Necesario: 9 RPs |
| RP por tipo_gasto (Pública) | ❌ PENDIENTE | Actual: 1 RP, Necesario: 3 RPs |
| Vista previa distribución CC | ❌ PENDIENTE | Necesario antes de generar documentos |
| Frontend muestra RPs múltiples | ❌ PENDIENTE | Actual muestra 1 RP |
| Reabrir período anula RPs múltiples | ❌ PENDIENTE | Lógica de anulación inversa |

---

## 7. PLAN DE IMPLEMENTACIÓN

### Fase 1: Backend - Modelo de Datos (1 día)

1. Crear migración para `PeriodoNominaRP`
2. Actualizar `PeriodoNomina` con relación M2M
3. Crear migración para limpiar datos de prueba

### Fase 2: Backend - Caso de Uso (2 días)

1. Refactorizar `crear_documentos_presupuestales_use_case.py`
2. Implementar `_crear_rps_eice`
3. Implementar `_crear_rps_publica`
4. Actualizar serializers para incluir RPs múltiples

### Fase 3: Backend - Reabrir Período (1 día)

1. Actualizar lógica de reabrir para anular RPs múltiples
2. Validar orden inverso: PP → OP → RPs → CDP

### Fase 4: Frontend - Vista de RPs (2 días)

1. Actualizar `PeriodoNominaPage.tsx` para mostrar RPs múltiples
2. Crear componente de distribución por centros de costos
3. Actualizar serializers TypeScript

### Fase 5: Frontend - Vista Previa (1 día)

1. Crear endpoint backend para vista previa de distribución
2. Implementar modal de confirmación con distribución detallada
3. Agregar validación antes de generar documentos

**Total estimado:** 7 días de trabajo

---

## 8. DIAGRAMA DE SOLUCIÓN FINAL

```
┌─────────────────────────────────────────────────────────────────────┐
│ EMPRESA EICE                                                    │
├─────────────────────────────────────────────────────────────────────┤
│ Tipo: EICE                                                      │
│ Servicios: ACU, ALC, ASE (ADM prorrateado)                   │
└─────────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
   Empleado                  Empleado                  Empleado
   tipo_cc: DIRECTA           tipo_cc: DIRECTA           tipo_cc: PRORRATEADA
   centro: ACU                centro: ALC                centro: null
        │                           │                           │
        ▼                           ▼                           ▼
    ┌────────┐                 ┌────────┐            ┌──────────────────┐
    │ SALARIOS│                 │ SALARIOS│            │  SALARIOS       │
    │ = $1M  │                 │ = $0.5M │            │  = $2M          │
    └────────┘                 └────────┘            └──────────────────┘
        │                           │                   │
        │ 100% ACU                 │ 100% ALC          │ Prorrateo:
        ▼                           ▼                   │ ACU: 40%
    ┌────────┐                 ┌────────┐            │ ALC: 25%
    │ CDP    │                 │        │            │ ASE: 35%
    │ Detalle│                 │        │            └──────────────────┘
    │ (S,ACU)│                 │        │                     │
    │= $1M   │                 │        │        ┌────────────┴────────┐
    └────────┘                 └────────┘        │                     │
                                                 │ Prorrateado:        │
        RPs para este período:                     │ ACU: $800K         │
    ┌─────────────────────────────────────────┐        │ ALC: $500K         │
    │  RP-SALARIOS-ACU  $1.0M           │        │ ASE: $700K         │
    │  RP-SALARIOS-ALC  $0.5M           │        └────────────┬────────┘
    │  RP-SALARIOS-ASE  $0.7M           │                     │
    │                                     │   ┌────────────────┴────────┐
    │  RP-PRESTACIONES-ACU  $0.2M      │   │                        │
    │  RP-PRESTACIONES-ALC  $0.1M      │   │  CDP Detalles:         │
    │  RP-PRESTACIONES-ASE  $0.15M     │   │  (S,ACU) = $1.8M     │
    │                                     │   │  (S,ALC) = $0.6M     │
    │  RP-PARAFISCALES-ACU  $0.09M     │   │  (S,ASE) = $0.85M    │
    │  RP-PARAFISCALES-ALC  $0.05M     │   │  (P,ACU) = $0.29M...  │
    │  RP-PARAFISCALES-ASE  $0.07M     │   └─────────────────────────┘
    │                                     │
    └─────────────────────────────────────┘

    Total CDP: 39 detalles
    Total RPs: 9 (3 tipos × 3 servicios)
```

---

## 9. OBSERVACIONES ADICIONALES

1. **El centro ADM en el modelo de nómina NO es un centro operativo en el presupuesto.** Representa empleados administrativos cuyos costos se prorratean entre los 3 servicios operativos (ACU, ALC, ASE).

2. **El archivo Presupuesto_Gastos.xlsx muestra una estructura jerárquica** donde:
   - Registros tipo 'M' (Maestro) agrupan totales
   - Registros tipo 'A' (Asignación) desglosan por centro
   - Los centros activos son solo ACU, ALC, ASE (sin ADM)

3. **La configuración de rubros en ConfiguracionRubrosPage.tsx ya soporta EICE correctamente:**
   - Muestra grid de 4 columnas (ACU, ALC, ASE, ADM)
   - Cada celda puede tener un rubro diferente
   - Los grupos se mapean correctamente a los rubros presupuestales

4. **El prorrateo de ADM está bien implementado:**
   - `ProrrateoCentroCostos` valida que la suma sea 100%
   - El método `distribucion_activa()` retorna solo servicios con porcentaje > 0

---

## 10. CONCLUSIONES

### ✅ Lo que está bien implementado:

1. **Estructura de datos sólida** que soporta ambos tipos de empresa
2. **Configuración de rubros granular** por concepto y centro de costos
3. **Lógica de distribución** de empleados DIRECTA y PRORRATEADA
4. **Cálculo de totales** correctamente desagregados
5. **Frontend de configuración** con grid EICE completo

### ⚠️ Lo que falta implementar:

1. **Creación de múltiples RPs** por período (actualmente 1 solo)
2. **Trazabilidad por servicio** para EICE (necesario para contabilidad)
3. **Vista previa de distribución** antes de generar documentos
4. **Frontend que muestre** los múltiples RPs creados
5. **Lógica de reabrir** para anular RPs múltiples en orden inverso

### 🎯 Prioridad de implementación:

| Prioridad | Item | Complejidad |
|-----------|------|-------------|
| P0 | Múltiples RPs para EICE | Alta |
| P0 | Múltiples RPs para Pública | Media |
| P1 | Frontend mostrar RPs múltiples | Media |
| P1 | Vista previa de distribución | Media |
| P2 | Reabrir con anulación múltiple | Alta |

---

## 11. RECOMENDACIONES

1. **Implementar primero la Opción A** (tabla intermedia `PeriodoNominaRP`) porque es más escalable y sigue mejor las prácticas DDD.

2. **Mantener el centro ADM en la configuración de empleados** como opción de clasificación, pero **no crear RPs-ADM** porque sus valores ya están prorrateados en los otros 3 servicios.

3. **Validar con el usuario del negocio** si la estructura de 9 RPs por período es aceptable o si se requiere un formato diferente.

4. **Considerar agregar un indicador visual** en el frontend que muestre claramente cuántos RPs se crearán antes de confirmar el cálculo de nómina.

5. **Implementar tests** específicos para el caso EICE, validando:
   - La correcta distribución de empleados PRORRATEADA
   - La creación de los 9 RPs esperados
   - La sumatoria correcta de valores entre CDP y RPs
