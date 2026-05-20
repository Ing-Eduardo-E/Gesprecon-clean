"""
Use Case: Aprobar Presupuesto
Responsabilidad: Aprobar el presupuesto de una empresa/vigencia con validaciones
y crear registro de AprobacionPresupuestalInicial
"""
from typing import Dict, Any, List, Optional
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.comun.models.empresa import Empresa
from ....infrastructure.models.aprobacion_presupuestal import AprobacionPresupuestalInicial
from ....domain.entities.rubro_entity import RubroPresupuestalEntity
from ....domain.interfaces.rubro_repository import IRubroPresupuestalRepository
from ....domain.value_objects.tipos_presupuestales import TipoPresupuesto, EstadoAprobacion, TipoCuenta


class AprobarPresupuestoUseCase:
    """
    Use Case para aprobar el presupuesto inicial de una empresa
    Una vez aprobado, los rubros existentes no podrán ser modificados
    Crea registro de AprobacionPresupuestalInicial para control de estado
    """

    def __init__(self, repository: IRubroPresupuestalRepository):
        self.repository = repository

    def execute(
        self,
        empresa_id: int,
        vigencia: int,
        tipo_presupuesto: str,
        usuario: Optional[str] = None,
        observaciones: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Ejecuta el caso de uso de aprobar presupuesto

        Args:
            empresa_id: ID de la empresa
            vigencia: Año de la vigencia fiscal
            tipo_presupuesto: 'INGRESO' o 'GASTO'
            usuario: Email/nombre del usuario que aprueba (opcional)
            observaciones: Comentarios sobre la aprobación (opcional)

        Returns:
            Dict con información del resultado de la aprobación

        Raises:
            ValidationError: Si hay problemas que impiden la aprobación
        """
        # Validar tipo de presupuesto
        if tipo_presupuesto not in [TipoPresupuesto.INGRESO, TipoPresupuesto.GASTO]:
            raise ValidationError(f"Tipo de presupuesto inválido: {tipo_presupuesto}")

        # Obtener empresa
        try:
            empresa = Empresa.objects.get(id=empresa_id)
        except Empresa.DoesNotExist:
            raise ValidationError(f"Empresa con ID {empresa_id} no existe")

        # Usar transacción atómica para garantizar consistencia
        with transaction.atomic():
            # 1. Verificar si ya existe aprobación
            aprobacion_existente = AprobacionPresupuestalInicial.objects.filter(
                empresa=empresa,
                vigencia_fiscal=vigencia,
                tipo_presupuesto=tipo_presupuesto
            ).first()

            if aprobacion_existente and aprobacion_existente.esta_aprobado:
                raise ValidationError(
                    f"El presupuesto {tipo_presupuesto} para la vigencia {vigencia} "
                    f"ya está aprobado desde {aprobacion_existente.fecha_aprobacion}"
                )

            # 2. Validar que existan rubros del tipo solicitado
            rubros_vigencia = self.repository.listar_por_empresa_vigencia(
                empresa_id=empresa_id,
                vigencia=vigencia
            )
            rubros_tipo = [r for r in rubros_vigencia if r.tipo_presupuesto == tipo_presupuesto]

            if not rubros_tipo:
                raise ValidationError(
                    f"No se encontraron rubros de tipo {tipo_presupuesto} para aprobar"
                )

            # 3. Validar que no haya cuentas tipo C sin valor
            rubros_sin_valor = self.repository.obtener_rubros_sin_valor(
                empresa_id=empresa_id,
                vigencia=vigencia
            )
            rubros_sin_valor_tipo = [
                r for r in rubros_sin_valor
                if r.tipo_presupuesto == tipo_presupuesto
            ]

            if rubros_sin_valor_tipo:
                codigos_sin_valor = [r.codigo_completo for r in rubros_sin_valor_tipo]
                raise ValidationError(
                    f"No se puede aprobar: existen cuentas tipo C sin valor asignado. "
                    f"Códigos: {', '.join(codigos_sin_valor[:5])}"
                    f"{'...' if len(codigos_sin_valor) > 5 else ''}"
                )

            # 4. VALIDACIÓN DE CAMPOS CONTABLES OBLIGATORIOS
            # Verificar que todas las cuentas tipo C tengan los campos contables
            rubros_sin_campos_contables = [
                r for r in rubros_tipo
                if r.tipo == TipoCuenta.CUENTA_FINAL and (
                    not r.cuipo or
                    not r.contabilidad_1 or
                    not r.contabilidad_2
                )
            ]

            if rubros_sin_campos_contables:
                codigos_sin_campos = [r.codigo_completo for r in rubros_sin_campos_contables]
                raise ValidationError(
                    f"No se puede aprobar: existen cuentas tipo C sin campos contables completos. "
                    f"Todos los campos (CUIPO, Contabilidad 1, Contabilidad 2) son obligatorios. "
                    f"Códigos: {', '.join(codigos_sin_campos[:5])}"
                    f"{'...' if len(codigos_sin_campos) > 5 else ''}"
                )

            # 5. VALIDACIÓN DE BALANCE PRESUPUESTAL
            # Calcular total del tipo que se está aprobando
            total_este_tipo = self.repository.calcular_total_presupuesto_inicial(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto=tipo_presupuesto
            )

            # Determinar el otro tipo de presupuesto
            otro_tipo = (
                TipoPresupuesto.GASTO
                if tipo_presupuesto == TipoPresupuesto.INGRESO
                else TipoPresupuesto.INGRESO
            )

            # Verificar si el otro tipo ya está aprobado
            aprobacion_otro_tipo = AprobacionPresupuestalInicial.objects.filter(
                empresa=empresa,
                vigencia_fiscal=vigencia,
                tipo_presupuesto=otro_tipo,
                estado=EstadoAprobacion.APROBADO
            ).first()

            if aprobacion_otro_tipo:
                # El otro tipo ya está aprobado, DEBE validar balance
                total_otro_tipo = self.repository.calcular_total_presupuesto_inicial(
                    empresa_id=empresa_id,
                    vigencia=vigencia,
                    tipo_presupuesto=otro_tipo
                )

                if total_este_tipo != total_otro_tipo:
                    tipo_texto = 'Ingresos' if tipo_presupuesto == TipoPresupuesto.INGRESO else 'Gastos'
                    otro_tipo_texto = 'Gastos' if tipo_presupuesto == TipoPresupuesto.INGRESO else 'Ingresos'
                    diferencia = abs(total_este_tipo - total_otro_tipo)

                    raise ValidationError(
                        f"No se puede aprobar: Balance presupuestal incorrecto.\n"
                        f"{tipo_texto}: ${total_este_tipo:,.2f}\n"
                        f"{otro_tipo_texto} (ya aprobado): ${total_otro_tipo:,.2f}\n"
                        f"Diferencia: ${diferencia:,.2f}\n\n"
                        f"Debe ajustar los rubros de {tipo_texto.lower()} para que coincidan "
                        f"con los {otro_tipo_texto.lower()} antes de aprobar."
                    )

            # 7. Calcular total del tipo específico (ya calculado arriba)
            total_presupuesto = total_este_tipo

            # 8. Aprobar rubros del tipo específico
            rubros_aprobados = self.repository.aprobar_presupuesto(
                empresa_id=empresa_id,
                vigencia=vigencia
            )

            # 9. Crear o actualizar registro de aprobación
            if aprobacion_existente:
                # Actualizar existente
                aprobacion_existente.aprobar(
                    usuario=usuario,
                    observaciones=observaciones
                )
                aprobacion = aprobacion_existente
            else:
                # Crear nuevo
                aprobacion = AprobacionPresupuestalInicial.objects.create(
                    empresa=empresa,
                    vigencia_fiscal=vigencia,
                    tipo_presupuesto=tipo_presupuesto,
                    estado=EstadoAprobacion.APROBADO,
                    fecha_aprobacion=timezone.now(),
                    aprobado_por=usuario,
                    observaciones=observaciones
                )

        # Mensaje adicional sobre balance
        mensaje_balance = ''
        if aprobacion_otro_tipo:
            mensaje_balance = ' ✅ Balance presupuestal validado correctamente.'
        else:
            mensaje_balance = f' ⚠️ Pendiente aprobar presupuesto de {otro_tipo}.'

        return {
            'aprobacion_id': aprobacion.id,
            'rubros_aprobados': rubros_aprobados,
            'total_presupuesto': total_presupuesto,
            'tipo_presupuesto': tipo_presupuesto,
            'vigencia': vigencia,
            'fecha_aprobacion': aprobacion.fecha_aprobacion,
            'aprobado_por': aprobacion.aprobado_por,
            'balance_validado': aprobacion_otro_tipo is not None,
            'requiere_balance': aprobacion_otro_tipo is None,
            'mensaje': (
                f'Presupuesto {tipo_presupuesto} aprobado exitosamente. '
                f'{len(rubros_tipo)} rubros fueron marcados como aprobados. '
                f'Total: ${total_presupuesto:,.2f}'
                + mensaje_balance
            )
        }
