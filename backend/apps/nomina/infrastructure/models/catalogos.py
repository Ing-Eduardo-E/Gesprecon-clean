"""
Modelos de Catálogos - Nómina
Entidades de seguridad social con datos oficiales Colombia 2025:
EPS, FondoPension (AFP), FondoCesantias, CajaCompensacion, Banco, ARL
Incluye código PILA obligatorio para reportes de aportes.
"""
from django.db import models


class EPS(models.Model):
    """Entidades Promotoras de Salud"""

    TIPO_REGIMEN_CHOICES = [
        ('CONTRIBUTIVO', 'Régimen Contributivo'),
        ('SUBSIDIADO', 'Régimen Subsidiado'),
        ('AMBOS', 'Contributivo y Subsidiado'),
    ]

    # Campos base
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True, db_index=True)

    # Campos extendidos (Colombia 2025)
    codigo_pila = models.CharField(
        max_length=20, blank=True, null=True, db_index=True,
        help_text="Código oficial planilla PILA"
    )
    nit = models.CharField(
        max_length=15, blank=True, null=True,
        help_text="NIT con dígito de verificación (ej: 800130907-4)"
    )
    nombre_corto = models.CharField(max_length=60, blank=True, null=True)
    tipo_regimen = models.CharField(
        max_length=15, choices=TIPO_REGIMEN_CHOICES, default='CONTRIBUTIVO'
    )
    departamentos_cobertura = models.JSONField(
        default=list, blank=True,
        help_text="Códigos DANE de departamentos (vacío = cobertura nacional)"
    )

    class Meta:
        db_table = 'nomina_eps'
        verbose_name = 'EPS'
        verbose_name_plural = 'EPS'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    @property
    def display_nombre(self):
        return self.nombre_corto or self.nombre


class FondoPension(models.Model):
    """Administradoras de Fondos de Pensiones (AFP)"""

    TIPO_CHOICES = [
        ('PRIVADO', 'Fondo Privado (RAIS)'),
        ('PUBLICO', 'Colpensiones (Prima Media)'),
    ]

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True, db_index=True)

    # Campos extendidos
    codigo_pila = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    nit = models.CharField(max_length=15, blank=True, null=True)
    nombre_corto = models.CharField(max_length=60, blank=True, null=True)
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, default='PRIVADO')

    class Meta:
        db_table = 'nomina_fondos_pension'
        verbose_name = 'Fondo de Pensión (AFP)'
        verbose_name_plural = 'Fondos de Pensión (AFP)'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    @property
    def display_nombre(self):
        return self.nombre_corto or self.nombre


class FondoCesantias(models.Model):
    """Fondos de Cesantías (AFC)"""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True, db_index=True)

    # Campos extendidos
    codigo_pila = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    nit = models.CharField(max_length=15, blank=True, null=True)
    nombre_corto = models.CharField(max_length=60, blank=True, null=True)
    es_fna = models.BooleanField(default=False, help_text="Es el Fondo Nacional del Ahorro")

    class Meta:
        db_table = 'nomina_fondos_cesantias'
        verbose_name = 'Fondo de Cesantías'
        verbose_name_plural = 'Fondos de Cesantías'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    @property
    def display_nombre(self):
        return self.nombre_corto or self.nombre


class CajaCompensacion(models.Model):
    """Cajas de Compensación Familiar (CCF)"""

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True, db_index=True)

    # Campos extendidos
    codigo_pila = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    nit = models.CharField(max_length=15, blank=True, null=True)
    nombre_corto = models.CharField(max_length=60, blank=True, null=True)
    departamento = models.CharField(
        max_length=60, blank=True, null=True,
        help_text="Departamento principal de operación"
    )
    codigo_departamento = models.CharField(
        max_length=5, blank=True, null=True, db_index=True,
        help_text="Código DANE del departamento"
    )

    class Meta:
        db_table = 'nomina_cajas_compensacion'
        verbose_name = 'Caja de Compensación'
        verbose_name_plural = 'Cajas de Compensación'
        ordering = ['departamento', 'nombre']

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    @property
    def display_nombre(self):
        return self.nombre_corto or self.nombre


class Banco(models.Model):
    """Bancos para pago de nómina"""
    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        db_table = 'nomina_bancos'
        verbose_name = 'Banco'
        verbose_name_plural = 'Bancos'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class ARL(models.Model):
    """Administradoras de Riesgos Laborales"""

    TIPO_CHOICES = [
        ('PRIVADA', 'Privada'),
        ('PUBLICA', 'Pública'),
    ]

    codigo = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True, db_index=True)

    # Campos extendidos
    codigo_pila = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    nit = models.CharField(max_length=15, blank=True, null=True)
    nombre_corto = models.CharField(max_length=60, blank=True, null=True)
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES, default='PRIVADA')

    class Meta:
        db_table = 'nomina_arl'
        verbose_name = 'ARL'
        verbose_name_plural = 'ARL'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    @property
    def display_nombre(self):
        return self.nombre_corto or self.nombre


class Festivo(models.Model):
    """Días festivos de Colombia"""
    fecha = models.DateField(db_index=True)
    descripcion = models.CharField(max_length=255, blank=True, null=True)
    anio = models.IntegerField(db_index=True)

    class Meta:
        db_table = 'nomina_festivos'
        verbose_name = 'Festivo'
        verbose_name_plural = 'Festivos'
        ordering = ['fecha']
        indexes = [
            models.Index(fields=['fecha']),
            models.Index(fields=['anio']),
        ]

    def __str__(self):
        return f"{self.fecha} - {self.descripcion}"


class TipoNovedad(models.Model):
    """Catálogo de tipos de novedad"""

    class CategoriaTipoNovedad(models.TextChoices):
        DEVENGADO = 'devengado', 'Devengado'
        DEDUCCION = 'deduccion', 'Deducción'
        INCAPACIDAD = 'incapacidad', 'Incapacidad'
        LICENCIA = 'licencia', 'Licencia'
        VACACIONES = 'vacaciones', 'Vacaciones'
        HORA_EXTRA = 'hora_extra', 'Hora Extra'
        OTRO = 'otro', 'Otro'

    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=255)
    descripcion = models.TextField(blank=True, null=True)
    categoria = models.CharField(
        max_length=20,
        choices=CategoriaTipoNovedad.choices,
        default=CategoriaTipoNovedad.OTRO,
    )
    afecta_devengado = models.BooleanField(default=False)
    afecta_deduccion = models.BooleanField(default=False)
    requiere_fechas = models.BooleanField(default=False)
    requiere_horas = models.BooleanField(default=False)
    requiere_valor = models.BooleanField(default=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'nomina_tipos_novedad'
        verbose_name = 'Tipo de Novedad'
        verbose_name_plural = 'Tipos de Novedad'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


# Alias para compatibilidad
BancoNomina = Banco