"""
Use Case: Obtener estadísticas de catálogo contable
"""
import logging
from typing import Dict
from django.core.exceptions import ValidationError
from django.db.models import Count

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

logger = logging.getLogger(__name__)


class ObtenerEstadisticasCatalogoContableUseCase:
    def execute(self, tipo_entidad: str) -> Dict:
        if tipo_entidad not in ['PUBLICA', 'EICE']:
            raise ValidationError(f"Tipo de entidad inválido: {tipo_entidad}")

        cuentas = CatalogoContable.objects.filter(tipo_entidad=tipo_entidad)
        
        por_clase = {}
        for i in range(1, 10):
            count = cuentas.filter(clase_contable=i).count()
            if count > 0:
                por_clase[str(i)] = count

        return {
            'tipo_entidad': tipo_entidad,
            'total_cuentas': cuentas.count(),
            'por_clase': por_clase,
            'cuentas_debito': cuentas.filter(naturaleza='DEBITO').count(),
            'cuentas_credito': cuentas.filter(naturaleza='CREDITO').count(),
        }
