"""
Modelo de infraestructura para Rubros Presupuestales
Basado en Django ORM - Capa de persistencia
"""
from decimal import Decimal
from django.db import models
from django.core.exceptions import ValidationError

from apps.comun.models.empresa import Empresa
from ...domain.value_objects.tipos_presupuestales import (
    TipoCuenta,
    TipoPresupuesto,
    # CentroCostos eliminado - ahora se usa FK a centros_costos.CentroCostoModel
)


class RubroPresupuestal(models.Model):
    """
    Modelo de persistencia para Rubros Presupuestales
    Representa las líneas específicas del presupuesto de cada empresa
    """
    id = models.AutoField(primary_key=True)

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        verbose_name="Empresa",
        help_text="Empresa a la que pertenece este rubro"
    )

    vigencia = models.PositiveIntegerField(
        verbose_name="Vigencia Fiscal",
        help_text="Año fiscal del presupuesto (ej: 2025)",
        db_index=True
    )

    codigo_completo = models.CharField(
        max_length=50,
        verbose_name="Código Completo",
        help_text="Código jerárquico completo del rubro (ej: 1.1.01.001)"
    )

    nivel = models.PositiveIntegerField(
        verbose_name="Nivel",
        help_text="Nivel jerárquico del rubro (1-10)"
    )

    tipo = models.CharField(
        max_length=1,
        choices=TipoCuenta.choices,
        verbose_name="Tipo de Cuenta",
        help_text="A=Auxiliar (agrupación), C=Cuenta Final (ejecutable)"
    )

    nombre_cuenta = models.CharField(
        max_length=500,
        verbose_name="Nombre de la Cuenta"
    )

    definicion = models.TextField(
        blank=True,
        null=True,
        verbose_name="Definición",
        help_text="Descripción detallada del concepto presupuestal"
    )

    soporte_legal = models.TextField(
        blank=True,
        null=True,
        verbose_name="Soporte Legal",
        help_text="Marco normativo que sustenta este rubro"
    )

    tipo_presupuesto = models.CharField(
        max_length=10,
        choices=TipoPresupuesto.choices,
        verbose_name="Tipo de Presupuesto",
        help_text="Clasifica entre Ingresos y Gastos"
    )

    # === CENTRO DE COSTOS ===
    centro_costos = models.ForeignKey(
        'centros_costos.CentroCostoModel',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Centro de Costos",
        related_name='rubros_presupuestales',
        limit_choices_to={'activo': True},
        help_text="Centro de costos para servicios públicos (solo EICE y solo cuentas finales tipo C)"
    )

    # === CAMPOS CONTABLES ===
    cuipo = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Código CUIPO",
        help_text="Código presupuestal sin puntos (ej: 11020600606). Se calcula automáticamente."
    )

    contabilidad_1 = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Contabilidad 1",
        help_text="Primer código de homologación contable. Para Ingresos: Cuenta 13 (Cuentas por Cobrar), Para Gastos: Cuenta 2 (Pasivos)"
    )

    contabilidad_2 = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Contabilidad 2",
        help_text="Segundo código de homologación contable. Para Ingresos: Cuenta 4 (Ingresos), Para Gastos: Cuentas 5 y 6 (Costos)"
    )

    contraloria = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Contraloría",
        help_text="Código de contraloría (definición pendiente)"
    )

    # === BPIN — Banco de Proyectos de Inversión Nacional (DNP) ===
    codigo_bpin = models.CharField(
        max_length=50, blank=True, null=True,
        verbose_name='Código BPIN',
        help_text='Código asignado por el DNP. Solo para rubros de inversión (tipo C, código 2.2.* o 23.*)'
    )
    producto_meta = models.CharField(
        max_length=500, blank=True, null=True,
        verbose_name='Producto / Meta',
        help_text='Descripción del producto o meta física del proyecto de inversión'
    )
    unidad_medida = models.CharField(
        max_length=50, blank=True, null=True,
        verbose_name='Unidad de Medida',
        help_text='Ej: Niños, km, m², unidades'
    )
    meta_fisica = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        verbose_name='Meta Física',
        help_text='Cantidad numérica de la meta del producto'
    )

    # === VALORES PRESUPUESTALES ===
    presupuesto_inicial = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Presupuesto Inicial",
        help_text="Valor presupuestado inicialmente (solo para cuentas finales)"
    )

    presupuesto_actual = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Presupuesto Actual",
        help_text="Valor presupuestado vigente (incluye modificaciones)"
    )

    ejecutado = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Ejecutado",
        help_text="Valor ejecutado del presupuesto (RPs expedidos)"
    )

    cdps_certificados = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="CDPs Certificados",
        help_text="Suma de CDPs CERTIFICADOS activos que reservan este rubro (no comprometidos aún)"
    )

    disponible = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Disponible",
        help_text="Valor disponible para nuevos CDPs (presupuesto_actual - ejecutado - cdps_certificados)"
    )

    # === CONTROL DE APROBACIÓN ===
    presupuesto_aprobado = models.BooleanField(
        default=False,
        verbose_name="Presupuesto Aprobado",
        help_text="Indica si el presupuesto inicial de este rubro ya fue aprobado. "
                 "Cuando es True, no se puede modificar presupuesto_inicial ni eliminar el registro."
    )

    creado_post_aprobacion = models.BooleanField(
        default=False,
        verbose_name="Creado Post-Aprobación",
        help_text="Indica si este rubro fue creado después de aprobar el presupuesto. "
                 "Los rubros creados post-aprobación pueden editarse y tener valor 0."
    )

    # === AUDITORÍA ===
    activo = models.BooleanField(
        default=True,
        verbose_name="Activo"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de actualización"
    )

    created_by = models.CharField(
        max_length=100,
        verbose_name="Creado por",
        help_text="Usuario que creó el registro"
    )

    class Meta:
        app_label = 'presupuestal'
        verbose_name = "Rubro Presupuestal"
        verbose_name_plural = "Rubros Presupuestales"
        db_table = 'rubros_presupuestales'
        ordering = ['empresa', 'vigencia', 'tipo_presupuesto', 'codigo_completo']
        indexes = [
            models.Index(fields=['empresa', 'vigencia']),
            models.Index(fields=['empresa', 'vigencia', 'tipo_presupuesto']),
            models.Index(fields=['empresa', 'vigencia', 'codigo_completo']),
            models.Index(fields=['empresa', 'vigencia', 'activo']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['empresa', 'vigencia', 'codigo_completo'],
                name='unique_codigo_rubro_empresa_vigencia'
            ),
        ]

    def __str__(self):
        return f"{self.empresa.nombre} - {self.codigo_completo} - {self.nombre_cuenta}"

    # === PROPIEDADES CALCULADAS ===

    @property
    def es_cuenta_final(self):
        """Determina si es una cuenta final (tipo C)"""
        return self.tipo == TipoCuenta.CUENTA_FINAL

    @property
    def es_auxiliar(self):
        """Determina si es una cuenta auxiliar (tipo A)"""
        return self.tipo == TipoCuenta.AUXILIAR

    @property
    def es_inversion(self) -> bool:
        """Rubro de inversión según prefijo de código (2.2.* o 23.*)"""
        return (
            self.codigo_completo.startswith('2.2') or
            self.codigo_completo.startswith('23')
        )

    @property
    def puede_eliminarse(self):
        """
        Verifica si el rubro puede ser eliminado según las reglas de aprobación.
        - En borrador: todo puede eliminarse
        - En aprobado: solo los creados post-aprobación pueden eliminarse
        """
        if not self.presupuesto_aprobado:
            return True  # En borrador, todo se puede eliminar

        return self.creado_post_aprobacion  # Aprobado: solo los nuevos

    @property
    def puede_modificar_presupuesto_inicial(self):
        """
        Verifica si se puede modificar el presupuesto inicial.
        - En borrador: todo puede modificarse
        - En aprobado: solo los creados post-aprobación pueden modificarse
        """
        if not self.presupuesto_aprobado:
            return True  # En borrador, todo se puede modificar

        return self.creado_post_aprobacion  # Aprobado: solo los nuevos

    @property
    def puede_editarse(self):
        """
        Verifica si el rubro puede ser editado (nombre, descripción, etc.).
        - En borrador: todo puede editarse
        - En aprobado: solo los creados post-aprobación pueden editarse
        """
        if not self.presupuesto_aprobado:
            return True  # En borrador, todo se puede editar

        return self.creado_post_aprobacion  # Aprobado: solo los nuevos



    # === VALIDACIONES ===

    def clean(self):
        """Validaciones de negocio del modelo"""
        # Validación para centro de costos
        if self.centro_costos and self.tipo != TipoCuenta.CUENTA_FINAL:
            raise ValidationError({
                'centro_costos': 'El centro de costos solo puede asignarse a cuentas finales (tipo C), no a cuentas auxiliares (tipo A)'
            })

        # Validación adicional: PÚBLICAS no pueden tener centro de costos
        if self.centro_costos and self.empresa:
            from apps.centros_costos.domain.value_objects.tipo_entidad import TipoEntidad
            if not TipoEntidad.es_eice(self.empresa.tipo):
                raise ValidationError({
                    'centro_costos': 'Para entidades PÚBLICAS (Alcaldía, Personería) '
                                  'no se permite asignar centro de costos. '
                                  'Solo el centro estándar ADM se usa implícitamente.'
                })

        # Validación para valor = 0 en cuentas tipo C según estado de aprobación
        #
        # Regla:
        #   - Borrador puro (presupuesto_aprobado=False, creado_post_aprobacion=False):
        #       tipo C DEBE tener presupuesto_inicial > 0
        #   - Post-aprobación (creado_post_aprobacion=True, independiente de aprobado):
        #       tipo C PUEDE tener presupuesto_inicial=0 (se financiará por modificaciones)
        #   - Aprobado con flag (presupuesto_aprobado=True, creado_post_aprobacion=True):
        #       idem, permitido
        if self.tipo == TipoCuenta.CUENTA_FINAL and (
            self.presupuesto_inicial is None or float(self.presupuesto_inicial or 0) == 0
        ):
            es_post_aprobacion = self.creado_post_aprobacion or self.presupuesto_aprobado
            if not es_post_aprobacion:
                # Borrador puro: tipo C no puede tener valor 0
                raise ValidationError({
                    'presupuesto_inicial': 'Las cuentas tipo C no pueden tener valor 0 en borrador'
                })
            # Modo post-aprobación: $0 permitido (se financiará por adiciones/créditos)

        # Validación para edición de rubros aprobados
        if self.pk and self.presupuesto_aprobado and not self.creado_post_aprobacion:
            # Obtener instancia original para comparar cambios
            try:
                instancia_original = RubroPresupuestal.objects.get(pk=self.pk)

                # Verificar si se están modificando campos no permitidos
                cambios_no_permitidos = []

                if self.nombre_cuenta != instancia_original.nombre_cuenta:
                    cambios_no_permitidos.append('nombre_cuenta')

                if self.definicion != instancia_original.definicion:
                    cambios_no_permitidos.append('definicion')

                if self.presupuesto_inicial != instancia_original.presupuesto_inicial:
                    cambios_no_permitidos.append('presupuesto_inicial')

                if self.tipo != instancia_original.tipo:
                    cambios_no_permitidos.append('tipo')

                if cambios_no_permitidos:
                    raise ValidationError(
                        f'No se puede modificar este rubro: el presupuesto está aprobado. '
                        f'Solo se pueden editar rubros creados después de la aprobación. '
                        f'Campos no modificables: {", ".join(cambios_no_permitidos)}'
                    )

            except RubroPresupuestal.DoesNotExist:
                pass

    def save(self, *args, **kwargs):
        """Ejecuta validaciones antes de guardar"""
        self.full_clean()
        super().save(*args, **kwargs)
