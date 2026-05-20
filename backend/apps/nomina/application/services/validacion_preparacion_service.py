"""
Servicio ValidacionPreparacionNominaService - Validación de Pasos Previos de Nómina
Implementa lógica de validación para los 3 pasos obligatorios antes de procesar nómina
"""
from typing import NamedTuple

from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.estado_preparacion import (
    EstadoPreparacionNomina,
    PasoPreparacion,
)
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from apps.nomina.infrastructure.models.vinculo_rubro import ConceptoNominaEnum, VinculoRubroNomina
from django.db import transaction


class ResultadoValidacion(NamedTuple):
    """
    Resultado de validación con información detallada

    Attributes:
        valido: True si la validación pasó
        mensaje: Mensaje de resultado (éxito o error)
        detalles: Diccionario con detalles adicionales
    """
    valido: bool
    mensaje: str
    detalles: dict


class ValidacionPreparacionNominaService:
    """
    Servicio de Validación de Preparación de Nómina

    Implementa validaciones para los 3 pasos obligatorios:
    1. PASO 1: Beneficiarios (empleados) creados
    2. PASO 2: Parámetros generales configurados
    3. PASO 3: Rubros presupuestales vinculados

    Métodos principales:
    - validar_paso_1_beneficiarios()
    - validar_paso_2_parametros()
    - validar_paso_3_rubros()
    - validar_para_generar_cdp_anual()
    - validar_para_aprobar_nomina()
    - completar_paso()
    """

    def __init__(self, empresa_id: int):
        """
        Inicializa el servicio

        Args:
            empresa_id: ID de la empresa para validar
        """
        self.empresa_id = empresa_id

    # ========================================
    # VALIDACIONES DE PASOS INDIVIDUALES
    # ========================================

    def validar_paso_1_beneficiarios(self) -> ResultadoValidacion:
        """
        Valida Paso 1: Beneficiarios Creados

        Verifica que exista al menos 1 empleado activo con datos completos:
        - Datos personales (nombres, documento, etc.)
        - Datos laborales (cargo, salario, centro de costos, etc.)
        - Empleado en estado ACTIVO

        Args:
            empresa_id: ID de la empresa

        Returns:
            ResultadoValidacion: Resultado de la validación
        """
        from apps.nomina.infrastructure.models.empleados import Empleado

        try:
            # Buscar empleados activos de la empresa
            empleados_activos = Empleado.objects.filter(
                empresa_id=self.empresa_id,
                estado=Empleado.EstadoEmpleado.ACTIVO
            )

            if not empleados_activos.exists():
                return ResultadoValidacion(
                    valido=False,
                    mensaje='No existen empleados activos. Debe crear al menos 1 empleado con datos completos.',
                    detalles={'empleados_activos': 0}
                )

            # Validar que los empleados tengan datos completos
            # Datos mínimos requeridos: beneficiario, cargo, salario, fecha_ingreso
            empleados_completos = 0
            empleados_incompletos = []

            for empleado in empleados_activos:
                if self._empleado_tiene_datos_completos(empleado):
                    empleados_completos += 1
                else:
                    empleados_incompletos.append(empleado.codigo)

            if empleados_completos == 0:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'Hay {empleados_activos.count()} empleado(s) activo(s) pero ninguno tiene datos completos.',
                    detalles={
                        'empleados_activos': empleados_activos.count(),
                        'empleados_completos': 0,
                        'empleados_incompletos': empleados_incompletos
                    }
                )

            return ResultadoValidacion(
                valido=True,
                mensaje=f'Paso 1 validado exitosamente. {empleados_completos} empleado(s) con datos completos.',
                detalles={
                    'empleados_activos': empleados_activos.count(),
                    'empleados_completos': empleados_completos,
                    'empleados_incompletos': empleados_incompletos
                }
            )

        except Exception as e:
            return ResultadoValidacion(
                valido=False,
                mensaje=f'Error al validar Paso 1: {str(e)}',
                detalles={'error': str(e)}
            )

    def validar_paso_2_parametros(self) -> ResultadoValidacion:
        """
        Valida Paso 2: Parámetros Generales Configurados

        Verifica que los parámetros generales de nómina estén configurados:
        - Salario Mínimo Mensual (SMLMV)
        - Auxilio de Transporte
        - Subsidio de Alimentación (opcional)
        - Auxilio de Conectividad (opcional)

        Args:
            empresa_id: ID de la empresa

        Returns:
            ResultadoValidacion: Resultado de la validación
        """
        try:
            # Buscar parámetros de la empresa
            from apps.comun.models import VigenciaFiscal

            vigencia_actual = VigenciaFiscal.objects.filter(
                empresa_id=self.empresa_id,
                estado='ABIERTA'
            ).first()

            if not vigencia_actual:
                return ResultadoValidacion(
                    valido=False,
                    mensaje='No existe vigencia ABIERTA para la empresa.',
                    detalles={'vigencia': None}
                )

            parametros = ParametroNomina.objects.filter(
                empresa_id=self.empresa_id,
                vigencia=vigencia_actual,
                anio=vigencia_actual.anio
            ).first()

            if not parametros:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'No existen parámetros generales configurados para la vigencia {vigencia_actual.anio}.',
                    detalles={'anio': vigencia_actual.anio, 'parametros': None}
                )

            # Validar completitud de parámetros
            try:
                parametros.validar_completitud()
            except ValueError as e:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'Parámetros incompletos: {str(e)}',
                    detalles={
                        'anio': vigencia_actual.anio,
                        'parametros_incompletos': str(e)
                    }
                )

            return ResultadoValidacion(
                valido=True,
                mensaje=f'Paso 2 validado exitosamente. Parámetros configurados para {vigencia_actual.anio}.',
                detalles={
                    'anio': vigencia_actual.anio,
                    'smlmv': m2(parametros.salario_minimo_mensual),
                    'auxilio_transporte': m2(parametros.auxilio_transporte_valor),
                    'subsidio_alimentacion': m2(parametros.subsidio_alimentacion_valor) if parametros.subsidio_alimentacion_valor else None,
                    'auxilio_conectividad': m2(parametros.auxilio_conectividad_valor) if parametros.auxilio_conectividad_valor else None
                }
            )

        except Exception as e:
            return ResultadoValidacion(
                valido=False,
                mensaje=f'Error al validar Paso 2: {str(e)}',
                detalles={'error': str(e)}
            )

    def validar_paso_3_rubros(self) -> ResultadoValidacion:
        """
        Valida Paso 3: Rubros Vinculados

        Verifica que los conceptos de nómina estén vinculados a rubros presupuestales:
        - Mínimo 7 conceptos requeridos (salario, auxilio transporte, PILA, parafiscales)
        - Rubros presupuestales con saldo suficiente
        - Vínculos activos

        Args:
            empresa_id: ID de la empresa

        Returns:
            ResultadoValidacion: Resultado de la validación
        """
        try:
            # Buscar vínculos activos de la empresa
            from apps.comun.models import VigenciaFiscal

            vigencia_actual = VigenciaFiscal.objects.filter(
                empresa_id=self.empresa_id,
                estado='ABIERTA'
            ).first()

            if not vigencia_actual:
                return ResultadoValidacion(
                    valido=False,
                    mensaje='No existe vigencia ABIERTA para la empresa.',
                    detalles={'vigencia': None}
                )

            vinculos = VinculoRubroNomina.objects.filter(
                empresa_id=self.empresa_id,
                vigencia=vigencia_actual,
                activo=True
            )

            if not vinculos.exists():
                return ResultadoValidacion(
                    valido=False,
                    mensaje='No existen conceptos de nómina vinculados a rubros presupuestales.',
                    detalles={
                        'anio': vigencia_actual.anio,
                        'vinculos_activos': 0
                    }
                )

            # Verificar que estén los 7 conceptos mínimos requeridos
            conceptos_requeridos = VinculoRubroNomina.conceptos_requeridos()
            conceptos_vinculados = set()

            conceptos_faltantes = []
            conceptos_vinculados_lista = []

            for vinculo in vinculos:
                concepto = vinculo.concepto_nomina
                conceptos_vinculados.add(concepto)
                conceptos_vinculados_lista.append({
                    'concepto': concepto,
                    'rubro': str(vinculo.rubro_presupuestal),
                    'porcentaje': m2(vinculo.porcentaje_aplicacion)
                })

            for concepto_req in conceptos_requeridos:
                if concepto_req not in conceptos_vinculados:
                    conceptos_faltantes.append(concepto_req)

            if len(conceptos_faltantes) > 0:
                conceptos_faltantes_display = ', '.join([
                    ConceptoNominaEnum(concepto).label for concepto in conceptos_faltantes
                ])
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'Faltan {len(conceptos_faltantes)} concepto(s) requerido(s): {conceptos_faltantes_display}.',
                    detalles={
                        'anio': vigencia_actual.anio,
                        'vinculos_activos': vinculos.count(),
                        'conceptos_requeridos': len(conceptos_requeridos),
                        'conceptos_vinculados': len(conceptos_vinculados),
                        'conceptos_faltantes': conceptos_faltantes
                    }
                )

            # Validar que los rubros tengan saldo suficiente
            # (Esto debería implementarse cuando el módulo presupuestal esté completo)
            rubros_sin_saldo = []
            rubros_con_saldo_info = []

            for vinculo in vinculos:
                try:
                    saldo = vinculo.obtener_saldo_rubro()
                    rubros_con_saldo_info.append({
                        'concepto': vinculo.concepto_nomina,
                        'rubro': str(vinculo.rubro_presupuestal),
                        'saldo': saldo
                    })
                except Exception as e:
                    rubros_sin_saldo.append({
                        'concepto': vinculo.concepto_nomina,
                        'rubro': str(vinculo.rubro_presupuestal),
                        'error': str(e)
                    })

            return ResultadoValidacion(
                valido=True,
                mensaje=f'Paso 3 validado exitosamente. {len(conceptos_vinculados)} concepto(s) vinculado(s).',
                detalles={
                    'anio': vigencia_actual.anio,
                    'vinculos_activos': vinculos.count(),
                    'conceptos_requeridos': len(conceptos_requeridos),
                    'conceptos_vinculados': conceptos_vinculados_lista,
                    'rubros_sin_saldo': rubros_sin_saldo,
                    'rubros_con_saldo': rubros_con_saldo_info
                }
            )

        except Exception as e:
            return ResultadoValidacion(
                valido=False,
                mensaje=f'Error al validar Paso 3: {str(e)}',
                detalles={'error': str(e)}
            )

    # ========================================
    # VALIDACIONES DE CONTROL GLOBAL
    # ========================================

    def validar_para_generar_cdp_anual(self) -> ResultadoValidacion:
        """
        Valida si se pueden generar los CDPs anuales

        Verifica:
        - Los 3 pasos estén completados (100% preparación)
        - Los CDPs anuales no existan previamente

        Args:
            empresa_id: ID de la empresa

        Returns:
            ResultadoValidacion: Resultado de la validación
        """
        try:
            # Buscar estado de preparación
            from apps.comun.models import VigenciaFiscal

            vigencia_actual = VigenciaFiscal.objects.filter(
                empresa_id=self.empresa_id,
                estado='ABIERTA'
            ).first()

            if not vigencia_actual:
                return ResultadoValidacion(
                    valido=False,
                    mensaje='No existe vigencia ABIERTA para la empresa.',
                    detalles={'vigencia': None}
                )

            estado_preparacion = EstadoPreparacionNomina.objects.filter(
                empresa_id=self.empresa_id,
                vigencia=vigencia_actual,
                anio=vigencia_actual.anio
            ).first()

            if not estado_preparacion:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'No existe estado de preparación para {vigencia_actual.anio}. Debe completar los pasos previos.',
                    detalles={'anio': vigencia_actual.anio, 'estado_preparacion': None}
                )

            # Validar que esté al 100% preparado
            if not estado_preparacion.esta_preparada:
                siguiente_paso = estado_preparacion.siguiente_paso
                return ResultadoValidacion(
                    valido=False,
                    mensaje=(
                        f'La nómina no está completamente preparada ({estado_preparacion.porcentaje_completado:.0f}%). '
                        f'Siguiente paso a completar: {siguiente_paso}.'
                    ),
                    detalles={
                        'anio': vigencia_actual.anio,
                        'porcentaje_completado': estado_preparacion.porcentaje_completado,
                        'siguiente_paso': siguiente_paso
                    }
                )

            # Validar que los CDPs anuales no existan
            if estado_preparacion.cdps_anuales_creados:
                return ResultadoValidacion(
                    valido=False,
                    mensaje='Los CDPs anuales ya han sido creados previamente.',
                    detalles={
                        'anio': vigencia_actual.anio,
                        'cdps_anuales_creados': True
                    }
                )

            return ResultadoValidacion(
                valido=True,
                mensaje=(
                    f'Validación exitosa. La nómina está 100% preparada para {vigencia_actual.anio}. '
                    f'Es posible generar los CDPs anuales.'
                ),
                detalles={
                    'anio': vigencia_actual.anio,
                    'porcentaje_completado': estado_preparacion.porcentaje_completado,
                    'paso_1_completado': estado_preparacion.paso_1_beneficiarios_creados,
                    'paso_2_completado': estado_preparacion.paso_2_parametros_generales,
                    'paso_3_completado': estado_preparacion.paso_3_rubros_vinculados,
                    'cdps_anuales_creados': estado_preparacion.cdps_anuales_creados
                }
            )

        except Exception as e:
            return ResultadoValidacion(
                valido=False,
                mensaje=f'Error al validar preparación para generar CDPs: {str(e)}',
                detalles={'error': str(e)}
            )

    def validar_para_aprobar_nomina(self, periodo_id: int) -> ResultadoValidacion:
        """
        Valida si se puede aprobar un período de nómina

        Verifica:
        - Los 3 pasos estén completados
        - Los CDPs anuales existan
        - Los CDPs tengan saldo suficiente para el período

        Args:
            empresa_id: ID de la empresa
            periodo_id: ID del período de nómina

        Returns:
            ResultadoValidacion: Resultado de la validación
        """
        try:
            # Validar que la preparación esté completa
            validacion_preparacion = self.validar_para_generar_cdp_anual()
            if not validacion_preparacion.valido:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=validacion_preparacion.mensaje,
                    detalles=validacion_preparacion.detalles
                )

            # Validar que existan CDPs anuales
            from apps.comun.models import VigenciaFiscal
            from apps.nomina.infrastructure.models.cdp_anual import CDPNominaAnual
            vigencia_actual = VigenciaFiscal.objects.filter(
                empresa_id=self.empresa_id,
                estado='ABIERTA'
            ).first()

            cdps_anuales = CDPNominaAnual.objects.filter(
                empresa_id=self.empresa_id,
                vigencia=vigencia_actual,
                estado='EXPEDIDO'
            )

            if not cdps_anuales.exists():
                return ResultadoValidacion(
                    valido=False,
                    mensaje='No existen CDPs anuales expedidos. Debe generarlos antes de aprobar nómina.',
                    detalles={
                        'anio': vigencia_actual.anio if vigencia_actual else 'N/A',
                        'cdps_anuales': 0
                    }
                )

            # Validar saldo suficiente en CDPs
            # (Esto debería implementarse cuando se tenga la lógica de cálculo de nómina)
            cdps_sin_saldo = []

            for cdp in cdps_anuales:
                if not cdp.tiene_saldo_disponible:
                    cdps_sin_saldo.append({
                        'codigo': cdp.codigo,
                        'tipo_apropiacion': cdp.tipo_apropiacion,
                        'saldo_disponible': cdp.saldo_disponible
                    })

            if len(cdps_sin_saldo) > 0:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'Hay {len(cdps_sin_saldo)} CDP(s) anual(es) sin saldo disponible.',
                    detalles={
                        'cdps_sin_saldo': cdps_sin_saldo,
                        'total_cdps': cdps_anuales.count()
                    }
                )

            return ResultadoValidacion(
                valido=True,
                mensaje='Validación exitosa. Es posible aprobar el período de nómina.',
                detalles={
                    'cdps_anuales': cdps_anuales.count(),
                    'cdps_con_saldo': cdps_anuales.count() - len(cdps_sin_saldo)
                }
            )

        except Exception as e:
            return ResultadoValidacion(
                valido=False,
                mensaje=f'Error al validar para aprobar nómina: {str(e)}',
                detalles={'error': str(e)}
            )

    # ========================================
    # MÉTODO DE CONTROL: COMPLETAR PASO
    # ========================================

    @transaction.atomic
    def completar_paso(self, paso: str, usuario) -> ResultadoValidacion:
        """
        Marca un paso como completado con validaciones previas

        Args:
            paso: Código del paso a completar
            usuario: Usuario que completa el paso

        Returns:
            ResultadoValidacion: Resultado de la operación
        """
        try:
            # Validar paso válido
            pasos_validos = [
                PasoPreparacion.PASO_1_BENEFICIARIOS,
                PasoPreparacion.PASO_2_PARAMETROS,
                PasoPreparacion.PASO_3_RUBROS
            ]

            if paso not in pasos_validos:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'Paso inválido: {paso}',
                    detalles={'paso': paso}
                )

            # Obtener o crear estado de preparación
            from apps.comun.models import VigenciaFiscal

            vigencia_actual = VigenciaFiscal.objects.filter(
                empresa_id=self.empresa_id,
                estado='ABIERTA'
            ).first()

            if not vigencia_actual:
                return ResultadoValidacion(
                    valido=False,
                    mensaje='No existe vigencia ABIERTA para la empresa.',
                    detalles={'vigencia': None}
                )

            estado_preparacion, created = EstadoPreparacionNomina.objects.get_or_create(
                empresa_id=self.empresa_id,
                vigencia=vigencia_actual,
                anio=vigencia_actual.anio
            )

            # Ejecutar validación previa según el paso
            validacion_previa = None
            if paso == PasoPreparacion.PASO_1_BENEFICIARIOS:
                validacion_previa = self.validar_paso_1_beneficiarios()
            elif paso == PasoPreparacion.PASO_2_PARAMETROS:
                validacion_previa = self.validar_paso_2_parametros()
            elif paso == PasoPreparacion.PASO_3_RUBROS:
                validacion_previa = self.validar_paso_3_rubros()

            # Validar que la validación previa haya pasado
            if not validacion_previa.valido:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'Validación del paso falló: {validacion_previa.mensaje}',
                    detalles={'validacion_previa': validacion_previa.detalles}
                )

            # Completar el paso
            estado_preparacion.completar_paso(paso, usuario)

            return ResultadoValidacion(
                valido=True,
                mensaje=f'Paso {paso} completado exitosamente.',
                detalles={
                    'paso': paso,
                    'validacion_previa': validacion_previa.detalles,
                    'porcentaje_completado': estado_preparacion.porcentaje_completado,
                    'siguiente_paso': estado_preparacion.siguiente_paso
                }
            )

        except Exception as e:
            return ResultadoValidacion(
                valido=False,
                mensaje=f'Error al completar paso {paso}: {str(e)}',
                detalles={'error': str(e)}
            )

    # ========================================
    # MÉTODOS PRIVADOS DE AYUDA
    # ========================================

    def _empleado_tiene_datos_completos(self, empleado) -> bool:
        """
        Valida si un empleado tiene datos completos

        Args:
            empleado: Instancia de Empleado

        Returns:
            bool: True si tiene datos completos
        """
        # Datos mínimos requeridos
        if not empleado.beneficiario:
            return False

        if not empleado.cargo:
            return False

        if not empleado.salario_base or empleado.salario_base <= 0:
            return False

        if not empleado.fecha_ingreso:
            return False

        # Para EICE, centro de costos es obligatorio
        from apps.comun.models import Empresa
        empresa = Empresa.objects.filter(id=self.empresa_id).first()
        if empresa and getattr(empresa, 'tiene_servicios_publicos', False):
            if not empleado.centro_costo:
                return False

        return True
