"""
Servicio: Exportación CHIP — ECIC (Evaluación Control Interno Contable)
Formulario: CGN2016_EVALUACIÓN_CONTROL_INTERNO_CONTABLE

MAPEO CUANTITATIVO:
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ # │ Campo archivo CHIP          │ Fuente en Gesprecon                      │
  ├───┼─────────────────────────────┼──────────────────────────────────────────┤
  │ 1 │ CONCEPTO                    │ PreguntaECIC.codigo                      │
  │ 2 │ DESCRIPCION_CONCEPTO        │ PreguntaECIC.texto                       │
  │ 3 │ EXISTENCIA                  │ RespuestaECIC.respuesta_existencia       │
  │ 4 │ EFECTIVIDAD                 │ RespuestaECIC.respuesta_efectividad      │
  │ 5 │ PUNTAJE_EXISTENCIA          │ RespuestaECIC.puntaje_existencia (calc)  │
  │ 6 │ PUNTAJE_EFECTIVIDAD         │ RespuestaECIC.puntaje_efectividad (calc) │
  │ 7 │ PUNTAJE_TOTAL               │ RespuestaECIC.puntaje_total (calc)       │
  └─────────────────────────────────────────────────────────────────────────────┘

MAPEO CUALITATIVO:
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ Campo archivo CHIP              │ Fuente en Gesprecon                      │
  ├─────────────────────────────────┼──────────────────────────────────────────┤
  │ FORTALEZAS                      │ EvaluacionECIC.fortalezas                │
  │ DEBILIDADES                     │ EvaluacionECIC.debilidades               │
  │ AVANCES_Y_MEJORAS               │ EvaluacionECIC.avances                   │
  │ RECOMENDACIONES                 │ EvaluacionECIC.recomendaciones            │
  │ CALIFICACION_TOTAL              │ EvaluacionECIC.calificacion_total (calc) │
  └─────────────────────────────────────────────────────────────────────────────┘

Periodicidad: Anual — Corte 31 Dic, plazo 28 Feb
"""

from decimal import Decimal
from apps.comun.utils.money import m2
from typing import Dict, List

from apps.contabilidad.infrastructure.models.reportes.ecic_model import (
    PreguntaECIC,
    EvaluacionECIC,
    RespuestaECIC,
    CategoriaECIC,
    OpcionRespuestaECIC,
)
from apps.contabilidad.domain.services.exportacion.utils.formato_plano import FormatoPlanoTXT


# ─────────────────────────────────────────────────
# CONSTANTES
# ─────────────────────────────────────────────────

ECIC_CUANTITATIVA_COLUMNAS = [
    'CONCEPTO',                 # col 1 → PreguntaECIC.codigo
    'DESCRIPCION_CONCEPTO',     # col 2 → PreguntaECIC.texto
    'EXISTENCIA',               # col 3 → RespuestaECIC.respuesta_existencia
    'EFECTIVIDAD',              # col 4 → RespuestaECIC.respuesta_efectividad
    'PUNTAJE_EXISTENCIA',       # col 5 → RespuestaECIC.puntaje_existencia
    'PUNTAJE_EFECTIVIDAD',      # col 6 → RespuestaECIC.puntaje_efectividad
    'PUNTAJE_TOTAL',            # col 7 → RespuestaECIC.puntaje_total
]

# Preguntas estándar CGN (Resolución 193/2016)
PREGUNTAS_ECIC_ESTANDAR = [
    # (codigo, texto, categoria)
    ('1.1', '¿La entidad cuenta con políticas contables formalmente adoptadas?', CategoriaECIC.POLITICAS_CONTABLES),
    ('1.2', '¿Las políticas contables se aplican en el desarrollo del proceso contable?', CategoriaECIC.POLITICAS_CONTABLES),
    ('1.3', '¿Se cuenta con una política formal de reconocimiento, medición y revelación?', CategoriaECIC.POLITICAS_CONTABLES),
    ('1.4', '¿Las políticas se actualizan según cambios normativos?', CategoriaECIC.POLITICAS_CONTABLES),
    ('2.1', '¿Se identifican oportunamente los hechos económicos de la entidad?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.2', '¿Se clasifican correctamente los hechos económicos en las cuentas correspondientes?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.3', '¿Se registran los hechos económicos en el período en que ocurren (devengo)?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.4', '¿Se realizan conciliaciones periódicas entre los saldos contables y los soportes documentales?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.5', '¿Se realiza análisis, depuración y seguimiento de cuentas permanentemente?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.6', '¿Se elaboran los estados financieros en las fechas establecidas?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.7', '¿Los cierres contables se realizan oportunamente?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.8', '¿Se cuenta con soporte documental de las operaciones contables?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.9', '¿Se concilian los saldos de las cuentas recíprocas con las entidades correspondientes?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.10', '¿Se realiza la depreciación, amortización y agotamiento de los activos?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.11', '¿Se evalúa el deterioro de los activos?', CategoriaECIC.PROCESO_CONTABLE),
    ('2.12', '¿Se reconocen las provisiones, contingencias y pasivos estimados?', CategoriaECIC.PROCESO_CONTABLE),
    ('3.1', '¿Se publican los estados financieros en la página web de la entidad?', CategoriaECIC.RENDICION_CUENTAS),
    ('3.2', '¿Se transmite la información contable a la CGN en los plazos establecidos?', CategoriaECIC.RENDICION_CUENTAS),
    ('3.3', '¿Se reportan las operaciones recíprocas a la CGN?', CategoriaECIC.RENDICION_CUENTAS),
    ('3.4', '¿Se atienden oportunamente los requerimientos de la CGN?', CategoriaECIC.RENDICION_CUENTAS),
    ('3.5', '¿Los estados financieros incluyen las notas explicativas?', CategoriaECIC.RENDICION_CUENTAS),
    ('3.6', '¿Se presenta la información contable a los órganos de control?', CategoriaECIC.RENDICION_CUENTAS),
    ('4.1', '¿Se identifican los riesgos asociados al proceso contable?', CategoriaECIC.GESTION_RIESGO),
    ('4.2', '¿Se evalúan los riesgos contables identificados?', CategoriaECIC.GESTION_RIESGO),
    ('4.3', '¿Se implementan controles para mitigar los riesgos contables?', CategoriaECIC.GESTION_RIESGO),
    ('4.4', '¿Se hace seguimiento a la efectividad de los controles implementados?', CategoriaECIC.GESTION_RIESGO),
    ('4.5', '¿Se cuenta con un mapa de riesgos del proceso contable?', CategoriaECIC.GESTION_RIESGO),
    ('4.6', '¿Se reportan las deficiencias del control interno contable?', CategoriaECIC.GESTION_RIESGO),
    ('4.7', '¿Se implementan acciones correctivas frente a las deficiencias identificadas?', CategoriaECIC.GESTION_RIESGO),
    ('4.8', '¿Existe un comité o instancia para la gestión del riesgo contable?', CategoriaECIC.GESTION_RIESGO),
    ('4.9', '¿Se capacita al personal involucrado en el proceso contable?', CategoriaECIC.GESTION_RIESGO),
    ('4.10', '¿El sistema de información contable es confiable y seguro?', CategoriaECIC.GESTION_RIESGO),
]

FMT = FormatoPlanoTXT


class ChipECICService:
    """
    Genera archivos planos .txt para la categoría ECIC del CHIP.
    
    Métodos principales:
    ────────────────────
    cargar_preguntas_estandar()   → Pre-carga las 32 preguntas CGN
    obtener_cuestionario()        → Retorna preguntas para el formulario UI
    calcular_evaluacion()         → Calcula puntajes de una evaluación
    generar_reporte_chip()        → CGN2016_ECIC (.txt)
    """
    
    @staticmethod
    def cargar_preguntas_estandar() -> int:
        """
        Pre-carga las preguntas estándar del ECIC (Resolución 193/2016).
        
        Solo crea las que no existen aún (idempotente).
        
        Returns:
            int: cantidad de preguntas creadas
        """
        creadas = 0
        for idx, (codigo, texto, categoria) in enumerate(PREGUNTAS_ECIC_ESTANDAR):
            _, created = PreguntaECIC.objects.get_or_create(
                codigo=codigo,
                defaults={
                    'texto': texto,
                    'categoria': categoria,
                    'orden': idx + 1,
                    'peso_existencia': Decimal('30.00'),
                    'peso_efectividad': Decimal('70.00'),
                }
            )
            if created:
                creadas += 1
        return creadas
    
    @staticmethod
    def obtener_cuestionario() -> List[Dict]:
        """
        Retorna el cuestionario completo para mostrar en la UI.
        
        Mapeo campo → UI:
          PreguntaECIC.codigo   → campo "numero" en el formulario
          PreguntaECIC.texto    → campo "pregunta" en el formulario
          PreguntaECIC.categoria → agrupación visual en el formulario
        
        Returns:
            Lista de dicts agrupados por categoría
        """
        preguntas = PreguntaECIC.objects.filter(
            activa=True
        ).order_by('orden')
        
        resultado = []
        for p in preguntas:
            resultado.append({
                'id': p.id,
                'codigo': p.codigo,
                'texto': p.texto,
                'categoria': p.categoria,
                'categoria_display': p.get_categoria_display(),
                'peso_existencia': m2(p.peso_existencia),
                'peso_efectividad': m2(p.peso_efectividad),
            })
        
        return resultado
    
    @staticmethod
    def calcular_evaluacion(evaluacion: EvaluacionECIC) -> Dict:
        """
        Calcula los puntajes de toda la evaluación.
        
        Cada RespuestaECIC calcula automáticamente:
          puntaje_existencia   = peso_existencia × factor
          puntaje_efectividad  = peso_efectividad × factor
          puntaje_total        = puntaje_existencia + puntaje_efectividad
        
        Factor:
          SI           → 1.00
          PARCIALMENTE → 0.50
          NO           → 0.00
        
        Calificación final: escala 0-5
        """
        respuestas = evaluacion.respuestas.all()
        total_preguntas = respuestas.count()
        
        if total_preguntas == 0:
            return {
                'calificacion': Decimal('0.00'),
                'nivel': 'SIN EVALUAR',
                'total_preguntas': 0,
            }
        
        suma_puntajes = sum(r.puntaje_total for r in respuestas)
        max_posible = total_preguntas * Decimal('100.00')
        calificacion = (suma_puntajes / max_posible) * Decimal('5.00') if max_posible > 0 else Decimal('0.00')
        
        evaluacion.calificacion_total = calificacion
        evaluacion.save(update_fields=['calificacion_total'])
        
        # Clasificar nivel
        if calificacion >= Decimal('4.00'):
            nivel = 'EFICIENTE'
        elif calificacion >= Decimal('3.00'):
            nivel = 'ADECUADO'
        else:
            nivel = 'DEFICIENTE'
        
        return {
            'calificacion': calificacion,
            'nivel': nivel,
            'total_preguntas': total_preguntas,
            'puntaje_total': suma_puntajes,
            'puntaje_maximo': max_posible,
        }
    
    @staticmethod
    def generar_reporte_chip(empresa, vigencia: int) -> Dict:
        """
        Genera el archivo CGN2016_EVALUACIÓN_CONTROL_INTERNO_CONTABLE.
        
        Mapeo exacto campo-a-campo:
          PreguntaECIC.codigo              → CONCEPTO (col 1)
          PreguntaECIC.texto               → DESCRIPCION_CONCEPTO (col 2)
          RespuestaECIC.respuesta_existencia → EXISTENCIA (col 3)
          RespuestaECIC.respuesta_efectividad → EFECTIVIDAD (col 4)
          RespuestaECIC.puntaje_existencia  → PUNTAJE_EXISTENCIA (col 5)
          RespuestaECIC.puntaje_efectividad → PUNTAJE_EFECTIVIDAD (col 6)
          RespuestaECIC.puntaje_total       → PUNTAJE_TOTAL (col 7)
        """
        try:
            evaluacion = EvaluacionECIC.objects.get(
                empresa=empresa,
                vigencia=vigencia,
            )
        except EvaluacionECIC.DoesNotExist:
            return {
                'success': False,
                'errores': [f'No existe evaluación ECIC para la vigencia {vigencia}'],
            }
        
        respuestas = evaluacion.respuestas.select_related(
            'pregunta',
        ).order_by('pregunta__orden')
        
        if not respuestas.exists():
            return {
                'success': False,
                'errores': ['La evaluación no tiene respuestas registradas'],
            }
        
        lineas_detalle = []
        
        for resp in respuestas:
            lineas_detalle.append([
                FMT.formatear_texto(resp.pregunta.codigo),        # → CONCEPTO (col 1)
                FMT.formatear_texto(resp.pregunta.texto, 300),    # → DESCRIPCION_CONCEPTO (col 2)
                FMT.formatear_texto(resp.respuesta_existencia),   # → EXISTENCIA (col 3)
                FMT.formatear_texto(resp.respuesta_efectividad),  # → EFECTIVIDAD (col 4)
                FMT.formatear_decimal(resp.puntaje_existencia),   # → PUNTAJE_EXISTENCIA (col 5)
                FMT.formatear_decimal(resp.puntaje_efectividad),  # → PUNTAJE_EFECTIVIDAD (col 6)
                FMT.formatear_decimal(resp.puntaje_total),        # → PUNTAJE_TOTAL (col 7)
            ])
        
        archivo_bytes = FMT.generar_archivo(
            cabecera=ECIC_CUANTITATIVA_COLUMNAS,
            registros=lineas_detalle,
            incluir_tipo_registro=True,
        )
        
        nombre = f"CGN2016_ECIC_{vigencia}.txt"
        
        return {
            'success': True,
            'archivo': archivo_bytes,
            'nombre_archivo': nombre,
            'registros_count': len(lineas_detalle),
            'calificacion': m2(evaluacion.calificacion_total),
            'cualitativa': {
                'fortalezas': evaluacion.fortalezas,
                'debilidades': evaluacion.debilidades,
                'avances': evaluacion.avances,
                'recomendaciones': evaluacion.recomendaciones,
            },
        }
