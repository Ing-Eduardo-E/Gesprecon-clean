"""
Modelo Deudor - GESPRECON
Gestión de terceros que deben dinero a la entidad (Ingresos)
Separado de Beneficiarios (quienes reciben pagos)
"""
from django.db import models
from django.core.validators import RegexValidator, EmailValidator, MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from apps.comun.models import Empresa


class TipoDeudor(models.TextChoices):
    """Clasificación de deudores según origen del ingreso"""
    GOBIERNO_NACIONAL = 'GOBIERNO_NACIONAL', 'Gobierno Nacional'
    GOBERNACION = 'GOBERNACION', 'Gobernación'
    MUNICIPIO = 'MUNICIPIO', 'Municipio'
    ENTIDAD_TERRITORIAL = 'ENTIDAD_TERRITORIAL', 'Entidad Territorial'
    ENTIDAD_PUBLICA = 'ENTIDAD_PUBLICA', 'Entidad Pública'
    EMPRESA_PRIVADA = 'EMPRESA_PRIVADA', 'Empresa Privada'
    PERSONA_NATURAL = 'PERSONA_NATURAL', 'Persona Natural'
    USUARIO_SERVICIO = 'USUARIO_SERVICIO', 'Usuario de Servicio'
    CONTRIBUYENTE = 'CONTRIBUYENTE', 'Contribuyente'
    ARRENDATARIO = 'ARRENDATARIO', 'Arrendatario'
    OTRO = 'OTRO', 'Otro'


class TipoIdentificacion(models.TextChoices):
    """Tipos de identificación según normativa colombiana"""
    CC = 'CC', 'Cédula de Ciudadanía'
    CE = 'CE', 'Cédula de Extranjería'
    NIT = 'NIT', 'Número de Identificación Tributaria'
    PASAPORTE = 'PASAPORTE', 'Pasaporte'
    TI = 'TI', 'Tarjeta de Identidad'
    RC = 'RC', 'Registro Civil'
    NUIP = 'NUIP', 'Número Único de Identificación Personal'


class TipoPersona(models.TextChoices):
    """Tipos de persona"""
    NATURAL = 'NATURAL', 'Persona Natural'
    JURIDICA = 'JURIDICA', 'Persona Jurídica'


class EstadoDeudor(models.TextChoices):
    """Estados del deudor"""
    ACTIVO = 'ACTIVO', 'Activo'
    INACTIVO = 'INACTIVO', 'Inactivo'
    SUSPENDIDO = 'SUSPENDIDO', 'Suspendido'
    EN_COBRO_COACTIVO = 'EN_COBRO_COACTIVO', 'En Cobro Coactivo'


class Deudor(models.Model):
    """
    Modelo para terceros que le deben dinero a la entidad.
    
    Usado en:
    - Reconocimientos de ingreso (REC-YYYY-NNNN)
    - Cartera por cobrar
    - Gestión de cobro
    
    Tipos de entidad que usan deudores:
    - Entidades Territoriales: Gobierno Nacional, Gobernación, Municipio
    - EICE: Usuarios de servicios, Clientes, Contribuyentes
    """

    # ===== MULTI-TENANT =====
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='deudores',
        verbose_name="Empresa"
    )

    # ===== TIPO Y CLASIFICACIÓN =====
    tipo_deudor = models.CharField(
        max_length=30,
        choices=TipoDeudor.choices,
        verbose_name="Tipo de deudor"
    )
    tipo_persona = models.CharField(
        max_length=20,
        choices=TipoPersona.choices,
        verbose_name="Tipo de persona"
    )

    # ===== IDENTIFICACIÓN =====
    tipo_identificacion = models.CharField(
        max_length=20,
        choices=TipoIdentificacion.choices,
        verbose_name="Tipo de identificación"
    )
    numero_identificacion = models.CharField(
        max_length=50,
        validators=[RegexValidator(r'^[0-9A-Z-]+$', 'Solo números, letras mayúsculas y guiones')],
        verbose_name="Número de identificación"
    )
    digito_verificacion = models.CharField(
        max_length=1,
        blank=True,
        null=True,
        verbose_name="Dígito de verificación"
    )

    # ===== NOMBRES (PERSONA NATURAL) =====
    primer_nombre = models.CharField(
        max_length=50,
        blank=True,
        default='',
        verbose_name="Primer nombre"
    )
    segundo_nombre = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Segundo nombre"
    )
    primer_apellido = models.CharField(
        max_length=50,
        blank=True,
        default='',
        verbose_name="Primer apellido"
    )
    segundo_apellido = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Segundo apellido"
    )

    # ===== RAZÓN SOCIAL (PERSONA JURÍDICA) =====
    razon_social = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Razón social"
    )

    # ===== DIRECCIÓN =====
    direccion = models.CharField(
        max_length=200,
        verbose_name="Dirección",
        help_text="Dirección completa del deudor"
    )

    # ===== UBICACIÓN GEOGRÁFICA =====
    ciudad = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Ciudad"
    )
    departamento = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Departamento"
    )

    # ===== CONTACTO =====
    telefono = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        validators=[RegexValidator(r'^[\d\s\+\-\(\)]+$', 'Formato de teléfono inválido')],
        verbose_name="Teléfono"
    )
    celular = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        validators=[RegexValidator(r'^[\d\s\+\-\(\)]+$', 'Formato de celular inválido')],
        verbose_name="Celular"
    )
    email = models.EmailField(
        max_length=100,
        blank=True,
        null=True,
        validators=[EmailValidator(message='Email inválido')],
        verbose_name="Correo electrónico"
    )

    # ===== CAMPOS ESPECIALES PARA EICE (Usuarios de servicios) =====
    codigo_cliente = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Código de cliente",
        help_text="Código interno asignado por la empresa (EICE)"
    )
    numero_cuenta_servicio = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Número de cuenta/servicio",
        help_text="Número de cuenta o contrato del servicio"
    )
    estrato = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(6)],
        verbose_name="Estrato",
        help_text="Estrato socioeconómico (1-6)"
    )
    zona = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Zona/Sector",
        help_text="Zona o sector de ubicación"
    )
    ruta = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Ruta",
        help_text="Ruta de lectura o cobro"
    )

    # ===== VÍNCULO CON BENEFICIARIOS =====
    beneficiario = models.ForeignKey(
        'beneficiarios.Beneficiario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deudores_vinculados',
        verbose_name="Beneficiario vinculado",
        help_text="Tercero unificado del módulo de beneficiarios (si aplica)"
    )

    # ===== ESTADO =====
    estado = models.CharField(
        max_length=20,
        choices=EstadoDeudor.choices,
        default=EstadoDeudor.ACTIVO,
        verbose_name="Estado"
    )

    # ===== OBSERVACIONES =====
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name="Observaciones"
    )

    # ===== AUDITORÍA =====
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de actualización"
    )
    created_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deudores_creados',
        verbose_name="Creado por"
    )
    updated_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deudores_actualizados',
        verbose_name="Actualizado por"
    )

    class Meta:
        db_table = 'deudores_deudor'
        verbose_name = 'Deudor'
        verbose_name_plural = 'Deudores'
        ordering = ['razon_social', 'primer_apellido', 'primer_nombre']
        unique_together = [['empresa', 'numero_identificacion']]
        indexes = [
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['empresa', 'tipo_deudor']),
            models.Index(fields=['numero_identificacion']),
            models.Index(fields=['codigo_cliente']),
            models.Index(fields=['numero_cuenta_servicio']),
        ]

    def __str__(self):
        return f"{self.numero_identificacion} - {self.nombre_completo}"

    @property
    def nombre_completo(self):
        if self.tipo_persona == TipoPersona.JURIDICA:
            return self.razon_social or f"NIT {self.numero_identificacion}"
        nombres = [self.primer_nombre or '', self.segundo_nombre or '']
        apellidos = [self.primer_apellido or '', self.segundo_apellido or '']
        nombre = ' '.join(filter(None, nombres + apellidos)).strip()
        return nombre or f"ID {self.numero_identificacion}"

    @property
    def identificacion_completa(self):
        dv = f"-{self.digito_verificacion}" if self.digito_verificacion else ""
        return f"{self.tipo_identificacion} {self.numero_identificacion}{dv}"

    def clean(self):
        super().clean()
        if not self.direccion or not self.direccion.strip():
            raise ValidationError({'direccion': 'La dirección es obligatoria'})
        if self.tipo_persona == TipoPersona.NATURAL:
            if not self.primer_nombre or not self.primer_apellido:
                raise ValidationError({'tipo_persona': 'Persona natural requiere nombre y apellido'})
        elif self.tipo_persona == TipoPersona.JURIDICA:
            if not self.razon_social:
                raise ValidationError({'razon_social': 'Persona jurídica requiere razón social'})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
