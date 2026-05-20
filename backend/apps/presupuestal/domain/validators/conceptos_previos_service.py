"""
Servicio de dominio para gestión de conceptos previos obligatorios
Implementa reglas normativas del Decreto 111/1996 y Decreto 115/1996

NOTA 2025-11-25: Sistema simplificado
Las certificaciones ahora se manejan a través del ActoAdministrativo.
Este servicio se mantiene para referencia de requisitos normativos.
"""
from typing import List, Dict
from apps.presupuestal.domain.value_objects.estados_modificacion import TipoModificacion
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal


class ConceptosPreviosService:
    """
    Servicio de dominio que determina qué conceptos previos son obligatorios
    según el tipo de modificación, clasificación presupuestal y tipo de entidad
    
    NOTA: Sistema simplificado - Las certificaciones se manejan a través
    del ActoAdministrativo con PDF obligatorio.
    """
    
    @staticmethod
    def obtener_conceptos_requeridos(
        tipo_modificacion: str,
        detalles: List[Dict],
        tipo_entidad: str = 'DESCENTRALIZADA',
        modifica_agregados: bool = False
    ) -> List[Dict[str, any]]:
        """
        Determina qué conceptos previos son obligatorios según normativa
        
        NOTA: Sistema simplificado - Retorna lista informativa,
        la validación real es a través del ActoAdministrativo
        """
        conceptos = []
        
        # Información normativa de referencia (no bloquea la ejecución)
        if tipo_modificacion in [TipoModificacion.CONTRACREDITO, TipoModificacion.REDUCCION]:
            conceptos.append({
                'tipo': 'CDP',
                'descripcion': 'Certificado de Disponibilidad Presupuestal de los rubros origen',
                'obligatorio': False,  # Simplificado
                'normativa': 'Decreto 111 de 1996 - Art. 71'
            })
        
        if tipo_modificacion == TipoModificacion.ADICION:
            conceptos.append({
                'tipo': 'Contador',
                'descripcion': 'Certificación del Contador sobre disponibilidad de ingresos en caja',
                'obligatorio': False,  # Simplificado
                'normativa': 'Decreto 111 de 1996 - Art. 81'
            })
        
        return conceptos
    
    @staticmethod
    def _verificar_afectacion_inversion(detalles: List[Dict]) -> bool:
        """
        Verifica si algún detalle afecta rubros de inversión (Tipo C)
        """
        for detalle in detalles:
            if 'rubro' in detalle and detalle['rubro']:
                try:
                    rubro = RubroPresupuestal.objects.get(id=detalle['rubro'])
                    if rubro.tipo == 'C' and rubro.tipo_presupuesto == 'GASTO':
                        return True
                except RubroPresupuestal.DoesNotExist:
                    continue
        
        return False
    
    @staticmethod
    def validar_conceptos_completados(
        solicitud_id: int,
        conceptos_requeridos: List[Dict]
    ) -> Dict[str, any]:
        """
        Valida que todos los conceptos previos obligatorios estén completados
        
        NOTA: Sistema simplificado - Siempre retorna válido.
        La validación real es a través del ActoAdministrativo.
        """
        return {
            'valido': True,
            'conceptos_pendientes': [],
            'mensaje': 'Sistema simplificado - Validación a través de ActoAdministrativo'
        }
