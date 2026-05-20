"""
Servicio: Exportación CHIP — BDME (Boletín de Deudores Morosos del Estado)
Formularios: CGN2009_BDME_REPORTE_SEMESTRAL, CGN2009_BDME_RETIROS

MAPEO CGN2009_BDME_REPORTE_SEMESTRAL:
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ # │ Campo archivo CHIP          │ Fuente en Gesprecon                      │
  ├───┼─────────────────────────────┼──────────────────────────────────────────┤
  │ 1 │ CONDICION_DEUDOR            │ DeudorMorosoBDME.condicion               │
  │ 2 │ NATURALEZA_DEUDOR           │ DeudorMorosoBDME.naturaleza              │
  │ 3 │ TIPO_IDENTIFICACION         │ DeudorMorosoBDME.tipo_identificacion     │
  │ 4 │ NUMERO_IDENTIFICACION       │ DeudorMorosoBDME.numero_identificacion   │
  │ 5 │ NOMBRE_RAZON_SOCIAL         │ DeudorMorosoBDME.nombre_razon_social     │
  │ 6 │ NUMERO_OBLIGACION           │ DeudorMorosoBDME.numero_obligacion       │
  │ 7 │ VALOR_OBLIGACION            │ DeudorMorosoBDME.valor_obligacion        │
  │ 8 │ ESTADO_DEUDA                │ DeudorMorosoBDME.estado_deuda            │
  │ 9 │ FECHA_VENCIMIENTO           │ DeudorMorosoBDME.fecha_vencimiento       │
  │10 │ CODIGO_ENTIDAD              │ Empresa.codigo_cgn (o config)            │
  └─────────────────────────────────────────────────────────────────────────────┘

Criterios de inclusión automática:
  - saldo_pendiente > 5 SMMLV
  - dias_vencidos > 183 (≈ 6 meses)
  - O tiene acuerdo de pago incumplido

Formato: .txt delimitado por \\t, codificación ANSI
"""

from decimal import Decimal
from typing import Dict, List
from datetime import date

from apps.contabilidad.infrastructure.models.reportes.bdme_model import (
    DeudorMorosoBDME,
    EstadoDeudaBDME,
    CondicionDeudor,
    NaturalezaDeudor,
)
from apps.contabilidad.infrastructure.models.libros_auxiliares_model import CuentaPorCobrar
from apps.contabilidad.domain.services.exportacion.utils.formato_plano import FormatoPlanoTXT


# ─────────────────────────────────────────────────
# CONSTANTES
# ─────────────────────────────────────────────────

BDME_SEMESTRAL_COLUMNAS = [
    'CONDICION_DEUDOR',         # col 1 → DeudorMorosoBDME.condicion
    'NATURALEZA_DEUDOR',        # col 2 → DeudorMorosoBDME.naturaleza
    'TIPO_IDENTIFICACION',      # col 3 → DeudorMorosoBDME.tipo_identificacion
    'NUMERO_IDENTIFICACION',    # col 4 → DeudorMorosoBDME.numero_identificacion
    'NOMBRE_RAZON_SOCIAL',      # col 5 → DeudorMorosoBDME.nombre_razon_social
    'NUMERO_OBLIGACION',        # col 6 → DeudorMorosoBDME.numero_obligacion
    'VALOR_OBLIGACION',         # col 7 → DeudorMorosoBDME.valor_obligacion (Decimal)
    'ESTADO_DEUDA',             # col 8 → DeudorMorosoBDME.estado_deuda
    'FECHA_VENCIMIENTO',        # col 9 → DeudorMorosoBDME.fecha_vencimiento (AAAA/MM/DD)
    'CODIGO_ENTIDAD',           # col 10 → Empresa.nit o código CGN
]

BDME_RETIROS_COLUMNAS = [
    'TIPO_IDENTIFICACION',      # col 1
    'NUMERO_IDENTIFICACION',    # col 2
    'NOMBRE_RAZON_SOCIAL',      # col 3
    'NUMERO_OBLIGACION',        # col 4
    'MOTIVO_RETIRO',            # col 5 → 'PAGO' o 'ACUERDO'
    'FECHA_RETIRO',             # col 6 → Fecha del retiro
]

# SMMLV 2025 = $1,423,500; 5 SMMLV = $7,117,500
SMMLV_2025 = Decimal('1423500.00')
UMBRAL_5_SMMLV = SMMLV_2025 * 5
DIAS_MORA_MINIMOS = 183  # ≈ 6 meses

FMT = FormatoPlanoTXT


class ChipBDMEService:
    """
    Genera archivos planos .txt para la categoría BDME del CHIP.
    
    Métodos principales:
    ────────────────────
    detectar_deudores_morosos()  → escanear CuentaPorCobrar automáticamente
    generar_reporte_semestral()  → CGN2009_BDME_REPORTE_SEMESTRAL (.txt)
    generar_retiros()            → CGN2009_BDME_RETIROS (.txt)
    """
    
    @staticmethod
    def detectar_deudores_morosos(empresa, fecha_corte: date) -> List[Dict]:
        """
        Escanea CuentaPorCobrar para identificar deudores morosos.
        
        Mapeo automático desde CuentaPorCobrar:
        ────────────────────────────────────────
        CuentaPorCobrar.cliente        → datos del beneficiario (nombre, doc)
        CuentaPorCobrar.saldo_pendiente → valor_obligacion (si > 5 SMMLV)
        CuentaPorCobrar.dias_vencidos  → mora (si > 183 días)
        CuentaPorCobrar.numero_factura → numero_obligacion
        CuentaPorCobrar.fecha_vencimiento → fecha_vencimiento
        
        Returns:
            Lista de dicts con datos pre-mapeados para crear DeudorMorosoBDME
        """
        # Filtrar CxC vencidas que cumplan criterios BDME
        cuentas_vencidas = CuentaPorCobrar.objects.filter(
            empresa=empresa,
            estado__in=['VENCIDA', 'INCOBRABLE'],
            saldo_pendiente__gt=UMBRAL_5_SMMLV,
        ).select_related('cliente')
        
        candidatos = []
        
        for cxc in cuentas_vencidas:
            # Recalcular días vencidos respecto a la fecha de corte
            if cxc.fecha_vencimiento < fecha_corte:
                dias = (fecha_corte - cxc.fecha_vencimiento).days
            else:
                dias = 0
            
            if dias < DIAS_MORA_MINIMOS:
                continue
            
            # Mapeo CuentaPorCobrar → campos BDME
            candidatos.append({
                # Datos que van directamente a DeudorMorosoBDME
                'cuenta_por_cobrar_id': cxc.id,
                'beneficiario_id': cxc.cliente_id,
                
                # Campos mapeados a columnas CHIP
                'condicion': (
                    CondicionDeudor.JURIDICA
                    if hasattr(cxc.cliente, 'tipo_documento') and cxc.cliente.tipo_documento == 'NIT'
                    else CondicionDeudor.NATURAL
                ),
                'naturaleza': NaturalezaDeudor.PRIVADA,
                'tipo_identificacion': _mapear_tipo_documento(cxc.cliente),
                'numero_identificacion': (
                    cxc.cliente.numero_documento
                    if hasattr(cxc.cliente, 'numero_documento')
                    else ''
                ),
                'nombre_razon_social': str(cxc.cliente),
                'numero_obligacion': cxc.numero_factura,
                'valor_obligacion': cxc.saldo_pendiente,
                'estado_deuda': EstadoDeudaBDME.VIGENTE,
                'fecha_vencimiento': cxc.fecha_vencimiento,
                'dias_mora': dias,
            })
        
        return candidatos
    
    @staticmethod
    def generar_reporte_semestral(empresa, fecha_corte: date) -> Dict:
        """
        Genera CGN2009_BDME_REPORTE_SEMESTRAL.
        
        Lee los DeudorMorosoBDME registrados para esta empresa y fecha de corte,
        y genera el archivo plano TXT.
        
        Mapeo directo campo-a-campo:
          DeudorMorosoBDME.condicion             → CONDICION_DEUDOR (col 1)
          DeudorMorosoBDME.naturaleza            → NATURALEZA_DEUDOR (col 2)
          DeudorMorosoBDME.tipo_identificacion   → TIPO_IDENTIFICACION (col 3)
          DeudorMorosoBDME.numero_identificacion → NUMERO_IDENTIFICACION (col 4)
          DeudorMorosoBDME.nombre_razon_social   → NOMBRE_RAZON_SOCIAL (col 5)
          DeudorMorosoBDME.numero_obligacion     → NUMERO_OBLIGACION (col 6)
          DeudorMorosoBDME.valor_obligacion      → VALOR_OBLIGACION (col 7)
          DeudorMorosoBDME.estado_deuda          → ESTADO_DEUDA (col 8)
          DeudorMorosoBDME.fecha_vencimiento     → FECHA_VENCIMIENTO (col 9)
        """
        deudores = DeudorMorosoBDME.objects.filter(
            empresa=empresa,
            fecha_corte=fecha_corte,
            estado_deuda__in=[
                EstadoDeudaBDME.VIGENTE,
                EstadoDeudaBDME.EN_ACUERDO,
                EstadoDeudaBDME.ACUERDO_INCUMPLIDO,
            ],
        ).order_by('nombre_razon_social')
        
        lineas_detalle = []
        
        # Si no hay deudores, generar registro "SIN DEUDORES"
        if not deudores.exists():
            lineas_detalle.append([
                FMT.formatear_texto('SIN DEUDORES MOROSOS'),
                FMT.formatear_texto('SIN DEUDORES MOROSOS'),
                FMT.formatear_texto('N/A'),
                FMT.formatear_texto('0'),
                FMT.formatear_texto('SIN DEUDORES MOROSOS'),
                FMT.formatear_texto('0'),
                FMT.formatear_decimal(Decimal('0.00')),
                FMT.formatear_texto('N/A'),
                FMT.formatear_fecha(None),
                FMT.formatear_texto(empresa.nit),
            ])
        else:
            for d in deudores:
                lineas_detalle.append([
                    FMT.formatear_texto(d.condicion),                # → col 1
                    FMT.formatear_texto(d.naturaleza),               # → col 2
                    FMT.formatear_texto(d.tipo_identificacion),      # → col 3
                    FMT.formatear_texto(d.numero_identificacion),    # → col 4
                    FMT.formatear_texto(d.nombre_razon_social, 200), # → col 5
                    FMT.formatear_texto(d.numero_obligacion),        # → col 6
                    FMT.formatear_decimal(d.valor_obligacion),       # → col 7
                    FMT.formatear_texto(d.estado_deuda),             # → col 8
                    FMT.formatear_fecha(d.fecha_vencimiento),        # → col 9
                    FMT.formatear_texto(empresa.nit),                # → col 10
                ])
        
        archivo_bytes = FMT.generar_archivo(
            cabecera=BDME_SEMESTRAL_COLUMNAS,
            registros=lineas_detalle,
            incluir_tipo_registro=True,
        )
        
        semestre = 'S1' if fecha_corte.month <= 6 else 'S2'
        nombre = f"CGN2009_BDME_{fecha_corte.year}{semestre}.txt"
        
        return {
            'success': True,
            'archivo': archivo_bytes,
            'nombre_archivo': nombre,
            'registros_count': len(lineas_detalle),
            'tiene_deudores': deudores.exists(),
        }
    
    @staticmethod
    def generar_retiros(empresa, deudores_ids: List[int]) -> Dict:
        """
        Genera CGN2009_BDME_RETIROS para deudores que pagaron o suscribieron acuerdo.
        
        Mapeo:
          DeudorMorosoBDME.tipo_identificacion   → TIPO_IDENTIFICACION (col 1)
          DeudorMorosoBDME.numero_identificacion → NUMERO_IDENTIFICACION (col 2)
          DeudorMorosoBDME.nombre_razon_social   → NOMBRE_RAZON_SOCIAL (col 3)
          DeudorMorosoBDME.numero_obligacion     → NUMERO_OBLIGACION (col 4)
          (motivo)                               → MOTIVO_RETIRO (col 5)
          (fecha)                                → FECHA_RETIRO (col 6)
        """
        deudores = DeudorMorosoBDME.objects.filter(
            empresa=empresa,
            id__in=deudores_ids,
            estado_deuda=EstadoDeudaBDME.RETIRADO,
        )
        
        lineas_detalle = []
        
        for d in deudores:
            lineas_detalle.append([
                FMT.formatear_texto(d.tipo_identificacion),      # → col 1
                FMT.formatear_texto(d.numero_identificacion),    # → col 2
                FMT.formatear_texto(d.nombre_razon_social, 200), # → col 3
                FMT.formatear_texto(d.numero_obligacion),        # → col 4
                FMT.formatear_texto('PAGO'),                     # → col 5
                FMT.formatear_fecha(date.today()),               # → col 6
            ])
        
        archivo_bytes = FMT.generar_archivo(
            cabecera=BDME_RETIROS_COLUMNAS,
            registros=lineas_detalle,
            incluir_tipo_registro=True,
        )
        
        return {
            'success': True,
            'archivo': archivo_bytes,
            'nombre_archivo': 'CGN2009_BDME_RETIROS.txt',
            'registros_count': len(lineas_detalle),
        }


def _mapear_tipo_documento(beneficiario) -> str:
    """
    Mapea el tipo de documento del Beneficiario al código CHIP.
    Beneficiario.tipo_documento → TipoIdentificacion CHIP
    """
    mapeo = {
        'CC': 'CC',
        'NIT': 'NIT',
        'CE': 'CE',
        'TI': 'TI',
        'PA': 'PA',
        'NUIP': 'NUIP',
    }
    tipo = getattr(beneficiario, 'tipo_documento', '')
    return mapeo.get(tipo, 'CC')
