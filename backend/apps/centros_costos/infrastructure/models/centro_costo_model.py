"""
Modelo Django: CentroCostoModel

Modelo ORM para persistir catálogo de Centros de Costos.
Este modelo es GLOBAL (no multi-tenant) ya que los centros de costos
son definiciones estándar que aplican a todas las empresas según su tipo.
"""
from django.db import models
from django.core.exceptions import ValidationError

from apps.centros_costos.domain.value_objects.tipo_entidad import TipoEntidad
from apps.centros_costos.domain.value_objects.codigo_centro_costo import CodigoCentroCosto


class CentroCostoModel(models.Model):
    """
    Modelo para Centros de Costos

    Catálogo global de centros de costos según tipo de entidad.
    Los códigos se distribuyen según el TipoEntidad:
    - ESTÁNDAR: ADM, ACU
    - EICE: C_ADM, C_ACU, C_ALC, C_ASE, C_SAL, C_EDU, C_CUL, C_DEP, C_OBR
    - SGP: S_EDU, S_SAL, S_AGO
    - SGR: R_MIN, R_HID
    """

    # Identificador único del centro de costos
    tipo_entidad = models.CharField(
        max_length=20,
        choices=TipoEntidad.choices,
        verbose_name='Tipo de Entidad',
        help_text='Tipo de entidad que utiliza este centro de costos'
    )

    codigo = models.CharField(
        max_length=10,
        choices=CodigoCentroCosto.choices,
        verbose_name='Código',
        help_text='Código del centro de costos según TipoEntidad',
        db_index=True
    )

    # Información descriptiva
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre',
        help_text='Nombre descriptivo del centro de costos'
    )

    descripcion = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción',
        help_text='Descripción opcional del centro de costos'
    )

    # Control de ordenamiento
    orden = models.IntegerField(
        default=0,
        verbose_name='Orden',
        help_text='Orden para mostrar en listados'
    )

    # Control de estado
    activo = models.BooleanField(
        default=True,
        verbose_name='Activo',
        db_index=True,
        help_text='Indica si el centro de costos está activo'
    )

    # Auditoría
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de creación'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualización'
    )

    class Meta:
        verbose_name = 'Centro de Costos'
        verbose_name_plural = 'Centros de Costos'
        db_table = 'centros_costos'
        ordering = ['tipo_entidad', 'orden', 'codigo']
        unique_together = [['tipo_entidad', 'codigo']]
        indexes = [
            models.Index(fields=['tipo_entidad'], name='idx_cc_tipo_entidad'),
            models.Index(fields=['activo'], name='idx_cc_activo'),
            models.Index(
                fields=['tipo_entidad', 'activo'],
                name='idx_cc_tipo_activo'
            ),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.nombre} ({self.get_tipo_entidad_display()})"

    @property
    def nombre_completo(self):
        """Retorna el nombre completo con código y tipo"""
        return f"{self.codigo} - {self.nombre} - {self.get_tipo_entidad_display()}"

    def clean(self):
        """Validaciones personalizadas"""
        super().clean()

        from apps.centros_costos.domain.value_objects.tipo_entidad import TipoEntidad

        # Validar que el código sea válido para el tipo de entidad
        codigos_validos = TipoEntidad.obtener_codigos_permitidos(self.tipo_entidad)
        if self.codigo not in codigos_validos:
            raise ValidationError({
                'codigo': f'El código "{self.codigo}" no es válido para el tipo de entidad '
                          f'"{self.get_tipo_entidad_display()}". '
                          f'Códigos válidos: {codigos_validos}'
            })

        # Validación específica: PÚBLICAS solo pueden usar ADM
        if not TipoEntidad.es_eice(self.tipo_entidad):
            # Es PÚBLICA (Alcaldía/Personería), solo ADM es válido
            if self.codigo == 'ACU':
                raise ValidationError({
                    'codigo': 'Para entidades PÚBLICAS (Alcaldía, Personería) '
                              f'solo se permite el código ADM (Administración Central). '
                              f'El código ACU (Autónomo) solo aplica para EICE.'
                })

    def save(self, *args, **kwargs):
        """Override para ejecutar validaciones"""
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def obtener_por_tipo_entidad(cls, tipo_entidad: str, activo: bool = True):
        """
        Obtiene centros de costos por tipo de entidad

        Args:
            tipo_entidad: Tipo de entidad según TipoEntidad
            activo: Si True, solo retorna centros activos

        Returns:
            QuerySet de CentroCostoModel
        """
        queryset = cls.objects.filter(tipo_entidad=tipo_entidad)
        if activo:
            queryset = queryset.filter(activo=True)
        return queryset.order_by('orden', 'codigo')

    @classmethod
    def obtener_por_codigo(cls, codigo: str):
        """
        Obtiene un centro de costos por código

        Args:
            codigo: Código del centro de costos

        Returns:
            CentroCostoModel o None
        """
        return cls.objects.filter(codigo=codigo, activo=True).first()
