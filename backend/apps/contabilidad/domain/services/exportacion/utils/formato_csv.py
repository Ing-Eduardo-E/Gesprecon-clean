"""
Utilidad: Generador de archivos CSV para SIA Contralorías
Destino: SIA Contralorías (F01, F02, F03, F06)

Formato requerido por SIA:
  - Delimitador:        coma (,)
  - Codificación:       UTF-8 o ANSI
  - Extensión:          .csv
  - Nomenclatura:       Formato_aaaamm_ididid.csv
  - Sin espacios en nombre de archivo
  - Tamaño máximo:      5,000 KB

Tipos de datos SIA:
  N = Numérico entero (hasta 15 dígitos, vacío → "0")
  D = Numérico decimal (15+4 dígitos, punto decimal, vacío → "0")
  F = Fecha (AAAA/MM/DD, vacío → "ND")
  J = Porcentaje (0-10000.0000, sin %, vacío → "0")
  G = Código cuenta gastos
  T = Texto alfanumérico
"""

import csv
from decimal import Decimal
from typing import List, Dict, Any, Optional
from io import StringIO, BytesIO
from datetime import date


class FormatoCSV:
    """
    Genera archivos CSV compatibles con SIA Contralorías.
    
    Mapeo de tipos de datos SIA:
    ────────────────────────────
    Tipo SIA │ Python         │ Formato salida     │ Vacío
    ─────────┼────────────────┼────────────────────┼──────
    N        │ int            │ sin miles           │ "0"
    D        │ Decimal/float  │ punto, 4 decimales  │ "0"
    F        │ date           │ AAAA/MM/DD          │ "ND"
    J        │ Decimal/float  │ sin %, 4 decimales  │ "0"
    G        │ str            │ código presupuestal │ ""
    T        │ str            │ alfanumérico        │ ""
    """
    
    ENCODING = 'utf-8'
    DELIMITER = ','
    MAX_SIZE_KB = 5000
    
    @staticmethod
    def formatear_tipo_n(valor: Optional[int]) -> str:
        """Tipo N: Numérico entero, hasta 15 dígitos, sin miles"""
        if valor is None:
            return '0'
        return str(int(valor))
    
    @staticmethod
    def formatear_tipo_d(valor: Optional[Decimal], decimales: int = 4) -> str:
        """Tipo D: Numérico decimal, punto decimal, hasta 15+4 dígitos"""
        if valor is None:
            return '0'
        if isinstance(valor, float):
            valor = Decimal(str(valor))
        return f"{valor:.{decimales}f}"
    
    @staticmethod
    def formatear_tipo_f(fecha: Optional[date]) -> str:
        """Tipo F: Fecha formato AAAA/MM/DD"""
        if fecha is None:
            return 'ND'
        if hasattr(fecha, 'strftime'):
            return fecha.strftime('%Y/%m/%d')
        return str(fecha)
    
    @staticmethod
    def formatear_tipo_j(valor: Optional[Decimal]) -> str:
        """Tipo J: Porcentaje 0-10000.0000, sin símbolo %, 4 decimales"""
        if valor is None:
            return '0'
        if isinstance(valor, float):
            valor = Decimal(str(valor))
        return f"{valor:.4f}"
    
    @staticmethod
    def formatear_tipo_t(valor: Optional[str]) -> str:
        """Tipo T: Texto alfanumérico"""
        if valor is None:
            return ''
        # Escapar comas internas y saltos de línea
        texto = str(valor).replace('\n', ' ').replace('\r', '')
        return texto
    
    @staticmethod
    def formatear_tipo_g(valor: Optional[str]) -> str:
        """Tipo G: Código de cuenta de gastos presupuestales"""
        if valor is None:
            return ''
        return str(valor).strip()
    
    @classmethod
    def generar_nombre_archivo(
        cls,
        formato_id: str,
        vigencia_anio: int,
        vigencia_mes: int
    ) -> str:
        """
        Genera el nombre del archivo CSV según nomenclatura SIA.
        
        Formato: Formato_aaaamm_ididid.csv
        Ejemplo: formato_202512_F01_AGR.csv
        
        Reglas:
          - Sin espacios
          - aaaamm = año + mes
          - ididid = identificador del formato
        """
        return f"formato_{vigencia_anio}{vigencia_mes:02d}_{formato_id}.csv"
    
    @classmethod
    def generar_archivo(
        cls,
        encabezados: List[str],
        registros: List[List[str]],
        encoding: str = 'utf-8',
    ) -> bytes:
        """
        Genera el archivo CSV completo.
        
        Args:
            encabezados: nombres de las columnas
            registros: lista de listas de valores formateados
            encoding: codificación del archivo
        
        Returns:
            bytes: contenido del CSV
        """
        buffer = StringIO()
        writer = csv.writer(
            buffer,
            delimiter=cls.DELIMITER,
            quotechar='"',
            quoting=csv.QUOTE_MINIMAL,
        )
        
        # Encabezados
        writer.writerow(encabezados)
        
        # Registros
        for registro in registros:
            writer.writerow(registro)
        
        return buffer.getvalue().encode(encoding)
    
    @classmethod
    def validar_tamano(cls, contenido: bytes) -> bool:
        """Valida que el archivo no exceda el tamaño máximo de SIA"""
        return len(contenido) <= cls.MAX_SIZE_KB * 1024
