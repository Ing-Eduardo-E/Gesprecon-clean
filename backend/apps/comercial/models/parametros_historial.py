from django.db import models
from django.db.models import Q
from django.utils import timezone
from apps.comun.models import Empresa


class ParametrosFacturacionHistorial(models.Model):
    """
    Historial de versiones de ParametrosFacturacion.

    Permite rastrear cambios tarifarios año a año según CRA 825/2017 y 853/2018.
    Implementa patrón de versionado temporal con vigencia.
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='historial_parametros_facturacion'
    )
    parametros_actual = models.ForeignKey(
        'ParametrosFacturacion',
        on_delete=models.PROTECT,
        related_name='historial_versiones',
        help_text="Referencia a configuración actual"
    )

    # Versión
    version = models.IntegerField(
        default=1,
        help_text="Número de versión incremental"
    )

    # Snapshot completo (JSON)
    snapshot = models.JSONField(
        help_text="Copia completa de todos los parámetros de facturación"
    )

    # Vigencia temporal
    fecha_inicio_vigencia = models.DateField(
        help_text="Fecha desde la cual aplica esta versión"
    )
    fecha_fin_vigencia = models.DateField(
        null=True,
        blank=True,
        help_text="Fecha hasta la cual aplica. NULL = vigente actual"
    )
    activo = models.BooleanField(
        default=True,
        help_text="Indica si es la versión activa actualmente"
    )

    # Razón del cambio
    motivo_cambio = models.TextField(
        help_text="Justificación del cambio (ej: CRA 825/2017 actualización anual)"
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        related_name='parametros_historial_creados'
    )

    class Meta:
        db_table = 'comercial_parametros_facturacion_historial'
        verbose_name = 'Historial de Parámetros de Facturación'
        verbose_name_plural = 'Historial de Parámetros de Facturación'
        ordering = ['-fecha_inicio_vigencia', '-version']
        indexes = [
            models.Index(fields=['empresa', 'activo']),
            models.Index(fields=['fecha_inicio_vigencia', 'fecha_fin_vigencia']),
        ]

    def __str__(self):
        return f"{self.empresa.nombre} - Versión {self.version} ({self.fecha_inicio_vigencia})"

    @classmethod
    def crear_version(cls, parametros, motivo, usuario):
        """
        Crea nueva versión del historial y desactiva la anterior.

        Args:
            parametros: Instancia de ParametrosFacturacion
            motivo: Razón del cambio
            usuario: Usuario que crea la versión

        Returns:
            ParametrosFacturacionHistorial: Nueva versión creada
        """
        # Desactivar versión anterior
        anterior = cls.objects.filter(
            empresa=parametros.empresa,
            activo=True
        ).first()

        if anterior:
            anterior.activo = False
            anterior.fecha_fin_vigencia = timezone.now().date()
            anterior.save()

        # Crear snapshot completo
        snapshot = {
            # Rangos de consumo
            'altitud_promedio': float(parametros.altitud_promedio),
            'consumo_basico_limite': float(parametros.consumo_basico_limite),
            'consumo_complementario_limite': float(parametros.consumo_complementario_limite),

            # Subsidios
            'subsidios': {
                'e1': float(parametros.porcentaje_subsidio_e1),
                'e2': float(parametros.porcentaje_subsidio_e2),
                'e3': float(parametros.porcentaje_subsidio_e3),
            },

            # Contribuciones
            'contribuciones': {
                'e5': float(parametros.porcentaje_contribucion_e5),
                'e6': float(parametros.porcentaje_contribucion_e6),
                'comercial': float(parametros.porcentaje_contribucion_comercial),
                'industrial': float(parametros.porcentaje_contribucion_industrial),
            },

            # Alcantarillado
            'alcantarillado': {
                'porcentaje': float(parametros.porcentaje_alcantarillado),
            },

            # Aseo
            'aseo': {
                'costo_fijo': float(parametros.aseo_costo_fijo),
                'costo_variable_por_tonelada': float(parametros.aseo_costo_variable_por_tonelada),
            },

            # Intereses y cargos
            'intereses_mora_mensual': float(parametros.tasa_interes_mora_mensual),
            'cargo_reconexion': float(parametros.cargo_reconexion),
            'cargo_instalacion_medidor': float(parametros.cargo_instalacion_medidor),

            # Mínimo vital
            'minimo_vital': {
                'habilitado': parametros.minimo_vital_habilitado,
                'metros_e1': float(parametros.minimo_vital_metros_e1),
                'metros_e2': float(parametros.minimo_vital_metros_e2),
            }
        }

        # Obtener última versión para incrementar
        ultima_version = cls.objects.filter(
            empresa=parametros.empresa
        ).order_by('-version').first()

        nueva_version = (ultima_version.version + 1) if ultima_version else 1

        # Crear nueva versión
        return cls.objects.create(
            empresa=parametros.empresa,
            parametros_actual=parametros,
            version=nueva_version,
            snapshot=snapshot,
            fecha_inicio_vigencia=timezone.now().date(),
            activo=True,
            motivo_cambio=motivo,
            created_by=usuario
        )

    @classmethod
    def obtener_vigente(cls, empresa, fecha=None):
        """
        Obtiene parámetros vigentes para una fecha específica.

        Args:
            empresa: Instancia de Empresa
            fecha: Fecha para consultar. Si es None, usa fecha actual.

        Returns:
            ParametrosFacturacionHistorial: Versión vigente o None
        """
        if fecha is None:
            fecha = timezone.now().date()

        return cls.objects.filter(
            empresa=empresa,
            fecha_inicio_vigencia__lte=fecha
        ).filter(
            Q(fecha_fin_vigencia__gte=fecha) | Q(fecha_fin_vigencia__isnull=True)
        ).first()

    @classmethod
    def obtener_historial_completo(cls, empresa):
        """
        Obtiene todo el historial de versiones de una empresa.

        Args:
            empresa: Instancia de Empresa

        Returns:
            QuerySet: Todas las versiones ordenadas por fecha
        """
        return cls.objects.filter(empresa=empresa).order_by('-fecha_inicio_vigencia')
