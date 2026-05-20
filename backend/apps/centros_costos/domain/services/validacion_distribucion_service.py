"""
Servicio de dominio: ValidacionDistribucionService

Proporciona lógica de validación para configuraciones de distribución
presupuestal por centros de costos para una empresa y vigencia fiscal.
"""
from decimal import Decimal
from apps.comun.utils.money import m2
from typing import List, Dict, Optional, Tuple

from ..entities.distribucion_entity import (
    DistribucionEntity,
    DistribucionPorVigencia
)
from ..entities.centro_costo_entity import CentroCostoEntity


class ValidacionDistribucionService:
    """
    Servicio para validar configuraciones de distribución

    Proporciona métodos estáticos para validar reglas de negocio
    relacionadas con la distribución de presupuesto.
    """

    TOLERANCIA_PORCENTAJE = Decimal('0.01')  # 0.01% de tolerancia

    @classmethod
    def validar_porcentajes(
        cls,
        distribuciones: List[DistribucionEntity]
    ) -> Tuple[bool, List[str]]:
        """
        Valida que los porcentajes sumen 100%

        Args:
            distribuciones: Lista de distribuciones a validar

        Returns:
            Tupla (es_valida, lista_errores)
        """
        if not distribuciones:
            return False, ["No hay distribuciones para validar"]

        # Filtrar solo activas
        activas = [d for d in distribuciones if d.activo]
        if not activas:
            return False, ["No hay distribuciones activas"]

        # Calcular total
        total = sum(d.porcentaje for d in activas)

        # Validar suma
        if abs(total - Decimal('100')) > cls.TOLERANCIA_PORCENTAJE:
            return False, [
                f"La suma de porcentajes debe ser 100%. Actual: {total:.2f}%"
            ]

        # Validar que no haya negativos
        negativos = [d for d in activas if d.porcentaje < 0]
        if negativos:
            return False, [
                f"Hay porcentajes negativos: {', '.join(str(d.centro_costo_id) for d in negativos)}"
            ]

        # Validar que no haya > 100% individual
        excesivos = [d for d in activas if d.porcentaje > Decimal('100')]
        if excesivos:
            return False, [
                f"Hay porcentajes mayores a 100%: {', '.join(str(d.centro_costo_id) for d in excesivos)}"
            ]

        return True, []

    @classmethod
    def validar_distribucion_por_vigencia(
        cls,
        distribucion: DistribucionPorVigencia
    ) -> Tuple[bool, List[str]]:
        """
        Valida una distribución agrupada por vigencia

        Args:
            distribucion: Distribución por vigencia a validar

        Returns:
            Tupla (es_valida, lista_errores)
        """
        return cls.validar_porcentajes(distribucion.distribuciones)

    @classmethod
    def validar_centros_compatibles(
        cls,
        distribuciones: List[DistribucionEntity],
        tipo_entidad: str
    ) -> Tuple[bool, List[str]]:
        """
        Valida que los centros de costos sean compatibles con el tipo de entidad

        Args:
            distribuciones: Lista de distribuciones
            tipo_entidad: Tipo de entidad de la empresa

        Returns:
            Tupla (es_valida, lista_errores)
        """
        from ..value_objects.codigo_centro_costo import CodigoCentroCosto

        codigos_permitidos = CodigoCentroCosto.obtener_por_tipo_entidad(tipo_entidad)
        errores = []

        for dist in distribuciones:
            if dist.centro_codigo and dist.centro_codigo not in codigos_permitidos:
                errores.append(
                    f"Centro de costos '{dist.centro_codigo}' "
                    f"no válido para tipo de entidad '{tipo_entidad}'"
                )

        return len(errores) == 0, errores

    @classmethod
    def calcular_sugerencias_completar(
        cls,
        distribuciones: List[DistribucionEntity],
        centro_preferido_id: Optional[int] = None
    ) -> Dict[int, Decimal]:
        """
        Calcula sugerencias para completar la distribución al 100%

        Args:
            distribuciones: Lista actual de distribuciones
            centro_preferido_id: Centro preferido para asignar el remanente

        Returns:
            Diccionario con sugerencias {centro_costo_id: porcentaje_sugerido}
        """
        activas = [d for d in distribuciones if d.activo]
        total_actual = sum(d.porcentaje for d in activas)
        faltante = Decimal('100') - total_actual

        if abs(faltante) <= cls.TOLERANCIA_PORCENTAJE:
            return {}

        sugerencias = {}

        # Si hay un centro preferido, asignar todo a él
        if centro_preferido_id:
            existe = next(
                (d for d in activas if d.centro_costo_id == centro_preferido_id),
                None
            )
            if existe:
                sugerencias[centro_preferido_id] = existe.porcentaje + faltante
            else:
                sugerencias[centro_preferido_id] = faltante
        else:
            # Distribuir equitativamente
            if activas:
                promedio = faltante / len(activas)
                for dist in activas:
                    sugerencias[dist.centro_costo_id] = dist.porcentaje + promedio

        return sugerencias

    @classmethod
    def validar_rango_porcentaje(
        cls,
        porcentaje: Decimal,
        minimo: Decimal = Decimal('0'),
        maximo: Decimal = Decimal('100')
    ) -> Tuple[bool, str]:
        """
        Valida que un porcentaje esté en el rango especificado

        Args:
            porcentaje: Porcentaje a validar
            minimo: Valor mínimo (default: 0)
            maximo: Valor máximo (default: 100)

        Returns:
            Tupla (es_valido, mensaje_error)
        """
        if porcentaje < minimo:
            return False, f"El porcentaje debe ser mayor o igual a {minimo}%"
        if porcentaje > maximo:
            return False, f"El porcentaje debe ser menor o igual a {maximo}%"
        return True, ""

    @classmethod
    def resumen_validacion(
        cls,
        distribuciones: List[DistribucionEntity]
    ) -> Dict:
        """
        Genera un resumen de la validación de distribuciones

        Args:
            distribuciones: Lista de distribuciones

        Returns:
            Diccionario con información del resumen
        """
        activas = [d for d in distribuciones if d.activo]
        total_porcentaje = sum(d.porcentaje for d in activas)

        es_valida, errores = cls.validar_porcentajes(distribuciones)

        return {
            'total_distribuciones': len(distribuciones),
            'distribuciones_activas': len(activas),
            'total_porcentaje': m2(total_porcentaje),
            'porcentaje_completo': es_valida,
            'porcentaje_faltante': m2(max(Decimal('0'), Decimal('100') - total_porcentaje)),
            'porcentaje_excedente': m2(max(Decimal('0'), total_porcentaje - Decimal('100'))),
            'es_valida': es_valida,
            'errores': errores,
        }

    @classmethod
    def validar_crear_distribucion(
        cls,
        empresa_id: int,
        vigencia_id: int,
        centro_costo_id: int,
        porcentaje: Decimal,
        distribuciones_existentes: List[DistribucionEntity]
    ) -> Tuple[bool, List[str]]:
        """
        Valida la creación de una nueva distribución

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia
            centro_costo_id: ID del centro de costos
            porcentaje: Porcentaje a asignar
            distribuciones_existentes: Distribuciones existentes en la vigencia

        Returns:
            Tupla (es_valida, lista_errores)
        """
        errores = []

        # Validar rango del porcentaje
        es_valido, msg = cls.validar_rango_porcentaje(porcentaje)
        if not es_valido:
            errores.append(msg)

        # Calcular suma con la nueva distribución
        suma_existente = sum(d.porcentaje for d in distribuciones_existentes if d.activo)
        suma_total = suma_existente + porcentaje

        if abs(suma_total - Decimal('100')) > cls.TOLERANCIA_PORCENTAJE:
            errores.append(
                f"La suma con el nuevo porcentaje sería {suma_total:.2f}%, "
                f"debe ser 100.00%"
            )

        # Verificar duplicados
        duplicado = next(
            (d for d in distribuciones_existentes
             if d.centro_costo_id == centro_costo_id),
            None
        )
        if duplicado:
            errores.append(
                f"Ya existe una distribución para el centro de costos {centro_costo_id}"
            )

        return len(errores) == 0, errores

    @classmethod
    def validar_actualizar_distribucion(
        cls,
        distribucion: DistribucionEntity,
        nuevo_porcentaje: Decimal,
        otras_distribuciones: List[DistribucionEntity]
    ) -> Tuple[bool, List[str]]:
        """
        Valida la actualización de una distribución existente

        Args:
            distribucion: Distribución a actualizar
            nuevo_porcentaje: Nuevo porcentaje
            otras_distribuciones: Otras distribuciones en la misma vigencia

        Returns:
            Tupla (es_valida, lista_errores)
        """
        errores = []

        # Validar rango del porcentaje
        es_valido, msg = cls.validar_rango_porcentaje(nuevo_porcentaje)
        if not es_valido:
            errores.append(msg)

        # Calcular suma excluyendo la distribución actual
        suma_otros = sum(d.porcentaje for d in otras_distribuciones if d.activo and d.id != distribucion.id)
        suma_total = suma_otros + nuevo_porcentaje

        if abs(suma_total - Decimal('100')) > cls.TOLERANCIA_PORCENTAJE:
            errores.append(
                f"La suma con el nuevo porcentaje sería {suma_total:.2f}%, "
                f"debe ser 100.00%"
            )

        return len(errores) == 0, errores
