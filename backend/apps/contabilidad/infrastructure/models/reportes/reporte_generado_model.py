"""
Modelos: Control de Reportes Generados y Calendario

Estos modelos son transversales a todas las plataformas
(CHIP, SIA, SUI, Web) y permiten:
  1. Llevar historial de cada reporte exportado
  2. Controlar plazos de vencimiento
  3. Alertar sobre reportes pendientes
"""

from django.db import models
from apps.comun.models.empresa import Empresa


class PlataformaReporte(models.TextChoices):
    """Plataformas de destino de los reportes"""
    CHIP_ICPC = 'CHIP_ICPC', 'CHIP — Información Contable Pública (ICPC)'
    CHIP_BDME = 'CHIP_BDME', 'CHIP — Boletín de Deudores Morosos (BDME)'
    CHIP_ECIC = 'CHIP_ECIC', 'CHIP — Evaluación Control Interno (ECIC)'
    CHIP_CUIPO = 'CHIP_CUIPO', 'CHIP — Presupuesto Ordinario (CUIPO)'
    SIA_CONTRALORIA = 'SIA', 'SIA Contralorías'
    SUI_ANUAL = 'SUI_ANUAL', 'SUI — Estados Financieros Anuales (XBRL)'
    SUI_IFE = 'SUI_IFE', 'SUI — Informe Financiero Especial (IFE)'
    SUI_FORMULARIOS = 'SUI_FC', 'SUI — Formularios Complementarios (FC)'
    PUBLICACION_WEB = 'WEB', 'Publicación Web'


class CategoriaReporte(models.TextChoices):
    """Categoría específica del reporte dentro de la plataforma"""
    # CHIP - ICPC
    CGN2015_001 = 'CGN2015_001', 'Saldos y Movimientos Convergencia'
    CGN2015_002 = 'CGN2015_002', 'Operaciones Recíprocas Convergencia'
    CGN2016C01 = 'CGN2016C01', 'Variaciones Trimestrales Significativas'
    EEFF_PDF = 'EEFF_PDF', 'Estados Financieros con Notas (PDF)'
    # CHIP - BDME
    BDME_SEMESTRAL = 'BDME_SEM', 'BDME Reporte Semestral'
    BDME_RETIROS = 'BDME_RET', 'BDME Retiros'
    BDME_CANCELACIONES = 'BDME_CAN', 'BDME Cancelación Acuerdos'
    # CHIP - ECIC
    ECIC_ANUAL = 'ECIC', 'Evaluación Control Interno Contable'
    # SIA
    SIA_F01 = 'F01', 'F01 — Catálogo de Cuentas / Balance'
    SIA_F02A = 'F02A', 'F02A — Resumen Caja Menor'
    SIA_F02B = 'F02B', 'F02B — Relación Gastos Caja'
    SIA_F03 = 'F03', 'F03 — Cuentas Bancarias'
    SIA_F06A = 'F06A', 'F06A — Relación de Ingresos'
    # SUI
    SUI_XBRL = 'XBRL', 'XBRL Estados Financieros'
    SUI_IFE = 'IFE', 'Informe Financiero Especial'
    SUI_FC01 = 'FC01', 'FC01 — Gastos Operativos por Servicio'
    SUI_FC03 = 'FC03', 'FC03 — Cuentas por Cobrar con Deterioro'
    SUI_FC04 = 'FC04', 'FC04 — Subsidios y Contribuciones'
    SUI_FC09 = 'FC09', 'FC09 — Costo de Ventas por Servicio'
    SUI_FC15 = 'FC15', 'FC15 — Variables Cálculo IUS'
    # Publicación Web
    WEB_TRIMESTRAL = 'WEB_TRIM', 'Publicación Web Trimestral'
    WEB_ANUAL = 'WEB_ANUAL', 'Publicación Web Anual'


class EstadoReporteGenerado(models.TextChoices):
    """Estados de un reporte generado"""
    PENDIENTE = 'PENDIENTE', 'Pendiente de Generación'
    GENERADO = 'GENERADO', 'Generado (sin enviar)'
    ENVIADO = 'ENVIADO', 'Enviado a la plataforma'
    ACEPTADO = 'ACEPTADO', 'Aceptado por la plataforma'
    RECHAZADO = 'RECHAZADO', 'Rechazado (requiere corrección)'
    ERROR = 'ERROR', 'Error en generación'


class ReporteGenerado(models.Model):
    """
    Historial de reportes contables generados y su estado.
    
    Cada vez que se exporta un archivo (TXT, CSV, XBRL, PDF),
    se registra aquí para trazabilidad.
    """
    id = models.AutoField(primary_key=True)
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='reportes_contables_generados'
    )
    
    plataforma = models.CharField(
        max_length=20,
        choices=PlataformaReporte.choices,
        verbose_name="Plataforma Destino"
    )
    
    categoria = models.CharField(
        max_length=20,
        choices=CategoriaReporte.choices,
        verbose_name="Categoría del Reporte"
    )
    
    periodo = models.CharField(
        max_length=10,
        verbose_name="Período",
        help_text="YYYY-MM para trimestral, YYYY-S1/S2 para semestral, YYYY para anual"
    )
    
    estado = models.CharField(
        max_length=15,
        choices=EstadoReporteGenerado.choices,
        default=EstadoReporteGenerado.PENDIENTE,
        verbose_name="Estado"
    )
    
    # Archivo generado
    nombre_archivo = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Nombre del Archivo",
        help_text="Nombre del archivo generado (ej: CGN2015_001_202503.txt)"
    )
    
    ruta_archivo = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="Ruta del Archivo",
        help_text="Ruta en el servidor donde se almacenó el archivo"
    )
    
    formato_archivo = models.CharField(
        max_length=10,
        blank=True,
        choices=[
            ('TXT', 'Texto plano (.txt)'),
            ('CSV', 'CSV (.csv)'),
            ('XBRL', 'XBRL (.xbrl)'),
            ('PDF', 'PDF (.pdf)'),
            ('XLSX', 'Excel (.xlsx)'),
        ],
        verbose_name="Formato"
    )
    
    tamano_bytes = models.PositiveIntegerField(
        default=0,
        verbose_name="Tamaño (bytes)"
    )
    
    # Control de fechas
    fecha_generacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fecha de Generación"
    )
    
    fecha_envio = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fecha de Envío"
    )
    
    # Notas y errores
    observaciones = models.TextField(
        blank=True,
        verbose_name="Observaciones"
    )
    
    errores = models.TextField(
        blank=True,
        verbose_name="Errores de Validación",
        help_text="Errores encontrados por la plataforma destino"
    )
    
    # Auditoría
    generado_por = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Generado por"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_reporte_generado'
        verbose_name = 'Reporte Generado'
        verbose_name_plural = 'Reportes Generados'
        indexes = [
            models.Index(fields=['empresa', 'plataforma', 'periodo']),
            models.Index(fields=['estado']),
            models.Index(fields=['fecha_generacion']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_categoria_display()} — {self.periodo} — {self.get_estado_display()}"


class CalendarioReportes(models.Model):
    """
    Plazos de vencimiento para cada tipo de reporte.
    
    Permite generar alertas automáticas de vencimiento:
    - 🟡 Amarillo: < 15 días para el plazo
    - 🔴 Rojo:     < 5 días para el plazo
    - ⚫ Vencido:   Pasado el plazo
    """
    id = models.AutoField(primary_key=True)
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='calendario_reportes_contables'
    )
    
    plataforma = models.CharField(
        max_length=20,
        choices=PlataformaReporte.choices,
        verbose_name="Plataforma"
    )
    
    categoria = models.CharField(
        max_length=20,
        choices=CategoriaReporte.choices,
        verbose_name="Categoría del Reporte"
    )
    
    periodo = models.CharField(
        max_length=10,
        verbose_name="Período",
        help_text="YYYY-QN para trimestral, YYYY-SN para semestral, YYYY para anual"
    )
    
    fecha_corte = models.DateField(
        verbose_name="Fecha de Corte",
        help_text="Fecha hasta la cual se reporta la información"
    )
    
    fecha_limite = models.DateField(
        verbose_name="Fecha Límite de Envío",
        help_text="Último día para enviar el reporte"
    )
    
    completado = models.BooleanField(
        default=False,
        verbose_name="¿Completado?"
    )
    
    reporte = models.ForeignKey(
        ReporteGenerado,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='entrada_calendario',
        help_text="Reporte asociado a esta fecha límite (si ya se generó)"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_calendario_reportes'
        verbose_name = 'Calendario de Reportes'
        verbose_name_plural = 'Calendarios de Reportes'
        unique_together = ('empresa', 'plataforma', 'categoria', 'periodo')
        ordering = ['fecha_limite']

    def __str__(self):
        return f"{self.get_categoria_display()} — Límite: {self.fecha_limite}"
    
    @property
    def dias_restantes(self):
        """Calcula los días restantes hasta el vencimiento"""
        from datetime import date
        return (self.fecha_limite - date.today()).days
    
    @property
    def nivel_alerta(self):
        """
        Retorna el nivel de alerta del reporte:
        - 'VENCIDO' si ya pasó la fecha
        - 'CRITICO' si quedan < 5 días
        - 'ALERTA' si quedan < 15 días
        - 'NORMAL' si tiene más de 15 días
        - 'COMPLETADO' si ya fue completado
        """
        if self.completado:
            return 'COMPLETADO'
        dias = self.dias_restantes
        if dias < 0:
            return 'VENCIDO'
        elif dias < 5:
            return 'CRITICO'
        elif dias < 15:
            return 'ALERTA'
        return 'NORMAL'
