"""
Servicio para detectar si una modificación presupuestal afecta agregados
Basado en Decreto 115/1996 - Artículo 25 (CONFIS para EICE)
"""
from decimal import Decimal
from typing import List, Dict

class ModificacionAgregadosService:
    """Servicio para determinar si una modificación presupuestal afecta agregados"""
    
    NIVELES_AGREGADOS = [1, 2]
    
    @staticmethod
    def afecta_agregados(tipo_modificacion: str, detalles: List[Dict]) -> bool:
        """Determina si una modificación afecta los agregados presupuestales"""
        if tipo_modificacion in ['ADICION', 'REDUCCION']:
            return True
        
        if tipo_modificacion in ['CREDITO', 'CONTRACREDITO']:
            return ModificacionAgregadosService._verifica_traslado_entre_categorias(detalles)
        
        return False
    
    @staticmethod
    def _verifica_traslado_entre_categorias(detalles: List[Dict]) -> bool:
        """Verifica si hay traslado entre categorías principales"""
        tipos_cuenta_afectados = set()
        niveles_afectados = set()
        
        for detalle in detalles:
            rubro = detalle.get('rubro_obj')
            if rubro:
                tipos_cuenta_afectados.add(rubro.tipo)
                niveles_afectados.add(rubro.nivel)
            else:
                tipo_nuevo = detalle.get('tipo_cuenta_nuevo')
                if tipo_nuevo:
                    tipos_cuenta_afectados.add(tipo_nuevo)
                nivel_nuevo = detalle.get('nivel_rubro_nuevo', 3)
                niveles_afectados.add(nivel_nuevo)
        
        if any(nivel in ModificacionAgregadosService.NIVELES_AGREGADOS for nivel in niveles_afectados):
            return True
        
        if 'A' in tipos_cuenta_afectados and 'C' in tipos_cuenta_afectados:
            return True
        
        return False
    
    @staticmethod
    def requiere_aprobacion_confis(empresa, tipo_modificacion: str, detalles: List[Dict]) -> bool:
        """Determina si la modificación requiere aprobación del CONFIS"""
        if empresa.tipo_entidad_presupuestal != 'EICE':
            return False
        
        return ModificacionAgregadosService.afecta_agregados(tipo_modificacion, detalles)
