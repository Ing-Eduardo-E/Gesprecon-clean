"""
Enumeraciones del tipo de destino de una comisión.
"""


class TipoDestino:
    DENTRO_DEPTO = 'DENTRO_DEPTO'
    FUERA_DEPTO = 'FUERA_DEPTO'

    CHOICES = [
        (DENTRO_DEPTO, 'Dentro del departamento'),
        (FUERA_DEPTO, 'Fuera del departamento'),
    ]


class TipoTransporte:
    TERRESTRE = 'TERRESTRE'
    AEREO = 'AEREO'
    OTRO = 'OTRO'

    CHOICES = [
        (TERRESTRE, 'Terrestre'),
        (AEREO, 'Aéreo'),
        (OTRO, 'Otro'),
    ]


class TipoDocumentoViatico:
    RESOLUCION_COMISION = 'RESOLUCION_COMISION'
    INFORME_EJECUTIVO = 'INFORME_EJECUTIVO'
    COMPROBANTE_LEGALIZACION = 'COMPROBANTE_LEGALIZACION'

    CHOICES = [
        (RESOLUCION_COMISION, 'Resolución de comisión de servicios'),
        (INFORME_EJECUTIVO, 'Informe ejecutivo de comisión'),
        (COMPROBANTE_LEGALIZACION, 'Comprobante de legalización'),
    ]


class EstadoDocumentoViatico:
    BORRADOR = 'BORRADOR'
    EXPEDIDO = 'EXPEDIDO'
    ANULADO = 'ANULADO'

    CHOICES = [
        (BORRADOR, 'Borrador'),
        (EXPEDIDO, 'Expedido'),
        (ANULADO, 'Anulado'),
    ]
