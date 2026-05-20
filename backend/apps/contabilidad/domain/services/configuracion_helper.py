"""
Servicio Helper para Configuración Contable
Proporciona acceso fácil a las cuentas configuradas
"""

from apps.contabilidad.infrastructure.models import ConfiguracionContable
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class ConfiguracionContableHelper:
    """
    Helper para acceder a la configuración contable de manera segura
    """
    
    @staticmethod
    def obtener_cuenta_banco(empresa):
        """
        Obtiene la cuenta de banco configurada para la empresa
        Si no existe configuración, intenta usar una cuenta por defecto
        """
        config = ConfiguracionContable.obtener_o_crear(empresa)
        
        if config.cuenta_banco_defecto:
            return config.cuenta_banco_defecto
        
        # Fallback: buscar cuenta de banco genérica
        try:
            return CatalogoContable.objects.filter(
                codigo__startswith='1110',
                tipo_entidad=empresa.tipo
            ).first()
        except:
            raise ValueError(
                "No se ha configurado la cuenta de banco por defecto. "
                "Por favor configure en Administración > Configuración Contable"
            )
    
    @staticmethod
    def obtener_cuenta_caja(empresa):
        """
        Obtiene la cuenta de caja configurada para la empresa
        """
        config = ConfiguracionContable.obtener_o_crear(empresa)
        
        if config.cuenta_caja_defecto:
            return config.cuenta_caja_defecto
        
        # Fallback
        try:
            return CatalogoContable.objects.filter(
                codigo__startswith='1105',
                tipo_entidad=empresa.tipo
            ).first()
        except:
            raise ValueError("No se ha configurado la cuenta de caja por defecto")
    
    @staticmethod
    def obtener_cuentas_nomina(empresa):
        """
        Obtiene las cuentas de nómina configuradas
        Returns: dict con las cuentas necesarias
        """
        config = ConfiguracionContable.obtener_o_crear(empresa)
        
        return {
            'gasto_salarios': config.cuenta_gasto_salarios,
            'gasto_prestaciones': config.cuenta_gasto_prestaciones,
            'pasivo_salarios': config.cuenta_pasivo_salarios,
            'pasivo_prestaciones': config.cuenta_pasivo_prestaciones
        }
    
    @staticmethod
    def obtener_cuenta_depreciacion(empresa):
        """
        Obtiene la cuenta de gasto por depreciación
        """
        config = ConfiguracionContable.obtener_o_crear(empresa)
        
        if config.cuenta_gasto_depreciacion:
            return config.cuenta_gasto_depreciacion
        
        raise ValueError("No se ha configurado la cuenta de gasto por depreciación")
    
    @staticmethod
    def obtener_cuentas_provision(empresa):
        """
        Obtiene las cuentas de provisión de cartera
        """
        config = ConfiguracionContable.obtener_o_crear(empresa)
        
        return {
            'gasto_provision': config.cuenta_gasto_provision_incobrables,
            'provision_cartera': config.cuenta_provision_cartera,
            'porcentaje': config.porcentaje_provision_cartera,
            'dias_vencida': config.dias_cartera_vencida
        }
    
    @staticmethod
    def validar_configuracion_minima(empresa):
        """
        Valida que la configuración mínima esté completa
        Returns: (bool, list[str]) - (es_valida, lista_errores)
        """
        config = ConfiguracionContable.obtener_o_crear(empresa)
        return config.validar_configuracion_completa()
