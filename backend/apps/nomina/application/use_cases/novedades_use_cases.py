"""
CASOS DE USO: Gestión de Novedades
Réplica de: temp_nomina_repo/server/routers.ts -> novedades router

CRUD de novedades de nómina: horas extras, incapacidades, licencias, etc.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.empleados import Empleado
from apps.nomina.infrastructure.models.nomina import PeriodoNomina
from apps.nomina.infrastructure.models.novedades import Novedad
from django.core.exceptions import ValidationError
from django.db import transaction


@dataclass
class NovedadDTO:
    """DTO para crear/actualizar novedad"""
    empleado_id: int
    tipo_novedad: str
    periodo_id: int | None = None
    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    cantidad: int | None = None  # Horas, días, unidades
    valor: Decimal | None = None  # Valor monetario
    dias: int | None = None  # Días de la novedad
    tipo_hora_extra: str | None = None  # HED, HEN, HEDD, HEDN
    tipo_incapacidad: str | None = None  # EG, AT, EL, MA, PA
    tipo_embargo: str | None = None  # alimentos, cooperativa, civil
    porcentaje_embargo: Decimal | None = None
    numero_radicado: str | None = None
    descripcion: str | None = None


class CrearNovedadUseCase:
    """
    Crear una nueva novedad.
    Replica: novedades.create del repositorio original.
    """
    
    TIPOS_VALIDOS = [
        # Horas extras
        'HED', 'HEN', 'HEDD', 'HEDN',
        # Recargos
        'RN', 'RDF',
        # Incapacidades
        'IEG', 'IAT', 'IEL',
        # Licencias
        'LMA', 'LPA', 'LCA', 'LNR', 'LRE',
        # Vacaciones
        'VAC', 'VAC_COMP',
        # Suspensiones
        'SUS',
        # Ingresos adicionales
        'COM', 'BON', 'VIA',
        # Deducciones
        'LIB', 'EMB', 'PRE', 'AFC', 'AVP', 'SIN', 'FONEMP',
        # Otros
        'ING', 'RET', 'CAM_SAL', 'OTRO',
    ]
    
    def __init__(self, dto: NovedadDTO, usuario_id: int | None = None):
        self.dto = dto
        self.usuario_id = usuario_id
    
    def _validar_empleado(self):
        """Valida que el empleado exista"""
        if not Empleado.objects.filter(pk=self.dto.empleado_id).exists():
            raise ValidationError("Empleado no encontrado")
    
    def _validar_periodo(self):
        """Valida que el período exista y esté editable"""
        if self.dto.periodo_id:
            try:
                periodo = PeriodoNomina.objects.get(pk=self.dto.periodo_id)
                if periodo.estado in ['aprobado', 'pagado', 'cerrado']:
                    raise ValidationError(
                        f"No se pueden agregar novedades a un período en estado '{periodo.get_estado_display()}'."
                    )
            except PeriodoNomina.DoesNotExist:
                raise ValidationError("Período no encontrado")
    
    def _validar_tipo_novedad(self):
        """Valida el tipo de novedad"""
        if self.dto.tipo_novedad not in self.TIPOS_VALIDOS:
            raise ValidationError(
                f"Tipo de novedad '{self.dto.tipo_novedad}' no válido. "
                f"Tipos válidos: {', '.join(self.TIPOS_VALIDOS)}"
            )
    
    @transaction.atomic
    def ejecutar(self) -> Novedad:
        """Crea la novedad"""
        self._validar_empleado()
        self._validar_periodo()
        self._validar_tipo_novedad()
        
        novedad = Novedad.objects.create(
            empleado_id=self.dto.empleado_id,
            periodo_id=self.dto.periodo_id,
            tipo_novedad=self.dto.tipo_novedad,
            fecha_inicio=self.dto.fecha_inicio,
            fecha_fin=self.dto.fecha_fin,
            cantidad=self.dto.cantidad,
            valor=self.dto.valor,
            dias=self.dto.dias,
            tipo_hora_extra=self.dto.tipo_hora_extra,
            tipo_incapacidad=self.dto.tipo_incapacidad,
            tipo_embargo=self.dto.tipo_embargo,
            porcentaje_embargo=self.dto.porcentaje_embargo,
            numero_radicado=self.dto.numero_radicado,
            descripcion=self.dto.descripcion,
        )
        
        return novedad


class ActualizarNovedadUseCase:
    """
    Actualizar una novedad existente.
    Replica: novedades.update del repositorio original.
    """
    
    def __init__(self, novedad_id: int, datos: dict[str, Any], usuario_id: int | None = None):
        self.novedad_id = novedad_id
        self.datos = datos
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> Novedad:
        """Actualiza la novedad"""
        try:
            novedad = Novedad.objects.select_related('periodo').get(pk=self.novedad_id)
        except Novedad.DoesNotExist:
            raise ValidationError("Novedad no encontrada")
        
        # Validar que el período esté editable
        if novedad.periodo and novedad.periodo.estado in ['aprobado', 'pagado', 'cerrado']:
            raise ValidationError(
                f"No se pueden modificar novedades de un período en estado '{novedad.periodo.get_estado_display()}'."
            )
        
        # Campos actualizables
        campos_actualizables = [
            'fecha_inicio', 'fecha_fin', 'cantidad', 'valor', 'dias',
            'tipo_hora_extra', 'tipo_incapacidad', 'tipo_embargo',
            'porcentaje_embargo', 'numero_radicado', 'descripcion',
        ]
        
        for campo in campos_actualizables:
            if campo in self.datos:
                setattr(novedad, campo, self.datos[campo])
        
        novedad.save()
        return novedad


class EliminarNovedadUseCase:
    """
    Eliminar una novedad.
    Replica: novedades.delete del repositorio original.
    """
    
    def __init__(self, novedad_id: int, usuario_id: int | None = None):
        self.novedad_id = novedad_id
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> bool:
        """Elimina la novedad"""
        try:
            novedad = Novedad.objects.select_related('periodo').get(pk=self.novedad_id)
        except Novedad.DoesNotExist:
            raise ValidationError("Novedad no encontrada")
        
        # Validar que el período esté editable
        if novedad.periodo and novedad.periodo.estado in ['aprobado', 'pagado', 'cerrado']:
            raise ValidationError(
                f"No se pueden eliminar novedades de un período en estado '{novedad.periodo.get_estado_display()}'."
            )
        
        novedad.delete()
        return True


class ObtenerNovedadesUseCase:
    """
    Obtener todas las novedades con filtros.
    Replica: novedades.getAll del repositorio original.
    """
    
    def __init__(self, empresa_id: int, filtros: dict | None = None):
        self.empresa_id = empresa_id
        self.filtros = filtros or {}
    
    def ejecutar(self) -> list[dict]:
        """Lista novedades con filtros opcionales"""
        queryset = Novedad.objects.filter(
            empleado__empresa_id=self.empresa_id
        ).select_related('empleado', 'empleado__beneficiario', 'periodo')
        
        # Filtros opcionales
        if 'empleado_id' in self.filtros:
            queryset = queryset.filter(empleado_id=self.filtros['empleado_id'])
        if 'periodo_id' in self.filtros:
            queryset = queryset.filter(periodo_id=self.filtros['periodo_id'])
        if 'tipo_novedad' in self.filtros:
            queryset = queryset.filter(tipo_novedad=self.filtros['tipo_novedad'])
        if 'fecha_desde' in self.filtros:
            queryset = queryset.filter(fecha_inicio__gte=self.filtros['fecha_desde'])
        if 'fecha_hasta' in self.filtros:
            queryset = queryset.filter(fecha_inicio__lte=self.filtros['fecha_hasta'])
        
        return [
            {
                'id': n.id,
                'empleado_id': n.empleado_id,
                'empleado_nombre': n.empleado.nombre_completo,
                'periodo_id': n.periodo_id,
                'periodo_codigo': n.periodo.codigo if n.periodo else None,
                'tipo_novedad': n.tipo_novedad,
                'fecha_inicio': n.fecha_inicio.isoformat() if n.fecha_inicio else None,
                'fecha_fin': n.fecha_fin.isoformat() if n.fecha_fin else None,
                'cantidad': n.cantidad,
                'valor': m2(n.valor) if n.valor else None,
                'dias': n.dias,
                'descripcion': n.descripcion,
            }
            for n in queryset.order_by('-created_at')[:500]
        ]


class ObtenerNovedadesPorEmpleadoUseCase:
    """
    Obtener novedades de un empleado específico.
    Replica: novedades.getByEmpleado del repositorio original.
    """
    
    def __init__(self, empleado_id: int, periodo_id: int | None = None):
        self.empleado_id = empleado_id
        self.periodo_id = periodo_id
    
    def ejecutar(self) -> list[dict]:
        """Lista novedades del empleado"""
        queryset = Novedad.objects.filter(
            empleado_id=self.empleado_id
        ).select_related('periodo')
        
        if self.periodo_id:
            queryset = queryset.filter(periodo_id=self.periodo_id)
        
        return [
            {
                'id': n.id,
                'periodo_id': n.periodo_id,
                'periodo_codigo': n.periodo.codigo if n.periodo else None,
                'tipo_novedad': n.tipo_novedad,
                'fecha_inicio': n.fecha_inicio.isoformat() if n.fecha_inicio else None,
                'fecha_fin': n.fecha_fin.isoformat() if n.fecha_fin else None,
                'cantidad': n.cantidad,
                'valor': m2(n.valor) if n.valor else None,
                'dias': n.dias,
                'tipo_hora_extra': n.tipo_hora_extra,
                'tipo_incapacidad': n.tipo_incapacidad,
                'tipo_embargo': n.tipo_embargo,
                'descripcion': n.descripcion,
            }
            for n in queryset.order_by('-fecha_inicio', '-created_at')
        ]


class ObtenerNovedadesPorPeriodoUseCase:
    """
    Obtener novedades de un período específico.
    Replica: novedades.getByPeriodo del repositorio original.
    """
    
    def __init__(self, periodo_id: int):
        self.periodo_id = periodo_id
    
    def ejecutar(self) -> list[dict]:
        """Lista novedades del período"""
        queryset = Novedad.objects.filter(
            periodo_id=self.periodo_id
        ).select_related('empleado', 'empleado__beneficiario')
        
        return [
            {
                'id': n.id,
                'empleado_id': n.empleado_id,
                'empleado_codigo': n.empleado.codigo,
                'empleado_nombre': n.empleado.nombre_completo,
                'tipo_novedad': n.tipo_novedad,
                'fecha_inicio': n.fecha_inicio.isoformat() if n.fecha_inicio else None,
                'fecha_fin': n.fecha_fin.isoformat() if n.fecha_fin else None,
                'cantidad': n.cantidad,
                'valor': m2(n.valor) if n.valor else None,
                'dias': n.dias,
                'descripcion': n.descripcion,
            }
            for n in queryset.order_by('empleado__codigo', 'tipo_novedad')
        ]


class CrearNovedadMasivaUseCase:
    """
    Crear novedades para múltiples empleados.
    Útil para aplicar incrementos salariales masivos, bonificaciones, etc.
    """
    
    def __init__(
        self,
        empresa_id: int,
        tipo_novedad: str,
        empleados_ids: list[int],
        valor: Decimal | None = None,
        cantidad: int | None = None,
        periodo_id: int | None = None,
        descripcion: str | None = None,
        usuario_id: int | None = None
    ):
        self.empresa_id = empresa_id
        self.tipo_novedad = tipo_novedad
        self.empleados_ids = empleados_ids
        self.valor = valor
        self.cantidad = cantidad
        self.periodo_id = periodo_id
        self.descripcion = descripcion
        self.usuario_id = usuario_id
    
    @transaction.atomic
    def ejecutar(self) -> dict:
        """Crea novedades masivas"""
        novedades_creadas = []
        errores = []
        
        for empleado_id in self.empleados_ids:
            try:
                novedad = Novedad.objects.create(
                    empleado_id=empleado_id,
                    periodo_id=self.periodo_id,
                    tipo_novedad=self.tipo_novedad,
                    valor=self.valor,
                    cantidad=self.cantidad,
                    descripcion=self.descripcion,
                )
                novedades_creadas.append(novedad.id)
            except Exception as e:
                errores.append({
                    'empleado_id': empleado_id,
                    'error': str(e),
                })
        
        return {
            'total_creadas': len(novedades_creadas),
            'total_errores': len(errores),
            'novedades_ids': novedades_creadas,
            'errores': errores,
        }


class ResumenNovedadesPeriodoUseCase:
    """
    Obtener resumen de novedades por tipo para un período.
    Útil para dashboard y reportes.
    """
    
    def __init__(self, periodo_id: int):
        self.periodo_id = periodo_id
    
    def ejecutar(self) -> dict:
        """Genera resumen de novedades"""
        from django.db.models import Count, Sum
        
        resumen = Novedad.objects.filter(
            periodo_id=self.periodo_id
        ).values('tipo_novedad').annotate(
            cantidad=Count('id'),
            total_valor=Sum('valor'),
            total_dias=Sum('dias'),
            total_horas=Sum('cantidad'),
        ).order_by('tipo_novedad')
        
        return {
            'periodo_id': self.periodo_id,
            'por_tipo': list(resumen),
            'total_novedades': sum(r['cantidad'] for r in resumen),
        }
