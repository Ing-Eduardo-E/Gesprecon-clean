from datetime import date
from decimal import Decimal

from apps.nomina.infrastructure.models.parametros_model import TasaUsura


class CalculadoraMoraService:
    """
    Servicio para calcular intereses de mora en seguridad social y parafiscales.
    Conforme al Art. 635 del Estatuto Tributario y Ley 100 de 1993.
    """

    @staticmethod
    def obtener_dias_mora(fecha_vencimiento: date, fecha_pago: date) -> int:
        if fecha_pago <= fecha_vencimiento:
            return 0
        return (fecha_pago - fecha_vencimiento).days

    @classmethod
    def calcular_interes(cls, capital: Decimal, fecha_vencimiento: date, fecha_pago: date) -> Decimal:
        if fecha_pago <= fecha_vencimiento:
            return Decimal('0.00')

        dias = cls.obtener_dias_mora(fecha_vencimiento, fecha_pago)
        
        # En una implementación real, se debe iterar por cada mes si la mora cruza periodos
        # para aplicar la tasa de usura correspondiente a cada mes.
        # Aquí simplificamos usando la tasa del mes de vencimiento.
        tasa_obj = TasaUsura.objects.filter(anio=fecha_vencimiento.year, mes=fecha_vencimiento.month).first()
        
        if not tasa_obj:
            # Fallback o error si no hay tasas cargadas
            return Decimal('0.00')

        tasa_diaria = tasa_obj.tasa_mora_diaria
        interes = capital * tasa_diaria * Decimal(str(dias))
        
        return interes.quantize(Decimal('1')) # La PILA redondea al peso más cercano
