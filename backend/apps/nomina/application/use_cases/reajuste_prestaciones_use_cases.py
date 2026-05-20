"""
CASOS DE USO: Reajuste de Prestaciones Sociales por Retroactivo Salarial
DAFP Concepto 241371/2023 — CST Arts. 249, 253

Cuando un decreto de aumento salarial se expide con retroactividad, las prestaciones
sociales liquidadas con el salario anterior deben reliquidarse con el nuevo salario
(último devengado). Este módulo calcula y genera los ajustes correspondientes.

Fórmula base (aplica a todos los tipos de prestación):
    reajuste_campo = valor_campo_pagado × (salario_nuevo - salario_anterior) / salario_anterior

Esta fórmula es exacta porque todas las prestaciones son linealmente proporcionales
al salario base (CST Arts. 249, 253; Decreto Ley 1045/1978).
"""
import logging
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from apps.nomina.infrastructure.models.nomina import NominaEmpleado
from apps.nomina.infrastructure.models.prestaciones import LiquidacionPrestaciones
from apps.nomina.infrastructure.models.retroactivos import (
    DetalleRetroactivo,
    ReajustePrestaciones,
    SimulacionRetroactivo,
)
from django.core.exceptions import ValidationError
from django.db import transaction

logger = logging.getLogger(__name__)

# Tipos de prestación gestionados por este módulo
_CAMPOS_PRESTACION = [
    'cesantias',
    'intereses_cesantias',
    'prima_servicios',
    'prima_navidad',
    'prima_vacaciones',
    'vacaciones',
    'bonificacion_recreacion',
    'bonificacion_servicios',
]

# Estados de liquidación que califican para reajuste
_ESTADOS_CALIFICABLES = {
    LiquidacionPrestaciones.EstadoLiquidacion.PAGADA,
    LiquidacionPrestaciones.EstadoLiquidacion.EN_PAGO,
}

# Tipos de período colectivo que generan prestaciones reajustables
_TIPOS_PERIODO_COLECTIVO = {
    'prima_servicios', 'prima_navidad', 'cesantias',
    'intereses_cesantias', 'vacaciones',
}

# Estados del NominaEmpleado que califican para reajuste.
# Se filtra por el registro del empleado (no por el PeriodoNomina) porque
# el período puede quedar en 'aprobado' aunque el pago ya se haya realizado.
_ESTADOS_NOMINA_CALIFICABLES = {
    NominaEmpleado.EstadoNomina.APROBADO,
    NominaEmpleado.EstadoNomina.PAGADO,
}

# Mapeo: tipo_periodo → campo en NominaEmpleado que contiene el valor pagado
_MAPA_COLECTIVO = {
    'prima_servicios':     'prima_servicios',
    'prima_navidad':       'prima_navidad',
    'cesantias':           'cesantias',
    'intereses_cesantias': 'intereses_cesantias',
    'vacaciones':          'vacaciones',
}


def _redondear(valor: Decimal) -> Decimal:
    """Redondea a la centena más cercana (práctica estándar en reajustes de prestaciones)."""
    return valor.quantize(Decimal('100'), rounding=ROUND_HALF_UP)


def _calcular_reajuste_liquidacion(
    liquidacion: LiquidacionPrestaciones,
    salario_anterior: Decimal,
    salario_nuevo: Decimal,
    fecha_vigencia: date,
) -> dict[str, Any] | None:
    """
    Calcula el reajuste de una liquidación individual.

    Condición de aplicación: la fecha de vigencia del aumento debe ser
    anterior o igual a la fecha_fin del período cubierto por la liquidación
    (CST: el último salario devengado aplica a todo el período).

    Retorna None si la liquidación no califica.
    """
    if fecha_vigencia > liquidacion.fecha_fin:
        return None

    diferencia = salario_nuevo - salario_anterior
    if diferencia <= 0 or salario_anterior <= 0:
        return None

    factor = diferencia / salario_anterior
    reajuste = {}
    total = Decimal('0')

    for campo in _CAMPOS_PRESTACION:
        valor_pagado = getattr(liquidacion, campo, Decimal('0')) or Decimal('0')
        if valor_pagado > 0:
            r = _redondear(valor_pagado * factor)
            reajuste[f'reajuste_{campo}'] = str(r)
            total += r
        else:
            reajuste[f'reajuste_{campo}'] = '0'

    if total <= 0:
        return None

    return {
        'fuente': 'individual',
        'liquidacion_id': liquidacion.id,
        'tipo': liquidacion.get_tipo_display(),
        'tipo_ajuste_original': liquidacion.tipo_ajuste,
        'fecha_inicio': str(liquidacion.fecha_inicio),
        'fecha_fin': str(liquidacion.fecha_fin),
        **reajuste,
        'reajuste_total': str(total),
    }


def _calcular_reajuste_nomina_colectiva(
    nomina_empleado: NominaEmpleado,
    salario_anterior: Decimal,
    salario_nuevo: Decimal,
    fecha_vigencia: date,
) -> dict[str, Any] | None:
    """
    Calcula el reajuste de una prestación colectiva (PeriodoNomina).

    La prestación está almacenada en NominaEmpleado.<campo> correspondiente
    a un PeriodoNomina con tipo_periodo colectivo (prima_servicios, cesantias, etc.).

    Condición de aplicación: fecha_vigencia <= periodo.fecha_fin
    (el decreto de aumento aplica al período causado).

    Retorna None si no califica o el reajuste es cero.
    """
    periodo = nomina_empleado.periodo
    # El período debe contener la fecha de vigencia (solapamiento completo)
    if periodo.fecha_inicio > fecha_vigencia or fecha_vigencia > periodo.fecha_fin:
        return None

    diferencia = salario_nuevo - salario_anterior
    if diferencia <= 0 or salario_anterior <= 0:
        return None

    factor = diferencia / salario_anterior
    tipo_periodo = periodo.tipo_periodo

    campo_nomina = _MAPA_COLECTIVO.get(tipo_periodo)
    if not campo_nomina:
        return None

    valor_pagado = getattr(nomina_empleado, campo_nomina, Decimal('0')) or Decimal('0')
    if valor_pagado <= 0:
        return None

    r = _redondear(valor_pagado * factor)
    if r <= 0:
        return None

    # Inicializar todos los campos de reajuste en cero; solo poblar el que aplica
    reajuste = {f'reajuste_{c}': '0' for c in _CAMPOS_PRESTACION}
    reajuste[f'reajuste_{campo_nomina}'] = str(r)

    return {
        'fuente': 'colectivo',
        'nomina_empleado_id': nomina_empleado.id,
        'periodo_id': periodo.id,
        'periodo_codigo': periodo.codigo,
        'tipo_periodo': tipo_periodo,
        'tipo': periodo.get_tipo_periodo_display(),
        'fecha_inicio': str(periodo.fecha_inicio),
        'fecha_fin': str(periodo.fecha_fin),
        **reajuste,
        'reajuste_total': str(r),
    }


class CalcularReajustePrestacionesUseCase:
    """
    Calcula el reajuste de prestaciones sociales para todos los empleados
    afectados por una simulación de retroactivo.

    Precondiciones:
    - simulacion.estado in ('aprobado', 'aplicado')
    - simulacion.fecha_vigencia debe estar definida

    Postcondiciones:
    - Crea o actualiza el registro ReajustePrestaciones asociado
    - Retorna el objeto ReajustePrestaciones con los totales calculados
    """

    def __init__(self, simulacion_id: int, usuario_id: int):
        self.simulacion_id = simulacion_id
        self.usuario_id = usuario_id

    @transaction.atomic
    def ejecutar(self) -> ReajustePrestaciones:
        simulacion = SimulacionRetroactivo.objects.get(id=self.simulacion_id)

        if simulacion.estado not in ('aprobado', 'aplicado'):
            raise ValidationError(
                'Solo se puede calcular el reajuste de prestaciones para simulaciones '
                'aprobadas o aplicadas.'
            )

        if not simulacion.fecha_vigencia:
            raise ValidationError(
                'La simulación no tiene fecha de vigencia definida. '
                'Es necesaria para determinar qué prestaciones aplican al reajuste.'
            )

        detalles = DetalleRetroactivo.objects.filter(
            simulacion=simulacion,
        ).select_related('empleado')

        if not detalles.exists():
            raise ValidationError(
                'La simulación no tiene empleados calculados. '
                'Ejecute la simulación primero.'
            )

        detalle_por_empleado: list[dict[str, Any]] = []
        total_global = Decimal('0')
        empleados_con_reajuste = 0

        for detalle in detalles:
            reajustes_liquidaciones: list[dict[str, Any]] = []
            total_empleado = Decimal('0')

            # ── Fuente 1: LiquidacionPrestaciones (prestaciones individuales) ──
            liquidaciones = LiquidacionPrestaciones.objects.filter(
                empresa=simulacion.empresa,
                empleado=detalle.empleado,
                estado__in=_ESTADOS_CALIFICABLES,
                # Solo liquidaciones cuyo período de prestaciones cubre la vigencia
                fecha_fin__gte=simulacion.fecha_vigencia,
            ).exclude(tipo_ajuste=LiquidacionPrestaciones.TipoAjuste.RETROACTIVO)

            for liq in liquidaciones:
                resultado = _calcular_reajuste_liquidacion(
                    liq,
                    salario_anterior=Decimal(str(detalle.salario_anterior)),
                    salario_nuevo=Decimal(str(detalle.salario_nuevo)),
                    fecha_vigencia=simulacion.fecha_vigencia,
                )
                if resultado:
                    reajustes_liquidaciones.append(resultado)
                    total_empleado += Decimal(resultado['reajuste_total'])

            # ── Fuente 2: NominaEmpleado en períodos colectivos (prima, cesantías, etc.) ──
            # Condición de solapamiento: el período debe CONTENER la fecha de vigencia
            #   fecha_inicio <= fecha_vigencia  →  el período empezó antes del aumento
            #   fecha_fin    >= fecha_vigencia  →  el período no había cerrado aún
            # Esto excluye períodos causados completamente antes del aumento (2024)
            # y períodos que empezaron después del aumento (ya usan salario nuevo).
            nominas_colectivas = NominaEmpleado.objects.filter(
                empresa=simulacion.empresa,
                empleado=detalle.empleado,
                estado__in=_ESTADOS_NOMINA_CALIFICABLES,
                periodo__tipo_periodo__in=_TIPOS_PERIODO_COLECTIVO,
                periodo__fecha_inicio__lte=simulacion.fecha_vigencia,
                periodo__fecha_fin__gte=simulacion.fecha_vigencia,
            ).select_related('periodo')

            for nomina in nominas_colectivas:
                resultado = _calcular_reajuste_nomina_colectiva(
                    nomina,
                    salario_anterior=Decimal(str(detalle.salario_anterior)),
                    salario_nuevo=Decimal(str(detalle.salario_nuevo)),
                    fecha_vigencia=simulacion.fecha_vigencia,
                )
                if resultado:
                    reajustes_liquidaciones.append(resultado)
                    total_empleado += Decimal(resultado['reajuste_total'])

            if not reajustes_liquidaciones:
                continue

            empleados_con_reajuste += 1
            total_global += total_empleado

            detalle_por_empleado.append({
                'empleado_id': detalle.empleado.id,
                'empleado_codigo': detalle.empleado.codigo,
                'empleado_nombre': detalle.empleado.nombre_completo,
                'salario_anterior': str(detalle.salario_anterior),
                'salario_nuevo': str(detalle.salario_nuevo),
                'diferencia_mensual': str(detalle.diferencia_mensual),
                'liquidaciones': reajustes_liquidaciones,
                'reajuste_total_empleado': str(total_empleado),
            })

        # Crear o actualizar el ReajustePrestaciones
        reajuste, _ = ReajustePrestaciones.objects.update_or_create(
            simulacion=simulacion,
            defaults={
                'empresa': simulacion.empresa,
                'estado': ReajustePrestaciones.EstadoReajuste.CALCULADO,
                'total_reajuste': total_global,
                'total_empleados': empleados_con_reajuste,
                'detalle_empleados': detalle_por_empleado,
                'liquidaciones_generadas_ids': [],
            },
        )

        logger.info(
            '✅ Reajuste de prestaciones calculado — simulación %s: %d empleados, $%s total',
            simulacion.nombre, empleados_con_reajuste, total_global,
        )
        return reajuste


class LiquidarReajustePrestacionesUseCase:
    """
    Genera las liquidaciones de reajuste de prestaciones sociales.

    Por cada empleado con reajuste calculado, crea una LiquidacionPrestaciones
    con tipo_ajuste=RETROACTIVO y estado=BORRADOR. El usuario continúa el
    flujo normal de aprobación y pago.

    Precondiciones:
    - simulacion.estado in ('aprobado', 'aplicado')
    - Existe ReajustePrestaciones.estado == 'calculado' para la simulación
    """

    def __init__(self, simulacion_id: int, usuario_id: int, fecha_liquidacion: date | None = None):
        self.simulacion_id = simulacion_id
        self.usuario_id = usuario_id
        self.fecha_liquidacion = fecha_liquidacion or date.today()

    @transaction.atomic
    def ejecutar(self) -> dict[str, Any]:
        simulacion = SimulacionRetroactivo.objects.get(id=self.simulacion_id)

        if simulacion.estado not in ('aprobado', 'aplicado'):
            raise ValidationError(
                'Solo se pueden liquidar reajustes de simulaciones aprobadas o aplicadas.'
            )

        try:
            reajuste = ReajustePrestaciones.objects.get(simulacion=simulacion)
        except ReajustePrestaciones.DoesNotExist:
            raise ValidationError(
                'No existe un cálculo de reajuste para esta simulación. '
                'Calcule el reajuste primero.'
            )

        if reajuste.estado == ReajustePrestaciones.EstadoReajuste.LIQUIDADO:
            raise ValidationError(
                'El reajuste ya fue liquidado. '
                f'Se generaron {len(reajuste.liquidaciones_generadas_ids)} liquidaciones.'
            )

        if not reajuste.detalle_empleados:
            raise ValidationError('No hay empleados con reajuste a liquidar.')

        liquidaciones_creadas = []
        advertencias = []

        for emp_detalle in reajuste.detalle_empleados:
            empleado_id = emp_detalle['empleado_id']
            total_emp = Decimal(emp_detalle['reajuste_total_empleado'])

            if total_emp <= 0:
                continue

            # Sumar reajustes por tipo de prestación
            reajuste_cesantias = Decimal('0')
            reajuste_intereses_cesantias = Decimal('0')
            reajuste_prima_servicios = Decimal('0')
            reajuste_prima_navidad = Decimal('0')
            reajuste_prima_vacaciones = Decimal('0')
            reajuste_vacaciones = Decimal('0')
            reajuste_bonificacion_recreacion = Decimal('0')
            reajuste_bonificacion_servicios = Decimal('0')

            # Rango de fechas: min/max de las liquidaciones originales
            fechas_inicio = []
            fechas_fin = []

            for liq_detalle in emp_detalle['liquidaciones']:
                reajuste_cesantias += Decimal(liq_detalle.get('reajuste_cesantias', '0'))
                reajuste_intereses_cesantias += Decimal(liq_detalle.get('reajuste_intereses_cesantias', '0'))
                reajuste_prima_servicios += Decimal(liq_detalle.get('reajuste_prima_servicios', '0'))
                reajuste_prima_navidad += Decimal(liq_detalle.get('reajuste_prima_navidad', '0'))
                reajuste_prima_vacaciones += Decimal(liq_detalle.get('reajuste_prima_vacaciones', '0'))
                reajuste_vacaciones += Decimal(liq_detalle.get('reajuste_vacaciones', '0'))
                reajuste_bonificacion_recreacion += Decimal(liq_detalle.get('reajuste_bonificacion_recreacion', '0'))
                reajuste_bonificacion_servicios += Decimal(liq_detalle.get('reajuste_bonificacion_servicios', '0'))
                fechas_inicio.append(date.fromisoformat(liq_detalle['fecha_inicio']))
                fechas_fin.append(date.fromisoformat(liq_detalle['fecha_fin']))

            total_bruto = (
                reajuste_cesantias + reajuste_intereses_cesantias +
                reajuste_prima_servicios + reajuste_prima_navidad +
                reajuste_prima_vacaciones + reajuste_vacaciones +
                reajuste_bonificacion_recreacion + reajuste_bonificacion_servicios
            )

            try:
                nueva_liq = LiquidacionPrestaciones.objects.create(
                    empresa=simulacion.empresa,
                    empleado_id=empleado_id,
                    tipo=LiquidacionPrestaciones.TipoLiquidacion.PARCIAL,
                    tipo_ajuste=LiquidacionPrestaciones.TipoAjuste.RETROACTIVO,
                    fecha_inicio=min(fechas_inicio),
                    fecha_fin=max(fechas_fin),
                    fecha_liquidacion=self.fecha_liquidacion,
                    cesantias=reajuste_cesantias,
                    intereses_cesantias=reajuste_intereses_cesantias,
                    prima_servicios=reajuste_prima_servicios,
                    prima_navidad=reajuste_prima_navidad,
                    prima_vacaciones=reajuste_prima_vacaciones,
                    vacaciones=reajuste_vacaciones,
                    bonificacion_recreacion=reajuste_bonificacion_recreacion,
                    bonificacion_servicios=reajuste_bonificacion_servicios,
                    total_bruto=total_bruto,
                    deducciones=Decimal('0'),
                    total_neto=total_bruto,
                    estado=LiquidacionPrestaciones.EstadoLiquidacion.BORRADOR,
                    observaciones=(
                        f'Reajuste por retroactivo salarial — {simulacion.nombre}. '
                        f'Decreto {simulacion.numero_decreto or "N/A"} vigente desde '
                        f'{simulacion.fecha_vigencia}. '
                        f'Diferencia salarial: ${emp_detalle["diferencia_mensual"]}/mes. '
                        f'Cubre {len(emp_detalle["liquidaciones"])} liquidación(es) originales.'
                    ),
                    desglose_calculo={
                        'tipo': 'reajuste_retroactivo',
                        'simulacion_id': simulacion.id,
                        'simulacion_nombre': simulacion.nombre,
                        'numero_decreto': simulacion.numero_decreto,
                        'fecha_vigencia': str(simulacion.fecha_vigencia),
                        'salario_anterior': emp_detalle['salario_anterior'],
                        'salario_nuevo': emp_detalle['salario_nuevo'],
                        'diferencia_mensual': emp_detalle['diferencia_mensual'],
                        'liquidaciones_origen': emp_detalle['liquidaciones'],
                    },
                )
                liquidaciones_creadas.append(nueva_liq.id)
            except Exception as exc:
                empleado_nombre = emp_detalle.get('empleado_nombre', f'ID {empleado_id}')
                advertencias.append(f'Error creando reajuste para {empleado_nombre}: {exc}')
                logger.error(
                    'Error creando LiquidacionPrestaciones de reajuste para empleado %s: %s',
                    empleado_id, exc,
                )

        # Actualizar el registro de reajuste
        reajuste.estado = ReajustePrestaciones.EstadoReajuste.LIQUIDADO
        reajuste.liquidaciones_generadas_ids = liquidaciones_creadas
        reajuste.fecha_liquidacion = self.fecha_liquidacion
        reajuste.save(update_fields=['estado', 'liquidaciones_generadas_ids', 'fecha_liquidacion', 'updated_at'])

        logger.info(
            '✅ Reajuste de prestaciones liquidado — simulación %s: %d liquidaciones creadas',
            simulacion.nombre, len(liquidaciones_creadas),
        )

        return {
            'mensaje': f'Se crearon {len(liquidaciones_creadas)} liquidaciones de reajuste en estado Borrador.',
            'liquidaciones_generadas': len(liquidaciones_creadas),
            'liquidaciones_ids': liquidaciones_creadas,
            'total_reajuste': str(reajuste.total_reajuste),
            'advertencias': advertencias,
        }
