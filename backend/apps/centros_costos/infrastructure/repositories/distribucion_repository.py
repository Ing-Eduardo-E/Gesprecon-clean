"""
Repositorio: DistribucionRepository

Implementa el acceso a datos para DistribucionEntity.
"""
from typing import List, Optional, Dict, Tuple
from decimal import Decimal

from django.db.models import Sum, Q
from django.core.exceptions import ValidationError

from ..models.distribucion_centro_costos_model import DistribucionCentroCostosModel
from ..models.historico_distribucion import HistoricoDistribucionModel
from ...domain.entities.distribucion_entity import (
    DistribucionEntity,
    DistribucionPorVigencia,
    DistribucionCompleta
)
from ...infrastructure.mappers.distribucion_mapper import DistribucionMapper
from apps.comun.models import Empresa, VigenciaFiscal


class DistribucionRepository:
    """
    Repositorio para operaciones de datos de Distribucion

    Implementa el patrón Repository para abstraer el acceso a datos.
    """

    @staticmethod
    def obtener_por_id(id: int) -> Optional[DistribucionEntity]:
        """Obtiene una distribución por ID"""
        try:
            modelo = DistribucionCentroCostosModel.objects.select_related(
                'centro_costo', 'vigencia'
            ).get(id=id)
            return DistribucionMapper.modelo_a_entidad(modelo)
        except DistribucionCentroCostosModel.DoesNotExist:
            return None

    @staticmethod
    def obtener_por_empresa_vigencia_centro(
        empresa_id: int,
        vigencia_id: int,
        centro_costo_id: int
    ) -> Optional[DistribucionEntity]:
        """Obtiene una distribución por su clave compuesta"""
        try:
            modelo = DistribucionCentroCostosModel.objects.select_related(
                'centro_costo', 'vigencia'
            ).get(
                empresa_id=empresa_id,
                vigencia_id=vigencia_id,
                centro_costo_id=centro_costo_id
            )
            return DistribucionMapper.modelo_a_entidad(modelo)
        except DistribucionCentroCostosModel.DoesNotExist:
            return None

    @staticmethod
    def obtener_por_empresa_vigencia(
        empresa_id: int,
        vigencia_id: int,
        solo_activos: bool = True
    ) -> List[DistribucionEntity]:
        """Lista todas las distribuciones de una empresa y vigencia"""
        queryset = DistribucionCentroCostosModel.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id
        ).select_related('centro_costo', 'vigencia')

        if solo_activos:
            queryset = queryset.filter(activo=True)

        queryset = queryset.order_by('centro_costo__orden', 'centro_costo__codigo')

        return [
            DistribucionMapper.modelo_a_entidad(m)
            for m in queryset
        ]

    @staticmethod
    def obtener_distribucion_resumen(
        empresa_id: int,
        vigencia_id: int
    ) -> DistribucionPorVigencia:
        """
        Obtiene la distribución resumida de una empresa y vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            DistribucionPorVigencia con todas las distribuciones agrupadas
        """
        distribuciones = DistribucionRepository.obtener_por_empresa_vigencia(
            empresa_id, vigencia_id
        )

        # Obtener el año de la vigencia
        try:
            vigencia = VigenciaFiscal.objects.get(id=vigencia_id)
            anio = vigencia.anio
        except VigenciaFiscal.DoesNotExist:
            anio = None

        return DistribucionPorVigencia(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id,
            vigencia_anio=anio,
            distribuciones=distribuciones
        )

    @staticmethod
    def obtener_suma_porcentajes(
        empresa_id: int,
        vigencia_id: int
    ) -> Decimal:
        """
        Obtiene la suma de porcentajes para una empresa y vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            Decimal: Suma de porcentajes activos
        """
        result = DistribucionCentroCostosModel.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id,
            activo=True
        ).aggregate(total=Sum('porcentaje'))

        return result['total'] or Decimal('0.00')

    @staticmethod
    def validar_suma_100(
        empresa_id: int,
        vigencia_id: int,
        exclude_id: Optional[int] = None
    ) -> Tuple[bool, List[str]]:
        """
        Valida que la suma de porcentajes sea 100% para una empresa y vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal
            exclude_id: ID de registro a excluir (para actualizaciones)

        Returns:
            Tupla (es_valida, lista_errores)
        """
        queryset = DistribucionCentroCostosModel.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id,
            activo=True
        )

        if exclude_id:
            queryset = queryset.exclude(id=exclude_id)

        suma = queryset.aggregate(
            total=Sum('porcentaje')
        )['total'] or Decimal('0.00')

        errores = []
        if abs(suma - Decimal('100.00')) > Decimal('0.01'):
            errores.append(
                f'La suma de porcentajes debe ser 100.00%. '
                f'Actual: {suma:.2f}%'
            )

        return len(errores) == 0, errores

    @staticmethod
    def crear(entidad: DistribucionEntity) -> DistribucionEntity:
        """Crea una nueva distribución"""
        modelo = DistribucionMapper.entidad_a_modelo(entidad)
        modelo.save()

        # Validar suma 100% después de crear
        es_valida, errores = DistribucionRepository.validar_suma_100(
            entidad.empresa_id,
            entidad.vigencia_id
        )

        if not es_valida:
            modelo.delete()
            raise ValidationError(errores[0])

        return DistribucionMapper.modelo_a_entidad(modelo)

    @staticmethod
    def guardar_distribucion(
        empresa_id: int,
        vigencia_id: int,
        centros: List[Dict]
    ) -> DistribucionPorVigencia:
        """
        Guarda la distribución completa de una vigencia

        Reemplaza todas las distribuciones existentes con las nuevas.

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia
            centros: Lista de diccionarios con {centro_costo_id, porcentaje, activo}

        Returns:
            DistribucionPorVigencia con las distribuciones guardadas

        Raises:
            ValidationError: Si la suma no es 100%
        """
        # Validar suma antes de guardar
        suma = Decimal(str(sum(c.get('porcentaje', 0) for c in centros)))
        if abs(suma - Decimal('100.00')) > Decimal('0.01'):
            raise ValidationError(
                f'La suma de porcentajes debe ser 100.00%. Actual: {suma:.2f}%'
            )

        # Eliminar distribuciones existentes
        DistribucionCentroCostosModel.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id
        ).delete()

        # Crear nuevas distribuciones
        for centro_data in centros:
            modelo = DistribucionCentroCostosModel(
                empresa_id=empresa_id,
                vigencia_id=vigencia_id,
                centro_costo_id=centro_data['centro_costo_id'],
                porcentaje=Decimal(str(centro_data.get('porcentaje', 0))),
                activo=centro_data.get('activo', True)
            )
            modelo.save()

        return DistribucionRepository.obtener_distribucion_resumen(
            empresa_id, vigencia_id
        )

    @staticmethod
    def actualizar(entidad: DistribucionEntity) -> DistribucionEntity:
        """Actualiza una distribución existente"""
        modelo = DistribucionCentroCostosModel.objects.get(id=entidad.id)

        modelo.porcentaje = entidad.porcentaje
        modelo.activo = entidad.activo
        modelo.save()

        return DistribucionMapper.modelo_a_entidad(modelo)

    @staticmethod
    def eliminar(id: int) -> bool:
        """Elimina una distribución por ID"""
        try:
            modelo = DistribucionCentroCostosModel.objects.get(id=id)
            modelo.delete()
            return True
        except DistribucionCentroCostosModel.DoesNotExist:
            return False

    @staticmethod
    def eliminar_por_empresa_vigencia(
        empresa_id: int,
        vigencia_id: int
    ) -> int:
        """Elimina todas las distribuciones de una empresa y vigencia"""
        count, _ = DistribucionCentroCostosModel.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id
        ).delete()
        return count

    @staticmethod
    def copiar_a_vigencia(
        empresa_id: int,
        vigencia_origen_id: int,
        vigencia_destino_id: int,
        usuario: Optional[str] = None,
        motivo: Optional[str] = None
    ) -> Tuple[int, str]:
        """
        Copia las distribuciones de una vigencia a otra

        Crea registros en el histórico para auditoría.

        Args:
            empresa_id: ID de la empresa
            vigencia_origen_id: ID de la vigencia origen
            vigencia_destino_id: ID de la vigencia destino
            usuario: Usuario que realiza la acción
            motivo: Motivo de la copia

        Returns:
            Tupla (cantidad_copiada, mensaje)
        """
        # Obtener empresa y vigencias
        try:
            empresa = Empresa.objects.get(id=empresa_id)
            vigencia_origen = VigenciaFiscal.objects.get(id=vigencia_origen_id)
            vigencia_destino = VigenciaFiscal.objects.get(id=vigencia_destino_id)
        except (Empresa.DoesNotExist, VigenciaFiscal.DoesNotExist) as e:
            return 0, f"Error: {str(e)}"

        # Verificar que no haya distribuciones en destino
        if DistribucionCentroCostosModel.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_destino_id
        ).exists():
            return 0, "Ya existen distribuciones en la vigencia destino"

        # Obtener distribuciones de origen
        distribuciones_origen = DistribucionCentroCostosModel.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_origen_id
        ).select_related('centro_costo')

        if not distribuciones_origen:
            return 0, "No hay distribuciones en la vigencia origen"

        # Crear histórico
        HistoricoDistribucionModel.crear_desde_distribucion(
            empresa=empresa,
            vigencia_origen=vigencia_origen,
            vigencia_destino=vigencia_destino,
            distribuciones=distribuciones_origen,
            usuario=usuario,
            motivo=motivo
        )

        # Copiar distribuciones
        cantidad = 0
        for dist_origen in distribuciones_origen:
            DistribucionCentroCostosModel.objects.create(
                empresa_id=empresa_id,
                vigencia_id=vigencia_destino_id,
                centro_costo_id=dist_origen.centro_costo_id,
                porcentaje=dist_origen.porcentaje,
                activo=dist_origen.activo
            )
            cantidad += 1

        return cantidad, f"Se copiaron {cantidad} distribuciones exitosamente"

    @staticmethod
    def obtener_historico(
        empresa_id: int,
        vigencia_destino_id: Optional[int] = None
    ) -> List[HistoricoDistribucionModel]:
        """
        Obtiene el histórico de distribuciones

        Args:
            empresa_id: ID de la empresa
            vigencia_destino_id: ID de la vigencia destino (opcional)

        Returns:
            Lista de registros históricos
        """
        queryset = HistoricoDistribucionModel.objects.filter(
            empresa_id=empresa_id
        ).select_related('vigencia_origen', 'vigencia_destino')

        if vigencia_destino_id:
            queryset = queryset.filter(vigencia_destino_id=vigencia_destino_id)

        return list(queryset.order_by('-fecha_creacion'))

    @staticmethod
    def obtener_distribucion_completa(id: int) -> Optional[DistribucionCompleta]:
        """
        Obtiene una distribución con toda la información relacionada

        Args:
            id: ID de la distribución

        Returns:
            DistribucionCompleta o None
        """
        try:
            modelo = DistribucionCentroCostosModel.objects.select_related(
                'empresa', 'vigencia', 'centro_costo'
            ).get(id=id)

            entidad = DistribucionMapper.modelo_a_entidad(modelo)

            return DistribucionCompleta(
                distribucion=entidad,
                empresa_nombre=modelo.empresa.nombre if modelo.empresa else None,
                vigencia_anio=modelo.vigencia.anio if modelo.vigencia else None,
                centro_codigo=modelo.centro_costo.codigo if modelo.centro_costo else None,
                centro_nombre=modelo.centro_costo.nombre if modelo.centro_costo else None
            )
        except DistribucionCentroCostosModel.DoesNotExist:
            return None
