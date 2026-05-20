"""
Modelos: Evaluación de Control Interno Contable (ECIC)
Normativa: Resolución 193 de 2016 (CGN)
Formulario CHIP: CGN2016_EVALUACIÓN_CONTROL_INTERNO_CONTABLE

ESTRUCTURA:
  Sección 1: Elementos del Marco Normativo (cuantitativa, ~32 preguntas)
    - Ponderación: Existencia 30% + Efectividad 70%
    - Opciones: SI / PARCIALMENTE / NO
    
  Sección 2: Valoración Cualitativa
    - Fortalezas, Debilidades, Avances, Recomendaciones

Mapeo de campos → formulario CHIP ECIC:
  ┌──────────────────────────────────┬────────────────────────────────────┐
  │ Campo DB (Gesprecon)             │ Campo en archivo plano CHIP (.txt)│
  ├──────────────────────────────────┼────────────────────────────────────┤
  │ PreguntaECIC.codigo              │ CONCEPTO (col 1)                  │
  │ PreguntaECIC.texto               │ DESCRIPCION_CONCEPTO (col 2)      │
  │ RespuestaECIC.respuesta_existencia│ EXISTENCIA (col 3: SI/PARC/NO)  │
  │ RespuestaECIC.respuesta_efectividad│ EFECTIVIDAD (col 4: SI/PARC/NO)│
  │ RespuestaECIC.puntaje_existencia │ PUNTAJE_EXISTENCIA (col 5, 0-30) │
  │ RespuestaECIC.puntaje_efectividad│ PUNTAJE_EFECTIVIDAD (col 6, 0-70)│
  │ RespuestaECIC.puntaje_total      │ PUNTAJE_TOTAL (col 7, 0-100)     │
  │ EvaluacionECIC.fortalezas        │ FORTALEZAS (sección cualitativa)  │
  │ EvaluacionECIC.debilidades       │ DEBILIDADES (sección cualitativa) │
  │ EvaluacionECIC.avances           │ AVANCES (sección cualitativa)     │
  │ EvaluacionECIC.recomendaciones   │ RECOMENDACIONES (secc. cualitat.) │
  └──────────────────────────────────┴────────────────────────────────────┘

Periodicidad: Anual — Corte 31 Dic, plazo 28 Feb
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from apps.comun.models.empresa import Empresa


class CategoriaECIC(models.TextChoices):
    """Categorías de la evaluación ECIC"""
    POLITICAS_CONTABLES = 'POLITICAS', 'Políticas Contables'
    PROCESO_CONTABLE = 'PROCESO', 'Etapas del Proceso Contable'
    RENDICION_CUENTAS = 'RENDICION', 'Rendición de Cuentas e Información'
    GESTION_RIESGO = 'RIESGO', 'Gestión del Riesgo Contable'


class OpcionRespuestaECIC(models.TextChoices):
    """Opciones de respuesta para cada pregunta"""
    SI = 'SI', 'Sí'
    PARCIALMENTE = 'PARCIALMENTE', 'Parcialmente'
    NO = 'NO', 'No'


class PreguntaECIC(models.Model):
    """
    Pregunta del cuestionario ECIC.
    
    Son aproximadamente 32 preguntas fijas definidas por la CGN.
    Se pre-cargan y no cambian frecuentemente.
    
    Mapeo:
    ──────
    codigo → CONCEPTO (col 1 en CHIP)
    texto  → DESCRIPCION_CONCEPTO (col 2 en CHIP)
    """
    id = models.AutoField(primary_key=True)
    
    codigo = models.CharField(
        max_length=10,
        unique=True,
        verbose_name="Código",
        help_text="→ CONCEPTO (col 1 CHIP). Ej: '1.1', '2.3'"
    )
    
    texto = models.TextField(
        verbose_name="Texto de la Pregunta",
        help_text="→ DESCRIPCION_CONCEPTO (col 2 CHIP)"
    )
    
    categoria = models.CharField(
        max_length=20,
        choices=CategoriaECIC.choices,
        verbose_name="Categoría",
        help_text="Grupo al que pertenece la pregunta"
    )
    
    orden = models.PositiveIntegerField(
        default=0,
        verbose_name="Orden de presentación"
    )
    
    peso_existencia = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('30.00'),
        verbose_name="Peso Existencia (%)",
        help_text="Ponderación del criterio de existencia (normalmente 30%)"
    )
    
    peso_efectividad = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('70.00'),
        verbose_name="Peso Efectividad (%)",
        help_text="Ponderación del criterio de efectividad (normalmente 70%)"
    )
    
    activa = models.BooleanField(
        default=True,
        help_text="¿La pregunta está vigente para el período actual?"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_pregunta_ecic'
        verbose_name = 'Pregunta ECIC'
        verbose_name_plural = 'Preguntas ECIC'
        ordering = ['orden', 'codigo']

    def __str__(self):
        return f"[{self.codigo}] {self.texto[:60]}..."


class EvaluacionECIC(models.Model):
    """
    Cabecera de una evaluación ECIC para una empresa y vigencia.
    
    Contiene la valoración cualitativa (texto libre) y
    los totales calculados de la valoración cuantitativa.
    
    Mapeo cualitativo → CHIP:
    ─────────────────────────
    fortalezas      → FORTALEZAS (texto libre en sección cualitativa)
    debilidades     → DEBILIDADES
    avances         → AVANCES_Y_MEJORAS
    recomendaciones → RECOMENDACIONES
    calificacion_total → CALIFICACION_TOTAL (calculada, escala 1-5)
    """
    id = models.AutoField(primary_key=True)
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='evaluaciones_ecic',
        help_text="Empresa evaluada"
    )
    
    vigencia = models.PositiveIntegerField(
        verbose_name="Vigencia",
        help_text="Año de la evaluación (ej: 2025)"
    )
    
    # --- Valoración cualitativa ---
    
    fortalezas = models.TextField(
        blank=True,
        verbose_name="Fortalezas",
        help_text="→ FORTALEZAS en CHIP. Descripción de las fortalezas del control interno contable"
    )
    
    debilidades = models.TextField(
        blank=True,
        verbose_name="Debilidades",
        help_text="→ DEBILIDADES en CHIP. Descripción de las debilidades identificadas"
    )
    
    avances = models.TextField(
        blank=True,
        verbose_name="Avances y Mejoras",
        help_text="→ AVANCES_Y_MEJORAS en CHIP. Descripción de avances logrados"
    )
    
    recomendaciones = models.TextField(
        blank=True,
        verbose_name="Recomendaciones",
        help_text="→ RECOMENDACIONES en CHIP. Recomendaciones de mejora"
    )
    
    # --- Totales calculados ---
    
    calificacion_total = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        verbose_name="Calificación Total",
        help_text="Calculada automáticamente. Escala 1-5"
    )
    
    fecha_evaluacion = models.DateField(
        null=True,
        blank=True,
        verbose_name="Fecha de Evaluación"
    )
    
    reportado_chip = models.BooleanField(
        default=False,
        verbose_name="¿Reportado a CHIP?"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_evaluacion_ecic'
        verbose_name = 'Evaluación ECIC'
        verbose_name_plural = 'Evaluaciones ECIC'
        unique_together = ('empresa', 'vigencia')
        ordering = ['-vigencia']

    def __str__(self):
        return f"ECIC {self.vigencia} — {self.empresa.nombre} — Cal: {self.calificacion_total}"
    
    def calcular_calificacion(self):
        """
        Calcula la calificación total con base en las respuestas.
        Escala: 0-5 donde 5 = cumplimiento perfecto
        """
        respuestas = self.respuestas.all()
        if not respuestas.exists():
            self.calificacion_total = Decimal('0.00')
            return self.calificacion_total
        
        total_puntaje = sum(r.puntaje_total for r in respuestas)
        max_posible = respuestas.count() * Decimal('100.00')
        
        if max_posible > 0:
            self.calificacion_total = (total_puntaje / max_posible) * Decimal('5.00')
        else:
            self.calificacion_total = Decimal('0.00')
        
        return self.calificacion_total


class RespuestaECIC(models.Model):
    """
    Respuesta individual a una pregunta ECIC.
    
    Mapeo directo a columnas del formulario CHIP:
    ──────────────────────────────────────────────
    pregunta.codigo            → CONCEPTO (col 1)
    pregunta.texto             → DESCRIPCION_CONCEPTO (col 2)
    respuesta_existencia       → EXISTENCIA (col 3)
    respuesta_efectividad      → EFECTIVIDAD (col 4)
    puntaje_existencia         → PUNTAJE_EXISTENCIA (col 5, calculado)
    puntaje_efectividad        → PUNTAJE_EFECTIVIDAD (col 6, calculado)
    puntaje_total              → PUNTAJE_TOTAL (col 7, calculado)
    """
    id = models.AutoField(primary_key=True)
    
    evaluacion = models.ForeignKey(
        EvaluacionECIC,
        on_delete=models.CASCADE,
        related_name='respuestas',
        help_text="Evaluación ECIC a la que pertenece esta respuesta"
    )
    
    pregunta = models.ForeignKey(
        PreguntaECIC,
        on_delete=models.PROTECT,
        related_name='respuestas',
        help_text="Pregunta ECIC respondida"
    )
    
    respuesta_existencia = models.CharField(
        max_length=15,
        choices=OpcionRespuestaECIC.choices,
        verbose_name="Existencia del Control",
        help_text="→ EXISTENCIA (col 3 CHIP). ¿Existe el control?"
    )
    
    respuesta_efectividad = models.CharField(
        max_length=15,
        choices=OpcionRespuestaECIC.choices,
        verbose_name="Efectividad del Control",
        help_text="→ EFECTIVIDAD (col 4 CHIP). ¿Es efectivo el control?"
    )
    
    # Puntajes calculados automáticamente
    puntaje_existencia = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Puntaje Existencia",
        help_text="→ PUNTAJE_EXISTENCIA (col 5 CHIP). Calculado: SI=30, PARCIAL=15, NO=0"
    )
    
    puntaje_efectividad = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Puntaje Efectividad",
        help_text="→ PUNTAJE_EFECTIVIDAD (col 6 CHIP). Calculado: SI=70, PARCIAL=35, NO=0"
    )
    
    puntaje_total = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Puntaje Total",
        help_text="→ PUNTAJE_TOTAL (col 7 CHIP). = puntaje_existencia + puntaje_efectividad"
    )
    
    observaciones = models.TextField(
        blank=True,
        verbose_name="Observaciones",
        help_text="Comentarios adicionales sobre esta pregunta"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_respuesta_ecic'
        verbose_name = 'Respuesta ECIC'
        verbose_name_plural = 'Respuestas ECIC'
        unique_together = ('evaluacion', 'pregunta')
        ordering = ['pregunta__orden']

    def __str__(self):
        return f"[{self.pregunta.codigo}] Exist:{self.respuesta_existencia} Efect:{self.respuesta_efectividad} = {self.puntaje_total}"
    
    def calcular_puntajes(self):
        """
        Calcula los puntajes según las respuestas y pesos de la pregunta.
        
        Lógica de ponderación (Resolución 193/2016):
        - SI           → 100% del peso
        - PARCIALMENTE → 50% del peso
        - NO           → 0% del peso
        
        Pesos normales: Existencia=30%, Efectividad=70%
        """
        # Mapa de respuesta → factor multiplicador
        FACTOR = {
            OpcionRespuestaECIC.SI: Decimal('1.00'),
            OpcionRespuestaECIC.PARCIALMENTE: Decimal('0.50'),
            OpcionRespuestaECIC.NO: Decimal('0.00'),
        }
        
        factor_exist = FACTOR.get(self.respuesta_existencia, Decimal('0.00'))
        factor_efect = FACTOR.get(self.respuesta_efectividad, Decimal('0.00'))
        
        self.puntaje_existencia = self.pregunta.peso_existencia * factor_exist
        self.puntaje_efectividad = self.pregunta.peso_efectividad * factor_efect
        self.puntaje_total = self.puntaje_existencia + self.puntaje_efectividad
        
        return self.puntaje_total
    
    def save(self, *args, **kwargs):
        """Calcula puntajes automáticamente al guardar"""
        self.calcular_puntajes()
        super().save(*args, **kwargs)
