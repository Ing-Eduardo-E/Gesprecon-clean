from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.comun.models import Empresa


class ParametrosFacturacion(models.Model):
    """
    Parámetros de configuración para facturación de servicios públicos.
    Centraliza configuración de subsidios, contribuciones y cálculos tarifarios
    según resoluciones CRA (825/2017, 853/2018, 750/2016).
    """
    empresa = models.OneToOneField(
        Empresa,
        on_delete=models.CASCADE,
        related_name='parametros_facturacion',
        verbose_name="Empresa"
    )

    # ===== ALTITUD Y RANGOS DE CONSUMO (CRA 750/2016) =====
    altitud_promedio = models.PositiveIntegerField(
        default=2640,
        verbose_name="Altitud promedio de la zona (msnm)",
        help_text="Metros sobre el nivel del mar. Bogotá: 2640, Cali: 995, Barranquilla: 18"
    )

    # Estos se calculan automáticamente según altitud, pero pueden personalizarse
    consumo_basico_limite = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=13.0,
        verbose_name="Límite de consumo básico (m³)",
        help_text="Clima frío (>2000m): 11m³, Templado (1000-2000m): 13m³, Cálido (<1000m): 16m³"
    )
    consumo_complementario_limite = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=26.0,
        verbose_name="Límite de consumo complementario (m³)",
        help_text="Generalmente el doble del consumo básico"
    )

    # ===== SUBSIDIOS (Ley 142/1994, CRA 825/2017) =====
    # Estratos 1-3 reciben subsidios
    porcentaje_subsidio_e1 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=70.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% Subsidio Estrato 1",
        help_text="Porcentaje de subsidio sobre el consumo básico (típico: 70%)"
    )
    porcentaje_subsidio_e2 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=40.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% Subsidio Estrato 2",
        help_text="Porcentaje de subsidio sobre el consumo básico (típico: 40%)"
    )
    porcentaje_subsidio_e3 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=15.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% Subsidio Estrato 3",
        help_text="Porcentaje de subsidio sobre el consumo básico (típico: 15%)"
    )

    # ===== CONTRIBUCIONES (Ley 142/1994) =====
    # Estratos 5-6, Comercial e Industrial pagan contribuciones
    porcentaje_contribucion_e5 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=50.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% Contribución Estrato 5",
        help_text="Porcentaje de contribución sobre el consumo básico (típico: 50%)"
    )
    porcentaje_contribucion_e6 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=60.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% Contribución Estrato 6",
        help_text="Porcentaje de contribución sobre el consumo básico (típico: 60%)"
    )
    porcentaje_contribucion_comercial = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=50.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% Contribución Comercial",
        help_text="Porcentaje de contribución para uso comercial (típico: 50%)"
    )
    porcentaje_contribucion_industrial = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=30.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% Contribución Industrial",
        help_text="Porcentaje de contribución para uso industrial (típico: 30%)"
    )

    # ===== ALCANTARILLADO (CRA 825/2017) =====
    porcentaje_alcantarillado = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=80.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name="% Alcantarillado sobre Acueducto",
        help_text="Porcentaje del cargo de acueducto para alcantarillado (típico: 70-90%)"
    )

    # ===== ASEO (CRA 853/2018) =====
    aseo_costo_fijo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=5000.00,
        verbose_name="Cargo fijo de aseo",
        help_text="Cargo fijo mensual por servicio de aseo"
    )
    aseo_costo_variable_por_tonelada = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=50000.00,
        verbose_name="Costo variable por tonelada",
        help_text="Costo adicional por tonelada de residuos (comercial/industrial)"
    )

    # ===== INTERESES Y MORA =====
    tasa_interes_mora_mensual = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=1.50,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
        verbose_name="Tasa de interés de mora mensual (%)",
        help_text="Porcentaje mensual de interés por pago tardío"
    )

    # ===== RECONEXIÓN Y OTROS CARGOS =====
    cargo_reconexion = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=50000.00,
        verbose_name="Cargo por reconexión",
        help_text="Costo de reconectar el servicio después de corte"
    )
    cargo_instalacion_medidor = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=150000.00,
        verbose_name="Cargo por instalación de medidor",
        help_text="Costo de instalar nuevo medidor"
    )

    # ===== MÍNIMO VITAL (Acuerdo municipal) =====
    minimo_vital_habilitado = models.BooleanField(
        default=False,
        verbose_name="Mínimo vital habilitado",
        help_text="Si está habilitado el programa de mínimo vital (m³ gratuitos)"
    )
    minimo_vital_metros_e1 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=6.00,
        verbose_name="M³ mínimo vital Estrato 1",
        help_text="Metros cúbicos gratuitos mensuales para estrato 1"
    )
    minimo_vital_metros_e2 = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=6.00,
        verbose_name="M³ mínimo vital Estrato 2",
        help_text="Metros cúbicos gratuitos mensuales para estrato 2"
    )

    # ===== AUDITORÍA =====
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='parametros_facturacion_actualizados'
    )

    class Meta:
        db_table = 'comercial_parametros_facturacion'
        verbose_name = 'Parámetros de Facturación'
        verbose_name_plural = 'Parámetros de Facturación'

    def __str__(self):
        return f"Parámetros de Facturación - {self.empresa.nombre}"

    def get_rango_consumo_basico(self):
        """Retorna (min, max) del rango de consumo básico según altitud"""
        if self.altitud_promedio >= 2000:
            return (0, 11)  # Clima frío
        elif self.altitud_promedio >= 1000:
            return (0, 13)  # Clima templado
        else:
            return (0, 16)  # Clima cálido

    def get_rango_consumo_complementario(self):
        """Retorna (min, max) del rango de consumo complementario según altitud"""
        if self.altitud_promedio >= 2000:
            return (11, 22)  # Clima frío
        elif self.altitud_promedio >= 1000:
            return (13, 26)  # Clima templado
        else:
            return (16, 32)  # Clima cálido

    def get_porcentaje_subsidio(self, estrato):
        """Retorna el porcentaje de subsidio según estrato"""
        subsidios = {
            1: self.porcentaje_subsidio_e1,
            2: self.porcentaje_subsidio_e2,
            3: self.porcentaje_subsidio_e3,
        }
        return subsidios.get(estrato, 0)

    def get_porcentaje_contribucion(self, estrato=None, clase_uso=None):
        """Retorna el porcentaje de contribución según estrato o clase de uso"""
        if clase_uso == 'COMERCIAL':
            return self.porcentaje_contribucion_comercial
        elif clase_uso == 'INDUSTRIAL':
            return self.porcentaje_contribucion_industrial
        elif estrato == 5:
            return self.porcentaje_contribucion_e5
        elif estrato == 6:
            return self.porcentaje_contribucion_e6
        return 0

    def save(self, *args, **kwargs):
        # Auto-ajustar rangos de consumo según altitud si no se han personalizado
        if not self.pk:  # Solo en creación
            if self.altitud_promedio >= 2000:
                self.consumo_basico_limite = 11
                self.consumo_complementario_limite = 22
            elif self.altitud_promedio >= 1000:
                self.consumo_basico_limite = 13
                self.consumo_complementario_limite = 26
            else:
                self.consumo_basico_limite = 16
                self.consumo_complementario_limite = 32
        super().save(*args, **kwargs)
