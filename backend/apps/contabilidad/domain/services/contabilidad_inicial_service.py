"""
Servicio de Contabilidad Inicial (Apertura de Vigencia)
RCP - CGN: Proceso de apertura del período contable

Cuando se inicia una nueva vigencia fiscal, el contador debe:
1. Generar los 12 períodos contables del año
2. Registrar el Asiento de Apertura con los saldos del balance
   general al cierre de la vigencia anterior (cuentas clase 1, 2, 3)
3. Las cuentas de resultados (4, 5, 6, 7, 8, 9) se inician en cero

El asiento de apertura sigue la regla:
  DÉBITO: Cuentas de Activo (clase 1) con su saldo deudor
  CRÉDITO: Cuentas de Pasivo (clase 2) + Patrimonio (clase 3) con su saldo acreedor
"""
from decimal import Decimal
from apps.comun.utils.money import m2
from datetime import date
from typing import List, Dict, Any
from django.db import transaction
from django.utils import timezone

from apps.contabilidad.infrastructure.models import (
    TipoComprobante,
    ComprobanteContable,
    AsientoContable,
    EstadoComprobante,
    PeriodoContable,
    EstadoPeriodo,
)
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class ContabilidadInicialService:
    """
    Servicio para gestionar la apertura contable de una vigencia fiscal.
    
    PROCESO DE APERTURA:
    ──────────────────
    1. Verificar que no exista ya un asiento de apertura para la vigencia
    2. Generar los 12 períodos contables del año (estado: PENDIENTE)
    3. Abrir el período de enero
    4. Registrar el Comprobante de Apertura (tipo: APERTURA)
       con los saldos iniciales suministrados por el contador
    5. Las cuentas de resultado (clase 4, 5, 6, 7) no se incluyen
    
    DIFERENCIA PUBLICA vs EICE:
    ──────────────────────────
    - Entidades de Gobierno: Patrimonio en clase 3 como "Hacienda Pública"
    - EICE: Patrimonio en clase 3 como "Capital Fiscal" + "Superávit"
    
    Ambas usan el mismo proceso de apertura con sus respectivos 
    catálogos (PUBLICA o EICE según el tipo de empresa).
    """
    
    CODIGO_TIPO_APERTURA = 'APERTURA'
    NOMBRE_TIPO_APERTURA = 'Comprobante de Apertura'
    
    @classmethod
    @transaction.atomic
    def inicializar_vigencia(
        cls,
        empresa,
        vigencia_anio: int,
        saldos_apertura: List[Dict[str, Any]],
        usuario=None,
        fecha_apertura: date = None
    ) -> ComprobanteContable:
        """
        Inicializa la contabilidad para una vigencia fiscal.
        
        Args:
            empresa: Instancia de Empresa
            vigencia_anio: Año de la vigencia (ej: 2025)
            saldos_apertura: Lista de dict con formato:
                {
                    'cuenta_id': int,       # PK de CatalogoContable
                    'debito': Decimal,      # Monto en débito (cuentas activo)
                    'credito': Decimal,     # Monto en crédito (pasivo/patrimonio)
                    'descripcion': str      # Opcional
                }
            usuario: Usuario que ejecuta la apertura
            fecha_apertura: Fecha del asiento (default: 01/01/vigencia_anio)
        
        Returns:
            ComprobanteContable de apertura generado
        
        Raises:
            ValueError: Si ya existe un asiento de apertura para esa vigencia
        """
        # 1. Verificar que no exista apertura previa
        existe_apertura = ComprobanteContable.objects.filter(
            empresa=empresa,
            vigencia=vigencia_anio,
            tipo__codigo=cls.CODIGO_TIPO_APERTURA
        ).exists()
        
        if existe_apertura:
            raise ValueError(
                f"Ya existe un asiento de apertura para la vigencia {vigencia_anio} "
                f"de la empresa {empresa.nombre}."
            )
        
        if fecha_apertura is None:
            fecha_apertura = date(vigencia_anio, 1, 1)
        
        # 2. Generar los 12 períodos contables del año
        PeriodoContable.generar_periodos_vigencia(empresa, vigencia_anio)
        
        # 3. Abrir el período de enero
        periodo_enero = PeriodoContable.objects.filter(
            empresa=empresa,
            vigencia=vigencia_anio,
            mes=1
        ).first()
        if periodo_enero and not periodo_enero.esta_abierto:
            periodo_enero.estado = EstadoPeriodo.ABIERTO
            periodo_enero.fecha_apertura = fecha_apertura
            periodo_enero.usuario_apertura = usuario
            periodo_enero.save(update_fields=['estado', 'fecha_apertura', 'usuario_apertura'])
        
        # 4. Crear / obtener el tipo de comprobante APERTURA
        tipo_apertura, _ = TipoComprobante.objects.get_or_create(
            empresa=empresa,
            codigo=cls.CODIGO_TIPO_APERTURA,
            defaults={'nombre': cls.NOMBRE_TIPO_APERTURA}
        )
        tipo_apertura.consecutivo_actual += 1
        tipo_apertura.save(update_fields=['consecutivo_actual'])
        
        # 5. Validar la partida doble antes de crear
        total_debitos = sum(
            Decimal(str(s.get('debito', 0))) for s in saldos_apertura
        )
        total_creditos = sum(
            Decimal(str(s.get('credito', 0))) for s in saldos_apertura
        )
        diferencia = abs(total_debitos - total_creditos)
        if diferencia > Decimal('0.01'):
            raise ValueError(
                f"El asiento de apertura no cuadra. "
                f"Total Débitos: ${total_debitos:,.2f} | "
                f"Total Créditos: ${total_creditos:,.2f} | "
                f"Diferencia: ${diferencia:,.2f}. "
                "Revise los saldos iniciales."
            )
        
        # 6. Crear el comprobante de apertura
        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo_apertura,
            numero=tipo_apertura.consecutivo_actual,
            fecha=fecha_apertura,
            vigencia=vigencia_anio,
            concepto=f"Apertura Contable - Vigencia Fiscal {vigencia_anio}",
            estado=EstadoComprobante.CONTABILIZADO,
            creado_por=usuario,
            aprobado_por=usuario,
            fecha_aprobacion=timezone.now() if usuario else None,
        )
        
        # 7. Crear los asientos de apertura
        asientos = []
        for saldo in saldos_apertura:
            cuenta_id = saldo.get('cuenta_id')
            debito = Decimal(str(saldo.get('debito', 0)))
            credito = Decimal(str(saldo.get('credito', 0)))
            descripcion = saldo.get('descripcion', '')
            
            if debito == 0 and credito == 0:
                continue
            
            try:
                cuenta = CatalogoContable.objects.get(pk=cuenta_id)
            except CatalogoContable.DoesNotExist:
                raise ValueError(f"Cuenta contable con ID {cuenta_id} no encontrada.")
            
            # Solo cuentas de balance (clase 1, 2, 3)
            if cuenta.clase_contable not in ['1', '2', '3', 1, 2, 3]:
                raise ValueError(
                    f"La cuenta {cuenta.codigo} - {cuenta.denominacion} "
                    "es de resultado. El asiento de apertura solo incluye "
                    "cuentas de balance (clases 1, 2 y 3)."
                )
            
            asientos.append(AsientoContable(
                comprobante=comprobante,
                cuenta=cuenta,
                debito=debito,
                credito=credito,
                detalle=descripcion or f"Saldo inicial apertura {vigencia_anio}"
            ))
        
        AsientoContable.objects.bulk_create(asientos)
        
        return comprobante
    
    @classmethod
    def verificar_vigencia_inicializada(cls, empresa, vigencia_anio: int) -> Dict[str, Any]:
        """
        Verifica si una vigencia ya tiene apertura contable.
        
        Returns:
            Dict con:
                - inicializada: bool
                - comprobante_apertura: ComprobanteContable | None
                - periodos_generados: int
                - periodo_activo: str | None
        """
        comprobante = ComprobanteContable.objects.filter(
            empresa=empresa,
            vigencia=vigencia_anio,
            tipo__codigo=cls.CODIGO_TIPO_APERTURA
        ).first()
        
        periodos = PeriodoContable.objects.filter(
            empresa=empresa,
            vigencia=vigencia_anio
        )
        periodo_abierto = periodos.filter(estado=EstadoPeriodo.ABIERTO).first()
        
        return {
            'inicializada': comprobante is not None,
            'comprobante_apertura': comprobante,
            'periodos_generados': periodos.count(),
            'periodo_activo': periodo_abierto.codigo_periodo if periodo_abierto else None,
        }
    
    @classmethod
    def obtener_saldos_cierre_vigencia(
        cls,
        empresa,
        vigencia_anterior: int
    ) -> List[Dict[str, Any]]:
        """
        Obtiene los saldos del libro mayor al cierre de la vigencia anterior.
        Útil para pre-cargar el formulario de apertura de la nueva vigencia.
        
        Solo retorna cuentas de balance (clases 1, 2, 3).
        """
        from apps.contabilidad.infrastructure.models import LibroMayor
        
        # Obtener saldos finales del último período de la vigencia anterior
        saldos = LibroMayor.objects.filter(
            empresa=empresa,
            periodo__startswith=str(vigencia_anterior),
        ).select_related('cuenta').order_by('cuenta__codigo')
        
        # Agrupar por cuenta y tomar el último período
        saldos_por_cuenta = {}
        for saldo in saldos:
            codigo = saldo.cuenta.codigo
            if codigo not in saldos_por_cuenta:
                saldos_por_cuenta[codigo] = saldo
            else:
                # Tomar el de mayor período (más reciente)
                if saldo.periodo > saldos_por_cuenta[codigo].periodo:
                    saldos_por_cuenta[codigo] = saldo
        
        resultado = []
        for saldo in saldos_por_cuenta.values():
            # Solo cuentas de balance
            clase = str(saldo.cuenta.clase_contable)
            if clase not in ['1', '2', '3']:
                continue
            
            if saldo.saldo_final == 0:
                continue
            
            # Según naturaleza: activos van a débito, pasivos/patrimonio a crédito
            es_debito = saldo.cuenta.naturaleza == 'DEBITO' or clase == '1'
            
            resultado.append({
                'cuenta_id': saldo.cuenta.id,
                'cuenta_codigo': saldo.cuenta.codigo,
                'cuenta_nombre': saldo.cuenta.denominacion,
                'clase': clase,
                'debito': m2(saldo.saldo_final) if es_debito and saldo.saldo_final > 0 else 0,
                'credito': m2(saldo.saldo_final) if not es_debito and saldo.saldo_final > 0 else 0,
                'saldo_anterior': m2(saldo.saldo_final),
            })
        
        return resultado
