"""
Calculador de CUNE (Código Único de Nómina Electrónica).

Basado en el Anexo Técnico de Nómina Electrónica DIAN versión 1.0
El CUNE se genera usando SHA-384 sobre una cadena con los datos del documento.
"""

import hashlib
from datetime import date, datetime
from decimal import Decimal

from django.utils import timezone


class CalculadorCUNE:
    """
    Calcula el CUNE según especificaciones DIAN.

    El CUNE es el hash SHA-384 de una cadena compuesta por:
    NumNIE + FecGen + HorGen + ValDev + ValDed + ValTol + NitEmp + DocEmp +
    TipoXML + SoftwarePin + TipoAmbiente

    Donde:
    - NumNIE: Número del documento electrónico (Prefijo + Consecutivo)
    - FecGen: Fecha de generación (YYYY-MM-DD)
    - HorGen: Hora de generación (HH:MM:SS-05:00)
    - ValDev: Valor total devengados
    - ValDed: Valor total deducciones
    - ValTol: Valor total (neto a pagar)
    - NitEmp: NIT del empleador sin DV
    - DocEmp: Número de documento del empleado
    - TipoXML: Tipo de documento (102 = Nómina, 103 = Nota Ajuste)
    - SoftwarePin: PIN del software registrado en DIAN
    - TipoAmbiente: 1 = Pruebas, 2 = Producción
    """

    def __init__(
        self,
        numero_documento: str,
        fecha_generacion: date,
        hora_generacion: datetime,
        devengados: Decimal,
        deducciones: Decimal,
        total_pagar: Decimal,
        nit_empleador: str,
        documento_empleado: str,
        tipo_documento: str,  # '102' o '103'
        software_pin: str,
        ambiente: str,  # '1' o '2'
    ):
        self.numero_documento = numero_documento
        self.fecha_generacion = fecha_generacion
        self.hora_generacion = hora_generacion
        self.devengados = devengados
        self.deducciones = deducciones
        self.total_pagar = total_pagar
        self.nit_empleador = nit_empleador
        self.documento_empleado = documento_empleado
        self.tipo_documento = tipo_documento
        self.software_pin = software_pin
        self.ambiente = ambiente

    def _formatear_valor(self, valor: Decimal) -> str:
        """
        Formatea un valor decimal según especificaciones DIAN.

        Los valores deben ir con 2 decimales y punto como separador.
        """
        return f"{valor:.2f}"

    def _formatear_fecha(self) -> str:
        """Formatea la fecha en formato YYYY-MM-DD."""
        return self.fecha_generacion.strftime('%Y-%m-%d')

    def _formatear_hora(self) -> str:
        """
        Formatea la hora en formato HH:MM:SS-05:00.

        Colombia está en UTC-5, por lo que siempre se usa -05:00.
        """
        return self.hora_generacion.strftime('%H:%M:%S') + '-05:00'

    def _limpiar_nit(self) -> str:
        """Limpia el NIT del empleador (solo dígitos, sin DV)."""
        nit = self.nit_empleador
        # Si tiene guión, tomar solo la parte antes (el body sin DV)
        if '-' in nit:
            nit = nit.split('-')[0]
        return ''.join(filter(str.isdigit, nit))

    def _limpiar_documento(self) -> str:
        """Limpia el número de documento del empleado."""
        return ''.join(filter(str.isdigit, self.documento_empleado))

    def construir_cadena(self) -> str:
        """
        Construye la cadena para generar el CUNE.

        Retorna la cadena sin espacios ni separadores.
        """
        componentes = [
            self.numero_documento,                     # NumNIE
            self._formatear_fecha(),                   # FecGen
            self._formatear_hora(),                    # HorGen
            self._formatear_valor(self.devengados),    # ValDev
            self._formatear_valor(self.deducciones),   # ValDed
            self._formatear_valor(self.total_pagar),   # ValTol
            self._limpiar_nit(),                       # NitEmp
            self._limpiar_documento(),                 # DocEmp
            self.tipo_documento,                       # TipoXML
            self.software_pin,                         # SoftwarePin
            self.ambiente,                             # TipoAmbiente
        ]

        return ''.join(componentes)

    def calcular(self) -> str:
        """
        Calcula el CUNE usando SHA-384.

        Retorna el hash en formato hexadecimal (96 caracteres).
        """
        cadena = self.construir_cadena()
        hash_sha384 = hashlib.sha384(cadena.encode('utf-8'))
        return hash_sha384.hexdigest()

    @classmethod
    def desde_documento(
        cls,
        documento,  # DocumentoNominaElectronica
        config,     # ConfigNominaElectronica
        hora_generacion: datetime | None = None
    ) -> 'CalculadorCUNE':
        """
        Crea un calculador desde objetos del sistema.

        Args:
            documento: Instancia de DocumentoNominaElectronica
            config: Instancia de ConfigNominaElectronica
            hora_generacion: Hora de generación (opcional, usa ahora si no se provee)

        Returns:
            Instancia de CalculadorCUNE configurada
        """
        from .catalogos import AmbienteDIAN, TipoDocumentoNomina

        if hora_generacion is None:
            # America/Bogota vía Django timezone, no el reloj del proceso OS
            # que en contenedores es UTC sin ENV TZ.
            hora_generacion = timezone.localtime()

        # Mapear tipo de documento
        tipo_xml = TipoDocumentoNomina.NOMINA_INDIVIDUAL
        if documento.tipo_documento in ('nota_reemplazo', 'nota_eliminacion', 'nomina_ajuste'):
            tipo_xml = TipoDocumentoNomina.NOTA_AJUSTE

        # Mapear ambiente
        ambiente = AmbienteDIAN.obtener_codigo(config.ambiente)

        return cls(
            numero_documento=documento.numero_completo,
            fecha_generacion=documento.fecha_emision,
            hora_generacion=hora_generacion,
            devengados=documento.devengados,
            deducciones=documento.deducciones,
            total_pagar=documento.total_pagar,
            nit_empleador=documento.empresa.nit,
            documento_empleado=documento.empleado.numero_identificacion,
            tipo_documento=tipo_xml,
            software_pin=config.software_pin or '',
            ambiente=ambiente,
        )


def calcular_cune_simple(
    numero_documento: str,
    fecha_generacion: date,
    hora_generacion: datetime,
    devengados: Decimal,
    deducciones: Decimal,
    total_pagar: Decimal,
    nit_empleador: str,
    documento_empleado: str,
    tipo_documento: str = '102',
    software_pin: str = '',
    ambiente: str = '1',
) -> str:
    """
    Función auxiliar para calcular CUNE sin instanciar la clase.

    Útil para cálculos rápidos o pruebas.
    """
    calculador = CalculadorCUNE(
        numero_documento=numero_documento,
        fecha_generacion=fecha_generacion,
        hora_generacion=hora_generacion,
        devengados=devengados,
        deducciones=deducciones,
        total_pagar=total_pagar,
        nit_empleador=nit_empleador,
        documento_empleado=documento_empleado,
        tipo_documento=tipo_documento,
        software_pin=software_pin,
        ambiente=ambiente,
    )
    return calculador.calcular()
