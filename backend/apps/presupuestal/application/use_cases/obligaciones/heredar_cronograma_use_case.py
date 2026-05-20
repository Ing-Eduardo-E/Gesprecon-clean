"""
Use Case: Heredar cronograma de pagos desde RP hacia OP

Este caso de uso implementa la lógica de negocio completa para copiar
el cronograma de pagos de un RP hacia una OP recién creada.
"""

from decimal import Decimal
from typing import List
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.presupuestal.domain.entities.cronograma_pago_op_entity import CronogramaPagoOPEntity
from apps.presupuestal.domain.validators.cronograma_herencia_validator import CronogramaHerenciaValidator
from apps.presupuestal.domain.value_objects.cronograma_herencia import (
    ConfiguracionHerenciaCronograma,
    ResumenHerenciaCronograma
)
from apps.presupuestal.domain.interfaces.cronograma_op_repository import ICronogramaPagoOPRepository
from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, CronogramaPago
from apps.presupuestal.infrastructure.models.op import ObligacionPresupuestal
from apps.presupuestal.application.dtos.cronograma_herencia_dto import (
    HeredarCronogramaInputDTO,
    HeredarCronogramaOutputDTO,
    CuotaCronogramaDTO
)
from apps.autenticacion.models import Usuario


class HeredarCronogramaRPaOPUseCase:
    """
    Use Case: Heredar cronograma de pagos desde RP hacia OP

    Flujo principal:
    1. Validar que el RP tenga cronograma
    2. Validar que la OP no tenga cronograma previo
    3. Copiar todas las cuotas del RP a la OP
    4. Validar integridad de valores y fechas
    5. Persistir las cuotas heredadas
    6. Marcar la OP con flag de cronograma heredado

    Ejemplo de uso:
        >>> repository = CronogramaPagoOPRepository()
        >>> use_case = HeredarCronogramaRPaOPUseCase(repository)
        >>> input_dto = HeredarCronogramaInputDTO(rp_id=1, op_id=2, usuario_id=3)
        >>> resultado = use_case.ejecutar(input_dto)
        >>> print(resultado.mensaje)
        'Cronograma heredado exitosamente: 12 cuotas'
    """

    def __init__(self, cronograma_op_repository: ICronogramaPagoOPRepository):
        """
        Inicializa el use case con sus dependencias

        Args:
            cronograma_op_repository: Repositorio para persistencia de cuotas
        """
        self.cronograma_op_repository = cronograma_op_repository
        self.validator = CronogramaHerenciaValidator()

    @transaction.atomic
    def ejecutar(self, input_dto: HeredarCronogramaInputDTO) -> HeredarCronogramaOutputDTO:
        """
        Ejecuta el caso de uso de herencia de cronograma

        Args:
            input_dto: Datos de entrada con RP, OP y configuración

        Returns:
            HeredarCronogramaOutputDTO: Resultado de la operación

        Raises:
            ValidationError: Si hay errores de validación
        """

        # 1. Obtener entidades
        try:
            rp = RegistroPresupuestal.objects.select_related('empresa').get(id=input_dto.rp_id)
            op = ObligacionPresupuestal.objects.select_related('empresa', 'rp').get(id=input_dto.op_id)
            usuario = Usuario.objects.get(id=input_dto.usuario_id)
        except RegistroPresupuestal.DoesNotExist:
            raise ValidationError('Registro Presupuestal no encontrado')
        except ObligacionPresupuestal.DoesNotExist:
            raise ValidationError('Obligación Presupuestal no encontrada')
        except Usuario.DoesNotExist:
            raise ValidationError('Usuario no encontrado')

        # 2. Validaciones previas
        self._validar_precondiciones(rp, op)

        # 3. Obtener cronograma del RP
        cuotas_rp = list(CronogramaPago.objects.filter(rp=rp).order_by('numero_cuota'))

        if not cuotas_rp:
            raise ValidationError(
                'El Registro Presupuestal no tiene cronograma de pagos definido. '
                'Debe crear un cronograma antes de generar Obligaciones Presupuestales.'
            )

        # 4. Crear configuración
        config_dict = input_dto.configuracion or {}
        try:
            config = ConfiguracionHerenciaCronograma(**config_dict)
            config.validar()
        except Exception as e:
            raise ValidationError(f'Configuración inválida: {str(e)}')

        # 5. Heredar cuotas
        cuotas_op_entities = self._crear_cuotas_heredadas(
            cuotas_rp=cuotas_rp,
            op=op,
            config=config
        )

        # 6. Validar cuotas heredadas
        self._validar_cuotas_heredadas(cuotas_op_entities, op.valor_total, cuotas_rp)

        # 7. Persistir cuotas
        cuotas_guardadas = self.cronograma_op_repository.crear_lote(cuotas_op_entities)

        # 8. Marcar OP como con cronograma heredado
        op.tiene_cronograma_heredado = True
        op.save(update_fields=['tiene_cronograma_heredado'])

        # 9. Crear resumen
        resumen = ResumenHerenciaCronograma(
            total_cuotas_heredadas=len(cuotas_guardadas),
            valor_total_heredado=sum(c.valor_cuota for c in cuotas_guardadas),
            cuotas_creadas=[c.id for c in cuotas_guardadas if c.id],
            advertencias=[]
        )

        # 10. Retornar resultado
        return HeredarCronogramaOutputDTO(
            exito=True,
            op_id=op.id,
            cuotas_heredadas=[
                CuotaCronogramaDTO(
                    numero_cuota=c.numero_cuota,
                    valor_cuota=c.valor_cuota,
                    porcentaje_cuota=c.porcentaje_cuota,
                    descripcion=c.descripcion,
                    fecha_pago_programada=c.fecha_pago_programada,
                    cuota_origen_id=c.cuota_origen_rp_id,
                    config_snapshot=c.config_dias_laborales_snapshot
                )
                for c in cuotas_guardadas
            ],
            total_cuotas=len(cuotas_guardadas),
            valor_total=resumen.valor_total_heredado,
            advertencias=resumen.advertencias,
            mensaje=f'Cronograma heredado exitosamente: {len(cuotas_guardadas)} cuotas'
        )

    def _validar_precondiciones(self, rp: RegistroPresupuestal,
                                op: ObligacionPresupuestal) -> None:
        """
        Validaciones previas antes de heredar el cronograma

        Args:
            rp: Registro Presupuestal origen
            op: Obligación Presupuestal destino

        Raises:
            ValidationError: Si las precondiciones no se cumplen
        """

        # RP debe tener cronograma
        if not rp.tiene_cronograma:
            raise ValidationError(
                'El Registro Presupuestal no tiene cronograma de pagos. '
                'Debe crear un cronograma antes de generar Obligaciones Presupuestales.'
            )

        # OP no debe tener cronograma previo
        if hasattr(op, 'tiene_cronograma_heredado') and op.tiene_cronograma_heredado:
            raise ValidationError(
                'La Obligación Presupuestal ya tiene un cronograma heredado. '
                'No se puede heredar un cronograma dos veces.'
            )

        # OP debe pertenecer al RP
        if op.rp_id != rp.id:
            raise ValidationError(
                'La Obligación Presupuestal no pertenece al Registro Presupuestal especificado'
            )

        # OP debe estar en estado que permita modificaciones
        from apps.presupuestal.infrastructure.models.op.op_model import EstadoOP
        if op.estado not in [EstadoOP.ELABORADA]:
            raise ValidationError(
                f'La Obligación Presupuestal debe estar en estado ELABORADA para heredar cronograma. '
                f'Estado actual: {op.get_estado_display()}'
            )

    def _crear_cuotas_heredadas(
        self,
        cuotas_rp: List[CronogramaPago],
        op: ObligacionPresupuestal,
        config: ConfiguracionHerenciaCronograma
    ) -> List[CronogramaPagoOPEntity]:
        """
        Crea las entidades de cuotas heredadas desde el RP

        Args:
            cuotas_rp: Cuotas originales del RP
            op: Obligación Presupuestal destino
            config: Configuración de herencia

        Returns:
            List[CronogramaPagoOPEntity]: Cuotas heredadas como entidades
        """

        cuotas_op = []

        for cuota_rp in cuotas_rp:
            cuota_op = CronogramaPagoOPEntity(
                id=None,
                op_id=op.id,
                cuota_origen_rp_id=cuota_rp.id,
                numero_cuota=cuota_rp.numero_cuota,
                valor_cuota=cuota_rp.valor_cuota if config.heredar_valores else Decimal('0'),
                porcentaje_cuota=cuota_rp.porcentaje_cuota,
                descripcion=cuota_rp.descripcion if config.heredar_descripciones else '',
                fecha_pago_programada=(
                    cuota_rp.fecha_pago_programada
                    if config.heredar_fechas
                    else None
                ),
                estado='PENDIENTE',
                fecha_pago_real=None,
                config_dias_laborales_snapshot=(
                    cuota_rp.config_dias_laborales_snapshot
                    if config.heredar_configuracion_dias
                    else None
                ),
                created_at=None
            )

            # Validar la cuota individualmente
            cuota_op.validar()

            cuotas_op.append(cuota_op)

        return cuotas_op

    def _validar_cuotas_heredadas(
        self,
        cuotas: List[CronogramaPagoOPEntity],
        valor_total_op: Decimal,
        cuotas_rp: List[CronogramaPago]
    ) -> None:
        """
        Validaciones de las cuotas heredadas

        Args:
            cuotas: Cuotas heredadas a validar
            valor_total_op: Valor total de la OP
            cuotas_rp: Cuotas originales del RP

        Raises:
            ValueError: Si alguna validación falla
        """
        self.validator.validar_todas(cuotas, valor_total_op, cuotas_rp)
