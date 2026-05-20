"""
Servicio: Exportación CHIP — ICPC (Información Contable Pública Convergencia)
Formularios: CGN2015_001, CGN2015_002, CGN2016C01

MAPEO CGN2015_001_SALDOS_Y_MOVIMIENTOS_CONVERGENCIA:
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ # │ Campo archivo CHIP          │ Fuente en Gesprecon                      │
  ├───┼─────────────────────────────┼──────────────────────────────────────────┤
  │ 1 │ CODIGO                      │ CatalogoContable.codigo                  │
  │ 2 │ DESCRIPCION                 │ CatalogoContable.denominacion            │
  │ 3 │ SALDO_INICIAL               │ LibroMayor.saldo_inicial                 │
  │ 4 │ MOVIMIENTO_DEBITO           │ LibroMayor.total_debitos                 │
  │ 5 │ MOVIMIENTO_CREDITO          │ LibroMayor.total_creditos                │
  │ 6 │ SALDO_FINAL                 │ LibroMayor.saldo_final                   │
  │ 7 │ SALDO_FINAL_CORRIENTE       │ calculado (separación corriente)         │
  │ 8 │ SALDO_FINAL_NO_CORRIENTE    │ calculado (separación no corriente)      │
  └─────────────────────────────────────────────────────────────────────────────┘

MAPEO CGN2015_002_OPERACIONES_RECIPROCAS_CONVERGENCIA:
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ # │ Campo archivo CHIP          │ Fuente en Gesprecon                      │
  ├───┼─────────────────────────────┼──────────────────────────────────────────┤
  │ 1 │ CODIGO_REGLA                │ ReglaEliminacion.codigo_regla            │
  │ 2 │ DESCRIPCION_REGLA           │ ReglaEliminacion.descripcion             │
  │ 3 │ CUENTA_FUENTE               │ OperacionReciproca.cuenta.codigo         │
  │ 4 │ CUENTA_DESTINO              │ ReglaEliminacion.cuenta_destino          │
  │ 5 │ CODIGO_ENTIDAD_RECIPROCA    │ EntidadPublicaCGN.codigo_cgn             │
  │ 6 │ NOMBRE_ENTIDAD_RECIPROCA    │ EntidadPublicaCGN.nombre                 │
  │ 7 │ VALOR_REPORTADO             │ OperacionReciproca.valor                 │
  └─────────────────────────────────────────────────────────────────────────────┘

MAPEO CGN2016C01_VARIACIONES_TRIMESTRALES_SIGNIFICATIVAS:
  ┌─────────────────────────────────────────────────────────────────────────────┐
  │ # │ Campo archivo CHIP          │ Fuente en Gesprecon                      │
  ├───┼─────────────────────────────┼──────────────────────────────────────────┤
  │ 1 │ CODIGO_CUENTA               │ CatalogoContable.codigo                  │
  │ 2 │ DESCRIPCION_CUENTA          │ CatalogoContable.denominacion            │
  │ 3 │ SALDO_TRIMESTRE_ANTERIOR    │ LibroMayor.saldo_final (per. anterior)   │
  │ 4 │ SALDO_TRIMESTRE_ACTUAL      │ LibroMayor.saldo_final (per. actual)     │
  │ 5 │ VARIACION_ABSOLUTA          │ calculado: |actual - anterior|           │
  │ 6 │ VARIACION_PORCENTUAL        │ calculado: (actual-anterior)/anterior*100│
  │ 7 │ EXPLICACION                 │ input del usuario (texto libre)          │
  └─────────────────────────────────────────────────────────────────────────────┘

Formato salida: .txt delimitado por \\t, codificación ANSI
"""

from decimal import Decimal
from typing import Dict, List, Tuple, Optional
from datetime import date, timedelta
from django.db.models import Sum, Q

from apps.contabilidad.infrastructure.models.libro_model import LibroMayor
from apps.contabilidad.infrastructure.models.reportes.entidad_reciproca_model import (
    OperacionReciproca,
)
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
from apps.contabilidad.domain.services.exportacion.utils.formato_plano import FormatoPlanoTXT


# ─────────────────────────────────────────────────
# CONSTANTES: Mapeo de nombres de columna CHIP
# ─────────────────────────────────────────────────

# CGN2015_001 — Nombres de columna en el archivo plano
CGN2015_001_COLUMNAS = [
    'CODIGO',                   # col 1 → CatalogoContable.codigo
    'DESCRIPCION',              # col 2 → CatalogoContable.denominacion
    'SALDO_INICIAL',            # col 3 → LibroMayor.saldo_inicial
    'MOVIMIENTO_DEBITO',        # col 4 → LibroMayor.total_debitos
    'MOVIMIENTO_CREDITO',       # col 5 → LibroMayor.total_creditos
    'SALDO_FINAL',              # col 6 → LibroMayor.saldo_final
    'SALDO_FINAL_CORRIENTE',    # col 7 → calculado
    'SALDO_FINAL_NO_CORRIENTE', # col 8 → calculado
]

# CGN2015_002 — Nombres de columna en el archivo plano
CGN2015_002_COLUMNAS = [
    'CODIGO_REGLA',              # col 1 → ReglaEliminacion.codigo_regla
    'DESCRIPCION_REGLA',         # col 2 → ReglaEliminacion.descripcion
    'CUENTA_FUENTE',             # col 3 → OperacionReciproca.cuenta.codigo
    'CUENTA_DESTINO',            # col 4 → ReglaEliminacion.cuenta_destino
    'CODIGO_ENTIDAD_RECIPROCA',  # col 5 → EntidadPublicaCGN.codigo_cgn
    'NOMBRE_ENTIDAD_RECIPROCA',  # col 6 → EntidadPublicaCGN.nombre
    'VALOR_REPORTADO',           # col 7 → OperacionReciproca.valor
]

# CGN2016C01 — Variaciones significativas
CGN2016C01_COLUMNAS = [
    'CODIGO_CUENTA',             # col 1 → CatalogoContable.codigo
    'DESCRIPCION_CUENTA',        # col 2 → CatalogoContable.denominacion
    'SALDO_TRIMESTRE_ANTERIOR',  # col 3 → LibroMayor.saldo_final (anterior)
    'SALDO_TRIMESTRE_ACTUAL',    # col 4 → LibroMayor.saldo_final (actual)
    'VARIACION_ABSOLUTA',        # col 5 → calculado
    'VARIACION_PORCENTUAL',      # col 6 → calculado
    'EXPLICACION',               # col 7 → texto del usuario
]

# Umbrales para variaciones significativas
UMBRAL_PORCENTAJE = Decimal('10.00')          # 10%
UMBRAL_ABSOLUTO = Decimal('500000000.00')     # $500 millones

FMT = FormatoPlanoTXT  # Alias


class ChipICPCService:
    """
    Genera archivos planos .txt para la categoría ICPC del CHIP.
    
    Métodos principales:
    ────────────────────
    generar_saldos_movimientos()    → CGN2015_001 (.txt)
    generar_operaciones_reciprocas() → CGN2015_002 (.txt)
    detectar_variaciones()          → CGN2016C01 (dict para UI)
    generar_variaciones()           → CGN2016C01 (.txt)
    """
    
    # ─── CGN2015_001: SALDOS Y MOVIMIENTOS ───
    
    @staticmethod
    def generar_saldos_movimientos(empresa, periodo: str) -> Dict:
        """
        Genera el archivo CGN2015_001_SALDOS_Y_MOVIMIENTOS_CONVERGENCIA.
        
        Mapeo campo-a-campo:
          LibroMayor.saldo_inicial   → SALDO_INICIAL (col 3)
          LibroMayor.total_debitos   → MOVIMIENTO_DEBITO (col 4)
          LibroMayor.total_creditos  → MOVIMIENTO_CREDITO (col 5)
          LibroMayor.saldo_final     → SALDO_FINAL (col 6)
          (nota: col 7 y 8 requieren separación corriente/no corriente)
        
        Args:
            empresa: instancia de Empresa
            periodo: formato 'YYYY-MM' (ej: '2025-03' para Q1)
        
        Returns:
            dict con keys: 'success', 'archivo', 'nombre_archivo', 'registros_count', 'errores'
        """
        errores = []
        
        # Obtener registros del libro mayor para el período
        registros_mayor = LibroMayor.objects.filter(
            empresa=empresa,
            periodo=periodo,
        ).select_related('cuenta').order_by('cuenta__codigo')
        
        if not registros_mayor.exists():
            return {
                'success': False,
                'archivo': None,
                'nombre_archivo': '',
                'registros_count': 0,
                'errores': [f"No hay registros en LibroMayor para el período {periodo}"]
            }
        
        # Construir registros para archivo plano
        lineas_detalle = []
        
        for registro in registros_mayor:
            # ──────────────────────────────────────────────
            # MAPEO EXACTO: campo DB → columna CHIP
            # ──────────────────────────────────────────────
            codigo = FMT.formatear_texto(
                registro.cuenta.codigo      # → CODIGO (col 1)
            )
            descripcion = FMT.formatear_texto(
                registro.cuenta.denominacion,  # → DESCRIPCION (col 2)
                max_length=200
            )
            saldo_inicial = FMT.formatear_decimal(
                registro.saldo_inicial      # → SALDO_INICIAL (col 3)
            )
            mov_debito = FMT.formatear_decimal(
                registro.total_debitos       # → MOVIMIENTO_DEBITO (col 4)
            )
            mov_credito = FMT.formatear_decimal(
                registro.total_creditos      # → MOVIMIENTO_CREDITO (col 5)
            )
            saldo_final = FMT.formatear_decimal(
                registro.saldo_final         # → SALDO_FINAL (col 6)
            )
            
            # Separación corriente / no corriente
            # Por defecto todo como corriente; se refina con
            # clasificación del plan de cuentas
            saldo_corriente = FMT.formatear_decimal(
                registro.saldo_final         # → SALDO_FINAL_CORRIENTE (col 7)
            )
            saldo_no_corriente = FMT.formatear_decimal(
                Decimal('0.00')              # → SALDO_FINAL_NO_CORRIENTE (col 8)
            )
            
            # Validación: cuadratura de saldos
            _validar_cuadratura(
                registro, errores
            )
            
            lineas_detalle.append([
                codigo,
                descripcion,
                saldo_inicial,
                mov_debito,
                mov_credito,
                saldo_final,
                saldo_corriente,
                saldo_no_corriente,
            ])
        
        # Generar archivo
        archivo_bytes = FMT.generar_archivo(
            cabecera=CGN2015_001_COLUMNAS,
            registros=lineas_detalle,
            incluir_tipo_registro=True,
        )
        
        nombre = f"CGN2015_001_{periodo.replace('-', '')}.txt"
        
        return {
            'success': len(errores) == 0,
            'archivo': archivo_bytes,
            'nombre_archivo': nombre,
            'registros_count': len(lineas_detalle),
            'errores': errores,
        }
    
    # ─── CGN2015_002: OPERACIONES RECÍPROCAS ───
    
    @staticmethod
    def generar_operaciones_reciprocas(empresa, periodo: str) -> Dict:
        """
        Genera el archivo CGN2015_002_OPERACIONES_RECIPROCAS_CONVERGENCIA.
        
        Mapeo campo-a-campo:
          ReglaEliminacion.codigo_regla  → CODIGO_REGLA (col 1)
          ReglaEliminacion.descripcion   → DESCRIPCION_REGLA (col 2)
          OperacionReciproca.cuenta.codigo → CUENTA_FUENTE (col 3)
          ReglaEliminacion.cuenta_destino → CUENTA_DESTINO (col 4)
          EntidadPublicaCGN.codigo_cgn   → CODIGO_ENTIDAD_RECIPROCA (col 5)
          EntidadPublicaCGN.nombre       → NOMBRE_ENTIDAD_RECIPROCA (col 6)
          OperacionReciproca.valor       → VALOR_REPORTADO (col 7)
        
        Args:
            empresa: instancia de Empresa
            periodo: formato 'YYYY-MM'
        
        Returns:
            dict con keys: 'success', 'archivo', 'nombre_archivo', 'registros_count'
        """
        operaciones = OperacionReciproca.objects.filter(
            empresa=empresa,
            periodo=periodo,
        ).select_related(
            'regla',
            'regla__cuenta_fuente',
            'cuenta',
            'entidad_reciproca',
        ).order_by('regla__codigo_regla')
        
        lineas_detalle = []
        
        for op in operaciones:
            # ──────────────────────────────────────────────
            # MAPEO EXACTO: campo DB → columna CHIP
            # ──────────────────────────────────────────────
            lineas_detalle.append([
                FMT.formatear_texto(op.regla.codigo_regla),           # → CODIGO_REGLA (col 1)
                FMT.formatear_texto(op.regla.descripcion, 200),       # → DESCRIPCION_REGLA (col 2)
                FMT.formatear_texto(op.cuenta.codigo),                # → CUENTA_FUENTE (col 3)
                FMT.formatear_texto(op.regla.cuenta_destino),         # → CUENTA_DESTINO (col 4)
                FMT.formatear_texto(op.entidad_reciproca.codigo_cgn), # → CODIGO_ENTIDAD_RECIPROCA (col 5)
                FMT.formatear_texto(op.entidad_reciproca.nombre, 200),# → NOMBRE_ENTIDAD_RECIPROCA (col 6)
                FMT.formatear_decimal(op.valor),                       # → VALOR_REPORTADO (col 7)
            ])
        
        archivo_bytes = FMT.generar_archivo(
            cabecera=CGN2015_002_COLUMNAS,
            registros=lineas_detalle,
            incluir_tipo_registro=True,
        )
        
        nombre = f"CGN2015_002_{periodo.replace('-', '')}.txt"
        
        return {
            'success': True,
            'archivo': archivo_bytes,
            'nombre_archivo': nombre,
            'registros_count': len(lineas_detalle),
        }
    
    # ─── CGN2016C01: VARIACIONES SIGNIFICATIVAS ───
    
    @staticmethod
    def detectar_variaciones(
        empresa,
        periodo_actual: str,
        periodo_anterior: str,
    ) -> List[Dict]:
        """
        Detecta variaciones significativas entre dos períodos.
        
        Criterios de detección (automáticos):
          - |variación %| > 10%  (UMBRAL_PORCENTAJE)
          - |variación $| > $500M (UMBRAL_ABSOLUTO)
        
        Mapeo interno:
          LibroMayor(periodo=periodo_anterior).saldo_final → SALDO_TRIMESTRE_ANTERIOR
          LibroMayor(periodo=periodo_actual).saldo_final   → SALDO_TRIMESTRE_ACTUAL
        
        Returns:
            Lista de dicts con las cuentas que tienen variaciones significativas
        """
        # Obtener saldos de ambos períodos
        saldos_anterior = {
            r.cuenta_id: r
            for r in LibroMayor.objects.filter(
                empresa=empresa,
                periodo=periodo_anterior,
            ).select_related('cuenta')
        }
        
        saldos_actual = {
            r.cuenta_id: r
            for r in LibroMayor.objects.filter(
                empresa=empresa,
                periodo=periodo_actual,
            ).select_related('cuenta')
        }
        
        variaciones = []
        
        # Comparar todos los períodos
        todas_cuentas = set(saldos_anterior.keys()) | set(saldos_actual.keys())
        
        for cuenta_id in todas_cuentas:
            reg_ant = saldos_anterior.get(cuenta_id)
            reg_act = saldos_actual.get(cuenta_id)
            
            saldo_anterior = reg_ant.saldo_final if reg_ant else Decimal('0.00')
            saldo_actual = reg_act.saldo_final if reg_act else Decimal('0.00')
            
            variacion_abs = abs(saldo_actual - saldo_anterior)
            
            # Calcular variación porcentual
            if saldo_anterior != 0:
                variacion_pct = ((saldo_actual - saldo_anterior) / abs(saldo_anterior)) * 100
            else:
                variacion_pct = Decimal('100.00') if saldo_actual != 0 else Decimal('0.00')
            
            # Verificar si es significativa
            es_significativa = (
                abs(variacion_pct) > UMBRAL_PORCENTAJE
                or variacion_abs > UMBRAL_ABSOLUTO
            )
            
            if es_significativa:
                cuenta = reg_act.cuenta if reg_act else reg_ant.cuenta
                variaciones.append({
                    'cuenta_id': cuenta_id,
                    'codigo_cuenta': cuenta.codigo,                  # → CODIGO_CUENTA (col 1)
                    'descripcion_cuenta': cuenta.denominacion,       # → DESCRIPCION_CUENTA (col 2)
                    'saldo_trimestre_anterior': saldo_anterior,      # → SALDO_TRIMESTRE_ANTERIOR (col 3)
                    'saldo_trimestre_actual': saldo_actual,          # → SALDO_TRIMESTRE_ACTUAL (col 4)
                    'variacion_absoluta': variacion_abs,             # → VARIACION_ABSOLUTA (col 5)
                    'variacion_porcentual': variacion_pct,           # → VARIACION_PORCENTUAL (col 6)
                    'explicacion': '',                               # → EXPLICACION (col 7, del usuario)
                })
        
        return sorted(variaciones, key=lambda v: v['variacion_absoluta'], reverse=True)
    
    @staticmethod
    def generar_variaciones(
        empresa,
        variaciones_con_explicacion: List[Dict],
    ) -> Dict:
        """
        Genera el archivo CGN2016C01 con las variaciones que ya incluyen explicación.
        
        Args:
            variaciones_con_explicacion: lista de dicts retornados por detectar_variaciones(),
                                         con el campo 'explicacion' completado por el usuario
        
        Returns:
            dict con 'archivo', 'nombre_archivo'
        """
        lineas_detalle = []
        
        for v in variaciones_con_explicacion:
            lineas_detalle.append([
                FMT.formatear_texto(v['codigo_cuenta']),        # → CODIGO_CUENTA (col 1)
                FMT.formatear_texto(v['descripcion_cuenta'], 200),# → DESCRIPCION_CUENTA (col 2)
                FMT.formatear_decimal(v['saldo_trimestre_anterior']),# → SALDO_TRIM_ANT (col 3)
                FMT.formatear_decimal(v['saldo_trimestre_actual']), # → SALDO_TRIM_ACT (col 4)
                FMT.formatear_decimal(v['variacion_absoluta']),   # → VARIACION_ABSOLUTA (col 5)
                FMT.formatear_decimal(v['variacion_porcentual']), # → VARIACION_PORCENTUAL (col 6)
                FMT.formatear_texto(v.get('explicacion', ''), 500),# → EXPLICACION (col 7)
            ])
        
        archivo_bytes = FMT.generar_archivo(
            cabecera=CGN2016C01_COLUMNAS,
            registros=lineas_detalle,
            incluir_tipo_registro=True,
        )
        
        return {
            'success': True,
            'archivo': archivo_bytes,
            'nombre_archivo': 'CGN2016C01_VARIACIONES.txt',
            'registros_count': len(lineas_detalle),
        }


def _validar_cuadratura(registro, errores: list):
    """
    Valida que los saldos cuadren según la naturaleza de la cuenta.
    
    DEBITO:  saldo_final = saldo_inicial + total_debitos - total_creditos
    CREDITO: saldo_final = saldo_inicial - total_debitos + total_creditos
    """
    si = registro.saldo_inicial or Decimal('0.00')
    td = registro.total_debitos or Decimal('0.00')
    tc = registro.total_creditos or Decimal('0.00')
    sf = registro.saldo_final or Decimal('0.00')
    
    if registro.cuenta.naturaleza == 'DEBITO':
        esperado = si + td - tc
    else:
        esperado = si - td + tc
    
    if sf != esperado:
        errores.append(
            f"Descuadre en {registro.cuenta.codigo}: "
            f"saldo_final={sf} ≠ esperado={esperado} "
            f"(SI={si} D={td} C={tc})"
        )
