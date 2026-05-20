"""
DTOs (Data Transfer Objects) para herencia de cronogramas

Estos objetos definen la estructura de datos para la comunicación
entre capas en las operaciones de herencia de cronogramas.
"""

from dataclasses import dataclass
from decimal import Decimal
from datetime import date
from typing import List, Optional


@dataclass
class CuotaCronogramaDTO:
    """
    DTO para datos de una cuota de cronograma

    Representa los datos esenciales de una cuota heredada,
    usado para transferir información entre capas.
    """

    numero_cuota: int
    valor_cuota: Decimal
    porcentaje_cuota: Decimal
    descripcion: str
    fecha_pago_programada: date
    cuota_origen_id: int
    config_snapshot: Optional[dict] = None


@dataclass
class HeredarCronogramaInputDTO:
    """
    DTO de entrada para heredar cronograma

    Define los parámetros necesarios para ejecutar la operación
    de herencia de cronograma desde RP hacia OP.

    Atributos:
        rp_id: ID del Registro Presupuestal origen
        op_id: ID de la Obligación Presupuestal destino
        usuario_id: ID del usuario que ejecuta la operación
        configuracion: Diccionario con configuración de herencia (opcional)
    """

    rp_id: int
    op_id: int
    usuario_id: int
    configuracion: Optional[dict] = None


@dataclass
class HeredarCronogramaOutputDTO:
    """
    DTO de salida para heredar cronograma

    Encapsula el resultado de la operación de herencia,
    incluyendo datos estadísticos y advertencias.

    Atributos:
        exito: Indica si la operación fue exitosa
        op_id: ID de la OP en la que se heredó el cronograma
        cuotas_heredadas: Lista de cuotas heredadas
        total_cuotas: Número total de cuotas heredadas
        valor_total: Suma de valores de todas las cuotas
        advertencias: Lista de mensajes de advertencia
        mensaje: Mensaje descriptivo del resultado
    """

    exito: bool
    op_id: int
    cuotas_heredadas: List[CuotaCronogramaDTO]
    total_cuotas: int
    valor_total: Decimal
    advertencias: List[str]
    mensaje: str


@dataclass
class ValidarCronogramaInputDTO:
    """
    DTO para validar un cronograma antes de heredar

    Permite ejecutar las validaciones sin realizar la persistencia,
    útil para verificar precondiciones.
    """

    rp_id: int
    op_id: int


@dataclass
class ValidarCronogramaOutputDTO:
    """
    DTO con el resultado de las validaciones

    Atributos:
        es_valido: Indica si el cronograma puede heredarse
        errores: Lista de errores encontrados
        advertencias: Lista de advertencias
        total_cuotas_rp: Número de cuotas en el RP
        valor_total_rp: Valor total del cronograma del RP
    """

    es_valido: bool
    errores: List[str]
    advertencias: List[str]
    total_cuotas_rp: int
    valor_total_rp: Decimal
