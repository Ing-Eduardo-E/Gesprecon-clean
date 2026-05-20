from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from ..models import Factura, EstadoFactura


class LiquidacionService:
    """
    Servicio para convertir preliquidaciones en liquidaciones definitivas.

    Una vez revisadas y aprobadas las preliquidaciones, este servicio
    genera las facturas definitivas que serán emitidas a los suscriptores.

    Características:
    - Convierte preliquidaciones aprobadas en facturas LIQUIDADA
    - Copia todos los detalles de la preliquidación
    - Mantiene trazabilidad completa (FK a preliquidación)
    - Genera números de factura definitivos
    - Registra auditoría del proceso
    """

    def __init__(self, periodo, usuario):
        """
        Args:
            periodo: Instancia de PeriodoFacturacion
            usuario: Usuario que ejecuta la liquidación
        """
        self.periodo = periodo
        self.usuario = usuario
        self.empresa = periodo.empresa

    def liquidar_facturas(self, factura_ids=None):
        """
        Liquida preliquidaciones aprobadas del periodo.

        Args:
            factura_ids: Lista de IDs de facturas a liquidar.
                        Si es None, liquida todas las preliquidaciones del periodo.

        Returns:
            dict: Resultado con estadísticas del proceso
                {
                    'total': int,
                    'exitosos': int,
                    'errores': list,
                    'monto_total': Decimal
                }
        """
        # Obtener preliquidaciones
        query = Factura.objects.filter(
            periodo_facturacion_obj=self.periodo,
            estado=EstadoFactura.PRELIQUIDADA
        ).select_related('suscriptor')

        if factura_ids:
            query = query.filter(id__in=factura_ids)

        preliquidaciones = query.all()

        total = 0
        exitosos = 0
        errores = []
        monto_total = Decimal('0')

        with transaction.atomic():
            for preliq in preliquidaciones:
                try:
                    # Validar que puede liquidarse
                    if not preliq.puede_liquidar:
                        raise ValidationError(
                            f'La preliquidación {preliq.numero_factura} no puede liquidarse. '
                            f'Estado actual: {preliq.get_estado_display()}'
                        )

                    # Liquidar (método del modelo Factura)
                    factura_definitiva = preliq.liquidar(
                        usuario=self.usuario,
                        motivo=f'Liquidación masiva del periodo {self.periodo.nombre}'
                    )

                    exitosos += 1
                    monto_total += factura_definitiva.total_facturado

                except Exception as e:
                    errores.append({
                        'preliquidacion': preliq.numero_factura,
                        'suscriptor': preliq.suscriptor.nuid,
                        'error': str(e)
                    })

                total += 1

        return {
            'total': total,
            'exitosos': exitosos,
            'errores': errores,
            'monto_total': monto_total
        }

    def liquidar_individual(self, factura_id, motivo=None):
        """
        Liquida una preliquidación específica.

        Args:
            factura_id: ID de la factura a liquidar
            motivo: Justificación de la liquidación (opcional)

        Returns:
            Factura: Factura definitiva generada

        Raises:
            ValidationError: Si la factura no puede liquidarse
        """
        try:
            preliq = Factura.objects.select_related('suscriptor').get(
                id=factura_id,
                periodo_facturacion_obj=self.periodo
            )
        except Factura.DoesNotExist:
            raise ValidationError(f'No se encontró la factura con ID {factura_id}')

        if not preliq.puede_liquidar:
            raise ValidationError(
                f'La preliquidación {preliq.numero_factura} no puede liquidarse. '
                f'Estado actual: {preliq.get_estado_display()}'
            )

        with transaction.atomic():
            factura_definitiva = preliq.liquidar(
                usuario=self.usuario,
                motivo=motivo or f'Liquidación individual del periodo {self.periodo.nombre}'
            )

        return factura_definitiva

    def anular_preliquidacion(self, factura_id, motivo):
        """
        Anula una preliquidación que no será liquidada.

        Args:
            factura_id: ID de la factura a anular
            motivo: Justificación obligatoria de la anulación

        Raises:
            ValidationError: Si el motivo está vacío o la factura no existe
        """
        if not motivo:
            raise ValidationError('El motivo de anulación es obligatorio')

        try:
            preliq = Factura.objects.get(
                id=factura_id,
                periodo_facturacion_obj=self.periodo
            )
        except Factura.DoesNotExist:
            raise ValidationError(f'No se encontró la factura con ID {factura_id}')

        with transaction.atomic():
            preliq.anular(usuario=self.usuario, motivo=motivo)

    def obtener_preliquidaciones_pendientes(self):
        """
        Obtiene todas las preliquidaciones pendientes de liquidar del periodo.

        Returns:
            QuerySet: Preliquidaciones en estado PRELIQUIDADA
        """
        return Factura.objects.filter(
            periodo_facturacion_obj=self.periodo,
            estado=EstadoFactura.PRELIQUIDADA
        ).select_related('suscriptor').order_by('numero_factura')

    def obtener_estadisticas_preliquidacion(self):
        """
        Obtiene estadísticas de las preliquidaciones del periodo.

        Returns:
            dict: Estadísticas con conteos y montos por estado
        """
        from django.db.models import Count, Sum, Q

        facturas = Factura.objects.filter(
            periodo_facturacion_obj=self.periodo
        )

        stats = {
            'total_preliquidadas': facturas.filter(estado=EstadoFactura.PRELIQUIDADA).count(),
            'total_liquidadas': facturas.filter(estado=EstadoFactura.LIQUIDADA).count(),
            'total_anuladas': facturas.filter(estado=EstadoFactura.ANULADA).count(),
            'monto_preliquidado': facturas.filter(
                estado=EstadoFactura.PRELIQUIDADA
            ).aggregate(Sum('total_facturado'))['total_facturado__sum'] or Decimal('0'),
            'monto_liquidado': facturas.filter(
                estado=EstadoFactura.LIQUIDADA
            ).aggregate(Sum('total_facturado'))['total_facturado__sum'] or Decimal('0'),
        }

        return stats

    def validar_preliquidaciones(self):
        """
        Valida todas las preliquidaciones del periodo antes de liquidar.

        Verifica:
        - Totales calculados correctamente
        - Detalles completos
        - Sin anomalías críticas en consumo

        Returns:
            dict: Resultado de validación con errores encontrados
        """
        preliquidaciones = self.obtener_preliquidaciones_pendientes()
        errores = []
        advertencias = []

        for preliq in preliquidaciones:
            # Validar que tiene detalles
            if not preliq.detalles.exists():
                errores.append({
                    'factura': preliq.numero_factura,
                    'suscriptor': preliq.suscriptor.nuid,
                    'error': 'No tiene detalles de facturación'
                })
                continue

            # Validar que el total coincide con suma de detalles
            suma_detalles = sum(d.subtotal for d in preliq.detalles.all())
            if abs(suma_detalles - preliq.total_facturado) > Decimal('0.01'):
                errores.append({
                    'factura': preliq.numero_factura,
                    'suscriptor': preliq.suscriptor.nuid,
                    'error': f'Total no coincide: factura={preliq.total_facturado}, detalles={suma_detalles}'
                })

            # Verificar consumos anómalos
            historial = preliq.consumo_historico.first()
            if historial and historial.es_anomalia:
                advertencias.append({
                    'factura': preliq.numero_factura,
                    'suscriptor': preliq.suscriptor.nuid,
                    'advertencia': f'Consumo anómalo detectado: {historial.motivo_anomalia}',
                    'desviacion': float(historial.desviacion_porcentual)
                })

        return {
            'valido': len(errores) == 0,
            'total_validadas': preliquidaciones.count(),
            'errores': errores,
            'advertencias': advertencias
        }
