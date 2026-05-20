from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from apps.comun.utils.money import m2
from ..models import (
    Suscriptor, Factura, DetalleFactura, EstadoFactura,
    HistorialConsumo, AuditoriaFacturacion, AccionAuditoria,
    ConceptoFacturacion, Micromedicion
)
from .tariff_calculator import TariffCalculator
from ..recaudos.services import CarteraService


class PreliquidacionService:
    """
    Servicio para generar preliquidaciones masivas para un periodo de facturación.

    Las preliquidaciones son facturas en estado PRELIQUIDADA que permiten
    revisar y ajustar los cobros antes de generar la liquidación definitiva.

    Características:
    - Genera preliquidaciones para todos los suscriptores activos
    - Crea historial de consumo con detección de anomalías
    - Guarda snapshot completo de tarifas utilizadas
    - Registra auditoría completa del proceso
    """

    def __init__(self, periodo, usuario):
        """
        Args:
            periodo: Instancia de PeriodoFacturacion
            usuario: Usuario que ejecuta la preliquidación
        """
        self.periodo = periodo
        self.usuario = usuario
        self.empresa = periodo.empresa

    def generar_preliquidaciones(self):
        """
        Genera preliquidaciones para todos los suscriptores activos del periodo.

        Returns:
            dict: Resultado con estadísticas del proceso
                {
                    'total': int,
                    'exitosos': int,
                    'errores': list,
                    'monto_total': Decimal
                }
        """
        # Obtener suscriptores activos de la empresa
        suscriptores = Suscriptor.objects.filter(
            deudor__empresa=self.empresa,
            estado_comercial='ACTIVO'
        ).select_related('deudor')

        total = 0
        exitosos = 0
        errores = []
        monto_total = Decimal('0')

        with transaction.atomic():
            for suscriptor in suscriptores:
                try:
                    # Verificar si ya existe preliquidación
                    existe = Factura.objects.filter(
                        suscriptor=suscriptor,
                        periodo_facturacion_obj=self.periodo,
                        estado=EstadoFactura.PRELIQUIDADA
                    ).exists()

                    if existe:
                        continue

                    # Generar preliquidación
                    factura, monto = self._generar_preliquidacion_suscriptor(suscriptor)

                    if factura:
                        exitosos += 1
                        monto_total += monto

                except Exception as e:
                    errores.append({
                        'suscriptor': suscriptor.nuid,
                        'error': str(e)
                    })

                total += 1

        return {
            'total': total,
            'exitosos': exitosos,
            'errores': errores,
            'monto_total': monto_total
        }

    def _generar_preliquidacion_suscriptor(self, suscriptor):
        """
        Genera preliquidación para un suscriptor específico.

        Args:
            suscriptor: Instancia de Suscriptor

        Returns:
            tuple: (Factura, monto_total) o (None, 0) si no hay consumo
        """
        # 1. Obtener consumo del periodo
        consumo = self._obtener_consumo(suscriptor)

        # 2. Crear historial de consumo
        historial = self._crear_historial_consumo(suscriptor, consumo)

        # 3. NUEVO - FASE 1: Calcular cartera vencida (mora)
        cartera_service = CarteraService(self.empresa)
        deuda_anterior = cartera_service.calcular_total_deuda(
            suscriptor,
            fecha_corte=self.periodo.periodo_consumo_fin
        )
        saldo_anterior = deuda_anterior['capital']
        intereses_mora = deuda_anterior['intereses']

        # 4. Calcular cargos usando TariffCalculator
        calculator = TariffCalculator(suscriptor, self.periodo.codigo)
        charges = calculator.calculate_charges()

        if not charges:
            return None, Decimal('0')

        # 5. NUEVO - FASE 1: Agregar conceptos de mora a charges (si aplica)
        if saldo_anterior > 0:
            # Obtener o crear concepto "Saldo Anterior"
            concepto_saldo, _ = ConceptoFacturacion.objects.get_or_create(
                codigo='SALDO_ANTERIOR',
                defaults={
                    'nombre': 'Saldo Anterior',
                    'tipo': 'OTRO',
                    'servicio': None,
                    'es_obligatorio': False
                }
            )
            charges.append({
                'concepto': concepto_saldo,
                'cantidad': Decimal('1.0'),
                'valor_unitario': saldo_anterior,
                'subtotal': saldo_anterior
            })

        if intereses_mora > 0:
            # Obtener o crear concepto "Intereses de Mora"
            concepto_intereses, _ = ConceptoFacturacion.objects.get_or_create(
                codigo='INTERESES_MORA',
                defaults={
                    'nombre': 'Intereses de Mora',
                    'tipo': 'OTRO',
                    'servicio': None,
                    'es_obligatorio': False
                }
            )
            charges.append({
                'concepto': concepto_intereses,
                'cantidad': Decimal('1.0'),
                'valor_unitario': intereses_mora,
                'subtotal': intereses_mora
            })

        # 6. Calcular total
        total_factura = sum(
            c['subtotal'] for c in charges
            if isinstance(c.get('concepto'), ConceptoFacturacion) or 'subtotal' in c
        )

        # 7. Crear factura preliquidada (incluye campos de mora)
        factura = Factura.objects.create(
            empresa=self.empresa,
            suscriptor=suscriptor,
            numero_factura=self._generar_numero_preliquidacion(suscriptor),
            periodo_facturacion=self.periodo.codigo,
            periodo_facturacion_obj=self.periodo,
            fecha_emision=timezone.now().date(),
            fecha_vencimiento=self.periodo.fecha_vencimiento,
            total_facturado=total_factura,
            saldo_pendiente=total_factura,
            # FASE 1: Campos de mora
            saldo_anterior=saldo_anterior,
            intereses_mora=intereses_mora,
            estado=EstadoFactura.PRELIQUIDADA,
            tarifa_snapshot=self._get_tariff_snapshot(calculator),
            created_by=self.usuario
        )

        # 8. Crear detalles de factura
        for charge in charges:
            concepto = charge.get('concepto')

            # Manejar conceptos que vienen como dict (subsidios, contribuciones)
            if isinstance(concepto, dict):
                # Buscar o crear concepto dinámico
                concepto_obj, _ = ConceptoFacturacion.objects.get_or_create(
                    codigo=concepto['codigo'],
                    defaults={
                        'nombre': concepto['nombre'],
                        'tipo': concepto['tipo'],
                        'servicio': suscriptor.servicios.first() if suscriptor.servicios.exists() else None
                    }
                )
                concepto = concepto_obj

            if concepto:
                DetalleFactura.objects.create(
                    factura=factura,
                    concepto=concepto,
                    cantidad=charge.get('cantidad', Decimal('1.0')),
                    valor_unitario=charge['valor_unitario'],
                    subtotal=charge['subtotal'],
                    tarifa_valor_aplicado=charge.get('valor_unitario'),
                    tarifa_estrato=suscriptor.deudor.estrato if hasattr(suscriptor.deudor, 'estrato') else None,
                    tarifa_clase_uso=suscriptor.clase_uso
                )

        # 9. Vincular historial con factura
        if historial:
            historial.factura = factura
            historial.save()

        # 10. Registrar en audit log
        AuditoriaFacturacion.registrar_accion(
            factura=factura,
            accion=AccionAuditoria.PRELIQUIDACION,
            usuario=self.usuario,
            estado_nuevo=EstadoFactura.PRELIQUIDADA,
            valores_nuevos={
                'total_facturado': m2(total_factura),
                'periodo': self.periodo.codigo
            }
        )

        return factura, total_factura

    def _obtener_consumo(self, suscriptor):
        """
        Obtiene el consumo del suscriptor para el periodo.

        Args:
            suscriptor: Instancia de Suscriptor

        Returns:
            Decimal: Consumo en m³
        """
        if suscriptor.tiene_micromedicion:
            # Buscar lectura más reciente dentro del periodo
            lectura = Micromedicion.objects.filter(
                suscriptor=suscriptor,
                fecha_lectura__gte=self.periodo.periodo_consumo_inicio,
                fecha_lectura__lte=self.periodo.periodo_consumo_fin
            ).order_by('-fecha_lectura').first()

            return lectura.consumo if lectura else suscriptor.consumo_promedio
        else:
            return suscriptor.consumo_promedio

    def _crear_historial_consumo(self, suscriptor, consumo):
        """
        Crea registro de historial de consumo con análisis de anomalías.

        Args:
            suscriptor: Instancia de Suscriptor
            consumo: Consumo del periodo

        Returns:
            HistorialConsumo: Registro creado
        """
        # Calcular promedio histórico (últimos 6 meses)
        promedio_6_meses = self._calcular_promedio_6_meses(suscriptor)

        # Calcular desviación porcentual
        desviacion = Decimal('0')
        if promedio_6_meses > 0:
            desviacion = ((consumo - promedio_6_meses) / promedio_6_meses) * 100

        # Crear historial
        historial = HistorialConsumo.objects.create(
            suscriptor=suscriptor,
            periodo=self.periodo,
            consumo=consumo,
            tiene_micromedicion=suscriptor.tiene_micromedicion,
            es_promedio=not suscriptor.tiene_micromedicion,
            consumo_promedio_ultimos_6_meses=promedio_6_meses,
            desviacion_porcentual=round(desviacion, 2)
        )

        # Detectar anomalías
        historial.detectar_anomalia(umbral=50)

        return historial

    def _calcular_promedio_6_meses(self, suscriptor):
        """
        Calcula el promedio de consumo de los últimos 6 meses.

        Args:
            suscriptor: Instancia de Suscriptor

        Returns:
            Decimal: Promedio de consumo
        """
        historico = HistorialConsumo.objects.filter(
            suscriptor=suscriptor
        ).order_by('-created_at')[:6]

        if not historico:
            return suscriptor.consumo_promedio

        total = sum(h.consumo for h in historico)
        return total / len(historico)

    def _generar_numero_preliquidacion(self, suscriptor):
        """
        Genera número único de preliquidación.

        Args:
            suscriptor: Instancia de Suscriptor

        Returns:
            str: Número de preliquidación formato: PRE-{periodo}-{nuid}
        """
        return f"PRE-{self.periodo.codigo}-{suscriptor.nuid}"

    def _get_tariff_snapshot(self, calculator):
        """
        Genera snapshot completo de tarifas utilizadas en el cálculo.

        Args:
            calculator: Instancia de TariffCalculator

        Returns:
            dict: Snapshot de parámetros y tarifas
        """
        parametros = calculator.parametros

        return {
            'parametros_id': parametros.id,
            'periodo': self.periodo.codigo,
            'fecha_calculo': timezone.now().isoformat(),
            'altitud_promedio': float(parametros.altitud_promedio),
            'consumo_basico_limite': float(parametros.consumo_basico_limite),
            'consumo_complementario_limite': float(parametros.consumo_complementario_limite),
            'subsidios': {
                'e1': float(parametros.porcentaje_subsidio_e1),
                'e2': float(parametros.porcentaje_subsidio_e2),
                'e3': float(parametros.porcentaje_subsidio_e3),
            },
            'contribuciones': {
                'e5': float(parametros.porcentaje_contribucion_e5),
                'e6': float(parametros.porcentaje_contribucion_e6),
                'comercial': float(parametros.porcentaje_contribucion_comercial),
                'industrial': float(parametros.porcentaje_contribucion_industrial),
            },
            'alcantarillado': {
                'porcentaje': float(parametros.porcentaje_alcantarillado),
            },
            'aseo': {
                'costo_fijo': float(parametros.aseo_costo_fijo),
                'costo_variable_por_tonelada': float(parametros.aseo_costo_variable_por_tonelada),
            },
            'minimo_vital': {
                'habilitado': parametros.minimo_vital_habilitado,
                'metros_e1': float(parametros.minimo_vital_metros_e1),
                'metros_e2': float(parametros.minimo_vital_metros_e2),
            }
        }
