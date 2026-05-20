from django.db.models import Sum, Count, Q
from decimal import Decimal
from apps.comun.utils.money import m2
from typing import Dict, Any
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP


class CDPEstadisticasService:
    """
    Servicio exclusivo para cálculo de estadísticas de CDPs
    Proporciona métricas detalladas por estado y vigencia
    """

    @staticmethod
    def calcular_estadisticas_por_vigencia(empresa, vigencia: int) -> Dict[str, Any]:
        """
        Calcula estadísticas completas de CDPs para una vigencia específica
        
        Args:
            empresa: Instancia de empresa
            vigencia: Año fiscal
            
        Returns:
            Diccionario con estadísticas detalladas por estado
        """
        # Filtrar CDPs de la vigencia y empresa
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia
        )
        
        # Cálculo por estado - cada estado tiene cantidad y valor total
        estadisticas_por_estado = {}
        
        for estado_choice in EstadoCDP.choices:
            estado_codigo = estado_choice[0]
            estado_nombre = estado_choice[1]
            
            # Filtrar CDPs por estado
            cdps_estado = cdps.filter(estado=estado_codigo)
            
            # Calcular estadísticas
            stats = cdps_estado.aggregate(
                cantidad=Count('id'),
                valor_total=Sum('valor_total')
            )
            
            estadisticas_por_estado[estado_codigo] = {
                'nombre': estado_nombre,
                'cantidad': stats['cantidad'] or 0,
                'valor': m2(stats['valor_total'] or Decimal('0.00'))
            }
        
        # Cálculos adicionales
        total_cdps = cdps.count()
        valor_total_general = cdps.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
        
        # Valor total activos (solo ELABORADO + CERTIFICADO)
        cdps_activos = cdps.filter(
            Q(estado=EstadoCDP.ELABORADO) | Q(estado=EstadoCDP.CERTIFICADO)
        )
        valor_total_activos = cdps_activos.aggregate(total=Sum('valor_total'))['total'] or Decimal('0.00')
        
        return {
            'total_cdps': total_cdps,
            'total_valor': m2(valor_total_general),
            'valor_total_activos': m2(valor_total_activos),
            'por_estado': estadisticas_por_estado,
            'vigencia': vigencia,
            'empresa_id': empresa.id,
            'empresa_nombre': empresa.nombre
        }
    
    @staticmethod
    def calcular_estadisticas_por_tipo_operacion(empresa, vigencia: int) -> Dict[str, Any]:
        """
        Calcula estadísticas por tipo de operación (DETALLADO, MULTIRRUBRO)
        
        Args:
            empresa: Instancia de empresa
            vigencia: Año fiscal
            
        Returns:
            Diccionario con estadísticas por tipo de operación
        """
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia
        )
        
        estadisticas_tipo_operacion = {}
        
        # Tipos de operación conocidos
        tipos = ['DETALLADO', 'MULTIRRUBRO']
        
        for tipo in tipos:
            cdps_tipo = cdps.filter(tipo_operacion=tipo)
            stats = cdps_tipo.aggregate(
                cantidad=Count('id'),
                valor_total=Sum('valor_total')
            )
            
            estadisticas_tipo_operacion[tipo] = {
                'cantidad': stats['cantidad'] or 0,
                'valor': m2(stats['valor_total'] or Decimal('0.00'))
            }
        
        return {
            'por_tipo_operacion': estadisticas_tipo_operacion,
            'vigencia': vigencia
        }
