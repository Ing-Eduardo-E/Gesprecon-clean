"""
Use Case: ObtenerServiciosActivosUseCase

Obtiene los servicios públicos activos de una EICE.

NOTA: Este use case trabaja con los centros de costos que representan
servicios públicos en EICE (Salud, Educación, Aseo, etc.).
"""
from typing import List, Optional

from ...domain.value_objects.tipo_entidad import TipoEntidad
from ...infrastructure.repositories.centro_costo_repository import CentroCostoRepository
from ...domain.entities.centro_costo_entity import ListaCentrosCostos


class ServicioEICEDTO:
    """DTO para representar un servicio público de EICE"""
    def __init__(
        self,
        id: int,
        codigo: str,
        nombre: str,
        activo: bool = True
    ):
        self.id = id
        self.codigo = codigo
        self.nombre = nombre
        self.activo = activo

    def a_dict(self) -> dict:
        """Convierte a diccionario"""
        return {
            'id': self.id,
            'codigo': self.codigo,
            'nombre': self.nombre,
            'activo': self.activo,
        }


class ObtenerServiciosActivosUseCase:
    """
    Caso de uso para obtener servicios públicos activos

    Retorna los centros de costos de tipo EICE que representan
    servicios públicos (Salud, Educación, Aseo, Obras, etc.).
    """

    # Mapeo de códigos a nombres de servicios
    NOMBRES_SERVICIOS = {
        'C_SAL': 'Salud',
        'C_EDU': 'Educación',
        'C_ASE': 'Aseo',
        'C_OBR': 'Obras Públicas',
        'C_CUL': 'Cultura',
        'C_DEP': 'Deporte',
        'C_ALC': 'Alcaldía',
        'C_ADM': 'Administración',
        'C_ACU': 'Autónomo',
    }

    def __init__(self):
        self.repository = CentroCostoRepository()

    def execute(
        self,
        tipo_entidad: Optional[str] = None,
        incluir_inactivos: bool = False
    ) -> List[ServicioEICEDTO]:
        """
        Ejecuta el caso de uso

        Args:
            tipo_entidad: Tipo de entidad (default EICE)
            incluir_inactivos: Si es True, incluye servicios inactivos

        Returns:
            Lista de servicios DTO
        """
        if tipo_entidad is None:
            tipo_entidad = TipoEntidad.EICE

        centros = self.repository.obtener_servicios_publicos(
            tipo_entidad=tipo_entidad,
            solo_activos=not incluir_inactivos
        )

        return self._centros_a_servicios(centros)

    def execute_por_codigo(
        self,
        codigo: str,
        tipo_entidad: Optional[str] = None
    ) -> Optional[ServicioEICEDTO]:
        """
        Obtiene un servicio por su código

        Args:
            codigo: Código del servicio (ej: C_SAL)
            tipo_entidad: Tipo de entidad (default EICE)

        Returns:
            ServicioEICEDTO o None si no existe
        """
        if tipo_entidad is None:
            tipo_entidad = TipoEntidad.EICE

        centros = self.repository.obtener_servicios_publicos(
            tipo_entidad=tipo_entidad,
            solo_activos=False
        )

        for centro in centros.centros:
            if centro.codigo == codigo:
                return ServicioEICEDTO(
                    id=centro.id,
                    codigo=centro.codigo,
                    nombre=self._obtener_nombre_servicio(centro.codigo),
                    activo=centro.activo
                )
        return None

    def execute_as_dict(
        self,
        tipo_entidad: Optional[str] = None,
        incluir_inactivos: bool = False
    ) -> dict:
        """
        Ejecuta el caso de uso y retorna como diccionario

        Args:
            tipo_entidad: Tipo de entidad (default EICE)
            incluir_inactivos: Si es True, incluye servicios inactivos

        Returns:
            Diccionario {codigo: nombre}
        """
        servicios = self.execute(tipo_entidad, incluir_inactivos)
        return {s.codigo: s.nombre for s in servicios}

    def _centros_a_servicios(
        self,
        centros: ListaCentrosCostos
    ) -> List[ServicioEICEDTO]:
        """Convierte centros a servicios DTO"""
        servicios = []
        for centro in centros.centros:
            servicio = ServicioEICEDTO(
                id=centro.id,
                codigo=centro.codigo,
                nombre=self._obtener_nombre_servicio(centro.codigo),
                activo=centro.activo
            )
            servicios.append(servicio)
        return servicios

    def _obtener_nombre_servicio(self, codigo: str) -> str:
        """Obtiene el nombre del servicio desde el código"""
        return self.NOMBRES_SERVICIOS.get(codigo, codigo)

    def obtener_ids_activos(
        self,
        tipo_entidad: Optional[str] = None
    ) -> List[int]:
        """
        Obtiene solo los IDs de servicios activos

        Args:
            tipo_entidad: Tipo de entidad (default EICE)

        Returns:
            Lista de IDs de servicios activos
        """
        if tipo_entidad is None:
            tipo_entidad = TipoEntidad.EICE

        return self.repository.obtener_ids_por_tipo_entidad(tipo_entidad)
