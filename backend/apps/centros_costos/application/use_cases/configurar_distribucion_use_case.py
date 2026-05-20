"""
Use Case: ConfigurarDistribucionUseCase

Configura la distribución porcentual de presupuesto por centros de costos.
"""
from typing import List, Dict, Optional, Tuple
from decimal import Decimal

from ...domain.entities.distribucion_entity import DistribucionEntity
from ...infrastructure.repositories.distribucion_repository import DistribucionRepository
from ...infrastructure.repositories.centro_costo_repository import CentroCostoRepository
from ...application.dtos.distribucion_dto import (
    DistribucionPorVigenciaDTO,
    DistribucionItemDTO,
    DistribucionResponseDTO,
    ValidacionResultDTO
)
from ...infrastructure.mappers.distribucion_mapper import DistribucionMapper


class ConfigurarDistribucionUseCase:
    """
    Caso de uso para configurar distribuciones de presupuesto

    Permite crear, actualizar y eliminar distribuciones porcentuales
    por centro de costos para una empresa y vigencia fiscal.
    """

    def __init__(self):
        self.repository = DistribucionRepository()
        self.centro_repo = CentroCostoRepository()
        self.mapper = DistribucionMapper()

    def execute(
        self,
        empresa_id: int,
        vigencia_id: int,
        centros: List[Dict],
        usuario: Optional[str] = None
    ) -> Tuple[bool, str, Optional[DistribucionPorVigenciaDTO]]:
        """
        Ejecuta el caso de uso para configurar distribución

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal
            centros: Lista de centros con porcentajes
                      [{'centro_costo_id': 1, 'porcentaje': 50}, ...]
            usuario: Usuario que realiza la acción

        Returns:
            Tupla (exito, mensaje, resultado)

        Raises:
            ValueError: Si hay errores de validación
        """
        # Validar que la suma sea 100%
        es_valida, errores = self.validar_porcentajes(empresa_id, vigencia_id, centros)
        if not es_valida:
            return False, errores[0] if errores else "Error de validación", None

        # Guardar distribución
        try:
            distribucion = self.repository.guardar_distribucion(
                empresa_id=empresa_id,
                vigencia_id=vigencia_id,
                centros=centros
            )

            # Convertir a DTO
            dto = self._distribucion_a_dto(distribucion)

            return True, "Distribución configurada correctamente", dto

        except Exception as e:
            return False, f"Error al guardar distribución: {str(e)}", None

    def crear_individual(
        self,
        empresa_id: int,
        vigencia_id: int,
        centro_costo_id: int,
        porcentaje: Decimal,
        activo: bool = True
    ) -> DistribucionEntity:
        """
        Crea una distribución individual

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal
            centro_costo_id: ID del centro de costos
            porcentaje: Porcentaje de distribución
            activo: Estado activo

        Returns:
            Entidad Distribucion creada

        Raises:
            ValidationError: Si la suma supera 100%
        """
        entidad = DistribucionEntity(
            id=None,
            empresa_id=empresa_id,
            vigencia_id=vigencia_id,
            centro_costo_id=centro_costo_id,
            porcentaje=porcentaje,
            activo=activo
        )

        return self.repository.crear(entidad)

    def actualizar_individual(
        self,
        id: int,
        porcentaje: Optional[Decimal] = None,
        activo: Optional[bool] = None
    ) -> DistribucionEntity:
        """
        Actualiza una distribución existente

        Args:
            id: ID de la distribución
            porcentaje: Nuevo porcentaje (opcional)
            activo: Nuevo estado activo (opcional)

        Returns:
            Entidad Distribucion actualizada

        Raises:
            ValueError: Si la distribución no existe
        """
        entidad = self.repository.obtener_por_id(id)
        if not entidad:
            raise ValueError(f"Distribución con ID {id} no encontrada")

        if porcentaje is not None:
            entidad.actualizar_porcentaje(porcentaje)

        if activo is not None:
            entidad.activo = activo

        return self.repository.actualizar(entidad)

    def eliminar_individual(self, id: int) -> bool:
        """
        Elimina una distribución individual

        Args:
            id: ID de la distribución a eliminar

        Returns:
            True si se eliminó, False en caso contrario
        """
        return self.repository.eliminar(id)

    def eliminar_todas(
        self,
        empresa_id: int,
        vigencia_id: int
    ) -> int:
        """
        Elimina todas las distribuciones de una empresa y vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            Cantidad de distribuciones eliminadas
        """
        return self.repository.eliminar_por_empresa_vigencia(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id
        )

    def validar_porcentajes(
        self,
        empresa_id: int,
        vigencia_id: int,
        centros: List[Dict],
        exclude_id: Optional[int] = None
    ) -> Tuple[bool, List[str]]:
        """
        Valida que los porcentajes sumen 100%

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal
            centros: Lista de centros con porcentajes
            exclude_id: ID a excluir (para actualizaciones)

        Returns:
            Tupla (es_valida, lista_errores)
        """
        errores = []

        # Sumar porcentajes
        suma = Decimal(str(sum(c.get('porcentaje', 0) for c in centros)))

        # Validar rango de cada porcentaje
        for centro in centros:
            porcentaje = Decimal(str(centro.get('porcentaje', 0)))
            if porcentaje < Decimal('0') or porcentaje > Decimal('100'):
                errores.append(
                    f"Porcentaje inválido para centro {centro.get('centro_costo_id')}: {porcentaje}"
                )

        # Validar suma total
        if abs(suma - Decimal('100.00')) > Decimal('0.01'):
            errores.append(
                f"La suma de porcentajes debe ser 100.00%. Actual: {suma:.2f}%"
            )

        # Validar con distribuciones existentes
        if exclude_id:
            es_valida, errores_repo = self.repository.validar_suma_100(
                empresa_id, vigencia_id, exclude_id
            )
            if not es_valida:
                errores.extend(errores_repo)

        return len(errores) == 0, errores

    def obtener_distribucion(
        self,
        empresa_id: int,
        vigencia_id: int
    ) -> Optional[DistribucionPorVigenciaDTO]:
        """
        Obtiene la distribución de una empresa y vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            DistribucionPorVigenciaDTO o None
        """
        try:
            distribucion = self.repository.obtener_distribucion_resumen(
                empresa_id=empresa_id,
                vigencia_id=vigencia_id
            )
            return self._distribucion_a_dto(distribucion)
        except Exception:
            return None

    def validar_configuracion(
        self,
        empresa_id: int,
        vigencia_id: int
    ) -> ValidacionResultDTO:
        """
        Valida la configuración de distribución

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            ValidacionResultDTO con resultado de validación
        """
        distribucion = self.repository.obtener_distribucion_resumen(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id
        )

        if distribucion.esta_vacia:
            return ValidacionResultDTO(
                es_valida=False,
                errores=["No hay distribuciones configuradas"],
                total_porcentaje=0.0
            )

        errores = distribucion.obtener_errores()

        return ValidacionResultDTO(
            es_valida=len(errores) == 0,
            errores=errores,
            total_porcentaje=float(distribucion.total_porcentaje),
            porcentaje_faltante=float(distribucion.porcentaje_faltante),
            porcentaje_excedente=float(distribucion.porcentaje_excedente),
        )

    def _distribucion_a_dto(
        self,
        distribucion
    ) -> DistribucionPorVigenciaDTO:
        """Convierte DistribucionPorVigencia a DTO"""
        items = []
        for d in distribucion.distribuciones:
            item = DistribucionItemDTO(
                centro_costo_id=d.centro_costo_id,
                codigo=d.centro_codigo,
                nombre=d.centro_nombre,
                porcentaje=float(d.porcentaje),
                activo=d.activo
            )
            items.append(item)

        return DistribucionPorVigenciaDTO(
            empresa_id=distribucion.empresa_id,
            vigencia_id=distribucion.vigencia_id,
            vigencia_anio=distribucion.vigencia_anio,
            distribucion=items,
            total_porcentaje=float(distribucion.total_porcentaje),
            total_centros=distribucion.total_centros,
            centros_activos=distribucion.centros_activos,
            es_completa=distribucion.es_completa,
            es_valida=distribucion.es_valida,
            porcentaje_faltante=float(distribucion.porcentaje_faltante),
            porcentaje_excedente=float(distribucion.porcentaje_excedente),
        )

    def crear_respuesta(
        self,
        success: bool,
        message: Optional[str] = None,
        data: Optional[DistribucionPorVigenciaDTO] = None,
        errors: Optional[List[str]] = None
    ) -> DistribucionResponseDTO:
        """
        Crea una respuesta DTO estandarizada

        Args:
            success: Indica si la operación fue exitosa
            message: Mensaje de respuesta
            data: Datos de distribución
            errors: Lista de errores

        Returns:
            DistribucionResponseDTO
        """
        return DistribucionResponseDTO(
            success=success,
            message=message,
            errors=errors or [],
            data=data
        )
