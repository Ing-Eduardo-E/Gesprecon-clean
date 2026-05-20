"""
CASOS DE USO: Gestión de Retroactivos Salariales
Réplica de: temp_nomina_repo/server/retroactivos/retroactivosRouter.ts

Simulación y aplicación de retroactivos por incrementos salariales.
"""
import logging
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from apps.comun.utils.money import m2
from apps.nomina.domain.calculos_prestaciones import (
    calcular_cesantias_proporcional,
    calcular_doceavas_prestaciones,
    calcular_intereses_cesantias_proporcional,
)
from apps.nomina.domain.services.calculos_nomina_service import calcular_aportes_patronales
from apps.nomina.infrastructure.models.empleados import Empleado
from apps.nomina.infrastructure.models.nomina import PeriodoNomina
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from apps.nomina.infrastructure.models.retroactivos import (
    DetalleRetroactivo,
    SimulacionRetroactivo,
)
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone


class EstadoSimulacion:
    """Estados posibles de una simulación de retroactivo"""
    BORRADOR = 'borrador'
    SIMULANDO = 'simulando'
    SIMULADO = 'simulado'
    REVISION = 'revision'
    APROBADO = 'aprobado'
    APLICANDO = 'aplicando'
    APLICADO = 'aplicado'
    CANCELADO = 'cancelado'
    ERROR = 'error'


@dataclass
class ConfiguracionAumento:
    """Configuración para el cálculo de retroactivos"""
    tipo: str  # porcentaje_uniforme, escala_grado, tabla_salarial, nivelacion, aumento_smlmv
    fecha_vigencia: date
    fecha_decreto: date
    numero_decreto: str | None = None
    porcentaje_aumento: Decimal | None = None
    nuevo_smlmv: int | None = None
    nuevo_auxilio_transporte: int | None = None
    aplicar_auxilio_transporte: bool = True
    incluir_retirados: bool = False
    porcentaje_auxilio_transporte: Decimal | None = None
    porcentaje_subsidio_alimentacion: Decimal | None = None
    porcentaje_auxilio_conectividad: Decimal | None = None


@dataclass
class FiltroEmpleados:
    """Filtro para seleccionar empleados afectados"""
    departamentos: list[str] | None = None
    centros_costos: list[str] | None = None
    cargos: list[str] | None = None
    rango_salarial_min: Decimal | None = None
    rango_salarial_max: Decimal | None = None
    empleados_ids: list[int] | None = None
    excluir_empleados_ids: list[int] | None = None


@dataclass
class ResultadoRetroactivo:
    """Resultado del cálculo de retroactivo para un empleado"""
    empleado_id: int
    empleado_nombre: str
    salario_anterior: Decimal
    salario_nuevo: Decimal
    diferencia_mensual: Decimal
    meses_retroactivo: int
    total_retroactivo: Decimal
    diferencia_seguridad_social: Decimal
    diferencia_provisiones: Decimal


class CrearSimulacionRetroactivoUseCase:
    """
    Crear una nueva simulación de retroactivo.
    Replica: retroactivos.crearSimulacion del repositorio original.
    """

    def __init__(
        self,
        empresa_id: int,
        configuracion: ConfiguracionAumento,
        fecha_desde: date,
        fecha_hasta: date,
        nombre: str,
        descripcion: str = '',
        empleado_ids: list[int] | None = None,
        filtro_empleados: FiltroEmpleados | None = None,
        usuario_id: int | None = None,
    ):
        self.empresa_id = empresa_id
        self.configuracion = configuracion
        self.fecha_desde = fecha_desde
        self.fecha_hasta = fecha_hasta
        self.nombre = nombre
        self.descripcion = descripcion
        self.empleado_ids = empleado_ids or []
        self.filtro_empleados = filtro_empleados
        self.usuario_id = usuario_id

    def _validar_configuracion(self):
        """Valida la configuración del retroactivo"""
        if self.configuracion.tipo == 'porcentaje_uniforme':
            if not self.configuracion.porcentaje_aumento:
                raise ValidationError("El porcentaje de aumento es requerido")
            if self.configuracion.porcentaje_aumento <= 0:
                raise ValidationError("El porcentaje de aumento debe ser mayor a cero")

        if self.configuracion.tipo == 'aumento_smlmv':
            if not self.configuracion.nuevo_smlmv:
                raise ValidationError("El nuevo SMLMV es requerido")

        if self.fecha_desde > date.today():
            raise ValidationError("La fecha_desde no puede ser futura")

    @transaction.atomic
    def ejecutar(self) -> SimulacionRetroactivo:
        """Crea la simulación de retroactivo"""
        self._validar_configuracion()

        simulacion = SimulacionRetroactivo.objects.create(
            empresa_id=self.empresa_id,
            nombre=self.nombre,
            descripcion=self.descripcion,
            tipo_aumento=self.configuracion.tipo,
            fecha_desde=self.fecha_desde,
            fecha_hasta=self.fecha_hasta,
            fecha_vigencia=self.configuracion.fecha_vigencia,
            fecha_decreto=self.configuracion.fecha_decreto,
            numero_decreto=self.configuracion.numero_decreto,
            porcentaje_aumento=self.configuracion.porcentaje_aumento,
            nuevo_smlmv=self.configuracion.nuevo_smlmv,
            nuevo_auxilio_transporte=self.configuracion.nuevo_auxilio_transporte,
            incluir_retirados=self.configuracion.incluir_retirados,
            porcentaje_auxilio_transporte=self.configuracion.porcentaje_auxilio_transporte,
            porcentaje_subsidio_alimentacion=self.configuracion.porcentaje_subsidio_alimentacion,
            porcentaje_auxilio_conectividad=self.configuracion.porcentaje_auxilio_conectividad,
            empleados_ids=self.empleado_ids,
            estado=EstadoSimulacion.BORRADOR,
        )

        return simulacion


class EjecutarSimulacionRetroactivoUseCase:
    """
    Ejecutar una simulación de retroactivo.
    Calcula los valores para cada empleado afectado.
    Replica: retroactivos.ejecutarSimulacion del repositorio original.
    """
    
    def __init__(self, simulacion_id: int, usuario_id: int | None = None):
        self.simulacion_id = simulacion_id
        self.usuario_id = usuario_id
    
    def _obtener_empleados(self, simulacion: SimulacionRetroactivo) -> list[Empleado]:
        """Obtiene los empleados afectados por el retroactivo.
        Si se especifican empleados_ids, filtra solo esos empleados.
        De lo contrario, usa todos los activos (o incluidos retirados) en la fecha_desde.
        """
        queryset = Empleado.objects.filter(empresa_id=simulacion.empresa_id)

        if simulacion.empleados_ids:
            # Filtro por empleados específicos — ignora incluir_retirados
            ids_solicitados = set(simulacion.empleados_ids)
            queryset = queryset.filter(id__in=ids_solicitados)
            ids_encontrados = set(queryset.values_list('id', flat=True))
            ids_no_encontrados = ids_solicitados - ids_encontrados
            if ids_no_encontrados:
                import logging
                logging.getLogger(__name__).warning(
                    f'Retroactivo {simulacion.id}: empleados no encontrados en empresa '
                    f'{simulacion.empresa_id}: {sorted(ids_no_encontrados)}'
                )
        else:
            if not simulacion.incluir_retirados:
                queryset = queryset.filter(estado='activo')
            else:
                # Activos + retirados que lo fueron DURANTE el período (no antes de que empezara)
                from django.db.models import Q
                queryset = queryset.filter(
                    Q(estado='activo') |
                    Q(estado='retirado', fecha_retiro__isnull=False,
                      fecha_retiro__gte=simulacion.fecha_desde)
                )
            # Empleados que ya estaban ingresados al inicio del período
            queryset = queryset.filter(fecha_ingreso__lte=simulacion.fecha_desde)

        return list(queryset.select_related('beneficiario'))

    def _calcular_meses_retroactivo(self, simulacion: SimulacionRetroactivo) -> int:
        """Calcula los meses de retroactivo entre fecha_desde y fecha_hasta (ambos inclusive).
        Usa las fechas del período, no la fecha de hoy.
        """
        fecha_inicio = simulacion.fecha_desde
        fecha_fin = simulacion.fecha_hasta
        meses = (fecha_fin.year - fecha_inicio.year) * 12 + (fecha_fin.month - fecha_inicio.month) + 1
        return max(1, meses)
    
    def _calcular_nuevo_salario(
        self,
        simulacion: SimulacionRetroactivo,
        salario_actual: Decimal,
        params_anuales: 'ParametroNomina',
    ) -> Decimal:
        """Calcula el nuevo salario según el tipo de aumento.
        Retorna siempre entero sin decimales (salarios en pesos colombianos).
        """
        from decimal import ROUND_HALF_UP

        if simulacion.tipo_aumento == 'porcentaje_uniforme':
            resultado = salario_actual * (1 + simulacion.porcentaje_aumento)
            return resultado.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

        if simulacion.tipo_aumento == 'aumento_smlmv':
            # SMLMV del año del retroactivo (el nuevo valor configurado en params)
            smlmv_anterior = params_anuales.salario_minimo_mensual
            if simulacion.nuevo_smlmv and salario_actual <= smlmv_anterior:
                return Decimal(str(simulacion.nuevo_smlmv))
            if simulacion.nuevo_smlmv:
                proporcion = salario_actual / smlmv_anterior
                resultado = Decimal(str(simulacion.nuevo_smlmv)) * proporcion
                return resultado.quantize(Decimal('1'), rounding=ROUND_HALF_UP)

        return salario_actual

    def _obtener_parametro_nomina(self, empresa, anio: int) -> ParametroNomina:
        """
        Obtiene ParametroNomina para la empresa y año dados.
        Lanza ValidationError si no existen parámetros configurados.
        """
        from apps.comun.models import VigenciaFiscal
        vigencia = VigenciaFiscal.objects.filter(empresa=empresa, anio=anio).first()
        if not vigencia:
            raise ValidationError(
                f"No existe vigencia fiscal {anio} para la empresa. "
                "Cree la vigencia antes de ejecutar retroactivos."
            )
        params = ParametroNomina.objects.filter(empresa=empresa, vigencia=vigencia).first()
        if not params:
            raise ValidationError(
                f"No hay parámetros de nómina configurados para la vigencia {anio}. "
                "Configure los parámetros en Configuración → Parámetros de Nómina."
            )
        return params

    def _calcular_diferencia_auxilios(
        self,
        simulacion: SimulacionRetroactivo,
        empleado,
        meses: int,
        params_anuales,
    ) -> dict:
        """
        Calcula el retroactivo de auxilios para un empleado.
        Solo aplica si el empleado tiene el flag activo Y la simulación tiene un % definido.
        Retorna dict con diferencia total por componente (ya multiplicada por meses).
        """
        from decimal import ROUND_HALF_UP

        resultado = {
            'diferencia_auxilio_transporte': Decimal('0'),
            'diferencia_subsidio_alimentacion': Decimal('0'),
            'diferencia_auxilio_conectividad': Decimal('0'),
        }

        if params_anuales is None:
            return resultado

        componentes = [
            (
                empleado.subsidio_transporte,
                simulacion.porcentaje_auxilio_transporte,
                Decimal(str(params_anuales.auxilio_transporte_valor)),
                'diferencia_auxilio_transporte',
            ),
            (
                empleado.subsidio_alimentacion,
                simulacion.porcentaje_subsidio_alimentacion,
                Decimal(str(params_anuales.subsidio_alimentacion_valor or 0)),
                'diferencia_subsidio_alimentacion',
            ),
            (
                empleado.auxilio_conectividad,
                simulacion.porcentaje_auxilio_conectividad,
                Decimal(str(params_anuales.auxilio_conectividad_valor or 0)),
                'diferencia_auxilio_conectividad',
            ),
        ]

        for tiene_beneficio, porcentaje, valor_actual, campo in componentes:
            if tiene_beneficio and porcentaje is not None and valor_actual > 0:
                nuevo_valor = valor_actual * (1 + porcentaje)
                diferencia_mensual = (nuevo_valor - valor_actual).quantize(
                    Decimal('1'), rounding=ROUND_HALF_UP
                )
                resultado[campo] = diferencia_mensual * meses

        return resultado

    @staticmethod
    def _calcular_fsp_retroactivo(
        salario_nuevo,
        diferencia_mensual,
        meses: int,
        smlmv: int,
    ) -> dict:
        """
        Calcula FSP del retroactivo.
        El umbral se verifica con salario_nuevo; la base es diferencia_mensual × meses.
        """
        ibc_retro = int(diferencia_mensual) * meses
        ratio = float(salario_nuevo) / smlmv

        fsp_solidaridad = 0
        if ratio > 4:
            fsp_solidaridad = round(ibc_retro * 0.01)

        fsp_subsistencia = 0
        if ratio > 16:
            if ratio < 17:
                tasa = 0.002
            elif ratio < 18:
                tasa = 0.004
            elif ratio < 19:
                tasa = 0.006
            elif ratio < 20:
                tasa = 0.008
            else:
                tasa = 0.010
            fsp_subsistencia = round(ibc_retro * tasa)

        return {
            'fsp_solidaridad': Decimal(str(fsp_solidaridad)),
            'fsp_subsistencia': Decimal(str(fsp_subsistencia)),
        }

    @staticmethod
    def _obtener_clase_riesgo_arl(empleado) -> str:
        """Retorna clase de riesgo ARL del empleado, defecto 'I'."""
        clase = getattr(empleado, 'clase_riesgo_arl', None)
        return clase if clase in ('I', 'II', 'III', 'IV', 'V') else 'I'

    @staticmethod
    def _generar_filas_pila_correctiva(
        empleado,
        diferencia_mensual: Decimal,
        meses: int,
        fecha_desde,
    ) -> list[dict]:
        """
        Genera las filas para planilla PILA correctiva tipo N.
        Referencia: UGPP Circular 103 — una fila por empleado por mes retroactivo.

        Tipo N = corrección de aportes ya liquidados con IBC incorrecto (menor).
        Se genera cuando un aumento salarial retroactivo incrementa el IBC histórico.
        """
        filas = []
        ibc = int(diferencia_mensual)
        mes_base = fecha_desde.month
        anio_base = fecha_desde.year

        for offset in range(meses):
            mes_rel = mes_base + offset - 1
            anio = anio_base + mes_rel // 12
            mes = (mes_rel % 12) + 1
            periodo = f"{anio:04d}-{mes:02d}"

            filas.append({
                'tipo_planilla': 'N',
                'periodo': periodo,
                'tipo_documento': empleado.tipo_identificacion,
                'numero_documento': empleado.numero_identificacion,
                'nombre': empleado.nombre_completo,
                # Cotizaciones adicionales sobre la diferencia de IBC
                'ibc_adicional': ibc,
                'salud_empleado': round(ibc * 0.04),
                'pension_empleado': round(ibc * 0.04),
                'salud_empleador': round(ibc * 0.085),
                'pension_empleador': round(ibc * 0.12),
            })
        return filas

    @transaction.atomic
    def ejecutar(self) -> dict:
        """Ejecuta la simulación de retroactivo"""
        try:
            simulacion = SimulacionRetroactivo.objects.get(pk=self.simulacion_id)
        except SimulacionRetroactivo.DoesNotExist:
            raise ValidationError("Simulación no encontrada")
        
        if simulacion.estado not in [EstadoSimulacion.BORRADOR, EstadoSimulacion.ERROR]:
            raise ValidationError(
                f"Solo se pueden ejecutar simulaciones en estado 'Borrador' o 'Error'. "
                f"Estado actual: '{simulacion.estado}'."
            )
        
        # Cambiar estado a simulando
        simulacion.estado = EstadoSimulacion.SIMULANDO
        simulacion.save()
        
        try:
            empleados = self._obtener_empleados(simulacion)
            meses = self._calcular_meses_retroactivo(simulacion)
            
            # Limpiar detalles anteriores
            DetalleRetroactivo.objects.filter(simulacion=simulacion).delete()
            
            total_empleados = 0
            total_retroactivo = Decimal('0')
            total_aportes_sim = Decimal('0')
            total_deducciones_sim = Decimal('0')
            errores = []
            pila_correctiva: list[dict] = []
            
            # Parámetros del año del retroactivo (usados para SMLMV, auxilios, etc.)
            params_anuales = self._obtener_parametro_nomina(simulacion.empresa, simulacion.fecha_desde.year)

            for empleado in empleados:
                try:
                    salario_anterior = Decimal(str(empleado.salario_base))
                    salario_nuevo = self._calcular_nuevo_salario(simulacion, salario_anterior, params_anuales)
                    diferencia_mensual = salario_nuevo - salario_anterior

                    # Calcular auxilios antes de decidir si saltamos al empleado.
                    # Un empleado sin cambio salarial puede tener retroactivo de auxilios.
                    difs_auxilios = self._calcular_diferencia_auxilios(
                        simulacion, empleado, meses, params_anuales
                    )
                    total_auxilios = sum(difs_auxilios.values())

                    if diferencia_mensual <= 0 and total_auxilios == 0:
                        continue  # Sin cambio salarial ni de auxilios

                    if diferencia_mensual < 0:
                        diferencia_mensual = Decimal('0')

                    total_retroactivo_emp = diferencia_mensual * meses

                    # Calcular diferencia de provisiones con cascada normativa
                    # Decreto Ley 1045/1978 — doceavas en cascada para todas las prestaciones.
                    smlmv_dec = Decimal(str(params_anuales.salario_minimo_mensual))
                    aux_trans_dec = Decimal(str(params_anuales.auxilio_transporte_valor))
                    umbral_aux = smlmv_dec * 2
                    aux_anterior = aux_trans_dec if (
                        salario_anterior <= umbral_aux and empleado.subsidio_transporte
                    ) else Decimal('0')
                    aux_nuevo_prov = aux_trans_dec if (
                        salario_nuevo <= umbral_aux and empleado.subsidio_transporte
                    ) else Decimal('0')
                    doceavas_ant = calcular_doceavas_prestaciones(
                        salario_base=salario_anterior,
                        auxilio_transporte=aux_anterior,
                        smlmv=smlmv_dec,
                    )
                    doceavas_new = calcular_doceavas_prestaciones(
                        salario_base=salario_nuevo,
                        auxilio_transporte=aux_nuevo_prov,
                        smlmv=smlmv_dec,
                    )
                    # Doceava de cesantías mensual (base incluye las 4 doceavas — art. 45)
                    ces_mes_ant = calcular_cesantias_proporcional(
                        salario_anterior, aux_anterior, Decimal('0'),
                        doceavas_ant['doceava_bonificacion'],
                        doceavas_ant['doceava_prima_servicios'],
                        doceavas_ant['doceava_prima_vacaciones'],
                        doceavas_ant['doceava_prima_navidad'],
                        30,
                    )
                    ces_mes_new = calcular_cesantias_proporcional(
                        salario_nuevo, aux_nuevo_prov, Decimal('0'),
                        doceavas_new['doceava_bonificacion'],
                        doceavas_new['doceava_prima_servicios'],
                        doceavas_new['doceava_prima_vacaciones'],
                        doceavas_new['doceava_prima_navidad'],
                        30,
                    )
                    int_ces_mes_ant = calcular_intereses_cesantias_proporcional(ces_mes_ant, 30)
                    int_ces_mes_new = calcular_intereses_cesantias_proporcional(ces_mes_new, 30)
                    prov_mensual_ant = (
                        doceavas_ant['doceava_bonificacion'] + doceavas_ant['doceava_prima_servicios'] +
                        doceavas_ant['doceava_prima_vacaciones'] + doceavas_ant['doceava_prima_navidad'] +
                        ces_mes_ant + int_ces_mes_ant
                    )
                    prov_mensual_new = (
                        doceavas_new['doceava_bonificacion'] + doceavas_new['doceava_prima_servicios'] +
                        doceavas_new['doceava_prima_vacaciones'] + doceavas_new['doceava_prima_navidad'] +
                        ces_mes_new + int_ces_mes_new
                    )
                    diferencia_prov = (
                        (prov_mensual_new - prov_mensual_ant) * meses
                    ).quantize(Decimal('1'), rounding=ROUND_HALF_UP)

                    total_retroactivo_emp += total_auxilios

                    # Deducciones del empleado
                    deduccion_salud = (diferencia_mensual * Decimal('0.04') * meses).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
                    deduccion_pension = (diferencia_mensual * Decimal('0.04') * meses).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
                    smlmv = int(params_anuales.salario_minimo_mensual)
                    fsp = EjecutarSimulacionRetroactivoUseCase._calcular_fsp_retroactivo(
                        salario_nuevo, diferencia_mensual, meses, smlmv
                    )
                    total_deducciones_emp = deduccion_salud + deduccion_pension + fsp['fsp_solidaridad'] + fsp['fsp_subsistencia']

                    # Aportes patronales (IBC = diferencia acumulada × meses)
                    clase_arl = EjecutarSimulacionRetroactivoUseCase._obtener_clase_riesgo_arl(empleado)
                    ibc_int = int(diferencia_mensual) * meses
                    patronal = calcular_aportes_patronales(
                        ibc=ibc_int,
                        clase_riesgo_arl=clase_arl,
                        salario_base=int(salario_nuevo),
                        smlmv=smlmv,
                    )

                    DetalleRetroactivo.objects.create(
                        simulacion=simulacion,
                        empleado=empleado,
                        salario_anterior=salario_anterior,
                        salario_nuevo=salario_nuevo,
                        diferencia_mensual=diferencia_mensual,
                        meses_retroactivo=meses,
                        total_retroactivo=total_retroactivo_emp,
                        diferencia_seguridad_social=deduccion_salud + deduccion_pension,
                        diferencia_provisiones=diferencia_prov,
                        diferencia_auxilio_transporte=difs_auxilios['diferencia_auxilio_transporte'],
                        diferencia_subsidio_alimentacion=difs_auxilios['diferencia_subsidio_alimentacion'],
                        diferencia_auxilio_conectividad=difs_auxilios['diferencia_auxilio_conectividad'],
                        # Deducciones empleado
                        deduccion_salud=deduccion_salud,
                        deduccion_pension=deduccion_pension,
                        fsp_solidaridad=fsp['fsp_solidaridad'],
                        fsp_subsistencia=fsp['fsp_subsistencia'],
                        # Aportes patronales
                        aporte_salud_patronal=patronal['salud_empleador'],
                        aporte_pension_patronal=patronal['pension_empleador'],
                        aporte_arl=patronal['arl'],
                        aporte_caja=patronal['caja_compensacion'],
                        aporte_icbf=patronal['icbf'],
                        aporte_sena=patronal['sena'],
                        aporte_esap=patronal['esap'],
                        aporte_men=patronal['ministerio_educacion'],
                        total_aportes_patronales=patronal['total'],
                        # Totales
                        total_bruto=total_retroactivo_emp,
                        total_deducciones=total_deducciones_emp,
                        total_neto=total_retroactivo_emp - total_deducciones_emp,
                    )

                    total_aportes_sim += Decimal(str(patronal['total']))
                    total_deducciones_sim += total_deducciones_emp

                    # Acumular PILA correctiva tipo N si hay diferencia de IBC
                    if diferencia_mensual > 0:
                        filas_pila = EjecutarSimulacionRetroactivoUseCase._generar_filas_pila_correctiva(
                            empleado=empleado,
                            diferencia_mensual=diferencia_mensual,
                            meses=meses,
                            fecha_desde=simulacion.fecha_desde,
                        )
                        pila_correctiva.extend(filas_pila)

                    total_empleados += 1
                    total_retroactivo += total_retroactivo_emp
                    
                except Exception as e:
                    errores.append({
                        'empleado_id': empleado.id,
                        'empleado_nombre': empleado.nombre_completo,
                        'error': str(e),
                    })
            
            # Actualizar simulación
            simulacion.total_empleados = total_empleados
            simulacion.total_retroactivo = total_retroactivo
            simulacion.total_aportes = total_aportes_sim
            simulacion.total_deducciones_empleado = total_deducciones_sim
            simulacion.meses_retroactivo = meses
            simulacion.estado = EstadoSimulacion.SIMULADO
            simulacion.fecha_ejecucion = timezone.now()
            simulacion.save()
            
            return {
                'simulacion_id': simulacion.id,
                'estado': simulacion.estado,
                'total_empleados': total_empleados,
                'meses_retroactivo': meses,
                'total_retroactivo': m2(total_retroactivo),
                'errores': errores,
                'pila_correctiva': pila_correctiva,
            }
            
        except Exception as e:
            simulacion.estado = EstadoSimulacion.ERROR
            simulacion.save()
            raise ValidationError(f"Error ejecutando simulación: {str(e)}")


class ObtenerSimulacionRetroactivoUseCase:
    """
    Obtener detalle de una simulación.
    Replica: retroactivos.obtenerSimulacion del repositorio original.
    """
    
    def __init__(self, simulacion_id: int):
        self.simulacion_id = simulacion_id
    
    def ejecutar(self) -> dict | None:
        """Obtiene los detalles de la simulación"""
        try:
            simulacion = SimulacionRetroactivo.objects.select_related('empresa').get(
                pk=self.simulacion_id
            )
        except SimulacionRetroactivo.DoesNotExist:
            return None
        
        detalles = DetalleRetroactivo.objects.filter(
            simulacion=simulacion
        ).select_related('empleado', 'empleado__beneficiario')
        
        return {
            'id': simulacion.id,
            'empresa_id': simulacion.empresa_id,
            'tipo_aumento': simulacion.tipo_aumento,
            'fecha_vigencia': simulacion.fecha_vigencia.isoformat(),
            'fecha_decreto': simulacion.fecha_decreto.isoformat(),
            'numero_decreto': simulacion.numero_decreto,
            'porcentaje_aumento': m2(simulacion.porcentaje_aumento) if simulacion.porcentaje_aumento else None,
            'nuevo_smlmv': simulacion.nuevo_smlmv,
            'nuevo_auxilio_transporte': simulacion.nuevo_auxilio_transporte,
            'estado': simulacion.estado,
            'total_empleados': simulacion.total_empleados,
            'meses_retroactivo': simulacion.meses_retroactivo,
            'total_retroactivo': m2(simulacion.total_retroactivo) if simulacion.total_retroactivo else 0,
            'fecha_ejecucion': simulacion.fecha_ejecucion.isoformat() if simulacion.fecha_ejecucion else None,
            'detalles': [
                {
                    'empleado_id': d.empleado_id,
                    'empleado_codigo': d.empleado.codigo,
                    'empleado_nombre': d.empleado.nombre_completo,
                    'salario_anterior': m2(d.salario_anterior),
                    'salario_nuevo': m2(d.salario_nuevo),
                    'diferencia_mensual': m2(d.diferencia_mensual),
                    'meses_retroactivo': d.meses_retroactivo,
                    'total_retroactivo': m2(d.total_retroactivo),
                    'diferencia_seguridad_social': m2(d.diferencia_seguridad_social),
                    'diferencia_provisiones': m2(d.diferencia_provisiones),
                }
                for d in detalles.order_by('empleado__codigo')
            ],
        }


class ListarSimulacionesRetroactivoUseCase:
    """
    Listar simulaciones de retroactivo.
    Replica: retroactivos.listarSimulaciones del repositorio original.
    """
    
    def __init__(
        self,
        empresa_id: int,
        estado: str | None = None,
        anio_vigencia: int | None = None,
        limite: int = 50,
    ):
        self.empresa_id = empresa_id
        self.estado = estado
        self.anio_vigencia = anio_vigencia
        self.limite = limite
    
    def ejecutar(self) -> list[dict]:
        """Lista las simulaciones"""
        queryset = SimulacionRetroactivo.objects.filter(empresa_id=self.empresa_id)
        
        if self.estado:
            queryset = queryset.filter(estado=self.estado)
        
        if self.anio_vigencia:
            queryset = queryset.filter(fecha_vigencia__year=self.anio_vigencia)
        
        simulaciones = queryset.order_by('-created_at')[:self.limite]
        
        return [
            {
                'id': s.id,
                'tipo_aumento': s.tipo_aumento,
                'fecha_vigencia': s.fecha_vigencia.isoformat(),
                'numero_decreto': s.numero_decreto,
                'estado': s.estado,
                'total_empleados': s.total_empleados,
                'total_retroactivo': m2(s.total_retroactivo) if s.total_retroactivo else 0,
                'created_at': s.created_at.isoformat(),
            }
            for s in simulaciones
        ]


class AprobarSimulacionRetroactivoUseCase:
    """
    Aprobar una simulación de retroactivo revisada.
    Replica: retroactivos.aprobarSimulacion del repositorio original.
    """
    
    def __init__(self, simulacion_id: int, usuario_id: int | None = None, observaciones: str = ''):
        self.simulacion_id = simulacion_id
        self.usuario_id = usuario_id
        self.observaciones = observaciones

    @transaction.atomic
    def ejecutar(self) -> SimulacionRetroactivo:
        """Aprueba la simulación"""
        try:
            simulacion = SimulacionRetroactivo.objects.get(pk=self.simulacion_id)
        except SimulacionRetroactivo.DoesNotExist:
            raise ValidationError("Simulación no encontrada")

        if simulacion.estado not in [EstadoSimulacion.SIMULADO, EstadoSimulacion.REVISION]:
            raise ValidationError(
                f"Solo se pueden aprobar simulaciones en estado 'Simulado' o 'Revisión'. "
                f"Estado actual: '{simulacion.estado}'."
            )

        simulacion.estado = EstadoSimulacion.APROBADO
        simulacion.fecha_aprobacion = timezone.now()
        if self.observaciones:
            simulacion.observaciones_aprobacion = self.observaciones
        simulacion.save()
        
        return simulacion


class AplicarRetroactivoUseCase:
    """
    Aplicar retroactivo aprobado a las nóminas y salarios.
    Replica: retroactivos.aplicarRetroactivo del repositorio original.
    """

    def __init__(
        self,
        simulacion_id: int,
        periodo_nomina_id: int | None = None,
        usuario_id: int | None = None,
    ):
        self.simulacion_id = simulacion_id
        self.periodo_nomina_id = periodo_nomina_id
        self.usuario_id = usuario_id

    @transaction.atomic
    def ejecutar(self) -> dict:
        """Aplica el retroactivo"""
        try:
            simulacion = SimulacionRetroactivo.objects.get(pk=self.simulacion_id)
        except SimulacionRetroactivo.DoesNotExist:
            raise ValidationError("Simulación no encontrada")

        if simulacion.estado != EstadoSimulacion.APROBADO:
            raise ValidationError(
                f"Solo se pueden aplicar simulaciones aprobadas. "
                f"Estado actual: '{simulacion.estado}'."
            )

        # Período de nómina es opcional — si no se provee, se asocia después
        periodo = None
        if self.periodo_nomina_id:
            try:
                periodo = PeriodoNomina.objects.get(pk=self.periodo_nomina_id)
            except PeriodoNomina.DoesNotExist:
                raise ValidationError("Período de nómina no encontrado")

            if periodo.estado not in ['borrador', 'calculado']:
                raise ValidationError(
                    f"El período debe estar en estado 'Borrador' o 'Calculado'. "
                    f"Estado actual: '{periodo.estado}'."
                )
        
        # Cambiar estado a aplicando
        simulacion.estado = EstadoSimulacion.APLICANDO
        simulacion.save()
        
        try:
            detalles = DetalleRetroactivo.objects.filter(simulacion=simulacion)
            empleados_actualizados = 0
            
            for detalle in detalles:
                # Actualizar salario del empleado
                empleado = detalle.empleado
                empleado.salario_base = detalle.salario_nuevo
                empleado.save()
                
                # Registrar en histórico de salarios SOLO si el salario realmente cambió.
                # Un retroactivo de solo auxilios puede dejar salario_anterior == salario_nuevo.
                if detalle.salario_anterior != detalle.salario_nuevo:
                    from apps.nomina.infrastructure.models.empleados import HistoricoSalario
                    # Fix fecha: usar fecha_vigencia cuando existe; si no, fecha_desde del período retroactivo
                    fecha_efectiva = simulacion.fecha_vigencia or simulacion.fecha_desde
                    # Motivo enriquecido para trazabilidad completa en el historial
                    decreto_str = simulacion.numero_decreto or 'S/N'
                    periodo_str = f"{simulacion.fecha_desde} → {simulacion.fecha_hasta}"
                    motivo_historial = (
                        f"Retroactivo '{simulacion.nombre}' · "
                        f"Decreto {decreto_str} · "
                        f"Período {periodo_str}"
                    )
                    HistoricoSalario.objects.create(
                        empleado=empleado,
                        salario_anterior=detalle.salario_anterior,
                        salario_nuevo=detalle.salario_nuevo,
                        fecha_cambio=fecha_efectiva,
                        motivo=motivo_historial,
                        observaciones=(
                            f"Aplicado automáticamente al liquidar retroactivo #{simulacion.id}. "
                            f"Total retroactivo empleado: ${detalle.total_retroactivo:,.0f}"
                        ),
                    )
                
                # Marcar detalle como aplicado
                detalle.aplicado = True
                detalle.fecha_aplicacion = timezone.now()
                detalle.save()
                
                empleados_actualizados += 1
            
            # Actualizar parámetros legales anuales (dentro del mismo atomic)
            parametros_actualizados = self._actualizar_parametros_anuales(simulacion)

            # Actualizar simulación
            simulacion.estado = EstadoSimulacion.APLICADO
            simulacion.fecha_aplicacion = timezone.now()
            simulacion.periodo_aplicacion = periodo
            simulacion.save()

            return {
                'simulacion_id': simulacion.id,
                'periodo_id': periodo.id if periodo else None,
                'empleados_actualizados': empleados_actualizados,
                'total_retroactivo': m2(simulacion.total_retroactivo),
                'estado': simulacion.estado,
                'parametros_actualizados': parametros_actualizados,
            }

        except Exception as e:
            simulacion.estado = EstadoSimulacion.ERROR
            simulacion.save()
            raise ValidationError(f"Error aplicando retroactivo: {str(e)}")

    def _actualizar_parametros_anuales(self, simulacion) -> dict:
        """
        Actualiza ParametroNomina de la empresa con los nuevos valores de auxilios/subsidios.
        Retorna dict {campo: {anterior, nuevo}} para auditoría.
        Solo modifica campos con porcentaje/valor explícito en la simulación.
        """
        from decimal import ROUND_HALF_UP

        from apps.comun.models import VigenciaFiscal
        logger = logging.getLogger(__name__)

        anio = simulacion.fecha_desde.year
        vigencia = VigenciaFiscal.objects.filter(empresa=simulacion.empresa, anio=anio).first()
        if not vigencia:
            logger.warning(
                f"⚠️ No existe vigencia fiscal {anio} para empresa {simulacion.empresa_id}. "
                f"No se actualizan parámetros del retroactivo {simulacion.id}."
            )
            return {}

        params = ParametroNomina.objects.filter(empresa=simulacion.empresa, vigencia=vigencia).first()
        if not params:
            logger.warning(
                f"⚠️ No hay ParametroNomina para vigencia {anio} de empresa {simulacion.empresa_id}. "
                f"No se actualizan parámetros del retroactivo {simulacion.id}."
            )
            return {}

        actualizaciones = {}
        campos_a_actualizar = []

        # Caso aumento_smlmv: valores explícitos toman precedencia
        if simulacion.tipo_aumento == 'aumento_smlmv':
            if simulacion.nuevo_smlmv:
                actualizaciones['salario_minimo_mensual'] = {
                    'anterior': m2(params.salario_minimo_mensual),
                    'nuevo': m2(simulacion.nuevo_smlmv),
                }
                params.salario_minimo_mensual = simulacion.nuevo_smlmv
                campos_a_actualizar.append('salario_minimo_mensual')
            if simulacion.nuevo_auxilio_transporte:
                actualizaciones['auxilio_transporte_valor'] = {
                    'anterior': m2(params.auxilio_transporte_valor),
                    'nuevo': m2(simulacion.nuevo_auxilio_transporte),
                }
                params.auxilio_transporte_valor = simulacion.nuevo_auxilio_transporte
                campos_a_actualizar.append('auxilio_transporte_valor')

        # Porcentajes opcionales (aplican para cualquier tipo_aumento)
        componentes_porcentaje = [
            ('auxilio_transporte_valor',     simulacion.porcentaje_auxilio_transporte),
            ('subsidio_alimentacion_valor',  simulacion.porcentaje_subsidio_alimentacion),
            ('auxilio_conectividad_valor',   simulacion.porcentaje_auxilio_conectividad),
        ]
        for campo, porcentaje in componentes_porcentaje:
            if porcentaje is not None and campo not in campos_a_actualizar:
                valor_actual = getattr(params, campo) or Decimal('0')
                nuevo_valor = int((valor_actual * (1 + porcentaje)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
                actualizaciones[campo] = {
                    'anterior': m2(valor_actual),
                    'nuevo': nuevo_valor,
                }
                setattr(params, campo, Decimal(nuevo_valor))
                campos_a_actualizar.append(campo)

        if campos_a_actualizar:
            params.save(update_fields=campos_a_actualizar)
            logger.info(
                f"✅ ParametroNomina vigencia {anio} actualizado por retroactivo {simulacion.id}: "
                f"{actualizaciones}"
            )

        return actualizaciones


class CancelarSimulacionRetroactivoUseCase:
    """
    Cancelar una simulación de retroactivo.
    """
    
    def __init__(self, simulacion_id: int, motivo: str = '', usuario_id: int | None = None):
        self.simulacion_id = simulacion_id
        self.motivo = motivo
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> SimulacionRetroactivo:
        """Cancela la simulación"""
        try:
            simulacion = SimulacionRetroactivo.objects.get(pk=self.simulacion_id)
        except SimulacionRetroactivo.DoesNotExist:
            raise ValidationError("Simulación no encontrada")
        
        if simulacion.estado == EstadoSimulacion.APLICADO:
            raise ValidationError("No se puede cancelar una simulación ya aplicada")
        
        simulacion.estado = EstadoSimulacion.CANCELADO
        simulacion.notas = f"{simulacion.notas or ''}\n[Cancelado] {self.motivo}".strip()
        simulacion.save()

        return simulacion


class RevertirRetroactivoAplicadoUseCase:
    """
    Revierte un retroactivo ya aplicado: anula los documentos presupuestales
    en orden inverso (PP→OP→RP→CDP), elimina el comprobante de egreso,
    restaura salarios si fueron actualizados, y devuelve la simulación
    a estado 'aprobado' para poder reliquidarla correctamente.

    Secuencia obligatoria:
      1. Anular PP  → libera vínculo de pago
      2. Anular OP  → elimina la obligación (permite anular RP)
      3. Anular RP  → libera rubro.ejecutado y rubro.cdps_certificados
      4. Anular CDP → libera rubro.cdps_certificados
      5. Eliminar/anular Comprobante de Egreso
      6. Restaurar salarios y eliminar HistoricoSalario si aplica
      7. Marcar detalles como no aplicados
      8. Volver simulación a estado APROBADO
    """

    MOTIVO_MIN_CHARS = 10

    def __init__(self, simulacion_id: int, motivo: str, usuario_id: int):
        self.simulacion_id = simulacion_id
        self.motivo = motivo
        self.usuario_id = usuario_id

    @transaction.atomic
    def ejecutar(self) -> dict:
        try:
            simulacion = SimulacionRetroactivo.objects.select_related(
                'cdp_retroactivo', 'rp_retroactivo', 'op_retroactivo', 'pp_retroactivo',
                'cdp_patronal', 'rp_patronal', 'op_patronal', 'pp_patronal',
            ).get(pk=self.simulacion_id)
        except SimulacionRetroactivo.DoesNotExist:
            raise ValidationError("Simulación no encontrada")

        if simulacion.estado != EstadoSimulacion.APLICADO:
            raise ValidationError(
                f"Solo se pueden revertir simulaciones en estado 'aplicado'. "
                f"Estado actual: '{simulacion.estado}'."
            )

        from apps.autenticacion.models import Usuario as UsuarioModel
        try:
            usuario = UsuarioModel.objects.get(pk=self.usuario_id)
        except UsuarioModel.DoesNotExist:
            raise ValidationError("Usuario no encontrado")

        motivo_ext = self.motivo if len(self.motivo) >= self.MOTIVO_MIN_CHARS else f"{self.motivo} (reversión retroactivo #{simulacion.id})"
        documentos_anulados = []
        advertencias = []

        # ── TP1: Servicios Personales ──────────────────────────────────────
        if simulacion.pp_retroactivo_id:
            pp = simulacion.pp_retroactivo
            if pp.estado != 'ANULADO':
                # PP.anular() rechaza estado PAGADO, pero PP no afecta saldos de rubros
                # (eso lo hace el RP). Se fuerza el estado directamente.
                try:
                    pp.anular(motivo_ext)
                except Exception:
                    pp.estado = 'ANULADO'
                    pp.observaciones = f"{pp.observaciones or ''}\n[REVERTIDO] {motivo_ext}".strip()
                    pp.save(update_fields=['estado', 'observaciones'])
            documentos_anulados.append(f'PP-TP1 {pp.numero_pp}')

        if simulacion.op_retroactivo_id:
            op = simulacion.op_retroactivo
            if op.estado != 'ANULADA':
                # OP puede estar en PAGADA (el PP la transitó). Forzar estado
                # directamente porque OP no afecta saldos de rubros (el RP sí).
                # Es necesario hacerlo antes de anular el RP (que verifica OPs activas).
                try:
                    op.anular(usuario, motivo_ext)
                except Exception:
                    op.estado = 'ANULADA'
                    op.motivo_anulacion = motivo_ext
                    op.anulado_por = usuario
                    op.save(update_fields=['estado', 'motivo_anulacion', 'anulado_por'])
            documentos_anulados.append(f'OP-TP1 {op.numero_op}')

        if simulacion.rp_retroactivo_id:
            rp = simulacion.rp_retroactivo
            if rp.estado != 'ANULADO':
                rp.anular(usuario, motivo_ext)
            documentos_anulados.append(f'RP-TP1 {rp.numero_rp}')

        if simulacion.cdp_retroactivo_id:
            cdp = simulacion.cdp_retroactivo
            if cdp.estado != 'ANULADO':
                cdp.anular(usuario, motivo_ext)
            documentos_anulados.append(f'CDP-TP1 {cdp.numero_cdp}')

        # ── TP2: Aportes Patronales ────────────────────────────────────────
        if simulacion.pp_patronal_id:
            pp2 = simulacion.pp_patronal
            if pp2.estado != 'ANULADO':
                try:
                    pp2.anular(motivo_ext)
                except Exception:
                    pp2.estado = 'ANULADO'
                    pp2.observaciones = f"{pp2.observaciones or ''}\n[REVERTIDO] {motivo_ext}".strip()
                    pp2.save(update_fields=['estado', 'observaciones'])
            documentos_anulados.append(f'PP-TP2 {pp2.numero_pp}')

        if simulacion.op_patronal_id:
            op2 = simulacion.op_patronal
            if op2.estado != 'ANULADA':
                try:
                    op2.anular(usuario, motivo_ext)
                except Exception:
                    op2.estado = 'ANULADA'
                    op2.motivo_anulacion = motivo_ext
                    op2.anulado_por = usuario
                    op2.save(update_fields=['estado', 'motivo_anulacion', 'anulado_por'])
            documentos_anulados.append(f'OP-TP2 {op2.numero_op}')

        if simulacion.rp_patronal_id:
            rp2 = simulacion.rp_patronal
            if rp2.estado != 'ANULADO':
                rp2.anular(usuario, motivo_ext)
            documentos_anulados.append(f'RP-TP2 {rp2.numero_rp}')

        if simulacion.cdp_patronal_id:
            cdp2 = simulacion.cdp_patronal
            if cdp2.estado != 'ANULADO':
                cdp2.anular(usuario, motivo_ext)
            documentos_anulados.append(f'CDP-TP2 {cdp2.numero_cdp}')

        # ── Comprobante de Egreso ──────────────────────────────────────────
        try:
            from apps.contabilidad.infrastructure.models import (
                ComprobanteEgresoNomina,
                EstadoEgresoNomina,
            )
            from django.db.models import Q
            ce = ComprobanteEgresoNomina.objects.filter(
                empresa=simulacion.empresa,
            ).filter(
                Q(concepto__icontains='Retroactivo') &
                Q(concepto__icontains=str(simulacion.id))
            ).exclude(estado=EstadoEgresoNomina.ANULADO).first()
            if ce:
                if ce.estado == EstadoEgresoNomina.BORRADOR:
                    ce.delete()
                    documentos_anulados.append('ComprobanteEgresoNomina (eliminado)')
                else:
                    ce.estado = EstadoEgresoNomina.ANULADO
                    ce.save(update_fields=['estado'])
                    documentos_anulados.append(f'ComprobanteEgresoNomina #{ce.numero} (anulado)')
        except Exception as exc:
            advertencias.append(f'No se pudo eliminar Comprobante de Egreso: {exc}')

        # ── Restaurar salarios si fueron actualizados ──────────────────────
        empleados_revertidos = 0
        detalles = DetalleRetroactivo.objects.filter(simulacion=simulacion, aplicado=True)
        for detalle in detalles:
            empleado = detalle.empleado
            # Solo revertir si el salario actual coincide con el nuevo (confirma que fue aplicado)
            if empleado.salario_base == detalle.salario_nuevo:
                empleado.salario_base = detalle.salario_anterior
                empleado.save(update_fields=['salario_base'])
                empleados_revertidos += 1

            # Eliminar HistoricoSalario generado por este retroactivo
            from apps.nomina.infrastructure.models.empleados import HistoricoSalario
            HistoricoSalario.objects.filter(
                empleado=empleado,
                motivo__icontains=simulacion.nombre,
            ).delete()

            detalle.aplicado = False
            detalle.fecha_aplicacion = None
            detalle.save(update_fields=['aplicado', 'fecha_aplicacion'])

        # ── Resetear simulación ────────────────────────────────────────────
        simulacion.estado = EstadoSimulacion.APROBADO
        simulacion.fecha_aplicacion = None
        simulacion.periodo_aplicacion = None
        simulacion.cdp_retroactivo = None
        simulacion.rp_retroactivo = None
        simulacion.op_retroactivo = None
        simulacion.pp_retroactivo = None
        simulacion.cdp_patronal = None
        simulacion.rp_patronal = None
        simulacion.op_patronal = None
        simulacion.pp_patronal = None
        simulacion.notas = (
            f"{simulacion.notas or ''}\n"
            f"[Revertido {timezone.now().strftime('%Y-%m-%d %H:%M')}] {self.motivo}"
        ).strip()
        simulacion.save()

        return {
            'simulacion_id': simulacion.id,
            'estado': simulacion.estado,
            'documentos_anulados': documentos_anulados,
            'empleados_revertidos': empleados_revertidos,
            'advertencias': advertencias,
        }


class DevolverRetroactivoABorradorUseCase:
    """
    Devuelve una simulación aprobada al estado borrador para permitir
    la corrección de parámetros (fechas, porcentaje) y re-simulación.

    Solo aplica a estado 'aprobado'. El estado 'aplicado' tiene su propio
    flujo (RevertirRetroactivoAplicadoUseCase).

    Acciones:
    1. Valida que el estado sea 'aprobado'.
    2. Elimina todos los DetalleRetroactivo para forzar re-simulación limpia.
    3. Resetea totales y fechas de cálculo/aprobación.
    4. Cambia estado a 'borrador'.
    5. Registra nota de auditoría.
    """

    def __init__(self, simulacion_id: int, motivo: str = '', usuario_id: int | None = None):
        self.simulacion_id = simulacion_id
        self.motivo = motivo
        self.usuario_id = usuario_id

    @transaction.atomic
    def ejecutar(self) -> SimulacionRetroactivo:
        try:
            simulacion = SimulacionRetroactivo.objects.get(pk=self.simulacion_id)
        except SimulacionRetroactivo.DoesNotExist:
            raise ValidationError("Simulación no encontrada")

        if simulacion.estado != EstadoSimulacion.APROBADO:
            raise ValidationError(
                f"Solo se pueden devolver a borrador simulaciones en estado 'aprobado'. "
                f"Estado actual: '{simulacion.estado}'."
            )

        # Eliminar detalles para forzar re-simulación limpia con los parámetros corregidos
        DetalleRetroactivo.objects.filter(simulacion=simulacion).delete()

        # Resetear totales y contadores
        simulacion.total_diferencia = Decimal('0')
        simulacion.total_aportes = Decimal('0')
        simulacion.total_retroactivo = Decimal('0')
        simulacion.total_deducciones_empleado = Decimal('0')
        simulacion.cantidad_empleados = 0
        simulacion.total_empleados = 0
        simulacion.meses_retroactivo = 0
        simulacion.detalle_empleados = []

        # Limpiar fechas de cálculo y aprobación
        simulacion.fecha_ejecucion = None
        simulacion.fecha_aprobacion = None
        simulacion.observaciones_aprobacion = ''

        # Cambiar estado a borrador
        simulacion.estado = EstadoSimulacion.BORRADOR

        # Nota de auditoría
        nota = f"[Devuelto a borrador {timezone.now().strftime('%Y-%m-%d %H:%M')}]"
        if self.motivo:
            nota += f" {self.motivo}"
        simulacion.notas = f"{simulacion.notas or ''}\n{nota}".strip()

        simulacion.save()
        return simulacion
