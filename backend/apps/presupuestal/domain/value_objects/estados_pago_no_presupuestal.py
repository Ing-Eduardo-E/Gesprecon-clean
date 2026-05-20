from django.db import models


class TipoDeduccion(models.TextChoices):
    RETEFUENTE = 'RETEFUENTE', 'Retención en la Fuente'
    RETEIVA = 'RETEIVA', 'Retención de IVA'
    RETEICA = 'RETEICA', 'Retención de ICA'
    ESTAMPILLA = 'ESTAMPILLA', 'Estampilla'
    APORTE_SALUD = 'APORTE_SALUD', 'Aporte Salud'
    APORTE_PENSION = 'APORTE_PENSION', 'Aporte Pensión'
    APORTE_ARL = 'APORTE_ARL', 'Aporte ARL'
    FONDO_SOLIDARIDAD = 'FONDO_SOLIDARIDAD', 'Fondo de Solidaridad'
    EMBARGO = 'EMBARGO', 'Embargo Judicial'
    LIBRANZA = 'LIBRANZA', 'Libranza'
    COOPERATIVA = 'COOPERATIVA', 'Cooperativa'
    SINDICATO = 'SINDICATO', 'Sindicato'
    OTRO = 'OTRO', 'Otra Deducción'


class EstadoPagoNoPresupuestal(models.TextChoices):
    PENDIENTE = 'PENDIENTE', 'Pendiente de Pago'
    PAGADO = 'PAGADO', 'Pagado'
    ANULADO = 'ANULADO', 'Anulado'


class EstadoDeduccion(models.TextChoices):
    CAUSADA = 'CAUSADA', 'Causada'
    ACUMULADA = 'ACUMULADA', 'Acumulada'
    PAGADA = 'PAGADA', 'Pagada'
    ANULADA = 'ANULADA', 'Anulada'


class MedioPagoPNP(models.TextChoices):
    TRANSFERENCIA = 'TRANSFERENCIA', 'Transferencia Bancaria'
    CHEQUE = 'CHEQUE', 'Cheque'
    CONSIGNACION = 'CONSIGNACION', 'Consignación Bancaria'
