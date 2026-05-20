"""
Servicio Unificado de Integración Nómina → Presupuestal

Genera automáticamente documentos presupuestales REALES (CDP, RP, OP, PP)
a partir de los datos calculados en un período de nómina.

Soporta 2 tipos de entidad:
  - PUBLICA: 1 centro de costos (ADM).
  - EICE: Múltiples centros (ADM prorrateado, ACU, ALC, ASE directo).

Por cada centro con valores > 0 se generan hasta 2 pares CDP+RP:
  - Servicios Personales (TP1): salarios, horas extras, prestaciones sociales.
  - Contribuciones PILA (TP2): seguridad social patronal + parafiscales.

Flujo del ciclo de vida:
  CALCULAR  → generar_cdp_y_rp(periodo, usuario)
  APROBAR   → generar_op_y_pp(periodo, usuario)
  REABRIR   → anular_documentos(periodo, usuario, motivo)

Mapeo de conceptos:
  - Usa ConfiguracionRubroNomina para mapear (grupo_gasto, centro_costos) → rubro
  - Usa DistribucionCentroCostosModel para prorrateo de empleados administrativos
  - Cada empleado tiene tipo_asignacion_cc (DIRECTA o PRORRATEADA) y centro_costo FK
"""
from datetime import date
from decimal import Decimal
from typing import NamedTuple

_MES_NOMBRE = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre',
}

import logging

from apps.autenticacion.models import Usuario
from apps.comun.models.empresa import TipoEmpresa
from apps.nomina.infrastructure.models.configuracion_rubros import (
    ConfiguracionRubroNomina,
    GrupoGasto,
)
from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
from apps.presupuestal.domain.value_objects.estados_cdp import (
    EstadoCDP,
    FuenteFinanciacionCDP,
    SituacionFondosCDP,
    TipoOperacionCDP,
)
from apps.presupuestal.infrastructure.models import (
    CDPDetalle,
    CertificadoDisponibilidadPresupuestal,
    EstadoOP,
    EstadoPP,
    MedioPago,
    ObligacionPresupuestal,
    PagoPresupuestal,
    PPDetalleRubro,
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
)
from apps.presupuestal.infrastructure.models.rp.rp_model import (
    EstadoRP,
    TipoContratoRP,
)
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


# ────────────────── Resultados ──────────────────

class ResultadoCDPRP(NamedTuple):
    """Resultado de la generación de CDPs y RPs."""
    cdps: list[CertificadoDisponibilidadPresupuestal]
    rps: list[RegistroPresupuestal]
    advertencias: list[str]


class ResultadoOPPP(NamedTuple):
    """Resultado de la generación de OPs y PPs."""
    ops: list[ObligacionPresupuestal]
    pps: list[PagoPresupuestal]
    advertencias: list[str]


# ────────────────── Mapeo Campo NominaEmpleado → GrupoGasto ──────────────────

CAMPO_A_GRUPO: dict[str, str] = {
    # Servicios personales
    'sueldo': GrupoGasto.SALARIOS,
    'horas_extras_diurnas': GrupoGasto.HORAS_EXTRAS,
    'horas_extras_nocturnas': GrupoGasto.HORAS_EXTRAS,
    'horas_extras_diurnas_festivas': GrupoGasto.HORAS_EXTRAS,
    'horas_extras_nocturnas_festivas': GrupoGasto.HORAS_EXTRAS,
    'auxilio_transporte': GrupoGasto.AUX_TRANSPORTE,
    'auxilio_alimentacion': GrupoGasto.SUB_ALIMENTACION,
    # Prestaciones sociales
    'prima_servicios': GrupoGasto.PRIMA_SERVICIOS,
    'prima_navidad': GrupoGasto.PRIMA_NAVIDAD,
    'vacaciones': GrupoGasto.VACACIONES,
    'prima_vacaciones': GrupoGasto.PRIMA_VAC,
    'cesantias': GrupoGasto.CESANTIAS,
    'intereses_cesantias': GrupoGasto.INT_CESANTIAS,
    # Seguridad social patronal
    'aporte_salud_patronal': GrupoGasto.SS_SALUD,
    'aporte_pension_patronal': GrupoGasto.SS_PENSION,
    'aporte_arl': GrupoGasto.SS_ARL,
    # Parafiscales
    'aporte_caja_compensacion': GrupoGasto.PARA_CAJA,
    'aporte_icbf': GrupoGasto.PARA_ICBF,
    'aporte_sena': GrupoGasto.PARA_SENA,
    'aporte_esap': GrupoGasto.PARA_ESAP,
    'aporte_men': GrupoGasto.PARA_MEN,
}


# ────────────────── Clasificación por tipo de CDP/RP ──────────────────

# Servicios Personales + Prestaciones → CDP tipo TP1 (Nómina) + RP tipo NOMINA
GRUPOS_SERVICIOS_PERSONALES: frozenset[str] = frozenset({
    GrupoGasto.SALARIOS, GrupoGasto.HORAS_EXTRAS,
    GrupoGasto.AUX_TRANSPORTE, GrupoGasto.SUB_ALIMENTACION,
    GrupoGasto.CESANTIAS, GrupoGasto.INT_CESANTIAS,
    GrupoGasto.PRIMA_SERVICIOS, GrupoGasto.PRIMA_NAVIDAD,
    GrupoGasto.PRIMA_VAC, GrupoGasto.VACACIONES,
    GrupoGasto.BONO_SERVICIOS, GrupoGasto.BONO_RECREACION,
    GrupoGasto.PRESTACIONES,  # Legacy
})

# Seguridad Social Patronal + Parafiscales → CDP tipo TP2 (Contribuciones) + RP tipo SEGURIDAD_SOCIAL
GRUPOS_CONTRIBUCIONES_PILA: frozenset[str] = frozenset({
    GrupoGasto.SS_SALUD, GrupoGasto.SS_PENSION, GrupoGasto.SS_ARL,
    GrupoGasto.PARA_CAJA, GrupoGasto.PARA_ICBF,
    GrupoGasto.PARA_SENA, GrupoGasto.PARA_ESAP, GrupoGasto.PARA_MEN,
    GrupoGasto.SEG_SOCIAL, GrupoGasto.PARAFISCALES,  # Legacy
})

# Configuración de pares (CDP + RP) por categoría de gasto
_PARES_CONCEPTO = [
    (GRUPOS_SERVICIOS_PERSONALES, TipoOperacionCDP.TP1_NOMINA,
     TipoContratoRP.NOMINA, 'Servicios Personales'),
    (GRUPOS_CONTRIBUCIONES_PILA, TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA,
     TipoContratoRP.SEGURIDAD_SOCIAL, 'Seguridad Social y Parafiscales'),
]


class IntegracionPresupuestalNominaService:
    """
    Servicio unificado que crea documentos presupuestales reales
    a partir de la nómina calculada.

    Diferencia automáticamente PUBLICA vs EICE usando el tipo de empresa.

    Por cada centro con valores > 0, genera hasta 2 pares CDP+RP:
    - Servicios Personales (TP1): salarios, prestaciones.
    - Contribuciones PILA (TP2): seguridad social patronal + parafiscales.
    """

    # ══════════════════════════════════════════════
    #  PASO 1 — CDP + RP (al CALCULAR)
    # ══════════════════════════════════════════════
    @transaction.atomic
    def generar_cdp_y_rp(
        self,
        periodo: PeriodoNomina,
        usuario: Usuario,
    ) -> ResultadoCDPRP:
        """
        Genera o actualiza CDPs y RPs para un período de nómina.

        Por cada centro con valores > 0, crea hasta 2 pares:
        - CDP (TP1) + RP (NOMINA) para Servicios Personales.
        - CDP (TP2) + RP (SEGURIDAD_SOCIAL) para Contribuciones PILA.

        Si ya existen documentos en estado editable (CDP ELABORADO, RP BORRADOR),
        actualiza sus valores en lugar de crear nuevos. Esto permite recalcular
        la nómina múltiples veces antes de aprobarla sin generar documentos
        duplicados ni desperdiciar numeración.

        Si los documentos ya fueron certificados/expedidos (periodo aprobado),
        lanza error porque ya tienen impacto presupuestal.
        """
        advertencias: list[str] = []
        empresa = periodo.empresa
        vigencia = periodo.anio

        # Verificar si existen docs previos no anulados
        rps_previos = RegistroPresupuestal.objects.filter(
            periodo_nomina=periodo,
        ).exclude(estado=EstadoRP.ANULADO)

        if rps_previos.exists():
            # Verificar si hay documentos ya certificados/expedidos (no editables)
            rps_no_editables = rps_previos.exclude(estado=EstadoRP.BORRADOR)
            if rps_no_editables.exists():
                raise ValueError(
                    f'El período {periodo.codigo} tiene RPs que ya fueron expedidos. '
                    'No se pueden modificar documentos con impacto presupuestal.'
                )

            # Los documentos existen y son editables → actualizar en lugar de recrear
            return self._actualizar_cdp_y_rp(periodo, usuario)

        # Cargar configuración de rubros (grupo_gasto, centro_costos) → rubro
        configuraciones = self._cargar_configuraciones(empresa, vigencia)
        if not configuraciones:
            raise ValueError(
                'No hay configuración de rubros nómina para esta vigencia. '
                'Configure los rubros en Nómina → Configuración → Rubros.'
            )

        # Calcular montos agrupados por (centro_costos_id, grupo_gasto)
        distribucion = self._distribuir_nomina_por_centro(periodo, empresa)
        if not distribucion:
            raise ValueError(
                'No se pudieron calcular montos para la nómina. '
                'Verifique que haya empleados con valores calculados.'
            )

        # Verificar disponibilidad presupuestal (advertencia anticipada)
        for centro_id, grupos in distribucion.items():
            for grupos_set, tipo_cdp, tipo_rp, etiqueta in _PARES_CONCEPTO:
                for grupo_gasto, valor in grupos.items():
                    if grupo_gasto not in grupos_set or valor <= 0:
                        continue
                    config = configuraciones.get((grupo_gasto, centro_id))
                    if config and hasattr(config.rubro, 'presupuesto_actual'):
                        disponible = config.rubro.presupuesto_actual - config.rubro.ejecutado - config.rubro.cdps_certificados
                        if disponible < valor:
                            advertencias.append(
                                f'⚠️ Rubro {config.rubro.codigo_completo} ({config.rubro.nombre_cuenta}): '
                                f'disponible ${disponible:,.0f} < requerido ${valor:,.0f}. '
                                f'La certificación del CDP podría fallar.'
                            )

        # Generar un CDP + RP por cada centro con valores
        cdps_creados: list[CertificadoDisponibilidadPresupuestal] = []
        rps_creados: list[RegistroPresupuestal] = []

        for centro_id, grupos in distribucion.items():
            centro_obj = self._get_centro_obj(centro_id)
            centro_label = str(centro_obj) if centro_obj else 'General'

            for grupos_set, tipo_cdp, tipo_rp, etiqueta in _PARES_CONCEPTO:
                # Filtrar solo los grupos de gasto de esta categoría
                detalles_rubro: list[dict] = []
                for grupo_gasto, valor in grupos.items():
                    if grupo_gasto not in grupos_set or valor <= 0:
                        continue
                    config = configuraciones.get((grupo_gasto, centro_id))
                    if not config:
                        advertencias.append(
                            f'Sin configuración de rubro para {grupo_gasto} '
                            f'en centro {centro_label}. Monto ${valor:,.0f} omitido.'
                        )
                        continue
                    detalles_rubro.append({
                        'rubro': config.rubro,
                        'valor': valor,
                        'centro_costos': str(centro_obj) if centro_obj else '',
                    })

                if not detalles_rubro:
                    continue

                valor_total = sum(d['valor'] for d in detalles_rubro)

                # ── Crear CDP ──
                cdp = self._crear_cdp(
                    periodo, empresa, vigencia, usuario,
                    valor_total, detalles_rubro, centro_obj,
                    tipo_operacion=tipo_cdp,
                    etiqueta_concepto=etiqueta,
                )
                cdps_creados.append(cdp)

                # ── Crear RP vinculado al CDP ──
                rp = self._crear_rp(
                    periodo, empresa, vigencia, usuario,
                    cdp, valor_total, detalles_rubro, centro_obj,
                    tipo_contrato=tipo_rp,
                    etiqueta_concepto=etiqueta,
                )
                rps_creados.append(rp)

        if not cdps_creados:
            raise ValueError(
                'No se generó ningún CDP. Revise la configuración de rubros '
                'y la asignación de centros de costos a empleados.'
            )

        # Vincular el primer CDP/RP al campo legacy FK del período
        periodo.cdp_nomina = cdps_creados[0]
        periodo.rp_global = rps_creados[0]
        periodo.save(update_fields=['cdp_nomina_id', 'rp_global_id', 'updated_at'])

        logger.info(
            'Período %s: generados %d CDP(s) y %d RP(s).',
            periodo.codigo, len(cdps_creados), len(rps_creados),
        )

        return ResultadoCDPRP(cdps=cdps_creados, rps=rps_creados, advertencias=advertencias)

    # ══════════════════════════════════════════════
    #  ACTUALIZACIÓN DE CDP + RP EXISTENTES (al RECALCULAR)
    # ══════════════════════════════════════════════
    @transaction.atomic
    def _actualizar_cdp_y_rp(
        self,
        periodo: PeriodoNomina,
        usuario: Usuario,
    ) -> ResultadoCDPRP:
        """
        Actualiza CDPs y RPs existentes con los nuevos valores de nómina.

        Se invoca cuando el usuario recalcula la nómina y ya existen documentos
        presupuestales en estado editable (CDP ELABORADO, RP BORRADOR).

        Estrategia:
        1. Obtener los RPs del periodo → desde ahí llegar a los CDPs
        2. Recalcular la distribución de nómina por centro de costos
        3. Emparejar cada par CDP+RP existente con la distribución nueva
           usando (centro_costos, tipo_contrato) como clave
        4. Actualizar valores totales y detalles por rubro
        5. Si hay nuevos centros/categorías → crear documentos adicionales
        6. Si un centro/categoría ya no tiene valores → eliminar el par
        """
        advertencias: list[str] = []
        empresa = periodo.empresa
        vigencia = periodo.anio

        # Cargar configuración de rubros
        configuraciones = self._cargar_configuraciones(empresa, vigencia)
        if not configuraciones:
            raise ValueError(
                'No hay configuración de rubros nómina para esta vigencia. '
                'Configure los rubros en Nómina → Configuración → Rubros.'
            )

        # Recalcular distribución
        distribucion = self._distribuir_nomina_por_centro(periodo, empresa)
        if not distribucion:
            raise ValueError(
                'No se pudieron calcular montos para la nómina. '
                'Verifique que haya empleados con valores calculados.'
            )

        # Indexar documentos existentes por (centro_costos_id, tipo_contrato)
        rps_existentes = RegistroPresupuestal.objects.filter(
            periodo_nomina=periodo,
            estado=EstadoRP.BORRADOR,
        ).select_related('centro_costos').prefetch_related('cdps__cdp', 'detalles_rubro')

        docs_existentes: dict[tuple, tuple] = {}  # (centro_id, tipo_contrato) → (rp, cdp)
        for rp in rps_existentes:
            centro_id = rp.centro_costos_id
            tipo_contrato = rp.tipo_contrato
            # Obtener CDP vinculado via RPDetalleCDP
            rp_detalle_cdp = rp.cdps.first()
            cdp = rp_detalle_cdp.cdp if rp_detalle_cdp else None
            if cdp:
                docs_existentes[(centro_id, tipo_contrato)] = (rp, cdp)

        cdps_actualizados: list[CertificadoDisponibilidadPresupuestal] = []
        rps_actualizados: list[RegistroPresupuestal] = []
        claves_procesadas: set[tuple] = set()

        for centro_id, grupos in distribucion.items():
            centro_obj = self._get_centro_obj(centro_id)
            centro_label = str(centro_obj) if centro_obj else 'General'

            for grupos_set, tipo_cdp, tipo_rp, etiqueta in _PARES_CONCEPTO:
                # Filtrar grupos de gasto de esta categoría
                detalles_rubro: list[dict] = []
                for grupo_gasto, valor in grupos.items():
                    if grupo_gasto not in grupos_set or valor <= 0:
                        continue
                    config = configuraciones.get((grupo_gasto, centro_id))
                    if not config:
                        advertencias.append(
                            f'Sin configuración de rubro para {grupo_gasto} '
                            f'en centro {centro_label}. Monto ${valor:,.0f} omitido.'
                        )
                        continue
                    detalles_rubro.append({
                        'rubro': config.rubro,
                        'valor': valor,
                        'centro_costos': str(centro_obj) if centro_obj else '',
                    })

                if not detalles_rubro:
                    continue

                valor_total = sum(d['valor'] for d in detalles_rubro)
                clave = (centro_id, tipo_rp)
                claves_procesadas.add(clave)

                if clave in docs_existentes:
                    # ── Actualizar documentos existentes ──
                    rp, cdp = docs_existentes[clave]
                    self._actualizar_cdp(cdp, valor_total, detalles_rubro, periodo)
                    self._actualizar_rp(rp, cdp, valor_total, detalles_rubro, periodo)
                    cdps_actualizados.append(cdp)
                    rps_actualizados.append(rp)
                else:
                    # ── Nuevo centro/categoría: crear documentos ──
                    cdp = self._crear_cdp(
                        periodo, empresa, vigencia, usuario,
                        valor_total, detalles_rubro, centro_obj,
                        tipo_operacion=tipo_cdp,
                        etiqueta_concepto=etiqueta,
                    )
                    cdps_actualizados.append(cdp)

                    rp = self._crear_rp(
                        periodo, empresa, vigencia, usuario,
                        cdp, valor_total, detalles_rubro, centro_obj,
                        tipo_contrato=tipo_rp,
                        etiqueta_concepto=etiqueta,
                    )
                    rps_actualizados.append(rp)

        # Eliminar pares que ya no tienen valores en la nueva distribución
        for clave, (rp, cdp) in docs_existentes.items():
            if clave not in claves_procesadas:
                # Eliminar detalles y documentos huérfanos (borrador, sin impacto)
                rp.detalles_rubro.all().delete()
                rp.cdps.all().delete()
                rp.delete()
                cdp.detalles.all().delete()
                cdp.delete()
                advertencias.append(
                    f'CDP {cdp.numero_cdp} y RP {rp.numero_rp} eliminados '
                    f'porque ya no hay valores para esa categoría.'
                )

        if not cdps_actualizados:
            raise ValueError(
                'No se generó ningún CDP. Revise la configuración de rubros '
                'y la asignación de centros de costos a empleados.'
            )

        # Actualizar referencia legacy del período
        periodo.cdp_nomina = cdps_actualizados[0]
        periodo.rp_global = rps_actualizados[0]
        periodo.save(update_fields=['cdp_nomina_id', 'rp_global_id', 'updated_at'])

        logger.info(
            'Período %s: actualizados %d CDP(s) y %d RP(s) al recalcular nómina.',
            periodo.codigo, len(cdps_actualizados), len(rps_actualizados),
        )

        return ResultadoCDPRP(
            cdps=cdps_actualizados,
            rps=rps_actualizados,
            advertencias=advertencias,
        )

    def _actualizar_cdp(
        self,
        cdp: CertificadoDisponibilidadPresupuestal,
        valor_total: Decimal,
        detalles_rubro: list[dict],
        periodo: PeriodoNomina | None = None,
    ) -> None:
        """Actualiza un CDP existente en ELABORADO con nuevos valores."""
        cdp.valor_total = valor_total
        update_fields = ['valor_total', 'updated_at']
        if periodo:
            fecha_exp = periodo.fecha_expedicion_documentos or periodo.fecha_inicio
            cdp.fecha_expedicion = fecha_exp
            update_fields.append('fecha_expedicion')
        cdp.save(update_fields=update_fields)

        # Reemplazar detalles: eliminar existentes y crear nuevos
        cdp.detalles.all().delete()
        for det in detalles_rubro:
            CDPDetalle.objects.create(
                cdp=cdp,
                rubro_presupuestal=det['rubro'],
                valor=det['valor'],
                porcentaje=Decimal(str(
                    round(float(det['valor']) / float(valor_total) * 100, 2)
                )),
                fuente_financiacion=FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS,
                centro_costos=det.get('centro_costos', ''),
            )

    def _actualizar_rp(
        self,
        rp: RegistroPresupuestal,
        cdp: CertificadoDisponibilidadPresupuestal,
        valor_total: Decimal,
        detalles_rubro: list[dict],
        periodo: PeriodoNomina | None = None,
    ) -> None:
        """Actualiza un RP existente en BORRADOR con nuevos valores."""
        rp.valor_cdp_total = valor_total
        rp.valor_contrato = valor_total
        rp.valor_diferencia = Decimal('0.00')
        update_fields = ['valor_cdp_total', 'valor_contrato', 'valor_diferencia', 'updated_at']
        if periodo:
            fecha_exp = periodo.fecha_expedicion_documentos or periodo.fecha_inicio
            rp.fecha_expedicion = fecha_exp
            update_fields.append('fecha_expedicion')
        rp.save(update_fields=update_fields)

        # Actualizar RPDetalleCDP usando update() directo para evitar
        # la validación clean() que compara contra cdp.disponible.
        # Es seguro porque el CDP ya fue actualizado con el nuevo valor_total
        # y el documento está en BORRADOR (sin impacto presupuestal).
        RPDetalleCDP.objects.filter(
            rp=rp, cdp=cdp,
        ).update(
            valor_comprometido=valor_total,
            valor_disponible_cdp=cdp.valor_total,
        )

        # Reemplazar detalles de rubro
        rp.detalles_rubro.all().delete()
        for det in detalles_rubro:
            RPDetalleRubro.objects.create(
                rp=rp,
                rubro_presupuestal=det['rubro'],
                valor=det['valor'],
                porcentaje=Decimal(str(
                    round(float(det['valor']) / float(valor_total) * 100, 2)
                )),
                created_by=rp.created_by,
            )

    # ══════════════════════════════════════════════
    #  PASO 2 — OP + PP (al APROBAR)
    # ══════════════════════════════════════════════
    @transaction.atomic
    def generar_op_y_pp(
        self,
        periodo: PeriodoNomina,
        usuario: Usuario,
        fecha_expedicion: date | None = None,
        omitir_pp: bool = False,
        auto_confirmar_pp: bool = False,
    ) -> ResultadoOPPP:
        """
        Genera OPs y PPs a partir de los RPs del período.
        Una OP + PP por cada RP asociado (no anulado).

        Args:
            periodo: Período de nómina a procesar
            usuario: Usuario que realiza la acción
            fecha_expedicion: Fecha de expedición para OP y PP. Si no se especifica,
                             se usa periodo.fecha_expedicion_documentos o periodo.fecha_inicio.
            omitir_pp: Si True, genera OP (causada) pero NO genera PP.
                      Usado para cesantías que quedan como cuentas por pagar.
            auto_confirmar_pp: Si True, confirma el PP inmediatamente después de crearlo
                      (ELABORADO → PAGADO), y la OP queda PAGADA automáticamente.
                      Usar para prestaciones colectivas donde el pago es automático.

        Returns:
            ResultadoOPPP con las OPs y PPs creadas
        """
        advertencias: list[str] = []
        empresa = periodo.empresa
        vigencia = periodo.anio

        # ════════════════════════════════════════════
        # CERTIFICAR DOCUMENTOS antes de generar OP/PP
        # ════════════════════════════════════════════
        # Certifica los CDPs y expide los RPs que están en estado inicial.
        # Esto separa la creación (ELABORADO/BORRADOR, editables) de la
        # aprobación (CERTIFICADO/EXPEDIDO, con impacto en saldos).
        try:
            resultado_certificacion = self.certificar_documentos_nomina(periodo, usuario)
            if resultado_certificacion['advertencias']:
                advertencias.extend(resultado_certificacion['advertencias'])
        except ValueError as e:
            # Si no hay documentos para certificar, re-lanzar el error
            # (significa que no se calculó la nómina primero)
            raise ValueError(str(e))

        # Obtener RPs del período (recargados, ahora en EXPEDIDO)
        rps = list(
            RegistroPresupuestal.objects.filter(
                periodo_nomina=periodo,
            ).exclude(estado=EstadoRP.ANULADO)
        )

        if not rps:
            raise ValueError(
                'El período no tiene RPs asociados. '
                'Calcule la nómina primero para generar CDP/RP.'
            )

        # Verificar que no haya OPs previas activas
        ops_previas = ObligacionPresupuestal.objects.filter(
            rp__in=rps,
        ).exclude(estado=EstadoOP.ANULADA)
        if ops_previas.exists():
            raise ValueError(
                f'El período {periodo.codigo} ya tiene OPs activas. '
                'Anúlelas primero si desea regenerar.'
            )

        # Usar fecha proporcionada, o la del periodo, o la fecha inicio
        fecha_expedicion = (
            fecha_expedicion
            or periodo.fecha_expedicion_documentos
            or periodo.fecha_inicio
        )
        ops_creados: list[ObligacionPresupuestal] = []
        pps_creados: list[PagoPresupuestal] = []

        for rp in rps:
            centro_label = str(rp.centro_costos) if rp.centro_costos else 'General'
            valor_op = rp.valor_contrato or rp.valor_cdp_total

            # Determinar etiqueta según tipo de RP
            es_pila = rp.tipo_contrato == TipoContratoRP.SEGURIDAD_SOCIAL
            etiqueta_doc = 'seguridad social y parafiscales' if es_pila else 'nómina'
            mes_label = f'mes de {_MES_NOMBRE.get(periodo.mes, periodo.mes)} de {vigencia}'

            # ── Crear OP ──
            numero_op = self._generar_numero_op(empresa, vigencia)
            op = ObligacionPresupuestal.objects.create(
                rp=rp,
                empresa=empresa,
                vigencia_fiscal=vigencia,
                numero_op=numero_op,
                documento_tipo='NOMINA',
                documento_numero=periodo.codigo,
                documento_fecha=fecha_expedicion,
                objeto_obligacion=(
                    f'Obligación {etiqueta_doc} {mes_label} '
                    f'- {periodo.get_tipo_periodo_display()}'
                    f'{" [" + centro_label + "]" if centro_label != "General" else ""}'
                ),
                valor_total=valor_op,
                estado=EstadoOP.ELABORADA,
                fecha_expedicion=fecha_expedicion,
                created_by=usuario,
            )
            op.crear_detalles_rubro(usuario=usuario, num_cuotas=1)

            # ── Causar OP automáticamente ──
            # Dispara el signal contable (generar_asiento_presupuestal)
            try:
                op.causar(usuario)
            except (ValidationError, Exception) as exc:
                advertencias.append(
                    f'OP {op.numero_op} creada pero no se pudo causar: {exc}'
                )
                logger.warning(
                    'No se pudo causar OP %s del período %s: %s',
                    op.numero_op, periodo.codigo, exc,
                )

            ops_creados.append(op)

            # ── Crear PP (solo si no se omite) ──
            if not omitir_pp:
                numero_pp = self._generar_numero_pp(empresa, vigencia)
                pp = PagoPresupuestal.objects.create(
                    numero_pp=numero_pp,
                    vigencia_fiscal=vigencia,
                    empresa=empresa,
                    op=op,
                    valor_pago=valor_op,
                    concepto_pago=(
                        f'Pago {etiqueta_doc} {mes_label} '
                        f'- {periodo.get_tipo_periodo_display()}'
                        f'{" [" + centro_label + "]" if centro_label != "General" else ""}'
                    ),
                    medio_pago=MedioPago.TRANSFERENCIA,
                    estado=EstadoPP.ELABORADO,
                    fecha_expedicion=fecha_expedicion,
                    created_by=usuario,
                )

                for det_op in op.detalles_rubro.all():
                    PPDetalleRubro.objects.create(
                        pp=pp,
                        rubro_presupuestal=det_op.rubro_presupuestal,
                        op_detalle_rubro=det_op,
                        valor=det_op.valor,
                        created_by=usuario,
                    )

                pps_creados.append(pp)

                # ── Auto-confirmar PP si se solicitó (prestaciones colectivas) ──
                if auto_confirmar_pp:
                    try:
                        pp.confirmar_pago(usuario)
                    except Exception as exc:
                        advertencias.append(
                            f'PP {pp.numero_pp} creado pero no se pudo confirmar: {exc}'
                        )
                        logger.warning(
                            'No se pudo confirmar PP %s del período %s: %s',
                            pp.numero_pp, periodo.codigo, exc,
                        )
            else:
                advertencias.append(
                    f'OP {op.numero_op}: PP omitido — queda como cuenta por pagar.'
                )

        # Vincular primer OP/PP al campo legacy FK del período
        periodo.op_nomina = ops_creados[0]
        if pps_creados:
            periodo.pp_nomina = pps_creados[0]
            periodo.save(update_fields=['op_nomina_id', 'pp_nomina_id', 'updated_at'])
        else:
            periodo.save(update_fields=['op_nomina_id', 'updated_at'])

        logger.info(
            'Período %s: generados %d OP(s) y %d PP(s).',
            periodo.codigo, len(ops_creados), len(pps_creados),
        )

        return ResultadoOPPP(ops=ops_creados, pps=pps_creados, advertencias=advertencias)

    # ════════════════════════════════════════════
    #  ORQUESTACIÓN POST-APROBACIÓN
    # ════════════════════════════════════════════

    # Tipos de período que son cuentas por pagar
    # (se genera OP pero NO PP ni comprobante de egreso)
    TIPOS_CUENTA_POR_PAGAR: frozenset[str] = frozenset({'cesantias'})

    # Tipos de período donde se genera UN comprobante de egreso por EMPLEADO
    # (prestaciones colectivas, excluye cesantías que van a CxP)
    TIPOS_PRESTACIONES_COLECTIVAS: frozenset[str] = frozenset({
        'prima_servicios', 'prima_navidad', 'intereses_cesantias', 'vacaciones',
    })

    @transaction.atomic
    def orquestar_post_aprobacion(
        self,
        periodo: PeriodoNomina,
        usuario: Usuario,
        fecha_expedicion: date | None = None,
        omitir_pp: bool | None = None,
        planilla_pago_diferido: bool = False,
    ) -> dict:
        """
        Orquesta todo el flujo post-aprobación de nómina:
        1. Genera OP/PP (con auto-causar y auto-confirmar pago)
        2. Genera ComprobanteEgresoNomina con detalles por empleado
        3. Genera ComprobantePagoPILA con detalles PILA por empleado

        Para cesantías, genera OP pero NO PP ni comprobante de egreso
        (quedan como cuentas por pagar de la vigencia).

        Para intereses a cesantías, el caller puede pasar omitir_pp=True
        si desea dejarlos como cuentas por pagar (configurable).

        Args:
            periodo: PeriodoNomina en estado APROBADO
            usuario: Usuario que ejecuta
            fecha_expedicion: Fecha opcional para documentos
            omitir_pp: Forzar omisión de PP. Si None, se auto-detecta
                      según tipo_periodo (cesantías → True, otros → False).

        Returns:
            dict con keys: resultado_op_pp, comprobante_egreso, comprobante_pila, advertencias
        """
        advertencias: list[str] = []

        # Auto-detectar si se omite PP según tipo de período
        if omitir_pp is None:
            omitir_pp = periodo.tipo_periodo in self.TIPOS_CUENTA_POR_PAGAR

        # 1. Generar OP/PP (causar OP; para prestaciones colectivas, confirmar PP también)
        es_colectiva = periodo.tipo_periodo in self.TIPOS_PRESTACIONES_COLECTIVAS
        resultado = self.generar_op_y_pp(
            periodo, usuario, fecha_expedicion,
            omitir_pp=omitir_pp,
            auto_confirmar_pp=es_colectiva,
        )
        advertencias.extend(resultado.advertencias)

        # 2. Generar ComprobanteEgresoNomina (solo si hay PPs)
        comprobante_egreso = None
        if not omitir_pp:
            try:
                es_colectivo = periodo.tipo_periodo in self.TIPOS_PRESTACIONES_COLECTIVAS
                if es_colectivo:
                    # Genera un comprobante por empleado (prestaciones sociales colectivas)
                    comprobante_egreso = self._generar_comprobantes_egreso_colectivos(
                        periodo, usuario, resultado.pps,
                    )
                else:
                    # Genera un comprobante consolidado (nómina regular)
                    comprobante_egreso = self._generar_comprobante_egreso(
                        periodo, usuario, resultado.pps,
                    )
            except Exception as exc:
                advertencias.append(f'No se pudo generar ComprobanteEgresoNomina: {exc}')
                logger.warning('Error generando ComprobanteEgresoNomina para %s: %s', periodo.codigo, exc, exc_info=True)
        else:
            advertencias.append(
                f'Comprobante de egreso omitido — {periodo.get_tipo_periodo_display()} '
                f'queda como cuenta por pagar.'
            )

        # 3. Generar ComprobantePagoPILA (solo si hay PPs)
        comprobante_pila = None
        if not omitir_pp:
            try:
                from apps.contabilidad.domain.services.generador_comprobante_pila import (
                    GeneradorComprobantePILA,
                )
                pp_pila = None
                # Use second PP if exists (PILA is typically separate PP), else first
                if len(resultado.pps) > 1:
                    pp_pila = resultado.pps[1]
                elif resultado.pps:
                    pp_pila = resultado.pps[0]
                # Si el pago de planilla es diferido, no vinculamos el PP al comprobante.
                # El PP existe (ya creado por generar_op_y_pp), pero el ComprobantePILA
                # queda en estado LIQUIDADO hasta que el usuario registre el pago real.
                pago_presupuestal_pila = None if planilla_pago_diferido else pp_pila
                comprobante_pila = GeneradorComprobantePILA.generar(
                    periodo, usuario, pago_presupuestal=pago_presupuestal_pila,
                )
            except Exception as exc:
                advertencias.append(f'No se pudo generar ComprobantePagoPILA: {exc}')
                logger.warning('Error generando ComprobantePagoPILA para %s: %s', periodo.codigo, exc, exc_info=True)

        # Persistir advertencias en el periodo si las hay
        if advertencias:
            try:
                periodo.advertencias_cierre = advertencias
                periodo.save(update_fields=['advertencias_cierre'])
            except Exception:
                pass  # No fallar el flujo principal por este campo

        return {
            'resultado_op_pp': resultado,
            'comprobante_egreso': comprobante_egreso,
            'comprobante_pila': comprobante_pila,
            'advertencias': advertencias,
        }

    def _generar_comprobante_egreso(
        self,
        periodo: PeriodoNomina,
        usuario: Usuario,
        pps: list[PagoPresupuestal],
    ):
        """
        Genera un ComprobanteEgresoNomina con detalles por empleado.
        """
        from apps.contabilidad.infrastructure.models import (
            ComprobanteEgresoNomina,
            DetalleEgresoNomina,
            EstadoEgresoNomina,
        )

        empresa = periodo.empresa

        # Check existing
        existente = ComprobanteEgresoNomina.objects.filter(
            periodo_nomina=periodo,
        ).exclude(estado=EstadoEgresoNomina.ANULADO).first()
        if existente:
            logger.info('ComprobanteEgresoNomina ya existe para %s', periodo.codigo)
            return existente

        # Numero consecutivo
        ultimo = ComprobanteEgresoNomina.objects.filter(
            empresa=empresa,
        ).order_by('-numero').values_list('numero', flat=True).first()
        numero = (ultimo or 0) + 1

        pp_nomina = pps[0] if pps else None

        # Fecha del egreso = la misma del PP (certificación de pago)
        # para que coincida con la FECHA EXP. de la OP/PP
        fecha_egreso = (
            (pp_nomina.fecha_expedicion if pp_nomina else None)
            or periodo.fecha_expedicion_documentos
            or (periodo.fecha_aprobacion.date() if periodo.fecha_aprobacion else None)
            or timezone.now().date()
        )

        egreso = ComprobanteEgresoNomina.objects.create(
            empresa=empresa,
            periodo_nomina=periodo,
            pago_presupuestal=pp_nomina,
            numero=numero,
            fecha=fecha_egreso,
            concepto=(
                f'Egreso nómina mes de {_MES_NOMBRE.get(periodo.mes, periodo.mes)} '
                f'de {periodo.anio} - {periodo.get_tipo_periodo_display()}'
            ),
            estado=EstadoEgresoNomina.APROBADO,
            creado_por=usuario,
        )

        nominas = NominaEmpleado.objects.filter(
            periodo=periodo,
        ).exclude(
            estado=NominaEmpleado.EstadoNomina.ANULADO,
        ).select_related('empleado__beneficiario')

        total_dev = Decimal('0.00')
        total_ded = Decimal('0.00')
        detalles = []

        for nom in nominas:
            beneficiario = getattr(nom.empleado, 'beneficiario', None)
            if not beneficiario:
                logger.warning('Empleado %s sin beneficiario, omitiendo en egreso', nom.empleado)
                continue

            # Detalle DEVENGADO
            if nom.total_devengados > 0:
                detalles.append(DetalleEgresoNomina(
                    egreso=egreso,
                    nomina_empleado=nom,
                    beneficiario=beneficiario,
                    tipo_concepto=DetalleEgresoNomina.TipoConcepto.DEVENGADO,
                    concepto=f'Devengados {nom.empleado}',
                    valor=nom.total_devengados,
                ))
                total_dev += nom.total_devengados

            # Detalle DEDUCCION
            if nom.total_deducciones > 0:
                detalles.append(DetalleEgresoNomina(
                    egreso=egreso,
                    nomina_empleado=nom,
                    beneficiario=beneficiario,
                    tipo_concepto=DetalleEgresoNomina.TipoConcepto.DEDUCCION,
                    concepto=f'Deducciones {nom.empleado}',
                    valor=nom.total_deducciones,
                ))
                total_ded += nom.total_deducciones

            # Detalle APORTES PATRONALES
            if nom.total_aportes_patronales > 0:
                detalles.append(DetalleEgresoNomina(
                    egreso=egreso,
                    nomina_empleado=nom,
                    beneficiario=beneficiario,
                    tipo_concepto=DetalleEgresoNomina.TipoConcepto.APORTE_PATRONAL,
                    concepto=f'Aportes patronales {nom.empleado}',
                    valor=nom.total_aportes_patronales,
                ))

        if detalles:
            DetalleEgresoNomina.objects.bulk_create(detalles)
        else:
            logger.warning('ComprobanteEgresoNomina %d sin detalles (0 empleados con beneficiario)', numero)

        egreso.total_devengados = total_dev
        egreso.total_deducciones = total_ded
        egreso.total_neto = total_dev - total_ded
        egreso.save(update_fields=[
            'total_devengados', 'total_deducciones', 'total_neto', 'updated_at',
        ])

        # ── Vincular al asiento contable NOMINA_PERIODO ya creado por signal ──
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        cc_nomina = ComprobanteContable.objects.filter(
            referencia_modulo='NOMINA_PERIODO',
            referencia_id=periodo.id,
        ).first()
        if cc_nomina and not egreso.comprobante_contable_id:
            egreso.comprobante_contable = cc_nomina
            egreso.save(update_fields=['comprobante_contable'])

        logger.info(
            'ComprobanteEgresoNomina %d generado para %s: neto=%s',
            egreso.numero, periodo.codigo, egreso.total_neto,
        )
        return egreso

    def _generar_comprobantes_egreso_colectivos(
        self,
        periodo: PeriodoNomina,
        usuario: Usuario,
        pps: list[PagoPresupuestal],
    ) -> list:
        """
        Genera un ComprobanteEgresoNomina INDIVIDUAL por cada empleado activo
        del período. Usado en prestaciones sociales colectivas (prima de servicios,
        prima de navidad, intereses a las cesantías, vacaciones).

        Returns:
            Lista de ComprobanteEgresoNomina creados.
        """
        from apps.contabilidad.infrastructure.models import (
            ComprobanteEgresoNomina,
            DetalleEgresoNomina,
            EstadoEgresoNomina,
        )

        empresa = periodo.empresa
        pp_nomina = pps[0] if pps else None

        fecha_egreso = (
            (pp_nomina.fecha_expedicion if pp_nomina else None)
            or periodo.fecha_expedicion_documentos
            or (periodo.fecha_aprobacion.date() if periodo.fecha_aprobacion else None)
            or timezone.now().date()
        )

        nominas = NominaEmpleado.objects.filter(
            periodo=periodo,
        ).exclude(
            estado=NominaEmpleado.EstadoNomina.ANULADO,
        ).select_related('empleado__beneficiario')

        # Número de secuencia inicial
        ultimo = ComprobanteEgresoNomina.objects.filter(
            empresa=empresa,
        ).order_by('-numero').values_list('numero', flat=True).first()
        siguiente_numero = (ultimo or 0) + 1

        comprobantes_creados = []

        for nom in nominas:
            beneficiario = getattr(nom.empleado, 'beneficiario', None)
            if not beneficiario:
                logger.warning(
                    'Empleado %s sin beneficiario, omitiendo comprobante egreso colectivo',
                    nom.empleado,
                )
                continue

            # Verificar que no exista ya para este empleado en este periodo
            existente = ComprobanteEgresoNomina.objects.filter(
                periodo_nomina=periodo,
                # Identificamos el comprobante del empleado por su nomina_empleado en los detalles
            ).exclude(estado=EstadoEgresoNomina.ANULADO).filter(
                detalles__nomina_empleado=nom,
            ).first()
            if existente:
                logger.info(
                    'ComprobanteEgresoNomina ya existe para empleado %s en %s',
                    nom.empleado, periodo.codigo,
                )
                comprobantes_creados.append(existente)
                continue

            tipo_label = periodo.get_tipo_periodo_display()
            egreso = ComprobanteEgresoNomina.objects.create(
                empresa=empresa,
                periodo_nomina=periodo,
                pago_presupuestal=pp_nomina,
                numero=siguiente_numero,
                fecha=fecha_egreso,
                concepto=(
                    f'{tipo_label} {periodo.anio} — {nom.empleado}'
                ),
                estado=EstadoEgresoNomina.APROBADO,
                creado_por=usuario,
            )
            siguiente_numero += 1

            detalles = []
            total_dev = Decimal('0.00')
            total_ded = Decimal('0.00')

            if nom.total_devengados > 0:
                detalles.append(DetalleEgresoNomina(
                    egreso=egreso,
                    nomina_empleado=nom,
                    beneficiario=beneficiario,
                    tipo_concepto=DetalleEgresoNomina.TipoConcepto.DEVENGADO,
                    concepto=f'Devengados {tipo_label} {nom.empleado}',
                    valor=nom.total_devengados,
                ))
                total_dev += nom.total_devengados

            if nom.total_deducciones > 0:
                detalles.append(DetalleEgresoNomina(
                    egreso=egreso,
                    nomina_empleado=nom,
                    beneficiario=beneficiario,
                    tipo_concepto=DetalleEgresoNomina.TipoConcepto.DEDUCCION,
                    concepto=f'Deducciones {tipo_label} {nom.empleado}',
                    valor=nom.total_deducciones,
                ))
                total_ded += nom.total_deducciones

            if nom.total_aportes_patronales > 0:
                detalles.append(DetalleEgresoNomina(
                    egreso=egreso,
                    nomina_empleado=nom,
                    beneficiario=beneficiario,
                    tipo_concepto=DetalleEgresoNomina.TipoConcepto.APORTE_PATRONAL,
                    concepto=f'Aportes patronales {tipo_label} {nom.empleado}',
                    valor=nom.total_aportes_patronales,
                ))

            if detalles:
                DetalleEgresoNomina.objects.bulk_create(detalles)

            egreso.total_devengados = total_dev
            egreso.total_deducciones = total_ded
            egreso.total_neto = total_dev - total_ded
            egreso.save(update_fields=['total_devengados', 'total_deducciones', 'total_neto', 'updated_at'])

            comprobantes_creados.append(egreso)

        logger.info(
            '%d comprobantes de egreso individuales generados para %s (%s)',
            len(comprobantes_creados), periodo.codigo, periodo.get_tipo_periodo_display(),
        )
        return comprobantes_creados

    # ════════════════════════════════════════════
    #  CERTIFICACIÓN DE DOCUMENTOS (al APROBAR)
    # ════════════════════════════════════════════
    @transaction.atomic
    def certificar_documentos_nomina(
        self,
        periodo: PeriodoNomina,
        usuario: Usuario,
    ) -> dict[str, list]:
        """
        Certifica los CDPs y expide los RPs de un periodo de nómina.

        Se invoca antes de generar OP/PP para asegurar que los documentos
        presupuestales estén en estado final (CERTIFICADO/EXPEDIDO).

        Es tolerante con documentos que ya se encuentren en estado final:
        - CDPs ya CERTIFICADOS se omiten sin error.
        - RPs ya EXPEDIDOS se omiten sin error.
        - Si *todos* los documentos ya estaban en su estado final,
          simplemente marca el periodo como certificado y continúa.

        Args:
            periodo: Periodo de nómina con CDPs y RPs creados
            usuario: Usuario que certifica/expide

        Returns:
            Dict con listas de documentos procesados y advertencias

        Raises:
            ValueError: Si no hay CDPs asociados al periodo
        """
        advertencias: list[str] = []

        # Si ya están certificados, no repetir el proceso
        if periodo.documentos_certificados:
            return {
                'cdps_certificados': [],
                'rps_expedidos': [],
                'advertencias': [
                    'Los documentos ya estaban certificados/expedidos.'
                ],
            }

        # ── CDPs: buscar a través de los RPs (no solo el FK legacy) ──
        cdp_ids: set[int] = set(
            RPDetalleCDP.objects.filter(
                rp__periodo_nomina=periodo,
            ).values_list('cdp_id', flat=True)
        )
        if periodo.cdp_nomina_id:
            cdp_ids.add(periodo.cdp_nomina_id)

        cdps_elaborados = list(
            CertificadoDisponibilidadPresupuestal.objects.filter(
                id__in=cdp_ids,
                estado=EstadoCDP.ELABORADO,
            )
        )
        cdps_ya_certificados = list(
            CertificadoDisponibilidadPresupuestal.objects.filter(
                id__in=cdp_ids,
                estado=EstadoCDP.CERTIFICADO,
            )
        )

        if not cdps_elaborados and not cdps_ya_certificados:
            raise ValueError(
                'No hay CDPs asociados al periodo. Calcule la nómina primero.'
            )

        # ── RPs: obtener BORRADOR (por expedir) y EXPEDIDOS (ya listos) ──
        rps_borrador = list(
            RegistroPresupuestal.objects.filter(
                periodo_nomina=periodo,
                estado=EstadoRP.BORRADOR,
            )
        )
        rps_ya_expedidos = list(
            RegistroPresupuestal.objects.filter(
                periodo_nomina=periodo,
                estado=EstadoRP.EXPEDIDO,
            )
        )

        # Certificar CDPs pendientes (ELABORADO → CERTIFICADO)
        cdps_certificados: list[CertificadoDisponibilidadPresupuestal] = []
        for cdp in cdps_elaborados:
            try:
                cdp.certificar(usuario)
                cdps_certificados.append(cdp)
            except ValidationError as e:
                advertencias.append(f'CDP {cdp.numero_cdp}: {str(e)}')

        if cdps_ya_certificados:
            advertencias.append(
                f'{len(cdps_ya_certificados)} CDP(s) ya estaban certificados.'
            )

        # Expedir RPs pendientes (BORRADOR → EXPEDIDO)
        rps_expedidos: list[RegistroPresupuestal] = []
        for rp in rps_borrador:
            try:
                rp.expedir(usuario)
                rps_expedidos.append(rp)
            except ValidationError as e:
                advertencias.append(f'RP {rp.numero_rp}: {str(e)}')

        if rps_ya_expedidos:
            advertencias.append(
                f'{len(rps_ya_expedidos)} RP(s) ya estaban expedidos.'
            )

        # Marcar periodo como con documentos certificados
        periodo.documentos_certificados = True
        periodo.save(update_fields=['documentos_certificados', 'updated_at'])

        logger.info(
            'Período %s: certificados %d CDP(s), expedidos %d RP(s).',
            periodo.codigo, len(cdps_certificados), len(rps_expedidos),
        )

        return {
            'cdps_certificados': cdps_certificados,
            'rps_expedidos': rps_expedidos,
            'advertencias': advertencias,
        }

    # ══════════════════════════════════════════════
    #  PASO 3 — ANULACIÓN (al REABRIR)
    # ══════════════════════════════════════════════
    @transaction.atomic
    def anular_documentos(
        self,
        periodo: PeriodoNomina,
        usuario: Usuario,
        motivo: str = 'Reapertura del período de nómina',
    ) -> list[str]:
        """
        Anula todos los documentos presupuestales del período en orden inverso:
        PP → OP → RP → CDP.

        Retorna lista de mensajes de lo anulado.
        """
        mensajes: list[str] = []

        # 1. Anular PPs
        pps = PagoPresupuestal.objects.filter(
            op__rp__periodo_nomina=periodo,
        ).exclude(estado=EstadoPP.ANULADO)

        for pp in pps:
            if pp.estado == EstadoPP.PAGADO:
                # Anulación forzada para reapertura de nómina:
                # el servicio genera PP en estado PAGADO automáticamente,
                # por lo que la reapertura debe poder revertir ese estado.
                logger.info(
                    'Anulando PP %s en estado PAGADO para reapertura del período %s.',
                    pp.numero_pp, periodo.codigo,
                )
                pp.estado = EstadoPP.ANULADO
                if motivo:
                    pp.observaciones = (
                        f"{pp.observaciones or ''}\n[ANULADO] {motivo}"
                    ).strip()
                pp.save(update_fields=['estado', 'observaciones', 'updated_at'])
            else:
                pp.anular(motivo)
            mensajes.append(f'PP {pp.numero_pp} anulado.')

        # 2. Anular OPs
        ops = ObligacionPresupuestal.objects.filter(
            rp__periodo_nomina=periodo,
        ).exclude(estado=EstadoOP.ANULADA)

        for op in ops:
            if op.estado == EstadoOP.PAGADA:
                # Anulación forzada para reapertura de nómina:
                # la OP fue pagada automáticamente por el servicio, se revierte.
                logger.info(
                    'Anulando OP %s en estado PAGADA para reapertura del período %s.',
                    op.numero_op, periodo.codigo,
                )
                from django.utils import timezone as tz
                op.estado = EstadoOP.ANULADA
                op.fecha_anulacion = tz.now().date()
                op.motivo_anulacion = motivo
                op.anulado_por = usuario
                op.save(update_fields=[
                    'estado', 'fecha_anulacion', 'motivo_anulacion', 'anulado_por', 'updated_at'
                ])
            else:
                op.anular(usuario, motivo)
            mensajes.append(f'OP {op.numero_op} anulada.')

        # 3. Anular RPs
        rps = RegistroPresupuestal.objects.filter(
            periodo_nomina=periodo,
        ).exclude(estado=EstadoRP.ANULADO)

        for rp in rps:
            rp.anular(usuario, motivo)
            mensajes.append(f'RP {rp.numero_rp} anulado.')

        # 4. Anular CDPs vinculados
        cdp_ids: set[int] = set()
        for rp in RegistroPresupuestal.objects.filter(periodo_nomina=periodo):
            for detcdp in rp.cdps.all():
                cdp_ids.add(detcdp.cdp_id)
        if periodo.cdp_nomina_id:
            cdp_ids.add(periodo.cdp_nomina_id)

        for cdp in CertificadoDisponibilidadPresupuestal.objects.filter(
            id__in=cdp_ids
        ).exclude(estado__in=[EstadoCDP.ANULADO, EstadoCDP.EXPIRADO]):
            cdp.anular(usuario, motivo)
            mensajes.append(f'CDP {cdp.numero_cdp} anulado.')

        # 5. Limpiar referencias del período
        periodo.cdp_nomina = None
        periodo.rp_global = None
        periodo.op_nomina = None
        periodo.pp_nomina = None

        # Limpiar flag de documentos certificados al reabrir
        periodo.documentos_certificados = False

        periodo.save(update_fields=[
            'cdp_nomina_id', 'rp_global_id', 'op_nomina_id', 'pp_nomina_id',
            'documentos_certificados', 'updated_at',
        ])

        return mensajes

    # ══════════════════════════════════════════════
    #  DISTRIBUCIÓN DE NÓMINA POR CENTRO DE COSTOS
    # ══════════════════════════════════════════════
    def _distribuir_nomina_por_centro(
        self,
        periodo: PeriodoNomina,
        empresa,
    ) -> dict[int | None, dict[str, Decimal]]:
        """
        Distribuye los montos de nómina por centro de costos.

        Retorna: {centro_costos_id: {grupo_gasto: valor_total}}

        Para PUBLICA: un solo centro (None) con todos los valores.
        Para EICE:
          - Empleados DIRECTA → todo al centro_costo del empleado.
          - Empleados PRORRATEADA → distribuir según DistribucionCentroCostosModel.
        """
        nominas = NominaEmpleado.objects.filter(
            periodo=periodo,
            estado='calculado',
        ).select_related('empleado', 'empleado__centro_costo')

        es_eice = empresa.tipo == TipoEmpresa.EICE

        # Cargar distribución de prorrateo si es EICE
        prorrateos: dict[int, Decimal] = {}
        if es_eice:
            prorrateos = self._cargar_prorrateos(empresa, periodo.anio)

        resultado: dict[int | None, dict[str, Decimal]] = {}

        for nomina in nominas:
            empleado = nomina.empleado

            if not es_eice:
                # PUBLICA → todo a centro None
                self._acumular_nomina_en_centro(resultado, None, nomina)
            elif getattr(empleado, 'tipo_asignacion_cc', '') == 'DIRECTA':
                centro_id = getattr(empleado, 'centro_costo_id', None)
                if not centro_id:
                    logger.warning(
                        'Empleado %s es DIRECTA pero sin centro_costo. Se prorratean.',
                        getattr(empleado, 'codigo', empleado.pk),
                    )
                    self._prorratear_en_centros(resultado, nomina, prorrateos)
                else:
                    self._acumular_nomina_en_centro(resultado, centro_id, nomina)
            else:
                # EICE, empleado prorrateado → distribuir entre centros
                self._prorratear_en_centros(resultado, nomina, prorrateos)

        return resultado

    def _acumular_nomina_en_centro(
        self,
        resultado: dict,
        centro_id: int | None,
        nomina: NominaEmpleado,
    ) -> None:
        """Acumula los valores de una nómina individual en un centro."""
        if centro_id not in resultado:
            resultado[centro_id] = {}
        grupo_dict = resultado[centro_id]

        for campo, grupo in CAMPO_A_GRUPO.items():
            valor = getattr(nomina, campo, None)
            if valor and Decimal(str(valor)) > 0:
                grupo_dict[grupo] = grupo_dict.get(grupo, Decimal('0')) + Decimal(str(valor))

    def _prorratear_en_centros(
        self,
        resultado: dict,
        nomina: NominaEmpleado,
        prorrateos: dict[int, Decimal],
    ) -> None:
        """Distribuye la nómina de un empleado prorrateado entre centros."""
        if not prorrateos:
            self._acumular_nomina_en_centro(resultado, None, nomina)
            return

        for campo, grupo in CAMPO_A_GRUPO.items():
            valor = getattr(nomina, campo, None)
            if not valor or Decimal(str(valor)) <= 0:
                continue
            valor_dec = Decimal(str(valor))

            for centro_id, porcentaje in prorrateos.items():
                monto = (valor_dec * porcentaje / Decimal('100')).quantize(Decimal('1'))
                if monto <= 0:
                    continue
                if centro_id not in resultado:
                    resultado[centro_id] = {}
                resultado[centro_id][grupo] = resultado[centro_id].get(grupo, Decimal('0')) + monto

    # ══════════════════════════════════════════════
    #  CREACIÓN DE DOCUMENTOS PRESUPUESTALES
    # ══════════════════════════════════════════════
    def _crear_cdp(self, periodo, empresa, vigencia, usuario,
                   valor_total, detalles_rubro, centro_obj,
                   tipo_operacion=TipoOperacionCDP.TP1_NOMINA,
                   etiqueta_concepto='') -> CertificadoDisponibilidadPresupuestal:
        """
        Crea un CDP con sus detalles en estado ELABORADO (editable).

        Nota: El CDP no se certifica automáticamente. Se certifica al aprobar la nómina
        mediante certificar_documentos_nomina(). Esto permite editar los documentos
        antes de la aprobación definitiva sin afectar los saldos de rubros.
        """
        centro_label = str(centro_obj) if centro_obj else ''

        fecha_exp = periodo.fecha_expedicion_documentos or periodo.fecha_inicio

        cdp = CertificadoDisponibilidadPresupuestal(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            valor_total=valor_total,
            tipo_operacion=tipo_operacion,
            fecha_expedicion=fecha_exp,
            objeto_gasto=(
                f'{etiqueta_concepto or "Nómina"} '
                f'mes de {_MES_NOMBRE.get(periodo.mes, periodo.mes)} de {vigencia} '
                f'- {periodo.get_tipo_periodo_display()}'
                f'{" [" + centro_label + "]" if centro_label else ""}'
            ),
            dependencia_solicitante='Talento Humano',
            situacion_fondos=SituacionFondosCDP.APROPIACION,
            dias_vigencia_cdp=90,
            elaborado_por=usuario,
            created_by=usuario,
            observaciones=(
                f'Generado automáticamente al calcular nómina {periodo.codigo}'
                f'{" - " + etiqueta_concepto if etiqueta_concepto else ""}'
                f'{" - Centro: " + centro_label if centro_label else ""}'
            ),
        )
        cdp.numero_cdp = cdp.generar_numero_cdp()
        cdp.save()

        for det in detalles_rubro:
            CDPDetalle.objects.create(
                cdp=cdp,
                rubro_presupuestal=det['rubro'],
                valor=det['valor'],
                porcentaje=Decimal(str(
                    round(float(det['valor']) / float(valor_total) * 100, 2)
                )),
                fuente_financiacion=FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS,
                centro_costos=det.get('centro_costos', ''),
            )

        # CDP queda en ELABORADO (editable, sin impacto en saldos de rubros)
        # Se certifica al aprobar la nómina mediante certificar_documentos_nomina()
        return cdp

    def _crear_rp(self, periodo, empresa, vigencia, usuario,
                  cdp, valor_total, detalles_rubro, centro_obj,
                  tipo_contrato=TipoContratoRP.NOMINA,
                  etiqueta_concepto='') -> RegistroPresupuestal:
        """
        Crea un RP vinculado a un CDP en estado BORRADOR (editable).

        Nota: El RP no se expide automáticamente. Se expide al aprobar la nómina
        mediante certificar_documentos_nomina(). Esto permite editar los documentos
        antes de la aprobación definitiva sin comprometer los saldos de rubros.
        """
        centro_label = str(centro_obj) if centro_obj else ''

        fecha_exp = periodo.fecha_expedicion_documentos or periodo.fecha_inicio

        rp = RegistroPresupuestal(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            fecha_expedicion=fecha_exp,
            objeto_contrato=(
                f'Pago {(etiqueta_concepto or "nómina").lower()} '
                f'mes de {_MES_NOMBRE.get(periodo.mes, periodo.mes)} de {vigencia} '
                f'- {periodo.get_tipo_periodo_display()}'
                f'{" [" + centro_label + "]" if centro_label else ""}'
            ),
            tipo_contrato=tipo_contrato,
            tipo_compromiso='NO_CONTRACTUAL',
            valor_cdp_total=valor_total,
            valor_contrato=valor_total,
            valor_diferencia=Decimal('0.00'),
            es_nomina=True,
            periodo_nomina=periodo,
            centro_costos=centro_obj,
            tipo_pago='TP1',
            fuente_financiacion='FF1',
            created_by=usuario,
        )
        rp.numero_rp = rp.generar_numero_rp()
        rp.save()

        RPDetalleCDP.objects.create(
            rp=rp,
            cdp=cdp,
            valor_comprometido=valor_total,
            valor_disponible_cdp=cdp.disponible,
            created_by=usuario,
        )

        for det in detalles_rubro:
            RPDetalleRubro.objects.create(
                rp=rp,
                rubro_presupuestal=det['rubro'],
                valor=det['valor'],
                porcentaje=Decimal(str(
                    round(float(det['valor']) / float(valor_total) * 100, 2)
                )),
                created_by=usuario,
            )

        # RP queda en BORRADOR (editable, sin impacto en saldos de rubros)
        # Se expide al aprobar la nómina mediante certificar_documentos_nomina()
        return rp

    # ══════════════════════════════════════════════
    #  CARGA DE CONFIGURACIÓN
    # ══════════════════════════════════════════════
    def _cargar_configuraciones(
        self,
        empresa,
        vigencia: int,
    ) -> dict[tuple[str, int | None], ConfiguracionRubroNomina]:
        """
        Carga ConfiguracionRubroNomina para la empresa/vigencia.
        Retorna dict: (grupo_gasto, centro_costos_id) → ConfiguracionRubroNomina
        """
        configs = ConfiguracionRubroNomina.objects.filter(
            empresa=empresa,
            vigencia=vigencia,
            activo=True,
        ).select_related('rubro', 'centro_costos')

        return {
            (c.grupo, c.centro_costos_id): c
            for c in configs
        }

    def _cargar_prorrateos(
        self,
        empresa,
        vigencia_anio: int,
    ) -> dict[int, Decimal]:
        """
        Carga los porcentajes de distribución por centro de costos.
        Retorna dict: centro_costos_id → porcentaje
        """
        from apps.centros_costos.infrastructure.models import DistribucionCentroCostosModel
        from apps.comun.models import VigenciaFiscal

        try:
            vigencia = VigenciaFiscal.objects.get(
                empresa=empresa,
                anio=vigencia_anio,
            )
        except VigenciaFiscal.DoesNotExist:
            return {}

        distribuciones = DistribucionCentroCostosModel.objects.filter(
            empresa=empresa,
            vigencia=vigencia,
            activo=True,
        ).select_related('centro_costo')

        return {
            d.centro_costo_id: d.porcentaje
            for d in distribuciones
        }

    @staticmethod
    def _get_centro_obj(centro_id: int | None):
        """Obtiene el objeto CentroCostoModel por ID."""
        if centro_id is None:
            return None
        from apps.centros_costos.infrastructure.models import CentroCostoModel
        try:
            return CentroCostoModel.objects.get(pk=centro_id)
        except CentroCostoModel.DoesNotExist:
            return None

    # ══════════════════════════════════════════════
    #  GENERADORES DE NÚMEROS
    # ══════════════════════════════════════════════
    @staticmethod
    def _generar_numero_op(empresa, vigencia: int) -> str:
        ultimo = ObligacionPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia
        ).order_by('-id').first()
        numero = 1
        if ultimo:
            try:
                numero = int(ultimo.numero_op.split('-')[-1]) + 1
            except (ValueError, IndexError):
                pass
        return f"OP-{vigencia}-{numero:04d}"

    @staticmethod
    def _generar_numero_pp(empresa, vigencia: int) -> str:
        ultimo = PagoPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia
        ).order_by('-id').first()
        numero = 1
        if ultimo:
            try:
                numero = int(ultimo.numero_pp.split('-')[-1]) + 1
            except (ValueError, IndexError):
                pass
        return f"PP-{vigencia}-{numero:04d}"

    # ══════════════════════════════════════════════
    #  INTEGRACIÓN PRESUPUESTAL — LIQUIDACIÓN INDIVIDUAL
    # ══════════════════════════════════════════════

    # Mapeo campo LiquidacionPrestaciones → GrupoGasto
    _CAMPO_LIQUIDACION_A_GRUPO: dict[str, str] = {
        'bonificacion_servicios': GrupoGasto.BONO_SERVICIOS,
        'bonificacion_recreacion': GrupoGasto.BONO_RECREACION,
        'prima_vacaciones': GrupoGasto.PRIMA_VAC,
        'vacaciones': GrupoGasto.VACACIONES,
        'prima_servicios': GrupoGasto.PRIMA_SERVICIOS,
        'prima_navidad': GrupoGasto.PRIMA_NAVIDAD,
        'cesantias': GrupoGasto.CESANTIAS,
        'intereses_cesantias': GrupoGasto.INT_CESANTIAS,
    }

    @transaction.atomic
    def generar_presupuesto_liquidacion_individual(
        self,
        liquidacion,
        usuario: Usuario,
        fecha_expedicion: date | None = None,
    ) -> dict:
        """
        Genera CDP, RP y OP para una LiquidacionPrestaciones individual.
        Los PP se crean más tarde, en el momento del pago real (confirmar_pago),
        para garantizar la integridad de la numeración cronológica.

        A diferencia de ``generar_cdp_y_rp`` (que opera sobre un PeriodoNomina
        con múltiples empleados), este método trabaja con una sola liquidación.

        Flujo:
          1. Extrae los valores > 0 de la liquidación y los mapea a GrupoGasto.
          2. Busca la configuración de rubros para esos grupos.
          3. Crea un CDP (ELABORADO) + RP (BORRADOR) con los detalles.
          4. Certifica CDP y expide RP.
          5. Crea OP (causada) — queda como cuenta por pagar hasta confirmación.

        Args:
            liquidacion: Instancia de LiquidacionPrestaciones.
            usuario: Usuario que ejecuta.
            fecha_expedicion: Fecha para los documentos. Default: hoy.

        Returns:
            Dict con cdp, rp, op y advertencias.
        """

        empresa = liquidacion.empresa
        vigencia = liquidacion.fecha_liquidacion.year
        fecha_exp = fecha_expedicion or date.today()

        # Determinar centro de costos del empleado
        empleado = liquidacion.empleado
        centro_obj = getattr(empleado, 'centro_costo', None)
        centro_id = centro_obj.pk if centro_obj else None
        centro_label = str(centro_obj) if centro_obj else 'General'

        # Cargar configuración de rubros
        configuraciones = self._cargar_configuraciones(empresa, vigencia)
        if not configuraciones:
            raise ValueError(
                'No hay configuración de rubros nómina para esta vigencia. '
                'Configure los rubros en Nómina → Configuración → Rubros.'
            )

        # Extraer valores > 0 y mapear a rubros
        detalles_rubro: list[dict] = []
        advertencias: list[str] = []

        for campo, grupo in self._CAMPO_LIQUIDACION_A_GRUPO.items():
            valor = getattr(liquidacion, campo, Decimal('0')) or Decimal('0')
            if valor <= 0:
                continue
            config = configuraciones.get((grupo, centro_id))
            if not config:
                advertencias.append(
                    f'Sin configuración de rubro para {grupo} '
                    f'en centro {centro_label}. ${valor:,.0f} omitido.'
                )
                continue
            detalles_rubro.append({
                'rubro': config.rubro,
                'valor': valor,
                'centro_costos': centro_label,
                'campo': campo,
                'grupo_label': GrupoGasto(grupo).label,
            })

        if not detalles_rubro:
            raise ValueError(
                'No se generó ningún detalle de rubro. '
                'Verifique la configuración de rubros y los valores de la liquidación.'
            )

        valor_total = sum(d['valor'] for d in detalles_rubro)
        tipo_ajuste = getattr(liquidacion, 'tipo_ajuste', 'inicial')
        etiqueta = (
            f'Prestaciones individuales — {liquidacion.get_tipo_display()}'
            f'{" (retroactivo)" if tipo_ajuste == "retroactivo" else ""}'
        )

        # ── CDP ──
        cdp = CertificadoDisponibilidadPresupuestal(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            valor_total=valor_total,
            tipo_operacion=TipoOperacionCDP.TP1_NOMINA,
            fecha_expedicion=fecha_exp,
            objeto_gasto=(
                f'{etiqueta} - {empleado}'
                f'{" [" + centro_label + "]" if centro_label != "General" else ""}'
            ),
            dependencia_solicitante='Talento Humano',
            situacion_fondos=SituacionFondosCDP.APROPIACION,
            dias_vigencia_cdp=90,
            elaborado_por=usuario,
            created_by=usuario,
            observaciones=(
                f'Generado automáticamente para liquidación individual #{liquidacion.pk}'
                f' - {etiqueta}'
            ),
        )
        cdp.numero_cdp = cdp.generar_numero_cdp()
        cdp.save()

        for det in detalles_rubro:
            CDPDetalle.objects.create(
                cdp=cdp,
                rubro_presupuestal=det['rubro'],
                valor=det['valor'],
                porcentaje=Decimal(str(
                    round(float(det['valor']) / float(valor_total) * 100, 2)
                )),
                fuente_financiacion=FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS,
                centro_costos=det.get('centro_costos', ''),
            )

        # ── RP ──
        # Asignar beneficiario desde el empleado para que aparezca en los documentos
        beneficiario_empleado = getattr(empleado, 'beneficiario', None)

        rp = RegistroPresupuestal(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            fecha_expedicion=fecha_exp,
            objeto_contrato=(
                f'Pago {etiqueta.lower()} - {empleado}'
                f'{" [" + centro_label + "]" if centro_label != "General" else ""}'
            ),
            tipo_contrato=TipoContratoRP.NOMINA,
            tipo_compromiso='NO_CONTRACTUAL',
            valor_cdp_total=valor_total,
            valor_contrato=valor_total,
            valor_diferencia=Decimal('0.00'),
            es_nomina=True,
            centro_costos=centro_obj,
            tipo_pago='TP1',
            fuente_financiacion='FF1',
            beneficiario=beneficiario_empleado,
            created_by=usuario,
        )
        rp.numero_rp = rp.generar_numero_rp()
        rp.save()

        RPDetalleCDP.objects.create(
            rp=rp,
            cdp=cdp,
            valor_comprometido=valor_total,
            valor_disponible_cdp=cdp.disponible,
            created_by=usuario,
        )

        for det in detalles_rubro:
            RPDetalleRubro.objects.create(
                rp=rp,
                rubro_presupuestal=det['rubro'],
                valor=det['valor'],
                porcentaje=Decimal(str(
                    round(float(det['valor']) / float(valor_total) * 100, 2)
                )),
                created_by=usuario,
            )

        # ── Certificar CDP + Expedir RP ──
        try:
            cdp.certificar(usuario)
        except ValidationError as e:
            advertencias.append(f'CDP {cdp.numero_cdp} no pudo certificarse: {e}')

        try:
            rp.expedir(usuario)
        except ValidationError as e:
            advertencias.append(f'RP {rp.numero_rp} no pudo expedirse: {e}')

        # ── OP ──
        numero_op = self._generar_numero_op(empresa, vigencia)
        op = ObligacionPresupuestal.objects.create(
            rp=rp,
            empresa=empresa,
            vigencia_fiscal=vigencia,
            numero_op=numero_op,
            documento_tipo='NOMINA',
            documento_numero=f'LIQ-{liquidacion.pk}',
            documento_fecha=fecha_exp,
            objeto_obligacion=(
                f'Obligación {etiqueta.lower()} - {empleado}'
                f'{" [" + centro_label + "]" if centro_label != "General" else ""}'
            ),
            valor_total=valor_total,
            estado=EstadoOP.ELABORADA,
            fecha_expedicion=fecha_exp,
            created_by=usuario,
        )
        op.crear_detalles_rubro(usuario=usuario, num_cuotas=1)

        try:
            op.causar(usuario)
        except (ValidationError, Exception) as exc:
            advertencias.append(f'OP {op.numero_op} creada pero no causada: {exc}')

        logger.info(
            'Liquidación individual #%d: CDP %s, RP %s, OP %s generados. '
            'PPs pendientes de confirmación de tesorería.',
            liquidacion.pk, cdp.numero_cdp, rp.numero_rp, op.numero_op,
        )

        return {
            'cdp': cdp,
            'rp': rp,
            'op': op,
            'advertencias': advertencias,
        }


# Alias público para uso en views y otros módulos
IntegracionPresupuestalService = IntegracionPresupuestalNominaService
