"""
Repositorio: CentroCostoRepository

Implementa el acceso a datos para CentroCostoEntity.
"""
from typing import List, Optional

from ..models.centro_costo_model import CentroCostoModel
from ...domain.entities.centro_costo_entity import (
    CentroCostoEntity,
    ListaCentrosCostos
)
from ...domain.value_objects.tipo_entidad import TipoEntidad
from ...infrastructure.mappers.centro_costo_mapper import CentroCostoMapper


class CentroCostoRepository:
    """
    Repositorio para operaciones de datos de CentroCosto

    Implementa el patrón Repository para abstraer el acceso a datos.

    NOTA: CentroCostoModel es GLOBAL, no multi-tenant.
    """

    @staticmethod
    def obtener_por_id(id: int) -> Optional[CentroCostoEntity]:
        """Obtiene un centro de costos por ID"""
        try:
            modelo = CentroCostoModel.objects.get(id=id)
            return CentroCostoMapper.modelo_a_entidad(modelo)
        except CentroCostoModel.DoesNotExist:
            return None

    @staticmethod
    def obtener_por_codigo(codigo: str, tipo_entidad: Optional[str] = None) -> Optional[CentroCostoEntity]:
        """
        Obtiene un centro de costos por código

        Args:
            codigo: Código del centro de costos
            tipo_entidad: Tipo de entidad (opcional, para desambiguar)
        """
        queryset = CentroCostoModel.objects.filter(codigo=codigo, activo=True)

        if tipo_entidad:
            queryset = queryset.filter(tipo_entidad=tipo_entidad)

        modelo = queryset.first()
        if modelo:
            return CentroCostoMapper.modelo_a_entidad(modelo)
        return None

    @staticmethod
    def obtener_todos(tipo_entidad: Optional[str] = None, solo_activos: bool = True) -> ListaCentrosCostos:
        """
        Lista todos los centros de costos

        Args:
            tipo_entidad: Filtrar por tipo de entidad (opcional)
            solo_activos: Si True, solo retorna centros activos
        """
        queryset = CentroCostoModel.objects.all()

        if tipo_entidad:
            queryset = queryset.filter(tipo_entidad=tipo_entidad)

        if solo_activos:
            queryset = queryset.filter(activo=True)

        queryset = queryset.order_by('tipo_entidad', 'orden', 'codigo')

        entidades = [
            CentroCostoMapper.modelo_a_entidad(m)
            for m in queryset
        ]

        return ListaCentrosCostos(centros=entidades, tipo_entidad=tipo_entidad)

    @staticmethod
    def obtener_por_tipo_entidad(tipo_entidad: str, solo_activos: bool = True) -> ListaCentrosCostos:
        """
        Obtiene los centros de costos de un tipo de entidad específico

        Args:
            tipo_entidad: Tipo de entidad según TipoEntidad
            solo_activos: Si True, solo retorna centros activos
        """
        return CentroCostoRepository.obtener_todos(tipo_entidad=tipo_entidad, solo_activos=solo_activos)

    @staticmethod
    def obtener_servicios_publicos(tipo_entidad: str = TipoEntidad.EICE, solo_activos: bool = True) -> ListaCentrosCostos:
        """
        Obtiene solo los centros que corresponden a servicios públicos

        Aplicable principalmente para EICE.

        Args:
            tipo_entidad: Tipo de entidad (default EICE)
            solo_activos: Si True, solo retorna centros activos
        """
        centros = CentroCostoRepository.obtener_por_tipo_entidad(tipo_entidad, solo_activos)
        return ListaCentrosCostos(
            centros=centros.servicios_publicos,
            tipo_entidad=tipo_entidad
        )

    @staticmethod
    def crear(entidad: CentroCostoEntity) -> CentroCostoEntity:
        """Crea un nuevo centro de costos"""
        modelo = CentroCostoMapper.entidad_a_modelo(entidad)
        modelo.save()
        return CentroCostoMapper.modelo_a_entidad(modelo)

    @staticmethod
    def actualizar(entidad: CentroCostoEntity) -> CentroCostoEntity:
        """Actualiza un centro de costos existente"""
        modelo = CentroCostoModel.objects.get(id=entidad.id)

        modelo.nombre = entidad.nombre
        modelo.descripcion = entidad.descripcion
        modelo.orden = entidad.orden
        modelo.activo = entidad.activo

        modelo.save()
        return CentroCostoMapper.modelo_a_entidad(modelo)

    @staticmethod
    def eliminar(id: int) -> bool:
        """Elimina un centro de costos por ID"""
        try:
            modelo = CentroCostoModel.objects.get(id=id)
            modelo.delete()
            return True
        except CentroCostoModel.DoesNotExist:
            return False

    @staticmethod
    def existe_codigo(codigo: str, tipo_entidad: Optional[str] = None, exclude_id: Optional[int] = None) -> bool:
        """
        Verifica si existe un centro de costos con el código

        Args:
            codigo: Código a verificar
            tipo_entidad: Tipo de entidad (opcional)
            exclude_id: ID a excluir (para actualizaciones)
        """
        queryset = CentroCostoModel.objects.filter(codigo=codigo)

        if tipo_entidad:
            queryset = queryset.filter(tipo_entidad=tipo_entidad)

        if exclude_id:
            queryset = queryset.exclude(id=exclude_id)

        return queryset.exists()

    @staticmethod
    def contar_por_tipo_entidad(tipo_entidad: str) -> int:
        """Cuenta centros de costos por tipo de entidad"""
        return CentroCostoModel.objects.filter(tipo_entidad=tipo_entidad).count()

    @staticmethod
    def obtener_por_grupo(grupo: str, solo_activos: bool = True) -> ListaCentrosCostos:
        """
        Obtiene centros de costos por grupo (ESTANDAR, EICE, SGP, SGR)

        Args:
            grupo: Grupo de códigos ('ESTANDAR', 'EICE', 'SGP', 'SGR')
            solo_activos: Si True, solo retorna centros activos
        """
        from ...domain.value_objects.codigo_centro_costo import CodigoCentroCosto

        codigos_grupo = CodigoCentroCosto.obtener_por_grupo(grupo)

        queryset = CentroCostoModel.objects.filter(codigo__in=codigos_grupo)

        if solo_activos:
            queryset = queryset.filter(activo=True)

        queryset = queryset.order_by('orden', 'codigo')

        entidades = [
            CentroCostoMapper.modelo_a_entidad(m)
            for m in queryset
        ]

        return ListaCentrosCostos(centros=entidades)

    @staticmethod
    def obtener_ids_por_tipo_entidad(tipo_entidad: str, solo_activos: bool = True) -> List[int]:
        """
        Obtiene solo los IDs de centros de un tipo de entidad

        Útil para consultas optimizadas.

        Args:
            tipo_entidad: Tipo de entidad
            solo_activos: Si True, solo IDs activos
        """
        queryset = CentroCostoModel.objects.filter(tipo_entidad=tipo_entidad)

        if solo_activos:
            queryset = queryset.filter(activo=True)

        return list(queryset.values_list('id', flat=True))
