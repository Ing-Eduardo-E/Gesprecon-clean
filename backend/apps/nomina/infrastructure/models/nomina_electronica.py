"""
Modelos de Nómina Electrónica
Réplica de: documentosNominaElectronica, consecutivosNominaElectronica, 
            configNominaElectronica
"""
from apps.comun.models import Empresa
from django.db import models


class ConfigNominaElectronica(models.Model):
    """
    Configuración de nómina electrónica por empresa
    """
    
    class TipoAmbiente(models.TextChoices):
        PRODUCCION = 'produccion', 'Producción'
        PRUEBAS = 'pruebas', 'Pruebas'
    
    class Proveedor(models.TextChoices):
        DIAN = 'dian', 'DIAN (Facturador Gratuito)'
        CARVAJAL = 'carvajal', 'Carvajal'
        CERTICAMARA = 'certicamara', 'Certicámara'
        FACTURAS_TECH = 'facturas_tech', 'Facturas Tech'
        OTRO = 'otro', 'Otro'
    
    empresa = models.OneToOneField(
        Empresa,
        on_delete=models.CASCADE,
        related_name='config_nomina_electronica',
        primary_key=True,
    )
    
    # Estado general
    habilitado = models.BooleanField(default=False)
    ambiente = models.CharField(
        max_length=15,
        choices=TipoAmbiente.choices,
        default=TipoAmbiente.PRUEBAS,
    )
    
    # Proveedor tecnológico
    proveedor = models.CharField(
        max_length=20,
        choices=Proveedor.choices,
        default=Proveedor.DIAN,
    )
    
    # Datos DIAN
    numero_resolucion = models.CharField(max_length=50, blank=True, null=True)
    fecha_resolucion = models.DateField(blank=True, null=True)
    prefijo = models.CharField(max_length=10, blank=True, null=True)
    rango_desde = models.BigIntegerField(blank=True, null=True)
    rango_hasta = models.BigIntegerField(blank=True, null=True)
    
    # Credenciales API (encriptadas en producción)
    software_id = models.CharField(max_length=255, blank=True, null=True)
    software_pin = models.CharField(max_length=255, blank=True, null=True)
    certificado_url = models.TextField(blank=True, null=True)
    certificado_password = models.CharField(max_length=255, blank=True, null=True)
    
    # Configuración adicional
    test_set_id = models.CharField(max_length=255, blank=True, null=True)
    
    fecha_habilitacion = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_config_electronica'
        verbose_name = 'Configuración Nómina Electrónica'
        verbose_name_plural = 'Configuraciones Nómina Electrónica'

    def __str__(self):
        return f"{self.empresa.razon_social} - {self.get_ambiente_display()}"


class ConsecutivoNominaElectronica(models.Model):
    """
    Control de consecutivos de nómina electrónica
    """
    
    class TipoDocumento(models.TextChoices):
        NOMINA = 'nomina', 'Nómina Individual'
        NOMINA_AJUSTE = 'nomina_ajuste', 'Nómina de Ajuste'
        NOTA = 'nota', 'Nota de Ajuste'
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='consecutivos_nomina_electronica',
    )
    
    tipo_documento = models.CharField(
        max_length=15,
        choices=TipoDocumento.choices,
    )
    prefijo = models.CharField(max_length=10, blank=True, null=True)
    consecutivo_actual = models.BigIntegerField(default=0)
    
    anio = models.IntegerField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_consecutivos_electronica'
        verbose_name = 'Consecutivo Nómina Electrónica'
        verbose_name_plural = 'Consecutivos Nómina Electrónica'
        unique_together = [['empresa', 'tipo_documento', 'prefijo', 'anio']]

    def __str__(self):
        return f"{self.empresa.razon_social} - {self.prefijo}{self.consecutivo_actual}"
    
    def siguiente(self):
        """Incrementa y retorna el siguiente consecutivo"""
        self.consecutivo_actual += 1
        self.save()
        return self.consecutivo_actual


class DocumentoNominaElectronica(models.Model):
    """
    Documentos de nómina electrónica enviados a la DIAN
    """
    
    class TipoDocumento(models.TextChoices):
        NOMINA = 'nomina', 'Nómina Individual'
        NOMINA_AJUSTE = 'nomina_ajuste', 'Nómina de Ajuste'
        NOTA_REEMPLAZO = 'nota_reemplazo', 'Nota de Reemplazo'
        NOTA_ELIMINACION = 'nota_eliminacion', 'Nota de Eliminación'
    
    class EstadoDIAN(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
        ENVIADO = 'enviado', 'Enviado'
        ACEPTADO = 'aceptado', 'Aceptado'
        RECHAZADO = 'rechazado', 'Rechazado'
        ERROR = 'error', 'Error'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='documentos_nomina_electronica',
    )
    nomina_empleado = models.ForeignKey(
        'nomina.NominaEmpleado',
        on_delete=models.CASCADE,
        related_name='documentos_electronicos',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='documentos_nomina_electronica',
    )
    periodo = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.CASCADE,
        related_name='documentos_electronicos',
    )
    
    # Referencia a documento que reemplaza/elimina
    documento_referencia = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documentos_relacionados',
    )
    
    # ========================================
    # IDENTIFICACIÓN DEL DOCUMENTO
    # ========================================
    tipo_documento = models.CharField(
        max_length=20,
        choices=TipoDocumento.choices,
    )
    prefijo = models.CharField(max_length=10, blank=True, null=True)
    numero = models.BigIntegerField()
    numero_completo = models.CharField(max_length=50, db_index=True)  # prefijo + numero
    
    # CUNE (Código Único de Nómina Electrónica)
    cune = models.CharField(max_length=100, unique=True, blank=True, null=True)
    
    # ========================================
    # FECHAS
    # ========================================
    fecha_generacion = models.DateTimeField()
    fecha_emision = models.DateField()
    fecha_inicio_pago = models.DateField()
    fecha_fin_pago = models.DateField()
    fecha_pago = models.DateField(blank=True, null=True)
    
    # ========================================
    # VALORES DEL DOCUMENTO
    # ========================================
    devengados = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    deducciones = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_pagar = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # ESTADO DIAN
    # ========================================
    estado_dian = models.CharField(
        max_length=15,
        choices=EstadoDIAN.choices,
        default=EstadoDIAN.PENDIENTE,
    )
    
    fecha_envio = models.DateTimeField(blank=True, null=True)
    fecha_respuesta = models.DateTimeField(blank=True, null=True)
    
    # Respuesta DIAN
    track_id = models.CharField(max_length=255, blank=True, null=True)
    codigo_respuesta = models.CharField(max_length=10, blank=True, null=True)
    mensaje_respuesta = models.TextField(blank=True, null=True)
    errores = models.JSONField(blank=True, null=True)
    
    # ========================================
    # ARCHIVOS
    # ========================================
    xml_url = models.TextField(blank=True, null=True)
    xml_firmado_url = models.TextField(blank=True, null=True)
    pdf_url = models.TextField(blank=True, null=True)
    respuesta_dian_url = models.TextField(blank=True, null=True)
    
    # ========================================
    # REINTENTOS
    # ========================================
    intentos_envio = models.IntegerField(default=0)
    ultimo_error = models.TextField(blank=True, null=True)
    
    # ========================================
    # AUDITORÍA
    # ========================================
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_documentos_electronicos'
        verbose_name = 'Documento Nómina Electrónica'
        verbose_name_plural = 'Documentos Nómina Electrónica'
        unique_together = [['empresa', 'prefijo', 'numero']]
        indexes = [
            models.Index(fields=['empresa', 'estado_dian']),
            models.Index(fields=['empresa', 'periodo']),
            models.Index(fields=['cune']),
        ]

    def __str__(self):
        return f"{self.numero_completo} - {self.empleado.codigo} - {self.get_estado_dian_display()}"
