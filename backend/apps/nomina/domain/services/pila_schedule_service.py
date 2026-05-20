from datetime import date, timedelta


class PilaScheduleService:
    """
    Gestiona el cronograma de vencimientos de la PILA según el Decreto 1990 de 2016.
    Basado en los últimos dos dígitos del NIT.
    """

    # Mapeo aproximado según Decreto 1990
    VENCIMIENTOS = {
        (0, 7): 1,
        (8, 14): 2,
        (15, 21): 3,
        (22, 28): 4,
        (29, 35): 5,
        (36, 42): 6,
        (43, 49): 7,
        (50, 56): 8,
        (57, 63): 9,
        (64, 70): 10,
        (71, 77): 11,
        (78, 84): 12,
        (85, 91): 13,
        (92, 99): 14,
    }

    @classmethod
    def obtener_dia_habil_vencimiento(cls, nit: str) -> int:
        """Obtiene el día hábil de vencimiento basado en los últimos 2 dígitos del NIT."""
        try:
            ultimo_dos = int(nit[-2:])
        except (ValueError, TypeError):
            ultimo_dos = 0

        for rS, dia in cls.VENCIMIENTOS.items():
            if rS[0] <= ultimo_dos <= rS[1]:
                return dia
        return 1

    @classmethod
    def calcular_fecha_vencimiento(cls, anio: int, mes: int, nit: str) -> date:
        """
        Calcula la fecha exacta de vencimiento para un periodo de nómina.
        Los aportes se pagan en el mes SIGUIENTE al devengado.
        """
        mes_pago = mes + 1
        anio_pago = anio
        if mes_pago > 12:
            mes_pago = 1
            anio_pago += 1
        
        dia_habil_objetivo = cls.obtener_dia_habil_vencimiento(nit)
        
        # Iterar días del mes de pago para encontrar el N-ésimo día hábil
        fecha = date(anio_pago, mes_pago, 1)
        habiles_contados = 0
        
        # Lista simplificada de festivos (En producción usar librería holidays)
        while habiles_contados < dia_habil_objetivo:
            # 5 = Sábado, 6 = Domingo
            if fecha.weekday() < 5:
                habiles_contados += 1
            if habiles_contados < dia_habil_objetivo:
                fecha += timedelta(days=1)
                
        return fecha
