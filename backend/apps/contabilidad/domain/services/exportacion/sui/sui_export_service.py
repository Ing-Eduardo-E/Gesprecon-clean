"""
Servicio: Exportación SUI (Superservicios)
Formularios: XBRL anual, IFE trimestral, FC01, FC03, FC04, FC09, FC15

Destino: SUI — Superintendencia de Servicios Públicos Domiciliarios (SSPD)
Formato principal: XBRL (XML con taxonomías) y formularios web

═════════════════════════════════════════════════════════════
MAPEO FC01 — GASTOS OPERATIVOS POR SERVICIO:
═════════════════════════════════════════════════════════════
  ┌──────────────────────────────────┬──────────────────────────────────────────────────────┐
  │ Campo SUI (FC01)                 │ Fuente en Gesprecon                                  │
  ├──────────────────────────────────┼──────────────────────────────────────────────────────┤
  │ CONCEPTO_GASTO                   │ CatalogoContable.codigo (clase 5)                    │
  │ NOMBRE_CONCEPTO                  │ CatalogoContable.denominacion                        │
  │ VALOR_ACUEDUCTO                  │ Sum(AsientoContable.debito WHERE centro_servicio=ACU) │
  │ VALOR_ALCANTARILLADO             │ Sum(AsientoContable.debito WHERE centro_servicio=ALC) │
  │ VALOR_ASEO                       │ Sum(AsientoContable.debito WHERE centro_servicio=ASE) │
  │ VALOR_ADMINISTRACION             │ Sum(AsientoContable.debito WHERE centro_servicio=ADM) │
  │ VALOR_TOTAL                      │ calculado: ACU + ALC + ASE + ADM                     │
  └──────────────────────────────────┴──────────────────────────────────────────────────────┘

═════════════════════════════════════════════════════════════
MAPEO FC09 — COSTO DE VENTAS POR SERVICIO:
═════════════════════════════════════════════════════════════
  ┌──────────────────────────────────┬──────────────────────────────────────────────────────┐
  │ Campo SUI (FC09)                 │ Fuente en Gesprecon                                  │
  ├──────────────────────────────────┼──────────────────────────────────────────────────────┤
  │ CONCEPTO_COSTO                   │ CatalogoContable.codigo (clase 6)                    │
  │ NOMBRE_CONCEPTO                  │ CatalogoContable.denominacion                        │
  │ COSTO_ACUEDUCTO                  │ Sum(AsientoContable.debito WHERE centro_servicio=ACU) │
  │ COSTO_ALCANTARILLADO             │ Sum(AsientoContable.debito WHERE centro_servicio=ALC) │
  │ COSTO_ASEO                       │ Sum(AsientoContable.debito WHERE centro_servicio=ASE) │
  │ TOTAL_COSTO                      │ calculado: ACU + ALC + ASE                           │
  └──────────────────────────────────┴──────────────────────────────────────────────────────┘

═════════════════════════════════════════════════════════════
MAPEO FC03 — CUENTAS POR COBRAR CON DETERIORO:
═════════════════════════════════════════════════════════════
  ┌──────────────────────────────────┬──────────────────────────────────────────────────────┐
  │ Campo SUI (FC03)                 │ Fuente en Gesprecon                                  │
  ├──────────────────────────────────┼──────────────────────────────────────────────────────┤
  │ TIPO_SERVICIO                    │ CentroServicio.codigo (ACU/ALC/ASE)                  │
  │ CONCEPTO_CXC                     │ CatalogoContable.codigo (subcuenta 13xx)             │
  │ SALDO_CXC                        │ LibroMayor.saldo_final (cta 13)                      │
  │ DETERIORO_ACUMULADO              │ LibroMayor.saldo_final (cuenta 1386xx)               │
  │ SALDO_NETO                       │ calculado: saldo_cxc - deterioro                     │
  │ ANTIGUEDAD                       │ agrupación: 0-90, 91-180, 181-360, >360 días         │
  └──────────────────────────────────┴──────────────────────────────────────────────────────┘

═════════════════════════════════════════════════════════════
MAPEO FC04 — SUBSIDIOS Y CONTRIBUCIONES:
═════════════════════════════════════════════════════════════
  ┌──────────────────────────────────┬──────────────────────────────────────────────────────┐
  │ Campo SUI (FC04)                 │ Fuente en Gesprecon                                  │
  ├──────────────────────────────────┼──────────────────────────────────────────────────────┤
  │ TIPO_SERVICIO                    │ CentroServicio.codigo                                │
  │ SUBSIDIOS_OTORGADOS              │ Sum(debitos cta 4415xx, filtro servicio)             │
  │ CONTRIBUCIONES_RECIBIDAS         │ Sum(créditos cta 4410xx, filtro servicio)            │
  │ BALANCE_SUBSIDIO_CONTRIBUCION    │ calculado: contribuciones - subsidios                │
  │ FUENTE_RECURSOS                  │ Texto (Fondo de Solidaridad / Recursos propios)     │
  └──────────────────────────────────┴──────────────────────────────────────────────────────┘
"""

from decimal import Decimal
from typing import Dict, List
from datetime import date

from django.db.models import Sum, Q

from apps.contabilidad.infrastructure.models.comprobante_model import AsientoContable
from apps.contabilidad.infrastructure.models.libro_model import LibroMayor
from apps.contabilidad.infrastructure.models.reportes.centro_servicio_model import (
    CentroServicio,
    TipoServicioPublico,
)
from apps.contabilidad.domain.services.exportacion.utils.formato_csv import FormatoCSV

FMT = FormatoCSV

# Servicios operativos (sin ADM para costos)
SERVICIOS_OPERATIVOS = [
    TipoServicioPublico.ACUEDUCTO,
    TipoServicioPublico.ALCANTARILLADO,
    TipoServicioPublico.ASEO,
]

# Todos los centros (incluyendo ADM para gastos)
TODOS_SERVICIOS = SERVICIOS_OPERATIVOS + [TipoServicioPublico.ADMINISTRACION]


class SUIExportService:
    """
    Genera datos para reportes SUI (Superservicios).
    
    Métodos principales:
    ────────────────────
    generar_fc01()  → FC01 Gastos Operativos por Servicio
    generar_fc09()  → FC09 Costo de Ventas por Servicio
    generar_fc03()  → FC03 Cuentas por Cobrar con Deterioro
    generar_fc04()  → FC04 Subsidios y Contribuciones
    """
    
    # ─── FC01: GASTOS OPERATIVOS POR SERVICIO ───
    
    @staticmethod
    def generar_fc01(empresa, periodo_inicio: date, periodo_fin: date) -> Dict:
        """
        Genera FC01 — Gastos Operativos por Servicio.
        
        Distribución por CentroServicio:
          CatalogoContable.clase_contable = 5 (Gastos)
          AsientoContable.centro_servicio = ACU/ALC/ASE/ADM
          Agrega: Sum(debito) por servicio y por cuenta
        
        Mapeo:
          CatalogoContable.codigo → CONCEPTO_GASTO
          Sum(debito WHERE cs=ACU) → VALOR_ACUEDUCTO
          Sum(debito WHERE cs=ALC) → VALOR_ALCANTARILLADO
          Sum(debito WHERE cs=ASE) → VALOR_ASEO
          Sum(debito WHERE cs=ADM) → VALOR_ADMINISTRACION
        """
        if not empresa.es_eice:
            return {
                'success': False,
                'errores': ['FC01 es exclusivo para EICE']
            }
        
        # Obtener cuentas de gasto (clase 5) con movimientos en el período
        gastos_por_servicio = AsientoContable.objects.filter(
            comprobante__empresa=empresa,
            comprobante__fecha__range=(periodo_inicio, periodo_fin),
            comprobante__estado='CONTABILIZADO',
            cuenta__clase_contable=5,
        ).values(
            'cuenta__codigo',
            'cuenta__denominacion',
            'centro_servicio__codigo',
        ).annotate(
            total_debito=Sum('debito'),
        ).order_by('cuenta__codigo')
        
        # Pivotar: agrupar por cuenta y distribuir por servicio
        cuentas_pivot = {}
        for row in gastos_por_servicio:
            codigo = row['cuenta__codigo']
            if codigo not in cuentas_pivot:
                cuentas_pivot[codigo] = {
                    'concepto': codigo,
                    'nombre': row['cuenta__denominacion'],
                    'ACU': Decimal('0.00'),
                    'ALC': Decimal('0.00'),
                    'ASE': Decimal('0.00'),
                    'ADM': Decimal('0.00'),
                }
            servicio = row['centro_servicio__codigo'] or 'ADM'
            cuentas_pivot[codigo][servicio] += row['total_debito'] or Decimal('0.00')
        
        encabezados = [
            'CONCEPTO_GASTO',
            'NOMBRE_CONCEPTO',
            'VALOR_ACUEDUCTO',
            'VALOR_ALCANTARILLADO',
            'VALOR_ASEO',
            'VALOR_ADMINISTRACION',
            'VALOR_TOTAL',
        ]
        
        registros = []
        for codigo in sorted(cuentas_pivot.keys()):
            data = cuentas_pivot[codigo]
            total = data['ACU'] + data['ALC'] + data['ASE'] + data['ADM']
            
            registros.append([
                FMT.formatear_tipo_t(data['concepto']),     # → CONCEPTO_GASTO
                FMT.formatear_tipo_t(data['nombre']),       # → NOMBRE_CONCEPTO
                FMT.formatear_tipo_d(data['ACU']),          # → VALOR_ACUEDUCTO
                FMT.formatear_tipo_d(data['ALC']),          # → VALOR_ALCANTARILLADO
                FMT.formatear_tipo_d(data['ASE']),          # → VALOR_ASEO
                FMT.formatear_tipo_d(data['ADM']),          # → VALOR_ADMINISTRACION
                FMT.formatear_tipo_d(total),                # → VALOR_TOTAL
            ])
        
        contenido = FMT.generar_archivo(encabezados, registros)
        
        return {
            'success': True,
            'archivo': contenido,
            'nombre_archivo': f"SUI_FC01_{periodo_fin.strftime('%Y%m')}.csv",
            'registros_count': len(registros),
            'data': list(cuentas_pivot.values()),  # Para UI
        }
    
    # ─── FC09: COSTO DE VENTAS POR SERVICIO ───
    
    @staticmethod
    def generar_fc09(empresa, periodo_inicio: date, periodo_fin: date) -> Dict:
        """
        Genera FC09 — Costo de Ventas por Servicio.
        
        Similar a FC01 pero filtra clase 6 (Costos de ventas)
        y no incluye ADM.
        
        Mapeo:
          CatalogoContable.clase_contable = 6
          AsientoContable.centro_servicio = ACU/ALC/ASE
          Sum(debito) por cuenta y servicio
        """
        if not empresa.es_eice:
            return {
                'success': False,
                'errores': ['FC09 es exclusivo para EICE']
            }
        
        costos_por_servicio = AsientoContable.objects.filter(
            comprobante__empresa=empresa,
            comprobante__fecha__range=(periodo_inicio, periodo_fin),
            comprobante__estado='CONTABILIZADO',
            cuenta__clase_contable=6,
        ).values(
            'cuenta__codigo',
            'cuenta__denominacion',
            'centro_servicio__codigo',
        ).annotate(
            total_debito=Sum('debito'),
        ).order_by('cuenta__codigo')
        
        cuentas_pivot = {}
        for row in costos_por_servicio:
            codigo = row['cuenta__codigo']
            if codigo not in cuentas_pivot:
                cuentas_pivot[codigo] = {
                    'concepto': codigo,
                    'nombre': row['cuenta__denominacion'],
                    'ACU': Decimal('0.00'),
                    'ALC': Decimal('0.00'),
                    'ASE': Decimal('0.00'),
                }
            servicio = row['centro_servicio__codigo'] or 'ACU'
            if servicio in ('ACU', 'ALC', 'ASE'):
                cuentas_pivot[codigo][servicio] += row['total_debito'] or Decimal('0.00')
        
        encabezados = [
            'CONCEPTO_COSTO',
            'NOMBRE_CONCEPTO',
            'COSTO_ACUEDUCTO',
            'COSTO_ALCANTARILLADO',
            'COSTO_ASEO',
            'TOTAL_COSTO',
        ]
        
        registros = []
        for codigo in sorted(cuentas_pivot.keys()):
            data = cuentas_pivot[codigo]
            total = data['ACU'] + data['ALC'] + data['ASE']
            
            registros.append([
                FMT.formatear_tipo_t(data['concepto']),
                FMT.formatear_tipo_t(data['nombre']),
                FMT.formatear_tipo_d(data['ACU']),
                FMT.formatear_tipo_d(data['ALC']),
                FMT.formatear_tipo_d(data['ASE']),
                FMT.formatear_tipo_d(total),
            ])
        
        contenido = FMT.generar_archivo(encabezados, registros)
        
        return {
            'success': True,
            'archivo': contenido,
            'nombre_archivo': f"SUI_FC09_{periodo_fin.strftime('%Y%m')}.csv",
            'registros_count': len(registros),
        }
    
    # ─── FC04: SUBSIDIOS Y CONTRIBUCIONES ───
    
    @staticmethod
    def generar_fc04(empresa, vigencia: int) -> Dict:
        """
        Genera FC04 — Subsidios y Contribuciones.
        
        Mapeo:
          Cuentas 4415xx (subsidios otorgados) → SUBSIDIOS_OTORGADOS
          Cuentas 4410xx (contribuciones)      → CONTRIBUCIONES_RECIBIDAS
          Diferencia                           → BALANCE_SUBSIDIO_CONTRIBUCION
          Filtro por CentroServicio             → TIPO_SERVICIO
        """
        if not empresa.es_eice:
            return {
                'success': False,
                'errores': ['FC04 es exclusivo para EICE']
            }
        
        periodo = f"{vigencia}-12"
        
        encabezados = [
            'TIPO_SERVICIO',
            'SUBSIDIOS_OTORGADOS',
            'CONTRIBUCIONES_RECIBIDAS',
            'BALANCE_SUBSIDIO_CONTRIBUCION',
            'FUENTE_RECURSOS',
        ]
        
        registros = []
        
        for servicio in SERVICIOS_OPERATIVOS:
            # Subsidios (cuentas 4415xx) — son débitos por tratarse de gastos / descuentos
            subsidios = AsientoContable.objects.filter(
                comprobante__empresa=empresa,
                comprobante__periodo=periodo,
                comprobante__estado='CONTABILIZADO',
                cuenta__codigo__startswith='4415',
                centro_servicio__codigo=servicio,
            ).aggregate(total=Sum('debito'))['total'] or Decimal('0.00')
            
            # Contribuciones (cuentas 4410xx) — son créditos por tratarse de ingresos
            contribuciones = AsientoContable.objects.filter(
                comprobante__empresa=empresa,
                comprobante__periodo=periodo,
                comprobante__estado='CONTABILIZADO',
                cuenta__codigo__startswith='4410',
                centro_servicio__codigo=servicio,
            ).aggregate(total=Sum('credito'))['total'] or Decimal('0.00')
            
            balance = contribuciones - subsidios
            fuente = 'Fondo de Solidaridad y Redistribución' if balance >= 0 else 'Recursos Propios'
            
            registros.append([
                FMT.formatear_tipo_t(servicio),
                FMT.formatear_tipo_d(subsidios),
                FMT.formatear_tipo_d(contribuciones),
                FMT.formatear_tipo_d(balance),
                FMT.formatear_tipo_t(fuente),
            ])
        
        contenido = FMT.generar_archivo(encabezados, registros)
        
        return {
            'success': True,
            'archivo': contenido,
            'nombre_archivo': f"SUI_FC04_{vigencia}.csv",
            'registros_count': len(registros),
        }
