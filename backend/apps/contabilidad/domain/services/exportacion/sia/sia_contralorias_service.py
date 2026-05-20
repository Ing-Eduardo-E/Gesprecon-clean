"""
Servicio: Exportación SIA Contralorías
Formularios: F01, F02A, F02B, F03, F06A

Destino: SIA Contralorías (Contraloría General de la República)
Formato: CSV (coma como delimitador), UTF-8
Nomenclatura: formato_aaaamm_ididid.csv

═════════════════════════════════════════════════════════════
MAPEO F01 — CATÁLOGO DE CUENTAS / BALANCE:
═════════════════════════════════════════════════════════════
  ┌──────────────────────────────────┬────────────────────────────────────┐
  │ Campo CSV SIA (F01)              │ Fuente en Gesprecon               │
  ├──────────────────────────────────┼────────────────────────────────────┤
  │ CONCEPTO                         │ CatalogoContable.codigo            │
  │ NOMBRE_CONCEPTO                  │ CatalogoContable.denominacion      │
  │ SALDO_ANTERIOR                   │ LibroMayor.saldo_inicial           │
  │ DEBITOS_PERIODO                  │ LibroMayor.total_debitos           │
  │ CREDITOS_PERIODO                 │ LibroMayor.total_creditos          │
  │ SALDO_ACTUAL                     │ LibroMayor.saldo_final             │
  └──────────────────────────────────┴────────────────────────────────────┘
  Tipo datos: CONCEPTO=T, NOMBRE=T, SALDOS=D (4 decimales)

═════════════════════════════════════════════════════════════
MAPEO F02A — RESUMEN CAJA MENOR:
═════════════════════════════════════════════════════════════
  ┌──────────────────────────────────┬────────────────────────────────────┐
  │ Campo CSV SIA (F02A)             │ Fuente en Gesprecon               │
  ├──────────────────────────────────┼────────────────────────────────────┤
  │ NUMERO_RESOLUCION                │ LibroAuxiliarCaja.numero_acto      │
  │ FECHA_RESOLUCION                 │ LibroAuxiliarCaja.fecha_acto       │
  │ CUANTIA_AUTORIZADA               │ LibroAuxiliarCaja.valor_maximo     │
  │ RESPONSABLE                      │ LibroAuxiliarCaja.responsable      │
  │ NUMERO_LEGALIZACIONES            │ Count(legalizaciones del período)  │
  │ TOTAL_GASTADO                    │ Sum(gastos legalizados)            │
  └──────────────────────────────────┴────────────────────────────────────┘
  Tipo datos: CUANTIA=D, FECHA=F

═════════════════════════════════════════════════════════════
MAPEO F03 — CUENTAS BANCARIAS:
═════════════════════════════════════════════════════════════
  ┌──────────────────────────────────┬────────────────────────────────────┐
  │ Campo CSV SIA (F03)              │ Fuente en Gesprecon               │
  ├──────────────────────────────────┼────────────────────────────────────┤
  │ NUMERO_CUENTA                    │ LibroAuxiliarBancos.numero_cuenta  │
  │ ENTIDAD_FINANCIERA               │ LibroAuxiliarBancos.banco          │
  │ TIPO_CUENTA                      │ 'CORRIENTE' / 'AHORROS'           │
  │ SALDO_EXTRACTO                   │ LibroAuxiliarBancos.saldo_extracto │
  │ SALDO_LIBROS                     │ LibroAuxiliarBancos.saldo_libros   │
  │ DIFERENCIA                       │ calculado: extracto - libros       │
  └──────────────────────────────────┴────────────────────────────────────┘
  Tipo datos: SALDOS=D, TIPO=T

═════════════════════════════════════════════════════════════
MAPEO F06A — RELACIÓN DE INGRESOS:
═════════════════════════════════════════════════════════════
  ┌──────────────────────────────────┬────────────────────────────────────┐
  │ Campo CSV SIA (F06A)             │ Fuente en Gesprecon               │
  ├──────────────────────────────────┼────────────────────────────────────┤
  │ CONCEPTO_INGRESO                 │ CatalogoContable.codigo (clase 4)  │
  │ NOMBRE_CONCEPTO                  │ CatalogoContable.denominacion      │
  │ VALOR_PRESUPUESTADO              │ RubroPresupuestal.apropiacion_def  │
  │ VALOR_RECAUDADO                  │ LibroMayor.total_creditos (clase4) │
  │ PARTICIPACION_PORCENTUAL         │ calculado: recaudado / total * 100 │
  └──────────────────────────────────┴────────────────────────────────────┘
  Tipo datos: CONCEPTO=G, VALORES=D, PART=J
"""

from decimal import Decimal
from apps.comun.utils.money import m2
from typing import Dict, List, Optional
from datetime import date

from django.db.models import Sum, Q

from apps.contabilidad.infrastructure.models.libro_model import (
    LibroMayor,
    LibroAuxiliarBancos,
)
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
from apps.contabilidad.domain.services.exportacion.utils.formato_csv import FormatoCSV


FMT = FormatoCSV


class SIAContraloriaService:
    """
    Genera archivos CSV para la plataforma SIA Contralorías.
    
    Métodos principales:
    ────────────────────
    generar_f01()   → F01 Balance / Catálogo de Cuentas (.csv)
    generar_f03()   → F03 Cuentas Bancarias (.csv)
    generar_f06a()  → F06A Relación de Ingresos (.csv)
    """
    
    # ─── F01: CATÁLOGO DE CUENTAS / BALANCE ───
    
    @staticmethod
    def generar_f01(empresa, vigencia: int) -> Dict:
        """
        Genera el F01 — Catálogo de Cuentas / Balance.
        
        Mapeo campo-a-campo:
          CatalogoContable.codigo       → CONCEPTO
          CatalogoContable.denominacion → NOMBRE_CONCEPTO
          LibroMayor.saldo_inicial      → SALDO_ANTERIOR (tipo D)
          LibroMayor.total_debitos      → DEBITOS_PERIODO (tipo D)
          LibroMayor.total_creditos     → CREDITOS_PERIODO (tipo D)
          LibroMayor.saldo_final        → SALDO_ACTUAL (tipo D)
        """
        # Último período del año
        periodo = f"{vigencia}-12"
        
        registros_mayor = LibroMayor.objects.filter(
            empresa=empresa,
            periodo=periodo,
        ).select_related('cuenta').order_by('cuenta__codigo')
        
        encabezados = [
            'CONCEPTO',            # CatalogoContable.codigo
            'NOMBRE_CONCEPTO',     # CatalogoContable.denominacion
            'SALDO_ANTERIOR',      # LibroMayor.saldo_inicial
            'DEBITOS_PERIODO',     # LibroMayor.total_debitos
            'CREDITOS_PERIODO',    # LibroMayor.total_creditos
            'SALDO_ACTUAL',        # LibroMayor.saldo_final
        ]
        
        registros_csv = []
        
        for reg in registros_mayor:
            registros_csv.append([
                FMT.formatear_tipo_t(reg.cuenta.codigo),          # → CONCEPTO
                FMT.formatear_tipo_t(reg.cuenta.denominacion),    # → NOMBRE_CONCEPTO
                FMT.formatear_tipo_d(reg.saldo_inicial),          # → SALDO_ANTERIOR
                FMT.formatear_tipo_d(reg.total_debitos),          # → DEBITOS_PERIODO
                FMT.formatear_tipo_d(reg.total_creditos),         # → CREDITOS_PERIODO
                FMT.formatear_tipo_d(reg.saldo_final),            # → SALDO_ACTUAL
            ])
        
        contenido = FMT.generar_archivo(encabezados, registros_csv)
        nombre = FMT.generar_nombre_archivo('F01', vigencia, 12)
        
        return {
            'success': True,
            'archivo': contenido,
            'nombre_archivo': nombre,
            'registros_count': len(registros_csv),
            'valido_tamano': FMT.validar_tamano(contenido),
        }
    
    # ─── F03: CUENTAS BANCARIAS ───
    
    @staticmethod
    def generar_f03(empresa, vigencia: int, mes: int = 12) -> Dict:
        """
        Genera el F03 — Cuentas Bancarias.
        
        Mapeo campo-a-campo:
          LibroAuxiliarBancos.numero_cuenta  → NUMERO_CUENTA
          LibroAuxiliarBancos.banco          → ENTIDAD_FINANCIERA
          (derivado de tipo)                 → TIPO_CUENTA
          LibroAuxiliarBancos.saldo_extracto → SALDO_EXTRACTO
          LibroAuxiliarBancos.saldo_libros   → SALDO_LIBROS
          calculado                          → DIFERENCIA
        """
        periodo = f"{vigencia}-{mes:02d}"
        
        cuentas_bancarias = LibroAuxiliarBancos.objects.filter(
            empresa=empresa,
            periodo=periodo,
        ).order_by('numero_cuenta')
        
        encabezados = [
            'NUMERO_CUENTA',       # LibroAuxiliarBancos.numero_cuenta
            'ENTIDAD_FINANCIERA',  # LibroAuxiliarBancos.banco
            'TIPO_CUENTA',         # 'CORRIENTE' / 'AHORROS'
            'SALDO_EXTRACTO',      # LibroAuxiliarBancos.saldo_extracto (tipo D)
            'SALDO_LIBROS',        # LibroAuxiliarBancos.saldo_libros (tipo D)
            'DIFERENCIA',          # calculado (tipo D)
        ]
        
        registros_csv = []
        
        for cb in cuentas_bancarias:
            saldo_ext = cb.saldo_extracto or Decimal('0.00')
            saldo_lib = cb.saldo_libros or Decimal('0.00')
            diferencia = saldo_ext - saldo_lib
            
            tipo_cuenta = getattr(cb, 'tipo_cuenta', 'CORRIENTE')
            
            registros_csv.append([
                FMT.formatear_tipo_t(cb.numero_cuenta),          # → NUMERO_CUENTA
                FMT.formatear_tipo_t(cb.banco),                  # → ENTIDAD_FINANCIERA
                FMT.formatear_tipo_t(tipo_cuenta),               # → TIPO_CUENTA
                FMT.formatear_tipo_d(saldo_ext),                 # → SALDO_EXTRACTO
                FMT.formatear_tipo_d(saldo_lib),                 # → SALDO_LIBROS
                FMT.formatear_tipo_d(diferencia),                # → DIFERENCIA
            ])
        
        contenido = FMT.generar_archivo(encabezados, registros_csv)
        nombre = FMT.generar_nombre_archivo('F03', vigencia, mes)
        
        return {
            'success': True,
            'archivo': contenido,
            'nombre_archivo': nombre,
            'registros_count': len(registros_csv),
            'valido_tamano': FMT.validar_tamano(contenido),
        }
    
    # ─── F06A: RELACIÓN DE INGRESOS ───
    
    @staticmethod
    def generar_f06a(empresa, vigencia: int) -> Dict:
        """
        Genera el F06A — Relación de Ingresos.
        
        Mapeo:
          CatalogoContable.codigo (clase 4) → CONCEPTO_INGRESO
          CatalogoContable.denominacion     → NOMBRE_CONCEPTO
          RubroPresupuestal.apropiacion_def  → VALOR_PRESUPUESTADO (pendiente mapeo cruzado)
          LibroMayor.total_creditos (clase4) → VALOR_RECAUDADO
          calculado                         → PARTICIPACION_PORCENTUAL
        """
        periodo = f"{vigencia}-12"
        
        # Filtrar solo cuentas clase 4 (Ingresos)
        registros_ingresos = LibroMayor.objects.filter(
            empresa=empresa,
            periodo=periodo,
            cuenta__clase_contable=4,
        ).select_related('cuenta').order_by('cuenta__codigo')
        
        # Calcular total general de ingresos para calcular participación
        total_recaudado = registros_ingresos.aggregate(
            total=Sum('total_creditos')
        )['total'] or Decimal('0.00')
        
        encabezados = [
            'CONCEPTO_INGRESO',          # CatalogoContable.codigo (clase 4)
            'NOMBRE_CONCEPTO',           # CatalogoContable.denominacion
            'VALOR_PRESUPUESTADO',       # Pendiente cruce con presupuestal
            'VALOR_RECAUDADO',           # LibroMayor.total_creditos
            'PARTICIPACION_PORCENTUAL',  # calculado (tipo J)
        ]
        
        registros_csv = []
        
        for reg in registros_ingresos:
            recaudado = reg.total_creditos or Decimal('0.00')
            
            if total_recaudado > 0:
                participacion = (recaudado / total_recaudado) * Decimal('100.0000')
            else:
                participacion = Decimal('0.0000')
            
            registros_csv.append([
                FMT.formatear_tipo_g(reg.cuenta.codigo),      # → CONCEPTO_INGRESO
                FMT.formatear_tipo_t(reg.cuenta.denominacion), # → NOMBRE_CONCEPTO
                FMT.formatear_tipo_d(Decimal('0.00')),         # → VALOR_PRESUPUESTADO (TODO: cruzar)
                FMT.formatear_tipo_d(recaudado),               # → VALOR_RECAUDADO
                FMT.formatear_tipo_j(participacion),           # → PARTICIPACION_PORCENTUAL
            ])
        
        contenido = FMT.generar_archivo(encabezados, registros_csv)
        nombre = FMT.generar_nombre_archivo('F06A', vigencia, 12)
        
        return {
            'success': True,
            'archivo': contenido,
            'nombre_archivo': nombre,
            'registros_count': len(registros_csv),
            'valido_tamano': FMT.validar_tamano(contenido),
            'total_recaudado': m2(total_recaudado),
        }
