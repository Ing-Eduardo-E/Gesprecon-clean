"""
Catálogo de normas contractuales aplicables por régimen, tipo y modalidad.
Permite adaptar documentos a entidades PUBLICA (Ley 80) o EICE SPD (Ley 142).
"""
from django.db import models


class RegimenContractual(models.TextChoices):
    ESTATUTO_GENERAL = 'ESTATUTO_GENERAL', 'Estatuto General (Ley 80/1993)'
    DERECHO_PRIVADO_SPD = 'DERECHO_PRIVADO_SPD', 'Derecho Privado SPD (Ley 142/1994)'
    AMBOS = 'AMBOS', 'Ambos regímenes'


class NormativaContractual(models.Model):
    """
    Catálogo editable de normas contractuales colombianas.
    Las plantillas HTML consultan este catálogo para insertar el clausulado correcto
    según el régimen contractual de la empresa contratante.
    """

    class Meta:
        db_table = 'contratacion_normativa_contractual'
        verbose_name = 'Normativa Contractual'
        verbose_name_plural = 'Normativas Contractuales'
        ordering = ['regimen_contractual', 'orden']
        indexes = [
            models.Index(fields=['regimen_contractual', 'vigente']),
            models.Index(fields=['vigente', 'orden']),
        ]

    codigo = models.CharField(
        max_length=60,
        unique=True,
        verbose_name='Código',
        help_text='Identificador único. Ej: LEY_80_1993, LEY_142_1994_ART_31',
    )
    titulo_corto = models.CharField(
        max_length=120,
        verbose_name='Título corto',
        help_text='Ej: Ley 80 de 1993',
    )
    descripcion = models.TextField(
        verbose_name='Descripción',
        help_text='Descripción del instrumento normativo',
    )
    cita_texto = models.TextField(
        verbose_name='Texto de cita',
        help_text='Texto literal a insertar en las plantillas de documentos',
    )
    regimen_contractual = models.CharField(
        max_length=25,
        choices=RegimenContractual.choices,
        default=RegimenContractual.AMBOS,
        verbose_name='Régimen contractual',
    )
    # ["PRESTACION_SERVICIOS", "CONSULTORIA", ...] o ["*"] para todos
    tipo_contratacion_aplicable = models.JSONField(
        default=list,
        verbose_name='Tipos de contratación aplicables',
        help_text='Lista de códigos de TipoContratacion o ["*"] para todos',
    )
    # ["CONTRATACION_DIRECTA", "MINIMA_CUANTIA", ...] o ["*"] para todos
    modalidad_aplicable = models.JSONField(
        default=list,
        verbose_name='Modalidades aplicables',
        help_text='Lista de códigos de ModalidadSeleccion o ["*"] para todos',
    )
    # Permite que cada empresa EICE sobrescriba el título de su manual propio
    personalizable = models.BooleanField(
        default=False,
        verbose_name='Personalizable por empresa',
        help_text='Si True, cada empresa EICE puede indicar el título de su manual propio',
    )
    vigente = models.BooleanField(default=True, verbose_name='Vigente')
    orden = models.IntegerField(
        default=10,
        verbose_name='Orden',
        help_text='Jerarquía de aparición en las plantillas (menor = primero)',
    )

    def __str__(self):
        return f"{self.titulo_corto} [{self.codigo}]"

    def aplica_a(self, tipo_contratacion: str, modalidad: str) -> bool:
        """True si la norma aplica al tipo y modalidad indicados."""
        aplica_tipo = (
            self.tipo_contratacion_aplicable == ['*']
            or tipo_contratacion in self.tipo_contratacion_aplicable
        )
        aplica_modalidad = (
            self.modalidad_aplicable == ['*']
            or modalidad in self.modalidad_aplicable
        )
        return aplica_tipo and aplica_modalidad
