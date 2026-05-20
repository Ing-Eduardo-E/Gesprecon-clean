"""
Use Case: Listar Rubros Presupuestales
Responsabilidad: Consultar y filtrar rubros presupuestales
"""
from typing import List, Optional, Dict, Any
from decimal import Decimal

from ....domain.entities.rubro_entity import RubroPresupuestalEntity
from ....domain.interfaces.rubro_repository import IRubroPresupuestalRepository


class ListarRubrosUseCase:
    """
    Use Case para listar y consultar rubros presupuestales
    Proporciona diferentes vistas y filtros
    """

    def __init__(self, repository: IRubroPresupuestalRepository):
        self.repository = repository

    def listar_todos(
        self,
        empresa_id: int,
        vigencia: int,
        tipo_presupuesto: Optional[str] = None
    ) -> List[RubroPresupuestalEntity]:
        """
        Lista todos los rubros de una empresa para una vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia: Año de la vigencia fiscal
            tipo_presupuesto: Opcional - Filtrar por tipo (INGRESO/GASTO)

        Returns:
            Lista de entidades de rubros presupuestales
        """
        return self.repository.listar_por_empresa_vigencia(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto
        )

    def listar_cuentas_finales(
        self,
        empresa_id: int,
        vigencia: int,
        tipo_presupuesto: str
    ) -> List[RubroPresupuestalEntity]:
        """
        Lista solo las cuentas finales (tipo C) ejecutables

        Args:
            empresa_id: ID de la empresa
            vigencia: Año de la vigencia fiscal
            tipo_presupuesto: Tipo (INGRESO/GASTO)

        Returns:
            Lista de cuentas finales
        """
        return self.repository.listar_cuentas_finales(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto
        )

    def obtener_por_id(self, rubro_id: int) -> Optional[RubroPresupuestalEntity]:
        """
        Obtiene un rubro específico por su ID

        Args:
            rubro_id: ID del rubro

        Returns:
            Entidad del rubro o None si no existe
        """
        return self.repository.obtener_por_id(rubro_id)

    def obtener_por_codigo(
        self,
        empresa_id: int,
        vigencia: int,
        codigo_completo: str
    ) -> Optional[RubroPresupuestalEntity]:
        """
        Obtiene un rubro por su código completo

        Args:
            empresa_id: ID de la empresa
            vigencia: Año de la vigencia fiscal
            codigo_completo: Código completo del rubro

        Returns:
            Entidad del rubro o None si no existe
        """
        return self.repository.obtener_por_codigo(
            empresa_id=empresa_id,
            vigencia=vigencia,
            codigo_completo=codigo_completo
        )

    def calcular_resumen(
        self,
        empresa_id: int,
        vigencia: int,
        tipo_presupuesto: str
    ) -> Dict[str, Decimal]:
        """
        Calcula resumen de valores presupuestales

        Args:
            empresa_id: ID de la empresa
            vigencia: Año de la vigencia fiscal
            tipo_presupuesto: Tipo (INGRESO/GASTO)

        Returns:
            Diccionario con totales calculados
        """
        presupuesto_inicial = self.repository.calcular_total_presupuesto_inicial(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto
        )

        ejecutado = self.repository.calcular_total_ejecutado(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto
        )

        disponible = self.repository.calcular_total_disponible(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto
        )

        return {
            'presupuesto_inicial': presupuesto_inicial,
            'ejecutado': ejecutado,
            'disponible': disponible,
            'porcentaje_ejecucion': (
                (ejecutado / presupuesto_inicial * 100)
                if presupuesto_inicial > 0
                else Decimal('0.00')
            )
        }
