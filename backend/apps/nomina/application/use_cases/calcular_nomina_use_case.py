"""
CASO DE USO: Calcular Nómina de un Período
Réplica de: temp_nomina_repo/server/routers.ts -> calcularNomina

Calcula la nómina para todos los empleados activos de un período.
Utiliza los servicios de dominio para aplicar la normativa colombiana del sector público.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from apps.comun.utils.money import m2
from apps.nomina.domain.calculos_prestaciones import (
    calcular_dias_vacaciones_pendientes,
    calcular_periodo_prima_servicios_publico,
    calcular_prima_navidad,
    calcular_prima_servicios,
    calcular_vacaciones,
)
from apps.nomina.domain.constants.nomina_constants import (
    DIAS_ANIO,
    PRESTACIONES,
)
from apps.nomina.domain.services.calculos_nomina_service import (
    calcular_aportes_patronales,
    calcular_auxilio_transporte,
    calcular_doceavas_prestaciones,
    calcular_fsp,
    calcular_horas_extras_diurnas,
    calcular_horas_extras_dominicales_diurnas,
    calcular_horas_extras_dominicales_nocturnas,
    calcular_horas_extras_nocturnas,
    calcular_ibc,
    calcular_pension_empleado,
    calcular_provisiones_mensuales,
    calcular_recargo_dominical_festivo,
    calcular_recargo_nocturno,
    calcular_retencion_fuente,
    calcular_salario_basico,
    calcular_salud_empleado,
    calcular_valor_hora,
)
from apps.nomina.domain.services.embargo_service import calcular_total_embargos
from apps.nomina.infrastructure.models.configuracion import ConfiguracionEmpresa
from apps.nomina.infrastructure.models.empleados import Empleado
from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
from apps.nomina.infrastructure.models.novedades import Novedad
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

# Tipos de periodo que son prestaciones sociales (NO nómina regular)
TIPOS_PRESTACIONES = frozenset({
    'prima_servicios',
    'prima_navidad',
    'cesantias',
    'intereses_cesantias',
    'vacaciones',
})


@dataclass
class ResultadoCalculoNomina:
    """Resultado del cálculo de nómina"""
    periodo_id: int
    total_empleados: int
    total_devengados: Decimal
    total_deducciones: Decimal
    total_aportes_patronales: Decimal
    total_provisiones: Decimal
    total_neto_pagar: Decimal
    errores: list[dict[str, Any]]
    # Advertencias del proceso de integración presupuestal (CDP/RP)
    advertencias_presupuestal: list[str] = field(default_factory=list)
    # Documentos presupuestales existentes del periodo
    documentos_existentes: dict | None = None
    # Motivo por el que se requiere modal (si aplica)
    motivo_requiere_fecha: str | None = None


class CalcularNominaUseCase:
    """
    Caso de uso para calcular la nómina de un período.
    
    Replica la funcionalidad de calcularNomina del repositorio original.
    Aplica normativa del sector público colombiano:
    - Decreto Ley 1045/1978 (Régimen Prestacional)
    - Decreto 330/2018 (Prima Navidad)
    - Decreto 473/2022 (Bonificación Servicios)
    """
    
    def __init__(self, periodo_id: int, usuario_id: int | None = None):
        self.periodo_id = periodo_id
        self.usuario_id = usuario_id
        self.periodo: PeriodoNomina | None = None
        self.parametros: ParametroNomina | None = None
        self.config_empresa: ConfiguracionEmpresa | None = None
        self.errores: list[dict[str, Any]] = []
    
    def _cargar_contexto(self):
        """Carga el período, parámetros y configuración de empresa"""
        try:
            self.periodo = PeriodoNomina.objects.select_related('empresa').get(pk=self.periodo_id)
        except PeriodoNomina.DoesNotExist:
            raise ValidationError(f"Período {self.periodo_id} no encontrado")
        
        # Validar estado del período
        if self.periodo.estado not in ['borrador', 'calculado']:
            raise ValidationError(
                f"El período está en estado '{self.periodo.get_estado_display()}'. "
                "Solo se puede calcular períodos en estado 'Borrador' o 'Calculado'."
            )
        
        # Cargar parámetros de nómina (por empresa + vigencia)
        from apps.comun.models import VigenciaFiscal
        anio = self.periodo.anio
        empresa = self.periodo.empresa
        vigencia = VigenciaFiscal.objects.filter(empresa=empresa, anio=anio).first()
        if not vigencia:
            raise ValidationError(
                f"No existe vigencia fiscal {anio} para la empresa. "
                "Cree la vigencia antes de calcular nómina."
            )
        self.parametros = ParametroNomina.objects.filter(
            empresa=empresa, vigencia=vigencia
        ).first()
        if not self.parametros:
            raise ValidationError(
                f"No hay parámetros de nómina configurados para la vigencia {anio}. "
                "Configure los parámetros en Configuración → Parámetros de Nómina."
            )
        
        # Cargar configuración de empresa
        try:
            self.config_empresa = ConfiguracionEmpresa.objects.get(empresa=self.periodo.empresa)
        except ConfiguracionEmpresa.DoesNotExist:
            self.config_empresa = None
    
    def _obtener_parametros(self) -> dict[str, Any]:
        """Obtiene los parámetros para el cálculo desde ParametroNomina (empresa+vigencia).

        Si no existen parámetros configurados, lanza ValidationError — no hay fallback.
        """
        p = self.parametros
        return {
            # Valores monetarios
            'smlmv': int(p.salario_minimo_mensual),
            'auxilio_transporte': int(p.auxilio_transporte_valor),
            'auxilio_conectividad_digital': int(p.auxilio_conectividad_valor),
            'subsidio_alimentacion': int(p.subsidio_alimentacion_valor),
            'uvt': int(p.uvt),
            'umbral_bonificacion_servicios': int(p.umbral_bonificacion_servicios or 0),
            # Tasas seguridad social (empleado)
            'tasa_salud_empleado': m2(p.tasa_salud_empleado),
            'tasa_pension_empleado': m2(p.tasa_pension_empleado),
            # Tasas seguridad social (empleador) y parafiscales
            'tasa_salud_empleador': m2(p.tasa_salud_empleador),
            'tasa_pension_empleador': m2(p.tasa_pension_empleador),
            'tasa_caja_compensacion': m2(p.tasa_caja_compensacion),
            'tasa_icbf': m2(p.tasa_icbf),
            'tasa_sena': m2(p.tasa_sena),
            'tasa_esap': m2(p.tasa_esap),
            'tasa_ministerio_educacion': m2(p.tasa_ministerio_educacion),
            # Prestaciones
            'tasa_intereses_cesantias': m2(p.tasa_intereses_cesantias),
            'porcentaje_bonificacion_bajo': m2(p.porcentaje_bonificacion_bajo),
            'porcentaje_bonificacion_alto': m2(p.porcentaje_bonificacion_alto),
        }
    
    def _obtener_clase_riesgo_arl(self, empleado: Empleado) -> str:
        """Obtiene la clase de riesgo ARL del empleado o empresa"""
        if empleado.clase_riesgo_arl:
            return empleado.clase_riesgo_arl
        if self.config_empresa and self.config_empresa.clase_riesgo_arl:
            return self.config_empresa.clase_riesgo_arl
        return 'I'  # Por defecto clase I
    
    def _calcular_dias_overlap(self, novedad: Novedad) -> int:
        """
        Calcula cuántos días de una novedad flotante (sin período asignado) caen
        dentro del período actual.

        Usado para incapacidades y licencias que cruzan el límite entre períodos:
        el admin registra la novedad una sola vez con el rango completo de fechas
        y el motor calcula automáticamente los días que corresponden a cada período.
        """
        if not novedad.fecha_inicio:
            return 0
        fecha_fin_novedad = novedad.fecha_fin if novedad.fecha_fin else self.periodo.fecha_fin
        overlap_inicio = max(novedad.fecha_inicio, self.periodo.fecha_inicio)
        overlap_fin = min(fecha_fin_novedad, self.periodo.fecha_fin)
        if overlap_inicio > overlap_fin:
            return 0
        return (overlap_fin - overlap_inicio).days + 1

    def _calcular_tramos_incapacidad_eg(self, novedad: Novedad, dias_en_periodo: int) -> dict[str, int]:
        """
        Clasifica los días de incapacidad por Enfermedad General (EG) en los tramos
        definidos por el Art. 227 CST y el Decreto 780/2016:

          Días  1 -   2 → Empleador paga 66.67 % del IBC  (no reembolsable)
          Días  3 -  90 → EPS       paga 66.67 % del IBC
          Días 91 - 180 → EPS       paga 50.00 % del IBC
          Días > 180    → Fondo de Pensiones (fuera del alcance de nómina)

        Usa ``fecha_inicio`` de la novedad para determinar en qué día ordinal
        de la incapacidad comienza el período actual y distribuye los días.
        """
        if not novedad.fecha_inicio or dias_en_periodo <= 0:
            return {'dias_empleador': 0, 'dias_eps_66': 0, 'dias_eps_50': 0}

        # Día ordinal dentro de la incapacidad total en que empieza este período
        dia_inicio = max(1, (self.periodo.fecha_inicio - novedad.fecha_inicio).days + 1)
        dia_fin = dia_inicio + dias_en_periodo - 1

        def _solapo(tramo_ini: int, tramo_fin: int) -> int:
            return max(0, min(tramo_fin, dia_fin) - max(tramo_ini, dia_inicio) + 1)

        return {
            'dias_empleador': _solapo(1, 2),     # empleador cubre, sin reembolso
            'dias_eps_66':    _solapo(3, 90),    # EPS reembolsa 66.67 %
            'dias_eps_50':    _solapo(91, 180),  # EPS reembolsa 50.00 %
        }

    def _obtener_novedades_empleado(self, empleado_id: int) -> dict[str, Any]:
        """
        Obtiene las novedades activas del empleado para el período.

        Combina dos fuentes:
        1. Novedades asignadas explícitamente al período (comportamiento original).
        2. Novedades flotantes (sin período): permanentes o periódicas que solapan
           con el período actual. Ejemplo: libranzas, embargos, incapacidades
           multi-período, cuota sindical.

        Para novedades flotantes de tipo ausencia (incapacidad, licencia) la
        ``cantidad`` se calcula por overlap de fechas en vez de usar el campo
        almacenado, permitiendo que una incapacidad que cruza dos períodos aplique
        automáticamente los días correctos en cada uno.
        """
        from django.db.models import Q as _Q

        # Novedades asignadas explícitamente al período
        novedades_periodo = Novedad.objects.filter(
            empleado_id=empleado_id,
            periodo=self.periodo,
            estado='activa',
        )

        # Novedades flotantes: sin período asignado, activas, que solapan con el período.
        novedades_flotantes = Novedad.objects.filter(
            empleado_id=empleado_id,
            periodo__isnull=True,
            estado='activa',
            frecuencia__in=['permanente', 'periodica'],
            fecha_inicio__lte=self.periodo.fecha_fin,
        ).filter(
            _Q(fecha_fin__isnull=True) | _Q(fecha_fin__gte=self.periodo.fecha_inicio)
        )

        novedades = list(novedades_periodo) + list(novedades_flotantes)

        resultado: dict[str, Any] = {
            # Horas extras y recargos (cantidad = horas)
            'horas_extras_diurnas': 0,
            'horas_extras_nocturnas': 0,
            'horas_extras_dominicales_diurnas': 0,
            'horas_extras_dominicales_nocturnas': 0,
            'recargo_nocturno_horas': 0,
            'recargo_nocturno_festivo_horas': 0,
            'recargo_dominical_horas': 0,
            # Ausencias (cantidad = días)
            'dias_incapacidad_general': 0,
            # Tramos EG por normativa (Art. 227 CST):
            #   empleador 66.67 % días 1-2 | EPS 66.67 % días 3-90 | EPS 50 % días 91-180
            'tramos_incapacidad_eg': {'dias_empleador': 0, 'dias_eps_66': 0, 'dias_eps_50': 0},
            'dias_incapacidad_laboral': 0,         # AT + EL: ARL 100 % desde día 1
            'dias_licencia_maternidad': 0,          # Ley 1822/2017: EPS 100 %
            'dias_licencia_paternidad': 0,          # Ley 2114/2021: EPS 100 %
            'dias_vacaciones': 0,                   # pagadas por módulo Prestaciones
            'dias_licencia_no_remunerada': 0,       # sin pago
            'dias_suspension': 0,                   # sin pago
            # Licencias remuneradas pagadas íntegramente por el empleador (sin reembolso):
            'dias_licencia_luto': 0,                # Ley 1280/2009: 5 días hábiles
            'dias_licencia_remunerada': 0,          # Art. 57-6 CST: calamidad doméstica y similares
            # Devengados adicionales (valor monetario)
            'comisiones': 0,           # afecta_ibc=True → entra en IBC
            'comisiones_no_ibc': 0,    # afecta_ibc=False → no entra en IBC
            'bonificaciones': 0,       # afecta_ibc=True → entra en IBC
            'bonificaciones_no_ibc': 0,  # afecta_ibc=False → no entra en IBC
            'primas': 0,
            'viaticos': 0,
            'gastos_representacion': 0,
            'auxilios_adicionales': 0,
            'vacaciones_compensadas': 0,
            'otros_devengados': 0,
            'retroactivos': 0,
            # Deducciones (valor monetario)
            'libranzas': 0,
            'embargos': [],
            'prestamos_empresa': 0,
            'afc': 0,
            'avp': 0,
            'aporte_cooperativa': 0,
            'fondo_empleados': 0,
            'sindicato': 0,
            'salud_prepagada': 0,
            'plan_complementario': 0,
            'anticipos': 0,
            'otros_descuentos': 0,
        }

        # Tipos de ausencia donde los días se calculan por overlap de fechas
        # cuando la novedad es flotante (periodo_id is None).
        _TIPOS_AUSENCIA = frozenset({
            'incapacidad_enfermedad_general', 'incapacidad_accidente_trabajo',
            'incapacidad_enfermedad_laboral', 'licencia_maternidad',
            'incapacidad_maternidad', 'licencia_paternidad', 'incapacidad_paternidad',
            'licencia_no_remunerada', 'licencia_luto', 'licencia_remunerada', 'suspension',
        })

        for novedad in novedades:
            tipo = novedad.tipo  # CharField con TipoNovedad choices
            valor = int(novedad.valor or 0)
            # Novedades flotantes de ausencia: días calculados por overlap de fechas.
            # Novedades con período asignado: usar cantidad registrada directamente.
            if novedad.periodo_id is None and tipo in _TIPOS_AUSENCIA:
                cantidad = self._calcular_dias_overlap(novedad)
            else:
                cantidad = int(novedad.cantidad or 0)

            # ---- HORAS EXTRAS Y RECARGOS (cantidad = horas) ----
            if tipo == 'horas_extras_diurnas':
                resultado['horas_extras_diurnas'] += cantidad
            elif tipo == 'horas_extras_nocturnas':
                resultado['horas_extras_nocturnas'] += cantidad
            elif tipo == 'horas_extras_diurnas_festivas':
                resultado['horas_extras_dominicales_diurnas'] += cantidad
            elif tipo == 'horas_extras_nocturnas_festivas':
                resultado['horas_extras_dominicales_nocturnas'] += cantidad
            elif tipo == 'recargo_nocturno':
                resultado['recargo_nocturno_horas'] += cantidad
            elif tipo == 'recargo_nocturno_festivo':
                resultado['recargo_nocturno_festivo_horas'] += cantidad
            elif tipo == 'recargo_dominical_festivo':
                resultado['recargo_dominical_horas'] += cantidad

            # ---- INCAPACIDADES (cantidad = días) ----
            elif tipo == 'incapacidad_enfermedad_general':
                resultado['dias_incapacidad_general'] += cantidad
                tramos = self._calcular_tramos_incapacidad_eg(novedad, cantidad)
                resultado['tramos_incapacidad_eg']['dias_empleador'] += tramos['dias_empleador']
                resultado['tramos_incapacidad_eg']['dias_eps_66']    += tramos['dias_eps_66']
                resultado['tramos_incapacidad_eg']['dias_eps_50']    += tramos['dias_eps_50']
            elif tipo in ('incapacidad_accidente_trabajo', 'incapacidad_enfermedad_laboral'):
                resultado['dias_incapacidad_laboral'] += cantidad
            elif tipo in ('licencia_maternidad', 'incapacidad_maternidad'):
                resultado['dias_licencia_maternidad'] += cantidad
            elif tipo in ('licencia_paternidad', 'incapacidad_paternidad'):
                resultado['dias_licencia_paternidad'] += cantidad

            # ---- VACACIONES Y LICENCIAS ----
            elif tipo == 'vacaciones':
                resultado['dias_vacaciones'] += cantidad
            elif tipo == 'vacaciones_compensadas':
                resultado['vacaciones_compensadas'] += valor
            elif tipo == 'licencia_no_remunerada':
                resultado['dias_licencia_no_remunerada'] += cantidad
            elif tipo == 'licencia_luto':
                # Ley 1280/2009: 5 días hábiles remunerados. Empleador paga 100 %;
                # el empleado no pierde salario. Se registra solo para PILA y reportes.
                resultado['dias_licencia_luto'] += cantidad
            elif tipo == 'licencia_remunerada':
                # Art. 57-6 CST: calamidad doméstica u otras licencias autorizadas.
                # Empleador paga 100 %; el empleado no pierde salario. Solo para PILA.
                resultado['dias_licencia_remunerada'] += cantidad
            elif tipo == 'suspension':
                resultado['dias_suspension'] += cantidad

            # ---- DEVENGADOS: COMISIONES, BONIFICACIONES, PRIMAS ----
            elif tipo == 'comision':
                if novedad.afecta_ibc:
                    resultado['comisiones'] += valor
                else:
                    resultado['comisiones_no_ibc'] += valor
            elif tipo in ('bonificacion', 'bonificacion_ocasional', 'bonificacion_servicios'):
                if novedad.afecta_ibc:
                    resultado['bonificaciones'] += valor
                else:
                    resultado['bonificaciones_no_ibc'] += valor
            elif tipo == 'bonificacion_direccion':
                # Art. 10 Ley 4/1992 — NO factor salarial: no entra en IBC,
                # no en otros_factores_salariales ni en la base de prestaciones.
                resultado['bonificaciones_no_ibc'] += valor
            elif tipo in ('prima_servicios', 'prima_navidad', 'prima_vacaciones', 'prima_tecnica'):
                resultado['primas'] += valor
            elif tipo == 'viaticos':
                resultado['viaticos'] += valor
            elif tipo == 'gastos_representacion':
                resultado['gastos_representacion'] += valor
            elif tipo in ('auxilio_alimentacion', 'auxilio_transporte', 'auxilio_educacion',
                          'auxilio_vivienda', 'auxilio_conectividad', 'auxilio_rodamiento',
                          'auxilio_comunicaciones'):
                resultado['auxilios_adicionales'] += valor
            elif tipo == 'otro_devengado':
                resultado['otros_devengados'] += valor
            elif tipo in ('retroactivo_salario', 'retroactivo_auxilio', 'retroactivo_otro'):
                resultado['retroactivos'] += valor

            # ---- DEDUCCIONES ----
            elif tipo == 'libranza':
                resultado['libranzas'] += valor
            elif tipo == 'prestamo_empresa':
                resultado['prestamos_empresa'] += valor
            elif tipo == 'anticipo_nomina':
                resultado['anticipos'] += valor
            elif tipo == 'aporte_afc':
                resultado['afc'] += valor
            elif tipo == 'aporte_voluntario_pension':
                resultado['avp'] += valor
            elif tipo == 'aporte_cooperativa':
                resultado['aporte_cooperativa'] += valor
            elif tipo == 'fondo_empleados':
                resultado['fondo_empleados'] += valor
            elif tipo in ('embargo_judicial', 'embargo_alimentos', 'embargo_conyugal'):
                resultado['embargos'].append({
                    'tipo': tipo.replace('embargo_', ''),
                    'valor': valor,
                    'porcentaje': m2(novedad.porcentaje or 0),
                })
            elif tipo == 'sindicato':
                resultado['sindicato'] += valor
            elif tipo == 'descuento_salud_prepagada':
                resultado['salud_prepagada'] += valor
            elif tipo == 'descuento_plan_complementario':
                resultado['plan_complementario'] += valor
            elif tipo == 'otro_descuento':
                resultado['otros_descuentos'] += valor
            # Tipos automáticos (deduccion_salud, deduccion_pension, etc.)
            # se ignoran aquí porque se calculan automáticamente.

        return resultado
    
    def _calcular_nomina_empleado(self, empleado: Empleado) -> dict[str, Any] | None:
        """Calcula la nómina de un empleado"""
        try:
            params = self._obtener_parametros()
            smlmv = params['smlmv']
            auxilio_transporte_base = params['auxilio_transporte']
            uvt = params['uvt']

            # Tasas de seguridad social y parafiscales leídas de la BD (o fallback a constantes)
            # Se construyen en un dict para pasarlas a los servicios de cálculo.
            TASA_KEYS = (
                'tasa_salud_empleado', 'tasa_pension_empleado',
                'tasa_salud_empleador', 'tasa_pension_empleador',
                'tasa_caja_compensacion', 'tasa_icbf', 'tasa_sena',
                'tasa_esap', 'tasa_ministerio_educacion',
                'tasa_intereses_cesantias',
                'porcentaje_bonificacion_bajo', 'porcentaje_bonificacion_alto',
            )
            tasas = {k: params[k] for k in TASA_KEYS if k in params}
            
            salario_base = int(empleado.salario_base)
            clase_riesgo = self._obtener_clase_riesgo_arl(empleado)
            tipo_salario = empleado.tipo_salario
            
            # Obtener novedades
            novedades = self._obtener_novedades_empleado(empleado.id)
            
            # ── Clasificación de ausencias ──────────────────────────────────────
            #
            # Grupo A — Sin pago: reducen días_trabajados y generan $0 para esos días.
            #   licencia_no_remunerada, suspension
            #
            # Grupo B — Cubiertas por tercero al 100 %: empleado recibe salario completo;
            #   el empleador adelanta y recobra a la EPS/ARL.
            #   Maternidad (Ley 1822/2017)  → EPS reembolsa 100 %
            #   Paternidad  (Ley 2114/2021) → EPS reembolsa 100 %
            #   AT / Enf. laboral           → ARL reembolsa 100 % desde día 1
            #
            # Grupo C — EG (Enfermedad General): 66.67 % días 1-90 / 50 % días 91-180.
            #   El valor específico se calcula con _calcular_tramos_incapacidad_eg.
            #
            # Grupo D — Vacaciones: las paga el módulo Prestaciones; en nómina se
            #   excluyen para evitar doble pago.
            #
            # Todos los grupos reducen dias_trabajados (el empleado no está presente),
            # pero solo el Grupo A genera $0 para esos días; los demás generan un pago
            # separado (sueldo_cubierto_tercero, valor_incapacidad_eg).

            valor_dia = salario_base / 30

            dias_sin_pago        = novedades['dias_licencia_no_remunerada'] + novedades['dias_suspension']
            dias_cubiertos_tercero = (
                novedades['dias_licencia_maternidad'] +
                novedades['dias_licencia_paternidad'] +
                novedades['dias_incapacidad_laboral']   # AT + EL: ARL 100 % desde día 1
            )
            dias_eg              = novedades['dias_incapacidad_general']
            dias_vacaciones_en_periodo = novedades['dias_vacaciones']

            # Días efectivamente trabajados (empleado presente en su puesto)
            dias_trabajados = max(
                0,
                self.periodo.dias_laborados
                - dias_sin_pago
                - dias_cubiertos_tercero
                - dias_eg
                - dias_vacaciones_en_periodo
            )

            # Pago por días cubiertos por EPS/ARL al 100 % (línea separada en colilla)
            sueldo_cubierto_tercero = round(valor_dia * dias_cubiertos_tercero)

            # Auxilio de transporte: solo aplica a los días efectivamente trabajados.
            # Todos los días de ausencia (cualquier grupo) quedan excluidos porque el
            # empleado no se desplaza. Como dias_trabajados ya excluye las ausencias,
            # dias_sin_auxilio = 0 dentro de ese bloque.
            dias_sin_auxilio = 0
            
            # ==========================================
            # 1. CALCULAR DEVENGADOS
            # ==========================================
            valor_hora = calcular_valor_hora(salario_base)
            
            # Sueldo básico
            sueldo = calcular_salario_basico(salario_base, dias_trabajados)
            
            # Auxilio de transporte / Conectividad digital
            # Reglas:
            #  - auxilio_conectividad=True  -> teletrabajo, recibe conectividad en lugar de transporte
            #  - subsidio_transporte=False  -> sin auxilio (vive en el sitio, empresa provee transporte)
            #  - subsidio_transporte=True   -> cálculo normal (tope 2 SMLMV, proporcional a días)
            if empleado.auxilio_conectividad:
                # Teletrabajo: auxilio de conectividad digital (Decreto 2231/2022)
                # dias_trabajados ya excluye ausencias → auxilio proporcional directo.
                auxilio = round((params['auxilio_conectividad_digital'] * dias_trabajados) / 30)
            elif empleado.subsidio_transporte:
                # Cálculo normal con tope 2 SMLMV
                auxilio = calcular_auxilio_transporte(
                    salario_base,
                    dias_trabajados,
                    auxilio_transporte_base,
                    smlmv,
                    dias_sin_auxilio
                )
            else:
                # Sin auxilio: empleado vive en el lugar de trabajo o empresa provee transporte
                auxilio = 0

            # Subsidio de alimentación (opcional por entidad, configurable por empleado)
            subsidio_alim = 0
            if empleado.subsidio_alimentacion and params.get('subsidio_alimentacion', 0) > 0:
                subsidio_alim = round((params['subsidio_alimentacion'] * dias_trabajados) / 30)
            
            # ── Incapacidad por Enfermedad General (Art. 227 CST) ──────────────
            # Días 1-2:  empleador paga 66.67 % del valor/día (costo propio, sin reembolso)
            # Días 3-90: EPS paga 66.67 % (empleador adelanta → recobra a la EPS)
            # Días 91-180: EPS paga 50.00 % (empleador adelanta → recobra a la EPS)
            # El valor se muestra en nómina para que el empleado lo vea; el recobro
            # es un proceso separado que realiza el área de RRHH ante la EPS.
            tramos_eg = novedades['tramos_incapacidad_eg']
            valor_dia_base = salario_base / 30
            valor_incapacidad_eg = round(
                valor_dia_base * (tramos_eg['dias_empleador'] + tramos_eg['dias_eps_66']) * (2 / 3)
                + valor_dia_base * tramos_eg['dias_eps_50'] * 0.50
            )

            # Horas extras (los servicios reciben salario_base y calculan valor_hora internamente)
            he_diurnas = calcular_horas_extras_diurnas(salario_base, novedades['horas_extras_diurnas'])
            he_nocturnas = calcular_horas_extras_nocturnas(salario_base, novedades['horas_extras_nocturnas'])
            he_dom_diurnas = calcular_horas_extras_dominicales_diurnas(salario_base, novedades['horas_extras_dominicales_diurnas'])
            he_dom_nocturnas = calcular_horas_extras_dominicales_nocturnas(salario_base, novedades['horas_extras_dominicales_nocturnas'])
            
            # Recargos
            recargo_noc = calcular_recargo_nocturno(salario_base, novedades['recargo_nocturno_horas'])
            recargo_dom = calcular_recargo_dominical_festivo(salario_base, novedades['recargo_dominical_horas'])
            # Recargo nocturno festivo (110% sobre valor hora) - no tiene helper dedicado
            recargo_noc_fest = round(valor_hora * 1.10 * novedades['recargo_nocturno_festivo_horas'])
            
            # Total devengados
            total_devengados = (
                sueldo +
                sueldo_cubierto_tercero +   # días de maternidad/paternidad/AT/EL (recobro EPS/ARL)
                valor_incapacidad_eg +      # incapacidad EG al 66.67 % / 50 % según tramo
                auxilio +
                subsidio_alim +
                he_diurnas +
                he_nocturnas +
                he_dom_diurnas +
                he_dom_nocturnas +
                recargo_noc +
                recargo_dom +
                recargo_noc_fest +
                novedades['comisiones'] +
                novedades['comisiones_no_ibc'] +
                novedades['bonificaciones'] +
                novedades['bonificaciones_no_ibc'] +
                novedades['primas'] +
                novedades['viaticos'] +
                novedades['gastos_representacion'] +
                novedades['auxilios_adicionales'] +
                novedades['vacaciones_compensadas'] +
                novedades['otros_devengados'] +
                novedades['retroactivos']
            )
            
            # ==========================================
            # 2. CALCULAR IBC Y DEDUCCIONES
            # ==========================================
            # IBC = salario_base + horas extras + comisiones + bonificaciones (NO incluye transporte)
            ibc = calcular_ibc(
                salario_base,
                horas_extras=int(he_diurnas + he_nocturnas + he_dom_diurnas + he_dom_nocturnas),
                comisiones=int(novedades['comisiones']),
                bonificaciones=int(novedades['bonificaciones']),
                smlmv=smlmv,
            )
            
            salud_empleado = calcular_salud_empleado(ibc, tasa=tasas.get('tasa_salud_empleado'))
            pension_empleado = calcular_pension_empleado(ibc, tasa=tasas.get('tasa_pension_empleado'))
            fsp_result = calcular_fsp(salario_base, smlmv)
            
            # Retención en la fuente
            deducciones_obligatorias = salud_empleado + pension_empleado + fsp_result['fsp'] + fsp_result['fsp_adicional']
            retencion = calcular_retencion_fuente(
                total_devengado=int(total_devengados),
                deducciones_permitidas=int(deducciones_obligatorias),
                uvt=uvt,
            )
            
            # Embargos
            neto_para_embargos = total_devengados - salud_empleado - pension_empleado - fsp_result['fsp'] - fsp_result['fsp_adicional']
            total_embargos_result = calcular_total_embargos(
                salario_neto=int(neto_para_embargos),
                smlmv=smlmv,
                embargos=novedades['embargos'],
            )
            
            # Total deducciones
            total_deducciones = (
                salud_empleado +
                pension_empleado +
                fsp_result['fsp'] +
                fsp_result['fsp_adicional'] +
                retencion +
                novedades['libranzas'] +
                total_embargos_result['total'] +
                novedades['prestamos_empresa'] +
                novedades['afc'] +
                novedades['avp'] +
                novedades['aporte_cooperativa'] +
                novedades['fondo_empleados'] +
                novedades['sindicato'] +
                novedades['salud_prepagada'] +
                novedades['plan_complementario'] +
                novedades['anticipos'] +
                novedades['otros_descuentos']
            )
            
            # Neto a pagar
            neto_pagar = total_devengados - total_deducciones
            
            # ==========================================
            # 3. CALCULAR APORTES PATRONALES
            # ==========================================
            aportes = calcular_aportes_patronales(ibc, clase_riesgo, salario_base, smlmv, tasas=tasas)
            
            # ==========================================
            # 4. CALCULAR PROVISIONES
            # ==========================================
            provisiones = calcular_provisiones_mensuales(
                salario_base,
                auxilio,
                tipo_salario,
                smlmv=smlmv,
                umbral_bonificacion_servicios=params.get('umbral_bonificacion_servicios', 0),
                tasas=tasas,
            )
            
            return {
                'empleado_id': empleado.id,
                'dias_trabajados': dias_trabajados,
                # Días de ausencia — para reporte PILA y gestión de recobros
                'dias_licencia_maternidad':  novedades['dias_licencia_maternidad'],
                'dias_licencia_paternidad':  novedades['dias_licencia_paternidad'],
                'dias_incapacidad_laboral':  novedades['dias_incapacidad_laboral'],
                'dias_incapacidad_general':  novedades['dias_incapacidad_general'],
                'dias_licencia_luto':        novedades['dias_licencia_luto'],
                'dias_licencia_remunerada':  novedades['dias_licencia_remunerada'],
                'dias_licencia_no_remunerada': novedades['dias_licencia_no_remunerada'],
                'dias_suspension':           novedades['dias_suspension'],
                'salario_base': salario_base,
                # Devengados
                'sueldo': sueldo,
                # Sueldo de días cubiertos por EPS/ARL (empleador adelanta y recobra)
                'licencias_remuneradas_tercero': sueldo_cubierto_tercero,
                # Incapacidad EG: 66.67% días 1-90 / 50% días 91-180
                'incapacidad_enfermedad_general': valor_incapacidad_eg,
                'tramos_incapacidad_eg': tramos_eg,   # para reportes y recobro EPS
                'auxilio_transporte': auxilio,
                'auxilio_alimentacion': subsidio_alim,
                'horas_extras_diurnas': he_diurnas,
                'horas_extras_nocturnas': he_nocturnas,
                'horas_extras_diurnas_festivas': he_dom_diurnas,
                'horas_extras_nocturnas_festivas': he_dom_nocturnas,
                'recargo_nocturno': recargo_noc,
                'recargo_dominical_festivo': recargo_dom,
                'recargo_nocturno_festivo': recargo_noc_fest,
                'bonificaciones': novedades['bonificaciones'] + novedades['bonificaciones_no_ibc'],
                'comisiones': novedades['comisiones'] + novedades['comisiones_no_ibc'],
                'primas': novedades['primas'],
                'viaticos': novedades['viaticos'],
                'gastos_representacion': novedades['gastos_representacion'],
                'auxilios_adicionales': novedades['auxilios_adicionales'],
                'vacaciones_compensadas': novedades['vacaciones_compensadas'],
                'otros_devengados': novedades['otros_devengados'],
                'retroactivos': novedades['retroactivos'],
                'total_devengados': total_devengados,
                # Deducciones
                'ibc': ibc,
                'deduccion_salud': salud_empleado,
                'deduccion_pension': pension_empleado,
                'deduccion_fsp_solidaridad': fsp_result['fsp'],
                'deduccion_fsp_subsistencia': fsp_result['fsp_adicional'],
                'retencion_fuente': retencion,
                'libranzas': novedades['libranzas'],
                'embargos': total_embargos_result['total'],
                'prestamos_empresa': novedades['prestamos_empresa'],
                'afc': novedades['afc'],
                'avp': novedades['avp'],
                'aporte_cooperativa': novedades['aporte_cooperativa'],
                'fondo_empleados': novedades['fondo_empleados'],
                'sindicato': novedades['sindicato'],
                'salud_prepagada': novedades['salud_prepagada'],
                'plan_complementario': novedades['plan_complementario'],
                'anticipos': novedades['anticipos'],
                'otros_descuentos': novedades['otros_descuentos'],
                'total_deducciones': total_deducciones,
                # Neto
                'neto_pagar': neto_pagar,
                # Aportes patronales
                'aporte_salud_empleador': aportes['salud_empleador'],
                'aporte_pension_empleador': aportes['pension_empleador'],
                'aporte_arl': aportes['arl'],
                'aporte_caja': aportes['caja_compensacion'],
                'aporte_icbf': aportes['icbf'],
                'aporte_sena': aportes['sena'],
                'aporte_esap': aportes['esap'],
                'aporte_men': aportes['ministerio_educacion'],
                'total_aportes_patronales': aportes['total'],
                # Provisiones
                'provision_cesantias': provisiones['cesantias'],
                'provision_intereses_cesantias': provisiones['intereses_cesantias'],
                'provision_prima': provisiones['prima'],
                'provision_vacaciones': provisiones['vacaciones'],
                'provision_prima_navidad': provisiones['prima_navidad'],
                'provision_prima_vacaciones': provisiones['prima_vacaciones'],
                'provision_bonificacion_servicios': provisiones['bonificacion_servicios'],
                'provision_bonificacion_recreacion': provisiones['bonificacion_recreacion'],
                'total_provisiones': provisiones['total'],
            }
            
        except Exception as e:
            try:
                nombre = empleado.nombre_completo
            except Exception:
                nombre = f"Empleado #{empleado.id}"
            self.errores.append({
                'empleado_id': empleado.id,
                'empleado_nombre': nombre,
                'error': str(e),
            })
            return None

    def _calcular_prestacion_empleado(self, empleado: Empleado) -> dict[str, Any] | None:
        """
        Calcula una prestación social específica para un empleado.

        A diferencia de _calcular_nomina_empleado(), este método:
        - NO calcula sueldo básico mensual
        - NO calcula aportes de seguridad social del empleado (salud 4%, pensión 4%)
        - NO calcula aportes patronales (salud 8.5%, pensión 12%, ARL, parafiscales)
        - NO calcula provisiones mensuales
        - SÍ calcula el valor de la prestación específica según tipo_periodo
        - SÍ aplica retención en la fuente sobre la prestación

        Tipos soportados:
        - prima_servicios: 15 días/año, período jul-jun (Dec. 1042/1978 Art. 59)
        - prima_navidad: 30 días/año (Decreto 330/2018)
        - cesantias: 1 mes de salario por año (Decreto 1045/1978)
        - intereses_cesantias: 12% anual sobre cesantías (Ley 50/1990)
        - vacaciones: 15 días hábiles por año de servicio (Dec. 1045/1978)
        """
        try:
            from datetime import date

            tipo = self.periodo.tipo_periodo
            params = self._obtener_parametros()
            uvt = params['uvt']

            salario_base = Decimal(str(empleado.salario_base))

            # Factores salariales del empleado (simplificado — se pueden
            # expandir capturando novedades de tipo gastos_representacion, etc.)
            auxilio_transporte_base = Decimal(str(params['auxilio_transporte']))
            smlmv = params['smlmv']

            # Determinar auxilio de transporte del empleado
            if empleado.auxilio_conectividad:
                auxilio = Decimal(str(params.get('auxilio_conectividad_digital', 0)))
            elif empleado.subsidio_transporte and salario_base <= Decimal(str(smlmv * 2)):
                auxilio = auxilio_transporte_base
            else:
                auxilio = Decimal('0')

            # Subsidio alimentación
            subsidio_alim = Decimal('0')
            if empleado.subsidio_alimentacion and params.get('subsidio_alimentacion', 0) > 0:
                subsidio_alim = Decimal(str(params['subsidio_alimentacion']))

            # Fecha de referencia para cálculos
            fecha_referencia = self.periodo.fecha_fin or date(self.periodo.anio, self.periodo.mes, 28)
            fecha_ingreso = empleado.fecha_ingreso
            fecha_retiro = empleado.fecha_retiro

            # Días trabajados según tipo de prestación
            valor_prestacion = Decimal('0')
            campo_nomina = ''  # Campo de NominaEmpleado donde guardar el valor
            dias_laborados = 0

            if tipo == 'prima_servicios':
                # Período: 1 julio (año anterior) → 30 junio (año en curso)
                _, _, dias_periodo = calcular_periodo_prima_servicios_publico(
                    fecha_referencia, fecha_ingreso, fecha_retiro,
                )
                if dias_periodo <= 0:
                    return None

                # Calcular doceava de bonificación por servicios prestados
                # (Decreto 473/2022: factor 35% nivel alto, 50% nivel bajo)
                salario_en_smlmv = salario_base / Decimal(str(smlmv))
                es_nivel_alto = salario_en_smlmv > 2
                factor_bonificacion = Decimal('0.35') if es_nivel_alto else Decimal('0.50')
                bonificacion_anual = salario_base * factor_bonificacion
                doceava_bonificacion = bonificacion_anual / 12

                resultado_prima = calcular_prima_servicios(
                    salario_base=salario_base,
                    auxilio_transporte=auxilio,
                    dias_periodo=dias_periodo,
                    doceava_bonificacion=doceava_bonificacion,
                    subsidio_alimentacion=subsidio_alim,
                )
                valor_prestacion = resultado_prima['valor']
                campo_nomina = 'prima_servicios'
                dias_laborados = dias_periodo

            elif tipo == 'prima_navidad':
                # Período: 1 enero → 31 diciembre del año
                inicio_anio = date(self.periodo.anio, 1, 1)
                inicio_efectivo = max(inicio_anio, fecha_ingreso)
                fin_efectivo = fecha_referencia
                if fecha_retiro and fecha_retiro < fin_efectivo:
                    fin_efectivo = fecha_retiro
                dias_anio = max(0, (fin_efectivo - inicio_efectivo).days + 1)
                # Ajustar a 360 si supera
                dias_anio = min(dias_anio, DIAS_ANIO)
                if dias_anio <= 0:
                    return None

                # Calcular doceavas cascadeadas (Art. 33, Decreto Ley 1045/1978)
                doceavas = calcular_doceavas_prestaciones(
                    salario_base=int(salario_base),
                    auxilio_transporte=int(auxilio),
                    otros_factores_salariales=int(subsidio_alim),
                    smlmv=smlmv,
                )
                resultado_prima = calcular_prima_navidad(
                    salario_base=salario_base,
                    otros_factores_salariales=auxilio + subsidio_alim,
                    dias_anio=dias_anio,
                    doceavas={
                        'bonificacion': Decimal(str(doceavas['doceava_bonificacion'])),
                        'prima_servicios': Decimal(str(doceavas['doceava_prima_servicios'])),
                        'prima_vacaciones': Decimal(str(doceavas['doceava_prima_vacaciones'])),
                    },
                )
                valor_prestacion = resultado_prima['valor']
                campo_nomina = 'prima_navidad'
                dias_laborados = dias_anio

            elif tipo == 'cesantias':
                # Período: 1 enero → 31 diciembre del año
                inicio_anio = date(self.periodo.anio, 1, 1)
                inicio_efectivo = max(inicio_anio, fecha_ingreso)
                fin_efectivo = fecha_referencia
                if fecha_retiro and fecha_retiro < fin_efectivo:
                    fin_efectivo = fecha_retiro
                dias_anio = max(0, (fin_efectivo - inicio_efectivo).days + 1)
                dias_anio = min(dias_anio, DIAS_ANIO)
                if dias_anio <= 0:
                    return None

                # Calcular doceavas cascadeadas (Art. 45, Decreto Ley 1045/1978)
                # Cesantías incluyen TODAS las doceavas: bonificación, prima servicios,
                # prima vacaciones Y prima navidad
                doceavas = calcular_doceavas_prestaciones(
                    salario_base=int(salario_base),
                    auxilio_transporte=int(auxilio),
                    otros_factores_salariales=int(subsidio_alim),
                    smlmv=smlmv,
                )
                base_cesantias = (
                    salario_base + auxilio + subsidio_alim +
                    Decimal(str(doceavas['doceava_bonificacion'])) +
                    Decimal(str(doceavas['doceava_prima_servicios'])) +
                    Decimal(str(doceavas['doceava_prima_vacaciones'])) +
                    Decimal(str(doceavas['doceava_prima_navidad']))
                )
                # Cesantías = (base × días) / 360
                valor_prestacion = (
                    (base_cesantias * Decimal(str(dias_anio))) / Decimal(str(DIAS_ANIO))
                ).quantize(Decimal('1'))
                campo_nomina = 'cesantias'
                dias_laborados = dias_anio

            elif tipo == 'intereses_cesantias':
                # Primero calcular cesantías del año para obtener intereses
                inicio_anio = date(self.periodo.anio, 1, 1)
                inicio_efectivo = max(inicio_anio, fecha_ingreso)
                fin_efectivo = fecha_referencia
                if fecha_retiro and fecha_retiro < fin_efectivo:
                    fin_efectivo = fecha_retiro
                dias_anio = max(0, (fin_efectivo - inicio_efectivo).days + 1)
                dias_anio = min(dias_anio, DIAS_ANIO)
                if dias_anio <= 0:
                    return None

                # Calcular doceavas cascadeadas (Art. 45, Decreto Ley 1045/1978)
                doceavas = calcular_doceavas_prestaciones(
                    salario_base=int(salario_base),
                    auxilio_transporte=int(auxilio),
                    otros_factores_salariales=int(subsidio_alim),
                    smlmv=smlmv,
                )
                base_cesantias = (
                    salario_base + auxilio + subsidio_alim +
                    Decimal(str(doceavas['doceava_bonificacion'])) +
                    Decimal(str(doceavas['doceava_prima_servicios'])) +
                    Decimal(str(doceavas['doceava_prima_vacaciones'])) +
                    Decimal(str(doceavas['doceava_prima_navidad']))
                )
                cesantias_acum = (
                    (base_cesantias * Decimal(str(dias_anio))) / Decimal(str(DIAS_ANIO))
                ).quantize(Decimal('1'))

                # Intereses = (cesantías × días × 12%) / 360
                valor_prestacion = (
                    (cesantias_acum * Decimal(str(dias_anio)) * PRESTACIONES.INTERESES_CESANTIAS)
                    / Decimal(str(DIAS_ANIO))
                ).quantize(Decimal('1'))
                campo_nomina = 'intereses_cesantias'
                dias_laborados = dias_anio

            elif tipo == 'vacaciones':
                # Calcular días de vacaciones pendientes
                vac_info = calcular_dias_vacaciones_pendientes(
                    fecha_ingreso, fecha_referencia,
                    dias_disfrutados=0,  # TODO: integrar con historial de vacaciones
                )
                dias_pendientes = vac_info['dias_pendientes']
                if dias_pendientes <= 0:
                    return None

                resultado_vac = calcular_vacaciones(
                    salario_base=salario_base,
                    dias_pendientes=dias_pendientes,
                )
                valor_prestacion = resultado_vac['valor']
                campo_nomina = 'vacaciones'
                dias_laborados = dias_pendientes

            else:
                # Tipo no soportado como prestación, usar cálculo normal
                return self._calcular_nomina_empleado(empleado)

            if valor_prestacion <= 0:
                return None

            # Retención en la fuente sobre la prestación
            retencion = calcular_retencion_fuente(
                total_devengado=int(valor_prestacion),
                deducciones_permitidas=0,
                uvt=uvt,
            )

            neto_pagar = int(valor_prestacion) - retencion
            total_devengados = int(valor_prestacion)
            total_deducciones = retencion

            return {
                'empleado_id': empleado.id,
                'dias_trabajados': dias_laborados,
                'salario_base': int(salario_base),
                # Devengados: solo la prestación
                'sueldo': 0,
                'auxilio_transporte': 0,
                'auxilio_alimentacion': 0,
                'horas_extras_diurnas': 0,
                'horas_extras_nocturnas': 0,
                'horas_extras_diurnas_festivas': 0,
                'horas_extras_nocturnas_festivas': 0,
                'recargo_nocturno': 0,
                'recargo_dominical_festivo': 0,
                'recargo_nocturno_festivo': 0,
                'bonificaciones': 0,
                'comisiones': 0,
                'primas': 0,
                'viaticos': 0,
                'gastos_representacion': 0,
                'auxilios_adicionales': 0,
                'vacaciones_compensadas': 0,
                'otros_devengados': 0,
                'retroactivos': 0,
                'total_devengados': total_devengados,
                # Campo específico de prestación
                'campo_prestacion': campo_nomina,
                'valor_prestacion': int(valor_prestacion),
                # Deducciones: solo retención en la fuente
                'ibc': 0,
                'deduccion_salud': 0,
                'deduccion_pension': 0,
                'deduccion_fsp_solidaridad': 0,
                'deduccion_fsp_subsistencia': 0,
                'retencion_fuente': retencion,
                'libranzas': 0,
                'embargos': 0,
                'prestamos_empresa': 0,
                'afc': 0,
                'avp': 0,
                'aporte_cooperativa': 0,
                'fondo_empleados': 0,
                'sindicato': 0,
                'salud_prepagada': 0,
                'plan_complementario': 0,
                'anticipos': 0,
                'otros_descuentos': 0,
                'total_deducciones': total_deducciones,
                # Neto
                'neto_pagar': neto_pagar,
                # Aportes patronales: CERO para prestaciones
                'aporte_salud_empleador': 0,
                'aporte_pension_empleador': 0,
                'aporte_arl': 0,
                'aporte_caja': 0,
                'aporte_icbf': 0,
                'aporte_sena': 0,
                'aporte_esap': 0,
                'aporte_men': 0,
                'total_aportes_patronales': 0,
                # Provisiones: CERO para prestaciones
                'provision_cesantias': 0,
                'provision_intereses_cesantias': 0,
                'provision_prima': 0,
                'provision_vacaciones': 0,
                'provision_prima_navidad': 0,
                'provision_prima_vacaciones': 0,
                'provision_bonificacion_servicios': 0,
                'provision_bonificacion_recreacion': 0,
                'total_provisiones': 0,
            }

        except Exception as e:
            try:
                nombre = empleado.nombre_completo
            except Exception:
                nombre = f"Empleado #{empleado.id}"
            self.errores.append({
                'empleado_id': empleado.id,
                'empleado_nombre': nombre,
                'error': str(e),
            })
            return None
    
    @transaction.atomic
    def ejecutar(self) -> ResultadoCalculoNomina:
        """
        Ejecuta el cálculo de nómina para todos los empleados activos del período.
        
        Returns:
            ResultadoCalculoNomina con los totales y errores
        """
        self._cargar_contexto()
        
        # Obtener empleados activos
        empleados = Empleado.objects.filter(
            empresa=self.periodo.empresa,
            estado='activo',
            fecha_ingreso__lte=self.periodo.fecha_fin,
        ).select_related('beneficiario', 'eps', 'fondo_pension', 'banco')
        
        # Filtrar los que tienen fecha de retiro antes del inicio del período
        empleados = [
            emp for emp in empleados
            if not emp.fecha_retiro or emp.fecha_retiro >= self.periodo.fecha_inicio
        ]
        
        # Totales del período
        total_devengados = Decimal('0')
        total_deducciones = Decimal('0')
        total_aportes = Decimal('0')
        total_provisiones = Decimal('0')
        total_neto = Decimal('0')
        nominas_creadas = 0
        empleados_procesados_ids: list[int] = []

        # Determinar si este período es de prestaciones sociales
        es_prestacion = self.periodo.tipo_periodo in TIPOS_PRESTACIONES

        for empleado in empleados:
            if es_prestacion:
                resultado = self._calcular_prestacion_empleado(empleado)
            else:
                resultado = self._calcular_nomina_empleado(empleado)
            
            if resultado:
                # Defaults base para NominaEmpleado
                defaults = {
                        'empresa': self.periodo.empresa,
                        'dias_trabajados': resultado['dias_trabajados'],
                        'salario_base': resultado['salario_base'],
                        'sueldo': resultado['sueldo'],
                        'auxilio_transporte': resultado['auxilio_transporte'],
                        'auxilio_alimentacion': resultado['auxilio_alimentacion'],
                        'horas_extras_diurnas': resultado['horas_extras_diurnas'],
                        'horas_extras_nocturnas': resultado['horas_extras_nocturnas'],
                        'horas_extras_diurnas_festivas': resultado['horas_extras_diurnas_festivas'],
                        'horas_extras_nocturnas_festivas': resultado['horas_extras_nocturnas_festivas'],
                        'recargo_nocturno': resultado['recargo_nocturno'],
                        'recargo_dominical_festivo': resultado['recargo_dominical_festivo'],
                        'bonificaciones': resultado['bonificaciones'],
                        'comisiones': resultado['comisiones'],
                        'total_devengados': resultado['total_devengados'],
                        'deduccion_salud': resultado['deduccion_salud'],
                        'deduccion_pension': resultado['deduccion_pension'],
                        'deduccion_fsp_solidaridad': resultado['deduccion_fsp_solidaridad'],
                        'deduccion_fsp_subsistencia': resultado['deduccion_fsp_subsistencia'],
                        'retencion_fuente': resultado['retencion_fuente'],
                        'libranzas': resultado['libranzas'],
                        'embargos': resultado['embargos'],
                        'prestamos': resultado['prestamos_empresa'],
                        'aporte_afc': resultado['afc'],
                        'aporte_voluntario_pension': resultado['avp'],
                        'total_deducciones': resultado['total_deducciones'],
                        'neto_pagar': resultado['neto_pagar'],
                        'ibc_salud': resultado['ibc'],
                        'ibc_pension': resultado['ibc'],
                        'ibc_arl': resultado['ibc'],
                        'ibc_parafiscales': resultado['ibc'],
                        'aporte_salud_patronal': resultado['aporte_salud_empleador'],
                        'aporte_pension_patronal': resultado['aporte_pension_empleador'],
                        'aporte_arl': resultado['aporte_arl'],
                        'aporte_caja_compensacion': resultado['aporte_caja'],
                        'aporte_icbf': resultado['aporte_icbf'],
                        'aporte_sena': resultado['aporte_sena'],
                        'aporte_esap': resultado.get('aporte_esap', 0),
                        'aporte_men': resultado.get('aporte_men', 0),
                        'total_aportes_patronales': resultado['total_aportes_patronales'],
                        'provision_cesantias': resultado['provision_cesantias'],
                        'provision_intereses_cesantias': resultado['provision_intereses_cesantias'],
                        'provision_prima_servicios': resultado['provision_prima'],
                        'provision_vacaciones': resultado['provision_vacaciones'],
                        'provision_prima_navidad': resultado['provision_prima_navidad'],
                        'provision_prima_vacaciones': resultado.get('provision_prima_vacaciones', 0),
                        'provision_bonificacion_servicios': resultado.get('provision_bonificacion_servicios', 0),
                        'provision_bonificacion_recreacion': resultado.get('provision_bonificacion_recreacion', 0),
                        'total_provisiones': resultado['total_provisiones'],
                        'costo_total_empleado': resultado['total_aportes_patronales'] + resultado['total_provisiones'],
                        'estado': 'calculado',
                        'fecha_calculo': timezone.now(),
                }

                # Para prestaciones: guardar el valor en el campo específico
                # (prima_servicios, prima_navidad, cesantias, intereses_cesantias, vacaciones)
                if es_prestacion and 'campo_prestacion' in resultado:
                    campo = resultado['campo_prestacion']
                    defaults[campo] = resultado['valor_prestacion']

                # Crear o actualizar nómina del empleado
                NominaEmpleado.objects.update_or_create(
                    periodo=self.periodo,
                    empleado=empleado,
                    defaults=defaults,
                )
                
                total_devengados += Decimal(str(resultado['total_devengados']))
                total_deducciones += Decimal(str(resultado['total_deducciones']))
                total_aportes += Decimal(str(resultado['total_aportes_patronales']))
                total_provisiones += Decimal(str(resultado['total_provisiones']))
                total_neto += Decimal(str(resultado['neto_pagar']))
                nominas_creadas += 1
                empleados_procesados_ids.append(empleado.id)

        # Actualizar totales del período
        self.periodo.total_empleados = nominas_creadas
        self.periodo.total_devengados = total_devengados
        self.periodo.total_deducciones = total_deducciones
        self.periodo.total_aportes_patronales = total_aportes
        self.periodo.total_provisiones = total_provisiones
        self.periodo.total_neto_pagar = total_neto
        self.periodo.estado = 'calculado'
        self.periodo.fecha_calculo = timezone.now()
        self.periodo.save()

        # Marcar novedades únicas como aplicadas
        if empleados_procesados_ids:
            from django.db.models import Q as _Q

            # Novedades únicas del período
            Novedad.objects.filter(
                periodo=self.periodo,
                empleado_id__in=empleados_procesados_ids,
                estado='activa',
                frecuencia='unica',
            ).update(estado='aplicada')

            # Novedades flotantes únicas (caso excepcional — lo normal es permanente/periodica)
            Novedad.objects.filter(
                periodo__isnull=True,
                empleado_id__in=empleados_procesados_ids,
                estado='activa',
                frecuencia='unica',
                fecha_inicio__lte=self.periodo.fecha_fin,
            ).filter(
                _Q(fecha_fin__isnull=True) | _Q(fecha_fin__gte=self.periodo.fecha_inicio)
            ).update(estado='aplicada')

        # ====================================================
        # INTEGRACIÓN PRESUPUESTAL: Generar CDP y RP automáticamente
        # ====================================================
        advertencias_presupuestal: list[str] = []
        try:
            from apps.autenticacion.models import Usuario
            from apps.nomina.application.services.integracion_presupuestal_service import (
                IntegracionPresupuestalNominaService,
            )

            usuario = None
            if self.usuario_id:
                usuario = Usuario.objects.filter(id=self.usuario_id).first()
            if not usuario:
                usuario = Usuario.objects.filter(is_superuser=True).first()

            if usuario:
                servicio_presupuestal = IntegracionPresupuestalNominaService()
                resultado_presupuestal = servicio_presupuestal.generar_cdp_y_rp(
                    self.periodo, usuario
                )
                advertencias_presupuestal = resultado_presupuestal.advertencias
            else:
                advertencias_presupuestal.append(
                    'No se encontró un usuario para generar documentos presupuestales.'
                )
        except Exception as e:
            advertencias_presupuestal.append(
                f'No se pudieron generar documentos presupuestales: {str(e)}'
            )

        return ResultadoCalculoNomina(
            periodo_id=self.periodo_id,
            total_empleados=nominas_creadas,
            total_devengados=total_devengados,
            total_deducciones=total_deducciones,
            total_aportes_patronales=total_aportes,
            total_provisiones=total_provisiones,
            total_neto_pagar=total_neto,
            errores=self.errores,
            advertencias_presupuestal=advertencias_presupuestal,
        )
