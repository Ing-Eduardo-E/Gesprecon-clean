"""
Servicio ReembolsoService - Gestión de Reembolsos EPS/ARL
Implementa lógica de negocio para gestión de reembolsos a empleador
"""
from datetime import date

from apps.nomina.infrastructure.models.licencia import LicenciaEmpleado
from apps.nomina.infrastructure.models.reembolso import (
    DetalleReembolso,
    DocumentoReembolso,
    EstadoDetalleReembolso,
    EstadoDocumentoReembolso,
    TipoReembolso,
)
from django.db import transaction


class ReembolsoService:
    """
    Servicio de Gestión de Reembolsos

    Implementa gestión de reembolsos de EPS/ARL a empleador:
    - Generación de documentos de reembolso (agrupa licencias)
    - Seguimiento de estados (pendiente → enviado → recibido)
    - Control de valores solicitados y recibidos
    - Radicación en EPS/ARL
    - Integración con licencias

    Métodos principales:
    - generar_documento_reembolso()
    - agregar_licencia()
    - registrar_respuesta()
    - registrar_rechazo()
    - obtener_reembolsos_periodo()
    """

    def __init__(self, empresa_id: int):
        """
        Inicializa el servicio

        Args:
            empresa_id: ID de la empresa
        """
        self.empresa_id = empresa_id

    # ========================================
    # MÉTODOS DE GESTIÓN DE DOCUMENTOS
    # ========================================

    @transaction.atomic
    def generar_documento_reembolso(
        self,
        mes: int,
        anio: int,
        tipo: str,
        usuario=None
    ) -> DocumentoReembolso:
        """
        Genera un documento de reembolso para seguimiento

        Args:
            mes: Mes del reembolso (1-12)
            anio: Año fiscal del reembolso
            tipo: Tipo de reembolso (EPS o ARL)
            usuario: Usuario que genera el documento

        Returns:
            DocumentoReembolso: Documento creado
        """
        from apps.comun.models import VigenciaFiscal
        from apps.nomina.infrastructure.models.reembolso import DocumentoReembolso

        # Obtener vigencia
        vigencia = VigenciaFiscal.objects.filter(
            empresa_id=self.empresa_id,
            anio=anio
        ).first()

        if not vigencia:
            raise ValueError(f'No existe vigencia fiscal para el año {anio}')

        # Generar código único
        tipo_sigla = 'EPS' if tipo == TipoReembolso.EPS else 'ARL'
        codigo = f'REEM-{anio}-{mes:02d}-{tipo_sigla}-{self._obtener_numero_consecutivo(tipo, anio, mes)}'

        # Crear documento de reembolso
        documento = DocumentoReembolso.objects.create(
            empresa_id=self.empresa_id,
            vigencia=vigencia,
            anio=anio,
            mes=mes,
            tipo_reembolso=tipo,
            codigo_documento=codigo,
            fecha_solicitud=date.today(),
            estado=EstadoDocumentoReembolso.PENDIENTE,
            creado_por=usuario
        )

        return documento

    def agregar_licencia(self, documento_id: int, licencia_id: int) -> DetalleReembolso:
        """
        Agrega una licencia a un documento de reembolso

        Args:
            documento_id: ID del documento de reembolso
            licencia_id: ID de la licencia

        Returns:
            DetalleReembolso: Detalle creado

        Raises:
            ValueError: Si la licencia no requiere reembolso
        """
        from apps.nomina.infrastructure.models.licencia import LicenciaEmpleado
        from apps.nomina.infrastructure.models.reembolso import DetalleReembolso, DocumentoReembolso

        try:
            documento = DocumentoReembolso.objects.get(id=documento_id, empresa_id=self.empresa_id)
            licencia = LicenciaEmpleado.objects.get(id=licencia_id, empresa_id=self.empresa_id)

            # Validar que la licencia requiera reembolso
            if not licencia.requiere_reembolso:
                raise ValueError(
                    f'La licencia {licencia.get_tipo_licencia_display()} no requiere reembolso. '
                    f'Solo se agregan licencias con requiere_reembolso=True.'
                )

            # Calcular valor reclamado (usar el valor de licencia)
            valor_reclamado = licencia.reembolso_solicitado or 0

            # Crear detalle de reembolso
            detalle = DetalleReembolso.objects.create(
                documento_reembolso=documento,
                licencia=licencia,
                empleado=licencia.empleado,
                dias_reclamados=licencia.dias_total,
                valor_reclamado=valor_reclamado,
                estado=EstadoDetalleReembolso.PENDIENTE
            )

            # Actualizar totales del documento
            documento.agregar_licencia(licencia)

            return detalle

        except DocumentoReembolso.DoesNotExist:
            raise ValueError(f'No existe documento de reembolso con ID {documento_id}')
        except LicenciaEmpleado.DoesNotExist:
            raise ValueError(f'No existe licencia con ID {licencia_id}')

    def registrar_respuesta(
        self,
        documento_id: int,
        valor_recibido: float,
        observaciones: str = '',
        usuario=None
    ) -> None:
        """
        Registra respuesta de EPS/ARL para un documento completo

        Args:
            documento_id: ID del documento de reembolso
            valor_recibido: Valor total recibido
            observaciones: Observaciones de la respuesta
            usuario: Usuario que registra la respuesta

        Raises:
            ValueError: Si el documento no está enviado
        """
        from apps.nomina.infrastructure.models.reembolso import (
            DocumentoReembolso,
            EstadoDocumentoReembolso,
        )

        try:
            documento = DocumentoReembolso.objects.get(id=documento_id, empresa_id=self.empresa_id)

            if documento.estado != EstadoDocumentoReembolso.ENVIADO:
                raise ValueError(
                    f'Solo se pueden registrar respuestas de documentos en estado {EstadoDocumentoReembolso.ENVIADO}. '
                    f'Estado actual: {documento.get_estado_display()}'
                )

            # Registrar respuesta
            documento.registrar_respuesta(valor_recibido, observaciones, usuario)

        except DocumentoReembolso.DoesNotExist:
            raise ValueError(f'No existe documento de reembolso con ID {documento_id}')

    def registrar_rechazo(
        self,
        detalle_id: int,
        observaciones: str,
        usuario=None
    ) -> None:
        """
        Registra rechazo de EPS/ARL para un detalle individual

        Args:
            detalle_id: ID del detalle de reembolso
            observaciones: Motivo del rechazo
            usuario: Usuario que registra el rechazo

        Raises:
            ValueError: Si el detalle no está pendiente
        """
        from apps.nomina.infrastructure.models.reembolso import DetalleReembolso

        try:
            detalle = DetalleReembolso.objects.get(id=detalle_id)

            if detalle.estado != EstadoDetalleReembolso.PENDIENTE:
                raise ValueError(
                    f'Solo se pueden registrar rechazos de detalles en estado {EstadoDetalleReembolso.PENDIENTE}. '
                    f'Estado actual: {detalle.get_estado_display()}'
                )

            # Registrar rechazo
            detalle.registrar_rechazo(observaciones)

        except DetalleReembolso.DoesNotExist:
            raise ValueError(f'No existe detalle de reembolso con ID {detalle_id}')

    # ========================================
    # MÉTODOS DE CONSULTA
    # ========================================

    def obtener_reembolsos_periodo(self, periodo_id: int) -> list[DocumentoReembolso]:
        """
        Obtiene documentos de reembolso de un período de nómina

        Args:
            periodo_id: ID del período de nómina

        Returns:
            List[DocumentoReembolso]: Lista de documentos de reembolso
        """
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        from apps.nomina.infrastructure.models.reembolso import DocumentoReembolso

        try:
            periodo = PeriodoNomina.objects.get(id=periodo_id)

            documentos = DocumentoReembolso.objects.filter(
                empresa_id=self.empresa_id,
                anio=periodo.anio,
                mes=periodo.mes
            )

            return list(documentos)

        except PeriodoNomina.DoesNotExist:
            return []

    def obtener_licencias_pendientes_reembolso(self) -> list[LicenciaEmpleado]:
        """
        Obtiene licencias que requieren reembolso pero no tienen documento

        Returns:
            List[LicenciaEmpleado]: Lista de licencias pendientes de reembolso
        """
        from apps.nomina.infrastructure.models.licencia import LicenciaEmpleado

        licencias_pendientes = LicenciaEmpleado.objects.filter(
            empresa_id=self.empresa_id,
            requiere_reembolso=True,
            documento_reembolso__isnull=True,
            estado__in=[LicenciaEmpleado.EstadoLicencia.APROBADA, LicenciaEmpleado.EstadoLicencia.ACTIVA, LicenciaEmpleado.EstadoLicencia.FINALIZADA]
        )

        return list(licencias_pendientes)

    # ========================================
    # MÉTODOS PRIVADOS DE AYUDA
    # ========================================

    def _obtener_numero_consecutivo(self, tipo: str, anio: int, mes: int) -> int:
        """
        Obtiene número consecutivo de reembolsos del tipo-año-mes

        Args:
            tipo: Tipo de reembolso (EPS o ARL)
            anio: Año fiscal
            mes: Mes (1-12)

        Returns:
            int: Número consecutivo siguiente
        """
        from apps.nomina.infrastructure.models.reembolso import DocumentoReembolso

        # Obtener documentos existentes del tipo-año-mes
        documentos_existentes = DocumentoReembolso.objects.filter(
            empresa_id=self.empresa_id,
            tipo_reembolso=tipo,
            anio=anio,
            mes=mes
        ).count()

        # Número consecutivo siguiente
        return documentos_existentes + 1
