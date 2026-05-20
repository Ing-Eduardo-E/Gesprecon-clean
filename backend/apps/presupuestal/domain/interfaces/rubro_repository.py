"""
Interfaz del repositorio de Rubros Presupuestales
Define el contrato para acceso a datos sin depender de la implementación
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from decimal import Decimal

from ..entities.rubro_entity import RubroPresupuestalEntity


class IRubroPresupuestalRepository(ABC):
    """
    Interfaz que define las operaciones de persistencia para Rubros Presupuestales
    Implementación del patrón Repository
    """

    @abstractmethod
    def crear(self, rubro: RubroPresupuestalEntity) -> RubroPresupuestalEntity:
        """Crea un nuevo rubro presupuestal"""
        pass

    @abstractmethod
    def actualizar(self, rubro: RubroPresupuestalEntity) -> RubroPresupuestalEntity:
        """Actualiza un rubro presupuestal existente"""
        pass

    @abstractmethod
    def eliminar(self, rubro_id: int) -> bool:
        """Elimina un rubro presupuestal"""
        pass

    @abstractmethod
    def tiene_hijos(self, rubro_id: int) -> tuple[bool, int]:
        """
        Verifica si un rubro tiene rubros hijos dependientes
        Retorna: (tiene_hijos: bool, cantidad: int)
        """
        pass

    @abstractmethod
    def obtener_por_id(self, rubro_id: int) -> Optional[RubroPresupuestalEntity]:
        """Obtiene un rubro por su ID"""
        pass

    @abstractmethod
    def obtener_por_codigo(
        self, empresa_id: int, vigencia: int, codigo_completo: str
    ) -> Optional[RubroPresupuestalEntity]:
        """Obtiene un rubro por su código completo"""
        pass

    @abstractmethod
    def listar_por_empresa_vigencia(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: Optional[str] = None
    ) -> List[RubroPresupuestalEntity]:
        """Lista todos los rubros de una empresa para una vigencia"""
        pass

    @abstractmethod
    def listar_cuentas_finales(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: str
    ) -> List[RubroPresupuestalEntity]:
        """Lista solo las cuentas finales (tipo C) de una empresa"""
        pass

    @abstractmethod
    def listar_por_nivel(
        self, empresa_id: int, vigencia: int, nivel: int
    ) -> List[RubroPresupuestalEntity]:
        """Lista rubros por nivel jerárquico"""
        pass

    @abstractmethod
    def existe_codigo(
        self, empresa_id: int, vigencia: int, codigo_completo: str
    ) -> bool:
        """Verifica si existe un código para una empresa y vigencia"""
        pass

    @abstractmethod
    def calcular_total_presupuesto_inicial(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: str
    ) -> Decimal:
        """Calcula el total del presupuesto inicial por tipo"""
        pass

    @abstractmethod
    def calcular_total_ejecutado(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: str
    ) -> Decimal:
        """Calcula el total ejecutado por tipo"""
        pass

    @abstractmethod
    def calcular_total_disponible(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: str
    ) -> Decimal:
        """Calcula el total disponible por tipo"""
        pass

    @abstractmethod
    def aprobar_presupuesto(
        self, empresa_id: int, vigencia: int
    ) -> int:
        """
        Marca todos los rubros de una empresa/vigencia como aprobados
        Retorna la cantidad de rubros afectados
        """
        pass

    @abstractmethod
    def desaprobar_presupuesto(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: Optional[str] = None
    ) -> int:
        """
        Marca rubros de una empresa/vigencia como NO aprobados
        Si se especifica tipo_presupuesto, solo desaprueba ese tipo
        Retorna la cantidad de rubros afectados
        """
        pass

    @abstractmethod
    def obtener_rubros_sin_valor(
        self, empresa_id: int, vigencia: int
    ) -> List[RubroPresupuestalEntity]:
        """Obtiene rubros tipo C sin valor asignado (validación)"""
        pass
