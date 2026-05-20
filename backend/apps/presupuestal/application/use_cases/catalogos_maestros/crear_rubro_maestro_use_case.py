"""
Use Case: Crear Rubro Maestro Individual
"""
import logging
from typing import Dict, Any
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)

logger = logging.getLogger(__name__)


class CrearRubroMaestroUseCase:
    """
    Use Case para crear un rubro individual en catálogo maestro
    """

    MODEL_MAP = {
        'CCPET_INGRESOS_TERRITORIALES': CatalogoCCPETIngresos,
        'CCPET_GASTOS_TERRITORIALES': CatalogoCCPETGastos,
        'CCPET_INGRESOS_EICE': CatalogoEICEIngresos,
        'CCPET_GASTOS_EICE': CatalogoEICEGastos,
    }

    def execute(self, data: Dict[str, Any]):
        """
        Crear nuevo rubro en catálogo maestro

        Args:
            data: Diccionario con datos del rubro

        Returns:
            Instancia del modelo creado
        """
        tipo_catalogo = data.get('tipo_catalogo')
        codigo = data.get('codigo_completo')

        logger.info(f"Creando rubro {codigo} en catálogo {tipo_catalogo}")

        # Obtener modelo
        model = self.MODEL_MAP.get(tipo_catalogo)
        if not model:
            raise ValidationError(f"Tipo de catálogo inválido: {tipo_catalogo}")

        # Verificar que no exista
        if model.objects.filter(codigo_completo=codigo).exists():
            raise ValidationError(
                f"El código {codigo} ya existe en {tipo_catalogo}"
            )

        # Validar código padre existe (si aplica)
        self._validar_jerarquia(codigo, model)

        # Crear rubro
        try:
            rubro = model.objects.create(
                codigo_completo=data['codigo_completo'],
                nombre_cuenta=data['nombre_cuenta'],
                nivel=data['nivel'],
                tipo=data['tipo']
            )
            logger.info(f"Rubro creado exitosamente: {rubro.id}")
            return rubro

        except Exception as e:
            logger.error(f"Error creando rubro: {e}")
            raise ValidationError(f"Error al crear rubro: {str(e)}")

    def _validar_jerarquia(self, codigo: str, model):
        """
        Validar que el código padre exista (si no es nivel 1)
        """
        partes = codigo.split('.')
        if len(partes) <= 1:
            return  # Nivel 1, no hay padre

        # Construir código padre
        codigo_padre = '.'.join(partes[:-1])

        # Verificar que exista
        if not model.objects.filter(codigo_completo=codigo_padre).exists():
            raise ValidationError(
                f"El código padre {codigo_padre} no existe. "
                f"Debe crear primero los niveles superiores."
            )

