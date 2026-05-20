"""
Use Case: Obtener Estadísticas de Catálogo Maestro
"""
import logging
from typing import Dict, Any
from django.core.exceptions import ValidationError
from django.db.models import Count, Q

from apps.presupuestal.infrastructure.models import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)

logger = logging.getLogger(__name__)


class ObtenerEstadisticasCatalogoUseCase:
    """
    Use Case para obtener estadísticas de un catálogo maestro
    """

    MODEL_MAP = {
        'CCPET_INGRESOS_TERRITORIALES': CatalogoCCPETIngresos,
        'CCPET_GASTOS_TERRITORIALES': CatalogoCCPETGastos,
        'CCPET_INGRESOS_EICE': CatalogoEICEIngresos,
        'CCPET_GASTOS_EICE': CatalogoEICEGastos,
    }

    def execute(self, tipo_catalogo: str) -> Dict[str, Any]:
        """
        Obtener estadísticas del catálogo

        Args:
            tipo_catalogo: Tipo de catálogo

        Returns:
            Dict con estadísticas
        """
        logger.info(f"Obteniendo estadísticas de {tipo_catalogo}")

        # Obtener modelo
        model = self.MODEL_MAP.get(tipo_catalogo)
        if not model:
            raise ValidationError(f"Tipo de catálogo inválido: {tipo_catalogo}")

        # Conteos generales
        total_rubros = model.objects.count()

        # Conteo por tipo
        cuentas_finales = model.objects.filter(tipo='C').count()
        cuentas_auxiliares = model.objects.filter(tipo='A').count()

        # Conteo por nivel
        por_nivel = {}
        niveles = model.objects.values('nivel').annotate(
            count=Count('id')
        ).order_by('nivel')

        for item in niveles:
            por_nivel[str(item['nivel'])] = item['count']

        estadisticas = {
            'tipo_catalogo': tipo_catalogo,
            'total_rubros': total_rubros,
            'por_nivel': por_nivel,
            'cuentas_finales': cuentas_finales,
            'cuentas_auxiliares': cuentas_auxiliares,
        }

        logger.info(f"Estadísticas obtenidas: {estadisticas}")
        return estadisticas

