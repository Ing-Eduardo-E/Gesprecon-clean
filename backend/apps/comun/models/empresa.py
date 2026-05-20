"""
Modelos comunes del sistema GESPRECON
Multi-tenant con soporte para empresas de servicios públicos colombianas
"""
from typing import TYPE_CHECKING
from django.db import models
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError


class TipoEmpresa(models.TextChoices):
    """Tipos de empresa según normativa colombiana"""
    PUBLICA = 'PUBLICA', 'Empresa Pública Descentralizada'
    EICE = 'EICE', 'Empresa Industrial y Comercial del Estado'


class SubtipoEntidad(models.TextChoices):
    """
    Subtipo de entidad para diferenciar en documentos contractuales.
    Entidades PUBLICA: Alcaldía, Personería, Concejo, Asamblea, Gobernación.
    Entidades EICE: según el servicio público que presta.
    """
    # Entidades públicas descentralizadas
    ALCALDIA = 'ALCALDIA', 'Alcaldía Municipal'
    PERSONERIA = 'PERSONERIA', 'Personería Municipal'
    CONCEJO = 'CONCEJO', 'Concejo Municipal'
    ASAMBLEA = 'ASAMBLEA', 'Asamblea Departamental'
    GOBERNACION = 'GOBERNACION', 'Gobernación Departamental'
    CONTRALORIA = 'CONTRALORIA', 'Contraloría'
    # EICE según servicio
    EICE_ACUEDUCTO = 'EICE_ACUEDUCTO', 'EICE - Acueducto'
    EICE_ALCANTARILLADO = 'EICE_ALCANTARILLADO', 'EICE - Alcantarillado'
    EICE_ASEO = 'EICE_ASEO', 'EICE - Aseo'
    EICE_GAS = 'EICE_GAS', 'EICE - Gas Natural'
    EICE_ENERGIA = 'EICE_ENERGIA', 'EICE - Energía Eléctrica'
    EICE_MULTIPLE = 'EICE_MULTIPLE', 'EICE - Servicios Múltiples'


class TipoEntidadPresupuestal(models.TextChoices):
    """
    Tipos de entidad para efectos presupuestales
    Determina los conceptos previos requeridos en modificaciones presupuestales
    Basado en Decreto 111/1996 y Decreto 115/1996
    """
    DESCENTRALIZADA = 'DESCENTRALIZADA', 'Entidad Descentralizada del Orden Territorial'
    EICE = 'EICE', 'Empresa Industrial y Comercial del Estado'


class DepartamentoColombia(models.TextChoices):
    """Principales departamentos de Colombia"""
    NARINO = 'NARINO', 'Nariño'
    CUNDINAMARCA = 'CUNDINAMARCA', 'Cundinamarca'
    ANTIOQUIA = 'ANTIOQUIA', 'Antioquia'
    VALLE_DEL_CAUCA = 'VALLE_DEL_CAUCA', 'Valle del Cauca'
    ATLANTICO = 'ATLANTICO', 'Atlántico'
    BOLIVAR = 'BOLIVAR', 'Bolívar'
    SANTANDER = 'SANTANDER', 'Santander'
    BOYACA = 'BOYACA', 'Boyacá'
    TOLIMA = 'TOLIMA', 'Tolima'
    HUILA = 'HUILA', 'Huila'


class Empresa(models.Model):
    """
    Modelo de Empresa para sistema multi-tenant
    Soporte específico para entidades públicas y EICE en Colombia
    """
    id = models.AutoField(primary_key=True)
    
    # Información básica
    nombre = models.CharField(
        max_length=200, 
        unique=True, 
        verbose_name="Nombre de la Empresa"
    )
    razon_social = models.CharField(
        max_length=250, 
        blank=True,
        verbose_name="Razón Social o Sigla",
        help_text="Nombre oficial completo de la empresa"
    )
    nit = models.CharField(
        max_length=15,
        unique=True,
        validators=[RegexValidator(r'^\d{9,12}-\d$', 'Formato: 123456789-1')],
        verbose_name="NIT",
        help_text="Número de Identificación Tributaria con formato: 123456789-1"
    )
    
    # Tipo de empresa
    tipo = models.CharField(
        max_length=10,
        choices=TipoEmpresa.choices,
        default=TipoEmpresa.PUBLICA,
        verbose_name="Tipo de Empresa"
    )
    
    # Subtipo de entidad (para documentos contractuales: Alcaldía, Personería, EICE-Acueducto, etc.)
    subtipo_entidad = models.CharField(
        max_length=30,
        choices=SubtipoEntidad.choices,
        blank=True,
        default='',
        verbose_name='Subtipo de Entidad',
        help_text='Especifica el tipo de entidad para documentos: Alcaldía, Personería, Concejo, EICE-Acueducto, etc.'
    )

    # Tipo de entidad presupuestal (para modificaciones presupuestales)
    tipo_entidad_presupuestal = models.CharField(
        max_length=20,
        choices=TipoEntidadPresupuestal.choices,
        default=TipoEntidadPresupuestal.DESCENTRALIZADA,
        verbose_name="Tipo Entidad Presupuestal",
        help_text="Determina los conceptos previos requeridos en modificaciones presupuestales"
    )
    
    # Ubicación
    departamento = models.CharField(
        max_length=20,
        choices=DepartamentoColombia.choices,
        default=DepartamentoColombia.CUNDINAMARCA,
        verbose_name="Departamento"
    )
    ciudad = models.CharField(
        max_length=100, 
        verbose_name="Ciudad/Municipio",
        default="Bogotá D.C."
    )
    direccion = models.TextField(
        blank=True, 
        verbose_name="Dirección",
        help_text="Dirección completa de la empresa"
    )
    codigo_dane_municipio = models.CharField(
        max_length=10,
        blank=True,
        verbose_name="Código DANE Municipio",
        help_text="Código DANE del municipio (ej: 11001 para Bogotá)"
    )
    
    # Contacto
    email = models.EmailField(
        unique=True, 
        verbose_name="Email corporativo"
    )
    telefono = models.CharField(
        max_length=15,
        blank=True,
        validators=[RegexValidator(r'^\+?[\d\s\-\(\)]{7,15}$')],
        verbose_name="Teléfono principal"
    )
    
    # Representación legal
    representante_legal = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Representante Legal",
        help_text="Nombre del representante legal"
    )
    cargo_representante = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Cargo del Representante",
        help_text="Cargo del representante legal"
    )
    
    # Servicios públicos (para EICE)
    servicios = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Servicios Públicos",
        help_text="Lista de servicios públicos que presta (ACUEDUCTO, ALCANTARILLADO, ASEO, GAS, ENERGIA, TELECOMUNICACIONES)"
    )
    
    # Campos específicos para EICE
    nuid = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        unique=True,
        verbose_name="NUID",
        help_text="Número de Identificación ante la Superintendencia de Servicios Públicos (solo EICE)"
    )
    nups = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        unique=True,
        verbose_name="NUPS",
        help_text="Número Único de Prestador del Servicio de Aseo (solo EICE con servicio de aseo)"
    )
    
    # Imagen corporativa
    logotipo = models.ImageField(
        upload_to='logos_empresas/',
        blank=True,
        null=True,
        verbose_name="Logotipo"
    )
    
    # Control y auditoría
    activa = models.BooleanField(
        default=True,
        verbose_name="Empresa Activa"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de actualización"
    )

    # Gestión de licencias
    fecha_activacion_licencia = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fecha Activación Licencia",
        help_text="Fecha en que se activó la licencia de la empresa"
    )
    fecha_vencimiento_licencia = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fecha Vencimiento Licencia",
        help_text="Fecha en que vence la licencia de la empresa"
    )
    dias_licencia = models.IntegerField(
        default=365,
        verbose_name="Días de Licencia",
        help_text="Duración de la licencia en días (7, 30, 90, 180, 365 o personalizado)"
    )

    # Gestión de vigencias fiscales
    vigencia_actual = models.ForeignKey(
        'VigenciaFiscal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empresas_activas',
        verbose_name="Vigencia Actual",
        help_text="Vigencia fiscal activa (ABIERTA) de la empresa"
    )
    anio_base_vigencia = models.IntegerField(
        default=2025,
        verbose_name="Año Base de Vigencias",
        help_text="Año de creación de la empresa. Define el año mínimo de vigencias permitidas"
    )

    # ===== CONFIGURACIÓN DE DÍAS LABORALES =====
    # Define qué días trabaja la empresa para ajuste automático de fechas de pago
    dias_laborales = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Días Laborales",
        help_text="Configuración de días laborales. Ej: {'lunes': true, 'martes': true, ..., 'sabado': false, 'domingo': false}"
    )
    
    # Opciones predefinidas para facilitar configuración
    HORARIO_LUNES_VIERNES = 'LUN_VIE'
    HORARIO_LUNES_SABADO = 'LUN_SAB'
    HORARIO_MARTES_SABADO = 'MAR_SAB'
    HORARIO_PERSONALIZADO = 'PERSONALIZADO'
    
    HORARIO_CHOICES = [
        (HORARIO_LUNES_VIERNES, 'Lunes a Viernes'),
        (HORARIO_LUNES_SABADO, 'Lunes a Sábado'),
        (HORARIO_MARTES_SABADO, 'Martes a Sábado'),
        (HORARIO_PERSONALIZADO, 'Personalizado'),
    ]
    
    tipo_horario = models.CharField(
        max_length=20,
        choices=HORARIO_CHOICES,
        default=HORARIO_LUNES_VIERNES,
        verbose_name="Tipo de Horario Laboral",
        help_text="Tipo de horario laboral de la empresa"
    )
    
    # Regla especial: Si contrato firmado en primeros 5 días, pagar antes de fin de mes
    ajustar_pagos_primeros_dias = models.BooleanField(
        default=True,
        verbose_name="Ajustar Pagos si Contrato Firmado en Primeros 5 Días",
        help_text="Si el contrato se firma entre los días 1-5 del mes, ajustar el primer pago antes del fin de mes"
    )
    
    # Día límite del mes para primer pago (si aplica regla anterior)
    dia_limite_pago_mes = models.IntegerField(
        default=28,
        verbose_name="Día Límite para Pago en el Mes",
        help_text="Día límite del mes para programar pagos (típicamente 28 para evitar problemas con meses cortos)"
    )
    
    # ===== RANGO DE DÍAS DE PAGO (25-30 del mes) =====
    dia_inicio_rango_pago = models.IntegerField(
        default=25,
        verbose_name="Día Inicio Rango de Pago",
        help_text="Día del mes a partir del cual se pueden realizar pagos (ej: 25)"
    )
    
    dia_fin_rango_pago = models.IntegerField(
        default=30,
        verbose_name="Día Fin Rango de Pago", 
        help_text="Día del mes hasta el cual se pueden realizar pagos (ej: 30)"
    )
    
    # Type hints para métodos generados automáticamente por Django
    # Estos métodos se crean por tener choices en los campos
    if TYPE_CHECKING:
        def get_tipo_display(self) -> str: ...
        def get_departamento_display(self) -> str: ...
        def get_tipo_horario_display(self) -> str: ...
        def get_tipo_entidad_presupuestal_display(self) -> str: ...
        def get_subtipo_entidad_display(self) -> str: ...

    class Meta:
        verbose_name = "Empresa"
        verbose_name_plural = "Empresas"
        db_table = 'empresas'
        ordering = ['nombre']
        indexes = [
            models.Index(fields=['tipo'], name='empresas_tipo_idx'),
            models.Index(fields=['activa'], name='empresas_activa_idx'),
            models.Index(fields=['departamento', 'ciudad'], name='empresas_ubicacion_idx'),
        ]
    
    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()}) - {self.ciudad}"
    
    _EICE_SPD_SUBTIPOS = frozenset({
        'EICE_ACUEDUCTO', 'EICE_ALCANTARILLADO', 'EICE_ASEO',
        'EICE_GAS', 'EICE_ENERGIA', 'EICE_MULTIPLE',
    })

    @property
    def regimen_contractual(self) -> str:
        """Régimen contractual aplicable según Ley 142/1994 art. 31 (EICE SPD) o Ley 80/1993."""
        if self.subtipo_entidad in self._EICE_SPD_SUBTIPOS:
            return 'DERECHO_PRIVADO_SPD'
        return 'ESTATUTO_GENERAL'

    @property
    def es_eice(self):
        """Verifica si es una EICE"""
        return self.tipo == TipoEmpresa.EICE

    @property
    def es_publica(self):
        """Verifica si es una empresa pública descentralizada"""
        return self.tipo == TipoEmpresa.PUBLICA

    @property
    def usa_bpin(self) -> bool:
        """Determina si la empresa utiliza BPIN (solo Alcaldías y Gobernaciones)."""
        return self.subtipo_entidad in (
            SubtipoEntidad.ALCALDIA,
            SubtipoEntidad.GOBERNACION,
        )

    @property
    def tipo_entidad_display(self):
        """Retorna el tipo de entidad para documentos contractuales"""
        if self.subtipo_entidad:
            return self.get_subtipo_entidad_display()
        return self.get_tipo_display()
    
    @property
    def direccion_completa(self):
        """Retorna la dirección completa con ciudad y departamento"""
        ubicacion = f"{self.ciudad}, {self.get_departamento_display()}"
        if self.direccion:
            return f"{self.direccion}, {ubicacion}"
        return ubicacion
    
    @property
    def razon_social_o_nombre(self):
        """Retorna razón social si existe, sino el nombre"""
        return self.razon_social or self.nombre
    
    @property
    def servicios_display(self):
        """Retorna lista de servicios como string"""
        if not self.servicios:
            return "No especificados"
        return ", ".join(self.servicios)

    @property
    def licencia_vigente(self):
        """Verifica si la licencia está vigente"""
        from django.utils import timezone

        if not self.activa:
            return False

        if not self.fecha_vencimiento_licencia:
            return False

        return timezone.now() < self.fecha_vencimiento_licencia

    @property
    def dias_restantes_licencia(self):
        """Calcula días restantes de licencia"""
        from django.utils import timezone

        if not self.fecha_vencimiento_licencia:
            return 0

        delta = self.fecha_vencimiento_licencia - timezone.now()
        return max(0, delta.days)

    @property
    def estado_licencia(self):
        """Retorna el estado de la licencia (VIGENTE, POR_VENCER, VENCIDA)"""
        if not self.licencia_vigente:
            return "VENCIDA"

        dias_restantes = self.dias_restantes_licencia
        if dias_restantes <= 7:
            return "CRITICA"
        elif dias_restantes <= 30:
            return "POR_VENCER"
        else:
            return "VIGENTE"
    
    def get_dias_laborales_config(self):
        """
        Retorna la configuración de días laborales basada en el tipo de horario
        
        Returns:
            dict: Configuración de días laborales
                {'lunes': True, 'martes': True, ..., 'domingo': False}
        """
        # Si ya tiene configuración personalizada, usarla
        if self.dias_laborales and isinstance(self.dias_laborales, dict):
            return self.dias_laborales
        
        # Configuraciones predefinidas
        configs = {
            self.HORARIO_LUNES_VIERNES: {
                'lunes': True,
                'martes': True,
                'miercoles': True,
                'jueves': True,
                'viernes': True,
                'sabado': False,
                'domingo': False,
            },
            self.HORARIO_LUNES_SABADO: {
                'lunes': True,
                'martes': True,
                'miercoles': True,
                'jueves': True,
                'viernes': True,
                'sabado': True,
                'domingo': False,
            },
            self.HORARIO_MARTES_SABADO: {
                'lunes': False,
                'martes': True,
                'miercoles': True,
                'jueves': True,
                'viernes': True,
                'sabado': True,
                'domingo': False,
            },
        }
        
        return configs.get(self.tipo_horario, configs[self.HORARIO_LUNES_VIERNES])
    
    def es_dia_laboral(self, fecha):
        """
        Verifica si una fecha es día laboral según configuración de la empresa
        
        Args:
            fecha: datetime.date o datetime.datetime
            
        Returns:
            bool: True si es día laboral, False si no
        """
        from datetime import datetime, date
        
        # Convertir a date si es datetime
        if isinstance(fecha, datetime):
            fecha = fecha.date()
        
        # Nombres de días en español (lowercase)
        dias_semana = ['lunes', 'martes', 'miercoles', 'jueves', 'viernes', 'sabado', 'domingo']
        dia_nombre = dias_semana[fecha.weekday()]
        
        config = self.get_dias_laborales_config()
        return config.get(dia_nombre, False)
    
    def ajustar_a_dia_laboral(self, fecha, direccion='siguiente'):
        """
        Ajusta una fecha al día laboral más cercano según configuración
        
        Args:
            fecha: datetime.date o datetime.datetime
            direccion: 'siguiente' o 'anterior'
            
        Returns:
            date: Fecha ajustada al día laboral más cercano
        """
        from datetime import datetime, date, timedelta
        
        # Convertir a date si es datetime
        if isinstance(fecha, datetime):
            fecha = fecha.date()
        
        # Si ya es día laboral, retornar
        if self.es_dia_laboral(fecha):
            return fecha
        
        # Buscar día laboral
        delta = timedelta(days=1 if direccion == 'siguiente' else -1)
        fecha_ajustada = fecha
        max_intentos = 7  # Máximo una semana
        
        for _ in range(max_intentos):
            fecha_ajustada += delta
            if self.es_dia_laboral(fecha_ajustada):
                return fecha_ajustada
        
        # Si no encuentra en una semana, retornar original
        return fecha
    
    def clean(self):
        """Validaciones personalizadas"""
        super().clean()
        
        # EICE debe tener NUID
        if self.tipo == TipoEmpresa.EICE:
            if not self.nuid:
                raise ValidationError({
                    'nuid': 'NUID es obligatorio para empresas EICE'
                })
            # NUPS solo es obligatorio si presta servicio de aseo
            if 'ASEO' in (self.servicios or []) and not self.nups:
                raise ValidationError({
                    'nups': 'NUPS es obligatorio para empresas EICE que prestan servicio de aseo'
                })
        
        # Empresa Pública no debe tener NUID ni NUPS
        elif self.tipo == TipoEmpresa.PUBLICA:
            if self.nuid:
                raise ValidationError({
                    'nuid': 'NUID no aplica para Empresas Públicas Descentralizadas'
                })
            if self.nups:
                raise ValidationError({
                    'nups': 'NUPS no aplica para Empresas Públicas Descentralizadas'
                })
        
        # Validar formato NIT
        if self.nit:
            try:
                nit_parts = self.nit.split('-')
                if len(nit_parts) != 2 or not nit_parts[0].isdigit() or not nit_parts[1].isdigit():
                    raise ValidationError({
                        'nit': 'NIT debe tener formato: 123456789-1'
                    })
            except:
                raise ValidationError({
                    'nit': 'NIT debe tener formato: 123456789-1'
                })
        
        # Validar servicios para EICE
        if self.tipo == TipoEmpresa.EICE and self.servicios:
            servicios_validos = [
                'ACUEDUCTO', 'ALCANTARILLADO', 'ASEO', 'GAS', 
                'ENERGIA', 'TELECOMUNICACIONES'
            ]
            for servicio in self.servicios:
                if servicio not in servicios_validos:
                    raise ValidationError({
                        'servicios': f'Servicio "{servicio}" no es válido. Servicios válidos: {", ".join(servicios_validos)}'
                    })
    
    def save(self, *args, **kwargs):
        """Override del save para ejecutar validaciones"""
        # Completar razón social si no se proporciona
        if not self.razon_social:
            self.razon_social = self.nombre

        # Establecer año base de vigencias al crear la empresa.
        # Usamos vigencia ABIERTA si existe; si no, año actual como último recurso
        # (solo al crear, no afecta operaciones posteriores).
        if not self.pk and not self.anio_base_vigencia:
            from apps.comun.models import VigenciaFiscal
            vig = VigenciaFiscal.objects.filter(
                empresa=self, estado='ABIERTA'
            ).order_by('-anio').first()
            if vig:
                self.anio_base_vigencia = vig.anio
            else:
                from datetime import datetime
                self.anio_base_vigencia = datetime.now().year

        self.full_clean()
        
        # Detectar cambios en configuración de días laborales para crear historial
        if self.pk:
            try:
                old_instance = Empresa.objects.get(pk=self.pk)
                old_config = old_instance.get_dias_laborales_config()
                new_config = self.get_dias_laborales_config()
                tipo_horario_cambio = old_instance.tipo_horario != self.tipo_horario
                
                # Si hay cambios en la configuración, crear registro en historial
                if old_config != new_config or tipo_horario_cambio:
                    # Guardar primero la empresa
                    super().save(*args, **kwargs)
                    # Crear historial (se hace después del save principal)
                    ConfiguracionDiasLaboralesHistorial.crear_desde_empresa(self)
                    return
            except Empresa.DoesNotExist:
                pass
        
        super().save(*args, **kwargs)


class ConfiguracionDiasLaboralesHistorial(models.Model):
    """
    Historial de configuraciones de días laborales de una empresa.
    
    Cada vez que una empresa cambia su configuración de días laborales,
    se crea un registro en este historial. Esto permite que los cronogramas
    ya creados mantengan su configuración original y no se vean afectados
    por cambios futuros.
    
    Ejemplo de uso:
    - Enero-Abril: Martes a Sábado
    - Mayo en adelante: Lunes a Viernes
    
    Los cronogramas creados en Enero-Abril usarán la configuración Martes-Sábado,
    mientras que los nuevos cronogramas creados desde Mayo usarán Lunes-Viernes.
    """
    
    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)
    
    # === RELACIÓN CON EMPRESA ===
    empresa = models.ForeignKey(
        'Empresa',
        on_delete=models.CASCADE,
        related_name='historial_dias_laborales',
        verbose_name='Empresa'
    )
    
    # === CONFIGURACIÓN ===
    tipo_horario = models.CharField(
        max_length=20,
        choices=Empresa.HORARIO_CHOICES,
        verbose_name='Tipo de Horario'
    )
    
    dias_laborales = models.JSONField(
        verbose_name='Configuración de Días Laborales',
        help_text="{'lunes': true, 'martes': true, ..., 'domingo': false}"
    )
    
    # === CONFIGURACIÓN DE PAGOS ===
    ajustar_pagos_primeros_dias = models.BooleanField(
        default=True,
        verbose_name='Ajustar Pagos Primeros Días',
        help_text='Si contrato firmado días 1-5, pagar antes de fin de mes'
    )
    
    dia_limite_pago_mes = models.IntegerField(
        default=28,
        verbose_name='Día Límite Pago Mes'
    )
    
    # === RANGO DE DÍAS DE PAGO (NUEVO) ===
    dia_inicio_rango_pago = models.IntegerField(
        default=25,
        verbose_name='Día Inicio Rango de Pago',
        help_text='Día del mes a partir del cual se pueden realizar pagos (ej: 25)'
    )
    
    dia_fin_rango_pago = models.IntegerField(
        default=30,
        verbose_name='Día Fin Rango de Pago',
        help_text='Día del mes hasta el cual se pueden realizar pagos (ej: 30)'
    )
    
    # === VIGENCIA ===
    fecha_inicio_vigencia = models.DateField(
        verbose_name='Fecha Inicio Vigencia',
        help_text='Fecha desde la cual aplica esta configuración'
    )
    
    fecha_fin_vigencia = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha Fin Vigencia',
        help_text='Fecha hasta la cual aplica (null = vigente actualmente)'
    )
    
    activo = models.BooleanField(
        default=True,
        verbose_name='Configuración Activa',
        help_text='True si es la configuración vigente actual'
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )
    
    motivo_cambio = models.TextField(
        blank=True,
        null=True,
        verbose_name='Motivo del Cambio',
        help_text='Razón por la cual se cambió la configuración'
    )
    
    class Meta:
        db_table = 'comun_configuracion_dias_laborales_historial'
        verbose_name = 'Historial de Días Laborales'
        verbose_name_plural = 'Historial de Días Laborales'
        ordering = ['-fecha_inicio_vigencia', '-created_at']
        indexes = [
            models.Index(fields=['empresa', 'activo']),
            models.Index(fields=['empresa', 'fecha_inicio_vigencia']),
        ]
    
    def __str__(self):
        estado = "Vigente" if self.activo else f"Hasta {self.fecha_fin_vigencia}"
        return f"{self.empresa.nombre} - {self.get_tipo_horario_display()} ({estado})"
    
    def get_tipo_horario_display(self):
        """Retorna la representación legible del tipo de horario"""
        for choice in Empresa.HORARIO_CHOICES:
            if choice[0] == self.tipo_horario:
                return choice[1]
        return self.tipo_horario
    
    @classmethod
    def crear_desde_empresa(cls, empresa, motivo=None):
        """
        Crea un nuevo registro de historial basado en la configuración actual de la empresa.
        Desactiva el registro anterior si existe.
        
        Args:
            empresa: Instancia de Empresa
            motivo: Texto opcional describiendo el motivo del cambio
            
        Returns:
            ConfiguracionDiasLaboralesHistorial: Nuevo registro creado
        """
        from django.utils import timezone
        
        # Desactivar configuración anterior
        registro_anterior = cls.objects.filter(
            empresa=empresa,
            activo=True
        ).first()
        
        if registro_anterior:
            registro_anterior.activo = False
            registro_anterior.fecha_fin_vigencia = timezone.now().date()
            registro_anterior.save(update_fields=['activo', 'fecha_fin_vigencia'])
        
        # Crear nuevo registro
        return cls.objects.create(
            empresa=empresa,
            tipo_horario=empresa.tipo_horario,
            dias_laborales=empresa.get_dias_laborales_config(),
            ajustar_pagos_primeros_dias=empresa.ajustar_pagos_primeros_dias,
            dia_limite_pago_mes=empresa.dia_limite_pago_mes,
            dia_inicio_rango_pago=getattr(empresa, 'dia_inicio_rango_pago', 25),
            dia_fin_rango_pago=getattr(empresa, 'dia_fin_rango_pago', 30),
            fecha_inicio_vigencia=timezone.now().date(),
            activo=True,
            motivo_cambio=motivo or 'Cambio de configuración de días laborales'
        )
    
    @classmethod
    def obtener_configuracion_vigente(cls, empresa, fecha=None):
        """
        Obtiene la configuración de días laborales vigente para una fecha específica.
        
        Args:
            empresa: Instancia de Empresa
            fecha: Fecha para la cual buscar configuración (default: hoy)
            
        Returns:
            ConfiguracionDiasLaboralesHistorial o dict: Configuración vigente
        """
        from django.utils import timezone
        
        if fecha is None:
            fecha = timezone.now().date()
        
        # Buscar configuración activa para la fecha
        config = cls.objects.filter(
            empresa=empresa,
            fecha_inicio_vigencia__lte=fecha
        ).filter(
            models.Q(fecha_fin_vigencia__gte=fecha) | models.Q(fecha_fin_vigencia__isnull=True)
        ).order_by('-fecha_inicio_vigencia').first()
        
        if config:
            return config
        
        # Si no hay historial, crear uno basado en configuración actual
        return cls.crear_desde_empresa(empresa, motivo='Configuración inicial')
    
    def to_dict(self):
        """Convierte el registro a diccionario para serialización"""
        return {
            'tipo_horario': self.tipo_horario,
            'dias_laborales': self.dias_laborales,
            'ajustar_pagos_primeros_dias': self.ajustar_pagos_primeros_dias,
            'dia_limite_pago_mes': self.dia_limite_pago_mes,
            'dia_inicio_rango_pago': self.dia_inicio_rango_pago,
            'dia_fin_rango_pago': self.dia_fin_rango_pago,
            'fecha_inicio_vigencia': str(self.fecha_inicio_vigencia),
            'fecha_fin_vigencia': str(self.fecha_fin_vigencia) if self.fecha_fin_vigencia else None,
        }