"""
REPOSITORIO: Configuración
Capa de acceso a datos para la gestión de configuración y parámetros.
"""
from decimal import Decimal
from typing import Any

from apps.nomina.infrastructure.models.configuracion import (
    ConfiguracionContable,
    ConfiguracionEmpresa,
    ParametrosAnuales,
)
from django.db import transaction


class ConfiguracionRepository:
    """
    Repositorio para el manejo de configuración de empresa.
    """
    
    def get_by_empresa(self, empresa_id: int) -> ConfiguracionEmpresa | None:
        """Obtiene la configuración de una empresa"""
        try:
            return ConfiguracionEmpresa.objects.get(empresa_id=empresa_id)
        except ConfiguracionEmpresa.DoesNotExist:
            return None
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> ConfiguracionEmpresa:
        """Crea una nueva configuración de empresa"""
        return ConfiguracionEmpresa.objects.create(**datos)
    
    @transaction.atomic
    def update(self, empresa_id: int, datos: dict[str, Any]) -> ConfiguracionEmpresa:
        """Actualiza la configuración de una empresa"""
        config = self.get_by_empresa(empresa_id)
        if not config:
            raise ValueError(f"Configuración para empresa {empresa_id} no encontrada")
        
        for campo, valor in datos.items():
            if hasattr(config, campo):
                setattr(config, campo, valor)
        config.save()
        
        return config
    
    @transaction.atomic
    def create_or_update(self, empresa_id: int, datos: dict[str, Any]) -> ConfiguracionEmpresa:
        """Crea o actualiza la configuración de una empresa"""
        config = self.get_by_empresa(empresa_id)
        
        if config:
            return self.update(empresa_id, datos)
        else:
            datos['empresa_id'] = empresa_id
            return self.create(datos)
    
    def exists(self, empresa_id: int) -> bool:
        """Verifica si existe configuración para una empresa"""
        return ConfiguracionEmpresa.objects.filter(empresa_id=empresa_id).exists()


class ParametrosAnualesRepository:
    """
    Repositorio para el manejo de parámetros anuales.
    """
    
    def get_by_empresa_anio(self, empresa_id: int, anio: int) -> ParametrosAnuales | None:
        """Obtiene los parámetros de un año (global, sin filtro por empresa)"""
        try:
            return ParametrosAnuales.objects.get(anio=anio)
        except ParametrosAnuales.DoesNotExist:
            return None
    
    def get_by_empresa(self, empresa_id: int) -> list[ParametrosAnuales]:
        """Obtiene todos los parámetros anuales (global)"""
        return list(ParametrosAnuales.objects.all().order_by('-anio'))
    
    def get_ultimo(self, empresa_id: int) -> ParametrosAnuales | None:
        """Obtiene los parámetros del año más reciente"""
        return ParametrosAnuales.objects.order_by('-anio').first()
    
    def get_vigente(self, empresa_id: int, anio_vigencia: int = None) -> ParametrosAnuales | None:
        """Obtiene los parámetros vigentes (del año indicado o más reciente).
        
        Args:
            empresa_id: ID de la empresa
            anio_vigencia: Año de la vigencia fiscal activa. Si es None, busca el más reciente.
        """
        if anio_vigencia is not None:
            params = self.get_by_empresa_anio(empresa_id, anio_vigencia)
            if params:
                return params
        
        # Si no hay para el año solicitado (o no se indicó), buscar el más reciente
        return self.get_ultimo(empresa_id)
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> ParametrosAnuales:
        """Crea nuevos parámetros anuales"""
        # Calcular topes derivados del SMLMV si se proporciona
        if 'smlmv' in datos:
            smlmv = Decimal(str(datos['smlmv']))
            datos.setdefault('tope_maximo_ibc', smlmv * Decimal('25'))
            datos.setdefault('tope_minimo_ibc', smlmv)
            datos.setdefault('tope_auxilio_transporte', smlmv * Decimal('2'))
        # Eliminar campos que no existen en el modelo
        campos_no_existentes = ['empresa_id', 'tope_25_smlmv', 'tope_10_smlmv']
        for campo in campos_no_existentes:
            datos.pop(campo, None)
        
        return ParametrosAnuales.objects.create(**datos)
    
    @transaction.atomic
    def update(self, empresa_id: int, anio: int, datos: dict[str, Any]) -> ParametrosAnuales:
        """Actualiza parámetros anuales"""
        params = self.get_by_empresa_anio(empresa_id, anio)
        if not params:
            raise ValueError(f"Parámetros para empresa {empresa_id} año {anio} no encontrados")
        
        for campo, valor in datos.items():
            if hasattr(params, campo):
                setattr(params, campo, valor)
        
        # Recalcular topes derivados si se actualizó SMLMV
        if 'smlmv' in datos:
            params.tope_maximo_ibc = params.smlmv * Decimal('25')
            params.tope_minimo_ibc = params.smlmv
            params.tope_auxilio_transporte = params.smlmv * Decimal('2')
        
        params.save()
        return params
    
    @transaction.atomic
    def create_or_update(
        self,
        empresa_id: int,
        anio: int,
        datos: dict[str, Any],
    ) -> ParametrosAnuales:
        """Crea o actualiza parámetros anuales"""
        params = self.get_by_empresa_anio(empresa_id, anio)
        
        if params:
            return self.update(empresa_id, anio, datos)
        else:
            datos['empresa_id'] = empresa_id
            datos['anio'] = anio
            return self.create(datos)
    
    def exists(self, empresa_id: int, anio: int) -> bool:
        """Verifica si existen parámetros para el año"""
        return ParametrosAnuales.objects.filter(
            empresa_id=empresa_id,
            anio=anio
        ).exists()
    
    def get_smlmv(self, empresa_id: int, anio: int) -> Decimal | None:
        """Obtiene el SMLMV de un año"""
        params = self.get_by_empresa_anio(empresa_id, anio)
        return params.smlmv if params else None
    
    def get_uvt(self, empresa_id: int, anio: int) -> Decimal | None:
        """Obtiene el UVT de un año"""
        params = self.get_by_empresa_anio(empresa_id, anio)
        return params.uvt if params else None
    
    def get_auxilio_transporte(self, empresa_id: int, anio: int) -> Decimal | None:
        """Obtiene el auxilio de transporte de un año"""
        params = self.get_by_empresa_anio(empresa_id, anio)
        return params.auxilio_transporte if params else None


class ConfiguracionContableRepository:
    """
    Repositorio para el manejo de configuración contable.
    """
    
    def get_by_id(self, config_id: int) -> ConfiguracionContable | None:
        """Obtiene una configuración contable por ID"""
        try:
            return ConfiguracionContable.objects.get(pk=config_id)
        except ConfiguracionContable.DoesNotExist:
            return None
    
    def get_by_empresa(self, empresa_id: int) -> list[ConfiguracionContable]:
        """Obtiene toda la configuración contable de una empresa"""
        return list(ConfiguracionContable.objects.filter(
            empresa_id=empresa_id
        ).order_by('concepto_codigo'))
    
    def get_by_concepto(self, empresa_id: int, concepto_codigo: str) -> ConfiguracionContable | None:
        """Obtiene la configuración contable de un concepto"""
        try:
            return ConfiguracionContable.objects.get(
                empresa_id=empresa_id,
                concepto_codigo=concepto_codigo
            )
        except ConfiguracionContable.DoesNotExist:
            return None
    
    def get_activas(self, empresa_id: int) -> list[ConfiguracionContable]:
        """Obtiene las configuraciones contables activas"""
        return list(ConfiguracionContable.objects.filter(
            empresa_id=empresa_id,
            activo=True
        ).order_by('concepto_codigo'))
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> ConfiguracionContable:
        """Crea una nueva configuración contable"""
        return ConfiguracionContable.objects.create(**datos)
    
    @transaction.atomic
    def create_many(self, lista_datos: list[dict[str, Any]]) -> list[ConfiguracionContable]:
        """Crea múltiples configuraciones contables"""
        configs = [ConfiguracionContable(**datos) for datos in lista_datos]
        return ConfiguracionContable.objects.bulk_create(configs)
    
    @transaction.atomic
    def update(self, config_id: int, datos: dict[str, Any]) -> ConfiguracionContable:
        """Actualiza una configuración contable"""
        config = self.get_by_id(config_id)
        if not config:
            raise ValueError(f"Configuración contable {config_id} no encontrada")
        
        for campo, valor in datos.items():
            if hasattr(config, campo):
                setattr(config, campo, valor)
        config.save()
        
        return config
    
    @transaction.atomic
    def create_or_update(
        self,
        empresa_id: int,
        concepto_codigo: str,
        datos: dict[str, Any],
    ) -> ConfiguracionContable:
        """Crea o actualiza una configuración contable"""
        config = self.get_by_concepto(empresa_id, concepto_codigo)
        
        if config:
            return self.update(config.id, datos)
        else:
            datos['empresa_id'] = empresa_id
            datos['concepto_codigo'] = concepto_codigo
            return self.create(datos)
    
    @transaction.atomic
    def delete(self, config_id: int) -> bool:
        """Elimina una configuración contable"""
        config = self.get_by_id(config_id)
        if not config:
            return False
        config.delete()
        return True
    
    def exists(self, empresa_id: int, concepto_codigo: str) -> bool:
        """Verifica si existe configuración para un concepto"""
        return ConfiguracionContable.objects.filter(
            empresa_id=empresa_id,
            concepto_codigo=concepto_codigo
        ).exists()
    
    def get_cuentas_devengados(self, empresa_id: int) -> list[ConfiguracionContable]:
        """Obtiene las configuraciones de cuentas de devengados"""
        conceptos_devengados = [
            'SUELDO', 'AUX_TRANS', 'HED', 'HEN', 'HEDD', 'HEDN',
            'RN', 'RDF', 'COM', 'BON', 'VAC',
        ]
        return list(ConfiguracionContable.objects.filter(
            empresa_id=empresa_id,
            concepto_codigo__in=conceptos_devengados,
            activo=True
        ).order_by('concepto_codigo'))
    
    def get_cuentas_deducciones(self, empresa_id: int) -> list[ConfiguracionContable]:
        """Obtiene las configuraciones de cuentas de deducciones"""
        conceptos_deducciones = [
            'SALUD', 'PENSION', 'FSP', 'RTF',
        ]
        return list(ConfiguracionContable.objects.filter(
            empresa_id=empresa_id,
            concepto_codigo__in=conceptos_deducciones,
            activo=True
        ).order_by('concepto_codigo'))
    
    def get_cuentas_aportes_empleador(self, empresa_id: int) -> list[ConfiguracionContable]:
        """Obtiene las configuraciones de cuentas de aportes del empleador"""
        conceptos_aportes = [
            'SALUD_EMP', 'PENSION_EMP', 'ARL_EMP', 'CCF', 'SENA', 'ICBF',
        ]
        return list(ConfiguracionContable.objects.filter(
            empresa_id=empresa_id,
            concepto_codigo__in=conceptos_aportes,
            activo=True
        ).order_by('concepto_codigo'))
    
    def get_cuentas_provisiones(self, empresa_id: int) -> list[ConfiguracionContable]:
        """Obtiene las configuraciones de cuentas de provisiones"""
        conceptos_provisiones = [
            'PROV_CESANTIAS', 'PROV_INT_CESANTIAS', 'PROV_PRIMA_NAV',
            'PROV_PRIMA_SER', 'PROV_VACACIONES',
        ]
        return list(ConfiguracionContable.objects.filter(
            empresa_id=empresa_id,
            concepto_codigo__in=conceptos_provisiones,
            activo=True
        ).order_by('concepto_codigo'))
