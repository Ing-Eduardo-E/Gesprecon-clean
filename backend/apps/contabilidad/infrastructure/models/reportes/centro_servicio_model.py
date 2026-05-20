"""
Modelo: Centro de Servicio Público
Normativa: Ley 142 de 1994 — Contabilidad separada por servicio

Mapeo de campos internos → reportes SUI:
  ┌────────────────────────┬────────────────────────────────────┐
  │ Campo DB (Gesprecon)   │ Campo en Reporte SUI               │
  ├────────────────────────┼────────────────────────────────────┤
  │ codigo                 │ SERVICIO (ACU/ALC/ASE/ADM)         │
  │ nombre                 │ Nombre del servicio en reporte      │
  │ porcentaje_distribucion│ Factor de prorrateo gastos comunes  │
  │ empresa.nit            │ NIT en cabecera XBRL/FC            │
  └────────────────────────┴────────────────────────────────────┘

Uso: Se vincula con AsientoContable para distribuir
     costos/ingresos por servicio.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.comun.models.empresa import Empresa


class TipoServicioPublico(models.TextChoices):
    """
    Servicios públicos domiciliarios según Ley 142/1994
    Los códigos deben coincidir exactamente con los usados por el SUI.
    """
    ACUEDUCTO = 'ACU', 'Acueducto'
    ALCANTARILLADO = 'ALC', 'Alcantarillado'
    ASEO = 'ASE', 'Aseo'
    ADMINISTRACION = 'ADM', 'Administración (gastos compartidos)'


class CentroServicio(models.Model):
    """
    Separación contable por servicio público domiciliario.
    
    Cada asiento contable puede vincularse a un CentroServicio para
    permitir la generación de estados financieros separados por servicio,
    como lo exige el SUI / Superservicios.
    
    Mapeo con reportes:
    ───────────────────
    SUI XBRL anual     → usa CentroServicio.codigo como filtro de servicio
    SUI IFE trimestral  → filtra asientos por centro_servicio_id
    FC01 (gastos)       → agrupa gastos.centro_servicio = ACU/ALC/ASE
    FC09 (costo ventas) → suma costos.centro_servicio = ACU/ALC/ASE
    """
    id = models.AutoField(primary_key=True)
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='centros_servicio',
        help_text="Empresa a la que pertenece este centro de servicio"
    )
    
    codigo = models.CharField(
        max_length=3,
        choices=TipoServicioPublico.choices,
        verbose_name="Código del Servicio",
        help_text="ACU=Acueducto, ALC=Alcantarillado, ASE=Aseo, ADM=Administración"
    )
    
    nombre = models.CharField(
        max_length=100,
        verbose_name="Nombre del Servicio",
        help_text="Ej: 'Servicio de Acueducto'"
    )
    
    porcentaje_distribucion = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% distribución gastos compartidos",
        help_text="Porcentaje de prorrateo para distribuir gastos de ADM a este servicio"
    )
    
    activo = models.BooleanField(
        default=True,
        help_text="Indica si el servicio está activo para registro contable"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_centro_servicio'
        unique_together = ('empresa', 'codigo')
        verbose_name = 'Centro de Servicio'
        verbose_name_plural = 'Centros de Servicio'
        ordering = ['empresa', 'codigo']

    def __str__(self):
        return f"{self.get_codigo_display()} - {self.nombre}"
