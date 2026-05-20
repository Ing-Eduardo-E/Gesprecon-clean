"""
CASOS DE USO: Configuración de Empresa y Parámetros
Réplica de: temp_nomina_repo/server/routers.ts -> configuracion

Gestión de configuración de la empresa y parámetros anuales de nómina.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.configuracion import (
    ConfiguracionContable,
    ConfiguracionEmpresa,
)
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from django.core.exceptions import ValidationError
from django.db import transaction

# ============================================
# CONFIGURACIÓN DE EMPRESA
# ============================================

@dataclass
class ConfiguracionEmpresaDTO:
    """DTO para crear/actualizar configuración de empresa"""
    nombre: str
    nit: str
    direccion: str | None = None
    telefono: str | None = None
    email: str | None = None
    representante_legal: str | None = None
    ciudad: str | None = None
    departamento: str | None = None
    codigo_arl: str | None = None
    clase_riesgo: int | None = None
    codigo_ccf: str | None = None
    # Parámetros de nómina
    periodicidad_pago: str = 'mensual'
    dia_pago: int = 30
    aplica_auxilio_transporte: bool = True
    tope_auxilio_transporte_smlmv: Decimal = Decimal('2')
    # Configuración de retención
    aplica_retencion_fuente: bool = True
    metodo_retencion: str = 'procedimiento_1'


class ObtenerConfiguracionEmpresaUseCase:
    """
    Obtener la configuración actual de la empresa.
    Replica: configuracion.get del repositorio original.
    """
    
    def __init__(self, empresa_id: int):
        self.empresa_id = empresa_id
    
    def ejecutar(self) -> dict | None:
        """Obtiene la configuración de la empresa"""
        try:
            config = ConfiguracionEmpresa.objects.get(empresa_id=self.empresa_id)
            return {
                'id': config.id,
                'empresa_id': config.empresa_id,
                'nombre': config.nombre,
                'nit': config.nit,
                'direccion': config.direccion,
                'telefono': config.telefono,
                'email': config.email,
                'representante_legal': config.representante_legal,
                'ciudad': config.ciudad,
                'departamento': config.departamento,
                'codigo_arl': config.codigo_arl,
                'clase_riesgo': config.clase_riesgo,
                'codigo_ccf': config.codigo_ccf,
                'periodicidad_pago': config.periodicidad_pago,
                'dia_pago': config.dia_pago,
                'aplica_auxilio_transporte': config.aplica_auxilio_transporte,
                'tope_auxilio_transporte_smlmv': m2(config.tope_auxilio_transporte_smlmv),
                'aplica_retencion_fuente': config.aplica_retencion_fuente,
                'metodo_retencion': config.metodo_retencion,
            }
        except ConfiguracionEmpresa.DoesNotExist:
            return None


class CrearConfiguracionEmpresaUseCase:
    """
    Crear configuración de empresa.
    Replica: configuracion.create del repositorio original.
    """
    
    def __init__(self, empresa_id: int, dto: ConfiguracionEmpresaDTO, usuario_id: int | None = None):
        self.empresa_id = empresa_id
        self.dto = dto
        self.usuario_id = usuario_id
    
    def _validar_configuracion_no_existe(self):
        """Valida que no exista ya una configuración"""
        if ConfiguracionEmpresa.objects.filter(empresa_id=self.empresa_id).exists():
            raise ValidationError("Ya existe una configuración para esta empresa")
    
    @transaction.atomic
    def ejecutar(self) -> ConfiguracionEmpresa:
        """Crea la configuración"""
        self._validar_configuracion_no_existe()
        
        config = ConfiguracionEmpresa.objects.create(
            empresa_id=self.empresa_id,
            nombre=self.dto.nombre,
            nit=self.dto.nit,
            direccion=self.dto.direccion,
            telefono=self.dto.telefono,
            email=self.dto.email,
            representante_legal=self.dto.representante_legal,
            ciudad=self.dto.ciudad,
            departamento=self.dto.departamento,
            codigo_arl=self.dto.codigo_arl,
            clase_riesgo=self.dto.clase_riesgo,
            codigo_ccf=self.dto.codigo_ccf,
            periodicidad_pago=self.dto.periodicidad_pago,
            dia_pago=self.dto.dia_pago,
            aplica_auxilio_transporte=self.dto.aplica_auxilio_transporte,
            tope_auxilio_transporte_smlmv=self.dto.tope_auxilio_transporte_smlmv,
            aplica_retencion_fuente=self.dto.aplica_retencion_fuente,
            metodo_retencion=self.dto.metodo_retencion,
        )
        
        return config


class ActualizarConfiguracionEmpresaUseCase:
    """
    Actualizar configuración de empresa.
    Replica: configuracion.update del repositorio original.
    """
    
    def __init__(self, empresa_id: int, datos: dict[str, Any], usuario_id: int | None = None):
        self.empresa_id = empresa_id
        self.datos = datos
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> ConfiguracionEmpresa:
        """Actualiza la configuración"""
        try:
            config = ConfiguracionEmpresa.objects.get(empresa_id=self.empresa_id)
        except ConfiguracionEmpresa.DoesNotExist:
            raise ValidationError("No existe configuración para esta empresa")
        
        campos_actualizables = [
            'nombre', 'nit', 'direccion', 'telefono', 'email',
            'representante_legal', 'ciudad', 'departamento',
            'codigo_arl', 'clase_riesgo', 'codigo_ccf',
            'periodicidad_pago', 'dia_pago',
            'aplica_auxilio_transporte', 'tope_auxilio_transporte_smlmv',
            'aplica_retencion_fuente', 'metodo_retencion',
        ]
        
        for campo in campos_actualizables:
            if campo in self.datos:
                setattr(config, campo, self.datos[campo])
        
        config.save()
        return config


# ============================================
# PARÁMETROS DE NÓMINA (por empresa + vigencia)
# ============================================

@dataclass
class ParametrosAnualesDTO:
    """DTO para crear/actualizar parámetros de nómina por empresa y vigencia."""
    vigencia_id: int
    salario_minimo_mensual: Decimal
    auxilio_transporte_valor: Decimal
    uvt: Decimal
    subsidio_alimentacion_valor: Decimal = Decimal('0')
    auxilio_conectividad_valor: Decimal = Decimal('0')
    umbral_bonificacion_servicios: Decimal = Decimal('0')
    # Tasas seguridad social (empleado)
    tasa_salud_empleado: Decimal = Decimal('4.000')
    tasa_pension_empleado: Decimal = Decimal('4.000')
    # Tasas seguridad social (empleador) y parafiscales
    tasa_salud_empleador: Decimal = Decimal('8.500')
    tasa_pension_empleador: Decimal = Decimal('12.000')
    tasa_caja_compensacion: Decimal = Decimal('4.000')
    tasa_icbf: Decimal = Decimal('3.000')
    tasa_sena: Decimal = Decimal('2.000')
    tasa_esap: Decimal = Decimal('1.000')
    tasa_ministerio_educacion: Decimal = Decimal('0.500')
    # Prestaciones
    tasa_intereses_cesantias: Decimal = Decimal('12.000')
    porcentaje_bonificacion_bajo: Decimal = Decimal('50.00')
    porcentaje_bonificacion_alto: Decimal = Decimal('35.00')


class ObtenerParametrosAnualesUseCase:
    """Obtener parámetros de nómina para una empresa y año específico."""

    def __init__(self, empresa_id: int, anio: int):
        self.empresa_id = empresa_id
        self.anio = anio

    def ejecutar(self) -> dict | None:
        from apps.comun.models import Empresa, VigenciaFiscal
        try:
            empresa = Empresa.objects.get(pk=self.empresa_id)
        except Empresa.DoesNotExist:
            return None
        vigencia = VigenciaFiscal.objects.filter(empresa=empresa, anio=self.anio).first()
        if not vigencia:
            return None
        params = ParametroNomina.objects.filter(empresa=empresa, vigencia=vigencia).first()
        if not params:
            return None
        return {
            'id': params.id,
            'vigencia_id': vigencia.id,
            'anio': self.anio,
            'salario_minimo_mensual': m2(params.salario_minimo_mensual),
            'auxilio_transporte_valor': m2(params.auxilio_transporte_valor),
            'subsidio_alimentacion_valor': m2(params.subsidio_alimentacion_valor or 0),
            'auxilio_conectividad_valor': m2(params.auxilio_conectividad_valor or 0),
            'uvt': m2(params.uvt),
            'umbral_bonificacion_servicios': m2(params.umbral_bonificacion_servicios or 0),
            'tope_auxilio_transporte': m2(params.tope_auxilio_transporte),
            'tope_maximo_ibc': m2(params.tope_maximo_ibc),
            'tope_minimo_ibc': m2(params.tope_minimo_ibc),
            'tasa_salud_empleado': m2(params.tasa_salud_empleado),
            'tasa_pension_empleado': m2(params.tasa_pension_empleado),
            'tasa_salud_empleador': m2(params.tasa_salud_empleador),
            'tasa_pension_empleador': m2(params.tasa_pension_empleador),
            'tasa_caja_compensacion': m2(params.tasa_caja_compensacion),
            'tasa_icbf': m2(params.tasa_icbf),
            'tasa_sena': m2(params.tasa_sena),
            'tasa_esap': m2(params.tasa_esap),
            'tasa_ministerio_educacion': m2(params.tasa_ministerio_educacion),
            'tasa_intereses_cesantias': m2(params.tasa_intereses_cesantias),
            'porcentaje_bonificacion_bajo': m2(params.porcentaje_bonificacion_bajo),
            'porcentaje_bonificacion_alto': m2(params.porcentaje_bonificacion_alto),
        }


class ObtenerParametrosAnualesActualesUseCase:
    """Obtener parámetros de nómina de la vigencia activa para la empresa."""

    def __init__(self, empresa_id: int, anio_vigencia: int = None):
        self.empresa_id = empresa_id
        self.anio_vigencia = anio_vigencia

    def ejecutar(self) -> dict | None:
        if self.anio_vigencia is None:
            # Si no se proporcionó vigencia, buscar la vigencia ABIERTA de la empresa
            from apps.comun.models import VigenciaFiscal
            vigencia = VigenciaFiscal.objects.filter(
                empresa_id=self.empresa_id, estado='ABIERTA'
            ).order_by('-anio').first()
            anio = vigencia.anio if vigencia else None
        else:
            anio = self.anio_vigencia
        if anio is None:
            return None
        return ObtenerParametrosAnualesUseCase(self.empresa_id, anio).ejecutar()


class CrearParametrosAnualesUseCase:
    """Crear parámetros de nómina para una empresa y vigencia (empresa debe crearlos explícitamente)."""

    def __init__(self, empresa_id: int, dto: ParametrosAnualesDTO, usuario_id: int | None = None):
        self.empresa_id = empresa_id
        self.dto = dto
        self.usuario_id = usuario_id

    @transaction.atomic
    def ejecutar(self) -> ParametroNomina:
        from apps.comun.models import Empresa, VigenciaFiscal
        empresa = Empresa.objects.get(pk=self.empresa_id)
        vigencia = VigenciaFiscal.objects.get(pk=self.dto.vigencia_id)
        if vigencia.empresa_id != empresa.pk:
            raise ValidationError("La vigencia no pertenece a esta empresa.")
        if ParametroNomina.objects.filter(empresa=empresa, vigencia=vigencia).exists():
            raise ValidationError(
                f"Ya existen parámetros de nómina para la vigencia {vigencia.anio}."
            )
        params = ParametroNomina.objects.create(
            empresa=empresa,
            vigencia=vigencia,
            salario_minimo_mensual=self.dto.salario_minimo_mensual,
            auxilio_transporte_valor=self.dto.auxilio_transporte_valor,
            subsidio_alimentacion_valor=self.dto.subsidio_alimentacion_valor,
            auxilio_conectividad_valor=self.dto.auxilio_conectividad_valor,
            uvt=self.dto.uvt,
            umbral_bonificacion_servicios=self.dto.umbral_bonificacion_servicios,
            tasa_salud_empleado=self.dto.tasa_salud_empleado,
            tasa_pension_empleado=self.dto.tasa_pension_empleado,
            tasa_salud_empleador=self.dto.tasa_salud_empleador,
            tasa_pension_empleador=self.dto.tasa_pension_empleador,
            tasa_caja_compensacion=self.dto.tasa_caja_compensacion,
            tasa_icbf=self.dto.tasa_icbf,
            tasa_sena=self.dto.tasa_sena,
            tasa_esap=self.dto.tasa_esap,
            tasa_ministerio_educacion=self.dto.tasa_ministerio_educacion,
            tasa_intereses_cesantias=self.dto.tasa_intereses_cesantias,
            porcentaje_bonificacion_bajo=self.dto.porcentaje_bonificacion_bajo,
            porcentaje_bonificacion_alto=self.dto.porcentaje_bonificacion_alto,
        )
        return params


class ActualizarParametrosAnualesUseCase:
    """Actualizar parámetros de nómina existentes para una empresa y vigencia."""

    def __init__(self, empresa_id: int, anio: int, datos: dict[str, Any], usuario_id: int | None = None):
        self.empresa_id = empresa_id
        self.anio = anio
        self.datos = datos
        self.usuario_id = usuario_id

    @transaction.atomic
    def ejecutar(self) -> ParametroNomina:
        from apps.comun.models import Empresa, VigenciaFiscal
        empresa = Empresa.objects.get(pk=self.empresa_id)
        vigencia = VigenciaFiscal.objects.filter(empresa=empresa, anio=self.anio).first()
        if not vigencia:
            raise ValidationError(f"No existe vigencia fiscal {self.anio} para esta empresa.")
        params = ParametroNomina.objects.filter(empresa=empresa, vigencia=vigencia).first()
        if not params:
            raise ValidationError(
                f"No existen parámetros de nómina para la vigencia {self.anio}. "
                "Créelos primero desde Configuración → Parámetros de Nómina."
            )

        campos_actualizables = [
            'salario_minimo_mensual', 'auxilio_transporte_valor', 'subsidio_alimentacion_valor',
            'auxilio_conectividad_valor', 'uvt', 'umbral_bonificacion_servicios',
            'tasa_salud_empleado', 'tasa_pension_empleado',
            'tasa_salud_empleador', 'tasa_pension_empleador',
            'tasa_caja_compensacion', 'tasa_icbf', 'tasa_sena',
            'tasa_esap', 'tasa_ministerio_educacion',
            'tasa_intereses_cesantias', 'porcentaje_bonificacion_bajo', 'porcentaje_bonificacion_alto',
        ]
        for campo in campos_actualizables:
            if campo in self.datos:
                setattr(params, campo, self.datos[campo])

        params.save()
        return params


# ============================================
# CONFIGURACIÓN CONTABLE
# ============================================

class ObtenerConfiguracionContableUseCase:
    """
    Obtener configuración contable de nómina.
    Replica: configuracion.getContable del repositorio original.
    """
    
    def __init__(self, empresa_id: int):
        self.empresa_id = empresa_id
    
    def ejecutar(self) -> list[dict]:
        """Obtiene la configuración contable"""
        configs = ConfiguracionContable.objects.filter(empresa_id=self.empresa_id)
        return [
            {
                'id': c.id,
                'concepto_codigo': c.concepto_codigo,
                'concepto_nombre': c.concepto_nombre,
                'cuenta_debito': c.cuenta_debito,
                'cuenta_credito': c.cuenta_credito,
                'centro_costo': c.centro_costo,
                'descripcion': c.descripcion,
                'activo': c.activo,
            }
            for c in configs
        ]


class CrearConfiguracionContableUseCase:
    """
    Crear una nueva configuración contable.
    """
    
    def __init__(self, empresa_id: int, datos: dict[str, Any], usuario_id: int | None = None):
        self.empresa_id = empresa_id
        self.datos = datos
        self.usuario_id = usuario_id
    
    def _validar_concepto_unico(self):
        """Valida que no exista configuración para el concepto"""
        concepto_codigo = self.datos.get('concepto_codigo')
        if ConfiguracionContable.objects.filter(empresa_id=self.empresa_id, concepto_codigo=concepto_codigo).exists():
            raise ValidationError(f"Ya existe configuración contable para el concepto '{concepto_codigo}'")
    
    @transaction.atomic
    def ejecutar(self) -> ConfiguracionContable:
        """Crea la configuración contable"""
        self._validar_concepto_unico()
        
        config = ConfiguracionContable.objects.create(
            empresa_id=self.empresa_id,
            concepto_codigo=self.datos['concepto_codigo'],
            concepto_nombre=self.datos.get('concepto_nombre', ''),
            cuenta_debito=self.datos.get('cuenta_debito', ''),
            cuenta_credito=self.datos.get('cuenta_credito', ''),
            centro_costo=self.datos.get('centro_costo', ''),
            descripcion=self.datos.get('descripcion', ''),
            activo=self.datos.get('activo', True),
        )
        
        return config


class ActualizarConfiguracionContableUseCase:
    """
    Actualizar una configuración contable existente.
    """
    
    def __init__(self, config_id: int, datos: dict[str, Any], usuario_id: int | None = None):
        self.config_id = config_id
        self.datos = datos
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> ConfiguracionContable:
        """Actualiza la configuración contable"""
        try:
            config = ConfiguracionContable.objects.get(pk=self.config_id)
        except ConfiguracionContable.DoesNotExist:
            raise ValidationError("Configuración contable no encontrada")
        
        campos_actualizables = [
            'concepto_nombre', 'cuenta_debito', 'cuenta_credito',
            'centro_costo', 'descripcion', 'activo',
        ]
        
        for campo in campos_actualizables:
            if campo in self.datos:
                setattr(config, campo, self.datos[campo])
        
        config.save()
        return config


class SeedConfiguracionContableUseCase:
    """
    Crear configuración contable predefinida.
    """
    
    CONFIGURACIONES_BASE = [
        # Devengados
        {'concepto_codigo': 'SUELDO', 'concepto_nombre': 'Sueldo Básico', 'cuenta_debito': '510506', 'cuenta_credito': '250501'},
        {'concepto_codigo': 'AUX_TRANS', 'concepto_nombre': 'Auxilio Transporte', 'cuenta_debito': '510527', 'cuenta_credito': '250501'},
        {'concepto_codigo': 'HED', 'concepto_nombre': 'Horas Extras Diurnas', 'cuenta_debito': '510515', 'cuenta_credito': '250501'},
        {'concepto_codigo': 'HEN', 'concepto_nombre': 'Horas Extras Nocturnas', 'cuenta_debito': '510515', 'cuenta_credito': '250501'},
        {'concepto_codigo': 'VAC', 'concepto_nombre': 'Vacaciones', 'cuenta_debito': '510518', 'cuenta_credito': '250501'},
        # Deducciones - Seguridad Social
        {'concepto_codigo': 'SALUD', 'concepto_nombre': 'Aporte Salud', 'cuenta_debito': '250501', 'cuenta_credito': '237005'},
        {'concepto_codigo': 'PENSION', 'concepto_nombre': 'Aporte Pensión', 'cuenta_debito': '250501', 'cuenta_credito': '238030'},
        {'concepto_codigo': 'FSP', 'concepto_nombre': 'Fondo Solidaridad', 'cuenta_debito': '250501', 'cuenta_credito': '238035'},
        # Aportes Empleador
        {'concepto_codigo': 'SALUD_EMP', 'concepto_nombre': 'Salud Empleador', 'cuenta_debito': '510569', 'cuenta_credito': '237005'},
        {'concepto_codigo': 'PENSION_EMP', 'concepto_nombre': 'Pensión Empleador', 'cuenta_debito': '510570', 'cuenta_credito': '238030'},
        {'concepto_codigo': 'ARL_EMP', 'concepto_nombre': 'ARL', 'cuenta_debito': '510568', 'cuenta_credito': '237006'},
        {'concepto_codigo': 'CCF', 'concepto_nombre': 'Caja Compensación', 'cuenta_debito': '510572', 'cuenta_credito': '237010'},
        {'concepto_codigo': 'SENA', 'concepto_nombre': 'SENA', 'cuenta_debito': '510575', 'cuenta_credito': '240102'},
        {'concepto_codigo': 'ICBF', 'concepto_nombre': 'ICBF', 'cuenta_debito': '510578', 'cuenta_credito': '240101'},
        # Provisiones
        {'concepto_codigo': 'PROV_CESANTIAS', 'concepto_nombre': 'Provisión Cesantías', 'cuenta_debito': '510530', 'cuenta_credito': '261005'},
        {'concepto_codigo': 'PROV_INT_CESANTIAS', 'concepto_nombre': 'Provisión Int. Cesantías', 'cuenta_debito': '510533', 'cuenta_credito': '261010'},
        {'concepto_codigo': 'PROV_PRIMA_NAV', 'concepto_nombre': 'Provisión Prima Navidad', 'cuenta_debito': '510539', 'cuenta_credito': '261015'},
        {'concepto_codigo': 'PROV_PRIMA_SER', 'concepto_nombre': 'Provisión Prima Servicios', 'cuenta_debito': '510536', 'cuenta_credito': '261020'},
        {'concepto_codigo': 'PROV_VACACIONES', 'concepto_nombre': 'Provisión Vacaciones', 'cuenta_debito': '510521', 'cuenta_credito': '261025'},
    ]
    
    def __init__(self, empresa_id: int, usuario_id: int | None = None):
        self.empresa_id = empresa_id
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> dict:
        """Crea las configuraciones contables predefinidas"""
        contador = 0
        
        for config_data in self.CONFIGURACIONES_BASE:
            _, created = ConfiguracionContable.objects.get_or_create(
                empresa_id=self.empresa_id,
                concepto_codigo=config_data['concepto_codigo'],
                defaults={
                    'concepto_nombre': config_data['concepto_nombre'],
                    'cuenta_debito': config_data['cuenta_debito'],
                    'cuenta_credito': config_data['cuenta_credito'],
                    'centro_costo': '',
                    'descripcion': '',
                    'activo': True,
                }
            )
            if created:
                contador += 1
        
        return {'configuraciones_creadas': contador}
