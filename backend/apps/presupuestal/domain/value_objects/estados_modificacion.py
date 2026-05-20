"""
Value Objects y Enums para estados de modificaciones presupuestales
Basados en normativa colombiana - Decreto 111 de 1996 y Decreto 115 de 1996
"""
from django.db import models


class TipoModificacion(models.TextChoices):
    """
    Tipos de modificaciones presupuestales según normativa colombiana
    """
    ADICION = 'ADICION', 'Adición'
    REDUCCION = 'REDUCCION', 'Reducción'
    CREDITO = 'CREDITO', 'Crédito'
    CONTRACREDITO = 'CONTRACREDITO', 'Contracrédito'
    APLAZAMIENTO = 'APLAZAMIENTO', 'Aplazamiento'
    DESAPLAZAMIENTO = 'DESAPLAZAMIENTO', 'Desaplazamiento'


class EstadoModificacion(models.TextChoices):
    """
    Estados del flujo de aprobación de modificaciones presupuestales
    """
    ELABORACION = 'ELABORACION', 'Elaboración'
    REVISION_TECNICA = 'REVISION_TECNICA', 'Revisión Técnica'
    PENDIENTE_CONCEPTO = 'PENDIENTE_CONCEPTO', 'Pendiente Concepto'
    APROBACION = 'APROBACION', 'Aprobación'
    EJECUTADO = 'EJECUTADO', 'Ejecutado'
    RECHAZADO = 'RECHAZADO', 'Rechazado'
    ANULADO = 'ANULADO', 'Anulado'


class TipoMovimiento(models.TextChoices):
    """
    Tipos de movimiento en detalles de modificación
    """
    AUMENTO = 'AUMENTO', 'Aumento'
    DISMINUCION = 'DISMINUCION', 'Disminución'
    CREDITO = 'CREDITO', 'Crédito'
    CONTRACREDITO = 'CONTRACREDITO', 'Contracrédito'
    APLAZAMIENTO = 'APLAZAMIENTO', 'Aplazamiento'  # Congelar recursos
    DESAPLAZAMIENTO = 'DESAPLAZAMIENTO', 'Desaplazamiento'  # Liberar recursos


class PresupuestoAfectado(models.TextChoices):
    """
    Presupuesto afectado por la modificación
    """
    INGRESOS = 'INGRESOS', 'Ingresos'
    GASTOS = 'GASTOS', 'Gastos'


class TipoActo(models.TextChoices):
    """
    Tipos de acto administrativo que aprueba la modificación
    """
    RESOLUCION = 'RESOLUCION', 'Resolución'
    ACUERDO = 'ACUERDO', 'Acuerdo'
    DECRETO = 'DECRETO', 'Decreto'


class EtapaAprobacion(models.TextChoices):
    """
    Etapas del proceso de aprobación
    """
    REVISION_TECNICA = 'REVISION_TECNICA', 'Revisión Técnica'
    CONCEPTO_CONTADOR = 'CONCEPTO_CONTADOR', 'Concepto Contador'
    CONCEPTO_DNP = 'CONCEPTO_DNP', 'Concepto DNP'
    APROBACION_DIRECTOR = 'APROBACION_DIRECTOR', 'Aprobación Director'
    APROBACION_JUNTA = 'APROBACION_JUNTA', 'Aprobación Junta'
    APROBACION_CONFIS = 'APROBACION_CONFIS', 'Aprobación CONFIS'


class ConceptoAprobacion(models.TextChoices):
    """
    Concepto de aprobación
    """
    APROBADO = 'APROBADO', 'Aprobado'
    RECHAZADO = 'RECHAZADO', 'Rechazado'
    DEVUELTO = 'DEVUELTO', 'Devuelto'
