"""
CASOS DE USO: Cálculo de Prestaciones Sociales
Réplica de: temp_nomina_repo/server/prestacionesRouter.ts

Cálculo de vacaciones, primas, cesantías según Decreto 1045/1978 (sector público).
"""
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from apps.comun.utils.money import m2
from apps.nomina.domain.calculos_prestaciones import (
    calcular_periodo_prima_servicios_publico,
)
from apps.nomina.domain.constants.nomina_constants import (
    DIAS_ANIO,
    DIAS_MES,
    PRESTACIONES,
)
from apps.nomina.infrastructure.models.empleados import Empleado
from apps.nomina.infrastructure.models.prestaciones import (
    CalculoPrestacion,
    DetalleCalculoPrestacion,
    HistorialFondoCesantias,
)
from django.core.exceptions import ValidationError
from django.db import transaction


@dataclass 
class CalculoVacacionesResult:
    """Resultado del cálculo de vacaciones"""
    dias_derecho: int
    dias_habil_anio: int
    salario_base: Decimal
    base_calculo: Decimal
    valor_dia: Decimal
    valor_vacaciones: Decimal
    factores_incluidos: dict[str, Decimal]


@dataclass
class CalculoPrimaResult:
    """Resultado del cálculo de prima"""
    dias_laborados: int
    salario_base: Decimal
    base_calculo: Decimal
    dias_prima: int
    valor_prima: Decimal
    factores_incluidos: dict[str, Decimal]


@dataclass
class CalculoCesantiasResult:
    """Resultado del cálculo de cesantías"""
    dias_laborados: int
    salario_base: Decimal
    base_calculo: Decimal
    valor_cesantias: Decimal
    intereses_cesantias: Decimal
    factores_incluidos: dict[str, Decimal]


class CalcularVacacionesUseCase:
    """
    Calcular vacaciones de un empleado.
    Replica: prestaciones.calcularVacaciones del repositorio original.
    
    Según Decreto 1045/1978:
    - Base: salario + factores salariales
    - Días: 15 hábiles por año de servicio
    """
    
    def __init__(
        self,
        empleado_id: int,
        dias_laborados: int,
        auxilio_transporte: Decimal = Decimal('0'),
        subsidio_alimentacion: Decimal = Decimal('0'),
    ):
        self.empleado_id = empleado_id
        self.dias_laborados = dias_laborados
        self.auxilio_transporte = auxilio_transporte
        self.subsidio_alimentacion = subsidio_alimentacion
    
    def ejecutar(self) -> CalculoVacacionesResult:
        """Ejecuta el cálculo de vacaciones"""
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        salario_base = Decimal(str(empleado.salario_base))
        
        # Validaciones
        if salario_base <= 0:
            raise ValidationError("El salario base debe ser mayor a cero")
        if self.dias_laborados <= 0:
            raise ValidationError("Los días laborados deben ser mayor a cero")
        
        # Base de cálculo según Decreto 1045/1978
        # Incluye: salario básico + auxilio transporte + subsidio alimentación
        base_calculo = salario_base + self.auxilio_transporte + self.subsidio_alimentacion
        
        # Días de vacaciones por año de servicio: 15 días hábiles
        # Proporcional: (días laborados / 360) * 15
        dias_vacaciones = round((self.dias_laborados / DIAS_ANIO) * PRESTACIONES.VACACIONES_DIAS)
        
        # Valor del día de vacaciones
        valor_dia = base_calculo / Decimal('30')
        
        # Valor total de vacaciones
        valor_vacaciones = valor_dia * Decimal(str(dias_vacaciones))
        
        return CalculoVacacionesResult(
            dias_derecho=dias_vacaciones,
            dias_habil_anio=PRESTACIONES.VACACIONES_DIAS,
            salario_base=salario_base,
            base_calculo=base_calculo,
            valor_dia=round(valor_dia, 2),
            valor_vacaciones=round(valor_vacaciones, 2),
            factores_incluidos={
                'auxilio_transporte': self.auxilio_transporte,
                'subsidio_alimentacion': self.subsidio_alimentacion,
            }
        )


class CalcularPrimaNavidadUseCase:
    """
    Calcular prima de navidad (sector público).
    Replica: prestaciones.calcularPrimaNavidad del repositorio original.
    
    Según Decreto 330/2018 + Decreto Ley 1045/1978 Art. 33:
    - Un mes de salario por año de servicio (proporcional a días laborados)
    - Base incluye: salario + gastos rep + prima técnica + auxilio transporte +
      subsidio alimentación + doceava bonificación + doceava prima servicios +
      doceava prima vacaciones
    - No incluye doceava prima navidad (no puede auto-incluirse)
    """
    
    def __init__(
        self,
        empleado_id: int,
        dias_laborados: int,
        gastos_representacion: Decimal = Decimal('0'),
        prima_tecnica: Decimal = Decimal('0'),
        auxilio_transporte: Decimal = Decimal('0'),
        subsidio_alimentacion: Decimal = Decimal('0'),
        doceava_bonificacion: Decimal = Decimal('0'),
        doceava_prima_servicios: Decimal = Decimal('0'),
        doceava_prima_vacaciones: Decimal = Decimal('0'),
    ):
        self.empleado_id = empleado_id
        self.dias_laborados = dias_laborados
        self.gastos_representacion = gastos_representacion
        self.prima_tecnica = prima_tecnica
        self.auxilio_transporte = auxilio_transporte
        self.subsidio_alimentacion = subsidio_alimentacion
        self.doceava_bonificacion = doceava_bonificacion
        self.doceava_prima_servicios = doceava_prima_servicios
        self.doceava_prima_vacaciones = doceava_prima_vacaciones
    
    def ejecutar(self) -> CalculoPrimaResult:
        """Ejecuta el cálculo de prima de navidad"""
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        salario_base = Decimal(str(empleado.salario_base))
        
        if salario_base <= 0:
            raise ValidationError("El salario base debe ser mayor a cero")
        
        # Base completa según Art. 33 Decreto 1045/1978:
        # asig. básica + incrementos antigüedad + gastos rep. + prima técnica +
        # auxilio transporte + subsidio alim. + doceavas (bonificación + prima
        # servicios + prima vacaciones)
        base_calculo = (
            salario_base
            + self.gastos_representacion
            + self.prima_tecnica
            + self.auxilio_transporte
            + self.subsidio_alimentacion
            + self.doceava_bonificacion
            + self.doceava_prima_servicios
            + self.doceava_prima_vacaciones
        )
        
        # Prima de navidad: 30 días de salario por año completo (1 mes)
        # Proporcional: (días laborados / 360) * 30
        dias_prima = round((self.dias_laborados / DIAS_ANIO) * PRESTACIONES.PRIMA_NAVIDAD_DIAS)
        dias_prima = min(dias_prima, 30)  # Máximo 30 días (1 mes)
        
        valor_prima = (base_calculo / Decimal('30')) * Decimal(str(dias_prima))
        
        return CalculoPrimaResult(
            dias_laborados=self.dias_laborados,
            salario_base=salario_base,
            base_calculo=base_calculo,
            dias_prima=dias_prima,
            valor_prima=round(valor_prima, 2),
            factores_incluidos={
                'gastos_representacion': self.gastos_representacion,
                'prima_tecnica': self.prima_tecnica,
                'auxilio_transporte': self.auxilio_transporte,
                'subsidio_alimentacion': self.subsidio_alimentacion,
                'doceava_bonificacion': self.doceava_bonificacion,
                'doceava_prima_servicios': self.doceava_prima_servicios,
                'doceava_prima_vacaciones': self.doceava_prima_vacaciones,
            }
        )


class CalcularPrimaServiciosUseCase:
    """
    Calcular prima de servicios — sector público colombiano.
    Replica: prestaciones.calcularPrimaServicios del repositorio original.
    
    SECTOR PÚBLICO (Decreto Ley 1042/1978 Art. 59 + Decreto 2278/2018):
    - Se paga UNA SOLA VEZ al año, en los primeros 15 días de julio.
    - Período de cómputo: 1 julio (año anterior) → 30 junio (año en curso).
    - Decreto 1011/2019: proporcional sin requisito mínimo de 6 meses.
    - 15 días de salario por año completo. Fórmula: (base×dias×15) / (360×30)

    Base (Art. 59 D.L. 1042/1978):
        asignación básica + incrementos antigüedad + gastos representación +
        auxilio transporte + subsidio alimentación + prima técnica +
        doceava bonificación por servicios
    """
    
    def __init__(
        self,
        empleado_id: int,
        fecha_referencia: date,
        fecha_retiro: date | None = None,
        auxilio_transporte: Decimal = Decimal('0'),
        subsidio_alimentacion: Decimal = Decimal('0'),
        prima_tecnica: Decimal = Decimal('0'),
        bonificacion_servicios: Decimal = Decimal('0'),
        gastos_representacion: Decimal = Decimal('0'),
    ):
        self.empleado_id = empleado_id
        self.fecha_referencia = fecha_referencia
        self.fecha_retiro = fecha_retiro
        self.auxilio_transporte = auxilio_transporte
        self.subsidio_alimentacion = subsidio_alimentacion
        self.prima_tecnica = prima_tecnica
        self.bonificacion_servicios = bonificacion_servicios  # Doceava ya calculada
        self.gastos_representacion = gastos_representacion
    
    def ejecutar(self) -> CalculoPrimaResult:
        """Ejecuta el cálculo de prima de servicios para sector público"""
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        salario_base = Decimal(str(empleado.salario_base))
        
        if salario_base <= 0:
            raise ValidationError("El salario base debe ser mayor a cero")
        
        # 1. Determinar el período correcto julio1 → junio30
        fecha_ingreso = empleado.fecha_ingreso
        _, _, dias_laborados = calcular_periodo_prima_servicios_publico(
            self.fecha_referencia,
            fecha_ingreso,
            self.fecha_retiro,
        )
        
        if dias_laborados <= 0:
            raise ValidationError(
                f"El empleado no tiene días trabajados en el período de prima de servicios "
                f"(julio {self.fecha_referencia.year - 1} → junio {self.fecha_referencia.year})"
            )
        
        # 2. Base de cálculo según Art. 59 Dec. Ley 1042/1978
        base_calculo = (
            salario_base
            + self.auxilio_transporte
            + self.subsidio_alimentacion
            + self.prima_tecnica
            + self.bonificacion_servicios   # Doceava de bonificación
            + self.gastos_representacion
        )
        
        # 3. Calcular valor: 15 días por año, proporcional
        # Fórmula: (base × dias_periodo × 15) / (360 × 30)
        dias_prima = round((dias_laborados / DIAS_ANIO) * PRESTACIONES.PRIMA_SERVICIOS_DIAS)
        dias_prima = min(dias_prima, PRESTACIONES.PRIMA_SERVICIOS_DIAS)  # max 15 días
        
        valor_prima = (base_calculo * dias_laborados * PRESTACIONES.PRIMA_SERVICIOS_DIAS) / (
            Decimal(str(DIAS_ANIO)) * Decimal(str(DIAS_MES))
        )
        # Ajustar si se capó dias_prima (raro, pero por seguridad)
        valor_prima = min(
            round(valor_prima, 2),
            round((base_calculo / Decimal('30')) * PRESTACIONES.PRIMA_SERVICIOS_DIAS, 2)
        )
        
        return CalculoPrimaResult(
            dias_laborados=dias_laborados,
            salario_base=salario_base,
            base_calculo=base_calculo,
            dias_prima=dias_prima,
            valor_prima=valor_prima,
            factores_incluidos={
                'auxilio_transporte': self.auxilio_transporte,
                'subsidio_alimentacion': self.subsidio_alimentacion,
                'prima_tecnica': self.prima_tecnica,
                'bonificacion_servicios_doceava': self.bonificacion_servicios,
                'gastos_representacion': self.gastos_representacion,
            }
        )


class CalcularCesantiasUseCase:
    """
    Calcular cesantías de un empleado.
    Replica: prestaciones.calcularCesantias del repositorio original.
    
    Según Ley 50/1990 y Decreto 1045/1978:
    - Un mes de salario por año de servicio
    - Base: último salario devengado + factores salariales
    """
    
    def __init__(
        self,
        empleado_id: int,
        dias_laborados: int,
        gastos_representacion: Decimal = Decimal('0'),
        subsidio_alimentacion: Decimal = Decimal('0'),
        prima_tecnica: Decimal = Decimal('0'),
        auxilio_transporte: Decimal = Decimal('0'),
        bonificacion_servicios: Decimal = Decimal('0'),
        prima_servicios: Decimal = Decimal('0'),
        prima_navidad: Decimal = Decimal('0'),
        prima_vacaciones: Decimal = Decimal('0'),
        horas_extras_promedio: Decimal = Decimal('0'),
    ):
        self.empleado_id = empleado_id
        self.dias_laborados = dias_laborados
        self.gastos_representacion = gastos_representacion
        self.subsidio_alimentacion = subsidio_alimentacion
        self.prima_tecnica = prima_tecnica
        self.auxilio_transporte = auxilio_transporte
        self.bonificacion_servicios = bonificacion_servicios
        self.prima_servicios = prima_servicios
        self.prima_navidad = prima_navidad
        self.prima_vacaciones = prima_vacaciones
        self.horas_extras_promedio = horas_extras_promedio
    
    def ejecutar(self) -> CalculoCesantiasResult:
        """Ejecuta el cálculo de cesantías"""
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        salario_base = Decimal(str(empleado.salario_base))
        
        if salario_base <= 0:
            raise ValidationError("El salario base debe ser mayor a cero")
        
        # Base de cálculo según Decreto 1045/1978
        # Incluye: salario + todos los factores constitutivos de salario
        base_mensual = (
            salario_base +
            self.gastos_representacion +
            self.subsidio_alimentacion +
            self.prima_tecnica +
            self.auxilio_transporte +
            self.bonificacion_servicios +
            self.horas_extras_promedio
        )
        
        # Las primas se prorratean (dividen entre 12)
        doceavas = (self.prima_servicios + self.prima_navidad + self.prima_vacaciones) / Decimal('12')
        
        base_calculo = base_mensual + doceavas
        
        # Cesantías: (base_calculo * días trabajados) / 360
        valor_cesantias = (base_calculo * Decimal(str(self.dias_laborados))) / Decimal(str(DIAS_ANIO))
        
        # Intereses sobre cesantías: 12% anual proporcional
        # (cesantías * días * 12%) / 360
        intereses_cesantias = (valor_cesantias * Decimal(str(self.dias_laborados)) * PRESTACIONES.INTERESES_CESANTIAS) / Decimal(str(DIAS_ANIO))
        
        return CalculoCesantiasResult(
            dias_laborados=self.dias_laborados,
            salario_base=salario_base,
            base_calculo=round(base_calculo, 2),
            valor_cesantias=round(valor_cesantias, 2),
            intereses_cesantias=round(intereses_cesantias, 2),
            factores_incluidos={
                'gastos_representacion': self.gastos_representacion,
                'subsidio_alimentacion': self.subsidio_alimentacion,
                'prima_tecnica': self.prima_tecnica,
                'auxilio_transporte': self.auxilio_transporte,
                'bonificacion_servicios': self.bonificacion_servicios,
                'prima_servicios': self.prima_servicios,
                'prima_navidad': self.prima_navidad,
                'prima_vacaciones': self.prima_vacaciones,
                'horas_extras_promedio': self.horas_extras_promedio,
            }
        )


class GuardarCalculoPrestacionUseCase:
    """
    Guardar el cálculo de una prestación en la base de datos.
    """
    
    def __init__(
        self,
        empleado_id: int,
        tipo_prestacion: str,  # vacaciones, prima_servicios, prima_navidad, cesantias
        fecha_calculo: date,
        dias_laborados: int,
        salario_base: Decimal,
        base_calculo: Decimal,
        valor_calculado: Decimal,
        factores: dict[str, Decimal],
        notas: str | None = None,
        usuario_id: int | None = None,
    ):
        self.empleado_id = empleado_id
        self.tipo_prestacion = tipo_prestacion
        self.fecha_calculo = fecha_calculo
        self.dias_laborados = dias_laborados
        self.salario_base = salario_base
        self.base_calculo = base_calculo
        self.valor_calculado = valor_calculado
        self.factores = factores
        self.notas = notas
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> CalculoPrestacion:
        """Guarda el cálculo de prestación"""
        # Obtener empleado para la empresa
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        # Crear el cálculo
        calculo = CalculoPrestacion.objects.create(
            empresa=empleado.empresa,
            empleado=empleado,
            tipo_prestacion=self.tipo_prestacion,
            fecha_calculo=self.fecha_calculo,
            dias_laborados=self.dias_laborados,
            salario_base=self.salario_base,
            base_calculo=self.base_calculo,
            valor_calculado=self.valor_calculado,
            notas=self.notas,
        )
        
        # Guardar detalles de factores
        for nombre, valor in self.factores.items():
            if valor > 0:
                DetalleCalculoPrestacion.objects.create(
                    calculo=calculo,
                    nombre_factor=nombre,
                    valor_factor=valor,
                )
        
        return calculo


class ObtenerCalculosPrestacionesUseCase:
    """
    Obtener histórico de cálculos de prestaciones de un empleado.
    Replica: prestaciones.getCalculosPrestacionesByEmpleado del repositorio original.
    """
    
    def __init__(self, empleado_id: int, tipo_prestacion: str | None = None):
        self.empleado_id = empleado_id
        self.tipo_prestacion = tipo_prestacion
    
    def ejecutar(self) -> list[dict]:
        """Lista los cálculos de prestaciones"""
        queryset = CalculoPrestacion.objects.filter(
            empleado_id=self.empleado_id
        ).prefetch_related('detalles')
        
        if self.tipo_prestacion:
            queryset = queryset.filter(tipo_prestacion=self.tipo_prestacion)
        
        return [
            {
                'id': c.id,
                'tipo_prestacion': c.tipo_prestacion,
                'fecha_calculo': c.fecha_calculo.isoformat(),
                'dias_laborados': c.dias_laborados,
                'salario_base': m2(c.salario_base),
                'base_calculo': m2(c.base_calculo),
                'valor_calculado': m2(c.valor_calculado),
                'estado': c.estado,
                'factores': [
                    {'nombre': d.nombre_factor, 'valor': m2(d.valor_factor)}
                    for d in c.detalles.all()
                ],
                'notas': c.notas,
            }
            for c in queryset.order_by('-fecha_calculo')
        ]


class ConsignarCesantiasUseCase:
    """
    Registrar consignación de cesantías al fondo.
    Replica: prestaciones.consignarCesantias del repositorio original.
    """
    
    def __init__(
        self,
        calculo_id: int,
        fecha_consignacion: date,
        valor_consignado: Decimal,
        numero_comprobante: str | None = None,
        notas: str | None = None,
        usuario_id: int | None = None,
    ):
        self.calculo_id = calculo_id
        self.fecha_consignacion = fecha_consignacion
        self.valor_consignado = valor_consignado
        self.numero_comprobante = numero_comprobante
        self.notas = notas
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> HistorialFondoCesantias:
        """Registra la consignación de cesantías"""
        try:
            calculo = CalculoPrestacion.objects.get(pk=self.calculo_id)
        except CalculoPrestacion.DoesNotExist:
            raise ValidationError("Cálculo de prestación no encontrado")
        
        if calculo.tipo_prestacion != 'cesantias':
            raise ValidationError("Solo se pueden consignar cálculos de cesantías")
        
        # Crear registro de consignación
        consignacion = HistorialFondoCesantias.objects.create(
            calculo_cesantias=calculo,
            fecha_consignacion=self.fecha_consignacion,
            valor_consignado=self.valor_consignado,
            numero_comprobante=self.numero_comprobante,
            notas=self.notas,
        )
        
        # Actualizar estado del cálculo
        calculo.estado = 'consignado'
        calculo.fecha_pago = self.fecha_consignacion
        calculo.save()

        return consignacion


# ============================================================
# LIQUIDACIÓN INDIVIDUAL DE PRESTACIONES SOCIALES
# ============================================================

class LiquidarPrestacionesIndividualesUseCase:
    """
    Liquida prestaciones individuales para un empleado.

    Tipos de liquidación:
    - por_periodo_activo: Empleado vinculado cumple aniversario laboral.
      Incluye: prima_vacaciones, bonificacion_servicios, bonificacion_recreacion,
               vacaciones o indemnizacion_vacaciones.
    - definitiva: Empleado se desvincula.
      Incluye todo lo anterior + prima_servicios, prima_navidad, cesantias, intereses.

    Flujo:
      simular()  → Calcula montos sin persistir (para preview en UI).
      ejecutar() → Persiste LiquidacionPrestaciones + actualiza PrestacionesSociales.
    """

    def __init__(
        self,
        empresa_id: int,
        empleado_id: int,
        tipo_liquidacion: str,
        fecha_corte: date | None = None,
        fecha_retiro: date | None = None,
        motivo_retiro: str | None = None,
        incluir_prima_vacaciones: bool = True,
        incluir_bonificacion_servicios: bool = True,
        incluir_bonificacion_recreacion: bool = True,
        incluir_vacaciones: bool = True,
        indemnizar_vacaciones: bool = False,
        incluir_prima_servicios: bool = True,
        incluir_prima_navidad: bool = True,
        incluir_cesantias: bool = True,
        incluir_intereses_cesantias: bool = True,
        observaciones: str | None = None,
    ):
        self.empresa_id = empresa_id
        self.empleado_id = empleado_id
        self.tipo_liquidacion = tipo_liquidacion
        self.fecha_corte = fecha_corte
        self.fecha_retiro = fecha_retiro
        self.motivo_retiro = motivo_retiro
        self.incluir_prima_vacaciones = incluir_prima_vacaciones
        self.incluir_bonificacion_servicios = incluir_bonificacion_servicios
        self.incluir_bonificacion_recreacion = incluir_bonificacion_recreacion
        self.incluir_vacaciones = incluir_vacaciones
        self.indemnizar_vacaciones = indemnizar_vacaciones
        self.incluir_prima_servicios = incluir_prima_servicios
        self.incluir_prima_navidad = incluir_prima_navidad
        self.incluir_cesantias = incluir_cesantias
        self.incluir_intereses_cesantias = incluir_intereses_cesantias
        self.observaciones = observaciones

    # --------------------------------------------------------
    # Helpers privados
    # --------------------------------------------------------

    def _get_empleado(self):
        from apps.nomina.infrastructure.models.empleados import Empleado
        try:
            return Empleado.objects.select_related('empresa').get(
                pk=self.empleado_id, empresa_id=self.empresa_id
            )
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")

    def _get_params(self, empresa, fecha_ref: date):
        from apps.comun.models import VigenciaFiscal
        from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
        vigencia = VigenciaFiscal.objects.filter(
            empresa=empresa, anio=fecha_ref.year
        ).first()
        if not vigencia:
            raise ValidationError(
                f"No existe vigencia fiscal {fecha_ref.year} para la empresa."
            )
        params = ParametroNomina.objects.filter(empresa=empresa, vigencia=vigencia).first()
        if not params:
            raise ValidationError(
                f"No hay parámetros de nómina para la vigencia {fecha_ref.year}."
            )
        return params

    def _get_o_crear_prestaciones_sociales(self, empleado, anio: int):
        from apps.nomina.infrastructure.models.prestaciones import PrestacionesSociales
        ps, _ = PrestacionesSociales.objects.get_or_create(
            empresa_id=self.empresa_id,
            empleado=empleado,
            anio=anio,
        )
        return ps

    def _calcular_dias_periodo(
        self, fecha_inicio: date, fecha_fin: date
    ) -> int:
        """
        Días entre fecha_inicio y fecha_fin en convención año comercial colombiano.
        El CST Art. 134 y D.L. 1045/1978 establecen que el año laboral = 360 días
        (12 meses × 30 días). Si el delta calendario supera 360 se capita a 360
        para que ninguna prestación proporcional exceda el valor de un año completo.
        """
        delta = fecha_fin - fecha_inicio
        return min(delta.days, 360)

    def _determinar_fecha_inicio_tipo(self, ps, tipo_key: str, empleado) -> date:
        """
        Retorna la fecha de inicio para calcular el período de un tipo de prestación.
        Usa la fecha del último pago si existe, o la fecha de ingreso del empleado.
        """
        fecha_ultimo_pago = getattr(ps, f'fecha_ultimo_pago_{tipo_key}', None)
        if fecha_ultimo_pago:
            return fecha_ultimo_pago
        return empleado.fecha_ingreso

    # --------------------------------------------------------
    # Método principal: simular
    # --------------------------------------------------------

    def simular(self) -> dict:
        """
        Calcula los montos de prestaciones sin persistir nada.
        Retorna dict con desglose por tipo y totales.
        """
        from apps.nomina.domain.calculos_prestaciones import (
            calcular_bonificacion_recreacion_proporcional,
            calcular_bonificacion_servicios_proporcional,
            calcular_cesantias_proporcional,
            calcular_doceavas_prestaciones,
            calcular_intereses_cesantias_proporcional,
            calcular_prima_navidad_proporcional,
            calcular_prima_servicios_proporcional,
            calcular_prima_vacaciones_proporcional,
        )

        empleado = self._get_empleado()
        fecha_ref = self.fecha_retiro if self.tipo_liquidacion == 'definitiva' else self.fecha_corte
        params = self._get_params(empleado.empresa, fecha_ref)
        ps = self._get_o_crear_prestaciones_sociales(empleado, fecha_ref.year)

        salario_base = empleado.salario_base
        smlmv = params.salario_minimo_mensual
        aux_transporte = params.auxilio_transporte_valor if empleado.subsidio_transporte else Decimal('0')
        otros_factores = Decimal('0')  # gastos de representación — extensible

        # Doceavas para efecto cascada (motor unificado)
        doceavas = calcular_doceavas_prestaciones(
            salario_base, aux_transporte, otros_factores, smlmv,
        )
        doceava_bonif = doceavas['doceava_bonificacion']
        doceava_prima_srv = doceavas['doceava_prima_servicios']
        doceava_prima_vac = doceavas['doceava_prima_vacaciones']
        doceava_prima_nav = doceavas['doceava_prima_navidad']
        es_nivel_alto = doceavas['es_nivel_alto']

        # Base para prima vacaciones (usada en bonificación recreación)
        prima_vac_base = salario_base + aux_transporte + doceava_bonif + doceava_prima_srv

        # Calcular días de cada prestación
        def dias(tipo_key: str) -> int:
            fi = self._determinar_fecha_inicio_tipo(ps, tipo_key, empleado)
            return self._calcular_dias_periodo(fi, fecha_ref)

        # ── Prestaciones individuales (siempre presentes) ──
        dias_bonif_srv = dias('bonificacion_servicios')
        dias_bonif_rec = dias('bonificacion_recreacion')
        dias_prima_vac = dias('prima_servicios')  # misma fecha de corte que prima vacaciones
        dias_vacaciones = dias('vacaciones')

        val_bonificacion_servicios = (
            calcular_bonificacion_servicios_proporcional(
                salario_base, otros_factores, es_nivel_alto, dias_bonif_srv
            ) if self.incluir_bonificacion_servicios and dias_bonif_srv > 0 else Decimal('0')
        )
        val_bonificacion_recreacion = (
            calcular_bonificacion_recreacion_proporcional(prima_vac_base, dias_bonif_rec)
            if self.incluir_bonificacion_recreacion and dias_bonif_rec > 0 else Decimal('0')
        )
        val_prima_vacaciones = (
            calcular_prima_vacaciones_proporcional(
                salario_base, aux_transporte, doceava_bonif, doceava_prima_srv, dias_prima_vac
            ) if self.incluir_prima_vacaciones and dias_prima_vac > 0 else Decimal('0')
        )
        # Vacaciones: disfrute (15 días hábiles/año) o indemnización (21 días calendario/año)
        # Sector público colombiano — Decreto 1045/1978 arts. 8-31
        # En indemnización se reconocen los sábados y domingos comprendidos en el período
        # (3 semanas × 7 días = 21 días calendario vs 15 días hábiles).
        val_vacaciones = Decimal('0')
        dias_factor_vac = Decimal('21') if self.indemnizar_vacaciones else Decimal('15')
        if self.incluir_vacaciones and dias_vacaciones > 0:
            # Fórmula: (salario / 30) × (días_trabajados × factor / 360)
            # Equivalente: (salario × factor × días_trabajados) / (30 × 360)
            # D.L. 1045/1978 arts. 8-31 — salario diario = salario_mensual / 30
            val_vacaciones = (
                salario_base * dias_factor_vac * Decimal(str(dias_vacaciones))
            ) / (Decimal('30') * Decimal('360'))
            val_vacaciones = val_vacaciones.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

        # ── Prestaciones colectivas proporcionales (solo en definitiva) ──
        val_prima_servicios = Decimal('0')
        val_prima_navidad = Decimal('0')
        val_cesantias = Decimal('0')
        val_intereses_cesantias = Decimal('0')

        if self.tipo_liquidacion == 'definitiva':
            dias_ps = dias('prima_servicios')
            dias_pn = dias('prima_servicios')  # prima navidad misma base
            dias_ces = dias('cesantias') if ps.fecha_ultimo_pago_cesantias else self._calcular_dias_periodo(empleado.fecha_ingreso, fecha_ref)

            if self.incluir_prima_servicios and dias_ps > 0:
                val_prima_servicios = calcular_prima_servicios_proporcional(
                    salario_base, aux_transporte, otros_factores,
                    doceava_bonif, dias_ps,
                )

            if self.incluir_prima_navidad and dias_pn > 0:
                val_prima_navidad = calcular_prima_navidad_proporcional(
                    salario_base, aux_transporte + otros_factores,
                    doceava_bonif, doceava_prima_srv, doceava_prima_vac,
                    dias_pn
                )

            if self.incluir_cesantias and dias_ces > 0:
                val_cesantias = calcular_cesantias_proporcional(
                    salario_base, aux_transporte, otros_factores,
                    doceava_bonif, doceava_prima_srv, doceava_prima_vac, doceava_prima_nav,
                    dias_ces
                )

            if self.incluir_intereses_cesantias and val_cesantias > 0 and dias_ces > 0:
                val_intereses_cesantias = calcular_intereses_cesantias_proporcional(
                    val_cesantias, dias_ces
                )

        total_bruto = (
            val_prima_vacaciones + val_bonificacion_servicios + val_bonificacion_recreacion +
            val_vacaciones + val_prima_servicios + val_prima_navidad +
            val_cesantias + val_intereses_cesantias
        )

        # ── Desglose para visualización en UI ──
        # Expone los valores intermedios del cálculo para que el frontend
        # pueda mostrar la fórmula completa según la normativa colombiana.
        desglose: dict = {}

        if val_prima_vacaciones > 0:
            desglose['prima_vacaciones'] = {
                'dias': dias_prima_vac,
                'base_calculo': m2(prima_vac_base),
                'componentes': {
                    'salario_base': m2(salario_base),
                    'auxilio_transporte': m2(aux_transporte),
                    'doceava_bonificacion': m2(doceava_bonif),
                    'doceava_prima_servicios': m2(doceava_prima_srv),
                },
                'formula': f'(Base × {dias_prima_vac} × 15) / 10.800',
                'norma': 'D.L. 1045/1978 arts. 25-34',
            }

        if val_bonificacion_servicios > 0:
            porcentaje_bonif = 35 if es_nivel_alto else 50
            base_bonif = salario_base + otros_factores
            umbral_val = float(getattr(params, 'umbral_bonificacion_servicios', 0) or 0)
            desglose['bonificacion_servicios'] = {
                'dias': dias_bonif_srv,
                'base_calculo': m2(base_bonif),
                'componentes': {
                    'salario_base': m2(salario_base),
                    'otros_factores_salariales': m2(otros_factores),
                },
                'porcentaje': porcentaje_bonif,
                'nivel_salarial': 'alto' if es_nivel_alto else 'bajo',
                'umbral': umbral_val,
                'formula': f'(Base × {porcentaje_bonif}% × {dias_bonif_srv}) / 360',
                'norma': 'Dto. 473/2022 / Dto. 620/2025',
            }

        if val_bonificacion_recreacion > 0:
            desglose['bonificacion_recreacion'] = {
                'dias': dias_bonif_rec,
                'base_calculo': m2(prima_vac_base),
                'componentes': {
                    'salario_base': m2(salario_base),
                    'auxilio_transporte': m2(aux_transporte),
                    'doceava_bonificacion': m2(doceava_bonif),
                    'doceava_prima_servicios': m2(doceava_prima_srv),
                },
                'formula': f'(Base × {dias_bonif_rec} × 2) / 10.800',
                'norma': 'Dto. 330/2018 art. 16',
            }

        if val_vacaciones > 0:
            factor_int = int(dias_factor_vac)
            dias_vac_prop = float(Decimal(str(dias_vacaciones)) * dias_factor_vac / Decimal('360'))
            tipo_vac = 'Indemnización en dinero (21 días calendario/año)' if self.indemnizar_vacaciones else 'Días disfrutados (15 días hábiles/año)'
            desglose['vacaciones'] = {
                'dias_trabajados': dias_vacaciones,
                'dias_proporcionales': round(dias_vac_prop, 2),
                'salario_base': m2(salario_base),
                'tipo_liquidacion': tipo_vac,
                'dias_por_anio': factor_int,
                'formula': f'(Salario × {factor_int} × {dias_vacaciones}) / (30 × 360)',
                'norma': 'D.L. 1045/1978 arts. 8-31',
            }

        if val_prima_servicios > 0:
            dias_ps = dias('prima_servicios')
            base_ps = salario_base + aux_transporte + otros_factores + doceava_bonif
            desglose['prima_servicios'] = {
                'dias': dias_ps,
                'base_calculo': m2(base_ps),
                'componentes': {
                    'salario_base': m2(salario_base),
                    'auxilio_transporte': m2(aux_transporte),
                    'otros_factores': m2(otros_factores),
                    'doceava_bonificacion': m2(doceava_bonif),
                },
                'formula': f'(Base × {dias_ps} × 15) / 10.800',
                'norma': 'D.L. 1042/1978 art. 59',
            }

        if val_prima_navidad > 0:
            dias_pn = dias('prima_servicios')
            base_pn = salario_base + aux_transporte + otros_factores + doceava_bonif + doceava_prima_srv + doceava_prima_vac
            desglose['prima_navidad'] = {
                'dias': dias_pn,
                'base_calculo': m2(base_pn),
                'componentes': {
                    'salario_base': m2(salario_base),
                    'auxilio_transporte': m2(aux_transporte),
                    'otros_factores': m2(otros_factores),
                    'doceava_bonificacion': m2(doceava_bonif),
                    'doceava_prima_servicios': m2(doceava_prima_srv),
                    'doceava_prima_vacaciones': m2(doceava_prima_vac),
                },
                'formula': f'(Base × {dias_pn}) / 360',
                'norma': 'Dto. 330/2018',
            }

        if val_cesantias > 0:
            dias_ces = dias('cesantias') if ps.fecha_ultimo_pago_cesantias else self._calcular_dias_periodo(empleado.fecha_ingreso, fecha_ref)
            base_ces = salario_base + aux_transporte + otros_factores + doceava_bonif + doceava_prima_srv + doceava_prima_vac + doceava_prima_nav
            desglose['cesantias'] = {
                'dias': dias_ces,
                'base_calculo': m2(base_ces),
                'componentes': {
                    'salario_base': m2(salario_base),
                    'auxilio_transporte': m2(aux_transporte),
                    'otros_factores': m2(otros_factores),
                    'doceava_bonificacion': m2(doceava_bonif),
                    'doceava_prima_servicios': m2(doceava_prima_srv),
                    'doceava_prima_vacaciones': m2(doceava_prima_vac),
                    'doceava_prima_navidad': m2(doceava_prima_nav),
                },
                'formula': f'(Base × {dias_ces}) / 360',
                'norma': 'D.L. 1045/1978 art. 45',
            }

        if val_intereses_cesantias > 0:
            dias_ces_int = dias('cesantias') if ps.fecha_ultimo_pago_cesantias else self._calcular_dias_periodo(empleado.fecha_ingreso, fecha_ref)
            desglose['intereses_cesantias'] = {
                'dias': dias_ces_int,
                'cesantias_base': m2(val_cesantias),
                'tasa_anual': '12%',
                'formula': f'(Cesantías × {dias_ces_int} × 12%) / 360',
                'norma': 'D.L. 1045/1978 art. 46',
            }

        return {
            'empleado_id': self.empleado_id,
            'tipo_liquidacion': self.tipo_liquidacion,
            'fecha_inicio': empleado.fecha_ingreso.isoformat(),
            'fecha_fin': fecha_ref.isoformat(),
            'salario_base': m2(salario_base),
            'prima_vacaciones': m2(val_prima_vacaciones),
            'bonificacion_servicios': m2(val_bonificacion_servicios),
            'bonificacion_recreacion': m2(val_bonificacion_recreacion),
            'vacaciones': m2(val_vacaciones),
            'prima_servicios': m2(val_prima_servicios),
            'prima_navidad': m2(val_prima_navidad),
            'cesantias': m2(val_cesantias),
            'intereses_cesantias': m2(val_intereses_cesantias),
            'total_bruto': m2(total_bruto),
            'deducciones': 0.0,
            'total_neto': m2(total_bruto),
            'desglose': desglose,
        }

    # --------------------------------------------------------
    # Método principal: ejecutar
    # --------------------------------------------------------

    @transaction.atomic
    def ejecutar(self):
        """
        Persiste la liquidación y actualiza los acumulados del empleado.
        Retorna el objeto LiquidacionPrestaciones creado.
        """
        from apps.nomina.infrastructure.models.prestaciones import LiquidacionPrestaciones

        montos = self.simular()
        empleado = self._get_empleado()
        fecha_ref = self.fecha_retiro if self.tipo_liquidacion == 'definitiva' else self.fecha_corte

        liquidacion = LiquidacionPrestaciones.objects.create(
            empresa_id=self.empresa_id,
            empleado=empleado,
            tipo=self.tipo_liquidacion,
            fecha_inicio=empleado.fecha_ingreso,
            fecha_fin=fecha_ref,
            fecha_liquidacion=fecha_ref,
            fecha_procesamiento=date.today(),
            motivo_retiro=self.motivo_retiro,
            tipo_ajuste='inicial',
            prima_vacaciones=Decimal(str(montos['prima_vacaciones'])),
            bonificacion_servicios=Decimal(str(montos['bonificacion_servicios'])),
            bonificacion_recreacion=Decimal(str(montos['bonificacion_recreacion'])),
            vacaciones=Decimal(str(montos['vacaciones'])),
            prima_servicios=Decimal(str(montos['prima_servicios'])),
            prima_navidad=Decimal(str(montos['prima_navidad'])),
            cesantias=Decimal(str(montos['cesantias'])),
            intereses_cesantias=Decimal(str(montos['intereses_cesantias'])),
            total_bruto=Decimal(str(montos['total_bruto'])),
            deducciones=Decimal('0'),
            total_neto=Decimal(str(montos['total_neto'])),
            estado='aprobada',
            observaciones=self.observaciones,
            desglose_calculo=montos.get('desglose', {}),
        )

        # Actualizar PrestacionesSociales: fechas de último pago
        ps = self._get_o_crear_prestaciones_sociales(empleado, fecha_ref.year)
        if montos['prima_vacaciones'] > 0:
            ps.prima_vacaciones_acumulada += Decimal(str(montos['prima_vacaciones']))
        if montos['bonificacion_servicios'] > 0:
            ps.bonificacion_servicios_acumulada += Decimal(str(montos['bonificacion_servicios']))
            ps.fecha_ultimo_pago_bonificacion_servicios = fecha_ref
        if montos['bonificacion_recreacion'] > 0:
            ps.bonificacion_recreacion_acumulada += Decimal(str(montos['bonificacion_recreacion']))
            ps.fecha_ultimo_pago_bonificacion_recreacion = fecha_ref
        if montos['vacaciones'] > 0:
            ps.fecha_ultimo_pago_vacaciones = fecha_ref
        if montos['prima_servicios'] > 0:
            ps.prima_servicios_acumulada += Decimal(str(montos['prima_servicios']))
            ps.fecha_ultimo_pago_prima_servicios = fecha_ref
        ps.save()

        return liquidacion


# ============================================================
# RELIQUIDACIÓN DE PRESTACIONES POR RETROACTIVO SALARIAL
# ============================================================

class ReliquidarPrestacionesPorRetroactivoUseCase:
    """
    Calcula y persiste la diferencia de prestaciones ya pagadas cuando se
    aplica un retroactivo salarial.

    Busca las liquidaciones APROBADAS/PAGADAS del empleado en la vigencia,
    identifica cuáles prestaciones se pagaron con el salario anterior,
    recalcula con el salario nuevo y genera una liquidación de ajuste
    vinculada a la liquidación original.

    Decreto 1045/1978 arts. 17, 33, 45 — los factores salariales se toman
    "al momento del disfrute/pago". Cuando hay decreto retroactivo, el
    salario legal ERA el nuevo desde la fecha de vigencia del decreto.
    """

    def __init__(
        self,
        empresa_id: int,
        empleado_id: int,
        liquidacion_origen_id: int,
        salario_anterior: Decimal,
        salario_nuevo: Decimal,
        auxilio_transporte_anterior: Decimal = Decimal('0'),
        auxilio_transporte_nuevo: Decimal = Decimal('0'),
        otros_factores_anterior: Decimal = Decimal('0'),
        otros_factores_nuevo: Decimal = Decimal('0'),
        observaciones: str | None = None,
    ):
        self.empresa_id = empresa_id
        self.empleado_id = empleado_id
        self.liquidacion_origen_id = liquidacion_origen_id
        self.salario_anterior = salario_anterior
        self.salario_nuevo = salario_nuevo
        self.auxilio_transporte_anterior = auxilio_transporte_anterior
        self.auxilio_transporte_nuevo = auxilio_transporte_nuevo
        self.otros_factores_anterior = otros_factores_anterior
        self.otros_factores_nuevo = otros_factores_nuevo
        self.observaciones = observaciones

    def _get_liquidacion_origen(self):
        from apps.nomina.infrastructure.models.prestaciones import LiquidacionPrestaciones
        try:
            return LiquidacionPrestaciones.objects.get(
                pk=self.liquidacion_origen_id,
                empresa_id=self.empresa_id,
                empleado_id=self.empleado_id,
            )
        except LiquidacionPrestaciones.DoesNotExist:
            raise ValidationError("Liquidación origen no encontrada")

    def simular(self) -> dict:
        """
        Calcula las diferencias sin persistir.
        Retorna dict con desglose por concepto y totales.
        """
        from apps.nomina.domain.calculos_prestaciones import (
            calcular_retroactivo_prestaciones,
        )
        from apps.nomina.infrastructure.models.empleados import Empleado

        liq = self._get_liquidacion_origen()

        if liq.estado == 'anulada':
            raise ValidationError("No se puede reliquidar una liquidación anulada")

        try:
            empleado = Empleado.objects.get(
                pk=self.empleado_id, empresa_id=self.empresa_id
            )
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")

        from apps.comun.models import VigenciaFiscal
        from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
        vigencia = VigenciaFiscal.objects.filter(
            empresa_id=self.empresa_id, anio=liq.fecha_liquidacion.year
        ).first()
        if not vigencia:
            raise ValidationError(
                f"No existe vigencia fiscal {liq.fecha_liquidacion.year}"
            )
        params = ParametroNomina.objects.filter(
            empresa_id=self.empresa_id, vigencia=vigencia
        ).first()
        if not params:
            raise ValidationError(
                f"No hay parámetros de nómina para la vigencia {liq.fecha_liquidacion.year}"
            )

        # Construir dict de prestaciones pagadas a partir de la liquidación origen
        prestaciones_pagadas: dict[str, Any] = {}

        campos_dias = {
            'bonificacion_servicios': 'bonificacion_servicios',
            'bonificacion_recreacion': 'bonificacion_recreacion',
            'prima_vacaciones': 'prima_vacaciones',
            'vacaciones': 'vacaciones',
            'prima_navidad': 'prima_navidad',
            'prima_servicios': 'prima_servicios',
            'cesantias': 'cesantias',
            'intereses_cesantias': 'intereses_cesantias',
        }

        dias_periodo = (liq.fecha_fin - liq.fecha_inicio).days

        for key, campo in campos_dias.items():
            valor = getattr(liq, campo, Decimal('0'))
            if valor and valor > 0:
                prestaciones_pagadas[key] = {
                    'valor_pagado': valor,
                    'dias_periodo': dias_periodo,
                }

        if not prestaciones_pagadas:
            return {
                'liquidacion_origen_id': liq.pk,
                'total_retroactivo_prestaciones': Decimal('0'),
                'mensaje': 'No hay prestaciones pagadas para reliquidar',
                'desglose': {},
            }

        resultado = calcular_retroactivo_prestaciones(
            salario_anterior=self.salario_anterior,
            salario_nuevo=self.salario_nuevo,
            auxilio_transporte_anterior=self.auxilio_transporte_anterior,
            auxilio_transporte_nuevo=self.auxilio_transporte_nuevo,
            otros_factores_anterior=self.otros_factores_anterior,
            otros_factores_nuevo=self.otros_factores_nuevo,
            smlmv=params.salario_minimo_mensual,
            prestaciones_pagadas=prestaciones_pagadas,
        )

        resultado['liquidacion_origen_id'] = liq.pk
        resultado['empleado_id'] = self.empleado_id
        resultado['fecha_inicio'] = liq.fecha_inicio.isoformat()
        resultado['fecha_fin'] = liq.fecha_fin.isoformat()
        return resultado

    @transaction.atomic
    def ejecutar(self):
        """
        Persiste la liquidación de ajuste por retroactivo y actualiza acumulados.
        Retorna el objeto LiquidacionPrestaciones creado.
        """
        from apps.nomina.infrastructure.models.prestaciones import (
            LiquidacionPrestaciones,
            PrestacionesSociales,
        )

        resultado = self.simular()
        total = resultado.get('total_retroactivo_prestaciones', Decimal('0'))

        if total <= 0:
            raise ValidationError(
                "El retroactivo no genera diferencia positiva. "
                "No se crea liquidación de ajuste."
            )

        liq_origen = self._get_liquidacion_origen()

        liq_ajuste = LiquidacionPrestaciones.objects.create(
            empresa_id=self.empresa_id,
            empleado_id=self.empleado_id,
            tipo=liq_origen.tipo,
            fecha_inicio=liq_origen.fecha_inicio,
            fecha_fin=liq_origen.fecha_fin,
            fecha_liquidacion=liq_origen.fecha_liquidacion,
            fecha_procesamiento=date.today(),
            motivo_retiro=liq_origen.motivo_retiro,
            tipo_ajuste='retroactivo',
            liquidacion_origen=liq_origen,
            bonificacion_servicios=resultado.get('retroactivo_bonificacion_servicios', Decimal('0')),
            bonificacion_recreacion=resultado.get('retroactivo_bonificacion_recreacion', Decimal('0')),
            prima_vacaciones=resultado.get('retroactivo_prima_vacaciones', Decimal('0')),
            vacaciones=resultado.get('retroactivo_vacaciones', Decimal('0')),
            prima_navidad=resultado.get('retroactivo_prima_navidad', Decimal('0')),
            prima_servicios=resultado.get('retroactivo_prima_servicios', Decimal('0')),
            cesantias=resultado.get('retroactivo_cesantias', Decimal('0')),
            intereses_cesantias=resultado.get('retroactivo_intereses_cesantias', Decimal('0')),
            total_bruto=total,
            deducciones=Decimal('0'),
            total_neto=total,
            estado='aprobada',
            observaciones=self.observaciones or f'Ajuste por retroactivo salarial — Liq. origen #{liq_origen.pk}',
        )

        # Actualizar acumulados en PrestacionesSociales
        ps, _ = PrestacionesSociales.objects.get_or_create(
            empresa_id=self.empresa_id,
            empleado_id=self.empleado_id,
            anio=liq_origen.fecha_liquidacion.year,
        )
        desglose = resultado.get('desglose', {})
        if 'bonificacion_servicios' in desglose:
            ps.bonificacion_servicios_acumulada += desglose['bonificacion_servicios']['diferencia']
        if 'bonificacion_recreacion' in desglose:
            ps.bonificacion_recreacion_acumulada += desglose['bonificacion_recreacion']['diferencia']
        if 'prima_vacaciones' in desglose:
            ps.prima_vacaciones_acumulada += desglose['prima_vacaciones']['diferencia']
        if 'prima_servicios' in desglose:
            ps.prima_servicios_acumulada += desglose['prima_servicios']['diferencia']
        if 'cesantias' in desglose:
            ps.cesantias_acumuladas += desglose['cesantias']['diferencia']
        if 'intereses_cesantias' in desglose:
            ps.intereses_cesantias_acumulados += desglose['intereses_cesantias']['diferencia']
        ps.save()

        return liq_ajuste
