"""
CASOS DE USO: Gestión de Empleados
Réplica de: temp_nomina_repo/server/routers.ts -> empleados router

CRUD de empleados, histórico de salarios/cargos, certificados.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from apps.beneficiarios.models import Beneficiario
from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.empleados import (
    Empleado,
    HistoricoCargo,
    HistoricoSalario,
)
from django.core.exceptions import ValidationError
from django.db import transaction


@dataclass
class EmpleadoDTO:
    """DTO para crear/actualizar empleado"""
    empresa_id: int
    beneficiario_id: int
    codigo: str
    cargo: str
    tipo_contrato: str
    fecha_ingreso: date
    salario_base: Decimal
    tipo_salario: str = 'ordinario'
    centro_costo: str | None = None
    area: str | None = None
    eps_id: int | None = None
    fondo_pension_id: int | None = None
    fondo_cesantias_id: int | None = None
    caja_compensacion_id: int | None = None
    clase_riesgo_arl: str | None = None
    banco_id: int | None = None
    tipo_cuenta: str | None = None
    numero_cuenta: str | None = None
    subsidio_transporte: bool = False
    subsidio_alimentacion: bool = False


class CrearEmpleadoUseCase:
    """
    Crear un nuevo empleado.
    Replica: empleados.create del repositorio original.
    """
    
    def __init__(self, dto: EmpleadoDTO, usuario_id: int | None = None):
        self.dto = dto
        self.usuario_id = usuario_id
    
    def _validar_beneficiario(self):
        """Valida que el beneficiario exista y sea tipo EMPLEADO"""
        try:
            beneficiario = Beneficiario.objects.get(pk=self.dto.beneficiario_id)
            if beneficiario.tipo_beneficiario != 'EMPLEADO':
                raise ValidationError(
                    f"El beneficiario debe ser de tipo 'EMPLEADO'. "
                    f"Tipo actual: '{beneficiario.tipo_beneficiario}'."
                )
            # Verificar que no tenga ya un empleado asignado
            if hasattr(beneficiario, 'empleado_nomina'):
                raise ValidationError(
                    "Este beneficiario ya tiene un registro de empleado asignado."
                )
        except Beneficiario.DoesNotExist:
            raise ValidationError("Beneficiario no encontrado")
    
    def _validar_codigo_unico(self):
        """Valida que el código no exista en la empresa"""
        if Empleado.objects.filter(empresa_id=self.dto.empresa_id, codigo=self.dto.codigo).exists():
            raise ValidationError(
                f"Ya existe un empleado con código '{self.dto.codigo}' en esta empresa."
            )
    
    @transaction.atomic
    def ejecutar(self) -> Empleado:
        """Crea el empleado"""
        self._validar_beneficiario()
        self._validar_codigo_unico()
        
        empleado = Empleado.objects.create(
            empresa_id=self.dto.empresa_id,
            beneficiario_id=self.dto.beneficiario_id,
            codigo=self.dto.codigo,
            cargo=self.dto.cargo,
            tipo_contrato=self.dto.tipo_contrato,
            tipo_salario=self.dto.tipo_salario,
            fecha_ingreso=self.dto.fecha_ingreso,
            salario_base=self.dto.salario_base,
            centro_costo=self.dto.centro_costo,
            area=self.dto.area,
            eps_id=self.dto.eps_id,
            fondo_pension_id=self.dto.fondo_pension_id,
            fondo_cesantias_id=self.dto.fondo_cesantias_id,
            caja_compensacion_id=self.dto.caja_compensacion_id,
            clase_riesgo_arl=self.dto.clase_riesgo_arl,
            banco_id=self.dto.banco_id,
            tipo_cuenta=self.dto.tipo_cuenta,
            numero_cuenta=self.dto.numero_cuenta,
            subsidio_transporte=self.dto.subsidio_transporte,
            subsidio_alimentacion=self.dto.subsidio_alimentacion,
            estado='activo',
        )
        
        # Registrar salario inicial en histórico
        HistoricoSalario.objects.create(
            empleado=empleado,
            salario_anterior=0,
            salario_nuevo=self.dto.salario_base,
            fecha_cambio=self.dto.fecha_ingreso,
            motivo='Ingreso',
        )
        
        # Registrar cargo inicial en histórico
        HistoricoCargo.objects.create(
            empleado=empleado,
            cargo_anterior=None,
            cargo_nuevo=self.dto.cargo,
            fecha_cambio=self.dto.fecha_ingreso,
            motivo='Ingreso',
        )
        
        return empleado


class ActualizarEmpleadoUseCase:
    """
    Actualizar datos de un empleado.
    Replica: empleados.update del repositorio original.
    """
    
    def __init__(self, empleado_id: int, datos: dict[str, Any], usuario_id: int | None = None):
        self.empleado_id = empleado_id
        self.datos = datos
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> Empleado:
        """Actualiza el empleado"""
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        # Campos actualizables (excluye campos de auditoría y relaciones principales)
        campos_actualizables = [
            'cargo', 'centro_costo', 'area', 'tipo_contrato', 'tipo_salario',
            'eps_id', 'fondo_pension_id', 'fondo_cesantias_id', 'caja_compensacion_id',
            'clase_riesgo_arl', 'banco_id', 'tipo_cuenta', 'numero_cuenta',
            'subsidio_transporte', 'subsidio_alimentacion', 'estado', 'notas',
        ]
        
        for campo in campos_actualizables:
            if campo in self.datos:
                setattr(empleado, campo, self.datos[campo])
        
        empleado.save()
        return empleado


class ObtenerEmpleadosUseCase:
    """
    Obtener empleados con filtros.
    Replica: empleados.getAll del repositorio original.
    """
    
    def __init__(self, empresa_id: int, filtros: dict | None = None):
        self.empresa_id = empresa_id
        self.filtros = filtros or {}
    
    def ejecutar(self) -> list[dict]:
        """Lista empleados con filtros opcionales"""
        queryset = Empleado.objects.filter(
            empresa_id=self.empresa_id
        ).select_related('beneficiario', 'eps', 'fondo_pension', 'banco')
        
        # Filtros opcionales
        if 'estado' in self.filtros:
            if self.filtros['estado'] != 'todos':
                queryset = queryset.filter(estado=self.filtros['estado'])
        if 'cargo' in self.filtros:
            queryset = queryset.filter(cargo__icontains=self.filtros['cargo'])
        if 'centro_costo' in self.filtros:
            queryset = queryset.filter(centro_costo=self.filtros['centro_costo'])
        
        return [
            {
                'id': e.id,
                'codigo': e.codigo,
                'nombre_completo': e.nombre_completo,
                'tipo_identificacion': e.tipo_identificacion,
                'numero_identificacion': e.numero_identificacion,
                'cargo': e.cargo,
                'centro_costo': e.centro_costo,
                'area': e.area,
                'tipo_contrato': e.tipo_contrato,
                'tipo_salario': e.tipo_salario,
                'fecha_ingreso': e.fecha_ingreso.isoformat() if e.fecha_ingreso else None,
                'fecha_retiro': e.fecha_retiro.isoformat() if e.fecha_retiro else None,
                'salario_base': m2(e.salario_base),
                'estado': e.estado,
                'eps_nombre': e.eps.nombre if e.eps else None,
                'fondo_pension_nombre': e.fondo_pension.nombre if e.fondo_pension else None,
                'banco_nombre': e.banco.nombre if e.banco else None,
                'numero_cuenta': e.numero_cuenta,
            }
            for e in queryset.order_by('codigo')
        ]


class ObtenerEmpleadoUseCase:
    """Obtener un empleado específico por ID"""
    
    def __init__(self, empleado_id: int):
        self.empleado_id = empleado_id
    
    def ejecutar(self) -> dict | None:
        try:
            e = Empleado.objects.select_related(
                'beneficiario', 'eps', 'fondo_pension', 'fondo_cesantias',
                'caja_compensacion', 'banco'
            ).get(pk=self.empleado_id)
            
            return {
                'id': e.id,
                'empresa_id': e.empresa_id,
                'beneficiario_id': e.beneficiario_id,
                'codigo': e.codigo,
                'nombre_completo': e.nombre_completo,
                'tipo_identificacion': e.tipo_identificacion,
                'numero_identificacion': e.numero_identificacion,
                'email': e.beneficiario.email,
                'telefono': e.beneficiario.telefono,
                'direccion': e.beneficiario.direccion,
                'ciudad': e.beneficiario.ciudad,
                'cargo': e.cargo,
                'centro_costo': e.centro_costo,
                'area': e.area,
                'tipo_contrato': e.tipo_contrato,
                'tipo_salario': e.tipo_salario,
                'fecha_ingreso': e.fecha_ingreso.isoformat() if e.fecha_ingreso else None,
                'fecha_retiro': e.fecha_retiro.isoformat() if e.fecha_retiro else None,
                'salario_base': m2(e.salario_base),
                'subsidio_transporte': e.subsidio_transporte,
                'subsidio_alimentacion': e.subsidio_alimentacion,
                'estado': e.estado,
                'clase_riesgo_arl': e.clase_riesgo_arl,
                'es_salario_integral': e.es_salario_integral,
                'tiene_horas_extras': e.tiene_horas_extras,
                'eps_id': e.eps_id,
                'eps_nombre': e.eps.nombre if e.eps else None,
                'fondo_pension_id': e.fondo_pension_id,
                'fondo_pension_nombre': e.fondo_pension.nombre if e.fondo_pension else None,
                'fondo_cesantias_id': e.fondo_cesantias_id,
                'fondo_cesantias_nombre': e.fondo_cesantias.nombre if e.fondo_cesantias else None,
                'caja_compensacion_id': e.caja_compensacion_id,
                'caja_compensacion_nombre': e.caja_compensacion.nombre if e.caja_compensacion else None,
                'banco_id': e.banco_id,
                'banco_nombre': e.banco.nombre if e.banco else None,
                'tipo_cuenta': e.tipo_cuenta,
                'numero_cuenta': e.numero_cuenta,
                'notas': e.notas,
            }
        except Empleado.DoesNotExist:
            return None


class RegistrarCambioSalarioUseCase:
    """
    Registrar un cambio de salario del empleado.
    Replica: empleados.registrarCambioSalario del repositorio original.
    """
    
    def __init__(
        self, 
        empleado_id: int, 
        nuevo_salario: Decimal, 
        fecha_cambio: date,
        motivo: str = 'Aumento salarial',
        usuario_id: int | None = None
    ):
        self.empleado_id = empleado_id
        self.nuevo_salario = nuevo_salario
        self.fecha_cambio = fecha_cambio
        self.motivo = motivo
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> dict:
        """Registra el cambio de salario"""
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        salario_anterior = empleado.salario_base
        
        # Crear registro histórico
        historico = HistoricoSalario.objects.create(
            empleado=empleado,
            salario_anterior=salario_anterior,
            salario_nuevo=self.nuevo_salario,
            fecha_cambio=self.fecha_cambio,
            motivo=self.motivo,
        )
        
        # Actualizar salario actual
        empleado.salario_base = self.nuevo_salario
        empleado.save()
        
        return {
            'id': historico.id,
            'empleado_id': self.empleado_id,
            'salario_anterior': m2(salario_anterior),
            'salario_nuevo': m2(self.nuevo_salario),
            'fecha_cambio': self.fecha_cambio.isoformat(),
            'motivo': self.motivo,
        }


class ObtenerHistoricoSalariosUseCase:
    """
    Obtener el histórico de salarios de un empleado.
    Replica: empleados.getHistoricoSalarios del repositorio original.
    """
    
    def __init__(self, empleado_id: int):
        self.empleado_id = empleado_id
    
    def ejecutar(self) -> list[dict]:
        """Lista el histórico de salarios"""
        historico = HistoricoSalario.objects.filter(
            empleado_id=self.empleado_id
        ).order_by('-fecha_cambio')
        
        return [
            {
                'id': h.id,
                'salario_anterior': m2(h.salario_anterior),
                'salario_nuevo': m2(h.salario_nuevo),
                'fecha_cambio': h.fecha_cambio.isoformat(),
                'motivo': h.motivo,
            }
            for h in historico
        ]


class RegistrarCambioCargoUseCase:
    """
    Registrar un cambio de cargo del empleado.
    """
    
    def __init__(
        self, 
        empleado_id: int, 
        nuevo_cargo: str, 
        fecha_cambio: date,
        motivo: str = 'Promoción',
        nuevo_centro_costo: str | None = None,
        usuario_id: int | None = None
    ):
        self.empleado_id = empleado_id
        self.nuevo_cargo = nuevo_cargo
        self.fecha_cambio = fecha_cambio
        self.motivo = motivo
        self.nuevo_centro_costo = nuevo_centro_costo
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> dict:
        """Registra el cambio de cargo"""
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        cargo_anterior = empleado.cargo
        centro_costo_anterior = empleado.centro_costo
        
        # Crear registro histórico
        historico = HistoricoCargo.objects.create(
            empleado=empleado,
            cargo_anterior=cargo_anterior,
            cargo_nuevo=self.nuevo_cargo,
            fecha_cambio=self.fecha_cambio,
            motivo=self.motivo,
        )
        
        # Actualizar cargo actual
        empleado.cargo = self.nuevo_cargo
        empleado.save()
        
        return {
            'id': historico.id,
            'empleado_id': self.empleado_id,
            'cargo_anterior': cargo_anterior,
            'cargo_nuevo': self.nuevo_cargo,
            'fecha_cambio': self.fecha_cambio.isoformat(),
            'motivo': self.motivo,
        }


class ObtenerHistoricoCargosUseCase:
    """
    Obtener el histórico de cargos de un empleado.
    Replica: empleados.getHistoricoCargos del repositorio original.
    """
    
    def __init__(self, empleado_id: int):
        self.empleado_id = empleado_id
    
    def ejecutar(self) -> list[dict]:
        """Lista el histórico de cargos"""
        historico = HistoricoCargo.objects.filter(
            empleado_id=self.empleado_id
        ).order_by('-fecha_cambio')
        
        return [
            {
                'id': h.id,
                'cargo_anterior': h.cargo_anterior,
                'cargo_nuevo': h.cargo_nuevo,
                'fecha_cambio': h.fecha_cambio.isoformat(),
                'motivo': h.motivo,
                'centro_costo_anterior': h.centro_costo_anterior,
                'centro_costo_nuevo': h.centro_costo_nuevo,
            }
            for h in historico
        ]


class RetirarEmpleadoUseCase:
    """
    Retirar un empleado de la empresa.
    """
    
    def __init__(
        self, 
        empleado_id: int, 
        fecha_retiro: date,
        motivo: str = 'Retiro voluntario',
        usuario_id: int | None = None
    ):
        self.empleado_id = empleado_id
        self.fecha_retiro = fecha_retiro
        self.motivo = motivo
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> Empleado:
        """Marca al empleado como retirado"""
        try:
            empleado = Empleado.objects.get(pk=self.empleado_id)
        except Empleado.DoesNotExist:
            raise ValidationError("Empleado no encontrado")
        
        if empleado.estado == 'retirado':
            raise ValidationError("El empleado ya está retirado")
        
        empleado.estado = 'retirado'
        empleado.fecha_retiro = self.fecha_retiro
        empleado.notas = f"{empleado.notas or ''}\n[{self.fecha_retiro}] Retiro: {self.motivo}".strip()
        empleado.save()
        
        return empleado


class ObtenerEmpleadosActivosUseCase:
    """
    Obtener solo empleados activos.
    Útil para cálculos de nómina y reportes.
    """
    
    def __init__(self, empresa_id: int):
        self.empresa_id = empresa_id
    
    def ejecutar(self) -> list[Empleado]:
        """Lista empleados activos"""
        return list(
            Empleado.objects.filter(
                empresa_id=self.empresa_id,
                estado='activo'
            ).select_related('beneficiario', 'eps', 'fondo_pension', 'banco')
            .order_by('codigo')
        )
