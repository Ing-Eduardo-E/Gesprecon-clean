"""
Use Case: Cierre de Vigencia Fiscal
Sistema de Gestión Presupuestal - GESPRECON

Proceso de cierre de vigencia fiscal según Decreto 111 de 1996:
- Art. 71: CDPs y disponibilidad presupuestal
- Art. 78: Límites de reservas (2% funcionamiento, 15% inversión)
- Art. 89: Constitución de reservas presupuestales y cuentas por pagar

El cierre es un proceso batch que:
1. Valida precondiciones (vigencia abierta, nueva vigencia existe)
2. Anula CDPs certificados sin RP asociado (libera saldos)
3. Constituye Reservas Presupuestales desde RPs con saldo pendiente
4. Constituye Cuentas por Pagar desde OPs causadas sin pago total
5. Valida límites Art. 78
6. Fenece reservas vencidas de vigencias anteriores
7. Marca la vigencia como CERRADA
"""
import logging
from datetime import date
from decimal import Decimal
from apps.comun.utils.money import m2
from typing import Any, Dict, List, Optional

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from apps.autenticacion.models import Usuario
from apps.comun.models.empresa import Empresa
from apps.comun.models.vigencia_fiscal import EstadoVigencia, VigenciaFiscal
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP
from apps.presupuestal.infrastructure.models.cdp.cdp_model import (
    CertificadoDisponibilidadPresupuestal,
)
from apps.presupuestal.infrastructure.models.op.op_model import (
    EstadoOP,
    ObligacionPresupuestal,
)
from apps.presupuestal.infrastructure.models.pagos.pago_model import (
    EstadoPP,
    PagoPresupuestal,
)
from apps.presupuestal.infrastructure.models.reservas.reserva_model import (
    EstadoReserva,
    ReservaPresupuestal,
    TipoReserva,
)
from apps.presupuestal.infrastructure.models.rp.rp_model import (
    EstadoRP,
    RegistroPresupuestal,
)

logger = logging.getLogger('apps.presupuestal.cierre_vigencia')


class CierreVigenciaUseCase:
    """
    Orquesta el proceso completo de cierre de vigencia fiscal.

    Uso:
        use_case = CierreVigenciaUseCase(
            empresa=empresa,
            vigencia_cierre=vigencia_2025,
            vigencia_nueva=vigencia_2026,
            usuario=usuario,
        )
        resultado = use_case.ejecutar()
    """

    def __init__(
        self,
        empresa: Empresa,
        vigencia_cierre: VigenciaFiscal,
        vigencia_nueva: VigenciaFiscal,
        usuario: Usuario,
        acto_administrativo=None,
    ):
        self.empresa = empresa
        self.vigencia_cierre = vigencia_cierre
        self.vigencia_nueva = vigencia_nueva
        self.usuario = usuario
        self.acto_administrativo = acto_administrativo

    # ------------------------------------------------------------------
    # Punto de entrada principal
    # ------------------------------------------------------------------

    @transaction.atomic
    def ejecutar(self) -> Dict[str, Any]:
        """
        Ejecuta el cierre completo de vigencia dentro de una transacción
        atómica. Si cualquier paso falla, toda la operación se revierte.

        Returns:
            Dict con resumen detallado de cada paso.
        """
        resultado: Dict[str, Any] = {
            'vigencia_cerrada': self.vigencia_cierre.anio,
            'vigencia_nueva': self.vigencia_nueva.anio,
            'fecha_ejecucion': timezone.now().isoformat(),
            'pasos': {},
            'exitoso': False,
        }

        # Paso 1 — Validar precondiciones
        self._validar_precondiciones()
        resultado['pasos']['1_precondiciones'] = {'ok': True}

        # Paso 2 — Resumen pre-cierre
        resumen = self.generar_resumen_preview()
        resultado['pasos']['2_resumen_pre_cierre'] = resumen

        # Paso 3 — Liberar CDPs certificados sin RP
        cdps_liberados = self._liberar_cdps_sin_rp()
        resultado['pasos']['3_cdps_liberados'] = cdps_liberados

        # Paso 4 — Constituir reservas y cuentas por pagar
        constitucion = ReservaPresupuestal.constituir_reservas_vigencia(
            empresa=self.empresa,
            vigencia_cierre=self.vigencia_cierre,
            vigencia_nueva=self.vigencia_nueva,
            usuario=self.usuario,
            acto_administrativo=self.acto_administrativo,
        )
        resultado['pasos']['4_constitucion_reservas'] = {
            'reservas_creadas': constitucion['reservas_creadas'],
            'valor_reservas': m2(constitucion['valor_reservas']),
            'cuentas_pagar_creadas': constitucion['cuentas_pagar_creadas'],
            'valor_cuentas_pagar': m2(constitucion['valor_cuentas_pagar']),
            'errores': constitucion['errores'],
        }

        # Paso 5 — Validar límites Art. 78
        limites = self._validar_limites_art78()
        resultado['pasos']['5_limites_art78'] = limites

        # Paso 6 — Fenecer reservas vencidas de vigencias anteriores
        fenecimiento = self._fenecer_reservas_vencidas()
        resultado['pasos']['6_fenecimiento'] = fenecimiento

        # Paso 7 — Marcar vigencia como cerrada
        self._cerrar_vigencia()
        resultado['pasos']['7_cierre_vigencia'] = {
            'vigencia': self.vigencia_cierre.anio,
            'estado': EstadoVigencia.CERRADA,
            'fecha_cierre': date(self.vigencia_cierre.anio, 12, 31).isoformat(),
        }

        resultado['exitoso'] = True
        logger.info(
            f"Cierre de vigencia {self.vigencia_cierre.anio} completado para "
            f"empresa {self.empresa.id}. "
            f"Reservas: {constitucion['reservas_creadas']}, "
            f"CxP: {constitucion['cuentas_pagar_creadas']}, "
            f"CDPs liberados: {cdps_liberados['cantidad']}"
        )
        return resultado

    # ------------------------------------------------------------------
    # Paso 1: Validación de precondiciones
    # ------------------------------------------------------------------

    def _validar_precondiciones(self) -> None:
        """
        Valida que el cierre puede ejecutarse:
        - La vigencia a cerrar debe estar ABIERTA
        - La vigencia nueva debe existir y estar ABIERTA o FUTURA
        - Ambas vigencias deben pertenecer a la misma empresa
        - La vigencia nueva debe ser consecutiva a la que se cierra
        """
        if self.vigencia_cierre.estado == EstadoVigencia.CERRADA:
            raise CierreVigenciaError(
                f'La vigencia {self.vigencia_cierre.anio} ya está cerrada.'
            )

        if self.vigencia_cierre.estado != EstadoVigencia.ABIERTA:
            raise CierreVigenciaError(
                f'La vigencia {self.vigencia_cierre.anio} no está en estado ABIERTA '
                f'(estado actual: {self.vigencia_cierre.estado}).'
            )

        if self.vigencia_nueva.empresa_id != self.empresa.id:
            raise CierreVigenciaError(
                'La vigencia nueva no pertenece a la misma empresa.'
            )

        if self.vigencia_cierre.empresa_id != self.empresa.id:
            raise CierreVigenciaError(
                'La vigencia a cerrar no pertenece a la empresa indicada.'
            )

        if self.vigencia_nueva.anio != self.vigencia_cierre.anio + 1:
            raise CierreVigenciaError(
                f'La vigencia nueva ({self.vigencia_nueva.anio}) debe ser '
                f'consecutiva a la vigencia de cierre ({self.vigencia_cierre.anio}).'
            )

        if self.vigencia_nueva.estado not in (
            EstadoVigencia.ABIERTA,
            EstadoVigencia.FUTURA,
        ):
            raise CierreVigenciaError(
                f'La vigencia nueva ({self.vigencia_nueva.anio}) debe estar '
                f'ABIERTA o FUTURA (estado actual: {self.vigencia_nueva.estado}).'
            )

        # Verificar que no haya PPs en estado ELABORADO (pendientes de pago)
        pps_pendientes = PagoPresupuestal.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=self.vigencia_cierre.anio,
            estado=EstadoPP.ELABORADO,
        ).count()
        if pps_pendientes > 0:
            raise CierreVigenciaError(
                f'Existen {pps_pendientes} pagos en estado ELABORADO. '
                f'Debe procesarlos o anularlos antes de cerrar la vigencia.'
            )

    # ------------------------------------------------------------------
    # Paso 2: Resumen pre-cierre (también usado por la vista Preview)
    # ------------------------------------------------------------------

    def generar_resumen_preview(self) -> Dict[str, Any]:
        """
        Genera un resumen de la situación presupuestal antes del cierre.
        Se puede invocar sin ejecutar el cierre (para la vista de preview).
        """
        anio = self.vigencia_cierre.anio

        # CDPs certificados sin RP (se anularán)
        cdps_sin_rp = self._obtener_cdps_sin_rp()

        # CDPs elaborados (no certificados — pendientes de gestión)
        cdps_elaborados = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=anio,
            estado=EstadoCDP.ELABORADO,
        ).aggregate(
            cantidad=Count('id'),
            valor=Sum('valor_total'),
        )

        # RPs con saldo disponible (se convertirán en Reservas)
        rps_con_saldo = RegistroPresupuestal.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=anio,
            estado__in=[EstadoRP.EXPEDIDO, EstadoRP.PARCIALMENTE_EJECUTADO],
        )
        rps_para_reserva = []
        valor_total_reservas = Decimal('0.00')
        for rp in rps_con_saldo:
            saldo = rp.saldo_disponible
            if saldo > 0:
                rps_para_reserva.append({
                    'numero_rp': rp.numero_rp,
                    'saldo_disponible': m2(saldo),
                })
                valor_total_reservas += saldo

        # OPs causadas con saldo pendiente de pago (se convertirán en CxP)
        ops_causadas = ObligacionPresupuestal.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=anio,
            estado=EstadoOP.CAUSADA,
        )
        ops_para_cxp = []
        valor_total_cxp = Decimal('0.00')
        for op in ops_causadas:
            saldo = op.saldo_pendiente
            if saldo > 0:
                ops_para_cxp.append({
                    'numero_op': op.numero_op,
                    'saldo_pendiente': m2(saldo),
                })
                valor_total_cxp += saldo

        # PPs elaborados (advertencia)
        pps_elaborados = PagoPresupuestal.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=anio,
            estado=EstadoPP.ELABORADO,
        ).aggregate(
            cantidad=Count('id'),
            valor=Sum('valor_pago'),
        )

        # Reservas vencidas de vigencias anteriores
        # valor_pendiente es @property, así que calculamos manualmente
        reservas_vencidas_qs = ReservaPresupuestal.objects.filter(
            empresa=self.empresa,
            estado__in=[EstadoReserva.CONSTITUIDA, EstadoReserva.EN_EJECUCION],
            fecha_limite_ejecucion__lt=timezone.now().date(),
        )
        valor_reservas_vencidas = Decimal('0.00')
        cantidad_reservas_vencidas = 0
        for r in reservas_vencidas_qs:
            if r.valor_pendiente > 0:
                valor_reservas_vencidas += r.valor_pendiente
                cantidad_reservas_vencidas += 1

        # Límites Art. 78 (proyección)
        limites = ReservaPresupuestal.validar_limites_reservas(
            self.empresa, self.vigencia_cierre
        )

        return {
            'cdps_a_liberar': {
                'cantidad': len(cdps_sin_rp),
                'valor': m2(
                    sum(cdp.valor_total for cdp in cdps_sin_rp)
                ),
            },
            'cdps_elaborados': {
                'cantidad': cdps_elaborados['cantidad'] or 0,
                'valor': m2(cdps_elaborados['valor'] or 0),
            },
            'rps_para_reserva': {
                'cantidad': len(rps_para_reserva),
                'valor': m2(valor_total_reservas),
                'detalle': rps_para_reserva[:50],  # Limitar detalle
            },
            'ops_para_cxp': {
                'cantidad': len(ops_para_cxp),
                'valor': m2(valor_total_cxp),
                'detalle': ops_para_cxp[:50],
            },
            'pps_elaborados': {
                'cantidad': pps_elaborados['cantidad'] or 0,
                'valor': m2(pps_elaborados['valor'] or 0),
            },
            'reservas_vencidas_a_fenecer': {
                'cantidad': cantidad_reservas_vencidas,
                'valor': m2(valor_reservas_vencidas),
            },
            'limites_art78': limites,
        }

    # ------------------------------------------------------------------
    # Paso 3: Liberar CDPs certificados sin RP
    # ------------------------------------------------------------------

    def _obtener_cdps_sin_rp(self) -> List[CertificadoDisponibilidadPresupuestal]:
        """
        Obtiene CDPs en estado CERTIFICADO de la vigencia que NO tienen
        ningún RP activo asociado (candidatos a anulación por cierre).
        """
        from apps.presupuestal.infrastructure.models.rp import RPDetalleCDP

        # IDs de CDPs que SÍ tienen al menos un RP no anulado
        cdp_ids_con_rp = RPDetalleCDP.objects.filter(
            cdp__empresa=self.empresa,
            cdp__vigencia_fiscal=self.vigencia_cierre.anio,
            cdp__estado=EstadoCDP.CERTIFICADO,
        ).exclude(
            rp__estado=EstadoRP.ANULADO,
        ).values_list('cdp_id', flat=True).distinct()

        return list(
            CertificadoDisponibilidadPresupuestal.objects.filter(
                empresa=self.empresa,
                vigencia_fiscal=self.vigencia_cierre.anio,
                estado=EstadoCDP.CERTIFICADO,
            ).exclude(id__in=cdp_ids_con_rp)
        )

    def _liberar_cdps_sin_rp(self) -> Dict[str, Any]:
        """
        Anula CDPs certificados que no tienen RP asociado, liberando
        el saldo comprometido de vuelta al disponible del rubro.
        """
        cdps = self._obtener_cdps_sin_rp()
        resultado = {
            'cantidad': 0,
            'valor_liberado': Decimal('0.00'),
            'cdps_anulados': [],
            'errores': [],
        }

        for cdp in cdps:
            try:
                valor = cdp.valor_total
                cdp.anular(
                    usuario=self.usuario,
                    motivo=(
                        f'Anulación automática por cierre de vigencia '
                        f'{self.vigencia_cierre.anio}. CDP sin RP asociado.'
                    ),
                )
                resultado['cantidad'] += 1
                resultado['valor_liberado'] += valor
                resultado['cdps_anulados'].append(cdp.numero_cdp)
            except Exception as e:
                resultado['errores'].append(
                    f'Error al anular CDP {cdp.numero_cdp}: {str(e)}'
                )

        resultado['valor_liberado'] = float(resultado['valor_liberado'])
        return resultado

    # ------------------------------------------------------------------
    # Paso 5: Validar límites Art. 78
    # ------------------------------------------------------------------

    def _validar_limites_art78(self) -> Dict[str, Any]:
        """
        Valida y retorna el estado de los límites del Art. 78 D.111/96
        después de constituir las reservas.

        No lanza excepción — retorna la información para que el usuario
        la revise. El cierre puede proceder con advertencia, ya que la
        constitución ya se realizó y la responsabilidad es del ordenador
        del gasto.
        """
        limites = ReservaPresupuestal.validar_limites_reservas(
            self.empresa, self.vigencia_cierre
        )

        cumple = limites.get('cumple_limites', True)
        if not cumple:
            logger.warning(
                f"Cierre vigencia {self.vigencia_cierre.anio} empresa "
                f"{self.empresa.id}: las reservas EXCEDEN los límites "
                f"del Art. 78 D.111/96."
            )

        return {
            'cumple_limites': cumple,
            'funcionamiento': limites.get('funcionamiento', {}),
            'inversion': limites.get('inversion', {}),
            'servicio_deuda': limites.get('servicio_deuda', 0),
        }

    # ------------------------------------------------------------------
    # Paso 6: Fenecer reservas vencidas
    # ------------------------------------------------------------------

    def _fenecer_reservas_vencidas(self) -> Dict[str, Any]:
        """
        Fenece reservas de vigencias anteriores cuyo plazo de ejecución
        ya venció. Libera los saldos pendientes al disponible del rubro.
        """
        resultado = ReservaPresupuestal.fenecer_reservas_vencidas(
            empresa=self.empresa,
            usuario=self.usuario,
        )
        return {
            'fenecidas': resultado['fenecidas'],
            'valor_liberado': m2(resultado['valor_liberado']),
            'errores': resultado['errores'],
        }

    # ------------------------------------------------------------------
    # Paso 7: Cerrar la vigencia
    # ------------------------------------------------------------------

    def _cerrar_vigencia(self) -> None:
        """
        Marca la vigencia fiscal como CERRADA y registra la fecha de cierre.
        Si la vigencia nueva está en estado FUTURA, la activa a ABIERTA.
        """
        self.vigencia_cierre.estado = EstadoVigencia.CERRADA
        self.vigencia_cierre.fecha_cierre = date(
            self.vigencia_cierre.anio, 12, 31
        )
        notas = (
            f'Cierre ejecutado el {timezone.now().strftime("%Y-%m-%d %H:%M")} '
            f'por {self.usuario.email}.'
        )
        if self.vigencia_cierre.notas_cierre:
            self.vigencia_cierre.notas_cierre += f'\n{notas}'
        else:
            self.vigencia_cierre.notas_cierre = notas
        self.vigencia_cierre.save()

        # Activar la vigencia nueva si estaba en estado FUTURA
        if self.vigencia_nueva.estado == EstadoVigencia.FUTURA:
            self.vigencia_nueva.estado = EstadoVigencia.ABIERTA
            self.vigencia_nueva.fecha_apertura = date(
                self.vigencia_nueva.anio, 1, 1
            )
            self.vigencia_nueva.save()


class CierreVigenciaError(Exception):
    """Excepción específica para errores del proceso de cierre."""
    pass
