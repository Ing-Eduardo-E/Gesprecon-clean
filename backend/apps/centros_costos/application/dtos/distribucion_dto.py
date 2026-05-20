"""
DTO: DistribucionDTO

Data Transfer Object para Distribucion.
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from datetime import datetime


@dataclass
class DistribucionItemDTO:
    """
    DTO para un item de distribución (centro de costos con porcentaje)

    Usado en configuración y actualización de distribuciones.
    """

    centro_costo_id: int
    codigo: Optional[str] = None
    nombre: Optional[str] = None
    porcentaje: float = 0.0
    activo: bool = True

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'centro_costo_id': self.centro_costo_id,
            'codigo': self.codigo,
            'nombre': self.nombre,
            'porcentaje': self.porcentaje,
            'activo': self.activo,
        }


@dataclass
class DistribucionPorVigenciaDTO:
    """
    DTO para representar la distribución completa de una vigencia

    Contiene todos los centros de costos con sus porcentajes
    para una empresa y vigencia fiscal específica.
    """

    empresa_id: int
    vigencia_id: int
    vigencia_anio: Optional[int] = None
    distribucion: List[DistribucionItemDTO] = field(default_factory=list)

    # Campos calculados
    total_porcentaje: float = 0.0
    total_centros: int = 0
    centros_activos: int = 0
    es_completa: bool = False
    es_valida: bool = False
    porcentaje_faltante: float = 0.0
    porcentaje_excedente: float = 0.0

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'empresa_id': self.empresa_id,
            'vigencia_id': self.vigencia_id,
            'vigencia_anio': self.vigencia_anio,
            'distribucion': [d.a_dict() for d in self.distribucion],
            'total_porcentaje': self.total_porcentaje,
            'total_centros': self.total_centros,
            'centros_activos': self.centros_activos,
            'es_completa': self.es_completa,
            'es_valida': self.es_valida,
            'porcentaje_faltante': self.porcentaje_faltante,
            'porcentaje_excedente': self.porcentaje_excedente,
        }


@dataclass
class GuardarDistribucionDTO:
    """
    DTO para guardar una distribución completa

    Contiene la empresa, vigencia y lista de centros con porcentajes.
    """

    empresa_id: int
    vigencia_id: int
    centros: List[Dict]

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'empresa_id': self.empresa_id,
            'vigencia_id': self.vigencia_id,
            'centros': self.centros,
        }


@dataclass
class CopiarDistribucionDTO:
    """
    DTO para copiar distribución entre vigencias

    Especifica la empresa y las vigencias origen y destino.
    """

    empresa_id: int
    vigencia_origen_id: int
    vigencia_destino_id: int
    usuario: Optional[str] = None
    motivo: Optional[str] = None

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'empresa_id': self.empresa_id,
            'vigencia_origen_id': self.vigencia_origen_id,
            'vigencia_destino_id': self.vigencia_destino_id,
            'usuario': self.usuario,
            'motivo': self.motivo,
        }


@dataclass
class ValidacionResultDTO:
    """
    DTO para resultado de validación de distribución

    Contiene el resultado de validar si los porcentajes suman 100%.
    """

    es_valida: bool
    errores: List[str] = field(default_factory=list)
    total_porcentaje: float = 0.0
    porcentaje_faltante: float = 0.0
    porcentaje_excedente: float = 0.0

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'es_valida': self.es_valida,
            'errores': self.errores,
            'total_porcentaje': self.total_porcentaje,
            'porcentaje_faltante': self.porcentaje_faltante,
            'porcentaje_excedente': self.porcentaje_excedente,
        }


@dataclass
class DistribucionCompletaDTO:
    """
    DTO para representar una distribución con toda la información relacionada

    Incluye datos de empresa, vigencia y centro de costos.
    """

    empresa_id: int
    vigencia_id: int
    centro_costo_id: int
    id: Optional[int] = None
    empresa_nombre: Optional[str] = None
    vigencia_anio: Optional[int] = None
    centro_codigo: Optional[str] = None
    centro_nombre: Optional[str] = None
    porcentaje: float = 0.0
    activo: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'id': self.id,
            'empresa_id': self.empresa_id,
            'empresa_nombre': self.empresa_nombre,
            'vigencia_id': self.vigencia_id,
            'vigencia_anio': self.vigencia_anio,
            'centro_costo_id': self.centro_costo_id,
            'centro_codigo': self.centro_codigo,
            'centro_nombre': self.centro_nombre,
            'porcentaje': self.porcentaje,
            'activo': self.activo,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class HistoricoDistribucionDTO:
    """
    DTO para representar un registro histórico de distribución
    """

    id: int
    empresa_id: int
    vigencia_origen_id: int
    vigencia_destino_id: int
    vigencia_origen_anio: Optional[int] = None
    vigencia_destino_anio: Optional[int] = None
    numero_registros: int = 0
    suma_porcentajes: float = 0.0
    motivo: Optional[str] = None
    usuario: Optional[str] = None
    fecha_creacion: Optional[datetime] = None

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'id': self.id,
            'empresa_id': self.empresa_id,
            'vigencia_origen_id': self.vigencia_origen_id,
            'vigencia_destino_id': self.vigencia_destino_id,
            'vigencia_origen_anio': self.vigencia_origen_anio,
            'vigencia_destino_anio': self.vigencia_destino_anio,
            'numero_registros': self.numero_registros,
            'suma_porcentajes': self.suma_porcentajes,
            'motivo': self.motivo,
            'usuario': self.usuario,
            'fecha_creacion': self.fecha_creacion.isoformat() if self.fecha_creacion else None,
        }


@dataclass
class DistribucionResponseDTO:
    """
    DTO para respuesta de operaciones de distribución

    Contiene el resultado de la operación y la distribución actualizada.
    """

    success: bool
    message: Optional[str] = None
    errors: List[str] = field(default_factory=list)
    data: Optional[DistribucionPorVigenciaDTO] = None

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        resultado = {
            'success': self.success,
            'message': self.message,
            'errors': self.errors,
        }

        if self.data:
            resultado['data'] = self.data.a_dict()

        return resultado
