"""
Generador de XML para Nómina Electrónica Colombia.

Basado en el Anexo Técnico DIAN versión 1.0
Formato XML según especificaciones UBL 2.1 adaptado para Colombia.

Genera documentos de tipo:
- NominaIndividual (102): Documento soporte de pago de nómina
- NominaIndividualDeAjuste (103): Nota de ajuste del documento soporte
"""

import logging
from datetime import date
from decimal import Decimal
from typing import Any

from django.utils import timezone
from lxml import etree

from .calculador_cune import CalculadorCUNE
from .catalogos import (
    AmbienteDIAN,
    CatalogosDIAN,
    DepartamentosColombia,
    FormaPago,
    MetodoPago,
    SubTipoTrabajador,
    TipoContratoDIAN,
    TipoDocumentoIdentidad,
    TipoDocumentoNomina,
    TipoPeriodoNomina,
    TipoTrabajador,
)

logger = logging.getLogger(__name__)


# Namespace principal para nómina electrónica DIAN
NAMESPACE_NOMINA = 'dian:gov:co:facturaelectronica:NominaIndividual'

# Namespaces adicionales
NAMESPACES = {
    'xmlns': NAMESPACE_NOMINA,
    'xsi': 'http://www.w3.org/2001/XMLSchema-instance',
}


class GeneradorXMLNomina:
    """
    Genera XML de Documento Soporte de Nómina Electrónica.

    Uso:
        generador = GeneradorXMLNomina(
            nomina_empleado=nomina,
            config=config_empresa,
            numero_documento=1234,
            prefijo='NE'
        )
        xml_string = generador.generar()
    """

    def __init__(
        self,
        nomina_empleado,              # NominaEmpleado
        config,                       # ConfigNominaElectronica
        numero_documento: int,
        prefijo: str = '',
        tipo_documento: str = 'nomina',
        documento_referencia: str = None,  # Para notas de ajuste
        cune_referencia: str = None,       # CUNE del documento que se ajusta
        tipo_nota: str = None,             # 'reemplazo' o 'eliminacion'
        novedades_empleado: list[Any] = None,  # Novedades del periodo
    ):
        """
        Inicializa el generador.

        Args:
            nomina_empleado: Instancia de NominaEmpleado con datos calculados
            config: Configuración de nómina electrónica de la empresa
            numero_documento: Consecutivo del documento
            prefijo: Prefijo del documento (ej: 'NE')
            tipo_documento: 'nomina', 'nota_reemplazo' o 'nota_eliminacion'
            documento_referencia: Número del documento que se ajusta (para notas)
            cune_referencia: CUNE del documento que se ajusta (para notas)
            tipo_nota: 'reemplazo' o 'eliminacion' (para notas de ajuste)
            novedades_empleado: Lista de Novedad del periodo para este empleado
        """
        self.nomina = nomina_empleado
        self.empleado = nomina_empleado.empleado
        self.periodo = nomina_empleado.periodo
        self.empresa = nomina_empleado.empresa
        self.config = config

        self.numero_documento = numero_documento
        self.prefijo = prefijo or config.prefijo or ''
        self.numero_completo = f"{self.prefijo}{numero_documento}"

        self.tipo_documento = tipo_documento
        self.documento_referencia = documento_referencia
        self.cune_referencia = cune_referencia
        self.tipo_nota = tipo_nota
        self.novedades_empleado = novedades_empleado or []

        # Usar zona horaria de Django (America/Bogota). datetime.now() / date.today()
        # devuelven el reloj del proceso (UTC en contenedores sin ENV TZ) y luego
        # el XML concatena '-05:00' literal → HoraGen falsa ~5h en producción.
        ahora_local = timezone.localtime()
        self.fecha_generacion = ahora_local.date()
        self.hora_generacion = ahora_local

        # CUNE se calcula al generar
        self.cune = None

    def generar(self) -> str:
        """
        Genera el XML completo del documento.

        Returns:
            String con el XML generado en formato UTF-8.
        """
        # Calcular CUNE primero
        self._calcular_cune()

        # Crear elemento raíz
        root = self._crear_raiz()

        # Agregar secciones en orden según Anexo Técnico
        self._agregar_secuencia(root)
        self._agregar_numero_documento(root)
        self._agregar_informacion_general(root)

        # Nota de ajuste (si aplica)
        if self.tipo_documento != 'nomina':
            self._agregar_nota_ajuste(root)

        # Datos del empleador y trabajador
        self._agregar_empleador(root)
        self._agregar_trabajador(root)

        # Información de pago
        self._agregar_pago(root)

        # Fechas y periodo
        self._agregar_fechas_pagos(root)
        self._agregar_periodo(root)

        # Novedades (Anexo Técnico v1.0 §4.7)
        self._agregar_novedades(root)

        # Devengados y deducciones
        self._agregar_devengados(root)
        self._agregar_deducciones(root)

        # Redondeo (Anexo Técnico v1.0 §4.11)
        self._agregar_redondeo(root)

        # Totales
        self._agregar_totales(root)

        # Generar string XML
        xml_bytes = etree.tostring(
            root,
            pretty_print=True,
            xml_declaration=True,
            encoding='UTF-8'
        )

        return xml_bytes.decode('utf-8')

    def _calcular_cune(self):
        """Calcula el CUNE del documento."""
        tipo_xml = TipoDocumentoNomina.NOMINA_INDIVIDUAL
        if self.tipo_documento != 'nomina':
            tipo_xml = TipoDocumentoNomina.NOTA_AJUSTE

        ambiente = AmbienteDIAN.obtener_codigo(self.config.ambiente)

        calculador = CalculadorCUNE(
            numero_documento=self.numero_completo,
            fecha_generacion=self.fecha_generacion,
            hora_generacion=self.hora_generacion,
            devengados=self.nomina.total_devengados,
            deducciones=self.nomina.total_deducciones,
            total_pagar=self.nomina.neto_pagar,
            nit_empleador=self.empresa.nit,
            documento_empleado=self.empleado.numero_identificacion,
            tipo_documento=tipo_xml,
            software_pin=self.config.software_pin or '',
            ambiente=ambiente,
        )

        self.cune = calculador.calcular()

    def _crear_raiz(self) -> etree.Element:
        """Crea el elemento raíz con namespaces según DIAN."""
        nsmap = {
            None: NAMESPACE_NOMINA,
            'xsi': NAMESPACES['xsi'],
        }

        tag = 'NominaIndividual'
        if self.tipo_documento != 'nomina':
            tag = 'NominaIndividualDeAjuste'

        root = etree.Element(tag, nsmap=nsmap)

        # Schema location
        schema_location = f"{NAMESPACE_NOMINA} NominaIndividualElectronica.xsd"
        root.set(
            '{http://www.w3.org/2001/XMLSchema-instance}schemaLocation',
            schema_location
        )

        return root

    def _agregar_secuencia(self, root: etree.Element):
        """Agrega atributos de versión del esquema."""
        root.set('SchemeVersionID', '1.0')

    def _agregar_numero_documento(self, root: etree.Element):
        """Agrega identificación del documento."""
        etree.SubElement(root, 'Prefijo').text = self.prefijo
        etree.SubElement(root, 'Consecutivo').text = str(self.numero_documento)
        etree.SubElement(root, 'Numero').text = self.numero_completo

    def _agregar_informacion_general(self, root: etree.Element):
        """Agrega la sección InformacionGeneral."""
        info = etree.SubElement(root, 'InformacionGeneral')

        # Versión del documento
        info.set('Version', 'V1.0: Documento Soporte de Pago Nomina Electronica')

        # Ambiente
        ambiente_codigo = AmbienteDIAN.obtener_codigo(self.config.ambiente)
        info.set('Ambiente', ambiente_codigo)

        # Tipo de XML
        tipo_xml = TipoDocumentoNomina.NOMINA_INDIVIDUAL
        if self.tipo_documento != 'nomina':
            tipo_xml = TipoDocumentoNomina.NOTA_AJUSTE
        info.set('TipoXML', tipo_xml)

        # CUNE
        info.set('CUNE', self.cune)
        info.set('EncripCUNE', 'CUNE-SHA384')

        # Fechas
        info.set('FechaGen', self.fecha_generacion.strftime('%Y-%m-%d'))
        info.set('HoraGen', self.hora_generacion.strftime('%H:%M:%S') + '-05:00')

        # Periodo de nómina
        periodo_codigo = TipoPeriodoNomina.mapear_desde_periodo(self.periodo.tipo_periodo)
        info.set('PeriodoNomina', periodo_codigo)

        # Moneda
        info.set('TipoMoneda', 'COP')

        # TRM (solo para pagos en moneda extranjera, 0 para COP)
        info.set('TRM', '0')

    def _agregar_nota_ajuste(self, root: etree.Element):
        """
        Agrega información de nota de ajuste.

        Según Anexo Técnico DIAN v1.0:
        - Tipo Reemplazo → <Reemplazar> con NumeroPredecesor, CUNEPredecesor, FechaGenPredecesor
        - Tipo Eliminación → <Eliminar> con NumeroPredecesor, CUNEPredecesor, FechaGenPredecesor
        """
        if not self.documento_referencia or not self.cune_referencia:
            return

        # Determinar si es eliminación o reemplazo
        es_eliminacion = (
            self.tipo_nota == 'eliminacion'
            or self.tipo_documento == 'nota_eliminacion'
        )

        tag = 'Eliminar' if es_eliminacion else 'Reemplazar'
        elemento = etree.SubElement(root, tag)
        elemento.set('NumeroPredecesor', self.documento_referencia)
        elemento.set('CUNEPredecesor', self.cune_referencia)
        elemento.set('FechaGenPredecesor', self.fecha_generacion.strftime('%Y-%m-%d'))

    def _parsear_nit(self, nit: str) -> tuple:
        """
        Parsea NIT en formato '814002965-4' → ('814002965', '4').

        Si el NIT no tiene separador '-', extrae los dígitos y calcula el DV.
        """
        if '-' in nit:
            partes = nit.split('-')
            nit_body = ''.join(filter(str.isdigit, partes[0]))
            dv = partes[1].strip()
            return nit_body, dv

        # Sin guión: limpiar y calcular DV
        nit_limpio = ''.join(filter(str.isdigit, nit))
        dv = CatalogosDIAN.calcular_digito_verificacion(nit_limpio)
        return nit_limpio, dv

    def _agregar_empleador(self, root: etree.Element):
        """Agrega la sección Empleador."""
        empleador = etree.SubElement(root, 'Empleador')

        # NIT y DV — formato almacenado: '814002965-4'
        nit_body, dv = self._parsear_nit(self.empresa.nit)
        empleador.set('NIT', nit_body)
        empleador.set('DV', dv)

        # País
        empleador.set('Pais', 'CO')

        # Ubicación — derivar departamento de codigo_dane_municipio
        codigo_municipio = getattr(self.empresa, 'codigo_dane_municipio', '') or ''
        depto = codigo_municipio[:2] if len(codigo_municipio) >= 2 else \
            DepartamentosColombia.obtener_codigo(self.empresa.departamento)
        municipio = codigo_municipio or '00000'
        direccion = getattr(self.empresa, 'direccion', '') or 'Sin especificar'

        empleador.set('DepartamentoEstado', depto)
        empleador.set('MunicipioCiudad', municipio)
        empleador.set('Direccion', direccion[:500])  # Max 500 caracteres

        # Razón social
        razon_social = getattr(self.empresa, 'razon_social', None) or self.empresa.nombre
        empleador.set('RazonSocial', razon_social[:450])

    def _agregar_trabajador(self, root: etree.Element):
        """Agrega la sección Trabajador."""
        trabajador = etree.SubElement(root, 'Trabajador')

        # Tipo de trabajador
        trabajador.set('TipoTrabajador', TipoTrabajador.DEPENDIENTE)
        trabajador.set('SubTipoTrabajador', SubTipoTrabajador.NO_APLICA)

        # Alto riesgo pensión
        alto_riesgo = 'true' if self.empleado.alto_riesgo_pension else 'false'
        trabajador.set('AltoRiesgoPension', alto_riesgo)

        # Documento de identidad
        tipo_doc = TipoDocumentoIdentidad.mapear_desde_beneficiario(
            self.empleado.tipo_identificacion
        )
        trabajador.set('TipoDocumento', tipo_doc)
        trabajador.set('NumeroDocumento', self.empleado.numero_identificacion)

        # Nombres - obtener desde beneficiario
        beneficiario = self.empleado.beneficiario
        trabajador.set('PrimerApellido', beneficiario.primer_apellido or '')
        trabajador.set('SegundoApellido', beneficiario.segundo_apellido or '')
        trabajador.set('PrimerNombre', beneficiario.primer_nombre or '')
        trabajador.set('OtrosNombres', beneficiario.segundo_nombre or '')

        # Lugar de trabajo (mismo del empleador por defecto)
        trabajador.set('LugarTrabajoPais', 'CO')

        codigo_municipio = getattr(self.empresa, 'codigo_dane_municipio', '') or ''
        depto = codigo_municipio[:2] if len(codigo_municipio) >= 2 else \
            DepartamentosColombia.obtener_codigo(self.empresa.departamento)
        municipio = codigo_municipio or '00000'
        direccion = getattr(self.empresa, 'direccion', '') or 'Sin especificar'

        trabajador.set('LugarTrabajoDepartamentoEstado', depto)
        trabajador.set('LugarTrabajoMunicipioCiudad', municipio)
        trabajador.set('LugarTrabajoDireccion', direccion[:500])

        # Salario integral
        integral = 'true' if self.empleado.es_salario_integral else 'false'
        trabajador.set('SalarioIntegral', integral)

        # Tipo de contrato
        tipo_contrato = TipoContratoDIAN.mapear_desde_empleado(self.empleado.tipo_contrato)
        trabajador.set('TipoContrato', tipo_contrato)

        # Sueldo base
        trabajador.set('Sueldo', self._formatear_valor(self.empleado.salario_base))

        # Código interno del trabajador
        trabajador.set('CodigoTrabajador', self.empleado.codigo)

    def _agregar_pago(self, root: etree.Element):
        """Agrega la sección Pago."""
        pago = etree.SubElement(root, 'Pago')

        # Forma de pago (siempre contado para nómina)
        pago.set('Forma', FormaPago.CONTADO)

        # Método de pago según datos del empleado
        if self.empleado.banco and self.empleado.numero_cuenta:
            pago.set('Metodo', MetodoPago.CONSIGNACION)

            # Datos bancarios
            banco = self.empleado.banco
            codigo_banco = getattr(banco, 'codigo_ach', '') or ''
            pago.set('Banco', codigo_banco)
            pago.set('TipoCuenta', self.empleado.tipo_cuenta or 'Ahorros')
            pago.set('NumeroCuenta', self.empleado.numero_cuenta)
        else:
            pago.set('Metodo', MetodoPago.EFECTIVO)

    def _agregar_fechas_pagos(self, root: etree.Element):
        """Agrega la sección FechasPagos."""
        fechas = etree.SubElement(root, 'FechasPagos')
        fecha_pago = etree.SubElement(fechas, 'FechaPago')

        # Usar fecha de pago del periodo o fecha actual
        fecha = self.periodo.fecha_pago or date.today()
        fecha_pago.text = fecha.strftime('%Y-%m-%d')

    def _agregar_periodo(self, root: etree.Element):
        """Agrega la sección Periodo."""
        periodo = etree.SubElement(root, 'Periodo')

        # Fecha de ingreso del trabajador
        periodo.set('FechaIngreso', self.empleado.fecha_ingreso.strftime('%Y-%m-%d'))

        # Fecha de retiro (si aplica)
        if self.empleado.fecha_retiro:
            periodo.set('FechaRetiro', self.empleado.fecha_retiro.strftime('%Y-%m-%d'))

        # Fechas de liquidación
        periodo.set('FechaLiquidacionInicio', self.periodo.fecha_inicio.strftime('%Y-%m-%d'))
        periodo.set('FechaLiquidacionFin', self.periodo.fecha_fin.strftime('%Y-%m-%d'))

        # Tiempo laborado (días)
        dias = self.nomina.dias_trabajados or 30
        periodo.set('TiempoLaborado', str(dias))

        # Fecha de generación
        periodo.set('FechaGen', self.fecha_generacion.strftime('%Y-%m-%d'))

    def _agregar_novedades(self, root: etree.Element):
        """
        Agrega la sección Novedades (Anexo Técnico DIAN v1.0 §4.7).

        Reporta cambios que aplican al trabajador durante el periodo:
        - Ingreso: si la fecha de ingreso del trabajador cae en el periodo
        - Retiro: si la fecha de retiro cae en el periodo
        - CambioSalario: si hubo cambio de salario en el periodo (vía historial)
        - SuspensionTemporal: si hay novedades de suspensión
        - TrasladoEPS / TrasladoAFP: si cambió de EPS o AFP
        """
        attrs = {}
        fecha_inicio = self.periodo.fecha_inicio
        fecha_fin = self.periodo.fecha_fin

        # Detectar ingreso en el periodo
        if (self.empleado.fecha_ingreso
                and fecha_inicio <= self.empleado.fecha_ingreso <= fecha_fin):
            attrs['Ingreso'] = 'true'

        # Detectar retiro en el periodo
        if (self.empleado.fecha_retiro
                and fecha_inicio <= self.empleado.fecha_retiro <= fecha_fin):
            attrs['Retiro'] = 'true'

        # Detectar cambio de salario (buscar en historial)
        try:
            tiene_cambio = self.empleado.historial_salarios.filter(
                fecha_cambio__gte=fecha_inicio,
                fecha_cambio__lte=fecha_fin,
            ).exists()
            if tiene_cambio:
                attrs['CambioSalario'] = 'true'
        except Exception:
            pass

        # Detectar suspensión temporal desde novedades
        tipos_suspension = {'suspension', 'licencia_no_remunerada'}
        for novedad in self.novedades_empleado:
            tipo = getattr(novedad, 'tipo', '')
            if tipo in tipos_suspension:
                attrs['SuspensionTemporal'] = 'true'
                break

        # Solo crear el elemento si hay al menos una novedad relevante
        if attrs:
            novedades = etree.SubElement(root, 'Novedades')
            for attr, valor in attrs.items():
                novedades.set(attr, valor)

    def _agregar_devengados(self, root: etree.Element):
        """Agrega la sección Devengados con todos los conceptos."""
        devengados = etree.SubElement(root, 'Devengados')

        # Básico (siempre presente)
        if self.nomina.sueldo > 0:
            basico = etree.SubElement(devengados, 'Basico')
            basico.set('DiasTrabajados', str(self.nomina.dias_trabajados or 30))
            basico.set('SueldoTrabajado', self._formatear_valor(self.nomina.sueldo))

        # Auxilio de transporte
        if self.nomina.auxilio_transporte > 0:
            transporte = etree.SubElement(devengados, 'Transporte')
            transporte.set('AuxilioTransporte', self._formatear_valor(self.nomina.auxilio_transporte))

        # Horas extras
        self._agregar_horas_extras(devengados)

        # Vacaciones
        if self.nomina.vacaciones > 0:
            vac_elem = etree.SubElement(devengados, 'Vacaciones')
            vac_comunes = etree.SubElement(vac_elem, 'VacacionesComunes')
            vac_comunes.set('Cantidad', '15')  # Default
            vac_comunes.set('Pago', self._formatear_valor(self.nomina.vacaciones))

        # Primas
        self._agregar_primas(devengados)

        # Cesantías (Anexo Técnico DIAN v1.0 §4.8.15)
        self._agregar_cesantias(devengados)

        # Incapacidades
        if self.nomina.incapacidades > 0:
            incap_elem = etree.SubElement(devengados, 'Incapacidades')
            incap = etree.SubElement(incap_elem, 'Incapacidad')
            incap.set('Tipo', '1')  # Enfermedad común
            incap.set('Cantidad', '1')
            incap.set('Pago', self._formatear_valor(self.nomina.incapacidades))

        # Licencias remuneradas
        if self.nomina.licencias_remuneradas > 0:
            lic_elem = etree.SubElement(devengados, 'LicenciaR')
            licencia = etree.SubElement(lic_elem, 'LicenciaR')
            licencia.set('Cantidad', '1')
            licencia.set('Pago', self._formatear_valor(self.nomina.licencias_remuneradas))

        # Licencias No Remuneradas (Anexo Técnico DIAN v1.0 §4.8.11)
        self._agregar_licencias_no_remuneradas(devengados)

        # Licencias Maternidad/Paternidad (Anexo Técnico DIAN v1.0 §4.8.12)
        self._agregar_licencias_maternidad_paternidad(devengados)

        # Bonificaciones
        if self.nomina.bonificaciones > 0:
            bonif_elem = etree.SubElement(devengados, 'Bonificaciones')
            bonif = etree.SubElement(bonif_elem, 'Bonificacion')
            bonif.set('BonificacionS', self._formatear_valor(self.nomina.bonificaciones))

        # Comisiones
        if self.nomina.comisiones > 0:
            comis = etree.SubElement(devengados, 'Comisiones')
            comis.text = self._formatear_valor(self.nomina.comisiones)

        # Auxilios (alimentación)
        if self.nomina.auxilio_alimentacion > 0:
            aux_elem = etree.SubElement(devengados, 'Auxilios')
            aux = etree.SubElement(aux_elem, 'Auxilio')
            aux.set('AuxilioNS', self._formatear_valor(self.nomina.auxilio_alimentacion))

        # Viáticos
        if self.nomina.viaticos > 0:
            otros = devengados.find('OtrosConceptos')
            if otros is None:
                otros = etree.SubElement(devengados, 'OtrosConceptos')
            otro = etree.SubElement(otros, 'OtroConcepto')
            otro.set('ConceptoS', self._formatear_valor(self.nomina.viaticos))
            otro.set('DescripcionConcepto', 'Viáticos')

        # Otros devengados
        if self.nomina.otros_devengados > 0:
            otros = devengados.find('OtrosConceptos')
            if otros is None:
                otros = etree.SubElement(devengados, 'OtrosConceptos')
            otro = etree.SubElement(otros, 'OtroConcepto')
            otro.set('ConceptoS', self._formatear_valor(self.nomina.otros_devengados))
            otro.set('DescripcionConcepto', 'Otros devengados')

    def _agregar_horas_extras(self, devengados: etree.Element):
        """Agrega todas las horas extras al elemento devengados."""
        # HED - Hora Extra Diurna (25%)
        if self.nomina.horas_extras_diurnas > 0:
            hed_elem = devengados.find('HEDs')
            if hed_elem is None:
                hed_elem = etree.SubElement(devengados, 'HEDs')
            hed = etree.SubElement(hed_elem, 'HED')
            hed.set('Cantidad', '1')
            hed.set('Porcentaje', '25.00')
            hed.set('Pago', self._formatear_valor(self.nomina.horas_extras_diurnas))

        # HEN - Hora Extra Nocturna (75%)
        if self.nomina.horas_extras_nocturnas > 0:
            hen_elem = devengados.find('HENs')
            if hen_elem is None:
                hen_elem = etree.SubElement(devengados, 'HENs')
            hen = etree.SubElement(hen_elem, 'HEN')
            hen.set('Cantidad', '1')
            hen.set('Porcentaje', '75.00')
            hen.set('Pago', self._formatear_valor(self.nomina.horas_extras_nocturnas))

        # HEDDF - Hora Extra Diurna Dominical/Festiva (100%)
        if self.nomina.horas_extras_diurnas_festivas > 0:
            heddf_elem = devengados.find('HEDDFs')
            if heddf_elem is None:
                heddf_elem = etree.SubElement(devengados, 'HEDDFs')
            heddf = etree.SubElement(heddf_elem, 'HEDDF')
            heddf.set('Cantidad', '1')
            heddf.set('Porcentaje', '100.00')
            heddf.set('Pago', self._formatear_valor(self.nomina.horas_extras_diurnas_festivas))

        # HENDF - Hora Extra Nocturna Dominical/Festiva (150%)
        if self.nomina.horas_extras_nocturnas_festivas > 0:
            hendf_elem = devengados.find('HENDFs')
            if hendf_elem is None:
                hendf_elem = etree.SubElement(devengados, 'HENDFs')
            hendf = etree.SubElement(hendf_elem, 'HENDF')
            hendf.set('Cantidad', '1')
            hendf.set('Porcentaje', '150.00')
            hendf.set('Pago', self._formatear_valor(self.nomina.horas_extras_nocturnas_festivas))

        # RN - Recargo Nocturno (35%)
        if self.nomina.recargo_nocturno > 0:
            rn_elem = devengados.find('RecargosNocturnos')
            if rn_elem is None:
                rn_elem = etree.SubElement(devengados, 'RecargosNocturnos')
            rn = etree.SubElement(rn_elem, 'RecargoNocturno')
            rn.set('Cantidad', '1')
            rn.set('Porcentaje', '35.00')
            rn.set('Pago', self._formatear_valor(self.nomina.recargo_nocturno))

        # RNDF - Recargo Nocturno Dominical/Festivo (110%)
        if self.nomina.recargo_nocturno_festivo > 0:
            rndf_elem = devengados.find('RecargosNocturnosDominicalFestivo')
            if rndf_elem is None:
                rndf_elem = etree.SubElement(devengados, 'RecargosNocturnosDominicalFestivo')
            rndf = etree.SubElement(rndf_elem, 'RecargoNocturnoDominicalFestivo')
            rndf.set('Cantidad', '1')
            rndf.set('Porcentaje', '110.00')
            rndf.set('Pago', self._formatear_valor(self.nomina.recargo_nocturno_festivo))

        # RDF - Recargo Dominical/Festivo (75%)
        if self.nomina.recargo_dominical_festivo > 0:
            rdf_elem = devengados.find('RecargosDominicalesFestivos')
            if rdf_elem is None:
                rdf_elem = etree.SubElement(devengados, 'RecargosDominicalesFestivos')
            rdf = etree.SubElement(rdf_elem, 'RecargoDominicalFestivo')
            rdf.set('Cantidad', '1')
            rdf.set('Porcentaje', '75.00')
            rdf.set('Pago', self._formatear_valor(self.nomina.recargo_dominical_festivo))

    def _agregar_primas(self, devengados: etree.Element):
        """Agrega las primas al elemento devengados."""
        # Prima de servicios
        if self.nomina.prima_servicios > 0:
            primas = devengados.find('Primas')
            if primas is None:
                primas = etree.SubElement(devengados, 'Primas')
            primas.set('Cantidad', '180')  # Días trabajados para prima
            primas.set('Pago', self._formatear_valor(self.nomina.prima_servicios))
            primas.set('PagoNS', '0')

        # Prima de navidad
        if self.nomina.prima_navidad > 0:
            navidad = devengados.find('Primas')
            if navidad is None:
                navidad = etree.SubElement(devengados, 'Primas')
            # Agregar al pago existente o crear nuevo
            if navidad.get('Pago'):
                pago_actual = Decimal(navidad.get('Pago'))
                pago_actual += self.nomina.prima_navidad
                navidad.set('Pago', self._formatear_valor(pago_actual))
            else:
                navidad.set('Cantidad', '360')
                navidad.set('Pago', self._formatear_valor(self.nomina.prima_navidad))
                navidad.set('PagoNS', '0')

        # Prima técnica
        if self.nomina.prima_tecnica > 0:
            aux_elem = devengados.find('Auxilios')
            if aux_elem is None:
                aux_elem = etree.SubElement(devengados, 'Auxilios')
            aux = etree.SubElement(aux_elem, 'Auxilio')
            aux.set('AuxilioS', self._formatear_valor(self.nomina.prima_tecnica))

    def _agregar_cesantias(self, devengados: etree.Element):
        """Agrega Cesantías e Intereses de Cesantías según Anexo Técnico DIAN §4.8.15."""
        try:
            cesantias_pago = Decimal(str(getattr(self.nomina, 'cesantias', 0) or 0))
            intereses_pago = Decimal(str(getattr(self.nomina, 'intereses_cesantias', 0) or 0))
        except Exception:
            return

        if cesantias_pago > 0 or intereses_pago > 0:
            cesantias_elem = etree.SubElement(devengados, 'Cesantias')
            if cesantias_pago > 0:
                cesantias_elem.set('Pago', self._formatear_valor(cesantias_pago))
                cesantias_elem.set('Porcentaje', '8.33')
            if intereses_pago > 0:
                cesantias_elem.set('PagoIntereses', self._formatear_valor(intereses_pago))

    def _agregar_licencias_no_remuneradas(self, devengados: etree.Element):
        """Agrega Licencias No Remuneradas según Anexo Técnico DIAN §4.8.11."""
        if not self.novedades_empleado:
            return

        licencias_nr = [
            n for n in self.novedades_empleado
            if getattr(n, 'tipo', None) == 'licencia_no_remunerada'
        ]

        if licencias_nr:
            lic_nr_container = etree.SubElement(devengados, 'LicenciaNR')
            for lic in licencias_nr:
                lic_elem = etree.SubElement(lic_nr_container, 'LicenciaNR')
                lic_elem.set('Cantidad', str(getattr(lic, 'cantidad', 1) or 1))
                if getattr(lic, 'fecha_inicio', None):
                    lic_elem.set('FechaInicio', lic.fecha_inicio.strftime('%Y-%m-%d'))
                if getattr(lic, 'fecha_fin', None):
                    lic_elem.set('FechaFin', lic.fecha_fin.strftime('%Y-%m-%d'))

    def _agregar_licencias_maternidad_paternidad(self, devengados: etree.Element):
        """Agrega Licencias de Maternidad/Paternidad según Anexo Técnico DIAN §4.8.12."""
        if not self.novedades_empleado:
            return

        licencias_mp = [
            n for n in self.novedades_empleado
            if getattr(n, 'tipo', None) in (
                'licencia_maternidad', 'licencia_paternidad',
                'incapacidad_maternidad', 'incapacidad_paternidad'
            )
        ]

        if licencias_mp:
            lic_mp_container = etree.SubElement(devengados, 'LicenciaMP')
            for lic in licencias_mp:
                lic_elem = etree.SubElement(lic_mp_container, 'LicenciaMP')
                lic_elem.set('Cantidad', str(getattr(lic, 'cantidad', 1) or 1))
                lic_elem.set('Pago', self._formatear_valor(
                    getattr(lic, 'valor', 0) or 0
                ))
                if getattr(lic, 'fecha_inicio', None):
                    lic_elem.set('FechaInicio', lic.fecha_inicio.strftime('%Y-%m-%d'))
                if getattr(lic, 'fecha_fin', None):
                    lic_elem.set('FechaFin', lic.fecha_fin.strftime('%Y-%m-%d'))

    def _agregar_redondeo(self, root: etree.Element):
        """Agrega el elemento Redondeo (diferencia por decimales) según Anexo Técnico DIAN §4.10."""
        total_devengados = Decimal(str(self.nomina.total_devengados or 0))
        total_deducciones = Decimal(str(self.nomina.total_deducciones or 0))
        neto_pagar = Decimal(str(self.nomina.neto_pagar or 0))

        diferencia_redondeo = (total_devengados - total_deducciones) - neto_pagar

        if diferencia_redondeo != 0:
            etree.SubElement(root, 'Redondeo').text = self._formatear_valor(diferencia_redondeo)

    def _agregar_deducciones(self, root: etree.Element):
        """Agrega la sección Deducciones con todos los conceptos."""
        deducciones = etree.SubElement(root, 'Deducciones')

        # Salud (4% empleado)
        if self.nomina.deduccion_salud > 0:
            salud = etree.SubElement(deducciones, 'Salud')
            salud.set('Porcentaje', '4.00')
            salud.set('Deduccion', self._formatear_valor(self.nomina.deduccion_salud))

        # Pensión (4% empleado)
        if self.nomina.deduccion_pension > 0:
            pension = etree.SubElement(deducciones, 'FondoPension')
            pension.set('Porcentaje', '4.00')
            pension.set('Deduccion', self._formatear_valor(self.nomina.deduccion_pension))

        # Fondo de Solidaridad Pensional (FSP)
        fsp_total = self.nomina.deduccion_fsp_solidaridad + self.nomina.deduccion_fsp_subsistencia
        if fsp_total > 0:
            fsp = etree.SubElement(deducciones, 'FondoSP')
            # El porcentaje varía según el salario
            porcentaje_fsp = Decimal('1')  # Mínimo 1% para >4 SMLV
            fsp.set('Porcentaje', self._formatear_valor(porcentaje_fsp))
            fsp.set('Deduccion', self._formatear_valor(fsp_total))

        # Retención en la fuente
        if self.nomina.retencion_fuente > 0:
            ret = etree.SubElement(deducciones, 'RetencionFuente')
            ret.text = self._formatear_valor(self.nomina.retencion_fuente)

        # AFC (Ahorro Fomento Construcción)
        if self.nomina.aporte_afc > 0:
            afc = etree.SubElement(deducciones, 'AFC')
            afc.text = self._formatear_valor(self.nomina.aporte_afc)

        # Pensión voluntaria
        if self.nomina.aporte_voluntario_pension > 0:
            pv = etree.SubElement(deducciones, 'PensionVoluntaria')
            pv.text = self._formatear_valor(self.nomina.aporte_voluntario_pension)

        # Cooperativa
        if self.nomina.cooperativa > 0:
            coop = etree.SubElement(deducciones, 'Cooperativa')
            coop.text = self._formatear_valor(self.nomina.cooperativa)

        # Sindicato
        if self.nomina.sindicato > 0:
            sind_elem = etree.SubElement(deducciones, 'Sindicatos')
            sind = etree.SubElement(sind_elem, 'Sindicato')
            sind.set('Porcentaje', '0')
            sind.set('Deduccion', self._formatear_valor(self.nomina.sindicato))

        # Libranzas
        if self.nomina.libranzas > 0:
            lib_elem = etree.SubElement(deducciones, 'Libranzas')
            lib = etree.SubElement(lib_elem, 'Libranza')
            lib.set('Descripcion', 'Libranzas')
            lib.set('Deduccion', self._formatear_valor(self.nomina.libranzas))

        # Préstamos y anticipos
        anticipos_total = self.nomina.prestamos + self.nomina.anticipos
        if anticipos_total > 0:
            ant = etree.SubElement(deducciones, 'Anticipos')
            ant.text = self._formatear_valor(anticipos_total)

        # Embargos
        if self.nomina.embargos > 0:
            emb = etree.SubElement(deducciones, 'EmbargoFiscal')
            emb.text = self._formatear_valor(self.nomina.embargos)

        # Fondo de empleados
        if self.nomina.fondo_empleados > 0:
            otras = deducciones.find('OtrasDeducciones')
            if otras is None:
                otras = etree.SubElement(deducciones, 'OtrasDeducciones')
            otra = etree.SubElement(otras, 'OtraDeduccion')
            otra.text = self._formatear_valor(self.nomina.fondo_empleados)

        # Otros descuentos
        if self.nomina.otros_descuentos > 0:
            otras = deducciones.find('OtrasDeducciones')
            if otras is None:
                otras = etree.SubElement(deducciones, 'OtrasDeducciones')
            otra = etree.SubElement(otras, 'OtraDeduccion')
            otra.text = self._formatear_valor(self.nomina.otros_descuentos)

    def _agregar_totales(self, root: etree.Element):
        """Agrega los totales del documento."""
        etree.SubElement(root, 'DevengadosTotal').text = self._formatear_valor(
            self.nomina.total_devengados
        )
        etree.SubElement(root, 'DeduccionesTotal').text = self._formatear_valor(
            self.nomina.total_deducciones
        )
        etree.SubElement(root, 'ComprobanteTotal').text = self._formatear_valor(
            self.nomina.neto_pagar
        )

    def _formatear_valor(self, valor: Decimal) -> str:
        """Formatea un valor decimal con 2 decimales."""
        if valor is None:
            return '0.00'
        return f"{Decimal(valor):.2f}"

    @property
    def obtener_cune(self) -> str | None:
        """Retorna el CUNE calculado."""
        return self.cune
