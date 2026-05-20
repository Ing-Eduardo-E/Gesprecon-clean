"""
Modelos Django para catálogos contables CGN (Plan de Cuentas)
Capa de Infrastructure - Clean Architecture
"""
from django.db import models


class TipoEntidadContable(models.TextChoices):
    """Tipos de entidad para catálogos contables según normativa CGN"""
    ENTIDAD_PUBLICA = 'PUBLICA', 'Entidades Públicas'
    EICE = 'EICE', 'Empresas Industriales y Comerciales del Estado'


class CatalogoContable(models.Model):
    """
    Catálogo contable unificado para entidades públicas y EICE
    Basado en Plan Único de Cuentas según normativa colombiana CGN
    """
    id = models.AutoField(primary_key=True)

    codigo = models.CharField(
        max_length=50,
        verbose_name="Código Contable",
        help_text="Código según Plan Único de Cuentas (ej: 410101)"
    )

    denominacion = models.CharField(
        max_length=500,
        db_column='nombre',  # La columna real en la DB se llama 'nombre'
        verbose_name="Denominación",
        help_text="Descripción oficial de la cuenta contable"
    )

    tipo_entidad = models.CharField(
        max_length=20,
        choices=TipoEntidadContable.choices,
        verbose_name="Tipo de Entidad",
        help_text="PUBLICA para CCPET, EICE para catálogos EICE"
    )

    # Clasificación contable
    clase_contable = models.IntegerField(
        db_column='clase',  # La columna real en la DB se llama 'clase'
        default=1,
        verbose_name="Clase Contable",
        help_text="Primer dígito del código (1-9)"
    )

    nivel = models.PositiveIntegerField(
        default=1,
        verbose_name="Nivel Jerárquico",
        help_text="Nivel de detalle del código contable"
    )

    # Naturaleza contable
    naturaleza = models.CharField(
        max_length=10,
        choices=[
            ('DEBITO', 'Débito'),
            ('CREDITO', 'Crédito'),
        ],
        default='DEBITO',
        verbose_name="Naturaleza Contable"
    )
    
    # Descripción adicional
    descripcion = models.TextField(
        blank=True,
        null=True,
        verbose_name="Descripción",
        help_text="Descripción detallada de la cuenta"
    )

    # Auditoría
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de actualización"
    )

    class Meta:
        app_label = 'presupuestal'
        verbose_name = "Catálogo Contable"
        verbose_name_plural = "Catálogos Contables"
        db_table = "catalogos_contables"
        ordering = ['tipo_entidad', 'codigo']
        unique_together = [('codigo', 'tipo_entidad')]
        indexes = [
            models.Index(fields=['codigo', 'tipo_entidad'], name='idx_contable_codigo_tipo'),
            models.Index(fields=['clase_contable', 'tipo_entidad'], name='idx_contable_clase'),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.denominacion[:50]}"

    @property
    def denominacion_display(self):
        """Retorna la denominación estándar"""
        return self.denominacion

    @property
    def es_cuenta_movimiento(self):
        """Verificar si es cuenta de movimiento (>= 6 dígitos)"""
        return len(self.codigo.replace('.', '')) >= 6

    @property
    def es_clase_gasto(self):
        """Verificar si es clase 5 (Gastos)"""
        return self.clase_contable == '5'

    @property
    def es_clase_ingreso(self):
        """Verificar si es clase 4 (Ingresos)"""
        return self.clase_contable == '4'

    @property
    def es_clase_pasivo(self):
        """Verificar si es clase 2 (Pasivo - CxP)"""
        return self.clase_contable == '2'

    @property
    def es_clase_activo(self):
        """Verificar si es clase 1 (Activo - CxC)"""
        return self.clase_contable == '1'

    @property
    def es_clase_resultado(self):
        """Verificar si es clase de resultado (4, 5, 6, 7)"""
        return self.clase_contable in ['4', '5', '6', '7']

    @property
    def es_clase_balance(self):
        """Verificar si es clase de balance (1, 2, 3)"""
        return self.clase_contable in ['1', '2', '3']

    @property
    def puede_usarse_en_ingresos(self):
        """Verificar si puede usarse para homologar ingresos presupuestales"""
        return self.clase_contable in ['4', '1', '9']

    @property
    def puede_usarse_en_gastos(self):
        """Verificar si puede usarse para homologar gastos presupuestales"""
        return self.clase_contable in ['5', '2', '6']

    def generar_cuenta_por_pagar(self):
        """
        Generar código de cuenta por pagar desde código de gasto
        Regla: Si es clase 5, generar 24 + dígitos 3-6 del código original
        """
        if not self.es_clase_gasto:
            return None

        codigo_limpio = self.codigo.replace('.', '')
        if len(codigo_limpio) >= 6:
            return f"24{codigo_limpio[2:6]}"

        # Fallback: cuenta por pagar genérica
        return "240100"

    def save(self, *args, **kwargs):
        """Override save para calcular clase_contable y nivel automáticamente"""
        # Calcular clase contable (primer dígito)
        codigo_limpio = self.codigo.replace('.', '').strip()
        if codigo_limpio:
            self.clase_contable = codigo_limpio[0]
            self.nivel = len(codigo_limpio)

        super().save(*args, **kwargs)


class TipoPresupuestoContraloria(models.TextChoices):
    """Tipos de presupuesto para catálogos de contraloría"""
    INGRESO = 'INGRESO', 'Ingresos'
    GASTO = 'GASTO', 'Gastos'


class CatalogoContraloria(models.Model):
    """
    Catálogo de prefijos de contraloría para códigos presupuestales
    Los códigos finales se construyen como: PREFIJO.CODIGO_RUBRO
    """
    id = models.AutoField(primary_key=True)

    codigo = models.CharField(
        max_length=20,
        verbose_name="Código/Prefijo",
        help_text="Prefijo de contraloría (ej: 1011, A1, C2A)"
    )

    nombre = models.CharField(
        max_length=500,
        verbose_name="Nombre de la Cuenta",
        help_text="Descripción del prefijo de contraloría"
    )

    tipo_presupuesto = models.CharField(
        max_length=10,
        choices=TipoPresupuestoContraloria.choices,
        verbose_name="Tipo de Presupuesto",
        help_text="INGRESO o GASTO"
    )

    # Auditoría
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de actualización"
    )

    class Meta:
        app_label = 'presupuestal'
        verbose_name = "Catálogo Contraloría"
        verbose_name_plural = "Catálogos Contraloría"
        db_table = "catalogos_contraloria"
        ordering = ['tipo_presupuesto', 'codigo']
        unique_together = [('codigo', 'tipo_presupuesto')]
        indexes = [
            models.Index(fields=['tipo_presupuesto'], name='idx_contraloria_tipo'),
            models.Index(fields=['codigo', 'tipo_presupuesto'], name='idx_contraloria_codigo'),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.nombre[:50]}"

    def construir_codigo_completo(self, codigo_rubro: str) -> str:
        """
        Construye el código completo de contraloría
        
        Args:
            codigo_rubro: Código presupuestal (ej: "1.1.02.06.006.06" o "2.1.1.01.03.068")
            
        Returns:
            Código completo: "PREFIJO.CODIGO_RUBRO"
            Ej: "1011.1.1.02.06.006.06" o "A1.2.1.1.01.03.068"
        """
        # Normalizar el código del rubro (quitar espacios y puntos extras)
        codigo_limpio = codigo_rubro.strip()
        return f"{self.codigo}.{codigo_limpio}"
