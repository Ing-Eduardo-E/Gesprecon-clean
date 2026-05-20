"""
Cliente para comunicación con Web Services DIAN.

Implementa la comunicación SOAP con los servicios de la DIAN
para envío y consulta de documentos de nómina electrónica.

Endpoints DIAN:
- Pruebas: https://vpfe-hab.dian.gov.co/WcfDianCustomerServices.svc
- Producción: https://vpfe.dian.gov.co/WcfDianCustomerServices.svc
"""

import base64
import logging
import time
from dataclasses import dataclass, field

import requests
from lxml import etree

logger = logging.getLogger(__name__)


@dataclass
class RespuestaDIAN:
    """Estructura de respuesta del servicio DIAN."""

    exitoso: bool
    codigo: str
    mensaje: str
    cune: str | None = None
    track_id: str | None = None
    xml_respuesta: str | None = None
    tiempo_ms: int = 0
    errores: list[dict[str, str]] = field(default_factory=list)

    def __post_init__(self):
        if self.errores is None:
            self.errores = []


class ClienteDIAN:
    """
    Cliente SOAP para comunicación con DIAN.

    Implementa los métodos principales de la API de nómina electrónica:
    - SendNominaSync: Envío síncrono de documentos
    - SendTestSetAsync: Envío asíncrono para set de pruebas
    - GetStatus: Consulta de estado de documentos

    Uso:
        cliente = ClienteDIAN(ambiente='pruebas')
        respuesta = cliente.enviar_documento(
            xml_firmado='<xml>...</xml>',
            nombre_archivo='ni_900123456_001.xml',
            software_id='software-id-dian'
        )
    """

    URLS = {
        'pruebas': {
            'base': 'https://vpfe-hab.dian.gov.co/WcfDianCustomerServices.svc',
            'wsdl': 'https://vpfe-hab.dian.gov.co/WcfDianCustomerServices.svc?wsdl',
        },
        'produccion': {
            'base': 'https://vpfe.dian.gov.co/WcfDianCustomerServices.svc',
            'wsdl': 'https://vpfe.dian.gov.co/WcfDianCustomerServices.svc?wsdl',
        }
    }

    # Namespace del servicio DIAN
    NAMESPACE = 'http://wcf.dian.colombia'

    def __init__(
        self,
        ambiente: str = 'pruebas',
        timeout: int = 60,
        reintentos: int = 3,
    ):
        """
        Inicializa el cliente DIAN.

        Args:
            ambiente: 'pruebas' o 'produccion'
            timeout: Timeout en segundos para las peticiones
            reintentos: Número de reintentos en caso de error
        """
        self.ambiente = ambiente.lower()
        self.timeout = timeout
        self.reintentos = reintentos

        if self.ambiente not in self.URLS:
            raise ValueError(f"Ambiente inválido: {ambiente}. Use 'pruebas' o 'produccion'.")

        self.base_url = self.URLS[self.ambiente]['base']

        # Sesión HTTP con configuración
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/soap+xml; charset=utf-8',
        })

    def enviar_documento(
        self,
        xml_firmado: str,
        nombre_archivo: str,
        software_id: str,
        test_set_id: str | None = None,
    ) -> RespuestaDIAN:
        """
        Envía documento de nómina electrónica a DIAN.

        Args:
            xml_firmado: XML del documento (puede estar firmado o no)
            nombre_archivo: Nombre del archivo (ej: ni_900123456_001.xml)
            software_id: ID del software registrado en DIAN
            test_set_id: ID del set de pruebas (solo para ambiente de pruebas)

        Returns:
            RespuestaDIAN con el resultado del envío
        """
        inicio = time.time()

        try:
            # Codificar XML en base64
            xml_bytes = xml_firmado.encode('utf-8')
            contenido_base64 = base64.b64encode(xml_bytes).decode('utf-8')

            # Determinar método según ambiente y parámetros
            if self.ambiente == 'pruebas' and test_set_id:
                return self._enviar_test_set_async(
                    contenido_base64, nombre_archivo, software_id, test_set_id, inicio
                )
            else:
                return self._enviar_nomina_sync(
                    contenido_base64, nombre_archivo, software_id, inicio
                )

        except requests.exceptions.Timeout:
            tiempo_ms = int((time.time() - inicio) * 1000)
            return RespuestaDIAN(
                exitoso=False,
                codigo='TIMEOUT',
                mensaje='Timeout al comunicarse con DIAN',
                tiempo_ms=tiempo_ms,
            )

        except requests.exceptions.ConnectionError as e:
            tiempo_ms = int((time.time() - inicio) * 1000)
            logger.error(f"Error de conexión con DIAN: {e}")
            return RespuestaDIAN(
                exitoso=False,
                codigo='CONNECTION_ERROR',
                mensaje=f'Error de conexión: {str(e)}',
                tiempo_ms=tiempo_ms,
            )

        except Exception as e:
            tiempo_ms = int((time.time() - inicio) * 1000)
            logger.error(f"Error inesperado enviando a DIAN: {e}", exc_info=True)
            return RespuestaDIAN(
                exitoso=False,
                codigo='ERROR',
                mensaje=str(e),
                tiempo_ms=tiempo_ms,
            )

    def _enviar_nomina_sync(
        self,
        contenido_base64: str,
        nombre_archivo: str,
        software_id: str,
        inicio: float,
    ) -> RespuestaDIAN:
        """Envía documento usando método síncrono SendNominaSync."""
        soap_request = self._construir_soap_request(
            accion='SendNominaSync',
            parametros={
                'fileName': nombre_archivo,
                'contentFile': contenido_base64,
                'softwareId': software_id,
            }
        )

        response = self._enviar_soap(soap_request, 'SendNominaSync')
        tiempo_ms = int((time.time() - inicio) * 1000)

        return self._parsear_respuesta(response, tiempo_ms)

    def _enviar_test_set_async(
        self,
        contenido_base64: str,
        nombre_archivo: str,
        software_id: str,
        test_set_id: str,
        inicio: float,
    ) -> RespuestaDIAN:
        """Envía documento al set de pruebas usando SendTestSetAsync."""
        soap_request = self._construir_soap_request(
            accion='SendTestSetAsync',
            parametros={
                'fileName': nombre_archivo,
                'contentFile': contenido_base64,
                'testSetId': test_set_id,
            }
        )

        response = self._enviar_soap(soap_request, 'SendTestSetAsync')
        tiempo_ms = int((time.time() - inicio) * 1000)

        return self._parsear_respuesta(response, tiempo_ms)

    def consultar_estado(self, track_id: str) -> RespuestaDIAN:
        """
        Consulta el estado de un documento enviado.

        Args:
            track_id: ID de seguimiento retornado por DIAN

        Returns:
            RespuestaDIAN con el estado actual
        """
        inicio = time.time()

        try:
            soap_request = self._construir_soap_request(
                accion='GetStatus',
                parametros={'trackId': track_id}
            )

            response = self._enviar_soap(soap_request, 'GetStatus')
            tiempo_ms = int((time.time() - inicio) * 1000)

            return self._parsear_respuesta(response, tiempo_ms)

        except Exception as e:
            tiempo_ms = int((time.time() - inicio) * 1000)
            logger.error(f"Error consultando estado: {e}", exc_info=True)
            return RespuestaDIAN(
                exitoso=False,
                codigo='ERROR',
                mensaje=str(e),
                tiempo_ms=tiempo_ms,
            )

    def consultar_rango_numeracion(self, software_id: str) -> RespuestaDIAN:
        """
        Consulta el rango de numeración asignado.

        Args:
            software_id: ID del software registrado

        Returns:
            RespuestaDIAN con información del rango
        """
        inicio = time.time()

        try:
            soap_request = self._construir_soap_request(
                accion='GetNumberingRange',
                parametros={
                    'softwareId': software_id,
                    'accountCode': '',
                }
            )

            response = self._enviar_soap(soap_request, 'GetNumberingRange')
            tiempo_ms = int((time.time() - inicio) * 1000)

            return self._parsear_respuesta(response, tiempo_ms)

        except Exception as e:
            tiempo_ms = int((time.time() - inicio) * 1000)
            return RespuestaDIAN(
                exitoso=False,
                codigo='ERROR',
                mensaje=str(e),
                tiempo_ms=tiempo_ms,
            )

    def _construir_soap_request(
        self,
        accion: str,
        parametros: dict[str, str],
    ) -> str:
        """
        Construye el envelope SOAP para la petición.

        SEGURIDAD: se construye con `lxml.etree` para que el contenido de los
        parámetros sea escapado automáticamente. NO se debe interpolar valores
        crudos en strings de XML (riesgo de XML injection / signature wrapping).

        Args:
            accion: Nombre del método SOAP
            parametros: Diccionario con parámetros del método

        Returns:
            String con el XML SOAP
        """
        SOAP_NS = 'http://www.w3.org/2003/05/soap-envelope'
        WCF_NS = self.NAMESPACE

        nsmap = {'soap': SOAP_NS, 'wcf': WCF_NS}
        envelope = etree.Element(
            '{%s}Envelope' % SOAP_NS,
            nsmap=nsmap,
        )
        etree.SubElement(envelope, '{%s}Header' % SOAP_NS)
        body = etree.SubElement(envelope, '{%s}Body' % SOAP_NS)
        action_elem = etree.SubElement(body, '{%s}%s' % (WCF_NS, accion))

        for key, value in parametros.items():
            param = etree.SubElement(action_elem, '{%s}%s' % (WCF_NS, key))
            # str() + asignación a .text => lxml escapa caracteres especiales.
            param.text = '' if value is None else str(value)

        return etree.tostring(
            envelope,
            xml_declaration=True,
            encoding='utf-8',
            standalone=False,
        ).decode('utf-8')

    def _enviar_soap(self, soap_request: str, accion: str) -> requests.Response:
        """
        Envía la petición SOAP al servicio DIAN.

        Args:
            soap_request: XML SOAP a enviar
            accion: Nombre de la acción SOAP

        Returns:
            Response de requests

        Raises:
            requests.exceptions.RequestException en caso de error
        """
        headers = {
            'Content-Type': 'application/soap+xml; charset=utf-8',
            'SOAPAction': f'{self.NAMESPACE}/{accion}',
        }

        for intento in range(self.reintentos):
            try:
                response = self.session.post(
                    self.base_url,
                    data=soap_request.encode('utf-8'),
                    headers=headers,
                    timeout=self.timeout,
                )

                # Log de debug
                logger.debug(f"DIAN Response Status: {response.status_code}")
                logger.debug(f"DIAN Response Headers: {response.headers}")

                return response

            except requests.exceptions.ConnectionError:
                if intento < self.reintentos - 1:
                    logger.warning(f"Reintentando conexión DIAN ({intento + 1}/{self.reintentos})")
                    time.sleep(2 ** intento)  # Backoff exponencial
                else:
                    raise

        raise requests.exceptions.ConnectionError("No se pudo conectar después de reintentos")

    def _parsear_respuesta(self, response: requests.Response, tiempo_ms: int) -> RespuestaDIAN:
        """
        Parsea la respuesta SOAP de DIAN.

        Args:
            response: Respuesta HTTP
            tiempo_ms: Tiempo de respuesta en milisegundos

        Returns:
            RespuestaDIAN con los datos parseados
        """
        try:
            # Parsear XML de respuesta con un parser ENDURECIDO contra XXE:
            # - resolve_entities=False evita expansión de entidades externas.
            # - no_network=True bloquea cualquier acceso DTD/entidad por red.
            # - huge_tree=False rechaza árboles patológicos (billion laughs).
            secure_parser = etree.XMLParser(
                resolve_entities=False,
                no_network=True,
                huge_tree=False,
                load_dtd=False,
            )
            root = etree.fromstring(response.content, parser=secure_parser)

            # Buscar elementos de respuesta
            # La estructura varía según el método, pero generalmente incluye:
            # - StatusCode
            # - StatusDescription
            # - XmlDocumentKey (CUNE)
            # - ErrorMessageList

            namespaces = {
                'soap': 'http://www.w3.org/2003/05/soap-envelope',
                's': 'http://www.w3.org/2003/05/soap-envelope',
                'a': 'http://schemas.datacontract.org/2004/07/DianResponse',
            }

            # Buscar StatusCode
            status_code_elem = root.find('.//*[local-name()="StatusCode"]')
            status_code = status_code_elem.text if status_code_elem is not None else 'UNKNOWN'

            # Buscar StatusDescription
            status_desc_elem = root.find('.//*[local-name()="StatusDescription"]')
            status_desc = status_desc_elem.text if status_desc_elem is not None else ''

            # Buscar XmlDocumentKey (CUNE)
            cune_elem = root.find('.//*[local-name()="XmlDocumentKey"]')
            cune = cune_elem.text if cune_elem is not None else None

            # Buscar TrackId
            track_id_elem = root.find('.//*[local-name()="TrackId"]')
            track_id = track_id_elem.text if track_id_elem is not None else None

            # Buscar errores
            errores = []
            error_list = root.findall('.//*[local-name()="ErrorMessage"]')
            for error in error_list:
                errores.append({
                    'codigo': error.find('.//*[local-name()="Code"]').text if error.find('.//*[local-name()="Code"]') is not None else '',
                    'mensaje': error.find('.//*[local-name()="Message"]').text if error.find('.//*[local-name()="Message"]') is not None else '',
                })

            # Determinar éxito
            exitoso = status_code in ('00', '200', '202')

            return RespuestaDIAN(
                exitoso=exitoso,
                codigo=status_code,
                mensaje=status_desc,
                cune=cune,
                track_id=track_id,
                xml_respuesta=response.text,
                tiempo_ms=tiempo_ms,
                errores=errores,
            )

        except etree.XMLSyntaxError as e:
            logger.error(f"Error parseando respuesta DIAN: {e}")
            return RespuestaDIAN(
                exitoso=False,
                codigo='PARSE_ERROR',
                mensaje=f'Error parseando respuesta: {str(e)}',
                xml_respuesta=response.text,
                tiempo_ms=tiempo_ms,
            )


class ValidadorRespuestaDIAN:
    """Utilidades para validar y procesar respuestas de DIAN."""

    # Códigos que indican éxito
    CODIGOS_EXITO = {'00', '200', '202'}

    # Códigos que indican procesamiento en curso
    CODIGOS_PROCESANDO = {'99', 'PROCESSING'}

    # Códigos de error comunes
    ERRORES_COMUNES = {
        '01': 'Documento inválido',
        '02': 'Error de firma',
        '03': 'Error de validación XSD',
        '04': 'Documento duplicado',
        '05': 'NIT no autorizado',
        '99': 'En procesamiento',
    }

    @classmethod
    def es_exitoso(cls, respuesta: RespuestaDIAN) -> bool:
        """Verifica si la respuesta indica éxito."""
        return respuesta.codigo in cls.CODIGOS_EXITO

    @classmethod
    def esta_procesando(cls, respuesta: RespuestaDIAN) -> bool:
        """Verifica si DIAN aún está procesando."""
        return respuesta.codigo in cls.CODIGOS_PROCESANDO

    @classmethod
    def extraer_errores_legibles(cls, respuesta: RespuestaDIAN) -> list[str]:
        """
        Extrae lista de errores en formato legible.

        Args:
            respuesta: RespuestaDIAN a procesar

        Returns:
            Lista de strings con mensajes de error
        """
        errores = []

        # Agregar errores de la lista
        for error in respuesta.errores:
            codigo = error.get('codigo', '')
            mensaje = error.get('mensaje', '')

            if codigo in cls.ERRORES_COMUNES:
                errores.append(f"{codigo}: {cls.ERRORES_COMUNES[codigo]} - {mensaje}")
            elif mensaje:
                errores.append(f"{codigo}: {mensaje}" if codigo else mensaje)

        # Si no hay errores específicos pero hay mensaje general
        if not errores and respuesta.mensaje:
            errores.append(respuesta.mensaje)

        return errores

    @classmethod
    def requiere_reenvio(cls, respuesta: RespuestaDIAN) -> bool:
        """
        Determina si el documento debe reenviarse.

        Algunos errores son recuperables (timeout, conexión),
        mientras que otros requieren corrección del documento.
        """
        codigos_reenviables = {'TIMEOUT', 'CONNECTION_ERROR', '99'}
        return respuesta.codigo in codigos_reenviables
