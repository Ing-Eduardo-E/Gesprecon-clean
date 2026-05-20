"""
Servicio orquestador de Nómina Electrónica.

Coordina la generación, almacenamiento y envío de documentos
de nómina electrónica a la DIAN.

Flujo principal:
1. Recibir datos de NominaEmpleado
2. Generar XML según Anexo Técnico DIAN
3. Calcular CUNE
4. Almacenar documento en DocumentoNominaElectronica
5. Enviar a DIAN (opcional, puede ser diferido)
6. Registrar respuesta y actualizar estado
"""

import logging
from dataclasses import dataclass
from datetime import date

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


@dataclass
class ResultadoGeneracion:
    """Resultado de generación de documento electrónico."""

    exitoso: bool
    documento_id: int | None = None
    numero_documento: str = ''
    cune: str = ''
    mensaje: str = ''
    errores: list[str] = None

    def __post_init__(self):
        if self.errores is None:
            self.errores = []


@dataclass
class ResultadoEnvio:
    """Resultado de envío a DIAN."""

    exitoso: bool
    documento_id: int = 0
    numero_documento: str = ''
    cune: str = ''
    track_id: str = ''
    estado_dian: str = ''
    mensaje: str = ''
    errores: list[str] = None
    tiempo_ms: int = 0

    def __post_init__(self):
        if self.errores is None:
            self.errores = []


@dataclass
class ResumenGeneracionMasiva:
    """Resumen de generación masiva de documentos."""

    total_procesados: int = 0
    exitosos: int = 0
    fallidos: int = 0
    resultados: list[ResultadoGeneracion] = None

    def __post_init__(self):
        if self.resultados is None:
            self.resultados = []


class NominaElectronicaService:
    """
    Servicio principal para Nómina Electrónica.

    Uso:
        service = NominaElectronicaService(empresa_id)

        # Generar para un empleado
        resultado = service.generar_documento(nomina_empleado)

        # Generar masivamente para un periodo
        resultados = service.generar_documentos_periodo(periodo_id)

        # Enviar a DIAN
        resultado_envio = service.enviar_documento(documento_id)

        # Enviar todos los pendientes
        resultados = service.enviar_pendientes()
    """

    def __init__(self, empresa_id: int, anio_vigencia: int = None):
        """
        Inicializa el servicio.

        Args:
            empresa_id: ID de la empresa
            anio_vigencia: Año de la vigencia fiscal activa. Si es None,
                          se usa la vigencia ABIERTA de la empresa.

        Raises:
            ValueError: Si la empresa no tiene configuración
        """
        self.empresa_id = empresa_id
        self._config = None
        self._cliente_dian = None
        if anio_vigencia is not None:
            self.anio_vigencia = anio_vigencia
        else:
            from apps.comun.models import VigenciaFiscal
            vig = VigenciaFiscal.objects.filter(
                empresa_id=empresa_id, estado='ABIERTA'
            ).order_by('-anio').first()
            self.anio_vigencia = vig.anio if vig else date.today().year

    @property
    def config(self):
        """Obtiene la configuración de nómina electrónica (lazy load)."""
        if self._config is None:
            from apps.nomina.infrastructure.models import ConfigNominaElectronica

            try:
                self._config = ConfigNominaElectronica.objects.get(
                    empresa_id=self.empresa_id
                )
            except ConfigNominaElectronica.DoesNotExist:
                raise ValueError(
                    f'Empresa {self.empresa_id} no tiene configuración de nómina electrónica'
                )
        return self._config

    @property
    def cliente_dian(self):
        """Obtiene el cliente DIAN (lazy load)."""
        if self._cliente_dian is None:
            from apps.nomina.infrastructure.dian import ClienteDIAN

            self._cliente_dian = ClienteDIAN(ambiente=self.config.ambiente)
        return self._cliente_dian

    def validar_configuracion(self) -> tuple[bool, list[str]]:
        """
        Valida que la configuración de nómina electrónica esté completa.

        Returns:
            Tupla (valido, lista_errores)
        """
        errores = []

        if not self.config.habilitado:
            errores.append('Nómina electrónica no está habilitada')

        if not self.config.software_id:
            errores.append('Falta Software ID de DIAN')

        if not self.config.software_pin:
            errores.append('Falta Software PIN de DIAN')

        if not self.config.prefijo:
            errores.append('Falta prefijo de numeración')

        # Validar rango de numeración
        if self.config.rango_desde and self.config.rango_hasta:
            from apps.nomina.infrastructure.models import ConsecutivoNominaElectronica

            consecutivo = ConsecutivoNominaElectronica.objects.filter(
                empresa_id=self.empresa_id,
                tipo_documento='nomina',
                anio=self.anio_vigencia,
            ).first()

            if consecutivo and consecutivo.consecutivo_actual >= self.config.rango_hasta:
                errores.append('Rango de numeración agotado')

        return (len(errores) == 0, errores)

    @transaction.atomic
    def generar_documento(
        self,
        nomina_empleado,  # NominaEmpleado
        usuario=None,
        tipo_documento: str = 'nomina',
        documento_referencia: str = None,
        cune_referencia: str = None,
    ) -> ResultadoGeneracion:
        """
        Genera un documento de nómina electrónica.

        Args:
            nomina_empleado: Instancia de NominaEmpleado con datos calculados
            usuario: Usuario que genera el documento
            tipo_documento: 'nomina' o 'nota_ajuste'
            documento_referencia: Número del documento que se ajusta (para notas)
            cune_referencia: CUNE del documento que se ajusta (para notas)

        Returns:
            ResultadoGeneracion con los datos del documento creado
        """
        from apps.nomina.infrastructure.dian import GeneradorXMLNomina
        from apps.nomina.infrastructure.models import (
            ConsecutivoNominaElectronica,
            DocumentoNominaElectronica,
        )

        try:
            # Validar configuración
            valido, errores_config = self.validar_configuracion()
            if not valido:
                return ResultadoGeneracion(
                    exitoso=False,
                    mensaje='Configuración inválida',
                    errores=errores_config,
                )

            # Validar datos del empleado
            errores_empleado = self._validar_empleado(nomina_empleado.empleado)
            if errores_empleado:
                return ResultadoGeneracion(
                    exitoso=False,
                    mensaje='Datos de empleado incompletos',
                    errores=errores_empleado,
                )

            # Obtener siguiente consecutivo
            consecutivo_obj, _ = ConsecutivoNominaElectronica.objects.get_or_create(
                empresa_id=self.empresa_id,
                tipo_documento=tipo_documento,
                prefijo=self.config.prefijo,
                anio=self.anio_vigencia,
                defaults={'consecutivo_actual': self.config.rango_desde or 0}
            )
            numero = consecutivo_obj.siguiente()
            numero_completo = f"{self.config.prefijo}{numero}"

            # Generar XML
            # Obtener novedades del empleado para el periodo
            from apps.nomina.infrastructure.models.novedades import Novedad
            novedades_empleado = list(
                Novedad.objects.filter(
                    empleado=nomina_empleado.empleado,
                    periodo=nomina_empleado.periodo,
                    empresa_id=self.empresa_id,
                    estado='aplicada',
                )
            )

            generador = GeneradorXMLNomina(
                nomina_empleado=nomina_empleado,
                config=self.config,
                numero_documento=numero,
                prefijo=self.config.prefijo,
                tipo_documento=tipo_documento,
                documento_referencia=documento_referencia,
                cune_referencia=cune_referencia,
                novedades_empleado=novedades_empleado,
            )
            xml_documento = generador.generar()
            cune = generador.obtener_cune

            # Crear documento en BD
            documento = DocumentoNominaElectronica.objects.create(
                empresa_id=self.empresa_id,
                nomina_empleado=nomina_empleado,
                empleado=nomina_empleado.empleado,
                periodo=nomina_empleado.periodo,
                tipo_documento=tipo_documento,
                prefijo=self.config.prefijo,
                numero=numero,
                numero_completo=numero_completo,
                cune=cune,
                fecha_generacion=timezone.now(),
                fecha_emision=date.today(),
                fecha_inicio_pago=nomina_empleado.periodo.fecha_inicio,
                fecha_fin_pago=nomina_empleado.periodo.fecha_fin,
                fecha_pago=nomina_empleado.periodo.fecha_pago,
                devengados=nomina_empleado.total_devengados,
                deducciones=nomina_empleado.total_deducciones,
                total_pagar=nomina_empleado.neto_pagar,
                estado_dian='pendiente',
                xml_url=xml_documento,  # Guardamos el XML aquí temporalmente
            )

            # Si hay documento de referencia, vincularlo
            if documento_referencia:
                doc_ref = DocumentoNominaElectronica.objects.filter(
                    empresa_id=self.empresa_id,
                    numero_completo=documento_referencia,
                ).first()
                if doc_ref:
                    documento.documento_referencia = doc_ref
                    documento.save()

            logger.info(
                f"Documento NE generado: {numero_completo} - "
                f"Empleado: {nomina_empleado.empleado.codigo} - "
                f"CUNE: {cune[:20]}..."
            )

            return ResultadoGeneracion(
                exitoso=True,
                documento_id=documento.id,
                numero_documento=numero_completo,
                cune=cune,
                mensaje=f'Documento {numero_completo} generado correctamente',
            )

        except Exception as e:
            logger.error(f"Error generando documento NE: {e}", exc_info=True)
            return ResultadoGeneracion(
                exitoso=False,
                mensaje=str(e),
                errores=[str(e)],
            )

    def generar_documentos_periodo(
        self,
        periodo_id: int,
        usuario=None,
        empleados_ids: list[int] = None,
    ) -> ResumenGeneracionMasiva:
        """
        Genera documentos para todos los empleados de un periodo.

        Args:
            periodo_id: ID del periodo de nómina
            usuario: Usuario que genera
            empleados_ids: Lista opcional de IDs de empleados específicos

        Returns:
            ResumenGeneracionMasiva con resultados
        """
        from apps.nomina.infrastructure.models import NominaEmpleado

        # Obtener nóminas del periodo
        # Incluye 'pagado' porque DIAN permite reportar hasta 10 días
        # hábiles después del fin del periodo (Resolución 000013/2021)
        nominas = NominaEmpleado.objects.filter(
            empresa_id=self.empresa_id,
            periodo_id=periodo_id,
            estado__in=['calculado', 'revisado', 'aprobado', 'pagado'],
        ).select_related('empleado', 'empleado__beneficiario', 'periodo')

        if empleados_ids:
            nominas = nominas.filter(empleado_id__in=empleados_ids)

        # Excluir los que ya tienen documento
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica

        nominas_existentes = DocumentoNominaElectronica.objects.filter(
            empresa_id=self.empresa_id,
            periodo_id=periodo_id,
            tipo_documento='nomina',
        ).values_list('nomina_empleado_id', flat=True)

        nominas = nominas.exclude(id__in=nominas_existentes)

        resumen = ResumenGeneracionMasiva()

        for nomina in nominas:
            resultado = self.generar_documento(
                nomina_empleado=nomina,
                usuario=usuario,
            )
            resumen.resultados.append(resultado)
            resumen.total_procesados += 1

            if resultado.exitoso:
                resumen.exitosos += 1
            else:
                resumen.fallidos += 1

        return resumen

    @transaction.atomic
    def enviar_documento(self, documento_id: int) -> ResultadoEnvio:
        """
        Envía un documento a DIAN.

        Args:
            documento_id: ID del documento a enviar

        Returns:
            ResultadoEnvio con el resultado
        """
        from apps.nomina.infrastructure.dian import ValidadorRespuestaDIAN
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica

        try:
            documento = DocumentoNominaElectronica.objects.get(
                id=documento_id,
                empresa_id=self.empresa_id,
            )
        except DocumentoNominaElectronica.DoesNotExist:
            return ResultadoEnvio(
                exitoso=False,
                documento_id=documento_id,
                mensaje='Documento no encontrado',
                errores=['Documento no existe o no pertenece a esta empresa'],
            )

        # Validar que tiene XML
        if not documento.xml_url:
            return ResultadoEnvio(
                exitoso=False,
                documento_id=documento_id,
                numero_documento=documento.numero_completo,
                mensaje='Documento sin XML generado',
                errores=['El documento no tiene XML generado'],
            )

        try:
            # Incrementar contador de intentos
            documento.intentos_envio += 1
            documento.save()

            # Firmar XML si no está firmado
            xml_a_enviar = documento.xml_url
            if not documento.xml_firmado_url:
                try:
                    from apps.nomina.infrastructure.dian import FirmadorXML
                    firmador = FirmadorXML(self.config)
                    if firmador.tiene_certificado():
                        xml_firmado = firmador.firmar(documento.xml_url)
                        documento.xml_firmado_url = xml_firmado
                        documento.save()
                        xml_a_enviar = xml_firmado
                        logger.info(f"Documento {documento.numero_completo} firmado correctamente")
                    else:
                        logger.warning("No hay certificado configurado - enviando sin firma")
                except Exception as e:
                    logger.warning(f"Error firmando documento: {e} - enviando sin firma")
            else:
                xml_a_enviar = documento.xml_firmado_url

            # Preparar nombre de archivo
            nit_limpio = ''.join(filter(str.isdigit, documento.empresa.nit))
            nombre_archivo = f"ni_{nit_limpio}_{documento.numero}.xml"

            # Enviar a DIAN
            respuesta = self.cliente_dian.enviar_documento(
                xml_firmado=xml_a_enviar,
                nombre_archivo=nombre_archivo,
                software_id=self.config.software_id,
                test_set_id=self.config.test_set_id if self.config.ambiente == 'pruebas' else None,
            )

            # Actualizar documento con respuesta
            documento.fecha_envio = timezone.now()
            documento.fecha_respuesta = timezone.now()
            documento.track_id = respuesta.track_id or ''
            documento.codigo_respuesta = respuesta.codigo
            documento.mensaje_respuesta = respuesta.mensaje
            documento.errores = [e for e in respuesta.errores] if respuesta.errores else []

            if respuesta.exitoso:
                documento.estado_dian = 'aceptado'
                documento.cune = respuesta.cune or documento.cune
                mensaje = 'Documento aceptado por DIAN'
            elif ValidadorRespuestaDIAN.esta_procesando(respuesta):
                documento.estado_dian = 'enviado'
                mensaje = 'Documento enviado, en procesamiento'
            else:
                documento.estado_dian = 'rechazado'
                documento.ultimo_error = respuesta.mensaje
                mensaje = f'Documento rechazado: {respuesta.mensaje}'

            documento.save()

            errores_legibles = ValidadorRespuestaDIAN.extraer_errores_legibles(respuesta)

            logger.info(
                f"Envío NE {documento.numero_completo}: "
                f"Estado={documento.estado_dian}, "
                f"Código={respuesta.codigo}"
            )

            return ResultadoEnvio(
                exitoso=respuesta.exitoso or ValidadorRespuestaDIAN.esta_procesando(respuesta),
                documento_id=documento.id,
                numero_documento=documento.numero_completo,
                cune=documento.cune or '',
                track_id=respuesta.track_id or '',
                estado_dian=documento.estado_dian,
                mensaje=mensaje,
                errores=errores_legibles,
                tiempo_ms=respuesta.tiempo_ms,
            )

        except Exception as e:
            logger.error(f"Error enviando documento {documento_id}: {e}", exc_info=True)

            documento.estado_dian = 'error'
            documento.ultimo_error = str(e)
            documento.save()

            return ResultadoEnvio(
                exitoso=False,
                documento_id=documento_id,
                numero_documento=documento.numero_completo,
                estado_dian='error',
                mensaje=str(e),
                errores=[str(e)],
            )

    def enviar_pendientes(
        self,
        limite: int = 50,
        periodo_id: int = None,
    ) -> list[ResultadoEnvio]:
        """
        Envía todos los documentos pendientes de envío.

        Args:
            limite: Máximo de documentos a enviar
            periodo_id: ID de periodo específico (opcional)

        Returns:
            Lista de ResultadoEnvio
        """
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica

        query = DocumentoNominaElectronica.objects.filter(
            empresa_id=self.empresa_id,
            estado_dian='pendiente',
        ).order_by('created_at')

        if periodo_id:
            query = query.filter(periodo_id=periodo_id)

        documentos = query[:limite]
        resultados = []

        for doc in documentos:
            resultado = self.enviar_documento(doc.id)
            resultados.append(resultado)

        return resultados

    def consultar_estado_dian(self, documento_id: int) -> ResultadoEnvio:
        """
        Consulta el estado de un documento en DIAN.

        Args:
            documento_id: ID del documento

        Returns:
            ResultadoEnvio con el estado actualizado
        """
        from apps.nomina.infrastructure.dian import ValidadorRespuestaDIAN
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica

        try:
            documento = DocumentoNominaElectronica.objects.get(
                id=documento_id,
                empresa_id=self.empresa_id,
            )
        except DocumentoNominaElectronica.DoesNotExist:
            return ResultadoEnvio(
                exitoso=False,
                documento_id=documento_id,
                mensaje='Documento no encontrado',
            )

        if not documento.track_id:
            return ResultadoEnvio(
                exitoso=False,
                documento_id=documento_id,
                numero_documento=documento.numero_completo,
                mensaje='Documento no tiene track_id para consultar',
            )

        try:
            respuesta = self.cliente_dian.consultar_estado(documento.track_id)

            # Actualizar estado
            documento.fecha_respuesta = timezone.now()
            documento.codigo_respuesta = respuesta.codigo
            documento.mensaje_respuesta = respuesta.mensaje

            if respuesta.exitoso:
                documento.estado_dian = 'aceptado'
                documento.cune = respuesta.cune or documento.cune
            elif not ValidadorRespuestaDIAN.esta_procesando(respuesta):
                documento.estado_dian = 'rechazado'
                documento.ultimo_error = respuesta.mensaje

            documento.save()

            return ResultadoEnvio(
                exitoso=respuesta.exitoso,
                documento_id=documento.id,
                numero_documento=documento.numero_completo,
                cune=documento.cune or '',
                track_id=documento.track_id,
                estado_dian=documento.estado_dian,
                mensaje=respuesta.mensaje,
                errores=ValidadorRespuestaDIAN.extraer_errores_legibles(respuesta),
                tiempo_ms=respuesta.tiempo_ms,
            )

        except Exception as e:
            logger.error(f"Error consultando estado: {e}", exc_info=True)
            return ResultadoEnvio(
                exitoso=False,
                documento_id=documento_id,
                numero_documento=documento.numero_completo,
                mensaje=str(e),
                errores=[str(e)],
            )

    def generar_nota_ajuste(
        self,
        documento_original_id: int,
        nomina_empleado,  # NominaEmpleado con valores corregidos
        usuario=None,
        tipo_nota: str = 'reemplazo',
    ) -> ResultadoGeneracion:
        """
        Genera una nota de ajuste para un documento existente.

        Args:
            documento_original_id: ID del documento a ajustar
            nomina_empleado: NominaEmpleado con los valores correctos
            usuario: Usuario que genera
            tipo_nota: 'reemplazo' o 'eliminacion'

        Returns:
            ResultadoGeneracion con la nota de ajuste
        """
        from apps.nomina.infrastructure.models import DocumentoNominaElectronica

        try:
            doc_original = DocumentoNominaElectronica.objects.get(
                id=documento_original_id,
                empresa_id=self.empresa_id,
            )
        except DocumentoNominaElectronica.DoesNotExist:
            return ResultadoGeneracion(
                exitoso=False,
                mensaje='Documento original no encontrado',
            )

        if doc_original.estado_dian != 'aceptado':
            return ResultadoGeneracion(
                exitoso=False,
                mensaje='Solo se pueden ajustar documentos aceptados por DIAN',
            )

        # Determinar tipo_documento según tipo_nota
        tipo_documento = 'nota_eliminacion' if tipo_nota == 'eliminacion' else 'nota_ajuste'

        return self.generar_documento(
            nomina_empleado=nomina_empleado,
            usuario=usuario,
            tipo_documento=tipo_documento,
            documento_referencia=doc_original.numero_completo,
            cune_referencia=doc_original.cune,
        )

    def _validar_empleado(self, empleado) -> list[str]:
        """Valida que el empleado tenga los datos necesarios."""
        errores = []

        if not empleado.numero_identificacion:
            errores.append('Empleado sin número de identificación')

        beneficiario = empleado.beneficiario
        if not beneficiario.primer_nombre:
            errores.append('Empleado sin primer nombre')

        if not beneficiario.primer_apellido:
            errores.append('Empleado sin primer apellido')

        if not empleado.fecha_ingreso:
            errores.append('Empleado sin fecha de ingreso')

        if not empleado.salario_base or empleado.salario_base <= 0:
            errores.append('Empleado sin salario base válido')

        return errores

    def obtener_estadisticas_periodo(self, periodo_id: int) -> dict:
        """
        Obtiene estadísticas de documentos electrónicos de un periodo.

        Args:
            periodo_id: ID del periodo

        Returns:
            Diccionario con estadísticas
        """
        from apps.nomina.infrastructure.models import (
            DocumentoNominaElectronica,
            NominaEmpleado,
        )
        from django.db.models import Count, Sum

        # Total de nóminas elegibles para NE (excluye pendiente y anulado)
        total_nominas = NominaEmpleado.objects.filter(
            empresa_id=self.empresa_id,
            periodo_id=periodo_id,
            estado__in=['calculado', 'revisado', 'aprobado', 'pagado'],
        ).count()

        # Documentos por estado
        documentos = DocumentoNominaElectronica.objects.filter(
            empresa_id=self.empresa_id,
            periodo_id=periodo_id,
            tipo_documento='nomina',
        )

        por_estado = documentos.values('estado_dian').annotate(
            cantidad=Count('id')
        )

        # Totales
        totales_raw = documentos.aggregate(
            total_devengados=Sum('devengados'),
            total_deducciones=Sum('deducciones'),
            total_pagar=Sum('total_pagar'),
        )

        # Mapear claves y asegurar defaults (Sum retorna None sin registros)
        estados_dict = {e['estado_dian']: e['cantidad'] for e in por_estado}

        return {
            'total_nominas': total_nominas,
            'total_documentos': documentos.count(),
            'pendientes_generar': total_nominas - documentos.count(),
            'por_estado': {
                'pendiente': estados_dict.get('pendiente', 0),
                'generado': estados_dict.get('generado', 0),
                'enviado': estados_dict.get('enviado', 0),
                'procesando': estados_dict.get('procesando', 0),
                'aceptado': estados_dict.get('aceptado', 0),
                'rechazado': estados_dict.get('rechazado', 0),
                'error': estados_dict.get('error', 0),
            },
            'totales': {
                'devengados': totales_raw['total_devengados'] or 0,
                'deducciones': totales_raw['total_deducciones'] or 0,
                'total_pagar': totales_raw['total_pagar'] or 0,
            },
        }
