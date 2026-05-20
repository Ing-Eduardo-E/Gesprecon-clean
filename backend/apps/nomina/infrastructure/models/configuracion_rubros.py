"""
Modelo ConfiguracionRubroNomina
Mapea grupos de gasto de nomina a rubros presupuestales.

Grupos granulares (v2) — cada concepto nómina → su propio rubro presupuestal:
  Servicios Personales  : SALARIOS, HORAS_EXTRAS
  Prestaciones Sociales : CESANTIAS, INT_CESANTIAS, PRIMA_SERVICIOS,
                          PRIMA_NAVIDAD, PRIMA_VAC, VACACIONES,
                          BONO_SERVICIOS, BONO_RECREACION
  Seguridad Social PILA : SS_SALUD, SS_PENSION, SS_ARL
  Parafiscales          : PARA_CAJA, PARA_ICBF, PARA_SENA, PARA_ESAP, PARA_MEN

Grupos legacy (v1 — mantenidos para retrocompatibilidad):
  PRESTACIONES, PARAFISCALES, SEG_SOCIAL
"""
from apps.comun.models import Empresa
from django.db import models


class GrupoGasto(models.TextChoices):
    # ── SERVICIOS PERSONALES ──────────────────────────────────────────────────
    SALARIOS          = 'SALARIOS',          'Sueldos y Jornales'
    HORAS_EXTRAS      = 'HORAS_EXTRAS',      'Horas Extras y Recargos'
    AUX_TRANSPORTE    = 'AUX_TRANSPORTE',    'Auxilio de Transporte'
    SUB_ALIMENTACION  = 'SUB_ALIMENTACION',  'Subsidio de Alimentación'

    # ── PRESTACIONES SOCIALES ────────────────────────────────────────────────
    CESANTIAS         = 'CESANTIAS',         'Cesantías'
    INT_CESANTIAS     = 'INT_CESANTIAS',     'Intereses s/ Cesantías'
    PRIMA_SERVICIOS   = 'PRIMA_SERVICIOS',   'Prima de Servicios'
    PRIMA_NAVIDAD     = 'PRIMA_NAVIDAD',     'Prima de Navidad'
    PRIMA_VAC         = 'PRIMA_VAC',         'Prima de Vacaciones'
    VACACIONES        = 'VACACIONES',        'Vacaciones'
    BONO_SERVICIOS    = 'BONO_SERVICIOS',    'Bonificación por Servicios Prestados'
    BONO_RECREACION   = 'BONO_RECREACION',   'Bonificación Especial por Recreación'

    # ── SEGURIDAD SOCIAL PATRONAL (Planilla PILA) ────────────────────────────
    SS_SALUD   = 'SS_SALUD',   'Salud Patronal (EPS 8.5%)'
    SS_PENSION = 'SS_PENSION', 'Pensión Patronal (AFP 12%)'
    SS_ARL     = 'SS_ARL',     'Riesgos Laborales (ARL)'

    # ── CONTRIBUCIONES PARAFISCALES ──────────────────────────────────────────
    PARA_CAJA = 'PARA_CAJA', 'Caja de Compensación (4%)'
    PARA_ICBF = 'PARA_ICBF', 'ICBF (3%)'
    PARA_SENA = 'PARA_SENA', 'SENA (0.5%)'
    PARA_ESAP = 'PARA_ESAP', 'ESAP (0.5%)'
    PARA_MEN  = 'PARA_MEN',  'Ministerio de Educación (1%)'

    # ── GRUPOS LEGACY v1 (retrocompatibilidad) ───────────────────────────────
    PRESTACIONES = 'PRESTACIONES', '[Legacy] Prestaciones Sociales'
    PARAFISCALES = 'PARAFISCALES', '[Legacy] Aportes Parafiscales'
    SEG_SOCIAL   = 'SEG_SOCIAL',   '[Legacy] Seguridad Social'


class ConfiguracionRubroNomina(models.Model):
    """
    Mapea (empresa, vigencia, grupo_gasto) a un rubro presupuestal.

    Para entidades PÚBLICAS: centro_costos = None (una config por grupo).
    Para EICE: centro_costos = FK a CentroCostoModel (una config por grupo × servicio).
    """
    empresa  = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='configuraciones_rubros_nomina')
    vigencia = models.PositiveIntegerField(verbose_name='Anio fiscal')
    grupo    = models.CharField(max_length=16, choices=GrupoGasto.choices, verbose_name='Grupo de Gasto')
    centro_costos = models.ForeignKey(
        'centros_costos.CentroCostoModel',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='Centro de Costos',
        related_name='configuraciones_rubros_nomina',
        limit_choices_to={'activo': True},
        help_text='Solo para EICE. Null para entidades públicas.',
    )
    rubro    = models.ForeignKey('presupuestal.RubroPresupuestal', on_delete=models.PROTECT, related_name='configuraciones_nomina')
    activo   = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_configuracion_rubros'
        verbose_name = 'Configuracion Rubro Nomina'
        verbose_name_plural = 'Configuraciones de Rubros de Nomina'
        # centro_costos=None para públicas | centro_costos='ACU'/'ALC'/'ASE' para EICE
        unique_together = [['empresa', 'vigencia', 'grupo', 'centro_costos']]

    def __str__(self):
        cc = f' [{self.centro_costos}]' if self.centro_costos else ''
        return f"{self.empresa.nombre} - {self.vigencia} - {self.get_grupo_display()}{cc}"