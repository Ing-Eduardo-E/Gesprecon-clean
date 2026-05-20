"""
REPOSITORIO: Prestaciones Sociales
Capa de acceso a datos para la gestión de cálculos de prestaciones.
"""
from datetime import date
from decimal import Decimal
from typing import Any

from apps.nomina.infrastructure.models.prestaciones import (
    CalculoPrestacion,
    DetalleCalculoPrestacion,
    VacacionesEmpleado,
)
from django.db import transaction
from django.db.models import Sum


class PrestacionRepository:
    """
    Repositorio para el manejo de cálculos de prestaciones sociales.
    """
    
    def get_by_id(self, calculo_id: int) -> CalculoPrestacion | None:
        """Obtiene un cálculo de prestación por su ID"""
        try:
            return CalculoPrestacion.objects.select_related(
                'empleado',
            ).prefetch_related(
                'detalles',
            ).get(pk=calculo_id)
        except CalculoPrestacion.DoesNotExist:
            return None
    
    def get_by_empleado(
        self,
        empleado_id: int,
        tipo_prestacion: str | None = None,
        anio: int | None = None,
    ) -> list[CalculoPrestacion]:
        """Obtiene los cálculos de prestaciones de un empleado"""
        queryset = CalculoPrestacion.objects.filter(empleado_id=empleado_id)
        
        if tipo_prestacion:
            queryset = queryset.filter(tipo_prestacion=tipo_prestacion)
        
        if anio:
            queryset = queryset.filter(anio=anio)
        
        return list(queryset.prefetch_related(
            'detalles',
        ).order_by('-anio', '-fecha_calculo'))
    
    def get_by_empresa_anio(
        self,
        empresa_id: int,
        anio: int,
        tipo_prestacion: str | None = None,
        estado: str | None = None,
    ) -> list[CalculoPrestacion]:
        """Obtiene los cálculos de prestaciones de una empresa en un año"""
        queryset = CalculoPrestacion.objects.filter(
            empleado__empresa_id=empresa_id,
            anio=anio,
        )
        
        if tipo_prestacion:
            queryset = queryset.filter(tipo_prestacion=tipo_prestacion)
        
        if estado:
            queryset = queryset.filter(estado=estado)
        
        return list(queryset.select_related(
            'empleado',
        ).order_by('empleado__primer_apellido', 'empleado__primer_nombre'))
    
    def get_cesantias_pendientes_consignar(
        self,
        empresa_id: int,
        anio: int,
    ) -> list[CalculoPrestacion]:
        """Obtiene las cesantías pendientes de consignar"""
        return list(CalculoPrestacion.objects.filter(
            empleado__empresa_id=empresa_id,
            anio=anio,
            tipo_prestacion='cesantias',
            estado='calculado',
        ).select_related('empleado').order_by('empleado__primer_apellido'))
    
    def get_ultimo_calculo(
        self,
        empleado_id: int,
        tipo_prestacion: str,
        anio: int | None = None,
    ) -> CalculoPrestacion | None:
        """Obtiene el último cálculo de una prestación para un empleado"""
        queryset = CalculoPrestacion.objects.filter(
            empleado_id=empleado_id,
            tipo_prestacion=tipo_prestacion,
        )
        
        if anio:
            queryset = queryset.filter(anio=anio)
        
        return queryset.order_by('-fecha_calculo').first()
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> CalculoPrestacion:
        """Crea un nuevo cálculo de prestación"""
        detalles = datos.pop('detalles', [])
        
        calculo = CalculoPrestacion.objects.create(**datos)
        
        for detalle in detalles:
            DetalleCalculoPrestacion.objects.create(calculo=calculo, **detalle)
        
        return calculo
    
    @transaction.atomic
    def update(self, calculo_id: int, datos: dict[str, Any]) -> CalculoPrestacion:
        """Actualiza un cálculo de prestación"""
        calculo = self.get_by_id(calculo_id)
        if not calculo:
            raise ValueError(f"Cálculo {calculo_id} no encontrado")
        
        detalles = datos.pop('detalles', None)
        
        for campo, valor in datos.items():
            if hasattr(calculo, campo):
                setattr(calculo, campo, valor)
        calculo.save()
        
        if detalles is not None:
            DetalleCalculoPrestacion.objects.filter(calculo=calculo).delete()
            for detalle in detalles:
                DetalleCalculoPrestacion.objects.create(calculo=calculo, **detalle)
        
        return calculo
    
    @transaction.atomic
    def cambiar_estado(
        self,
        calculo_id: int,
        nuevo_estado: str,
        usuario_id: int | None = None,
    ) -> CalculoPrestacion:
        """Cambia el estado de un cálculo"""
        calculo = self.get_by_id(calculo_id)
        if not calculo:
            raise ValueError(f"Cálculo {calculo_id} no encontrado")
        
        calculo.estado = nuevo_estado
        
        if nuevo_estado == 'pagado':
            calculo.fecha_pago = date.today()
        elif nuevo_estado == 'consignado':
            calculo.fecha_consignacion = date.today()
        
        calculo.save()
        return calculo
    
    @transaction.atomic
    def marcar_consignadas(
        self,
        empresa_id: int,
        anio: int,
        fecha_consignacion: date,
        numero_radicado: str | None = None,
    ) -> int:
        """Marca las cesantías como consignadas"""
        return CalculoPrestacion.objects.filter(
            empleado__empresa_id=empresa_id,
            anio=anio,
            tipo_prestacion='cesantias',
            estado='calculado',
        ).update(
            estado='consignado',
            fecha_consignacion=fecha_consignacion,
            numero_radicado=numero_radicado,
        )
    
    def get_resumen_por_tipo(
        self,
        empresa_id: int,
        anio: int,
    ) -> dict[str, Decimal]:
        """Obtiene el resumen de prestaciones por tipo"""
        tipos = ['cesantias', 'intereses_cesantias', 'prima_navidad', 'prima_servicios', 'vacaciones']
        resumen = {}
        
        for tipo in tipos:
            total = CalculoPrestacion.objects.filter(
                empleado__empresa_id=empresa_id,
                anio=anio,
                tipo_prestacion=tipo,
            ).aggregate(total=Sum('valor_total'))['total']
            resumen[tipo] = total or Decimal('0')
        
        return resumen
    
    def exists(self, calculo_id: int) -> bool:
        """Verifica si existe un cálculo"""
        return CalculoPrestacion.objects.filter(pk=calculo_id).exists()


class VacacionesRepository:
    """
    Repositorio para el manejo de vacaciones de empleados.
    """
    
    def get_by_id(self, vacaciones_id: int) -> VacacionesEmpleado | None:
        """Obtiene un registro de vacaciones por su ID"""
        try:
            return VacacionesEmpleado.objects.select_related(
                'empleado',
            ).get(pk=vacaciones_id)
        except VacacionesEmpleado.DoesNotExist:
            return None
    
    def get_by_empleado(
        self,
        empleado_id: int,
        estado: str | None = None,
    ) -> list[VacacionesEmpleado]:
        """Obtiene el historial de vacaciones de un empleado"""
        queryset = VacacionesEmpleado.objects.filter(empleado_id=empleado_id)
        
        if estado:
            queryset = queryset.filter(estado=estado)
        
        return list(queryset.order_by('-fecha_inicio'))
    
    def get_pendientes(self, empleado_id: int) -> list[VacacionesEmpleado]:
        """Obtiene las vacaciones pendientes de un empleado"""
        return list(VacacionesEmpleado.objects.filter(
            empleado_id=empleado_id,
            estado='pendiente',
        ).order_by('-fecha_inicio'))
    
    def get_saldo_dias(self, empleado_id: int) -> dict:
        """Calcula el saldo de días de vacaciones de un empleado"""
        from apps.nomina.infrastructure.models.empleados import Empleado
        
        try:
            empleado = Empleado.objects.get(pk=empleado_id)
        except Empleado.DoesNotExist:
            return {'causados': 0, 'disfrutados': 0, 'pendientes': 0}
        
        # Calcular días causados basado en antigüedad
        fecha_base = empleado.fecha_ingreso
        hoy = date.today()
        dias_trabajados = (hoy - fecha_base).days
        anios_trabajados = dias_trabajados / 365
        dias_causados = int(anios_trabajados * 15)  # 15 días hábiles por año
        
        # Calcular días disfrutados
        dias_disfrutados = VacacionesEmpleado.objects.filter(
            empleado_id=empleado_id,
            estado__in=['disfrutadas', 'pagadas'],
        ).aggregate(total=Sum('dias'))['total'] or 0
        
        return {
            'causados': dias_causados,
            'disfrutados': dias_disfrutados,
            'pendientes': max(0, dias_causados - dias_disfrutados),
            'fecha_ingreso': fecha_base,
            'dias_trabajados': dias_trabajados,
        }
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> VacacionesEmpleado:
        """Crea un nuevo registro de vacaciones"""
        return VacacionesEmpleado.objects.create(**datos)
    
    @transaction.atomic
    def update(self, vacaciones_id: int, datos: dict[str, Any]) -> VacacionesEmpleado:
        """Actualiza un registro de vacaciones"""
        vacaciones = self.get_by_id(vacaciones_id)
        if not vacaciones:
            raise ValueError(f"Vacaciones {vacaciones_id} no encontradas")
        
        for campo, valor in datos.items():
            if hasattr(vacaciones, campo):
                setattr(vacaciones, campo, valor)
        vacaciones.save()
        
        return vacaciones
    
    @transaction.atomic
    def cambiar_estado(
        self,
        vacaciones_id: int,
        nuevo_estado: str,
    ) -> VacacionesEmpleado:
        """Cambia el estado de un registro de vacaciones"""
        vacaciones = self.get_by_id(vacaciones_id)
        if not vacaciones:
            raise ValueError(f"Vacaciones {vacaciones_id} no encontradas")
        
        vacaciones.estado = nuevo_estado
        vacaciones.save()
        
        return vacaciones
    
    def exists(self, vacaciones_id: int) -> bool:
        """Verifica si existe un registro de vacaciones"""
        return VacacionesEmpleado.objects.filter(pk=vacaciones_id).exists()
