"""
SERVICIO DE APLICACIÓN: Nómina
Fachada que expone los casos de uso del módulo de nómina.

Este servicio actúa como punto de entrada principal para todas las
operaciones de nómina, encapsulando los casos de uso individuales.
"""
from datetime import date
from decimal import Decimal
from typing import Any

from apps.nomina.application.use_cases import (
    ActualizarConfiguracionContableUseCase,
    ActualizarConfiguracionEmpresaUseCase,
    ActualizarEmpleadoUseCase,
    ActualizarNovedadUseCase,
    ActualizarParametrosAnualesUseCase,
    AplicarRetroactivoUseCase,
    AprobarPeriodoUseCase,
    AprobarSimulacionRetroactivoUseCase,
    CalcularCesantiasUseCase,
    # Nómina
    CalcularNominaUseCase,
    CalcularPrimaNavidadUseCase,
    CalcularPrimaServiciosUseCase,
    # Prestaciones
    CalcularVacacionesUseCase,
    CancelarSimulacionRetroactivoUseCase,
    CerrarPeriodoUseCase,
    ConfiguracionEmpresaDTO,
    ConsignarCesantiasUseCase,
    CrearConfiguracionContableUseCase,
    CrearConfiguracionEmpresaUseCase,
    # Empleados
    CrearEmpleadoUseCase,
    CrearNovedadMasivaUseCase,
    # Novedades
    CrearNovedadUseCase,
    CrearParametrosAnualesUseCase,
    # Períodos
    CrearPeriodoUseCase,
    # Retroactivos
    CrearSimulacionRetroactivoUseCase,
    EjecutarSimulacionRetroactivoUseCase,
    EliminarNovedadUseCase,
    GenerarArchivoAsopagosUseCase,
    GenerarArchivoBancarioUseCase,
    GenerarArchivoPILAUseCase,
    # Reportes
    GenerarDesprendibleUseCase,
    GenerarReporteEmpleadosExcelUseCase,
    GenerarReporteResumenUseCase,
    GuardarCalculoPrestacionUseCase,
    ListarSimulacionesRetroactivoUseCase,
    MarcarPagadoUseCase,
    NovedadDTO,
    ObtenerARLUseCase,
    ObtenerBancosUseCase,
    ObtenerCajasCompensacionUseCase,
    ObtenerCalculosPrestacionesUseCase,
    ObtenerConfiguracionContableUseCase,
    # Configuración
    ObtenerConfiguracionEmpresaUseCase,
    ObtenerEmpleadosUseCase,
    ObtenerEmpleadoUseCase,
    # Catálogos
    ObtenerEPSUseCase,
    ObtenerFondosCesantiasUseCase,
    ObtenerFondosPensionUseCase,
    ObtenerHistoricoCargosUseCase,
    ObtenerHistoricoSalariosUseCase,
    ObtenerNominasEmpleadosUseCase,
    ObtenerNovedadesPorEmpleadoUseCase,
    ObtenerNovedadesPorPeriodoUseCase,
    ObtenerParametrosAnualesActualesUseCase,
    ObtenerParametrosAnualesUseCase,
    ObtenerPeriodosUseCase,
    ObtenerPeriodoUseCase,
    ObtenerSimulacionRetroactivoUseCase,
    ParametrosAnualesDTO,
    RecalcularPeriodoUseCase,
    RegistrarCambioCargoUseCase,
    RegistrarCambioSalarioUseCase,
    RetirarEmpleadoUseCase,
    SeedCatalogosUseCase,
    SeedConfiguracionContableUseCase,
)
from django.core.exceptions import ValidationError
from django.db import transaction


class NominaService:
    """
    Servicio de aplicación para el módulo de nómina.
    Encapsula todos los casos de uso y proporciona una API unificada.
    """
    
    def __init__(self, empresa_id: int, usuario_id: int | None = None):
        self.empresa_id = empresa_id
        self.usuario_id = usuario_id
    
    # ========================================
    # CÁLCULO DE NÓMINA
    # ========================================
    
    def calcular_nomina(self, periodo_id: int) -> dict:
        """Calcula la nómina completa de un período.

        La fecha de expedición para documentos presupuestales se toma de
        ``PeriodoNomina.fecha_expedicion_documentos`` (establecida al crear
        el período).
        """
        use_case = CalcularNominaUseCase(
            periodo_id=periodo_id,
            usuario_id=self.usuario_id,
        )
        return use_case.ejecutar()
    
    # ========================================
    # GESTIÓN DE PERÍODOS
    # ========================================
    
    def crear_periodo(self, anio: int, mes: int, tipo: str = 'mensual',
                      quincena: int | None = None, fecha_inicio: date | None = None,
                      fecha_fin: date | None = None) -> Any:
        """Crea un nuevo período de nómina"""
        use_case = CrearPeriodoUseCase(
            empresa_id=self.empresa_id,
            anio=anio,
            mes=mes,
            tipo=tipo,
            quincena=quincena,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            usuario_id=self.usuario_id
        )
        return use_case.ejecutar()
    
    def obtener_periodos(self, anio: int | None = None, estado: str | None = None) -> list[dict]:
        """Obtiene los períodos de nómina"""
        use_case = ObtenerPeriodosUseCase(
            empresa_id=self.empresa_id,
            anio=anio,
            estado=estado
        )
        return use_case.ejecutar()
    
    def obtener_periodo(self, periodo_id: int) -> dict | None:
        """Obtiene un período específico"""
        use_case = ObtenerPeriodoUseCase(periodo_id)
        return use_case.ejecutar()
    
    def aprobar_periodo(self, periodo_id: int, rp_global_id: int | None = None) -> Any:
        """Aprueba un período creando la OP correspondiente contra el RP Global."""
        use_case = AprobarPeriodoUseCase(
            periodo_id=periodo_id,
            usuario_id=self.usuario_id,
            rp_global_id=rp_global_id,
        )
        return use_case.ejecutar()
    
    def recalcular_periodo(self, periodo_id: int) -> dict:
        """Recalcula un período existente"""
        use_case = RecalcularPeriodoUseCase(
            periodo_id=periodo_id,
            usuario_id=self.usuario_id
        )
        return use_case.ejecutar()
    
    def cerrar_periodo(self, periodo_id: int, observaciones: str = '') -> Any:
        """Cierra un período definitivamente"""
        use_case = CerrarPeriodoUseCase(periodo_id, self.usuario_id, observaciones=observaciones)
        return use_case.ejecutar()
    
    def marcar_pagado(self, periodo_id: int, fecha_pago: date | None = None) -> Any:
        """Marca un período como pagado"""
        use_case = MarcarPagadoUseCase(periodo_id, fecha_pago, self.usuario_id)
        return use_case.ejecutar()
    
    def obtener_nominas_empleados(self, periodo_id: int) -> list[dict]:
        """Obtiene las nóminas de los empleados de un período"""
        use_case = ObtenerNominasEmpleadosUseCase(periodo_id)
        return use_case.ejecutar()
    
    def anular_periodo(self, periodo_id: int, motivo: str) -> Any:
        """Anula un período de nómina"""
        raise NotImplementedError("AnularPeriodoUseCase pendiente de implementación")
    
    # ========================================
    # GESTIÓN DE EMPLEADOS
    # ========================================
    
    def crear_empleado(self, datos: dict) -> Any:
        """Crea un nuevo empleado"""
        use_case = CrearEmpleadoUseCase(
            empresa_id=self.empresa_id,
            datos=datos,
            usuario_id=self.usuario_id
        )
        return use_case.ejecutar()
    
    def actualizar_empleado(self, empleado_id: int, datos: dict) -> Any:
        """Actualiza los datos de un empleado"""
        use_case = ActualizarEmpleadoUseCase(empleado_id, datos, self.usuario_id)
        return use_case.ejecutar()
    
    def obtener_empleado(self, empleado_id: int) -> dict | None:
        """Obtiene un empleado específico"""
        use_case = ObtenerEmpleadoUseCase(empleado_id)
        return use_case.ejecutar()
    
    def obtener_empleados(self, solo_activos: bool = True, cargo: str | None = None,
                          dependencia: str | None = None) -> list[dict]:
        """Obtiene los empleados de la empresa"""
        use_case = ObtenerEmpleadosUseCase(
            empresa_id=self.empresa_id,
            solo_activos=solo_activos,
            cargo=cargo,
            dependencia=dependencia
        )
        return use_case.ejecutar()
    
    def registrar_cambio_salario(self, empleado_id: int, nuevo_salario: Decimal,
                                  fecha_efectiva: date, motivo: str) -> Any:
        """Registra un cambio de salario"""
        use_case = RegistrarCambioSalarioUseCase(
            empleado_id=empleado_id,
            nuevo_salario=nuevo_salario,
            fecha_cambio=fecha_efectiva,
            motivo=motivo,
            usuario_id=self.usuario_id
        )
        return use_case.ejecutar()
    
    def registrar_cambio_cargo(self, empleado_id: int, nuevo_cargo: str,
                                fecha_efectiva: date, motivo: str | None = None,
                                nueva_dependencia: str | None = None) -> Any:
        """Registra un cambio de cargo"""
        use_case = RegistrarCambioCargoUseCase(
            empleado_id=empleado_id,
            nuevo_cargo=nuevo_cargo,
            fecha_cambio=fecha_efectiva,
            motivo=motivo or 'Cambio de cargo',
            usuario_id=self.usuario_id
        )
        return use_case.ejecutar()
    
    def obtener_historico_salarios(self, empleado_id: int) -> list[dict]:
        """Obtiene el histórico de salarios de un empleado"""
        use_case = ObtenerHistoricoSalariosUseCase(empleado_id)
        return use_case.ejecutar()
    
    def obtener_historico_cargos(self, empleado_id: int) -> list[dict]:
        """Obtiene el histórico de cargos de un empleado"""
        use_case = ObtenerHistoricoCargosUseCase(empleado_id)
        return use_case.ejecutar()
    
    def retirar_empleado(self, empleado_id: int, fecha_retiro: date,
                          tipo_retiro: str, motivo: str | None = None) -> Any:
        """Retira un empleado"""
        use_case = RetirarEmpleadoUseCase(
            empleado_id=empleado_id,
            fecha_retiro=fecha_retiro,
            tipo_retiro=tipo_retiro,
            motivo=motivo,
            usuario_id=self.usuario_id
        )
        return use_case.ejecutar()
    
    def reactivar_empleado(self, empleado_id: int) -> Any:
        """Reactiva un empleado retirado"""
        raise NotImplementedError("ReactivarEmpleadoUseCase pendiente de implementación")
    
    # ========================================
    # GESTIÓN DE NOVEDADES
    # ========================================
    
    def crear_novedad(self, dto: NovedadDTO) -> Any:
        """Crea una nueva novedad"""
        use_case = CrearNovedadUseCase(dto, self.usuario_id)
        return use_case.ejecutar()
    
    def actualizar_novedad(self, novedad_id: int, datos: dict) -> Any:
        """Actualiza una novedad existente"""
        use_case = ActualizarNovedadUseCase(novedad_id, datos, self.usuario_id)
        return use_case.ejecutar()
    
    def eliminar_novedad(self, novedad_id: int) -> bool:
        """Elimina una novedad"""
        use_case = EliminarNovedadUseCase(novedad_id, self.usuario_id)
        return use_case.ejecutar()
    
    def obtener_novedad(self, novedad_id: int) -> dict | None:
        """Obtiene una novedad específica"""
        raise NotImplementedError("ObtenerNovedadUseCase pendiente de implementación")
    
    def obtener_novedades_empleado(self, empleado_id: int, periodo_id: int | None = None,
                                    tipo: str | None = None) -> list[dict]:
        """Obtiene las novedades de un empleado"""
        use_case = ObtenerNovedadesPorEmpleadoUseCase(
            empleado_id=empleado_id,
            periodo_id=periodo_id,
            tipo=tipo
        )
        return use_case.ejecutar()
    
    def obtener_novedades_periodo(self, periodo_id: int, tipo: str | None = None,
                                   estado: str | None = None) -> list[dict]:
        """Obtiene las novedades de un período"""
        use_case = ObtenerNovedadesPorPeriodoUseCase(
            periodo_id=periodo_id,
            tipo=tipo,
            estado=estado
        )
        return use_case.ejecutar()
    
    def crear_novedad_masiva(self, dtos: list[NovedadDTO]) -> dict:
        """Crea múltiples novedades"""
        use_case = CrearNovedadMasivaUseCase(dtos, self.usuario_id)
        return use_case.ejecutar()
    
    def aprobar_novedad(self, novedad_id: int) -> Any:
        """Aprueba una novedad"""
        raise NotImplementedError("AprobarNovedadUseCase pendiente de implementación")

    def rechazar_novedad(self, novedad_id: int, motivo: str) -> Any:
        """Rechaza una novedad"""
        raise NotImplementedError("RechazarNovedadUseCase pendiente de implementación")
    
    # ========================================
    # CÁLCULO DE PRESTACIONES
    # ========================================
    
    def calcular_vacaciones(self, empleado_id: int, dias: int, fecha_inicio: date) -> dict:
        """Calcula las vacaciones de un empleado"""
        use_case = CalcularVacacionesUseCase(empleado_id, dias, fecha_inicio)
        return use_case.ejecutar()
    
    def calcular_prima_navidad(self, empleado_id: int, anio: int) -> dict:
        """Calcula la prima de navidad"""
        use_case = CalcularPrimaNavidadUseCase(empleado_id, anio)
        return use_case.ejecutar()
    
    def calcular_prima_servicios(self, empleado_id: int, anio: int, semestre: int) -> dict:
        """Calcula la prima de servicios"""
        use_case = CalcularPrimaServiciosUseCase(empleado_id, anio, semestre)
        return use_case.ejecutar()
    
    def calcular_cesantias(self, empleado_id: int, anio: int) -> dict:
        """Calcula las cesantías"""
        use_case = CalcularCesantiasUseCase(empleado_id, anio)
        return use_case.ejecutar()
    
    def guardar_calculo_prestacion(self, datos: dict) -> Any:
        """Guarda un cálculo de prestación"""
        use_case = GuardarCalculoPrestacionUseCase(datos, self.usuario_id)
        return use_case.ejecutar()
    
    def consignar_cesantias(self, anio: int, empleado_ids: list[int] | None = None) -> dict:
        """Genera la consignación de cesantías"""
        use_case = ConsignarCesantiasUseCase(
            empresa_id=self.empresa_id,
            anio=anio,
            empleado_ids=empleado_ids,
            usuario_id=self.usuario_id
        )
        return use_case.ejecutar()
    
    def obtener_prestaciones_empleado(self, empleado_id: int, anio: int | None = None) -> list[dict]:
        """Obtiene las prestaciones de un empleado"""
        use_case = ObtenerCalculosPrestacionesUseCase(empleado_id, anio)
        return use_case.ejecutar()

    def obtener_resumen_prestaciones(self, anio: int) -> dict:
        """Obtiene resumen de prestaciones del año"""
        raise NotImplementedError("ObtenerResumenPrestacionesUseCase pendiente de implementación")
    
    # ========================================
    # GENERACIÓN DE REPORTES
    # ========================================
    
    def generar_desprendible(self, nomina_id: int) -> bytes:
        """Genera el desprendible de pago en PDF"""
        use_case = GenerarDesprendibleUseCase(self.empresa_id, nomina_id)
        return use_case.ejecutar()
    
    def generar_archivo_pila(self, periodo_id: int) -> dict:
        """Genera el archivo plano PILA (legacy — usa GenerarArchivoPILAUseCase)"""
        use_case = GenerarArchivoPILAUseCase(self.empresa_id, periodo_id)
        return use_case.ejecutar()

    def generar_pila(
        self,
        periodo_id: int,
        tipo_planilla: str = 'E',
        codigo_sucursal: str = '0001',
        incluir_novedades: bool = True,
        solo_activos: bool = True,
    ) -> dict:
        """
        Genera archivo plano PILA conforme a Resolución 2388/2016.
        Delegación según tipo de planilla:
        - E/Y: GeneradorArchivoPILAE (formato pipe-separated correcto)
        - K: GeneradorArchivoPILAK (estudiantes/pasantes, solo ARL)
        - N: GeneradorArchivoPILAN (corrección por retroactivo)
        """
        from apps.comun.models import Empresa
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina

        empresa = Empresa.objects.get(id=self.empresa_id)
        periodo = PeriodoNomina.objects.get(id=periodo_id, empresa=empresa)

        if tipo_planilla == 'N':
            raise ValueError(
                'Para planillas tipo N (corrección), use el módulo de '
                'Planillas desde Retroactivos → Generar PILA N.'
            )

        if tipo_planilla == 'K':
            from apps.nomina.domain.services.pila_k_service import GeneradorArchivoPILAK
            return GeneradorArchivoPILAK.generar(
                empresa=empresa,
                periodo=periodo,
                codigo_sucursal=codigo_sucursal,
            )

        from apps.nomina.domain.services.pila_e_service import GeneradorArchivoPILAE
        return GeneradorArchivoPILAE.generar(
            empresa=empresa,
            periodo=periodo,
            tipo_planilla=tipo_planilla,
            codigo_sucursal=codigo_sucursal,
            solo_activos=solo_activos,
        )

    def generar_archivo_bancario(self, periodo_id: int, formato: str = 'ach') -> dict:
        """Genera el archivo bancario para pagos"""
        use_case = GenerarArchivoBancarioUseCase(self.empresa_id, periodo_id, formato)
        return use_case.ejecutar()
    
    def generar_archivo_asopagos(self, periodo_id: int) -> dict:
        """Genera el archivo ASOPAGOS"""
        use_case = GenerarArchivoAsopagosUseCase(self.empresa_id, periodo_id)
        return use_case.ejecutar()
    
    def generar_reporte_resumen(self, periodo_id: int) -> dict:
        """Genera el reporte resumen de nómina"""
        use_case = GenerarReporteResumenUseCase(self.empresa_id, periodo_id)
        return use_case.ejecutar()
    
    def generar_reporte_empleados_excel(self, filtros: dict | None = None) -> list[dict]:
        """Genera reporte de empleados en Excel"""
        periodo_id = (filtros or {}).get('periodo_id')
        if not periodo_id:
            raise ValidationError("Se requiere 'periodo_id' en filtros")
        use_case = GenerarReporteEmpleadosExcelUseCase(self.empresa_id, periodo_id)
        return use_case.ejecutar()
    
    def generar_certificado_ingresos(self, empleado_id: int, anio: int) -> dict:
        """Genera certificado de ingresos y retenciones"""
        raise NotImplementedError("GenerarReporteCertificadoIngresoRetencionUseCase pendiente de implementación")
    
    # ========================================
    # SIMULACIÓN DE RETROACTIVOS
    # ========================================
    
    def crear_simulacion_retroactivo(self, nuevo_salario: Decimal, fecha_efectiva: date,
                                      empleado_ids: list[int] | None = None) -> Any:
        """Crea una simulación de retroactivo"""
        use_case = CrearSimulacionRetroactivoUseCase(
            empresa_id=self.empresa_id,
            nuevo_salario=nuevo_salario,
            fecha_efectiva=fecha_efectiva,
            empleado_ids=empleado_ids,
            usuario_id=self.usuario_id
        )
        return use_case.ejecutar()
    
    def ejecutar_simulacion_retroactivo(self, simulacion_id: int) -> dict:
        """Ejecuta una simulación de retroactivo"""
        use_case = EjecutarSimulacionRetroactivoUseCase(simulacion_id, self.usuario_id)
        return use_case.ejecutar()
    
    def obtener_simulacion_retroactivo(self, simulacion_id: int) -> dict | None:
        """Obtiene una simulación de retroactivo"""
        use_case = ObtenerSimulacionRetroactivoUseCase(simulacion_id)
        return use_case.ejecutar()
    
    def listar_simulaciones_retroactivo(self, estado: str | None = None) -> list[dict]:
        """Lista las simulaciones de retroactivo"""
        use_case = ListarSimulacionesRetroactivoUseCase(self.empresa_id, estado)
        return use_case.ejecutar()
    
    def aprobar_simulacion_retroactivo(self, simulacion_id: int) -> Any:
        """Aprueba una simulación de retroactivo"""
        use_case = AprobarSimulacionRetroactivoUseCase(simulacion_id, self.usuario_id)
        return use_case.ejecutar()
    
    def aplicar_retroactivo(self, simulacion_id: int) -> dict:
        """Aplica un retroactivo aprobado"""
        use_case = AplicarRetroactivoUseCase(simulacion_id, self.usuario_id)
        return use_case.ejecutar()
    
    def cancelar_simulacion_retroactivo(self, simulacion_id: int, motivo: str) -> Any:
        """Cancela una simulación de retroactivo"""
        use_case = CancelarSimulacionRetroactivoUseCase(simulacion_id, motivo, self.usuario_id)
        return use_case.ejecutar()
    
    # ========================================
    # CATÁLOGOS
    # ========================================
    
    def obtener_eps(self) -> list[dict]:
        """Obtiene el catálogo de EPS"""
        return ObtenerEPSUseCase().ejecutar()
    
    def obtener_fondos_pension(self) -> list[dict]:
        """Obtiene el catálogo de fondos de pensión"""
        return ObtenerFondosPensionUseCase().ejecutar()
    
    def obtener_fondos_cesantias(self) -> list[dict]:
        """Obtiene el catálogo de fondos de cesantías"""
        return ObtenerFondosCesantiasUseCase().ejecutar()
    
    def obtener_cajas_compensacion(self) -> list[dict]:
        """Obtiene el catálogo de cajas de compensación"""
        return ObtenerCajasCompensacionUseCase().ejecutar()
    
    def obtener_arl(self) -> list[dict]:
        """Obtiene el catálogo de ARL"""
        return ObtenerARLUseCase().ejecutar()
    
    def obtener_bancos(self) -> list[dict]:
        """Obtiene el catálogo de bancos"""
        return ObtenerBancosUseCase().ejecutar()
    
    def seed_catalogos(self) -> dict:
        """Carga los catálogos predefinidos"""
        return SeedCatalogosUseCase().ejecutar()
    
    # ========================================
    # CONFIGURACIÓN
    # ========================================
    
    def obtener_configuracion_empresa(self) -> dict | None:
        """Obtiene la configuración de la empresa"""
        use_case = ObtenerConfiguracionEmpresaUseCase(self.empresa_id)
        return use_case.ejecutar()
    
    def crear_configuracion_empresa(self, dto: ConfiguracionEmpresaDTO) -> Any:
        """Crea la configuración de la empresa"""
        use_case = CrearConfiguracionEmpresaUseCase(self.empresa_id, dto, self.usuario_id)
        return use_case.ejecutar()
    
    def actualizar_configuracion_empresa(self, datos: dict) -> Any:
        """Actualiza la configuración de la empresa"""
        use_case = ActualizarConfiguracionEmpresaUseCase(self.empresa_id, datos, self.usuario_id)
        return use_case.ejecutar()
    
    def obtener_parametros_anuales(self, anio: int) -> dict | None:
        """Obtiene los parámetros de un año"""
        use_case = ObtenerParametrosAnualesUseCase(self.empresa_id, anio)
        return use_case.ejecutar()
    
    def obtener_parametros_actuales(self, anio_vigencia: int = None) -> dict | None:
        """Obtiene los parámetros de la vigencia activa (no del año calendario)"""
        use_case = ObtenerParametrosAnualesActualesUseCase(self.empresa_id, anio_vigencia)
        return use_case.ejecutar()
    
    def crear_parametros_anuales(self, dto: ParametrosAnualesDTO) -> Any:
        """Crea parámetros anuales"""
        use_case = CrearParametrosAnualesUseCase(self.empresa_id, dto, self.usuario_id)
        return use_case.ejecutar()
    
    def actualizar_parametros_anuales(self, anio: int, datos: dict) -> Any:
        """Actualiza parámetros anuales"""
        use_case = ActualizarParametrosAnualesUseCase(self.empresa_id, anio, datos, self.usuario_id)
        return use_case.ejecutar()
    
    def obtener_configuracion_contable(self) -> list[dict]:
        """Obtiene la configuración contable"""
        use_case = ObtenerConfiguracionContableUseCase(self.empresa_id)
        return use_case.ejecutar()
    
    def crear_configuracion_contable(self, datos: dict) -> Any:
        """Crea una configuración contable"""
        use_case = CrearConfiguracionContableUseCase(self.empresa_id, datos, self.usuario_id)
        return use_case.ejecutar()
    
    def actualizar_configuracion_contable(self, config_id: int, datos: dict) -> Any:
        """Actualiza una configuración contable"""
        use_case = ActualizarConfiguracionContableUseCase(config_id, datos, self.usuario_id)
        return use_case.ejecutar()
    
    def seed_configuracion_contable(self) -> dict:
        """Carga la configuración contable predefinida"""
        use_case = SeedConfiguracionContableUseCase(self.empresa_id, self.usuario_id)
        return use_case.ejecutar()
    
    # ========================================
    # INICIALIZACIÓN
    # ========================================
    
    @transaction.atomic
    def inicializar_empresa(self, config_dto: ConfiguracionEmpresaDTO) -> dict:
        """
        Inicializa una empresa con toda la configuración necesaria.
        Crea configuración, parámetros 2025, catálogos, conceptos y cuentas contables.
        """
        resultado = {
            'configuracion': None,
            'parametros': None,
            'catalogos': None,
            'conceptos': None,
            'contabilidad': None,
            'errores': [],
        }
        
        try:
            # 1. Configuración de empresa
            resultado['configuracion'] = self.crear_configuracion_empresa(config_dto)
        except Exception as e:
            resultado['errores'].append(f"Error en configuración: {str(e)}")
        
        try:
            # 2. Parámetros 2025
            resultado['parametros'] = self.crear_parametros_2025()
        except Exception as e:
            resultado['errores'].append(f"Error en parámetros: {str(e)}")
        
        try:
            # 3. Catálogos
            resultado['catalogos'] = self.seed_catalogos()
        except Exception as e:
            resultado['errores'].append(f"Error en catálogos: {str(e)}")
        
        try:
            # 4. Conceptos predefinidos
            resultado['conceptos'] = self.seed_conceptos_predefinidos()
        except Exception as e:
            resultado['errores'].append(f"Error en conceptos: {str(e)}")
        
        try:
            # 5. Configuración contable
            resultado['contabilidad'] = self.seed_configuracion_contable()
        except Exception as e:
            resultado['errores'].append(f"Error en contabilidad: {str(e)}")
        
        return resultado
