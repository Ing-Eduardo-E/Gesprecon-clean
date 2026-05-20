"""
REPOSITORIO: Novedades
Capa de acceso a datos para la gestión de novedades de nómina.
"""
from datetime import date
from typing import Any

from apps.nomina.infrastructure.models.novedades import (
    Novedad,
)
from django.db import transaction
from django.db.models import Q


class NovedadRepository:
    """
    Repositorio para el manejo de novedades de nómina.
    """
    
    def get_by_id(self, novedad_id: int) -> Novedad | None:
        """Obtiene una novedad por su ID"""
        try:
            return Novedad.objects.select_related(
                'empleado',
                'periodo',
                'concepto',
            ).get(pk=novedad_id)
        except Novedad.DoesNotExist:
            return None
    
    def get_by_empleado(
        self,
        empleado_id: int,
        periodo_id: int | None = None,
        tipo: str | None = None,
        estado: str | None = None,
    ) -> list[Novedad]:
        """Obtiene las novedades de un empleado"""
        queryset = Novedad.objects.filter(empleado_id=empleado_id)
        
        if periodo_id:
            queryset = queryset.filter(periodo_id=periodo_id)
        
        if tipo:
            queryset = queryset.filter(tipo=tipo)
        
        if estado:
            queryset = queryset.filter(estado=estado)
        
        return list(queryset.select_related(
            'concepto',
            'periodo',
        ).order_by('-fecha_inicio', '-created_at'))
    
    def get_by_periodo(
        self,
        periodo_id: int,
        tipo: str | None = None,
        estado: str | None = None,
        categoria: str | None = None,
    ) -> list[Novedad]:
        """Obtiene las novedades de un período"""
        queryset = Novedad.objects.filter(periodo_id=periodo_id)
        
        if tipo:
            queryset = queryset.filter(tipo=tipo)
        
        if estado:
            queryset = queryset.filter(estado=estado)
        
        if categoria:
            queryset = queryset.filter(categoria=categoria)
        
        return list(queryset.select_related(
            'empleado',
            'concepto',
        ).order_by('empleado__primer_apellido', 'empleado__primer_nombre'))
    
    def get_pendientes_aprobar(self, empresa_id: int) -> list[Novedad]:
        """Obtiene las novedades pendientes de aprobación"""
        return list(Novedad.objects.filter(
            empleado__empresa_id=empresa_id,
            estado='pendiente',
        ).select_related(
            'empleado',
            'periodo',
            'concepto',
        ).order_by('-created_at'))
    
    def get_incapacidades_vigentes(
        self,
        empleado_id: int,
        fecha_inicio: date,
        fecha_fin: date,
    ) -> list[Novedad]:
        """
        Obtiene las incapacidades que afectan un rango de fechas.
        Incluye incapacidades que se solapan con el período.
        """
        return list(Novedad.objects.filter(
            empleado_id=empleado_id,
            categoria__in=['incapacidad_eg', 'incapacidad_at', 'incapacidad_ep'],
            estado='aprobada',
        ).filter(
            Q(fecha_inicio__lte=fecha_fin, fecha_fin__gte=fecha_inicio) |
            Q(fecha_inicio__range=(fecha_inicio, fecha_fin))
        ).order_by('fecha_inicio'))
    
    def get_licencias_vigentes(
        self,
        empleado_id: int,
        fecha_inicio: date,
        fecha_fin: date,
    ) -> list[Novedad]:
        """
        Obtiene las licencias que afectan un rango de fechas.
        """
        return list(Novedad.objects.filter(
            empleado_id=empleado_id,
            categoria__in=[
                'licencia_maternidad', 'licencia_paternidad',
                'licencia_remunerada', 'licencia_no_remunerada',
            ],
            estado='aprobada',
        ).filter(
            Q(fecha_inicio__lte=fecha_fin, fecha_fin__gte=fecha_inicio) |
            Q(fecha_inicio__range=(fecha_inicio, fecha_fin))
        ).order_by('fecha_inicio'))
    
    def get_vacaciones_vigentes(
        self,
        empleado_id: int,
        fecha_inicio: date,
        fecha_fin: date,
    ) -> list[Novedad]:
        """
        Obtiene las vacaciones que afectan un rango de fechas.
        """
        return list(Novedad.objects.filter(
            empleado_id=empleado_id,
            categoria='vacaciones',
            estado='aprobada',
        ).filter(
            Q(fecha_inicio__lte=fecha_fin, fecha_fin__gte=fecha_inicio) |
            Q(fecha_inicio__range=(fecha_inicio, fecha_fin))
        ).order_by('fecha_inicio'))
    
    def get_horas_extras_periodo(
        self,
        empleado_id: int,
        periodo_id: int,
    ) -> list[Novedad]:
        """Obtiene las horas extras de un empleado en un período"""
        return list(Novedad.objects.filter(
            empleado_id=empleado_id,
            periodo_id=periodo_id,
            categoria__in=['hora_extra_diurna', 'hora_extra_nocturna',
                          'hora_extra_dominical_diurna', 'hora_extra_dominical_nocturna'],
            estado='aprobada',
        ).order_by('categoria'))
    
    def get_recargos_periodo(
        self,
        empleado_id: int,
        periodo_id: int,
    ) -> list[Novedad]:
        """Obtiene los recargos de un empleado en un período"""
        return list(Novedad.objects.filter(
            empleado_id=empleado_id,
            periodo_id=periodo_id,
            categoria__in=['recargo_nocturno', 'recargo_dominical'],
            estado='aprobada',
        ).order_by('categoria'))
    
    def get_deducciones_periodo(
        self,
        empleado_id: int,
        periodo_id: int,
    ) -> list[Novedad]:
        """Obtiene las deducciones de un empleado en un período"""
        return list(Novedad.objects.filter(
            empleado_id=empleado_id,
            periodo_id=periodo_id,
            tipo='deduccion',
            estado='aprobada',
        ).select_related('concepto').order_by('concepto__orden'))
    
    def get_devengados_adicionales_periodo(
        self,
        empleado_id: int,
        periodo_id: int,
    ) -> list[Novedad]:
        """Obtiene los devengados adicionales de un empleado en un período"""
        return list(Novedad.objects.filter(
            empleado_id=empleado_id,
            periodo_id=periodo_id,
            tipo='devengado',
            categoria__in=['bonificacion', 'comision', 'otros_ingresos'],
            estado='aprobada',
        ).select_related('concepto').order_by('concepto__orden'))
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> Novedad:
        """Crea una nueva novedad"""
        return Novedad.objects.create(**datos)
    
    @transaction.atomic
    def create_many(self, lista_datos: list[dict[str, Any]]) -> list[Novedad]:
        """Crea múltiples novedades"""
        novedades = [Novedad(**datos) for datos in lista_datos]
        return Novedad.objects.bulk_create(novedades)
    
    @transaction.atomic
    def update(self, novedad_id: int, datos: dict[str, Any]) -> Novedad:
        """Actualiza una novedad existente"""
        novedad = self.get_by_id(novedad_id)
        if not novedad:
            raise ValueError(f"Novedad {novedad_id} no encontrada")
        
        for campo, valor in datos.items():
            if hasattr(novedad, campo):
                setattr(novedad, campo, valor)
        novedad.save()
        
        return novedad
    
    @transaction.atomic
    def delete(self, novedad_id: int) -> bool:
        """Elimina una novedad"""
        novedad = self.get_by_id(novedad_id)
        if not novedad:
            raise ValueError(f"Novedad {novedad_id} no encontrada")
        
        if novedad.estado == 'procesada':
            raise ValueError("No se puede eliminar una novedad ya procesada")
        
        novedad.delete()
        return True
    
    @transaction.atomic
    def aprobar(self, novedad_id: int, aprobado_por_id: int | None = None) -> Novedad:
        """Aprueba una novedad"""
        novedad = self.get_by_id(novedad_id)
        if not novedad:
            raise ValueError(f"Novedad {novedad_id} no encontrada")
        
        if novedad.estado != 'pendiente':
            raise ValueError("Solo se pueden aprobar novedades pendientes")
        
        novedad.estado = 'aprobada'
        novedad.aprobado_por_id = aprobado_por_id
        novedad.fecha_aprobacion = date.today()
        novedad.save()
        
        return novedad
    
    @transaction.atomic
    def rechazar(
        self,
        novedad_id: int,
        motivo: str,
        rechazado_por_id: int | None = None,
    ) -> Novedad:
        """Rechaza una novedad"""
        novedad = self.get_by_id(novedad_id)
        if not novedad:
            raise ValueError(f"Novedad {novedad_id} no encontrada")
        
        if novedad.estado != 'pendiente':
            raise ValueError("Solo se pueden rechazar novedades pendientes")
        
        novedad.estado = 'rechazada'
        novedad.motivo_rechazo = motivo
        novedad.save()
        
        return novedad
    
    @transaction.atomic
    def marcar_procesada(self, novedad_id: int) -> Novedad:
        """Marca una novedad como procesada"""
        novedad = self.get_by_id(novedad_id)
        if not novedad:
            raise ValueError(f"Novedad {novedad_id} no encontrada")
        
        novedad.estado = 'procesada'
        novedad.save()
        
        return novedad
    
    @transaction.atomic
    def marcar_procesadas_periodo(self, periodo_id: int) -> int:
        """Marca todas las novedades de un período como procesadas"""
        return Novedad.objects.filter(
            periodo_id=periodo_id,
            estado='aprobada',
        ).update(estado='procesada')
    
    def exists(self, novedad_id: int) -> bool:
        """Verifica si existe una novedad"""
        return Novedad.objects.filter(pk=novedad_id).exists()
    
    def count_by_periodo(self, periodo_id: int, estado: str | None = None) -> int:
        """Cuenta las novedades de un período"""
        queryset = Novedad.objects.filter(periodo_id=periodo_id)
        if estado:
            queryset = queryset.filter(estado=estado)
        return queryset.count()
    
    def calcular_dias_incapacidad(
        self,
        empleado_id: int,
        fecha_inicio: date,
        fecha_fin: date,
    ) -> int:
        """Calcula el total de días de incapacidad en un período"""
        incapacidades = self.get_incapacidades_vigentes(empleado_id, fecha_inicio, fecha_fin)
        total_dias = 0
        
        for incap in incapacidades:
            inicio = max(incap.fecha_inicio, fecha_inicio)
            fin = min(incap.fecha_fin, fecha_fin)
            dias = (fin - inicio).days + 1
            total_dias += max(0, dias)
        
        return total_dias
    
    def calcular_dias_ausencia(
        self,
        empleado_id: int,
        fecha_inicio: date,
        fecha_fin: date,
    ) -> dict[str, int]:
        """
        Calcula el total de días de ausencia por tipo en un período.
        Retorna un diccionario con días por cada tipo de ausencia.
        """
        resultado = {
            'incapacidad': 0,
            'licencia_remunerada': 0,
            'licencia_no_remunerada': 0,
            'vacaciones': 0,
            'suspension': 0,
        }
        
        # Incapacidades
        resultado['incapacidad'] = self.calcular_dias_incapacidad(
            empleado_id, fecha_inicio, fecha_fin
        )
        
        # Licencias
        licencias = self.get_licencias_vigentes(empleado_id, fecha_inicio, fecha_fin)
        for lic in licencias:
            inicio = max(lic.fecha_inicio, fecha_inicio)
            fin = min(lic.fecha_fin, fecha_fin)
            dias = max(0, (fin - inicio).days + 1)
            
            if lic.categoria in ['licencia_remunerada', 'licencia_maternidad', 'licencia_paternidad']:
                resultado['licencia_remunerada'] += dias
            elif lic.categoria == 'licencia_no_remunerada':
                resultado['licencia_no_remunerada'] += dias
        
        # Vacaciones
        vacaciones = self.get_vacaciones_vigentes(empleado_id, fecha_inicio, fecha_fin)
        for vac in vacaciones:
            inicio = max(vac.fecha_inicio, fecha_inicio)
            fin = min(vac.fecha_fin, fecha_fin)
            dias = max(0, (fin - inicio).days + 1)
            resultado['vacaciones'] += dias
        
        return resultado
