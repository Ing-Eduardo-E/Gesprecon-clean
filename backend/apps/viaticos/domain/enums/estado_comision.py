"""
Enumeraciones del estado de una comisión de servicios.
"""


class EstadoComision:
    BORRADOR = 'BORRADOR'
    SOLICITADO = 'SOLICITADO'
    APROBADO = 'APROBADO'
    EN_COMISION = 'EN_COMISION'
    PENDIENTE_LEGALIZACION = 'PENDIENTE_LEGALIZACION'
    LEGALIZADO = 'LEGALIZADO'
    ANULADO = 'ANULADO'

    CHOICES = [
        (BORRADOR, 'Borrador'),
        (SOLICITADO, 'Solicitado'),
        (APROBADO, 'Aprobado'),
        (EN_COMISION, 'En comisión'),
        (PENDIENTE_LEGALIZACION, 'Pendiente de legalización'),
        (LEGALIZADO, 'Legalizado'),
        (ANULADO, 'Anulado'),
    ]

    # Transiciones válidas: estado_actual -> [estados_destino]
    TRANSICIONES = {
        BORRADOR: [SOLICITADO, ANULADO],
        SOLICITADO: [APROBADO, ANULADO],
        APROBADO: [EN_COMISION, ANULADO],
        EN_COMISION: [PENDIENTE_LEGALIZACION, ANULADO],
        PENDIENTE_LEGALIZACION: [LEGALIZADO, ANULADO],
        LEGALIZADO: [],
        ANULADO: [],
    }

    @classmethod
    def puede_transitar(cls, estado_actual: str, estado_destino: str) -> bool:
        return estado_destino in cls.TRANSICIONES.get(estado_actual, [])

    @classmethod
    def es_editable(cls, estado: str) -> bool:
        return estado == cls.BORRADOR
