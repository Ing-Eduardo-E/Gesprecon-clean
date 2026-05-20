"""
Use Case: ValidarPorcentajesUseCase

Valida las configuraciones de distribución porcentual.
"""
from typing import List, Dict, Tuple, Optional
from decimal import Decimal
from apps.comun.utils.money import m2

from ...domain.entities.distribucion_entity import DistribucionPorVigencia
from ...infrastructure.repositories.distribucion_repository import DistribucionRepository
from ...application.dtos.distribucion_dto import (
    ValidacionResultDTO,
    DistribucionPorVigenciaDTO,
    DistribucionItemDTO
)
from ...infrastructure.mappers.distribucion_mapper import DistribucionMapper


class ValidarPorcentajesUseCase:
    """
    Caso de uso para validar configuraciones de distribución

    Proporciona métodos para validar porcentajes, detectar errores
    y obtener sugerencias de corrección.
    """

    TOLERANCIA = Decimal('0.01')  # 0.01% de tolerancia

    def __init__(self):
        self.repository = DistribucionRepository()
        self.mapper = DistribucionMapper()

    def execute(
        self,
        empresa_id: int,
        vigencia_id: int
    ) -> ValidacionResultDTO:
        """
        Valida la distribución de una empresa y vigencia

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

    def validar_lista(
        self,
        centros: List[Dict],
        allow_incompleta: bool = False
    ) -> ValidacionResultDTO:
        """
        Valida una lista de centros con porcentajes

        Args:
            centros: Lista de centros con porcentajes
                     [{'centro_costo_id': 1, 'porcentaje': 50}, ...]
            allow_incompleta: Si True, permite suma diferente de 100%

        Returns:
            ValidacionResultDTO con resultado de validación
        """
        errores = []

        # Validar estructura de cada item
        for i, centro in enumerate(centros):
            if 'centro_costo_id' not in centro:
                errores.append(f"Item {i}: falta centro_costo_id")
                continue

            if 'porcentaje' not in centro:
                errores.append(f"Item {i}: falta porcentaje")
                continue

            # Validar rango de porcentaje
            try:
                porcentaje = Decimal(str(centro['porcentaje']))
                if porcentaje < Decimal('0') or porcentaje > Decimal('100'):
                    errores.append(
                        f"Item {i}: porcentaje {porcentaje} fuera de rango [0, 100]"
                    )
            except Exception:
                errores.append(f"Item {i}: porcentaje inválido")

        # Calcular suma
        try:
            suma = Decimal(str(sum(c.get('porcentaje', 0) for c in centros)))
        except Exception:
            suma = Decimal('0')

        # Validar suma (si no se permite incompleta)
        if not allow_incompleta:
            if abs(suma - Decimal('100.00')) > self.TOLERANCIA:
                errores.append(
                    f"La suma de porcentajes debe ser 100.00%. Actual: {suma:.2f}%"
                )

        return ValidacionResultDTO(
            es_valida=len(errores) == 0,
            errores=errores,
            total_porcentaje=float(suma),
            porcentaje_faltante=max(0.0, float(Decimal('100') - suma)),
            porcentaje_excedente=max(0.0, float(suma - Decimal('100'))),
        )

    def obtener_sugerencias(
        self,
        centros: List[Dict],
        centro_preferido_id: Optional[int] = None
    ) -> Dict[int, float]:
        """
        Obtiene sugerencias para completar la distribución al 100%

        Args:
            centros: Lista actual de centros con porcentajes
            centro_preferido_id: ID del centro preferido para el remanente

        Returns:
            Diccionario {centro_costo_id: porcentaje_sugerido}
        """
        # Calcular suma actual
        suma = Decimal(str(sum(c.get('porcentaje', 0) for c in centros)))
        faltante = Decimal('100') - suma

        if abs(faltante) <= self.TOLERANCIA:
            return {}  # Ya está completo

        sugerencias = {}

        if centro_preferido_id:
            # Asignar todo al centro preferido
            existente = next(
                (c for c in centros if c.get('centro_costo_id') == centro_preferido_id),
                None
            )
            if existente:
                sugerencias[centro_preferido_id] = float(
                    existente.get('porcentaje', 0) + faltante
                )
            else:
                sugerencias[centro_preferido_id] = float(faltante)
        else:
            # Distribuir equitativamente entre los existentes
            if centros:
                promedio = faltante / len(centros)
                for centro in centros:
                    cc_id = centro.get('centro_costo_id')
                    if cc_id:
                        sugerencias[cc_id] = float(
                            centro.get('porcentaje', 0) + promedio
                        )

        return sugerencias

    def obtener_resumen(
        self,
        empresa_id: int,
        vigencia_id: int
    ) -> DistribucionPorVigenciaDTO:
        """
        Obtiene un resumen de la distribución de una vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            DistribucionPorVigenciaDTO con información del resumen
        """
        distribucion = self.repository.obtener_distribucion_resumen(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id
        )

        return self._distribucion_a_dto(distribucion)

    def detectar_problemas(
        self,
        empresa_id: int,
        vigencia_id: int
    ) -> Dict[str, List]:
        """
        Detecta problemas en las distribuciones de una vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            Diccionario con tipos de problemas y sus detalles
        """
        distribucion = self.repository.obtener_distribucion_resumen(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id
        )

        problemas = {
            'negativos': [],
            'superan_100': [],
            'duplicados': [],
            'inactivos': []
        }

        for d in distribucion.distribuciones:
            # Porcentajes negativos
            if d.porcentaje < 0:
                problemas['negativos'].append({
                    'centro_costo_id': d.centro_costo_id,
                    'codigo': d.centro_codigo,
                    'porcentaje': m2(d.porcentaje)
                })

            # Porcentajes que superan 100%
            if d.porcentaje > Decimal('100'):
                problemas['superan_100'].append({
                    'centro_costo_id': d.centro_costo_id,
                    'codigo': d.centro_codigo,
                    'porcentaje': m2(d.porcentaje)
                })

            # Centros inactivos
            if not d.activo:
                problemas['inactivos'].append({
                    'centro_costo_id': d.centro_costo_id,
                    'codigo': d.centro_codigo,
                    'porcentaje': m2(d.porcentaje)
                })

        return problemas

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
