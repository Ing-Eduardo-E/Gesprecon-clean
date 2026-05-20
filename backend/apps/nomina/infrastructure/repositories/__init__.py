"""
Infrastructure Layer - Repositories
Módulo de Nómina para Sector Público Colombiano

Este módulo contiene los repositorios que implementan el acceso a datos
siguiendo el patrón Repository.
"""

from .configuracion_repository import (
    ConfiguracionContableRepository,
    ConfiguracionRepository,
    ParametrosAnualesRepository,
)
from .empleado_repository import EmpleadoRepository
from .nomina_repository import NominaEmpleadoRepository, PeriodoNominaRepository
from .novedad_repository import NovedadRepository
from .prestacion_repository import PrestacionRepository, VacacionesRepository
from .retroactivo_repository import RetroactivoRepository

__all__ = [
    # Empleados
    'EmpleadoRepository',
    
    # Nómina
    'PeriodoNominaRepository',
    'NominaEmpleadoRepository',
    
    # Novedades
    'NovedadRepository',
    
    # Prestaciones
    'PrestacionRepository',
    'VacacionesRepository',
    
    # Retroactivos
    'RetroactivoRepository',
    
    # Configuración
    'ConfiguracionRepository',
    'ParametrosAnualesRepository',
    'ConfiguracionContableRepository',
]
