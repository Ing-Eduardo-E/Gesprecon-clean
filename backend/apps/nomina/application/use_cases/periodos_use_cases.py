"""
CASOS DE USO: Gestión de Períodos de Nómina
Réplica de: temp_nomina_repo/server/routers.ts -> nomina router

CRUD de períodos, aprobación, cierre y pagos.
"""
from dataclasses import dataclass
from datetime import date

from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

_MES_NOMBRE = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre',
}
import logging

logger = logging.getLogger(__name__)


@dataclass
class PeriodoDTO:
    """DTO para crear/actualizar período"""
    empresa_id: int
    anio: int
    mes: int
    tipo_periodo: str
    fecha_inicio: date
    fecha_fin: date
    fecha_pago: date | None = None
    dias_laborados: int = 30


class CrearPeriodoUseCase:
    """
    Crear un nuevo período de nómina.
    Replica: createPeriodo del repositorio original.
    """
    
    def __init__(self, dto: PeriodoDTO, usuario_id: int | None = None):
        self.dto = dto
        self.usuario_id = usuario_id
    
    def _generar_codigo(self) -> str:
        """Genera el código único del período"""
        tipo_map = {
            'mensual': 'M',
            'primera_quincena': 'Q1',
            'segunda_quincena': 'Q2',
            'prima_servicios': 'PS',
            'prima_navidad': 'PN',
            'cesantias': 'CES',
            'intereses_cesantias': 'INT',
            'liquidacion': 'LIQ',
            'vacaciones': 'VAC',
        }
        sufijo = tipo_map.get(self.dto.tipo_periodo, 'X')
        return f"{self.dto.anio}-{self.dto.mes:02d}-{sufijo}"
    
    def _validar_periodo_duplicado(self):
        """Valida que no exista un período igual"""
        codigo = self._generar_codigo()
        if PeriodoNomina.objects.filter(empresa_id=self.dto.empresa_id, codigo=codigo).exists():
            raise ValidationError(
                f"Ya existe un período con código '{codigo}' para esta empresa."
            )
    
    @transaction.atomic
    def ejecutar(self) -> PeriodoNomina:
        """Crea el período de nómina"""
        self._validar_periodo_duplicado()
        
        periodo = PeriodoNomina.objects.create(
            empresa_id=self.dto.empresa_id,
            anio=self.dto.anio,
            mes=self.dto.mes,
            tipo_periodo=self.dto.tipo_periodo,
            codigo=self._generar_codigo(),
            fecha_inicio=self.dto.fecha_inicio,
            fecha_fin=self.dto.fecha_fin,
            fecha_pago=self.dto.fecha_pago,
            dias_laborados=self.dto.dias_laborados,
            estado=PeriodoNomina.EstadoPeriodo.BORRADOR,
        )
        
        return periodo


class ObtenerPeriodosUseCase:
    """
    Obtener períodos de nómina con filtros.
    Replica: getPeriodos, getPeriodosConTotales del repositorio original.
    """
    
    def __init__(self, empresa_id: int, filtros: dict | None = None):
        self.empresa_id = empresa_id
        self.filtros = filtros or {}
    
    def ejecutar(self) -> list[PeriodoNomina]:
        """Lista períodos con filtros opcionales"""
        queryset = PeriodoNomina.objects.filter(empresa_id=self.empresa_id)
        
        # Filtros opcionales
        if 'anio' in self.filtros:
            queryset = queryset.filter(anio=self.filtros['anio'])
        if 'mes' in self.filtros:
            queryset = queryset.filter(mes=self.filtros['mes'])
        if 'estado' in self.filtros:
            queryset = queryset.filter(estado=self.filtros['estado'])
        if 'tipo_periodo' in self.filtros:
            queryset = queryset.filter(tipo_periodo=self.filtros['tipo_periodo'])
        
        # Límite opcional
        limit = self.filtros.get('limit', 100)
        
        return list(queryset.order_by('-anio', '-mes', '-id')[:limit])
    
    def con_totales(self, limit: int = 6) -> list[dict]:
        """Obtiene períodos con totales para dashboard"""
        periodos = PeriodoNomina.objects.filter(
            empresa_id=self.empresa_id,
            estado__in=[
                PeriodoNomina.EstadoPeriodo.CALCULADO,
                PeriodoNomina.EstadoPeriodo.APROBADO,
                PeriodoNomina.EstadoPeriodo.PAGADO,
                PeriodoNomina.EstadoPeriodo.CERRADO,
            ]
        ).order_by('-anio', '-mes')[:limit]
        
        return [
            {
                'id': p.id,
                'codigo': p.codigo,
                'anio': p.anio,
                'mes': p.mes,
                'tipo_periodo': p.tipo_periodo,
                'estado': p.estado,
                'total_empleados': p.total_empleados,
                'total_devengados': m2(p.total_devengados),
                'total_deducciones': m2(p.total_deducciones),
                'total_neto_pagar': m2(p.total_neto_pagar),
            }
            for p in periodos
        ]


class ObtenerPeriodoUseCase:
    """Obtener un período específico por ID"""
    
    def __init__(self, periodo_id: int):
        self.periodo_id = periodo_id
    
    def ejecutar(self) -> PeriodoNomina | None:
        try:
            return PeriodoNomina.objects.select_related('empresa').get(pk=self.periodo_id)
        except PeriodoNomina.DoesNotExist:
            return None


class AprobarPeriodoUseCase:
    """
    Aprobar un período de nómina calculado.

    Solo cambia el estado del período a 'aprobado' y valida precondiciones.
    La generación de documentos presupuestales (OP, PP) se delega al
    IntegracionPresupuestalNominaService en la vista.
    """

    def __init__(
        self,
        periodo_id: int,
        usuario_id: int | None = None,
        rp_global_id: int | None = None,
    ):
        self.periodo_id = periodo_id
        self.usuario_id = usuario_id
        self.rp_global_id = rp_global_id

    @transaction.atomic
    def ejecutar(self) -> PeriodoNomina:
        """Aprueba el período (cambia estado, sin crear documentos presupuestales)."""
        try:
            periodo = PeriodoNomina.objects.select_related(
                'empresa', 'rp_global', 'op_nomina',
            ).get(pk=self.periodo_id)
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")

        if periodo.estado != PeriodoNomina.EstadoPeriodo.CALCULADO:
            raise ValidationError(
                f"Solo se pueden aprobar períodos en estado 'Calculado'. "
                f"Estado actual: '{periodo.get_estado_display()}'."
            )

        # Verificar que hay nóminas calculadas
        nominas = NominaEmpleado.objects.filter(periodo=periodo)
        if not nominas.exists():
            raise ValidationError(
                "No hay nóminas calculadas para este período. "
                "Ejecute el cálculo primero."
            )

        # Cambiar estado
        periodo.estado = PeriodoNomina.EstadoPeriodo.APROBADO
        periodo.fecha_aprobacion = timezone.now()
        periodo.save(update_fields=['estado', 'fecha_aprobacion', 'updated_at'])

        logger.info("Período %s aprobado.", periodo.codigo)
        return periodo


class RecalcularPeriodoUseCase:
    """
    Recalcular un período de nómina.
    Replica: recalcularNomina del repositorio original.
    """
    
    def __init__(self, periodo_id: int, usuario_id: int | None = None):
        self.periodo_id = periodo_id
        self.usuario_id = usuario_id
    
    def ejecutar(self):
        """Verifica y ejecuta el recálculo"""
        try:
            periodo = PeriodoNomina.objects.get(pk=self.periodo_id)
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")
        
        if periodo.estado in [
            PeriodoNomina.EstadoPeriodo.APROBADO,
            PeriodoNomina.EstadoPeriodo.PAGADO,
            PeriodoNomina.EstadoPeriodo.CERRADO,
        ]:
            raise ValidationError(
                f"No se puede recalcular un período en estado '{periodo.get_estado_display()}'."
            )

        # Cambiar estado a borrador para permitir recálculo
        periodo.estado = PeriodoNomina.EstadoPeriodo.BORRADOR
        periodo.save()
        
        # Importar y ejecutar el cálculo
        from .calcular_nomina_use_case import CalcularNominaUseCase
        
        use_case = CalcularNominaUseCase(self.periodo_id, self.usuario_id)
        return use_case.ejecutar()


class CerrarPeriodoUseCase:
    """
    Cerrar formalmente un período de nómina.
    
    Al cerrar:
    1. OP → CAUSADA (si existe y está ELABORADA)
    2. Crea PP en estado ELABORADO
    """
    
    def __init__(self, periodo_id: int, usuario_id: int | None = None, observaciones: str = ''):
        self.periodo_id = periodo_id
        self.usuario_id = usuario_id
        self.observaciones = observaciones

    def _get_usuario(self):
        if self.usuario_id:
            from apps.autenticacion.models import Usuario
            try:
                return Usuario.objects.get(pk=self.usuario_id)
            except Exception:
                pass
        return None

    def _generar_numero_pp(self, empresa, vigencia: int) -> str:
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal
        ultimo = PagoPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia,
        ).order_by('-id').first()
        if ultimo:
            try:
                numero = int(ultimo.numero_pp.split('-')[-1]) + 1
            except (ValueError, IndexError):
                numero = 1
        else:
            numero = 1
        return f"PP-{vigencia}-{numero:04d}"
    
    @transaction.atomic
    def ejecutar(self) -> PeriodoNomina:
        """Cierra el período"""
        try:
            periodo = PeriodoNomina.objects.select_related(
                'empresa', 'op_nomina', 'rp_global'
            ).get(pk=self.periodo_id)
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")
        
        if periodo.estado not in (PeriodoNomina.EstadoPeriodo.APROBADO, PeriodoNomina.EstadoPeriodo.PAGADO):
            raise ValidationError(
                f"Solo se pueden cerrar períodos en estado 'Aprobado' o 'Pagado'. "
                f"Estado actual: '{periodo.get_estado_display()}'."
            )

        periodo.estado = PeriodoNomina.EstadoPeriodo.CERRADO
        periodo.fecha_cierre = timezone.now()
        periodo.notas_cierre = self.observaciones
        periodo.save(update_fields=['estado', 'fecha_cierre', 'notas_cierre', 'updated_at'])
        
        # ====================================================
        # INTEGRACIÓN PRESUPUESTAL
        # ====================================================
        usuario = self._get_usuario()
        
        try:
            # 1. Causar OP si existe y está ELABORADA
            if periodo.op_nomina_id:
                op = periodo.op_nomina
                if op.estado == 'ELABORADA':
                    op.causar(usuario)
                    logger.info(f"OP {op.numero_op} causada al cerrar {periodo.codigo}")

            # 2. Crear PP si hay una OP causada y no existe PP aún
            if periodo.op_nomina_id:
                op = periodo.op_nomina
                if op.estado == 'CAUSADA':
                    from apps.presupuestal.infrastructure.models.pagos.pago_model import (
                        EstadoPP,
                        MedioPago,
                        PagoPresupuestal,
                    )
                    # Si ya hay PPs no anulados, no crear otro
                    pagos_activos = PagoPresupuestal.objects.filter(
                        op=op,
                    ).exclude(estado='ANULADO').exists()
                    
                    if not pagos_activos:
                        numero_pp = self._generar_numero_pp(periodo.empresa, periodo.anio)
                        fecha_pp = (
                            periodo.fecha_pp
                            or periodo.fecha_pago
                            or timezone.now().date()
                        )
                        pp = PagoPresupuestal(
                            empresa=periodo.empresa,
                            vigencia_fiscal=periodo.anio,
                            op=op,
                            numero_pp=numero_pp,
                            valor_pago=op.valor_total,
                            concepto_pago=(
                                f"Pago nómina {periodo.get_tipo_periodo_display()} "
                                f"mes de {_MES_NOMBRE.get(periodo.mes, periodo.mes)} "
                                f"de {periodo.anio}"
                            ),
                            medio_pago=MedioPago.TRANSFERENCIA,
                            estado=EstadoPP.ELABORADO,
                            created_by=usuario,
                            fecha_expedicion=fecha_pp,
                        )
                        pp.save()
                        logger.info(f"PP {pp.numero_pp} creado al cerrar {periodo.codigo}")

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error en integración presupuestal al cerrar {periodo.codigo}: {e}")
            raise ValidationError(
                f"Error al procesar documentos presupuestales al cerrar: {str(e)}"
            )
        
        return periodo


class MarcarPagadoUseCase:
    """
    Marcar un período como pagado.
    """
    
    def __init__(self, periodo_id: int, fecha_pago: date | None = None, usuario_id: int | None = None):
        self.periodo_id = periodo_id
        self.fecha_pago = fecha_pago
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> PeriodoNomina:
        """Marca el período como pagado"""
        try:
            periodo = PeriodoNomina.objects.get(pk=self.periodo_id)
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")
        
        if periodo.estado != PeriodoNomina.EstadoPeriodo.APROBADO:
            raise ValidationError(
                f"Solo se pueden marcar como pagados períodos en estado 'Aprobado'. "
                f"Estado actual: '{periodo.get_estado_display()}'."
            )

        periodo.estado = PeriodoNomina.EstadoPeriodo.PAGADO
        periodo.fecha_pago_real = timezone.now()
        if self.fecha_pago:
            periodo.fecha_pago = self.fecha_pago
        periodo.save()
        
        # Actualizar estado de las nóminas individuales
        NominaEmpleado.objects.filter(periodo=periodo).update(estado=PeriodoNomina.EstadoPeriodo.PAGADO)
        
        return periodo


class ObtenerNominasEmpleadosUseCase:
    """
    Obtener las nóminas calculadas de un período.
    Replica: getNominaEmpleados, getEmpleadosNomina del repositorio original.
    """
    
    def __init__(self, periodo_id: int):
        self.periodo_id = periodo_id
    
    def ejecutar(self) -> list[dict]:
        """Lista las nóminas de empleados del período"""
        nominas = NominaEmpleado.objects.filter(
            periodo_id=self.periodo_id
        ).select_related('empleado', 'empleado__beneficiario')
        
        return [
            {
                'id': n.id,
                'empleado_id': n.empleado_id,
                'empleado_codigo': n.empleado.codigo,
                'empleado_nombre': n.empleado.nombre_completo,
                'empleado_documento': n.empleado.numero_identificacion,
                'cargo': n.empleado.cargo,
                'dias_trabajados': n.dias_trabajados,
                'salario_base': m2(n.salario_base),
                'total_devengados': m2(n.total_devengados),
                'total_deducciones': m2(n.deduccion_salud + n.deduccion_pension + n.deduccion_fsp_solidaridad + n.deduccion_fsp_subsistencia + n.retencion_fuente),
                'neto_pagar': m2(n.total_devengados - (n.deduccion_salud + n.deduccion_pension + n.deduccion_fsp_solidaridad + n.deduccion_fsp_subsistencia + n.retencion_fuente)),
                'estado': n.estado,
            }
            for n in nominas
        ]


class ReabrirPeriodoUseCase:
    """
    Reabrir un período de nómina aprobado o cerrado.

    Delega la anulación de documentos presupuestales al servicio unificado
    IntegracionPresupuestalNominaService.anular_documentos().

    Deja el período en estado 'calculado' para permitir correcciones.
    """

    def __init__(self, periodo_id: int, usuario_id: int | None = None):
        self.periodo_id = periodo_id
        self.usuario_id = usuario_id

    def _get_usuario(self):
        if self.usuario_id:
            from apps.autenticacion.models import Usuario
            try:
                return Usuario.objects.get(pk=self.usuario_id)
            except Exception:
                pass
        return None

    @transaction.atomic
    def ejecutar(self) -> PeriodoNomina:
        try:
            periodo = PeriodoNomina.objects.select_related(
                'empresa', 'cdp_nomina', 'rp_global', 'op_nomina', 'pp_nomina',
            ).get(pk=self.periodo_id)
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")

        if periodo.estado not in (
            PeriodoNomina.EstadoPeriodo.APROBADO,
            PeriodoNomina.EstadoPeriodo.PAGADO,
            PeriodoNomina.EstadoPeriodo.CERRADO,
        ):
            raise ValidationError(
                f"Solo se pueden reabrir períodos en estado 'Aprobado', 'Pagado' o 'Cerrado'. "
                f"Estado actual: '{periodo.get_estado_display()}'."
            )

        usuario = self._get_usuario()
        motivo = "Reapertura del período de nómina para correcciones"

        # Anular documentos presupuestales via servicio unificado
        try:
            from apps.nomina.application.services.integracion_presupuestal_service import (
                IntegracionPresupuestalNominaService,
            )
            servicio = IntegracionPresupuestalNominaService()
            mensajes = servicio.anular_documentos(periodo, usuario, motivo)
            for msg in mensajes:
                logger.info('%s al reabrir %s', msg, periodo.codigo)
        except ValidationError:
            raise
        except Exception as e:
            logger.error(
                'Error al anular documentos presupuestales en reabrir %s: %s',
                periodo.codigo, e,
            )
            raise ValidationError(
                f"Error al anular documentos presupuestales: {str(e)}"
            )

        # Revertir estado del período a borrador
        estado_anterior = periodo.estado
        periodo.estado = PeriodoNomina.EstadoPeriodo.BORRADOR
        periodo.fecha_aprobacion = None
        periodo.fecha_pago_real = None
        periodo.fecha_cierre = None
        periodo.save(update_fields=[
            'estado', 'fecha_aprobacion', 'fecha_pago_real', 'fecha_cierre',
            'updated_at',
        ])

        # Si venía de PAGADO, revertir estado de nóminas individuales
        if estado_anterior == PeriodoNomina.EstadoPeriodo.PAGADO:
            from apps.nomina.infrastructure.models.nomina import NominaEmpleado
            NominaEmpleado.objects.filter(
                periodo=periodo,
                estado='pagado',
            ).update(estado='calculado')

        logger.info("Período %s reabierto a borrador. Documentos presupuestales anulados.", periodo.codigo)
        return periodo
