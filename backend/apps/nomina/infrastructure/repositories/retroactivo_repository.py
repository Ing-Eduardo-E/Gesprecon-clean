"""
REPOSITORIO: Retroactivos
Capa de acceso a datos para la gestión de simulaciones de retroactivos.
"""
from datetime import date
from decimal import Decimal
from typing import Any

from apps.nomina.infrastructure.models.retroactivos import (
    DetalleRetroactivo,
    SimulacionRetroactivo,
)
from django.db import transaction
from django.db.models import Count, Sum


class RetroactivoRepository:
    """
    Repositorio para el manejo de simulaciones de retroactivos.
    """
    
    def get_by_id(self, simulacion_id: int) -> SimulacionRetroactivo | None:
        """Obtiene una simulación por su ID"""
        try:
            return SimulacionRetroactivo.objects.prefetch_related(
                'detalles',
                'detalles__empleado',
            ).get(pk=simulacion_id)
        except SimulacionRetroactivo.DoesNotExist:
            return None
    
    def get_by_empresa(
        self,
        empresa_id: int,
        estado: str | None = None,
    ) -> list[SimulacionRetroactivo]:
        """Obtiene las simulaciones de una empresa"""
        queryset = SimulacionRetroactivo.objects.filter(empresa_id=empresa_id)
        
        if estado:
            queryset = queryset.filter(estado=estado)
        
        return list(queryset.annotate(
            total_empleados=Count('detalles'),
            total_retroactivo=Sum('detalles__diferencia_total'),
        ).order_by('-created_at'))
    
    def get_activas(self, empresa_id: int) -> list[SimulacionRetroactivo]:
        """Obtiene las simulaciones activas (no canceladas ni aplicadas)"""
        return list(SimulacionRetroactivo.objects.filter(
            empresa_id=empresa_id,
            estado__in=['borrador', 'simulado', 'aprobado'],
        ).order_by('-created_at'))
    
    def get_pendientes_aprobar(self, empresa_id: int) -> list[SimulacionRetroactivo]:
        """Obtiene las simulaciones pendientes de aprobación"""
        return list(SimulacionRetroactivo.objects.filter(
            empresa_id=empresa_id,
            estado='simulado',
        ).annotate(
            total_empleados=Count('detalles'),
            total_retroactivo=Sum('detalles__diferencia_total'),
        ).order_by('-created_at'))
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> SimulacionRetroactivo:
        """Crea una nueva simulación"""
        detalles = datos.pop('detalles', [])
        
        simulacion = SimulacionRetroactivo.objects.create(**datos)
        
        for detalle in detalles:
            DetalleRetroactivo.objects.create(simulacion=simulacion, **detalle)
        
        return simulacion
    
    @transaction.atomic
    def update(self, simulacion_id: int, datos: dict[str, Any]) -> SimulacionRetroactivo:
        """Actualiza una simulación"""
        simulacion = self.get_by_id(simulacion_id)
        if not simulacion:
            raise ValueError(f"Simulación {simulacion_id} no encontrada")
        
        detalles = datos.pop('detalles', None)
        
        for campo, valor in datos.items():
            if hasattr(simulacion, campo):
                setattr(simulacion, campo, valor)
        simulacion.save()
        
        if detalles is not None:
            DetalleRetroactivo.objects.filter(simulacion=simulacion).delete()
            for detalle in detalles:
                DetalleRetroactivo.objects.create(simulacion=simulacion, **detalle)
        
        return simulacion
    
    @transaction.atomic
    def cambiar_estado(
        self,
        simulacion_id: int,
        nuevo_estado: str,
        usuario_id: int | None = None,
    ) -> SimulacionRetroactivo:
        """Cambia el estado de una simulación"""
        simulacion = self.get_by_id(simulacion_id)
        if not simulacion:
            raise ValueError(f"Simulación {simulacion_id} no encontrada")
        
        # Validar transiciones de estado
        transiciones_validas = {
            'borrador': ['simulando', 'cancelado'],
            'simulando': ['simulado', 'error'],
            'simulado': ['aprobado', 'borrador', 'cancelado'],
            'aprobado': ['aplicando', 'cancelado'],
            'aplicando': ['aplicado', 'error'],
            'aplicado': [],
            'cancelado': [],
            'error': ['borrador', 'cancelado'],
        }
        
        if nuevo_estado not in transiciones_validas.get(simulacion.estado, []):
            raise ValueError(
                f"Transición de estado no válida: {simulacion.estado} -> {nuevo_estado}"
            )
        
        simulacion.estado = nuevo_estado
        
        if nuevo_estado == 'aprobado':
            simulacion.fecha_aprobacion = date.today()
            simulacion.aprobado_por_id = usuario_id
        elif nuevo_estado == 'aplicado':
            simulacion.fecha_aplicacion = date.today()
        
        simulacion.save()
        return simulacion
    
    @transaction.atomic
    def agregar_detalle(
        self,
        simulacion_id: int,
        detalle_datos: dict[str, Any],
    ) -> DetalleRetroactivo:
        """Agrega un detalle a una simulación"""
        simulacion = self.get_by_id(simulacion_id)
        if not simulacion:
            raise ValueError(f"Simulación {simulacion_id} no encontrada")
        
        return DetalleRetroactivo.objects.create(
            simulacion=simulacion,
            **detalle_datos
        )
    
    @transaction.atomic
    def actualizar_detalle(
        self,
        detalle_id: int,
        datos: dict[str, Any],
    ) -> DetalleRetroactivo:
        """Actualiza un detalle de simulación"""
        try:
            detalle = DetalleRetroactivo.objects.get(pk=detalle_id)
        except DetalleRetroactivo.DoesNotExist:
            raise ValueError(f"Detalle {detalle_id} no encontrado")
        
        for campo, valor in datos.items():
            if hasattr(detalle, campo):
                setattr(detalle, campo, valor)
        detalle.save()
        
        return detalle
    
    @transaction.atomic
    def eliminar_detalle(self, detalle_id: int) -> bool:
        """Elimina un detalle de simulación"""
        try:
            detalle = DetalleRetroactivo.objects.get(pk=detalle_id)
            detalle.delete()
            return True
        except DetalleRetroactivo.DoesNotExist:
            return False
    
    def get_detalles(self, simulacion_id: int) -> list[DetalleRetroactivo]:
        """Obtiene los detalles de una simulación"""
        return list(DetalleRetroactivo.objects.filter(
            simulacion_id=simulacion_id
        ).select_related('empleado').order_by(
            'empleado__primer_apellido',
            'empleado__primer_nombre'
        ))
    
    def get_detalle_empleado(
        self,
        simulacion_id: int,
        empleado_id: int,
    ) -> DetalleRetroactivo | None:
        """Obtiene el detalle de un empleado en una simulación"""
        try:
            return DetalleRetroactivo.objects.select_related(
                'empleado',
            ).get(
                simulacion_id=simulacion_id,
                empleado_id=empleado_id,
            )
        except DetalleRetroactivo.DoesNotExist:
            return None
    
    def get_resumen(self, simulacion_id: int) -> dict:
        """Obtiene el resumen de una simulación"""
        simulacion = self.get_by_id(simulacion_id)
        if not simulacion:
            return {}
        
        resumen = DetalleRetroactivo.objects.filter(
            simulacion_id=simulacion_id
        ).aggregate(
            total_empleados=Count('id'),
            total_diferencia=Sum('diferencia_total'),
            total_seguridad_social=Sum('diferencia_seguridad_social'),
            total_aportes_empleador=Sum('diferencia_aportes_empleador'),
        )
        
        return {
            'simulacion': simulacion,
            'total_empleados': resumen['total_empleados'] or 0,
            'total_diferencia': resumen['total_diferencia'] or Decimal('0'),
            'total_seguridad_social': resumen['total_seguridad_social'] or Decimal('0'),
            'total_aportes_empleador': resumen['total_aportes_empleador'] or Decimal('0'),
            'costo_total': (
                (resumen['total_diferencia'] or Decimal('0')) +
                (resumen['total_aportes_empleador'] or Decimal('0'))
            ),
        }
    
    def exists(self, simulacion_id: int) -> bool:
        """Verifica si existe una simulación"""
        return SimulacionRetroactivo.objects.filter(pk=simulacion_id).exists()
    
    def count_by_empresa(self, empresa_id: int, estado: str | None = None) -> int:
        """Cuenta las simulaciones de una empresa"""
        queryset = SimulacionRetroactivo.objects.filter(empresa_id=empresa_id)
        if estado:
            queryset = queryset.filter(estado=estado)
        return queryset.count()
