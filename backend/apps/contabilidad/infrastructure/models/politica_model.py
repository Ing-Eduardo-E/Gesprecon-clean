"""
Modelos de Políticas Contables
RCP - CGN: Marco Normativo y Políticas de Reconocimiento, Medición y Revelación
"""
from django.db import models
from apps.comun.models.empresa import Empresa
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class TipoPolitica(models.TextChoices):
    RECONOCIMIENTO = 'RECONOCIMIENTO', 'Reconocimiento'
    MEDICION = 'MEDICION', 'Medición'
    REVELACION = 'REVELACION', 'Revelación y Presentación'
    BAJA_CUENTAS = 'BAJA_CUENTAS', 'Baja en Cuentas'
    ESTIMACION = 'ESTIMACION', 'Cambio en Estimaciones Contables'
    OTRO = 'OTRO', 'Otro'


class CategoriaPolitica(models.TextChoices):
    """Categorías según el Marco Conceptual RCP-CGN"""
    ACTIVOS = 'ACTIVOS', 'Activos'
    PASIVOS = 'PASIVOS', 'Pasivos'
    PATRIMONIO = 'PATRIMONIO', 'Patrimonio / Activo Neto'
    INGRESOS = 'INGRESOS', 'Ingresos'
    GASTOS = 'GASTOS', 'Gastos y Costos'
    EFECTIVO = 'EFECTIVO', 'Efectivo y Equivalentes'
    INVENTARIOS = 'INVENTARIOS', 'Inventarios'
    PPE = 'PPE', 'Propiedad Planta y Equipo'
    INTANGIBLES = 'INTANGIBLES', 'Activos Intangibles'
    PRESTACIONES = 'PRESTACIONES', 'Prestaciones Sociales'
    INGRESOS_TRIBUTARIOS = 'INGRESOS_TRIBUTARIOS', 'Ingresos Tributarios'
    TRANSFERENCIAS = 'TRANSFERENCIAS', 'Transferencias'
    DEUDA_PUBLICA = 'DEUDA_PUBLICA', 'Deuda Pública'
    OTRO = 'OTRO', 'Otro Tema Contable'


class MarcoNormativo(models.TextChoices):
    """Marcos normativos según CGN"""
    ENTIDADES_GOBIERNO = 'ENTIDADES_GOBIERNO', 'Marco Normativo para Entidades de Gobierno (Res. 414/2014)'
    EICE = 'EICE', 'Marco Normativo para Empresas EICE (Res. 533/2015)'
    LIQUIDACION = 'LIQUIDACION', 'Marco Normativo para Entidades en Liquidación'


class ParametrizacionEntidad(models.Model):
    """
    Parametrización contable de la entidad.
    
    Configura el marco normativo aplicable (RCP) y el tipo de entidad
    para efectos contables según la CGN.
    """
    empresa = models.OneToOneField(
        Empresa,
        on_delete=models.CASCADE,
        related_name='parametrizacion_contable',
        verbose_name='Empresa'
    )

    # Marco normativo
    marco_normativo = models.CharField(
        max_length=25,
        choices=MarcoNormativo.choices,
        default=MarcoNormativo.ENTIDADES_GOBIERNO,
        verbose_name='Marco Normativo Aplicable'
    )

    # Información institucional adicional
    municipio = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Municipio'
    )
    departamento = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Departamento'
    )
    representante_legal = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Representante Legal'
    )
    cargo_representante = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Cargo del Representante Legal'
    )
    contador = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Contador Público'
    )
    tarjeta_profesional_contador = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='Tarjeta Profesional del Contador'
    )

    # Código CHIP de la entidad
    codigo_chip = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Código CHIP',
        help_text='Código de identificación en el sistema CHIP-CGN'
    )

    # Configuración del año fiscal
    mes_inicio_vigencia = models.PositiveSmallIntegerField(
        default=1,
        verbose_name='Mes de Inicio del Período Fiscal',
        help_text='Generalmente enero (1) para entidades públicas colombianas'
    )

    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_parametrizacion_entidad'
        verbose_name = 'Parametrización de Entidad'
        verbose_name_plural = 'Parametrizaciones de Entidad'

    def __str__(self):
        return f"Config. Contable - {self.empresa.nombre} [{self.get_marco_normativo_display()}]"


class PoliticaContable(models.Model):
    """
    Política contable interna de la entidad.
    
    Documenta los criterios de reconocimiento, medición, presentación y
    revelación utilizados por la entidad según el RCP-CGN.
    
    Norma base: Marco Normativo para Entidades de Gobierno (Res. 414/2014)
    o Marco Normativo EICE (Res. 533/2015).
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='politicas_contables',
        verbose_name='Empresa'
    )
    vigencia = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia desde la cual aplica esta política',
        db_index=True
    )

    # Clasificación
    tipo = models.CharField(
        max_length=20,
        choices=TipoPolitica.choices,
        verbose_name='Tipo de Política'
    )
    categoria = models.CharField(
        max_length=25,
        choices=CategoriaPolitica.choices,
        verbose_name='Categoría Contable'
    )

    # Contenido de la política
    titulo = models.CharField(
        max_length=300,
        verbose_name='Título de la Política'
    )
    contenido = models.TextField(
        verbose_name='Contenido de la Política',
        help_text='Descripción detallada de los criterios y prácticas contables'
    )
    
    # Base normativa
    referencia_normativa = models.CharField(
        max_length=500,
        blank=True,
        verbose_name='Referencia Normativa',
        help_text='Ej: Norma de Propiedades, Planta y Equipo - Marco Normativo Entidades de Gobierno'
    )

    # Cuentas contables relacionadas
    cuentas_relacionadas = models.ManyToManyField(
        CatalogoContable,
        blank=True,
        related_name='politicas',
        verbose_name='Cuentas Contables Relacionadas'
    )

    # Control
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    version = models.PositiveSmallIntegerField(
        default=1,
        verbose_name='Versión'
    )
    fecha_aprobacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Aprobación'
    )
    aprobado_por = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Aprobado por'
    )

    # Auditoría
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='politicas_creadas',
        verbose_name='Creado por'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_politica'
        verbose_name = 'Política Contable'
        verbose_name_plural = 'Políticas Contables'
        ordering = ['categoria', 'tipo', 'titulo']
        indexes = [
            models.Index(fields=['empresa', 'vigencia'], name='idx_politica_empresa_vigencia'),
            models.Index(fields=['categoria', 'tipo'], name='idx_politica_categoria'),
        ]

    def __str__(self):
        return f"{self.titulo} ({self.get_tipo_display()}) - v{self.version}"
