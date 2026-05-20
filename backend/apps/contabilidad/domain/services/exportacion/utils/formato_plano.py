"""
Utilidad: Generador de archivos planos delimitados por tabulaciones (.txt)
Destino: CHIP Local (ICPC, BDME, ECIC)

Formato requerido por CHIP:
  - Delimitador:        tabulación (\\t)
  - Codificación:       ANSI (latin-1)
  - Separador decimal:  punto (.)
  - Sin separador de miles
  - Fin de línea:       \\r\\n (Windows)
  - Registro tipo "S":  cabecera
  - Registro tipo "D":  detalle
"""

from decimal import Decimal
from typing import List, Dict, Any, Optional
from io import BytesIO


class FormatoPlanoTXT:
    """
    Genera archivos de texto plano delimitados por \\t
    compatibles con CHIP Local.
    
    Mapeo de tipos Python → formato CHIP:
    ──────────────────────────────────────
    str          → tal cual (sin comillas)
    int          → sin separador de miles
    Decimal      → separador decimal punto, sin separador miles
    float        → se convierte a Decimal primero
    date         → AAAA/MM/DD
    None/vacío   → "0" (numérico) o "" (texto)
    """
    
    ENCODING = 'latin-1'       # ANSI requerido por CHIP
    DELIMITER = '\t'           # Tabulación
    LINE_ENDING = '\r\n'       # Fin de línea Windows
    DECIMAL_SEPARATOR = '.'    # Punto como separador decimal
    
    @staticmethod
    def formatear_decimal(valor: Optional[Decimal], decimales: int = 2) -> str:
        """
        Formatea un valor decimal al formato CHIP.
        
        Reglas:
          - Sin separador de miles
          - Punto como separador decimal
          - Si valor es None → "0.00"
        
        Ejemplos:
          Decimal('1234567.89') → '1234567.89'
          None                  → '0.00'
          Decimal('0')          → '0.00'
        """
        if valor is None:
            valor = Decimal('0')
        if isinstance(valor, float):
            valor = Decimal(str(valor))
        return f"{valor:.{decimales}f}"
    
    @staticmethod
    def formatear_fecha(fecha) -> str:
        """
        Formatea una fecha al formato CHIP: AAAA/MM/DD
        
        Si fecha es None → 'ND'
        """
        if fecha is None:
            return 'ND'
        if hasattr(fecha, 'strftime'):
            return fecha.strftime('%Y/%m/%d')
        return str(fecha)
    
    @staticmethod
    def formatear_texto(valor: Optional[str], max_length: int = 0) -> str:
        """
        Formatea texto plano.
        
        Reglas:
          - Sin comillas
          - Sin tabulaciones internas (se reemplazan por espacio)
          - Sin saltos de línea (se reemplazan por espacio)
          - Trunca si excede max_length
        """
        if valor is None:
            return ''
        texto = str(valor).replace('\t', ' ').replace('\n', ' ').replace('\r', '')
        if max_length > 0 and len(texto) > max_length:
            texto = texto[:max_length]
        return texto
    
    @staticmethod
    def formatear_entero(valor: Optional[int]) -> str:
        """
        Formatea un valor entero sin separador de miles.
        Si valor es None → "0"
        """
        if valor is None:
            return '0'
        return str(int(valor))
    
    @classmethod
    def generar_linea(cls, campos: List[str]) -> str:
        """
        Genera una línea del archivo plano uniendo campos con tabulación.
        
        Ejemplo:
          ['D', '1105', 'Caja', '1000.00'] → 'D\\t1105\\tCaja\\t1000.00\\r\\n'
        """
        return cls.DELIMITER.join(campos) + cls.LINE_ENDING
    
    @classmethod
    def generar_cabecera(cls, campos_cabecera: List[str]) -> str:
        """
        Genera la línea de cabecera (tipo "S") del archivo.
        """
        return cls.generar_linea(['S'] + campos_cabecera)
    
    @classmethod
    def generar_detalle(cls, campos_detalle: List[str]) -> str:
        """
        Genera una línea de detalle (tipo "D") del archivo.
        """
        return cls.generar_linea(['D'] + campos_detalle)
    
    @classmethod
    def generar_archivo(
        cls,
        cabecera: Optional[List[str]],
        registros: List[List[str]],
        incluir_tipo_registro: bool = True,
    ) -> bytes:
        """
        Genera el archivo plano completo como bytes.
        
        Args:
            cabecera: lista de campos para el registro tipo "S" (cabecera)
            registros: lista de listas de campos para registros tipo "D"
            incluir_tipo_registro: si True, agrega "S"/"D" como primer campo
        
        Returns:
            bytes: contenido del archivo codificado en ANSI (latin-1)
        """
        buffer = BytesIO()
        
        # Cabecera
        if cabecera:
            if incluir_tipo_registro:
                linea = cls.generar_cabecera(cabecera)
            else:
                linea = cls.generar_linea(cabecera)
            buffer.write(linea.encode(cls.ENCODING))
        
        # Detalle
        for registro in registros:
            if incluir_tipo_registro:
                linea = cls.generar_detalle(registro)
            else:
                linea = cls.generar_linea(registro)
            buffer.write(linea.encode(cls.ENCODING))
        
        return buffer.getvalue()
