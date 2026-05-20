"""
Servicio LicenciaService - Gestión General de Licencias
Implementa lógica de negocio para gestión de licencias de empleados con impacto presupuestal
"""
from datetime import date, datetime

from apps.nomina.infrastructure.models.licencia import (
    EstadoLicencia,
    FuentePago,
    LicenciaEmpleado,
    TipoLicencia,
)


class LicenciaService:
    """
    Servicio de Gestión de Licencias

    Implementa gestión de licencias de empleados:
    - Creación, aprobación, activación y finalización de licencias
    - Validaciones según normativa colombiana
    - Cálculo de impacto presupuestal
    - Integración con reembolsos (EPS/ARL)
    - Consultas y reportes

    Métodos principales:
    - crear_solicitud()
    - aprobar_solicitud()
    - rechazar_solicitud()
    - activar_licencia()
    - finalizar_licencia()
    - obtener_licencias_activas_periodo()
    - calcular_dias_en_periodo()
    """

    def __init__(self, empresa_id: int):
        """
        Inicializa el servicio

        Args:
            empresa_id: ID de la empresa
        """
        self.empresa_id = empresa_id

    # ========================================
    # MÉTODOS DE GESTIÓN DE SOLICITUDES
    # ========================================

    def crear_solicitud(
        self,
        empleado_id: int,
        tipo_licencia: str,
        fecha_inicio: date,
        fecha_fin: date,
        motivo: str = '',
        usuario=None
    ) -> LicenciaEmpleado:
        """
        Crea una solicitud de licencia

        Args:
            empleado_id: ID del empleado
            tipo_licencia: Tipo de licencia
            fecha_inicio: Fecha de inicio
            fecha_fin: Fecha de finalización
            motivo: Motivo de la licencia
            usuario: Usuario que crea la solicitud

        Returns:
            LicenciaEmpleado: Licencia creada

        Raises:
            ValueError: Si los datos son inválidos
        """
        from apps.nomina.infrastructure.models.licencia import LicenciaEmpleado

        # Validaciones previas
        self._validar_fecha_inicio_fin(fecha_inicio, fecha_fin, tipo_licencia)

        # Calcular días
        dias_total = (fecha_fin - fecha_inicio).days + 1

        # Determinar si es remunerada según el tipo
        es_remunerada = self._licencia_es_remunerada(tipo_licencia)

        # Determinar fuente de pago según el tipo
        fuente_pago, requiere_reembolso = self._determinar_fuente_pago(tipo_licencia)

        # Crear licencia
        licencia = LicenciaEmpleado.objects.create(
            empresa_id=self.empresa_id,
            empleado_id=empleado_id,
            tipo_licencia=tipo_licencia,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            dias_total=dias_total,
            es_remunerada=es_remunerada,
            fuente_pago=fuente_pago,
            requiere_reembolso=requiere_reembolso,
            estado=EstadoLicencia.SOLICITADA,
            observaciones=motivo,
            solicitado_por=usuario
        )

        return licencia

    def aprobar_solicitud(self, licencia_id: int, usuario) -> None:
        """
        Aprueba una solicitud de licencia

        Args:
            licencia_id: ID de la licencia
            usuario: Usuario que aprueba

        Raises:
            ValueError: Si la licencia no está solicitada
        """
        from apps.nomina.infrastructure.models.licencia import EstadoLicencia, LicenciaEmpleado

        try:
            licencia = LicenciaEmpleado.objects.get(id=licencia_id, empresa_id=self.empresa_id)

            if licencia.estado != EstadoLicencia.SOLICITADA:
                raise ValueError(
                    f'Solo se pueden aprobar licencias en estado {EstadoLicencia.SOLICITADA}. '
                    f'Estado actual: {licencia.get_estado_display()}'
                )

            # Actualizar estado
            licencia.estado = EstadoLicencia.APROBADA
            licencia.aprobado_por = usuario
            licencia.fecha_aprobacion = datetime.now()
            licencia.save()

        except LicenciaEmpleado.DoesNotExist:
            raise ValueError(f'No existe licencia con ID {licencia_id}')

    def rechazar_solicitud(self, licencia_id: int, motivo: str, usuario) -> None:
        """
        Rechaza una solicitud de licencia

        Args:
            licencia_id: ID de la licencia
            motivo: Motivo del rechazo
            usuario: Usuario que rechaza

        Raises:
            ValueError: Si la licencia no está solicitada
        """
        from apps.nomina.infrastructure.models.licencia import EstadoLicencia, LicenciaEmpleado

        try:
            licencia = LicenciaEmpleado.objects.get(id=licencia_id, empresa_id=self.empresa_id)

            if licencia.estado != EstadoLicencia.SOLICITADA:
                raise ValueError(
                    f'Solo se pueden rechazar licencias en estado {EstadoLicencia.SOLICITADA}. '
                    f'Estado actual: {licencia.get_estado_display()}'
                )

            # Actualizar estado y motivo
            licencia.estado = EstadoLicencia.RECHAZADA
            licencia.motivo_rechazo = motivo
            licencia.save()

        except LicenciaEmpleado.DoesNotExist:
            raise ValueError(f'No existe licencia con ID {licencia_id}')

    def activar_licencia(self, licencia_id: int, usuario=None) -> None:
        """
        Activa una licencia aprobada

        Args:
            licencia_id: ID de la licencia
            usuario: Usuario que activa

        Raises:
            ValueError: Si la licencia no está aprobada
        """
        from apps.nomina.infrastructure.models.licencia import EstadoLicencia, LicenciaEmpleado

        try:
            licencia = LicenciaEmpleado.objects.get(id=licencia_id, empresa_id=self.empresa_id)

            if licencia.estado != EstadoLicencia.APROBADA:
                raise ValueError(
                    f'Solo se pueden activar licencias en estado {EstadoLicencia.APROBADA}. '
                    f'Estado actual: {licencia.get_estado_display()}'
                )

            licencia.activar()

        except LicenciaEmpleado.DoesNotExist:
            raise ValueError(f'No existe licencia con ID {licencia_id}')

    def finalizar_licencia(self, licencia_id: int, usuario=None) -> None:
        """
        Finaliza una licencia activa

        Args:
            licencia_id: ID de la licencia
            usuario: Usuario que finaliza

        Raises:
            ValueError: Si la licencia no está activa
        """
        from apps.nomina.infrastructure.models.licencia import EstadoLicencia, LicenciaEmpleado

        try:
            licencia = LicenciaEmpleado.objects.get(id=licencia_id, empresa_id=self.empresa_id)

            if licencia.estado != EstadoLicencia.ACTIVA:
                raise ValueError(
                    f'Solo se pueden finalizar licencias en estado {EstadoLicencia.ACTIVA}. '
                    f'Estado actual: {licencia.get_estado_display()}'
                )

            licencia.finalizar()

        except LicenciaEmpleado.DoesNotExist:
            raise ValueError(f'No existe licencia con ID {licencia_id}')

    # ========================================
    # MÉTODOS DE CONSULTA
    # ========================================

    def obtener_licencias_activas_periodo(self, periodo_id: int) -> list[LicenciaEmpleado]:
        """
        Obtiene licencias activas en un período de nómina

        Args:
            periodo_id: ID del período de nómina

        Returns:
            List[LicenciaEmpleado]: Lista de licencias activas en el período
        """
        from apps.nomina.infrastructure.models.licencia import EstadoLicencia, LicenciaEmpleado
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina

        try:
            periodo = PeriodoNomina.objects.get(id=periodo_id)

            licencias_activas = LicenciaEmpleado.objects.filter(
                empresa_id=self.empresa_id,
                empleado_id__in=periodo.empleados.all().values_list('empleado_id', flat=True),
                estado=EstadoLicencia.ACTIVA,
                fecha_inicio__gte=periodo.fecha_inicio,
                fecha_fin__lte=periodo.fecha_fin
            )

            return list(licencias_activas)

        except PeriodoNomina.DoesNotExist:
            return []

    def calcular_dias_en_periodo(self, licencia: LicenciaEmpleado, periodo_id: int) -> int:
        """
        Calcula días de una licencia dentro de un período específico

        Args:
            licencia: Licencia a evaluar
            periodo_id: ID del período de nómina

        Returns:
            int: Días de la licencia dentro del período
        """
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina

        try:
            periodo = PeriodoNomina.objects.get(id=periodo_id)

            # Intersecar licencia con período
            inicio_max = max(licencia.fecha_inicio, periodo.fecha_inicio)
            fin_min = min(licencia.fecha_fin, periodo.fecha_fin)

            if fin_min < inicio_max:
                return 0

            return (fin_min - inicio_max).days + 1

        except PeriodoNomina.DoesNotExist:
            return 0

    # ========================================
    # MÉTODOS PRIVADOS DE AYUDA
    # ========================================

    def _validar_fecha_inicio_fin(
        self,
        fecha_inicio: date,
        fecha_fin: date,
        tipo_licencia: str
    ) -> None:
        """
        Valida fechas de inicio y fin según tipo de licencia

        Args:
            fecha_inicio: Fecha de inicio
            fecha_fin: Fecha de fin
            tipo_licencia: Tipo de licencia

        Raises:
            ValueError: Si las fechas son inválidas
        """

        # Validar que fecha fin sea posterior a inicio
        if fecha_fin <= fecha_inicio:
            raise ValueError('La fecha de fin debe ser posterior a la fecha de inicio')

        # Validar días según tipo
        dias = (fecha_fin - fecha_inicio).days + 1

        if tipo_licencia == TipoLicencia.NO_REMUNERADA:
            # Máximo 30 días consecutivos
            if dias > 30:
                raise ValueError(f'Las licencias no remuneradas no pueden exceder 30 días consecutivos. Días: {dias}')

        elif tipo_licencia == TipoLicencia.MATERNIDAD:
            # Mínimo 126 días
            if dias < 126:
                raise ValueError(f'Las licencias de maternidad deben ser mínimo 126 días. Días: {dias}')

        elif tipo_licencia == TipoLicencia.PATERNIDAD:
            # Mínimo 14 días
            if dias < 14:
                raise ValueError(f'Las licencias de paternidad deben ser mínimo 14 días. Días: {dias}')

    def _licencia_es_remunerada(self, tipo_licencia: str) -> bool:
        """
        Determina si un tipo de licencia es remunerada

        Args:
            tipo_licencia: Tipo de licencia

        Returns:
            bool: True si es remunerada
        """

        tipos_no_remuneradas = [
            TipoLicencia.NO_REMUNERADA
        ]

        tipos_remunerados = [
            TipoLicencia.MATERNIDAD,
            TipoLicencia.PATERNIDAD,
            TipoLicencia.ENFERMEDAD_GENERAL,
            TipoLicencia.ACCIDENTE_TRABAJO,
            TipoLicencia.ENFERMEDAD_LABORAL,
            TipoLicencia.LUTO,
            TipoLicencia.CALAMIDAD,
        ]

        if tipo_licencia in tipos_no_remuneradas:
            return False
        elif tipo_licencia in tipos_remunerados:
            return True
        else:
            # Por defecto, remunerada
            return True

    def _determinar_fuente_pago(self, tipo_licencia: str) -> tuple:
        """
        Determina la fuente de pago y si requiere reembolso

        Args:
            tipo_licencia: Tipo de licencia

        Returns:
            tuple: (fuente_pago, requiere_reembolso)
        """

        if tipo_licencia == TipoLicencia.ENFERMEDAD_GENERAL:
            # EPS o MIXTO
            return (FuentePago.EPS, False)  # No requiere reembolso a empleador

        elif tipo_licencia in [TipoLicencia.ACCIDENTE_TRABAJO, TipoLicencia.ENFERMEDAD_LABORAL]:
            # ARL
            return (FuentePago.ARL, True)  # Requiere reembolso a empleador

        elif tipo_licencia in [TipoLicencia.MATERNIDAD, TipoLicencia.PATERNIDAD]:
            # Empleador
            return (FuentePago.EMPLEADOR, True)  # Requiere reembolso a empleador

        elif tipo_licencia == TipoLicencia.NO_REMUNERADA:
            # Sin pago
            return (FuentePago.SIN_PAGO, False)

        elif tipo_licencia in [TipoLicencia.LUTO, TipoLicencia.CALAMIDAD]:
            # Empleador
            return (FuentePago.EMPLEADOR, False)

        else:
            # Por defecto, empleador
            return (FuentePago.EMPLEADOR, False)
