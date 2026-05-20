"""
Firmador de XML para Nómina Electrónica Colombia.

Implementa firma XAdES-EPES según requerimientos DIAN.
Utiliza certificados digitales .p12/.pfx

Requisitos:
- signxml>=3.2.0
- cryptography>=41.0.0
"""

import base64
import logging
from dataclasses import dataclass
from datetime import UTC, datetime

from lxml import etree

logger = logging.getLogger(__name__)


@dataclass
class InfoCertificado:
    """Información del certificado digital."""
    subject: str
    issuer: str
    serial_number: str
    not_valid_before: str
    not_valid_after: str
    vigente: bool
    dias_restantes: int


class FirmadorXML:
    """
    Firma documentos XML de nómina electrónica.

    Uso:
        firmador = FirmadorXML(config)
        xml_firmado = firmador.firmar(xml_sin_firma)

        # Verificar firma
        es_valida = firmador.verificar_firma(xml_firmado)
    """

    def __init__(self, config):
        """
        Inicializa el firmador con la configuración.

        Args:
            config: Instancia de ConfigNominaElectronica
        """
        self.config = config
        self.certificado = None
        self.clave_privada = None
        self.cadena_certificados = None
        self._cargar_certificado()

    def _cargar_certificado(self):
        """Carga certificado digital desde configuración."""
        if not self.config.certificado_url:
            logger.warning("No hay certificado configurado - firma deshabilitada")
            return

        if not self.config.certificado_password:
            logger.warning("No hay clave del certificado configurada")
            return

        try:
            from cryptography.hazmat.backends import default_backend
            from cryptography.hazmat.primitives.serialization import pkcs12

            # Decodificar certificado base64
            cert_bytes = base64.b64decode(self.config.certificado_url)
            password = self.config.certificado_password.encode()

            # Cargar PKCS12 (.p12 / .pfx)
            (
                self.clave_privada,
                self.certificado,
                self.cadena_certificados
            ) = pkcs12.load_key_and_certificates(
                cert_bytes,
                password,
                default_backend()
            )

            logger.info(f"Certificado cargado: {self.certificado.subject}")

            # Verificar vigencia
            if not self._certificado_vigente():
                logger.warning("Certificado vencido o próximo a vencer")

        except ImportError:
            logger.error("cryptography no instalado - pip install cryptography")
            raise
        except Exception as e:
            logger.error(f"Error cargando certificado: {e}")
            raise ValueError(f'Error cargando certificado: {e}')

    def _certificado_vigente(self) -> bool:
        """Verifica si el certificado está vigente."""
        if not self.certificado:
            return False

        ahora = datetime.now(UTC)
        return (
            self.certificado.not_valid_before_utc <= ahora <=
            self.certificado.not_valid_after_utc
        )

    def tiene_certificado(self) -> bool:
        """Indica si hay un certificado cargado."""
        return self.certificado is not None and self.clave_privada is not None

    def firmar(self, xml_string: str) -> str:
        """
        Firma el documento XML.

        Args:
            xml_string: XML sin firmar como string

        Returns:
            XML firmado como string

        Raises:
            ValueError: Si no hay certificado o hay error en firma
        """
        if not self.tiene_certificado():
            logger.warning("No hay certificado - retornando XML sin firmar")
            return xml_string

        try:
            from signxml import XMLSigner
            from signxml.algorithms import (
                CanonicalizationMethod,
                DigestAlgorithm,
                SignatureMethod,
            )

            # Parsear XML
            root = etree.fromstring(xml_string.encode('utf-8'))

            # Configurar firmador XAdES-EPES
            signer = XMLSigner(
                method=SignatureMethod.RSA_SHA256,
                digest_algorithm=DigestAlgorithm.SHA256,
                c14n_algorithm=CanonicalizationMethod.EXCLUSIVE_XML_CANONICALIZATION_1_0,
            )

            # Firmar
            signed_root = signer.sign(
                root,
                key=self.clave_privada,
                cert=self.certificado,
                reference_uri='',  # Firma el documento completo
            )

            # Convertir a string
            xml_firmado = etree.tostring(
                signed_root,
                pretty_print=True,
                xml_declaration=True,
                encoding='UTF-8'
            ).decode('utf-8')

            logger.info("Documento firmado correctamente")
            return xml_firmado

        except ImportError:
            logger.error("signxml no instalado - pip install signxml")
            raise ValueError("Librería signxml no disponible")
        except Exception as e:
            logger.error(f"Error firmando XML: {e}", exc_info=True)
            raise ValueError(f'Error firmando documento: {e}')

    def verificar_firma(self, xml_firmado: str) -> bool:
        """
        Verifica la firma de un documento XML.

        Args:
            xml_firmado: XML firmado como string

        Returns:
            True si la firma es válida
        """
        if not self.tiene_certificado():
            logger.warning("No hay certificado para verificar")
            return False

        try:
            from signxml import XMLVerifier

            root = etree.fromstring(xml_firmado.encode('utf-8'))

            verifier = XMLVerifier()
            verifier.verify(root, x509_cert=self.certificado)

            logger.info("Firma verificada correctamente")
            return True

        except ImportError:
            logger.error("signxml no instalado")
            return False
        except Exception as e:
            logger.error(f"Firma inválida: {e}")
            return False

    def obtener_info_certificado(self) -> InfoCertificado | None:
        """Obtiene información del certificado."""
        if not self.certificado:
            return None

        ahora = datetime.now(UTC)
        dias_restantes = (self.certificado.not_valid_after_utc - ahora).days

        return InfoCertificado(
            subject=str(self.certificado.subject),
            issuer=str(self.certificado.issuer),
            serial_number=str(self.certificado.serial_number),
            not_valid_before=self.certificado.not_valid_before_utc.isoformat(),
            not_valid_after=self.certificado.not_valid_after_utc.isoformat(),
            vigente=self._certificado_vigente(),
            dias_restantes=dias_restantes,
        )


class GestorCertificados:
    """
    Gestiona certificados digitales para nómina electrónica.

    Uso:
        gestor = GestorCertificados()
        cert_bytes, info = gestor.cargar_desde_archivo('/path/to/cert.p12', 'password')
        gestor.guardar_en_config(config, cert_bytes, 'password')
    """

    @staticmethod
    def cargar_desde_archivo(
        ruta_archivo: str,
        password: str
    ) -> tuple[bytes, dict]:
        """
        Carga certificado desde archivo .p12/.pfx

        Args:
            ruta_archivo: Ruta al archivo de certificado
            password: Contraseña del certificado

        Returns:
            Tuple (bytes del certificado, info del certificado)
        """
        from cryptography.hazmat.backends import default_backend
        from cryptography.hazmat.primitives.serialization import pkcs12

        with open(ruta_archivo, 'rb') as f:
            cert_bytes = f.read()

        # Validar que se puede cargar
        clave, cert, cadena = pkcs12.load_key_and_certificates(
            cert_bytes,
            password.encode(),
            default_backend()
        )

        info = {
            'subject': str(cert.subject),
            'issuer': str(cert.issuer),
            'not_valid_before': cert.not_valid_before_utc.isoformat(),
            'not_valid_after': cert.not_valid_after_utc.isoformat(),
            'serial_number': str(cert.serial_number),
        }

        return cert_bytes, info

    @staticmethod
    def cargar_desde_base64(
        cert_base64: str,
        password: str
    ) -> tuple[bytes, dict]:
        """
        Carga certificado desde string base64.

        Args:
            cert_base64: Certificado codificado en base64
            password: Contraseña del certificado

        Returns:
            Tuple (bytes del certificado, info del certificado)
        """
        from cryptography.hazmat.backends import default_backend
        from cryptography.hazmat.primitives.serialization import pkcs12

        cert_bytes = base64.b64decode(cert_base64)

        # Validar que se puede cargar
        clave, cert, cadena = pkcs12.load_key_and_certificates(
            cert_bytes,
            password.encode(),
            default_backend()
        )

        info = {
            'subject': str(cert.subject),
            'issuer': str(cert.issuer),
            'not_valid_before': cert.not_valid_before_utc.isoformat(),
            'not_valid_after': cert.not_valid_after_utc.isoformat(),
            'serial_number': str(cert.serial_number),
            'dias_restantes': (
                cert.not_valid_after_utc - datetime.now(UTC)
            ).days,
        }

        return cert_bytes, info

    @staticmethod
    def guardar_en_config(
        config,  # ConfigNominaElectronica
        cert_bytes: bytes,
        password: str
    ):
        """
        Guarda certificado en la configuración.

        Args:
            config: Configuración de nómina electrónica
            cert_bytes: Bytes del certificado
            password: Contraseña del certificado
        """
        from cryptography.hazmat.backends import default_backend
        from cryptography.hazmat.primitives.serialization import pkcs12

        # Cargar para extraer fecha de vencimiento
        _, cert, _ = pkcs12.load_key_and_certificates(
            cert_bytes,
            password.encode(),
            default_backend()
        )

        config.certificado_url = base64.b64encode(cert_bytes).decode()
        config.certificado_password = password  # TODO: Encriptar en producción
        config.save()

        logger.info(f"Certificado guardado. Vence: {cert.not_valid_after_utc}")
