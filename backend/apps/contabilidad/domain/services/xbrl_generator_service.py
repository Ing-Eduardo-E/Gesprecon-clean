"""
XBRLGeneratorService — genera paquete ZIP para SUI/XBRL Express.

Flujo (portado de xbrl-generator):
  1. Obtener saldos del LibroMayor indexados por código PUC
  2. Para cada ReglaMapeoPUC, calcular valor con sum_puc_prefijos()
  3. Llenar celdas del Excel oficial SSPD (hoja + fila + columna de total)
  4. Personalizar Hoja1 con datos de la empresa
  5. Empaquetar xlsx + xbrlt + xml + xbrl en ZIP
  6. Devolver ZIP listo para descarga

El ZIP resultante se carga en XBRL Express, que genera el XBRL final
certificable en la plataforma SUI de la SSPD.

Solo disponible para empresas con empresa.es_eice = True.
"""
import io
import logging
import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional

import openpyxl

from apps.contabilidad.infrastructure.models.taxonomia_model import (
    ReglaMapeoPUC,
    MapeoPersonalizadoEmpresa,
)
from apps.contabilidad.domain.services.xbrl.puc_utils import (
    obtener_saldos_puc,
    sum_puc_prefijos,
)
from apps.contabilidad.domain.services.xbrl.mapeos_r414 import (
    COLUMNAS_ESF,
    COLUMNAS_ER,
    FC01_HOJAS,
)

logger = logging.getLogger(__name__)

# ─── Rutas a las plantillas oficiales SSPD ───────────────────────────────────

_TEMPLATES_DIR = Path(__file__).parent.parent.parent / 'templates' / 'xbrl'
_R414_DIR = _TEMPLATES_DIR / 'r414'

R414_XLSX  = _R414_DIR / 'R414Ind_ID20037_2024-12-31.xlsx'
R414_XBRLT = _R414_DIR / 'R414Ind_ID20037_2024-12-31.xbrlt'
R414_XML   = _R414_DIR / 'R414Ind_ID20037_2024-12-31.xml'
R414_XBRL  = _R414_DIR / 'R414Ind_ID20037_2024-12-31.xbrl'

# Hojas que usan columnas de servicio (distribución por servicio)
_HOJAS_CON_SERVICIOS_ESF = {'Hoja2'}
_HOJAS_CON_SERVICIOS_ER  = {'Hoja3'}
_HOJAS_FC01 = {'Hoja16', 'Hoja17', 'Hoja18', 'Hoja22'}

# Columna de total (sin distribución por servicio)
_COL_TOTAL_ESF = COLUMNAS_ESF['total']   # 'P'
_COL_TOTAL_ER  = COLUMNAS_ER['total']    # 'L'
_COL_GASTOS_FC01 = 'E'


class XBRLGeneratorService:
    """
    Genera paquete ZIP R414 compatible con XBRL Express de la SSPD.
    """

    @staticmethod
    def generar_sui_r414(
        empresa,
        vigencia: int,
        servicios_activos: Optional[List[str]] = None,
    ) -> Dict:
        """
        Genera el ZIP R414 para la vigencia indicada.

        Args:
            empresa:          Instancia de Empresa (debe tener es_eice=True)
            vigencia:         Año fiscal (ej: 2024)
            servicios_activos: Lista de servicios para distribución por columna
                              (ej: ['acueducto', 'alcantarillado', 'aseo'])
                              Si None, solo se llena la columna de total.
        Returns:
            {
              'success': True,
              'zip_bytes': bytes,
              'nombre_archivo': str,
              'metadata': { empresa, nit, vigencia, reglas_aplicadas, cuentas_procesadas }
            }
            o
            { 'success': False, 'message': str }
        """
        if not getattr(empresa, 'es_eice', False):
            return {'success': False, 'message': 'Este reporte es exclusivo para EICE.'}

        for plantilla in (R414_XLSX, R414_XBRLT, R414_XML, R414_XBRL):
            if not plantilla.exists():
                return {
                    'success': False,
                    'message': f'Plantilla no encontrada: {plantilla.name}. '
                               'Verificar que las plantillas SSPD estén en templates/xbrl/r414/'
                }

        servicios_activos = servicios_activos or []

        logger.info(f"📊 XBRL R414 — empresa={empresa.nombre}, vigencia={vigencia}")

        # 1. Saldos del LibroMayor indexados por código PUC
        saldos_puc = obtener_saldos_puc(empresa, vigencia)
        if not saldos_puc:
            return {
                'success': False,
                'message': f'No hay datos en el Libro Mayor para la vigencia {vigencia}.'
            }

        logger.info(f"  Cuentas PUC con saldo: {len(saldos_puc)}")

        # 2. Reglas de mapeo activas + personalizaciones de la empresa
        reglas = ReglaMapeoPUC.objects.filter(
            taxonomia='R414',
            es_activo=True,
        ).order_by('hoja', 'fila')

        personalizaciones = {
            p.regla_id: p
            for p in MapeoPersonalizadoEmpresa.objects.filter(
                empresa=empresa,
                regla__taxonomia='R414',
                activo=True,
            ).select_related('regla')
        }

        # 3. Cargar plantilla Excel oficial
        wb = openpyxl.load_workbook(R414_XLSX)

        # 4. Llenar Hoja1 con metadatos de la empresa
        XBRLGeneratorService._llenar_hoja1(wb, empresa, vigencia)

        # 5. Llenar celdas de cada hoja según las reglas
        reglas_aplicadas = 0
        for regla in reglas:
            # Aplicar personalizaciones de la empresa si existen
            puc_prefijos = list(regla.puc_prefijos)
            puc_excluir  = list(regla.puc_excluir)
            usar_abs     = regla.usar_abs

            if regla.id in personalizaciones:
                p = personalizaciones[regla.id]
                puc_prefijos += p.puc_adicionales
                puc_excluir  += p.puc_excluir_extra

            valor = sum_puc_prefijos(saldos_puc, puc_prefijos, puc_excluir, usar_abs)

            # Determinar columna según la hoja
            if regla.hoja in _HOJAS_CON_SERVICIOS_ESF:
                col = _COL_TOTAL_ESF
            elif regla.hoja in _HOJAS_CON_SERVICIOS_ER:
                col = _COL_TOTAL_ER
            elif regla.hoja in _HOJAS_FC01:
                col = _COL_GASTOS_FC01
            else:
                continue

            XBRLGeneratorService._escribir_celda(wb, regla.hoja, regla.fila, col, valor)
            reglas_aplicadas += 1

        logger.info(f"  Reglas aplicadas: {reglas_aplicadas}")

        # 6. Serializar Excel modificado en memoria
        xlsx_buffer = io.BytesIO()
        wb.save(xlsx_buffer)
        xlsx_bytes = xlsx_buffer.getvalue()

        # 7. Armar nombre de archivo con NIT real de la empresa
        nit_clean = empresa.nit.replace('-', '').replace(' ', '')
        fecha_str = date(vigencia, 12, 31).strftime('%Y-%m-%d')
        prefix = f"R414Ind_ID{nit_clean}_{fecha_str}"

        # 8. Empaquetar los 4 archivos en ZIP
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"{prefix}.xlsx", xlsx_bytes)
            zf.write(str(R414_XBRLT), f"{prefix}.xbrlt")
            zf.write(str(R414_XML),   f"{prefix}.xml")
            zf.write(str(R414_XBRL),  f"{prefix}.xbrl")

        logger.info(f"  ZIP generado: {prefix}.zip")

        return {
            'success': True,
            'zip_bytes': zip_buffer.getvalue(),
            'nombre_archivo': f"{prefix}.zip",
            'metadata': {
                'empresa': empresa.nombre,
                'nit': empresa.nit,
                'vigencia': vigencia,
                'reglas_aplicadas': reglas_aplicadas,
                'cuentas_procesadas': len(saldos_puc),
            }
        }

    @staticmethod
    def _llenar_hoja1(wb: openpyxl.Workbook, empresa, vigencia: int) -> None:
        """
        Personaliza la Hoja1 del Excel con los datos de la empresa.

        Las celdas exactas se determinaron inspeccionando la plantilla oficial:
          R414Ind_ID20037_2024-12-31.xlsx → Hoja1 (110000)
        Ajustar si la SSPD actualiza la plantilla.
        """
        hoja_nombre = 'Hoja1'
        if hoja_nombre not in wb.sheetnames:
            return
        ws = wb[hoja_nombre]

        fecha_corte = date(vigencia, 12, 31)

        # Celdas informativas de empresa (basadas en plantilla SSPD 2024)
        # NOTA: verificar contra la plantilla real si cambia la posición
        _safe_write(ws, 'F5',  empresa.nombre)
        _safe_write(ws, 'F6',  empresa.nit)
        _safe_write(ws, 'F10', fecha_corte.strftime('%Y-%m-%d'))
        _safe_write(ws, 'F11', str(vigencia))

    @staticmethod
    def _escribir_celda(
        wb: openpyxl.Workbook,
        nombre_hoja: str,
        fila: int,
        columna: str,
        valor: Decimal,
    ) -> None:
        """
        Escribe un valor entero en la celda indicada, preservando el formato existente.
        La SSPD espera valores monetarios como enteros (pesos colombianos sin decimales).
        """
        if nombre_hoja not in wb.sheetnames:
            return

        ws = wb[nombre_hoja]
        celda_ref = f"{columna}{fila}"
        celda = ws[celda_ref]

        # Preservar el formato de número existente en la celda
        numero_formato = celda.number_format

        celda.value = int(valor)

        if numero_formato:
            celda.number_format = numero_formato


def _safe_write(ws, celda_ref: str, valor) -> None:
    """Escribe en la celda sin lanzar excepción si la referencia no existe."""
    try:
        ws[celda_ref] = valor
    except Exception:
        pass
