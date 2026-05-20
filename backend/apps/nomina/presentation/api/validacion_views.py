"""
Endpoint de validación de cálculos PILA vs ASOPAGOS

POST /api/nomina/validar-aportes/
Permite comparar los cálculos del módulo con los valores de referencia de ASOPAGOS.
"""
import math
from decimal import Decimal

from apps.comun.utils.money import m2
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

# ─────────────────────────────────────────────
# Constantes de porcentajes
# ─────────────────────────────────────────────

TARIFAS_ARL = {
    1: Decimal('0.00522'),
    2: Decimal('0.01044'),
    3: Decimal('0.02436'),
    4: Decimal('0.04350'),
    5: Decimal('0.06960'),
}

PORCENTAJES = {
    'SALUD_TOTAL': Decimal('0.125'),
    'SALUD_EMPLEADOR': Decimal('0.085'),
    'SALUD_EMPLEADO': Decimal('0.04'),
    'PENSION_TOTAL': Decimal('0.16'),
    'PENSION_EMPLEADOR': Decimal('0.12'),
    'PENSION_EMPLEADO': Decimal('0.04'),
    'CCF': Decimal('0.04'),
    'SENA_PUBLICO': Decimal('0.005'),
    'SENA_PRIVADO': Decimal('0.02'),
    'ICBF': Decimal('0.03'),
    'ESAP': Decimal('0.005'),
    'MINEDU': Decimal('0.01'),
}


def redondeo_asopagos(valor: Decimal) -> int:
    """
    Redondea al múltiplo de 100 más cercano HACIA ARRIBA.
    Algoritmo ASOPAGOS para la planilla PILA colombiana.

    ceil(valor / 100) * 100
    """
    if valor <= 0:
        return 0
    return math.ceil(float(valor) / 100) * 100


def calcular_aporte_redondeado(ibc: Decimal, porcentaje: Decimal) -> int:
    """Calcula ibc * porcentaje y redondea al 100 hacia arriba."""
    return redondeo_asopagos(ibc * porcentaje)


class ValidarAportesAsopagosView(APIView):
    """
    Endpoint para validar que los cálculos del módulo coinciden con ASOPAGOS.

    Implementa exactamente el algoritmo ASOPAGOS:
      1. Calcular aporte bruto por empleado
      2. Redondear al 100 hacia arriba POR EMPLEADO
      3. Sumar los valores ya redondeados (NO redondear el consolidado)

    Ejemplo de request:
    {
        "empleados": [
            {"ibc": 6180465, "nivel_riesgo_arl": 1},
            {"ibc": 2212196, "nivel_riesgo_arl": 1}
        ],
        "es_entidad_publica": true,
        "nivel_riesgo_arl": 1,
        "referencia_asopagos": {
            "salud": 1049200,
            "pension": 1342900,
            "arl": 43900,
            "ccf": 335800,
            "sena": 42100,
            "icbf": 251900,
            "esap": 42100,
            "minedu": 84100,
            "total": 3192000
        }
    }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        empleados_data = request.data.get('empleados', [])
        es_entidad_publica = request.data.get('es_entidad_publica', True)
        nivel_riesgo_default = request.data.get('nivel_riesgo_arl', 1)
        referencia_asopagos = request.data.get('referencia_asopagos', {})

        if not empleados_data:
            return Response({'error': 'Se requiere al menos un empleado.'}, status=400)

        # Inicializar acumuladores
        totales = {
            'salud': 0, 'pension': 0, 'arl': 0, 'ccf': 0,
            'sena': 0, 'icbf': 0, 'esap': 0, 'minedu': 0,
        }
        detalles_empleados = []

        for emp in empleados_data:
            ibc = Decimal(str(emp.get('ibc', 0)))
            nivel_riesgo = emp.get('nivel_riesgo_arl', nivel_riesgo_default)
            tarifa_arl = TARIFAS_ARL.get(nivel_riesgo, TARIFAS_ARL[1])

            # ── Salud ──────────────────────────────────────────────
            salud_total = calcular_aporte_redondeado(ibc, PORCENTAJES['SALUD_TOTAL'])
            salud_empleado = calcular_aporte_redondeado(ibc, PORCENTAJES['SALUD_EMPLEADO'])
            salud_empleador = salud_total - salud_empleado

            # ── Pensión ────────────────────────────────────────────
            pension_total = calcular_aporte_redondeado(ibc, PORCENTAJES['PENSION_TOTAL'])
            pension_empleador = calcular_aporte_redondeado(ibc, PORCENTAJES['PENSION_EMPLEADOR'])
            pension_empleado = pension_total - pension_empleador

            # ── ARL ────────────────────────────────────────────────
            arl = calcular_aporte_redondeado(ibc, tarifa_arl)

            # ── CCF ────────────────────────────────────────────────
            ccf = calcular_aporte_redondeado(ibc, PORCENTAJES['CCF'])

            # ── Parafiscales ───────────────────────────────────────
            sena_pct = PORCENTAJES['SENA_PUBLICO'] if es_entidad_publica else PORCENTAJES['SENA_PRIVADO']
            sena = calcular_aporte_redondeado(ibc, sena_pct)
            icbf = calcular_aporte_redondeado(ibc, PORCENTAJES['ICBF'])
            esap = calcular_aporte_redondeado(ibc, PORCENTAJES['ESAP']) if es_entidad_publica else 0
            minedu = calcular_aporte_redondeado(ibc, PORCENTAJES['MINEDU']) if es_entidad_publica else 0

            # ── Acumular ───────────────────────────────────────────
            totales['salud'] += salud_total
            totales['pension'] += pension_total
            totales['arl'] += arl
            totales['ccf'] += ccf
            totales['sena'] += sena
            totales['icbf'] += icbf
            totales['esap'] += esap
            totales['minedu'] += minedu

            detalles_empleados.append({
                'ibc': int(ibc),
                'salud': {
                    'total': salud_total,
                    'empleador': salud_empleador,
                    'empleado': salud_empleado,
                    'bruto': m2(ibc * PORCENTAJES['SALUD_TOTAL']),
                },
                'pension': {
                    'total': pension_total,
                    'empleador': pension_empleador,
                    'empleado': pension_empleado,
                    'bruto': m2(ibc * PORCENTAJES['PENSION_TOTAL']),
                },
                'arl': arl,
                'ccf': ccf,
                'sena': sena,
                'icbf': icbf,
                'esap': esap,
                'minedu': minedu,
            })

        totales['total'] = sum(v for k, v in totales.items())

        # ── Comparar con referencia ASOPAGOS ───────────────────────
        diferencias = {}
        for concepto, valor_calculado in totales.items():
            valor_asopagos = referencia_asopagos.get(concepto)
            if valor_asopagos is not None and valor_calculado != valor_asopagos:
                diferencias[concepto] = {
                    'calculado': valor_calculado,
                    'asopagos': valor_asopagos,
                    'diferencia': valor_calculado - valor_asopagos,
                }

        return Response({
            'calculado': totales,
            'detalles_empleados': detalles_empleados,
            'referencia_asopagos': referencia_asopagos,
            'diferencias': diferencias,
            'coincide': len(diferencias) == 0,
            'algoritmo': 'ASOPAGOS: ceil(ibc * pct / 100) * 100 por empleado, luego suma',
        })
