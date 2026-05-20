"""
Use Case: Desaprobar Presupuesto
Responsabilidad: Cambiar estado de presupuesto de APROBADO a BORRADOR
Permite desaprobar para crear nuevos rubros o modificar rubros sin ejecución.
Los rubros tipo C existentes quedan bloqueados (presupuesto_aprobado=False).
"""
from typing import Dict, Any, Optional
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.comun.models.empresa import Empresa
from ....infrastructure.models.aprobacion_presupuestal import AprobacionPresupuestalInicial
from ....domain.interfaces.rubro_repository import IRubroPresupuestalRepository
from ....domain.value_objects.tipos_presupuestales import TipoPresupuesto, EstadoAprobacion, TipoCuenta


class DesaprobarPresupuestoUseCase:
    """
    Use Case para desaprobar presupuesto inicial
    Cambia estado APROBADO → BORRADOR para permitir:
    - Crear nuevos rubros (con presupuesto_inicial=0)
    - Modificar rubros SIN ejecución
    
    Los rubros con CDPs o RPs NO podrán modificar su presupuesto_inicial
    pero el presupuesto sí puede desaprobarse.
    """

    def __init__(self, repository: IRubroPresupuestalRepository):
        self.repository = repository

    def execute(
        self,
        empresa_id: int,
        vigencia: int,
        tipo_presupuesto: str,
        observaciones: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Ejecuta el caso de uso de desaprobar presupuesto

        Args:
            empresa_id: ID de la empresa
            vigencia: Año de la vigencia fiscal
            tipo_presupuesto: 'INGRESO' o 'GASTO'
            observaciones: Motivo de la desaprobación (opcional)

        Returns:
            Dict con información del resultado

        Raises:
            ValidationError: Si no se puede desaprobar
        """
        # Validar tipo de presupuesto
        if tipo_presupuesto not in [TipoPresupuesto.INGRESO, TipoPresupuesto.GASTO]:
            raise ValidationError(f"Tipo de presupuesto inválido: {tipo_presupuesto}")

        # Obtener empresa
        try:
            empresa = Empresa.objects.get(id=empresa_id)
        except Empresa.DoesNotExist:
            raise ValidationError(f"Empresa con ID {empresa_id} no existe")

        # Usar transacción atómica
        with transaction.atomic():
            # 1. Verificar que existe aprobación
            try:
                aprobacion = AprobacionPresupuestalInicial.objects.get(
                    empresa=empresa,
                    vigencia_fiscal=vigencia,
                    tipo_presupuesto=tipo_presupuesto
                )
            except AprobacionPresupuestalInicial.DoesNotExist:
                raise ValidationError(
                    f"No existe aprobación de presupuesto {tipo_presupuesto} "
                    f"para la vigencia {vigencia}"
                )

            # 2. Verificar que esté aprobado
            if not aprobacion.esta_aprobado:
                raise ValidationError(
                    f"El presupuesto {tipo_presupuesto} ya está en estado BORRADOR"
                )

            # 3. Obtener información de rubros para el mensaje
            rubros_del_tipo = self.repository.listar_por_empresa_vigencia(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto=tipo_presupuesto
            )
            
            # Contar rubros tipo C (cuentas finales)
            rubros_tipo_c = [r for r in rubros_del_tipo if r.tipo == TipoCuenta.CUENTA_FINAL]
            
            # Contar rubros con ejecución (para informar, NO para bloquear)
            rubros_con_ejecucion = [r for r in rubros_tipo_c if r.ejecutado > 0]
            
            # Contar rubros con CDPs (para informar, NO para bloquear)
            rubros_con_cdps = [r for r in rubros_tipo_c if r.cdps_certificados > 0]

            # 4. Desaprobar presupuesto (sin restricciones)
            aprobacion.desaprobar(observaciones=observaciones)

            # 5. Actualizar rubros (cambiar flag presupuesto_aprobado)
            # Esto bloquea la edición del presupuesto_inicial de rubros existentes
            rubros_desaprobados = self.repository.desaprobar_presupuesto(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto=tipo_presupuesto
            )

        # Construir mensaje informativo
        mensaje_base = (
            f'Presupuesto {tipo_presupuesto} desaprobado exitosamente. '
            f'{len(rubros_tipo_c)} rubros tipo C fueron procesados.'
        )
        
        advertencias = []
        if rubros_con_ejecucion:
            advertencias.append(
                f'{len(rubros_con_ejecucion)} rubros tienen RPs/recaudos y su presupuesto inicial NO puede modificarse'
            )
        if rubros_con_cdps:
            advertencias.append(
                f'{len(rubros_con_cdps)} rubros tienen CDPs activos'
            )
        
        mensaje_advertencia = ''
        if advertencias:
            mensaje_advertencia = ' ⚠️ ' + '; '.join(advertencias) + '.'

        return {
            'aprobacion_id': aprobacion.id,
            'rubros_desaprobados': rubros_desaprobados,
            'rubros_tipo_c': len(rubros_tipo_c),
            'rubros_con_ejecucion': len(rubros_con_ejecucion),
            'rubros_con_cdps': len(rubros_con_cdps),
            'tipo_presupuesto': tipo_presupuesto,
            'vigencia': vigencia,
            'estado_anterior': EstadoAprobacion.APROBADO,
            'estado_actual': EstadoAprobacion.BORRADOR,
            'mensaje': mensaje_base + mensaje_advertencia
        }
