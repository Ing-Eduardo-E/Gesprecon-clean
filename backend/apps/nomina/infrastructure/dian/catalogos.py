"""
Catálogos DIAN para Nómina Electrónica Colombia.

Basado en el Anexo Técnico de Nómina Electrónica versión 1.0
Resolución DIAN 000013 de 2021

Contiene todos los códigos oficiales requeridos para generar el XML.
"""



class TipoDocumentoIdentidad:
    """Códigos de tipo de documento de identidad según DIAN."""

    REGISTRO_CIVIL = '11'
    TARJETA_IDENTIDAD = '12'
    CEDULA_CIUDADANIA = '13'
    TARJETA_EXTRANJERIA = '21'
    CEDULA_EXTRANJERIA = '22'
    NIT = '31'
    PASAPORTE = '41'
    DOCUMENTO_EXTRANJERO = '42'
    PEP = '47'  # Permiso Especial de Permanencia
    PPT = '48'  # Permiso por Protección Temporal

    @classmethod
    def mapear_desde_beneficiario(cls, tipo_id: str) -> str:
        """Mapea tipo de documento del sistema a código DIAN."""
        mapeo = {
            'CC': cls.CEDULA_CIUDADANIA,
            'CE': cls.CEDULA_EXTRANJERIA,
            'TI': cls.TARJETA_IDENTIDAD,
            'PA': cls.PASAPORTE,
            'NIT': cls.NIT,
            'RC': cls.REGISTRO_CIVIL,
            'TE': cls.TARJETA_EXTRANJERIA,
            'PEP': cls.PEP,
            'PPT': cls.PPT,
        }
        return mapeo.get(tipo_id, cls.CEDULA_CIUDADANIA)


class TipoTrabajador:
    """Códigos de tipo de trabajador según DIAN."""

    DEPENDIENTE = '01'
    SERVICIO_DOMESTICO = '02'
    INDEPENDIENTE = '03'
    DEPENDIENTE_RIESGOS = '04'
    TEMPORAL = '05'
    COOPERADO = '06'
    APRENDIZ_SENA = '12'
    CONTRATO_APRENDIZAJE = '19'
    ESTUDIANTE_PASANTIA = '21'
    PENSIONADO = '22'
    PROFESOR_ESTABLECIMIENTO = '23'


class SubTipoTrabajador:
    """Códigos de subtipo de trabajador según DIAN."""

    NO_APLICA = '00'
    DEPENDIENTE_PENSION_VEJEZ = '01'
    INDEPENDIENTE_PENSION_VEJEZ = '02'


class TipoContratoDIAN:
    """Códigos de tipo de contrato según DIAN."""

    TERMINO_INDEFINIDO = '1'
    TERMINO_FIJO = '2'
    OBRA_LABOR = '3'
    APRENDIZAJE = '4'
    PRACTICAS_PASANTIAS = '5'

    @classmethod
    def mapear_desde_empleado(cls, tipo_contrato: str) -> str:
        """Mapea tipo de contrato del sistema a código DIAN."""
        mapeo = {
            'termino_indefinido': cls.TERMINO_INDEFINIDO,
            'termino_fijo': cls.TERMINO_FIJO,
            'obra_labor': cls.OBRA_LABOR,
            'aprendizaje': cls.APRENDIZAJE,
            'prestacion_servicios': cls.OBRA_LABOR,  # Similar a obra o labor
            'nombramiento': cls.TERMINO_INDEFINIDO,
            'provisional': cls.TERMINO_FIJO,
            'carrera_administrativa': cls.TERMINO_INDEFINIDO,
            'libre_nombramiento': cls.TERMINO_INDEFINIDO,
        }
        return mapeo.get(tipo_contrato, cls.TERMINO_INDEFINIDO)


class TipoPeriodoNomina:
    """Códigos de periodo de nómina según DIAN."""

    SEMANAL = '1'
    DECENAL = '2'
    CATORCENAL = '3'
    QUINCENAL = '4'
    MENSUAL = '5'
    OTRO = '6'

    @classmethod
    def mapear_desde_periodo(cls, tipo_periodo: str) -> str:
        """Mapea tipo de periodo del sistema a código DIAN."""
        mapeo = {
            'mensual': cls.MENSUAL,
            'primera_quincena': cls.QUINCENAL,
            'segunda_quincena': cls.QUINCENAL,
            'prima_servicios': cls.OTRO,
            'prima_navidad': cls.OTRO,
            'cesantias': cls.OTRO,
            'intereses_cesantias': cls.OTRO,
            'liquidacion': cls.OTRO,
            'vacaciones': cls.OTRO,
        }
        return mapeo.get(tipo_periodo, cls.MENSUAL)


class FormaPago:
    """Códigos de forma de pago según DIAN."""

    CONTADO = '1'
    CREDITO = '2'


class MetodoPago:
    """Códigos de método de pago según DIAN."""

    EFECTIVO = '10'
    CHEQUE = '20'
    CONSIGNACION = '42'
    TRANSFERENCIA = '47'

    @classmethod
    def obtener_desde_empleado(cls, banco: bool, tipo_cuenta: str = None) -> str:
        """Determina método de pago según datos del empleado."""
        if banco:
            return cls.CONSIGNACION
        return cls.EFECTIVO


class TipoCuenta:
    """Códigos de tipo de cuenta bancaria según DIAN."""

    AHORROS = 'Ahorros'
    CORRIENTE = 'Corriente'


class TipoIncapacidad:
    """Códigos de tipo de incapacidad según DIAN."""

    COMUN = '1'
    PROFESIONAL = '2'
    LABORAL = '3'


class TipoHoraExtra:
    """Tipos de horas extras según DIAN."""

    HED = 'HED'   # Hora Extra Diurna (25%)
    HEN = 'HEN'   # Hora Extra Nocturna (75%)
    HEDDF = 'HEDDF'  # Hora Extra Diurna Dominical/Festiva (100%)
    HENDF = 'HENDF'  # Hora Extra Nocturna Dominical/Festiva (150%)
    RN = 'RN'     # Recargo Nocturno (35%)
    RNDF = 'RNDF'  # Recargo Nocturno Dominical/Festiva (110%)
    RDF = 'RDF'   # Recargo Dominical/Festivo (75%)


class TipoDevengado:
    """Tipos de devengados según Anexo Técnico DIAN."""

    BASICO = 'Basico'
    TRANSPORTE = 'Transporte'
    HORAS_EXTRAS = 'HorasExtras'
    VACACIONES = 'Vacaciones'
    PRIMAS = 'Primas'
    CESANTIAS = 'Cesantias'
    INCAPACIDAD = 'Incapacidad'
    LICENCIA_MATERNIDAD = 'LicenciaMP'
    LICENCIA_REMUNERADA = 'LicenciaR'
    LICENCIA_NO_REMUNERADA = 'LicenciaNR'
    BONIFICACION = 'Bonificacion'
    AUXILIO = 'Auxilio'
    COMISION = 'Comision'
    COMPENSACION = 'Compensacion'
    BONO_EPCTV = 'BonoEPCTV'
    PAGO_TERCERO = 'PagoTercero'
    ANTICIPO = 'Anticipo'
    DOTACION = 'Dotacion'
    APOYO_SOSTENIMIENTO = 'ApoyoSost'
    TELETRABAJO = 'Teletrabajo'
    BONIFICACION_RETIRO = 'BonifRetiro'
    INDEMNIZACION = 'Indemnizacion'
    REINTEGRO = 'Reintegro'


class TipoDeduccion:
    """Tipos de deducciones según Anexo Técnico DIAN."""

    SALUD = 'Salud'
    FONDO_PENSION = 'FondoPension'
    FONDO_SP = 'FondoSP'  # Fondo de Solidaridad Pensional
    SINDICATOS = 'Sindicatos'
    SANCIONES = 'Sanciones'
    LIBRANZAS = 'Libranzas'
    PAGO_TERCERO = 'PagoTercero'
    ANTICIPOS = 'Anticipos'
    OTRAS_DEDUCCIONES = 'OtrasDeducciones'
    PENSION_VOLUNTARIA = 'PensionVoluntaria'
    RETENCION_FUENTE = 'RetencionFuente'
    AFC = 'AFC'  # Ahorro Fomento Construcción
    COOPERATIVA = 'Cooperativa'
    EMBARGO_FISCAL = 'EmbargoFiscal'
    PLAN_COMPLEMENTARIOS = 'PlanComplementarios'
    EDUCACION = 'Educacion'
    REINTEGRO = 'Reintegro'
    DEUDA = 'Deuda'


class TipoDocumentoNomina:
    """Tipos de documento de nómina electrónica según DIAN."""

    NOMINA_INDIVIDUAL = '102'
    NOTA_AJUSTE = '103'


class AmbienteDIAN:
    """Ambientes de la DIAN."""

    PRUEBAS = '1'
    PRODUCCION = '2'

    @classmethod
    def obtener_codigo(cls, ambiente: str) -> str:
        """Obtiene código de ambiente."""
        if ambiente.lower() in ('produccion', 'production'):
            return cls.PRODUCCION
        return cls.PRUEBAS


class DepartamentosColombia:
    """Códigos de departamentos de Colombia según DANE."""

    CODIGOS = {
        'AMAZONAS': '91',
        'ANTIOQUIA': '05',
        'ARAUCA': '81',
        'ATLANTICO': '08',
        'BOLIVAR': '13',
        'BOYACA': '15',
        'CALDAS': '17',
        'CAQUETA': '18',
        'CASANARE': '85',
        'CAUCA': '19',
        'CESAR': '20',
        'CHOCO': '27',
        'CORDOBA': '23',
        'CUNDINAMARCA': '25',
        'GUAINIA': '94',
        'GUAVIARE': '95',
        'HUILA': '41',
        'LA_GUAJIRA': '44',
        'MAGDALENA': '47',
        'META': '50',
        'NARINO': '52',
        'NORTE_SANTANDER': '54',
        'PUTUMAYO': '86',
        'QUINDIO': '63',
        'RISARALDA': '66',
        'SAN_ANDRES': '88',
        'SANTANDER': '68',
        'SUCRE': '70',
        'TOLIMA': '73',
        'VALLE_CAUCA': '76',
        'VAUPES': '97',
        'VICHADA': '99',
        'BOGOTA': '11',
    }

    @classmethod
    def obtener_codigo(cls, departamento: str) -> str:
        """Obtiene código del departamento."""
        dep_upper = departamento.upper().replace(' ', '_')
        return cls.CODIGOS.get(dep_upper, '52')  # Default: Nariño


class MunicipiosColombia:
    """Códigos de municipios principales de Colombia según DANE."""

    # Solo los más comunes, agregar más según necesidad
    CODIGOS = {
        'BOGOTA': '11001',
        'MEDELLIN': '05001',
        'CALI': '76001',
        'BARRANQUILLA': '08001',
        'CARTAGENA': '13001',
        'PASTO': '52001',
        'BUCARAMANGA': '68001',
        'PEREIRA': '66001',
        'MANIZALES': '17001',
        'CUCUTA': '54001',
        'IBAGUE': '73001',
        'VILLAVICENCIO': '50001',
        'SANTA_MARTA': '47001',
        'NEIVA': '41001',
        'POPAYAN': '19001',
        'ARMENIA': '63001',
        'MONTERIA': '23001',
        'SINCELEJO': '70001',
        'VALLEDUPAR': '20001',
        'TUNJA': '15001',
    }

    @classmethod
    def obtener_codigo(cls, municipio: str) -> str:
        """Obtiene código del municipio."""
        mun_upper = municipio.upper().replace(' ', '_')
        return cls.CODIGOS.get(mun_upper, '52001')  # Default: Pasto


class CatalogosDIAN:
    """Clase consolidada de catálogos DIAN."""

    TipoDocumentoIdentidad = TipoDocumentoIdentidad
    TipoTrabajador = TipoTrabajador
    SubTipoTrabajador = SubTipoTrabajador
    TipoContrato = TipoContratoDIAN
    TipoPeriodoNomina = TipoPeriodoNomina
    FormaPago = FormaPago
    MetodoPago = MetodoPago
    TipoCuenta = TipoCuenta
    TipoIncapacidad = TipoIncapacidad
    TipoHoraExtra = TipoHoraExtra
    TipoDevengado = TipoDevengado
    TipoDeduccion = TipoDeduccion
    TipoDocumentoNomina = TipoDocumentoNomina
    AmbienteDIAN = AmbienteDIAN
    Departamentos = DepartamentosColombia
    Municipios = MunicipiosColombia

    # URLs de servicios DIAN
    URLS_DIAN = {
        'PRUEBAS': {
            'envio': 'https://vpfe-hab.dian.gov.co/WcfDianCustomerServices.svc',
            'wsdl': 'https://vpfe-hab.dian.gov.co/WcfDianCustomerServices.svc?wsdl',
        },
        'PRODUCCION': {
            'envio': 'https://vpfe.dian.gov.co/WcfDianCustomerServices.svc',
            'wsdl': 'https://vpfe.dian.gov.co/WcfDianCustomerServices.svc?wsdl',
        }
    }

    @classmethod
    def calcular_digito_verificacion(cls, nit: str) -> str:
        """
        Calcula el dígito de verificación del NIT.

        Algoritmo oficial DIAN usando números primos.

        Acepta NIT en cualquier formato:
        - '900123456'         → solo dígitos, sin DV
        - '900.123.456-7'     → con puntos, guión y DV (se ignora el DV)
        - '900123456-7'       → con guión y DV (se ignora el DV)
        """
        # Si tiene guión, tomar solo la parte antes del guión (base del NIT)
        if '-' in nit:
            nit = nit.split('-')[0]
        # Limpiar puntos, espacios y cualquier carácter no numérico
        nit_limpio = ''.join(filter(str.isdigit, nit))

        # Números primos para el cálculo
        primos = [3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71]

        suma = 0
        for i, digito in enumerate(reversed(nit_limpio)):
            if i < len(primos):
                suma += int(digito) * primos[i]

        residuo = suma % 11

        if residuo in (0, 1):
            return str(residuo)
        return str(11 - residuo)
