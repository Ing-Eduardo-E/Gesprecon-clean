"""
Servicio CDPAutomaticoService - Generación Automática de CDPs Anuales
Implementa lógica de negocio para generación de CDPs anuales para nómina
"""
from datetime import date
from decimal import Decimal

from apps.nomina.infrastructure.models.cdp_anual import (
    CDPNominaAnual,
    EstadoCDPAnual,
    TipoApropiacionCDP,
)
from apps.nomina.infrastructure.models.empleados import Empleado
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from apps.nomina.infrastructure.models.propuesta_cdp_anual import (
    EstadoPropuestaCDP,
    PropuestaCDPAnual,
    TipoCDPAnual,
)
from django.db import transaction


class CDPAutomaticoService:
    """
    Servicio de Generación Automática de CDPs Anuales

    Implementa generación de CDPs anuales para nómina:
    - Cálculo automático de totales anuales
    - Distribución por centros de costos
    - Generación de propuestas para revisión
    - Creación de CDPs oficiales desde propuestas
    - Validación de parámetros y empleados

    Lógica de Cálculo:
    - Salarios anuales: salario_mensual × 12 × num_empleados
    - Aportes patronales: salarios × porcentaje_aportes
    - Parafiscales: salarios × porcentaje_parafiscales
    - Distribución por centros: según centro de cada empleado

    Métodos principales:
    - generar_propuesta_cdp_anual()
    - _calcular_totales_anuales()
    - crear_cdp_anual_desde_propuesta()
    - aprobar_propuesta_y_crear_cdps()
    """

    def __init__(self, empresa_id: int):
        """
        Inicializa el servicio

        Args:
            empresa_id: ID de la empresa
        """
        self.empresa_id = empresa_id

    # ========================================
    # MÉTODOS DE GENERACIÓN DE PROPUESTAS
    # ========================================

    @transaction.atomic
    def generar_propuesta_cdp_anual(
        self,
        anio: int,
        tipo_cdp: str,
        usuario=None
    ) -> PropuestaCDPAnual:
        """
        Genera una propuesta de CDP anual

        Args:
            anio: Año fiscal
            tipo_cdp: Tipo de CDP (SALARIOS_JORNALES o APORTES_PATRONALES)
            usuario: Usuario que genera la propuesta

        Returns:
            PropuestaCDPAnual: Propuesta generada

        Raises:
            ValueError: Si no hay empleados o parámetros no configurados
        """
        from apps.comun.models import VigenciaFiscal

        # Obtener vigencia
        vigencia = VigenciaFiscal.objects.filter(
            empresa_id=self.empresa_id,
            anio=anio
        ).first()

        if not vigencia:
            raise ValueError(f'No existe vigencia fiscal para el año {anio}')

        # Validar que no exista propuesta previa
        propuesta_existente = PropuestaCDPAnual.objects.filter(
            empresa_id=self.empresa_id,
            vigencia=vigencia,
            anio=anio,
            tipo_cdp=tipo_cdp,
            estado__in=[
                EstadoPropuestaCDP.BORRADOR,
                EstadoPropuestaCDP.PARA_REVISION
            ]
        ).first()

        if propuesta_existente:
            raise ValueError(
                f'Ya existe una propuesta de CDP {tipo_cdp} para el año {anio} '
                f'en estado {propuesta_existente.get_estado_display()}. '
                f'Use esa propuesta o rechácela primero.'
            )

        # Obtener empleados activos
        empleados_activos = Empleado.objects.filter(
            empresa_id=self.empresa_id,
            estado=Empleado.EstadoEmpleado.ACTIVO
        )

        if empleados_activos.count() == 0:
            raise ValueError('No hay empleados activos para generar la propuesta')

        # Calcular totales anuales
        calculos = self._calcular_totales_anuales(empleados_activos, anio, tipo_cdp)

        # Si existe una propuesta rechazada (unique_together impide crear nueva),
        # reutilizarla actualizando sus valores y reseteando a BORRADOR
        propuesta_rechazada = PropuestaCDPAnual.objects.filter(
            empresa_id=self.empresa_id,
            vigencia=vigencia,
            anio=anio,
            tipo_cdp=tipo_cdp,
            estado=EstadoPropuestaCDP.RECHAZADA,
        ).first()

        if propuesta_rechazada:
            propuesta_rechazada.estado = EstadoPropuestaCDP.BORRADOR
            propuesta_rechazada.valor_total_propuesto = calculos['valor_total']
            propuesta_rechazada.valor_salarios_jornales = calculos['valor_salarios_jornales']
            propuesta_rechazada.valor_aportes_patronales = calculos['valor_aportes_patronales']
            propuesta_rechazada.valor_parafiscales = calculos['valor_parafiscales']
            propuesta_rechazada.distribucion_centros = calculos['distribucion_centros']
            propuesta_rechazada.num_empleados_considerados = calculos['num_empleados']
            propuesta_rechazada.empleados_ids = calculos['empleados_ids']
            if usuario:
                propuesta_rechazada.creado_por = usuario
            propuesta_rechazada.save()
            return propuesta_rechazada

        # Crear propuesta
        propuesta = PropuestaCDPAnual.objects.create(
            empresa_id=self.empresa_id,
            vigencia=vigencia,
            anio=anio,
            tipo_cdp=tipo_cdp,
            estado=EstadoPropuestaCDP.BORRADOR,
            valor_total_propuesto=calculos['valor_total'],
            valor_salarios_jornales=calculos['valor_salarios_jornales'],
            valor_aportes_patronales=calculos['valor_aportes_patronales'],
            valor_parafiscales=calculos['valor_parafiscales'],
            distribucion_centros=calculos['distribucion_centros'],
            num_empleados_considerados=calculos['num_empleados'],
            empleados_ids=calculos['empleados_ids'],
            creado_por=usuario
        )

        return propuesta

    @transaction.atomic
    def crear_cdp_anual_desde_propuesta(
        self,
        propuesta_id: int,
        usuario=None
    ) -> CDPNominaAnual:
        """
        Crea CDP oficial desde propuesta

        Args:
            propuesta_id: ID de la propuesta
            usuario: Usuario que crea el CDP

        Returns:
            CDPNominaAnual: CDP oficial creado

        Raises:
            ValueError: Si la propuesta no está aprobada
        """

        try:
            propuesta = PropuestaCDPAnual.objects.get(
                id=propuesta_id,
                empresa_id=self.empresa_id
            )

            if propuesta.estado != EstadoPropuestaCDP.APROBADA:
                raise ValueError(
                    f'Solo se pueden crear CDPs desde propuestas aprobadas. '
                    f'Estado actual: {propuesta.get_estado_display()}'
                )

            # Determinar tipo de apropiación según tipo de CDP
            if propuesta.tipo_cdp == TipoCDPAnual.SALARIOS_JORNALES:
                tipo_apropiacion = TipoApropiacionCDP.SERVICIOS_PERSONALES
            else:
                tipo_apropiacion = TipoApropiacionCDP.CONTRIBUCIONES_NOMINA

            # Generar código único
            sigla = 'SAL' if propuesta.tipo_cdp == TipoCDPAnual.SALARIOS_JORNALES else 'APORT'
            codigo = f'CDP-NOM-{propuesta.anio}-{sigla}-{self._obtener_numero_consecutivo(propuesta.anio, propuesta.tipo_cdp)}'

            # Crear CDP oficial
            cdp = CDPNominaAnual.objects.create(
                empresa_id=self.empresa_id,
                vigencia=propuesta.vigencia,
                anio=propuesta.anio,
                tipo_apropiacion=tipo_apropiacion,
                valor_anual=propuesta.valor_total_propuesto,
                codigo_documento=codigo,
                fecha_expedicion=date.today(),
                estado=EstadoCDPAnual.ELABORADO,
                creado_por=usuario
            )

            # Vincular propuesta con CDP
            propuesta.marcar_cdps_creados(cdp.id)

            return cdp

        except PropuestaCDPAnual.DoesNotExist:
            raise ValueError(f'No existe propuesta de CDP con ID {propuesta_id}')

    @transaction.atomic
    def aprobar_propuesta_y_crear_cdps(
        self,
        propuesta_id: int,
        usuario=None
    ) -> list[CDPNominaAnual]:
        """
        Aprueba propuesta y crea CDPs oficiales

        Args:
            propuesta_id: ID de la propuesta
            usuario: Usuario que aprueba

        Returns:
            List[CDPNominaAnual]: CDPs creados

        Raises:
            ValueError: Si la propuesta no puede aprobarse
        """
        try:
            propuesta = PropuestaCDPAnual.objects.get(
                id=propuesta_id,
                empresa_id=self.empresa_id
            )

            # Aprobar propuesta
            propuesta.aprobar_propuesta(usuario)

            # Crear CDP oficial
            cdp = self.crear_cdp_anual_desde_propuesta(propuesta_id, usuario)

            return [cdp]

        except PropuestaCDPAnual.DoesNotExist:
            raise ValueError(f'No existe propuesta de CDP con ID {propuesta_id}')

    # ========================================
    # MÉTODOS DE CÁLCULO
    # ========================================

    def _calcular_totales_anuales(
        self,
        empleados: list[Empleado],
        anio: int,
        tipo_cdp: str
    ) -> dict:
        """
        Calcula totales anuales para nómina

        Args:
            empleados: Lista de empleados
            anio: Año fiscal
            tipo_cdp: Tipo de CDP

        Returns:
            Dict: Cálculos detallados

        Estructura:
        {
            'valor_total': Decimal,
            'valor_salarios_jornales': Decimal,
            'valor_aportes_patronales': Decimal,
            'valor_parafiscales': Decimal,
            'distribucion_centros': dict,
            'num_empleados': int,
            'empleados_ids': list,
        }
        """
        # Obtener parámetros de nómina
        try:
            parametros = ParametroNomina.objects.get(
                empresa_id=self.empresa_id,
                anio=anio
            )
        except ParametroNomina.DoesNotExist:
            raise ValueError(
                'No existen parámetros de nómina configurados para el año {anio}. '
                'Configure los parámetros generales antes de generar CDPs.'
            )

        # Inicializar acumuladores
        valor_total_salarios = Decimal('0')
        valor_total_aportes = Decimal('0')
        valor_total_parafiscales = Decimal('0')
        distribucion_centros = {}

        # Calcular por cada empleado
        empleados_ids = []
        for empleado in empleados:
            salario_mensual = Decimal(str(empleado.salario_base or 0))

            # Calcular salario anual (12 meses)
            salario_anual = salario_mensual * 12

            # Sumar al total de salarios
            valor_total_salarios += salario_anual

            # Calcular aportes patronales (según parámetros)
            aportes_patronales = self._calcular_aportes_patronales(
                salario_anual, parametros
            )
            valor_total_aportes += aportes_patronales

            # Calcular parafiscales (según parámetros)
            parafiscales = self._calcular_parafiscales(
                salario_anual, parametros
            )
            valor_total_parafiscales += parafiscales

            # Distribuir por centro de costos
            centro = empleado.centro_costo or 'SIN CENTRO'
            if centro not in distribucion_centros:
                distribucion_centros[centro] = {
                    'valor': Decimal('0'),
                    'num_empleados': 0
                }

            # Si es CDP de salarios, usar salarios
            if tipo_cdp == TipoCDPAnual.SALARIOS_JORNALES:
                valor_empleado = salario_anual
            else:
                # Si es CDP de aportes, usar aportes + parafiscales
                valor_empleado = aportes_patronales + parafiscales

            distribucion_centros[centro]['valor'] += valor_empleado
            distribucion_centros[centro]['num_empleados'] += 1

            empleados_ids.append(empleado.id)

        # Calcular valor total según tipo de CDP
        if tipo_cdp == TipoCDPAnual.SALARIOS_JORNALES:
            valor_total = valor_total_salarios
            valor_salarios_jornales = valor_total_salarios
            valor_aportes = Decimal('0')
            valor_parafiscales_calc = Decimal('0')
        else:
            valor_total = valor_total_aportes + valor_total_parafiscales
            valor_salarios_jornales = Decimal('0')
            valor_aportes = valor_total_aportes
            valor_parafiscales_calc = valor_total_parafiscales

        # Calcular porcentajes de distribución
        for centro in distribucion_centros:
            valor_centro = distribucion_centros[centro]['valor']
            distribucion_centros[centro]['porcentaje'] = (
                float(valor_centro / valor_total * 100) if valor_total > 0 else 0
            )
            distribucion_centros[centro]['valor'] = float(valor_centro)

        return {
            'valor_total': valor_total,
            'valor_salarios_jornales': valor_salarios_jornales,
            'valor_aportes_patronales': valor_aportes,
            'valor_parafiscales': valor_parafiscales_calc,
            'distribucion_centros': distribucion_centros,
            'num_empleados': len(empleados),
            'empleados_ids': empleados_ids,
        }

    def _calcular_aportes_patronales(
        self,
        salario_anual: Decimal,
        parametros: ParametroNomina
    ) -> Decimal:
        """
        Calcula aportes patronales

        Args:
            salario_anual: Salario anual del empleado
            parametros: Parámetros de nómina

        Returns:
            Decimal: Valor de aportes patronales
        """
        # Saldo total = 12%
        # Salud: 8.5%
        # Pensión: 12%
        # Total: 20.5%

        porcentaje_salud = Decimal('0.085')
        porcentaje_pension = Decimal('0.12')
        porcentaje_total = porcentaje_salud + porcentaje_pension

        return salario_anual * porcentaje_total

    def _calcular_parafiscales(
        self,
        salario_anual: Decimal,
        parametros: ParametroNomina
    ) -> Decimal:
        """
        Calcula parafiscales

        Args:
            salario_anual: Salario anual del empleado
            parametros: Parámetros de nómina

        Returns:
            Decimal: Valor de parafiscales
        """
        # Parafiscales = 9%
        # Caja de Compensación: 4%
        # SENA: 2%
        # ICBF: 3%
        # Total: 9%

        porcentaje_caja = Decimal('0.04')
        porcentaje_sena = Decimal('0.02')
        porcentaje_icbf = Decimal('0.03')
        porcentaje_total = porcentaje_caja + porcentaje_sena + porcentaje_icbf

        return salario_anual * porcentaje_total

    # ========================================
    # MÉTODOS PRIVADOS DE AYUDA
    # ========================================

    def _obtener_numero_consecutivo(self, anio: int, tipo_cdp: str) -> int:
        """
        Obtiene número consecutivo de CDPs del tipo-año

        Args:
            anio: Año fiscal
            tipo_cdp: Tipo de CDP

        Returns:
            int: Número consecutivo siguiente
        """
        # Obtener CDPs existentes del tipo-año
        cdps_existentes = CDPNominaAnual.objects.filter(
            empresa_id=self.empresa_id,
            anio=anio
        ).count()

        # Número consecutivo siguiente
        return cdps_existentes + 1

    def obtener_propuestas_pendientes(self) -> list[PropuestaCDPAnual]:
        """
        Obtiene propuestas pendientes de aprobación

        Returns:
            List[PropuestaCDPAnual]: Lista de propuestas pendientes
        """
        return list(PropuestaCDPAnual.objects.filter(
            empresa_id=self.empresa_id,
            estado__in=[
                EstadoPropuestaCDP.BORRADOR,
                EstadoPropuestaCDP.PARA_REVISION
            ]
        ))

    def obtener_cdps_anuales(self, anio: int) -> list[CDPNominaAnual]:
        """
        Obtiene CDPs anuales de un año

        Args:
            anio: Año fiscal

        Returns:
            List[CDPNominaAnual]: Lista de CDPs anuales
        """
        return list(CDPNominaAnual.objects.filter(
            empresa_id=self.empresa_id,
            anio=anio
        ))