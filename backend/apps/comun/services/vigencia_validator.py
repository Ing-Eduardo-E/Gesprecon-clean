"""
Servicio de validacion de vigencias fiscales

Este modulo contiene la logica de validacion de vigencias fiscales,
separando la logica de negocio del modelo Django para cumplir con
el principio de responsabilidad unica (SRP).

Las validaciones incluyen:
- Validacion de anio minimo segun empresa
- Validacion de secuencialidad de vigencias
- Validacion de ventana de tiempo para futuras
"""
from typing import Optional
from django.core.exceptions import ValidationError
from django.db.models import Max
from apps.comun.models import VigenciaFiscal, EstadoVigencia, Empresa
from apps.comun.utils.timezone_utils import get_colombia_date_today


class VigenciaValidator:
    """Validador de vigencias fiscales"""

    # Constantes de negocio
    DIA_APERTURA_VIGENCIA_FUTURA = 10  # 10 de Diciembre

    @staticmethod
    def validar_anio_minimo(empresa: Empresa, anio: int) -> None:
        """
        Valida que el anio sea mayor o igual al anio base de la empresa.

        Args:
            empresa: La empresa a la que pertenece la vigencia
            anio: El anio de la vigencia a validar

        Raises:
            ValidationError: Si el anio es menor al minimo permitido
        """
        anio_minimo = empresa.get_anio_minimo() if hasattr(empresa, 'get_anio_minimo') else empresa.anio_base_vigencia
        if anio < anio_minimo:
            raise ValidationError({
                'anio': f'El anio de la vigencia debe ser mayor o igual a {anio_minimo}'
            })

    @staticmethod
    def validar_secuencialidad(empresa: Empresa, anio: int) -> None:
        """
        Valida que las vigencias se creen de forma secuencial.

        Solo se puede crear la vigencia inmediatamente posterior a la
        maxima existente.

        Args:
            empresa: La empresa a la que pertenece la vigencia
            anio: El anio de la vigencia a validar

        Raises:
            ValidationError: Si el anio no es secuencial
        """
        max_anio = VigenciaFiscal.objects.filter(
            empresa=empresa
        ).aggregate(Max('anio'))['anio__max']

        if max_anio:
            if anio > max_anio + 1:
                raise ValidationError({
                    'anio': (
                        'Debe crear las vigencias de forma secuencial. '
                        f'La ultima vigencia es {max_anio}, solo puede crear {max_anio + 1}.'
                    )
                })
            if anio <= max_anio:
                raise ValidationError({
                    'anio': (
                        f'Ya existe la vigencia {anio} o una posterior. '
                        'No puede crear vigencias anteriores o duplicadas.'
                    )
                })

    @staticmethod
    def validar_ventana_tiempo(empresa: Empresa, anio: int) -> None:
        """
        Valida la ventana de tiempo para crear vigencias futuras.

        Solo se puede crear la vigencia del anio siguiente a partir del
        10 de Diciembre del anio actual.

        Args:
            empresa: La empresa a la que pertenece la vigencia (no usado actualmente)
            anio: El anio de la vigencia a validar

        Raises:
            ValidationError: Si esta fuera de la ventana de tiempo
        """
        current_date = get_colombia_date_today()
        current_year = current_date.year

        if anio > current_year:
            if anio == current_year + 1:
                # Verificar ventana de tiempo (desde el 10 de Diciembre)
                if current_date.month < 12 or (
                    current_date.month == 12 and
                    current_date.day < VigenciaValidator.DIA_APERTURA_VIGENCIA_FUTURA
                ):
                    raise ValidationError({
                        'anio': (
                            f'La vigencia {anio} solo puede crearse a partir del '
                            f'{VigenciaValidator.DIA_APERTURA_VIGENCIA_FUTURA} de Diciembre de {current_year}. '
                            f'Fecha actual: {current_date.strftime("%d/%m/%Y")}.'
                        )
                    })
            else:
                # Intentando crear mas de un anio adelante
                raise ValidationError({
                    'anio': (
                        f'No puede crear vigencias mas alla del anio siguiente ({current_year + 1}). '
                        f'Intenta crear: {anio}.'
                    )
                })

    @staticmethod
    def validar_creacion(empresa: Empresa, anio: int) -> None:
        """
        Valida la creacion de una vigencia fiscal.

        Ejecuta todas las validaciones requeridas al crear una nueva vigencia:
        1. Anio minimo
        2. Secuencialidad
        3. Ventana de tiempo para futuras

        Nota: La validacion de una sola ABIERTA por empresa se maneja
        mediante el signal `validar_una_vigencia_abierta` en pre_save.

        Args:
            empresa: La empresa a la que pertenece la vigencia
            anio: El anio de la vigencia a crear

        Raises:
            ValidationError: Si alguna validacion falla
        """
        # 1. Validar anio minimo
        VigenciaValidator.validar_anio_minimo(empresa, anio)

        # 2. Validar secuencialidad
        VigenciaValidator.validar_secuencialidad(empresa, anio)

        # 3. Validar ventana de tiempo
        VigenciaValidator.validar_ventana_tiempo(empresa, anio)

    @staticmethod
    def validar_actualizacion(vigencia: VigenciaFiscal) -> None:
        """
        Valida la actualizacion de una vigencia fiscal.

        Args:
            vigencia: La instancia de VigenciaFiscal a validar

        Raises:
            ValidationError: Si alguna validacion falla
        """
        if vigencia.estado == EstadoVigencia.CERRADA and not vigencia.fecha_cierre:
            raise ValidationError({
                'fecha_cierre': 'Una vigencia CERRADA debe tener fecha de cierre'
            })
        if vigencia.estado == EstadoVigencia.ABIERTA and not vigencia.fecha_apertura:
            raise ValidationError({
                'fecha_apertura': 'Una vigencia ABIERTA debe tener fecha de apertura'
            })
