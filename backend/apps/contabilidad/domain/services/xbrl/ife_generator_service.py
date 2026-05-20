"""
IFEGeneratorService — genera ZIP IFE Trimestral para SUI/XBRL Express.

Diferencias con R414 anual:
  - Corte trimestral: Q1=31mar, Q2=30jun, Q3=30sep, Q4=31dic
  - Saldos YTD (acumulados desde 1-enero)
  - Plantilla IFE 8 hojas (vs 40 R414)
  - Solo reglas con taxonomia='IFE'
  - Nombre archivo: IFE_{Trimestre}_ID{NIT}_{fecha}.zip
"""
import io
import logging
import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Dict, Optional

import openpyxl

from apps.contabilidad.infrastructure.models.taxonomia_model import (
    ReglaMapeoPUC,
    MapeoPersonalizadoEmpresa,
)
from apps.contabilidad.domain.services.xbrl.puc_utils import (
    obtener_saldos_puc_ytd,
    sum_puc_prefijos,
)
from apps.contabilidad.domain.services.xbrl.mapeos_ife import (
    COLUMNAS_ESF_IFE,
    COLUMNAS_ER_IFE,
    NOMBRE_TRIMESTRE,
    MES_CORTE_TRIMESTRE,
)

logger = logging.getLogger(__name__)

# ─── Rutas plantillas oficiales IFE ──────────────────────────────────────────

_TEMPLATES_DIR = Path(__file__).parent.parent.parent.parent / 'templates' / 'xbrl'
_IFE_DIR = _TEMPLATES_DIR / 'ife'

IFE_XLSX  = _IFE_DIR / 'IFE_SegundoTrimestre_ID20037_2025-06-30.xlsx'
IFE_XBRLT = _IFE_DIR / 'IFE_SegundoTrimestre_ID20037_2025-06-30.xbrlt'
IFE_XML   = _IFE_DIR / 'IFE_SegundoTrimestre_ID20037_2025-06-30.xml'
IFE_XBRL  = _IFE_DIR / 'IFE_SegundoTrimestre_ID20037_2025-06-30.xbrl'

# Columnas de total por hoja (donde escribimos si no hay distribución por servicio)
_COL_TOTAL_ESF = COLUMNAS_ESF_IFE['total']   # 'Q'
_COL_TOTAL_ER  = COLUMNAS_ER_IFE['total']    # 'M'


class IFEGeneratorService:
    """Genera ZIP IFE Trimestral compatible con XBRL Express SUI."""

    @staticmethod
    def generar_ife(
        empresa,
        vigencia: int,
        trimestre: int,
    ) -> Dict:
        """
        Genera ZIP IFE para el trimestre indicado.

        Args:
            empresa:    Instancia Empresa (es_eice=True)
            vigencia:   Año fiscal
            trimestre:  1 | 2 | 3 | 4
        Returns:
            {success, zip_bytes, nombre_archivo, metadata} o {success:False, message}
        """
        if not getattr(empresa, 'es_eice', False):
            return {'success': False, 'message': 'IFE es exclusivo para EICE.'}

        if trimestre not in (1, 2, 3, 4):
            return {'success': False, 'message': 'Trimestre debe ser 1, 2, 3 o 4.'}

        for plantilla in (IFE_XLSX, IFE_XBRLT, IFE_XML, IFE_XBRL):
            if not plantilla.exists():
                return {
                    'success': False,
                    'message': f'Plantilla IFE no encontrada: {plantilla.name}.'
                }

        mes, dia = MES_CORTE_TRIMESTRE[trimestre]
        fecha_corte = date(vigencia, mes, dia)
        nombre_trim = NOMBRE_TRIMESTRE[trimestre]

        logger.info(f"📊 XBRL IFE — empresa={empresa.nombre}, {nombre_trim} {vigencia}")

        # 1. Saldos YTD del LibroMayor
        saldos_puc = obtener_saldos_puc_ytd(empresa, vigencia, trimestre)
        if not saldos_puc:
            return {
                'success': False,
                'message': f'Sin datos en Libro Mayor para {vigencia} Q{trimestre}.'
            }

        logger.info(f"  Cuentas PUC con saldo YTD: {len(saldos_puc)}")

        # 2. Reglas IFE + personalizaciones
        reglas = ReglaMapeoPUC.objects.filter(
            taxonomia='IFE',
            es_activo=True,
        ).order_by('hoja', 'fila')

        personalizaciones = {
            p.regla_id: p
            for p in MapeoPersonalizadoEmpresa.objects.filter(
                empresa=empresa,
                regla__taxonomia='IFE',
                activo=True,
            ).select_related('regla')
        }

        # 3. Cargar plantilla Excel IFE
        wb = openpyxl.load_workbook(IFE_XLSX)

        # 4. Llenar Hoja1 con metadatos
        IFEGeneratorService._llenar_hoja1(wb, empresa, vigencia, trimestre, fecha_corte)

        # 5. Aplicar reglas a cada hoja
        reglas_aplicadas = 0
        for regla in reglas:
            puc_prefijos = list(regla.puc_prefijos)
            puc_excluir  = list(regla.puc_excluir)
            usar_abs     = regla.usar_abs

            if regla.id in personalizaciones:
                p = personalizaciones[regla.id]
                puc_prefijos += p.puc_adicionales
                puc_excluir  += p.puc_excluir_extra

            valor = sum_puc_prefijos(saldos_puc, puc_prefijos, puc_excluir, usar_abs)

            # Columna según hoja
            if regla.hoja == 'Hoja3':
                col = _COL_TOTAL_ESF
            elif regla.hoja == 'Hoja4':
                col = _COL_TOTAL_ER
            else:
                continue

            IFEGeneratorService._escribir_celda(wb, regla.hoja, regla.fila, col, valor)
            reglas_aplicadas += 1

        logger.info(f"  Reglas IFE aplicadas: {reglas_aplicadas}")

        # 6. Serializar Excel en memoria
        xlsx_buffer = io.BytesIO()
        wb.save(xlsx_buffer)
        xlsx_bytes = xlsx_buffer.getvalue()

        # 7. Nombre de archivo con NIT real
        nit_clean = empresa.nit.replace('-', '').replace(' ', '')
        fecha_str = fecha_corte.strftime('%Y-%m-%d')
        prefix = f"IFE_{nombre_trim}_ID{nit_clean}_{fecha_str}"

        # 8. Empaquetar ZIP
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"{prefix}.xlsx", xlsx_bytes)
            zf.write(str(IFE_XBRLT), f"{prefix}.xbrlt")
            zf.write(str(IFE_XML),   f"{prefix}.xml")
            zf.write(str(IFE_XBRL),  f"{prefix}.xbrl")

        logger.info(f"  ZIP IFE generado: {prefix}.zip")

        return {
            'success': True,
            'zip_bytes': zip_buffer.getvalue(),
            'nombre_archivo': f"{prefix}.zip",
            'metadata': {
                'empresa': empresa.nombre,
                'nit': empresa.nit,
                'vigencia': vigencia,
                'trimestre': trimestre,
                'nombre_trimestre': nombre_trim,
                'fecha_corte': fecha_corte.isoformat(),
                'reglas_aplicadas': reglas_aplicadas,
                'cuentas_procesadas': len(saldos_puc),
            }
        }

    @staticmethod
    def _llenar_hoja1(
        wb: openpyxl.Workbook,
        empresa,
        vigencia: int,
        trimestre: int,
        fecha_corte: date,
    ) -> None:
        """Personaliza Hoja1 con datos de empresa y trimestre."""
        if 'Hoja1' not in wb.sheetnames:
            return
        ws = wb['Hoja1']

        _safe_write(ws, 'F5',  empresa.nombre)
        _safe_write(ws, 'F6',  empresa.nit)
        _safe_write(ws, 'F10', fecha_corte.strftime('%Y-%m-%d'))
        _safe_write(ws, 'F11', str(vigencia))
        _safe_write(ws, 'F12', f"Q{trimestre}")

    @staticmethod
    def _escribir_celda(
        wb: openpyxl.Workbook,
        nombre_hoja: str,
        fila: int,
        columna: str,
        valor: Decimal,
    ) -> None:
        """Escribe valor entero preservando formato de la celda."""
        if nombre_hoja not in wb.sheetnames:
            return

        ws = wb[nombre_hoja]
        celda = ws[f"{columna}{fila}"]
        numero_formato = celda.number_format
        celda.value = int(valor)
        if numero_formato:
            celda.number_format = numero_formato


def _safe_write(ws, celda_ref: str, valor) -> None:
    """Escribe celda sin romper si referencia no existe."""
    try:
        ws[celda_ref] = valor
    except Exception:
        pass
