"""
Use Case: ObtenerCentrosPorTipoUseCase

Obtiene los centros de costos filtrados por tipo de entidad.
"""
from typing import List, Optional

from ...domain.entities.centro_costo_entity import ListaCentrosCostos
from ...infrastructure.repositories.centro_costo_repository import CentroCostoRepository
from ...domain.value_objects.tipo_entidad import TipoEntidad
from ...application.dtos.centro_costo_dto import (
    CentroCostoDTO,
    ObtenerCentrosResponse
)


class ObtenerCentrosPorTipoUseCase:
    """
    Caso de uso para obtener centros de costos por tipo de entidad

    Retorna los centros de costos activos para un tipo específico de entidad.
    """

    def __init__(self):
        self.repository = CentroCostoRepository()

    def execute(
        self,
        tipo_entidad: str,
        solo_activos: bool = True,
        incluir_servicios_publicos: bool = False
    ) -> ObtenerCentrosResponse:
        """
        Ejecuta el caso de uso

        Args:
            tipo_entidad: Tipo de entidad (EICE, ALCALDIA, etc.)
            solo_activos: Si es True, solo retorna centros activos
            incluir_servicios_publicos: Si es True y tipo es EICE, solo retorna servicios públicos

        Returns:
            ObtenerCentrosResponse con lista de centros

        Raises:
            ValueError: Si el tipo de entidad no es válido
        """
        # Validar tipo de entidad
        if tipo_entidad and tipo_entidad not in TipoEntidad.values:
            raise ValueError(
                f"Tipo de entidad inválido: {tipo_entidad}. "
                f"Valores válidos: {list(TipoEntidad.values)}"
            )

        if incluir_servicios_publicos and tipo_entidad == TipoEntidad.EICE:
            centros_lista = self.repository.obtener_servicios_publicos(tipo_entidad, solo_activos)
        else:
            centros_lista = self.repository.obtener_por_tipo_entidad(tipo_entidad, solo_activos)

        # Convertir a DTOs
        dtos = self._lista_a_dtos(centros_lista)

        return ObtenerCentrosResponse(
            data=dtos,
            message=f"Centros de costos para {tipo_entidad} obtenidos correctamente",
            total=len(centros_lista.centros),
            activos=len(centros_lista.activos)
        )

    def execute_todos(
        self,
        tipo_entidad: Optional[str] = None,
        solo_activos: bool = True
    ) -> ListaCentrosCostos:
        """
        Ejecuta el caso de uso retornando la lista completa

        Args:
            tipo_entidad: Tipo de entidad (opcional)
            solo_activos: Si es True, solo retorna centros activos

        Returns:
            ListaCentrosCostos con las entidades
        """
        return self.repository.obtener_todos(tipo_entidad, solo_activos)

    def _lista_a_dtos(self, lista: ListaCentrosCostos) -> List[CentroCostoDTO]:
        """Convierte una ListaCentrosCostos a DTOs"""
        dtos = []
        for centro in lista.centros:
            dto = CentroCostoDTO(
                id=centro.id,
                codigo=centro.codigo,
                tipo_entidad=centro.tipo_entidad,
                nombre=centro.nombre,
                descripcion=centro.descripcion,
                orden=centro.orden,
                activo=centro.activo,
                created_at=centro.created_at,
                updated_at=centro.updated_at,
                # Campos calculados
                nombre_tipo_entidad=centro.tipo_entidad_vo.nombre if centro.tipo_entidad_vo else None,
                nombre_completo=centro.nombre_completo,
                requiere_distribucion=centro.requiere_distribucion,
                es_eice=centro.es_eice,
                es_sgp=centro.es_sgp,
                es_sgr=centro.es_sgr,
                es_autonomo=centro.es_autonomo,
                es_servicio_publico=centro.es_servicio_publico,
                grupo=centro.grupo,
            )
            dtos.append(dto)
        return dtos
