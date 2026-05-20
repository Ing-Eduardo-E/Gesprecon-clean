"""
DTO: CentroCostoDTO

Data Transfer Object para CentroCosto.
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict
from datetime import datetime


@dataclass
class CentroCostoDTO:
    """
    DTO para transferencia de datos de CentroCosto

    Se usa para serializar/deserializar centros de costos en la API.
    """

    # Identificación
    id: Optional[int]

    # Identificador único
    codigo: str

    # Tipo de entidad que usa este centro
    tipo_entidad: str

    # Información básica
    nombre: str
    descripcion: Optional[str] = None

    # Control de ordenamiento
    orden: int = 0

    # Control de estado
    activo: bool = True

    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # Campos calculados para respuesta
    nombre_tipo_entidad: Optional[str] = None
    nombre_completo: Optional[str] = None
    requiere_distribucion: Optional[bool] = None
    es_eice: Optional[bool] = None
    es_sgp: Optional[bool] = None
    es_sgr: Optional[bool] = None
    es_autonomo: Optional[bool] = None
    es_servicio_publico: Optional[bool] = None
    grupo: Optional[str] = None

    @classmethod
    def desde_dict(cls, datos: dict) -> 'CentroCostoDTO':
        """Crea un DTO desde un diccionario"""
        return cls(
            id=datos.get('id'),
            codigo=datos.get('codigo'),
            tipo_entidad=datos.get('tipo_entidad'),
            nombre=datos.get('nombre'),
            descripcion=datos.get('descripcion'),
            orden=datos.get('orden', 0),
            activo=datos.get('activo', True),
            created_at=datos.get('created_at'),
            updated_at=datos.get('updated_at'),
        )

    def a_dict(self, incluir_calculados: bool = True) -> dict:
        """Convierte el DTO a diccionario"""
        resultado = {
            'id': self.id,
            'codigo': self.codigo,
            'tipo_entidad': self.tipo_entidad,
            'nombre': self.nombre,
            'descripcion': self.descripcion,
            'orden': self.orden,
            'activo': self.activo,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

        if incluir_calculados:
            if self.nombre_tipo_entidad:
                resultado['nombre_tipo_entidad'] = self.nombre_tipo_entidad
            if self.nombre_completo:
                resultado['nombre_completo'] = self.nombre_completo
            if self.requiere_distribucion is not None:
                resultado['requiere_distribucion'] = self.requiere_distribucion
            if self.es_eice is not None:
                resultado['es_eice'] = self.es_eice
            if self.es_sgp is not None:
                resultado['es_sgp'] = self.es_sgp
            if self.es_sgr is not None:
                resultado['es_sgr'] = self.es_sgr
            if self.es_autonomo is not None:
                resultado['es_autonomo'] = self.es_autonomo
            if self.es_servicio_publico is not None:
                resultado['es_servicio_publico'] = self.es_servicio_publico
            if self.grupo:
                resultado['grupo'] = self.grupo

        return resultado


@dataclass
class ObtenerCentrosDTO:
    """DTO para solicitud de obtención de centros de costos"""

    tipo_entidad: Optional[str] = None
    solo_activos: bool = True
    incluir_servicios_publicos: bool = False
    incluir_autonomos: bool = True


@dataclass
class ObtenerCentrosResponse:
    """DTO para respuesta de obtención de centros de costos"""

    data: List[CentroCostoDTO]
    message: Optional[str] = None
    total: int = 0
    activos: int = 0

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'success': True,
            'data': [d.a_dict() for d in self.data],
            'message': self.message,
            'total': self.total or len(self.data),
            'activos': self.activos or sum(1 for d in self.data if d.activo),
        }


@dataclass
class CentroCostoCrearDTO:
    """DTO para crear un nuevo CentroCosto"""

    codigo: str
    tipo_entidad: str
    nombre: str
    descripcion: Optional[str] = None
    orden: int = 0
    activo: bool = True


@dataclass
class CentroCostoActualizarDTO:
    """DTO para actualizar un CentroCosto"""

    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    orden: Optional[int] = None
    activo: Optional[bool] = None


@dataclass
class CentroCostoConDistribucionDTO:
    """DTO para CentroCosto con su distribución porcentual"""

    centro: CentroCostoDTO
    porcentaje: float = 0.0
    monto_asignado: float = 0.0
    tiene_distribucion: bool = False

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'centro': self.centro.a_dict(),
            'porcentaje': self.porcentaje,
            'monto_asignado': self.monto_asignado,
            'tiene_distribucion': self.tiene_distribucion,
        }


@dataclass
class ListaCentrosDTO:
    """DTO para respuesta con lista de centros agrupados"""

    tipo_entidad: Optional[str]
    centros: List[CentroCostoDTO]
    total: int = 0
    activos: int = 0
    servicios_publicos: int = 0
    agrupados: Dict[str, List[CentroCostoDTO]] = field(default_factory=dict)

    def a_dict(self) -> dict:
        """Convierte el DTO a diccionario"""
        return {
            'tipo_entidad': self.tipo_entidad,
            'total': self.total or len(self.centros),
            'activos': self.activos or sum(1 for c in self.centros if c.activo),
            'servicios_publicos': self.servicios_publicos,
            'centros': [c.a_dict() for c in self.centros],
            'agrupados': {
                grupo: [c.a_dict() for c in lista]
                for grupo, lista in self.agrupados.items()
            },
        }
