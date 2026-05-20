"""
Value Objects para CDP (Certificado de Disponibilidad Presupuestal)
Basado en Decreto 111 de 1996 - Artículo 71
Clasificación según Contraloría General de la República de Colombia
"""
from django.db import models


class EstadoCDP(models.TextChoices):
    """
    Estados del Certificado de Disponibilidad Presupuestal
    """
    ELABORADO = 'ELABORADO', 'Elaborado'
    CERTIFICADO = 'CERTIFICADO', 'Certificado'
    ANULADO = 'ANULADO', 'Anulado'
    EXPIRADO = 'EXPIRADO', 'Expirado'


class TipoOperacionCDP(models.TextChoices):
    """
    Tipos de Operación para CDP según clasificación oficial de la Contraloría
    
    Tipos de Pago (TP1-TP5): Para gastos de personal y servicio de deuda
    Tipos de Contrato (C1-C12): Para contratación de bienes y servicios
    """
    # Tipos de Pago (TP1-TP5)
    TP1_NOMINA = 'TP1', '(TP1) Nómina'
    TP2_CONTRIBUCIONES_NOMINA = 'TP2', '(TP2) Contribuciones Inherentes a la Nómina'
    TP3_PRESTACIONES_SOCIALES = 'TP3', '(TP3) Prestaciones Sociales'
    TP4_VIATICOS_GASTOS_TRANSPORTE = 'TP4', '(TP4) Viáticos y Gastos de Transporte'
    TP5_SERVICIO_DEUDA = 'TP5', '(TP5) Servicio de la Deuda'
    
    # Tipos de Contrato (C1-C12)
    C1_PRESTACION_SERVICIOS = 'C1', '(C1) Contratos de Prestación de Servicios'
    C2_CONSULTORIAS = 'C2', '(C2) Consultorías'
    C3_MANTENIMIENTO_REPARACION = 'C3', '(C3) Mantenimiento y Reparación'
    C4_OBRA_PUBLICA = 'C4', '(C4) Obra Pública'
    C5_COMPRA_VENTA_SUMINISTRO = 'C5', '(C5) Compra Ventas y Suministro'
    C6_CONCESION = 'C6', '(C6) Concesión'
    C7_COMODATOS = 'C7', '(C7) Comodatos'
    C8_ARRENDAMIENTOS = 'C8', '(C8) Arrendamientos'
    C9_SEGUROS = 'C9', '(C9) Seguros'
    C10_CONVENIOS = 'C10', '(C10) Convenios'
    C11_EMPRESTITOS = 'C11', '(C11) Empréstitos'
    C12_OTROS = 'C12', '(C12) Otros'


class FuenteFinanciacionCDP(models.TextChoices):
    """
    Fuentes de Financiación según clasificación oficial Contraloría (FF1-FF11)
    """
    FF1_RECURSOS_PROPIOS = 'FF1', '(FF1) Recursos Propios'
    FF2_SGP_EDUCACION = 'FF2', '(FF2) SGP Sector Educación'
    FF3_SGP_SALUD = 'FF3', '(FF3) SGP Sector Salud'
    FF4_SGP_AGUA_SANEAMIENTO = 'FF4', '(FF4) SGP Agua Potable y Saneamiento Básico'
    FF5_SGP_RECREACION_DEPORTE = 'FF5', '(FF5) SGP Recreación y Deporte'
    FF6_SGP_CULTURA = 'FF6', '(FF6) SGP Cultura'
    FF7_CONVENIOS = 'FF7', '(FF7) Convenios'
    FF8_ASIGNACIONES_ESPECIALES = 'FF8', '(FF8) Asignaciones Especiales'
    FF9_CREDITOS = 'FF9', '(FF9) Créditos'
    FF10_OTROS = 'FF10', '(FF10) Otros'
    FF11_REGALIAS = 'FF11', '(FF11) Regalías'


class SituacionFondosCDP(models.TextChoices):
    """
    Situación de Fondos para CDPs
    """
    APROPIACION = 'APROPIACION', 'Apropiación Vigente'
    VIGENCIAS_FUTURAS = 'VIGENCIAS_FUTURAS', 'Vigencias Futuras'
