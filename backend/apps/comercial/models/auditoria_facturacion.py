from django.db import models
from django.utils import timezone


class AccionAuditoria(models.TextChoices):
    CREACION = 'CREACION', 'Creación'
    PRELIQUIDACION = 'PRELIQUIDACION', 'Preliquidación'
    EDICION = 'EDICION', 'Edición'
    LIQUIDACION = 'LIQUIDACION', 'Liquidación'
    ANULACION = 'ANULACION', 'Anulación'
    PAGO_REGISTRADO = 'PAGO_REGISTRADO', 'Pago Registrado'


class AuditoriaFacturacion(models.Model):
    """
    Registro de auditoría de todas las acciones sobre facturas.

    Cumple requisitos de:
    - AEGR (Auditoría Externa de Gestión y Resultados)
    - Trazabilidad completa para facturación electrónica
    - Ley 142/1994 - Transparencia en servicios públicos
    """
    factura = models.ForeignKey(
        'Factura',
        on_delete=models.CASCADE,
        related_name='auditoria'
    )

    # Acción realizada
    accion = models.CharField(
        max_length=30,
        choices=AccionAuditoria.choices,
        help_text="Tipo de acción realizada"
    )

    # Cambio de estado (si aplica)
    estado_anterior = models.CharField(
        max_length=20,
        blank=True,
        help_text="Estado antes del cambio"
    )
    estado_nuevo = models.CharField(
        max_length=20,
        blank=True,
        help_text="Estado después del cambio"
    )

    # Cambios de valores (JSON)
    valores_anteriores = models.JSONField(
        default=dict,
        blank=True,
        help_text="Valores de campos antes del cambio"
    )
    valores_nuevos = models.JSONField(
        default=dict,
        blank=True,
        help_text="Valores de campos después del cambio"
    )

    # Contexto de la acción
    usuario = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        help_text="Usuario que realizó la acción"
    )
    motivo = models.TextField(
        blank=True,
        help_text="Justificación de la acción"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="Dirección IP del usuario"
    )

    # Timestamp
    timestamp = models.DateTimeField(
        auto_now_add=True,
        help_text="Fecha y hora de la acción"
    )

    class Meta:
        db_table = 'comercial_auditoria_facturacion'
        verbose_name = 'Auditoría de Facturación'
        verbose_name_plural = 'Auditorías de Facturación'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['factura', '-timestamp']),
            models.Index(fields=['accion']),
            models.Index(fields=['usuario']),
            models.Index(fields=['-timestamp']),
        ]

    def __str__(self):
        usuario_str = self.usuario.username if self.usuario else 'Sistema'
        return f"{self.accion} - {self.factura.numero_factura} por {usuario_str}"

    @classmethod
    def registrar_accion(cls, factura, accion, usuario=None, motivo='', **kwargs):
        """
        Método helper para registrar acciones de auditoría.

        Args:
            factura: Instancia de Factura
            accion: Tipo de acción (de AccionAuditoria.choices)
            usuario: Usuario que ejecuta la acción
            motivo: Justificación
            **kwargs: Campos adicionales (estado_anterior, estado_nuevo, valores_anteriores, valores_nuevos, ip_address)

        Returns:
            AuditoriaFacturacion: Registro de auditoría creado
        """
        return cls.objects.create(
            factura=factura,
            accion=accion,
            usuario=usuario,
            motivo=motivo,
            estado_anterior=kwargs.get('estado_anterior', ''),
            estado_nuevo=kwargs.get('estado_nuevo', ''),
            valores_anteriores=kwargs.get('valores_anteriores', {}),
            valores_nuevos=kwargs.get('valores_nuevos', {}),
            ip_address=kwargs.get('ip_address')
        )

    @classmethod
    def obtener_historial(cls, factura):
        """
        Obtiene el historial completo de auditoría de una factura.

        Args:
            factura: Instancia de Factura

        Returns:
            QuerySet: Registros de auditoría ordenados por timestamp
        """
        return cls.objects.filter(factura=factura).order_by('timestamp')

    @classmethod
    def obtener_ultima_accion(cls, factura):
        """
        Obtiene la última acción registrada para una factura.

        Args:
            factura: Instancia de Factura

        Returns:
            AuditoriaFacturacion: Último registro o None
        """
        return cls.objects.filter(factura=factura).order_by('-timestamp').first()
