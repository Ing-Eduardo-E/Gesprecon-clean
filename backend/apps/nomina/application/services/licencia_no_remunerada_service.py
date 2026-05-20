"""
Servicio LicenciaNoRemuneradaService - Gestión de Licencias No Remuneradas
Implementa gestión de licencias no remuneradas según políticas colombianas
"""
from datetime import date, datetime
from typing import NamedTuple

from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.licencia import (
    EstadoLicencia,
    LicenciaEmpleado,
    TipoLicencia,
)
from apps.nomina.infrastructure.models.nomina import PeriodoNomina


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


class LicenciaNoRemuneradaService:
    """
    Servicio de Gestión de Licencias No Remuneradas

    Implementa políticas colombianas para licencias no remuneradas:
    - Sin límite de días anuales (naturaleza fortuita)
    - Máximo 30 días consecutivos
    - Mínimo 3 meses de antigüedad
    - Flujo simplificado (solo jefe inmediato)
    - Integración con nómina para ajustes automáticos

    Políticas Colombianas:
    - Decreto 1562 de 2005 (licencias no remuneradas)
    - Naturaleza fortuita (sin límite anual)
    - Protección contra abuso (30 días consecutivos máx)

    Métodos principales:
    - crear_solicitud()
    - validar_requisitos()
    - aprobar_solicitud()
    - procesar_en_periodo_nomina()
    """

    def __init__(self, empresa_id: int):
        """
        Inicializa el servicio

        Args:
            empresa_id: ID de la empresa
        """
        self.empresa_id = empresa_id

    # ========================================
    # MÉTODOS DE GESTIÓN
    # ========================================

    def crear_solicitud(
        self,
        empleado_id: int,
        fecha_inicio: date,
        fecha_fin: date,
        motivo: str = '',
        usuario=None
    ) -> LicenciaEmpleado:
        """
        Crea una solicitud de licencia no remunerada

        Args:
            empleado_id: ID del empleado
            fecha_inicio: Fecha de inicio
            fecha_fin: Fecha de finalización
            motivo: Motivo de la licencia
            usuario: Usuario que crea la solicitud

        Returns:
            LicenciaEmpleado: Licencia creada

        Raises:
            ValueError: Si los datos son inválidos
        """
        from apps.nomina.infrastructure.models.licencia import FuentePago, LicenciaEmpleado

        # Validaciones previas
        validacion = self.validar_requisitos(empleado_id, fecha_inicio, fecha_fin)
        if not validacion.valido:
            raise ValueError(validacion.mensaje)

        # Calcular días
        dias_total = (fecha_fin - fecha_inicio).days + 1

        # Validar máximo 30 días consecutivos
        if dias_total > 30:
            raise ValueError(f'Las licencias no remuneradas no pueden exceder 30 días consecutivos. Días solicitados: {dias_total}')

        # Crear licencia (fuente de pago: SIN_PAGO)
        licencia = LicenciaEmpleado.objects.create(
            empresa_id=self.empresa_id,
            empleado_id=empleado_id,
            tipo_licencia=TipoLicencia.NO_REMUNERADA,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            dias_total=dias_total,
            es_remunerada=False,
            porcentaje_pago=0.0,  # Sin pago
            fuente_pago=FuentePago.SIN_PAGO,
            requiere_reembolso=False,
            estado=EstadoLicencia.SOLICITADA,
            observaciones=motivo,
            solicitado_por=usuario
        )

        return licencia

    def validar_requisitos(
        self,
        empleado_id: int,
        fecha_inicio: date,
        fecha_fin: date
    ) -> ResultadoValidacion:
        """
        Valida requisitos para licencia no remunerada

        Args:
            empleado_id: ID del empleado
            fecha_inicio: Fecha de inicio
            fecha_fin: Fecha de finalización

        Returns:
            ResultadoValidacion: Resultado de la validación
        """
        from apps.nomina.infrastructure.models.empleados import Empleado

        try:
            empleado = Empleado.objects.get(id=empleado_id, empresa_id=self.empresa_id)

            # Validar antigüedad mínima (3 meses)
            if not self._empleado_tiene_antiguedad_suficiente(empleado):
                antiguedad_meses = self._calcular_antiguedad_meses(empleado)
                return ResultadoValidacion(
                    valido=False,
                    mensaje=(
                        f'El empleado debe tener mínimo 3 meses de antigüedad. '
                        f'Antigüedad actual: {antiguedad_meses} mes(es)'
                    ),
                    detalles={'antiguedad_meses': antiguedad_meses}
                )

            # Validar que esté activo
            if empleado.estado != Empleado.EstadoEmpleado.ACTIVO:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'Solo los empleados activos pueden solicitar licencias. Estado actual: {empleado.get_estado_display()}',
                    detalles={'estado': empleado.estado}
                )

            # Validar fechas
            dias_solicitados = (fecha_fin - fecha_inicio).days + 1
            if dias_solicitados <= 0 or dias_solicitados > 30:
                return ResultadoValidacion(
                    valido=False,
                    mensaje=f'Los días solicitados deben estar entre 1 y 30. Días: {dias_solicitados}',
                    detalles={'dias_solicitados': dias_solicitados}
                )

            # Validar que fecha inicio sea futura
            hoy = date.today()
            if fecha_inicio <= hoy:
                return ResultadoValidacion(
                    valido=False,
                    mensaje='La fecha de inicio debe ser posterior al día de hoy',
                    detalles={'fecha_inicio': str(fecha_inicio)}
                )

            return ResultadoValidacion(
                valido=True,
                mensaje='Validación exitosa. Todos los requisitos cumplidos.',
                detalles={
                    'empleado_id': empleado_id,
                    'dias_solicitados': dias_solicitados,
                    'fecha_inicio': str(fecha_inicio),
                    'fecha_fin': str(fecha_fin)
                }
            )

        except Empleado.DoesNotExist:
            return ResultadoValidacion(
                valido=False,
                mensaje=f'No existe empleado con ID {empleado_id}',
                detalles={'empleado_id': empleado_id}
            )

    def aprobar_solicitud(self, licencia_id: int, usuario) -> None:
        """
        Aprueba una solicitud de licencia no remunerada

        Args:
            licencia_id: ID de la licencia
            usuario: Jefe inmediato que aprueba

        Raises:
            ValueError: Si la licencia no está solicitada
        """
        from apps.nomina.infrastructure.models.licencia import EstadoLicencia, LicenciaEmpleado

        try:
            licencia = LicenciaEmpleado.objects.get(id=licencia_id, empresa_id=self.empresa_id)

            if licencia.estado != EstadoLicencia.SOLICITADA:
                raise ValueError(
                    f'Solo se pueden aprobar licencias en estado {EstadoLicencia.SOLICITADA}. '
                    f'Estado actual: {licencia.get_estado_display()}'
                )

            # Actualizar estado a APROBADA
            licencia.estado = EstadoLicencia.APROBADA
            licencia.aprobado_por = usuario
            licencia.fecha_aprobacion = datetime.now()
            licencia.save()

        except LicenciaEmpleado.DoesNotExist:
            raise ValueError(f'No existe licencia con ID {licencia_id}')

    def procesar_en_periodo_nomina(self, licencia_id: int, periodo_id: int, usuario) -> dict:
        """
        Procesa una licencia no remunerada en un período de nómina

        Calcula el impacto en el CDP/RP y ajusta si es necesario.

        Args:
            licencia_id: ID de la licencia
            periodo_id: ID del período de nómina
            usuario: Usuario que procesa

        Returns:
            dict: Resultado del procesamiento con detalles de impacto
        """
        from apps.nomina.infrastructure.models.empleados import Empleado
        from apps.nomina.infrastructure.models.licencia import EstadoLicencia, LicenciaEmpleado
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina

        try:
            licencia = LicenciaEmpleado.objects.get(id=licencia_id, empresa_id=self.empresa_id)
            periodo = PeriodoNomina.objects.get(id=periodo_id, empresa_id=self.empresa_id)

            # Validar que la licencia esté finalizada
            if licencia.estado != EstadoLicencia.FINALIZADA:
                raise ValueError(
                    f'Solo se pueden procesar licencias finalizadas. '
                    f'Estado actual: {licencia.get_estado_display()}'
                )

            # Calcular días de licencia dentro del período
            dias_en_periodo = self._calcular_dias_en_periodo(licencia, periodo)

            if dias_en_periodo == 0:
                return {
                    'afecta_periodo': False,
                    'impacto': 'La licencia no afecta este período de nómina',
                    'dias_afectados': 0
                }

            # Obtener empleado y salario
            empleado = Empleado.objects.get(id=licencia.empleado.id, empresa_id=self.empresa_id)
            salario_mensual = empleado.salario_base

            # Calcular descuento proporcional (máx 30 días)
            descuento_proporcion = (dias_en_periodo / 30)

            # Calcular valor a descontar
            valor_descuento = salario_mensual * descuento_proporcion

            return {
                'afecta_periodo': True,
                'licencia_id': licencia.id,
                'tipo_licencia': licencia.tipo_licencia,
                'empleado_id': licencia.empleado.id,
                'salario_mensual': m2(salario_mensual),
                'dias_en_periodo': dias_en_periodo,
                'descuento_proporcion': m2(descuento_proporcion),
                'valor_descuento': m2(valor_descuento),
                'periodo_id': periodo_id,
                'fecha_inicio_periodo': str(periodo.fecha_inicio),
                'fecha_fin_periodo': str(periodo.fecha_fin)
            }

        except LicenciaEmpleado.DoesNotExist:
            raise ValueError(f'No existe licencia con ID {licencia_id}')
        except PeriodoNomina.DoesNotExist:
            raise ValueError(f'No existe período de nómina con ID {periodo_id}')
        except Empleado.DoesNotExist:
            raise ValueError('No existe empleado asociado a la licencia')

    # ========================================
    # MÉTODOS PRIVADOS DE AYUDA
    # ========================================

    def _empleado_tiene_antiguedad_suficiente(self, empleado) -> bool:
        """
        Valida si el empleado tiene antigüedad mínima (3 meses)

        Args:
            empleado: Instancia de Empleado

        Returns:
            bool: True si tiene antigüedad suficiente
        """
        antiguedad_meses = self._calcular_antiguedad_meses(empleado)
        return antiguedad_meses >= 3

    def _calcular_antiguedad_meses(self, empleado) -> int:
        """
        Calcula antigüedad del empleado en meses

        Args:
            empleado: Instancia de Empleado

        Returns:
            int: Antigüedad en meses
        """
        if not empleado.fecha_ingreso:
            return 0

        hoy = date.today()
        delta = hoy - empleado.fecha_ingreso

        # Calcular meses (aproximado: 30 días = 1 mes)
        return delta.days // 30

    def _calcular_dias_en_periodo(self, licencia: LicenciaEmpleado, periodo: PeriodoNomina) -> int:
        """
        Calcula días de licencia dentro de un período

        Args:
            licencia: Licencia a evaluar
            periodo: Período de nómina

        Returns:
            int: Días de licencia dentro del período
        """
        # Intersecar licencia con período
        inicio_max = max(licencia.fecha_inicio, periodo.fecha_inicio)
        fin_min = min(licencia.fecha_fin, periodo.fecha_fin)

        if fin_min < inicio_max:
            return 0

        return (fin_min - inicio_max).days + 1
