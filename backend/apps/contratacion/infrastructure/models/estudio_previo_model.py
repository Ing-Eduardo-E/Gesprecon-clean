"""
Modelo ORM para Estudio Previo

Según SIA OBSERVA (Contraloría General de la República de Colombia):
- Los Estudios Previos se elaboran en la ETAPA PRE-CONTRACTUAL
- Se requiere CDP certificado (disponibilidad presupuestal) para iniciarlos
- El RP se expide DESPUÉS de la adjudicación, para perfeccionar el contrato
"""
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

from apps.comun.models import Empresa
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.infrastructure.models import RegistroPresupuestal
from apps.autenticacion.models import Usuario

from ...domain.enums.estado_estudio import EstadoEstudio
from ...domain.enums.tipo_contratacion import TipoContratacion
from ...domain.enums.modalidad_seleccion import ModalidadSeleccion
from .proceso_contratacion_model import ProcesoContratacionModel


class EstudioPrevioModel(models.Model):
    """
    Modelo ORM que representa un estudio previo de contratación
    
    Flujo según SIA OBSERVA:
    1. CDP Certificado → Se crea Estudio Previo (etapa pre-contractual)
    2. Invitación Pública / Pliegos según modalidad
    3. Evaluación y Adjudicación
    4. RP Expedido → Se vincula al estudio previo (etapa contractual)
    5. Contrato Firmado
    """

    class Meta:
        db_table = 'contratacion_estudio_previo'
        verbose_name = 'Estudio Previo'
        verbose_name_plural = 'Estudios Previos'
        ordering = ['-fecha_elaboracion']
        unique_together = [['empresa', 'numero_estudio']]
        indexes = [
            models.Index(fields=['empresa', 'numero_estudio']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['proceso_contratacion']),
            models.Index(fields=['tipo_contratacion']),
            models.Index(fields=['modalidad_seleccion']),
            models.Index(fields=['fecha_elaboracion']),
            # Nota: El índice para CDP se maneja automáticamente por el ForeignKey
        ]

    # IDENTIFICACIÓN
    numero_estudio = models.CharField(max_length=100, help_text="Número del estudio previo")
    proceso_contratacion = models.ForeignKey(
        ProcesoContratacionModel,
        on_delete=models.PROTECT,
        related_name='estudios_previos'
    )

    # INFORMACIÓN BÁSICA
    objeto_estudio = models.TextField(help_text="Objeto del estudio previo")
    justificacion = models.TextField(
        help_text="Justificación general (campo legado - usar los campos divididos)",
        blank=True,
        default=''
    )
    # Justificación dividida por secciones (Decreto 1082/2015 Art. 2.2.1.1.2.1.1)
    justificacion_tecnica = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación Técnica',
        help_text='Descripción técnica de la necesidad y especificaciones del bien o servicio'
    )
    justificacion_legal = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación Legal',
        help_text='Fundamentos jurídicos que soportan la contratación'
    )
    justificacion_economica = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación Económica',
        help_text='Análisis de mercado y estimación del valor del contrato'
    )
    tipo_contratacion = models.CharField(
        max_length=50,
        choices=TipoContratacion.get_choices()
    )
    modalidad_seleccion = models.CharField(
        max_length=50,
        choices=ModalidadSeleccion.get_choices()
    )
    estado = models.CharField(
        max_length=50,
        choices=EstadoEstudio.get_choices(),
        default=EstadoEstudio.BORRADOR
    )

    # SECCIÓN II — DESCRIPCIÓN DE LA NECESIDAD
    descripcion_necesidad = models.TextField(
        blank=True,
        default='',
        verbose_name='Descripción de la Necesidad',
        help_text='Descripción del problema institucional y justificación (Sección II del Estudio Previo)'
    )

    # SECCIÓN V — LUGAR DE EJECUCIÓN
    lugar_ejecucion = models.CharField(
        max_length=200,
        blank=True,
        default='',
        verbose_name='Lugar de Ejecución',
        help_text='Municipio o lugar donde se ejecutará el contrato'
    )

    # SECCIÓN VII — IDONEIDAD DEL CONTRATISTA
    idoneidad_contratista = models.TextField(
        blank=True,
        default='',
        verbose_name='Idoneidad del Contratista',
        help_text='Descripción de la idoneidad y condiciones requeridas del contratista'
    )

    # UNSPSC — CLASIFICACIÓN DE BIENES Y SERVICIOS
    clasificacion_unspsc = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Clasificación UNSPSC',
        help_text='Clasificación UNSPSC: lista de {segmento, familia, clase, producto, descripcion}'
    )

    # SECCIÓN IX.b — CONTRATOS SECOP DE REFERENCIA
    contratos_referencia_secop = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Contratos SECOP de Referencia',
        help_text='Contratos similares del SECOP: {entidad, objeto, valor, fecha, contratista}'
    )

    # SECCIÓN XVI — GARANTÍAS
    requiere_garantias = models.BooleanField(
        default=False,
        verbose_name='Requiere Garantías',
        help_text='Indica si el contrato requiere garantías (Sección XVI)'
    )
    detalle_garantias = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Detalle de Garantías',
        help_text='Garantías requeridas: {tipo, porcentaje, vigencia_meses, descripcion}'
    )

    # SECCIÓN XX — SUPERVISIÓN
    supervisor_nombre = models.CharField(
        max_length=200,
        blank=True,
        default='',
        verbose_name='Nombre del Supervisor',
        help_text='Nombre del funcionario designado como supervisor del contrato'
    )
    supervisor_cargo = models.CharField(
        max_length=150,
        blank=True,
        default='',
        verbose_name='Cargo del Supervisor',
        help_text='Cargo del supervisor dentro de la entidad'
    )

    # ESPECIFICACIONES TÉCNICAS
    especificaciones_tecnicas = models.TextField(
        help_text="Especificaciones técnicas del bien o servicio",
        blank=True
    )
    criterios_evaluacion = models.TextField(
        help_text="Criterios de evaluación de propuestas",
        blank=True
    )

    # ANÁLISIS Y ESTUDIOS (JSON)
    analisis_sector = models.JSONField(
        default=dict,
        blank=True,
        help_text="Análisis del sector económico"
    )
    analisis_mercado = models.TextField(
        blank=True,
        default='',
        verbose_name='Análisis de Mercado',
        help_text='Análisis del sector y condiciones del mercado para el objeto contractual'
    )

    # CONDICIONES CONTRACTUALES
    plazo_dias = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='Plazo de Ejecución (días)',
        help_text='Plazo de ejecución del contrato en días calendario'
    )
    justificacion_plazo = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación del Plazo',
        help_text='Justificación técnica del plazo de ejecución propuesto'
    )
    forma_pago = models.TextField(
        blank=True,
        default='',
        verbose_name='Forma de Pago',
        help_text='Forma y condiciones de pago del contrato'
    )
    obligaciones_contratista = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Obligaciones del Contratista',
        help_text='Lista de obligaciones específicas del contratista'
    )
    obligaciones_contratante = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Obligaciones del Contratante',
        help_text='Lista de obligaciones específicas del contratante (entidad)'
    )

    # REQUISITOS HABILITANTES
    requisitos_juridicos = models.TextField(
        blank=True,
        default='',
        verbose_name='Requisitos Jurídicos',
        help_text='Requisitos jurídicos habilitantes para los oferentes'
    )
    requisitos_tecnicos = models.TextField(
        blank=True,
        default='',
        verbose_name='Requisitos Técnicos',
        help_text='Requisitos técnicos habilitantes para los oferentes'
    )
    requisitos_financieros = models.TextField(
        blank=True,
        default='',
        verbose_name='Requisitos Financieros',
        help_text='Requisitos financieros habilitantes para los oferentes'
    )
    cronograma_proceso = models.JSONField(
        default=dict,
        blank=True,
        help_text="Cronograma del proceso de selección"
    )
    matriz_riesgos = models.JSONField(
        default=dict,
        blank=True,
        help_text="Matriz de riesgos del proceso"
    )

    # === PRESUPUESTO ===
    valor_estimado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Valor estimado del contrato"
    )
    
    # CDP - Relación PRINCIPAL (Etapa Pre-Contractual)
    # El estudio previo se crea CON el CDP, ANTES del RP
    cdp = models.ForeignKey(
        CertificadoDisponibilidadPresupuestal,
        on_delete=models.PROTECT,
        related_name='estudios_previos',
        verbose_name='CDP Asociado',
        help_text='CDP certificado que respalda este estudio previo (etapa pre-contractual)',
        # Temporalmente nullable para migración - hacer NOT NULL cuando se complete
        null=True,
        blank=True,
    )
    
    # RP - Relación SECUNDARIA (Etapa Contractual)
    # Se vincula DESPUÉS de la adjudicación, cuando se expide el RP
    registro_presupuestal = models.ForeignKey(
        RegistroPresupuestal,
        on_delete=models.SET_NULL,
        related_name='estudios_previos',
        null=True,
        blank=True,
        help_text='RP asociado después de adjudicación (etapa contractual)'
    )

    # MULTI-TENANT
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        related_name='estudios_previos'
    )

    # METADATOS
    fecha_elaboracion = models.DateField()
    elaborado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='estudios_elaborados'
    )
    aprobado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='estudios_aprobados'
    )
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.numero_estudio} - {self.objeto_estudio[:50]}"
