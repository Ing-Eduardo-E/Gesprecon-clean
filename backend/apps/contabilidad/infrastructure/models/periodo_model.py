"""
Modelo de Período Contable
Períodos mensuales dentro de una vigencia fiscal
"""
from django.db import models
from django.core.exceptions import ValidationError
from apps.comun.models.empresa import Empresa


class EstadoPeriodo(models.TextChoices):
    ABIERTO = 'ABIERTO', 'Abierto'
    CERRADO = 'CERRADO', 'Cerrado'
    PENDIENTE = 'PENDIENTE', 'Pendiente de Apertura'


MESES = [
    (1, 'Enero'), (2, 'Febrero'), (3, 'Marzo'), (4, 'Abril'),
    (5, 'Mayo'), (6, 'Junio'), (7, 'Julio'), (8, 'Agosto'),
    (9, 'Septiembre'), (10, 'Octubre'), (11, 'Noviembre'), (12, 'Diciembre'),
]


class PeriodoContable(models.Model):
    """
    Período contable mensual dentro de una vigencia fiscal.
    
    Permite controlar la apertura y cierre de períodos para bloquear
    modificaciones a comprobantes contables ya cerrados.
    
    Normativa: Decreto 2649/1993 y RCP - CGN
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='periodos_contables',
        verbose_name='Empresa'
    )
    vigencia = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal',
        help_text='Año fiscal del período (ej: 2025)',
        db_index=True
    )
    mes = models.PositiveSmallIntegerField(
        choices=MESES,
        verbose_name='Mes'
    )
    estado = models.CharField(
        max_length=10,
        choices=EstadoPeriodo.choices,
        default=EstadoPeriodo.PENDIENTE,
        verbose_name='Estado'
    )

    # Control de apertura y cierre
    fecha_apertura = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Apertura'
    )
    fecha_cierre = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Cierre'
    )
    usuario_apertura = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='periodos_contables_abiertos',
        verbose_name='Abierto por'
    )
    usuario_cierre = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='periodos_contables_cerrados',
        verbose_name='Cerrado por'
    )

    # Observaciones del cierre
    notas_cierre = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas de Cierre'
    )

    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_periodo_contable'
        verbose_name = 'Período Contable'
        verbose_name_plural = 'Períodos Contables'
        unique_together = [('empresa', 'vigencia', 'mes')]
        ordering = ['vigencia', 'mes']
        indexes = [
            models.Index(fields=['empresa', 'vigencia'], name='idx_periodo_empresa_vigencia'),
            models.Index(fields=['empresa', 'vigencia', 'estado'], name='idx_periodo_estado'),
        ]

    def __str__(self):
        mes_nombre = dict(MESES).get(self.mes, str(self.mes))
        return f"{mes_nombre} {self.vigencia} - {self.get_estado_display()} [{self.empresa.nombre}]"

    @property
    def esta_abierto(self) -> bool:
        return self.estado == EstadoPeriodo.ABIERTO

    @property
    def esta_cerrado(self) -> bool:
        return self.estado == EstadoPeriodo.CERRADO

    @property
    def nombre_mes(self) -> str:
        return dict(MESES).get(self.mes, str(self.mes))

    @property
    def codigo_periodo(self) -> str:
        """Retorna formato YYYY-MM para identificar el período"""
        return f"{self.vigencia}-{self.mes:02d}"

    def clean(self):
        if self.estado == EstadoPeriodo.CERRADO and not self.fecha_cierre:
            raise ValidationError({'fecha_cierre': 'Un período CERRADO debe tener fecha de cierre.'})
        if self.estado == EstadoPeriodo.ABIERTO and not self.fecha_apertura:
            raise ValidationError({'fecha_apertura': 'Un período ABIERTO debe tener fecha de apertura.'})

    @classmethod
    def generar_periodos_vigencia(cls, empresa, vigencia_anio: int):
        """
        Genera los 12 períodos contables para una vigencia fiscal.
        Usado al abrir una nueva vigencia.
        """
        periodos_creados = []
        for mes in range(1, 13):
            periodo, created = cls.objects.get_or_create(
                empresa=empresa,
                vigencia=vigencia_anio,
                mes=mes,
                defaults={'estado': EstadoPeriodo.PENDIENTE}
            )
            if created:
                periodos_creados.append(periodo)
        return periodos_creados
