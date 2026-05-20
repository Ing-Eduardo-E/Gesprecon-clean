"""
Value Objects para el módulo de Ingresos Presupuestales
Enums y tipos de valor inmutables
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional


class EstadoProyeccion(Enum):
    """Estados del presupuesto proyectado de ingresos"""
    PROYECTADO = "PROYECTADO"
    AJUSTADO = "AJUSTADO"
    CERRADO = "CERRADO"


class EstadoReconocimiento(Enum):
    """Estados del reconocimiento de ingreso (REC-YYYY-NNNN)"""
    RECONOCIDO = "RECONOCIDO"
    RECAUDADO_PARCIAL = "RECAUDADO_PARCIAL"
    RECAUDADO_TOTAL = "RECAUDADO_TOTAL"
    ANULADO = "ANULADO"


class EstadoRecaudo(Enum):
    """Estados del recaudo de ingreso (RCA-YYYY-NNNN)"""
    RECAUDADO = "RECAUDADO"
    CONCILIADO = "CONCILIADO"
    ANULADO = "ANULADO"


class MedioPago(Enum):
    """Medios de pago para recaudos"""
    EFECTIVO = "EFECTIVO"
    TRANSFERENCIA = "TRANSFERENCIA"
    CHEQUE = "CHEQUE"
    PSE = "PSE"
    DATAFONO = "DATAFONO"
    CONSIGNACION = "CONSIGNACION"
    OTROS = "OTROS"


@dataclass(frozen=True)
class NumeroReconocimiento:
    """
    Value object para número de reconocimiento
    Formato: REC-YYYY-NNNN
    """
    valor: str
    
    def __post_init__(self):
        if not self.valor:
            raise ValueError("El número de reconocimiento no puede estar vacío")
        if not self.valor.startswith("REC-"):
            raise ValueError("El número de reconocimiento debe iniciar con 'REC-'")
        
        partes = self.valor.split("-")
        if len(partes) != 3:
            raise ValueError("Formato de reconocimiento inválido. Debe ser REC-YYYY-NNNN")
        
        try:
            vigencia = int(partes[1])
            if vigencia < 2020 or vigencia > 2100:
                raise ValueError("Vigencia inválida en número de reconocimiento")
        except ValueError:
            raise ValueError("Vigencia debe ser un año válido")
        
        try:
            consecutivo = int(partes[2])
            if consecutivo < 1:
                raise ValueError("Consecutivo debe ser mayor a 0")
        except ValueError:
            raise ValueError("Consecutivo debe ser numérico")
    
    @staticmethod
    def generar(vigencia: int, consecutivo: int) -> 'NumeroReconocimiento':
        """Genera un número de reconocimiento válido"""
        valor = f"REC-{vigencia}-{consecutivo:04d}"
        return NumeroReconocimiento(valor=valor)


@dataclass(frozen=True)
class NumeroRecaudo:
    """
    Value object para número de recaudo
    Formato: RCA-YYYY-NNNN
    """
    valor: str
    
    def __post_init__(self):
        if not self.valor:
            raise ValueError("El número de recaudo no puede estar vacío")
        if not self.valor.startswith("RCA-"):
            raise ValueError("El número de recaudo debe iniciar con 'RCA-'")
        
        partes = self.valor.split("-")
        if len(partes) != 3:
            raise ValueError("Formato de recaudo inválido. Debe ser RCA-YYYY-NNNN")
        
        try:
            vigencia = int(partes[1])
            if vigencia < 2020 or vigencia > 2100:
                raise ValueError("Vigencia inválida en número de recaudo")
        except ValueError:
            raise ValueError("Vigencia debe ser un año válido")
        
        try:
            consecutivo = int(partes[2])
            if consecutivo < 1:
                raise ValueError("Consecutivo debe ser mayor a 0")
        except ValueError:
            raise ValueError("Consecutivo debe ser numérico")
    
    @staticmethod
    def generar(vigencia: int, consecutivo: int) -> 'NumeroRecaudo':
        """Genera un número de recaudo válido"""
        valor = f"RCA-{vigencia}-{consecutivo:04d}"
        return NumeroRecaudo(valor=valor)
