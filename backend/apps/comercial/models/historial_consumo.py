from django.db import models
from django.utils import timezone
from decimal import Decimal


class HistorialConsumo(models.Model):
    """
    Registro histórico de consumo por suscriptor.

    Permite análisis de tendencias, detección de anomalías y comparativas.
    Soporta tanto micromedición como consumo promedio.
    """
    suscriptor = models.ForeignKey(
        'Suscriptor',
        on_delete=models.CASCADE,
        related_name='historial_consumo'
    )
    periodo = models.ForeignKey(
        'PeriodoFacturacion',
        on_delete=models.PROTECT,
        related_name='consumos'
    )

    # Datos de consumo
    consumo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Consumo total en m³"
    )
    lectura_anterior = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Lectura del medidor al inicio del periodo"
    )
    lectura_actual = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Lectura del medidor al final del periodo"
    )

    # Tipo de medición
    tiene_micromedicion = models.BooleanField(
        help_text="Indica si el consumo proviene de medidor"
    )
    es_promedio = models.BooleanField(
        default=False,
        help_text="Consumo estimado sin lectura real (promedio histórico)"
    )

    # Análisis de consumo
    consumo_promedio_ultimos_6_meses = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Promedio de consumo de los últimos 6 meses"
    )
    desviacion_porcentual = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="% de desviación respecto al promedio (+ o -)"
    )

    # Detección de anomalías
    es_anomalia = models.BooleanField(
        default=False,
        help_text="Detectado como consumo anómalo (>50% desviación)"
    )
    motivo_anomalia = models.CharField(
        max_length=100,
        blank=True,
        help_text="Razón de la anomalía detectada"
    )

    # Factura asociada
    factura = models.ForeignKey(
        'Factura',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='consumo_historico'
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'comercial_historial_consumo'
        verbose_name = 'Historial de Consumo'
        verbose_name_plural = 'Historiales de Consumo'
        unique_together = [['suscriptor', 'periodo']]
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['suscriptor', '-created_at']),
            models.Index(fields=['periodo', '-created_at']),
            models.Index(fields=['es_anomalia']),
        ]

    def __str__(self):
        return f"{self.suscriptor.nuid} - {self.periodo.codigo} - {self.consumo}m³"

    def detectar_anomalia(self, umbral=50):
        """
        Detecta si el consumo es anómalo según un umbral de desviación.

        Args:
            umbral: Porcentaje de desviación para considerar anomalía (default: 50%)
        """
        if abs(self.desviacion_porcentual) > umbral:
            self.es_anomalia = True

            if self.desviacion_porcentual > 0:
                self.motivo_anomalia = 'CONSUMO_EXCESIVO'
            else:
                self.motivo_anomalia = 'CONSUMO_BAJO'

            self.save()

    def calcular_desviacion(self):
        """
        Calcula el porcentaje de desviación respecto al promedio.

        Returns:
            Decimal: Porcentaje de desviación
        """
        if self.consumo_promedio_ultimos_6_meses == 0:
            return Decimal('0')

        desviacion = ((self.consumo - self.consumo_promedio_ultimos_6_meses) /
                      self.consumo_promedio_ultimos_6_meses) * 100

        self.desviacion_porcentual = round(desviacion, 2)
        return self.desviacion_porcentual

    @staticmethod
    def calcular_promedio_historico(suscriptor, num_periodos=6):
        """
        Calcula el promedio de consumo histórico de un suscriptor.

        Args:
            suscriptor: Instancia de Suscriptor
            num_periodos: Número de periodos a promediar (default: 6)

        Returns:
            Decimal: Consumo promedio
        """
        historico = HistorialConsumo.objects.filter(
            suscriptor=suscriptor
        ).order_by('-periodo__periodo_consumo_inicio')[:num_periodos]

        if not historico:
            return Decimal('0')

        total = sum(h.consumo for h in historico)
        return total / len(historico)

    @staticmethod
    def obtener_tendencia(suscriptor, num_periodos=12):
        """
        Obtiene la tendencia de consumo de un suscriptor.

        Args:
            suscriptor: Instancia de Suscriptor
            num_periodos: Número de periodos a analizar (default: 12)

        Returns:
            list: Lista de tuplas (periodo, consumo)
        """
        historico = HistorialConsumo.objects.filter(
            suscriptor=suscriptor
        ).select_related('periodo').order_by(
            '-periodo__periodo_consumo_inicio'
        )[:num_periodos]

        return [(h.periodo.codigo, float(h.consumo)) for h in historico]
