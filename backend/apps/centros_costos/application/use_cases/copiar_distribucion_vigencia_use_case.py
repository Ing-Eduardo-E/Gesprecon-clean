"""
Use Case: CopiarDistribucionVigenciaUseCase

Copia las distribuciones de una vigencia fiscal a otra.
"""
from typing import Tuple, Optional, List

from decimal import Decimal
from apps.comun.utils.money import m2

from ...domain.entities.distribucion_entity import DistribucionPorVigencia
from ...infrastructure.repositories.distribucion_repository import DistribucionRepository
from ...infrastructure.repositories.centro_costo_repository import CentroCostoRepository
from ...application.dtos.distribucion_dto import (
    DistribucionPorVigenciaDTO,
    DistribucionItemDTO,
    HistoricoDistribucionDTO
)
from ...infrastructure.mappers.distribucion_mapper import DistribucionMapper


class CopiarDistribucionVigenciaUseCase:
    """
    Caso de uso para copiar distribuciones entre vigencias

    Permite replicar la configuración de distribución de una vigencia
    fiscal a otra, útil para configurar el presupuesto anual.

    Se crea un registro en el histórico para auditoría.
    """

    def __init__(self):
        self.repository = DistribucionRepository()
        self.centro_repo = CentroCostoRepository()
        self.mapper = DistribucionMapper()

    def execute(
        self,
        empresa_id: int,
        vigencia_origen_id: int,
        vigencia_destino_id: int,
        usuario: Optional[str] = None,
        motivo: Optional[str] = None
    ) -> Tuple[bool, str, Optional[DistribucionPorVigenciaDTO]]:
        """
        Ejecuta el caso de uso completo

        Args:
            empresa_id: ID de la empresa
            vigencia_origen_id: ID de la vigencia fiscal origen
            vigencia_destino_id: ID de la vigencia fiscal destino
            usuario: Usuario que realiza la acción
            motivo: Motivo de la copia

        Returns:
            Tupla (exito, mensaje, resultado)
        """
        # Verificar que haya distribuciones en origen
        distribucion_origen = self.repository.obtener_distribucion_resumen(
            empresa_id=empresa_id,
            vigencia_id=vigencia_origen_id
        )

        if distribucion_origen.esta_vacia:
            return False, "No hay distribuciones en la vigencia origen", None

        # Verificar si ya existen distribuciones en destino
        distribucion_destino = self.repository.obtener_distribucion_resumen(
            empresa_id=empresa_id,
            vigencia_id=vigencia_destino_id
        )

        if not distribucion_destino.esta_vacia:
            return (
                False,
                f"Ya existen {distribucion_destino.total_centros} distribuciones "
                f"en la vigencia destino. Elimínelas antes de copiar.",
                None
            )

        # Copiar distribuciones
        cantidad, mensaje = self.repository.copiar_a_vigencia(
            empresa_id=empresa_id,
            vigencia_origen_id=vigencia_origen_id,
            vigencia_destino_id=vigencia_destino_id,
            usuario=usuario,
            motivo=motivo
        )

        if cantidad == 0:
            return False, mensaje, None

        # Obtener resultado
        distribucion_resultado = self.repository.obtener_distribucion_resumen(
            empresa_id=empresa_id,
            vigencia_id=vigencia_destino_id
        )

        dto = self._distribucion_a_dto(distribucion_resultado)

        return True, mensaje, dto

    def execute_con_filtros(
        self,
        empresa_id: int,
        vigencia_origen_id: int,
        vigencia_destino_id: int,
        centros_ids: Optional[List[int]] = None,
        usuario: Optional[str] = None,
        motivo: Optional[str] = None
    ) -> Tuple[bool, str, Optional[DistribucionPorVigenciaDTO]]:
        """
        Ejecuta el caso de uso copiando solo centros específicos

        Args:
            empresa_id: ID de la empresa
            vigencia_origen_id: ID de la vigencia fiscal origen
            vigencia_destino_id: ID de la vigencia fiscal destino
            centros_ids: Lista de IDs de centros a copiar (opcional)
            usuario: Usuario que realiza la acción
            motivo: Motivo de la copia

        Returns:
            Tupla (exito, mensaje, resultado)
        """
        # Obtener distribuciones de origen
        distribucion_origen = self.repository.obtener_distribucion_resumen(
            empresa_id=empresa_id,
            vigencia_id=vigencia_origen_id
        )

        if distribucion_origen.esta_vacia:
            return False, "No hay distribuciones en la vigencia origen", None

        # Filtrar por centros si se especificaron
        distribuciones_a_copiar = distribucion_origen.distribuciones
        if centros_ids:
            centros_ids_set = set(centros_ids)
            distribuciones_a_copiar = [
                d for d in distribucion_origen.distribuciones
                if d.centro_costo_id in centros_ids_set
            ]

        if not distribuciones_a_copiar:
            return False, "No hay distribuciones para los centros especificados", None

        # Verificar si ya existen distribuciones en destino
        distribucion_destino = self.repository.obtener_distribucion_resumen(
            empresa_id=empresa_id,
            vigencia_id=vigencia_destino_id
        )

        if not distribucion_destino.esta_vacia:
            return (
                False,
                f"Ya existen {distribucion_destino.total_centros} distribuciones "
                f"en la vigencia destino.",
                None
            )

        # Preparar datos para guardar
        centros_data = []
        for dist in distribuciones_a_copiar:
            centros_data.append({
                'centro_costo_id': dist.centro_costo_id,
                'porcentaje': m2(dist.porcentaje),
                'activo': dist.activo
            })

        # Guardar distribución
        try:
            distribucion_resultado = self.repository.guardar_distribucion(
                empresa_id=empresa_id,
                vigencia_id=vigencia_destino_id,
                centros=centros_data
            )

            # Crear histórico manualmente (ya que guard_distribucion no lo hace)
            self._crear_historico(
                empresa_id=empresa_id,
                vigencia_origen_id=vigencia_origen_id,
                vigencia_destino_id=vigencia_destino_id,
                distribuciones=distribuciones_a_copiar,
                usuario=usuario,
                motivo=motivo
            )

            dto = self._distribucion_a_dto(distribucion_resultado)

            return True, f"Se copiaron {len(distribuciones_a_copiar)} distribuciones", dto

        except Exception as e:
            return False, f"Error al copiar distribuciones: {str(e)}", None

    def obtener_historico(
        self,
        empresa_id: int,
        vigencia_destino_id: Optional[int] = None
    ) -> List[HistoricoDistribucionDTO]:
        """
        Obtiene el histórico de copias de distribución

        Args:
            empresa_id: ID de la empresa
            vigencia_destino_id: ID de la vigencia destino (opcional)

        Returns:
            Lista de registros históricos
        """
        historicos = self.repository.obtener_historico(
            empresa_id=empresa_id,
            vigencia_destino_id=vigencia_destino_id
        )

        return [
            HistoricoDistribucionDTO(
                id=h.id,
                empresa_id=h.empresa_id,
                vigencia_origen_id=h.vigencia_origen_id,
                vigencia_destino_id=h.vigencia_destino_id,
                vigencia_origen_anio=h.vigencia_origen.anio if h.vigencia_origen else None,
                vigencia_destino_anio=h.vigencia_destino.anio if h.vigencia_destino else None,
                numero_registros=h.numero_registros,
                suma_porcentajes=float(h.suma_porcentajes) if h.suma_porcentajes else 0.0,
                motivo=h.motivo,
                usuario=h.usuario,
                fecha_creacion=h.fecha_creacion
            )
            for h in historicos
        ]

    def _crear_historico(
        self,
        empresa_id: int,
        vigencia_origen_id: int,
        vigencia_destino_id: int,
        distribuciones: List,
        usuario: Optional[str],
        motivo: Optional[str]
    ):
        """Crea un registro histórico"""
        from ..models.historico_distribucion import HistoricoDistribucionModel
        from apps.comun.models import Empresa, VigenciaFiscal

        try:
            empresa = Empresa.objects.get(id=empresa_id)
            vigencia_origen = VigenciaFiscal.objects.get(id=vigencia_origen_id)
            vigencia_destino = VigenciaFiscal.objects.get(id=vigencia_destino_id)

            HistoricoDistribucionModel.crear_desde_distribucion(
                empresa=empresa,
                vigencia_origen=vigencia_origen,
                vigencia_destino=vigencia_destino,
                distribuciones=distribuciones,
                usuario=usuario,
                motivo=motivo
            )
        except (Empresa.DoesNotExist, VigenciaFiscal.DoesNotExist):
            pass  # No se puede crear el histórico

    def _distribucion_a_dto(
        self,
        distribucion: DistribucionPorVigencia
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
