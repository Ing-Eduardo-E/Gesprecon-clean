"""
Domain Repository Interface para Empresa
Siguiendo Repository Pattern y Dependency Inversion Principle
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from apps.comun.models.empresa import Empresa


class IEmpresaRepository(ABC):
    """
    Interfaz del repositorio de Empresas.
    Define el contrato que debe cumplir cualquier implementación.
    
    Principios SOLID aplicados:
    - Interface Segregation: Métodos específicos y cohesivos
    - Dependency Inversion: Dependemos de abstracción, no de implementación
    """
    
    @abstractmethod
    def find_all(self) -> List[Empresa]:
        """Obtener todas las empresas"""
        pass
    
    @abstractmethod
    def find_by_id(self, empresa_id: int) -> Optional[Empresa]:
        """Buscar empresa por ID"""
        pass
    
    @abstractmethod
    def find_by_nit(self, nit: str) -> Optional[Empresa]:
        """Buscar empresa por NIT"""
        pass
    
    @abstractmethod
    def create(self, empresa_data: Dict[str, Any]) -> Empresa:
        """Crear nueva empresa"""
        pass
    
    @abstractmethod
    def update(self, empresa: Empresa, update_data: Dict[str, Any]) -> Empresa:
        """Actualizar empresa existente"""
        pass
    
    @abstractmethod
    def delete(self, empresa: Empresa) -> None:
        """Eliminar empresa"""
        pass
    
    @abstractmethod
    def filter_by_estado(self, activa: bool) -> List[Empresa]:
        """Filtrar empresas por estado"""
        pass
    
    @abstractmethod
    def count_by_tipo(self, tipo: str) -> int:
        """Contar empresas por tipo"""
        pass
