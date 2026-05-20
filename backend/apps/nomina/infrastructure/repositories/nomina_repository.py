"""
REPOSITORIO: Períodos de Nómina
Capa de acceso a datos para la gestión de períodos y nóminas.
"""
from datetime import date
from decimal import Decimal
from typing import Any

from apps.nomina.infrastructure.models.nomina import (
    AporteEmpleador,
    DetalleDeduccion,
    DetalleDevengado,
    NominaEmpleado,
    PeriodoNomina,
    ProvisionPrestacion,
)
from django.db import transaction
from django.db.models import Count, Sum


class PeriodoNominaRepository:
    """
    Repositorio para el manejo de períodos de nómina.
    """
    
    def get_by_id(self, periodo_id: int) -> PeriodoNomina | None:
        """Obtiene un período por su ID con información agregada"""
        try:
            return PeriodoNomina.objects.annotate(
                total_empleados=Count('nominas_empleados'),
                total_devengados_sum=Sum('nominas_empleados__total_devengados'),
                total_deducciones_sum=Sum('nominas_empleados__total_deducciones'),
                total_neto_sum=Sum('nominas_empleados__neto_pagar'),
            ).get(pk=periodo_id)
        except PeriodoNomina.DoesNotExist:
            return None
    
    def get_by_empresa(
        self,
        empresa_id: int,
        anio: int | None = None,
        estado: str | None = None,
        tipo: str | None = None,
    ) -> list[PeriodoNomina]:
        """Obtiene los períodos de una empresa con filtros opcionales"""
        queryset = PeriodoNomina.objects.filter(empresa_id=empresa_id)
        
        if anio:
            queryset = queryset.filter(anio=anio)
        
        if estado:
            queryset = queryset.filter(estado=estado)
        
        if tipo:
            queryset = queryset.filter(tipo_periodo=tipo)
        
        return list(queryset.annotate(
            total_empleados=Count('nominas_empleados'),
            total_neto=Sum('nominas_empleados__neto_pagar'),
        ).order_by('-anio', '-mes', '-quincena'))
    
    def get_periodo_activo(self, empresa_id: int) -> PeriodoNomina | None:
        """Obtiene el período activo (en borrador o calculado) de una empresa"""
        return PeriodoNomina.objects.filter(
            empresa_id=empresa_id,
            estado__in=['borrador', 'calculado'],
        ).order_by('-anio', '-mes', '-quincena').first()
    
    def get_ultimo_periodo_cerrado(self, empresa_id: int) -> PeriodoNomina | None:
        """Obtiene el último período cerrado de una empresa"""
        return PeriodoNomina.objects.filter(
            empresa_id=empresa_id,
            estado='cerrado',
        ).order_by('-anio', '-mes', '-quincena').first()
    
    def get_por_anio_mes(
        self,
        empresa_id: int,
        anio: int,
        mes: int,
        quincena: int | None = None,
    ) -> PeriodoNomina | None:
        """Obtiene un período específico por año, mes y quincena"""
        queryset = PeriodoNomina.objects.filter(
            empresa_id=empresa_id,
            anio=anio,
            mes=mes,
        )
        
        if quincena is not None:
            queryset = queryset.filter(quincena=quincena)
        
        return queryset.first()
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> PeriodoNomina:
        """Crea un nuevo período de nómina"""
        return PeriodoNomina.objects.create(**datos)
    
    @transaction.atomic
    def update(self, periodo_id: int, datos: dict[str, Any]) -> PeriodoNomina:
        """Actualiza un período existente"""
        periodo = self.get_by_id(periodo_id)
        if not periodo:
            raise ValueError(f"Período {periodo_id} no encontrado")
        
        for campo, valor in datos.items():
            if hasattr(periodo, campo):
                setattr(periodo, campo, valor)
        periodo.save()
        
        return periodo
    
    @transaction.atomic
    def cambiar_estado(
        self,
        periodo_id: int,
        nuevo_estado: str,
        usuario_id: int | None = None,
    ) -> PeriodoNomina:
        """Cambia el estado de un período"""
        periodo = self.get_by_id(periodo_id)
        if not periodo:
            raise ValueError(f"Período {periodo_id} no encontrado")
        
        # Validar transiciones de estado permitidas
        transiciones_validas = {
            'borrador': ['calculado', 'anulado'],
            'calculado': ['aprobado', 'borrador', 'anulado'],
            'aprobado': ['cerrado', 'calculado'],
            'cerrado': ['pagado'],
            'pagado': [],
            'anulado': [],
        }
        
        if nuevo_estado not in transiciones_validas.get(periodo.estado, []):
            raise ValueError(
                f"Transición de estado no válida: {periodo.estado} -> {nuevo_estado}"
            )
        
        periodo.estado = nuevo_estado
        
        if nuevo_estado == 'aprobado':
            periodo.fecha_aprobacion = date.today()
            periodo.aprobado_por_id = usuario_id
        elif nuevo_estado == 'cerrado':
            periodo.fecha_cierre = date.today()
        elif nuevo_estado == 'pagado':
            periodo.fecha_pago = date.today()
        
        periodo.save()
        return periodo
    
    def exists(self, periodo_id: int) -> bool:
        """Verifica si existe un período"""
        return PeriodoNomina.objects.filter(pk=periodo_id).exists()
    
    def exists_periodo(
        self,
        empresa_id: int,
        anio: int,
        mes: int,
        quincena: int | None = None,
        exclude_id: int | None = None,
    ) -> bool:
        """Verifica si existe un período para el año/mes/quincena dado"""
        queryset = PeriodoNomina.objects.filter(
            empresa_id=empresa_id,
            anio=anio,
            mes=mes,
        )
        
        if quincena is not None:
            queryset = queryset.filter(quincena=quincena)
        
        if exclude_id:
            queryset = queryset.exclude(pk=exclude_id)
        
        return queryset.exists()
    
    def get_resumen_periodo(self, periodo_id: int) -> dict:
        """Obtiene el resumen financiero de un período"""
        periodo = self.get_by_id(periodo_id)
        if not periodo:
            return {}
        
        resumen = NominaEmpleado.objects.filter(
            periodo_id=periodo_id
        ).aggregate(
            total_empleados=Count('id'),
            total_devengados=Sum('total_devengados'),
            total_deducciones=Sum('total_deducciones'),
            total_neto=Sum('neto_pagar'),
            total_aportes_empleador=Sum('total_aportes_empleador'),
            total_provisiones=Sum('total_provisiones'),
        )
        
        return {
            'periodo': periodo,
            'total_empleados': resumen['total_empleados'] or 0,
            'total_devengados': resumen['total_devengados'] or Decimal('0'),
            'total_deducciones': resumen['total_deducciones'] or Decimal('0'),
            'total_neto': resumen['total_neto'] or Decimal('0'),
            'total_aportes_empleador': resumen['total_aportes_empleador'] or Decimal('0'),
            'total_provisiones': resumen['total_provisiones'] or Decimal('0'),
            'costo_total': (
                (resumen['total_devengados'] or Decimal('0')) +
                (resumen['total_aportes_empleador'] or Decimal('0')) +
                (resumen['total_provisiones'] or Decimal('0'))
            ),
        }


class NominaEmpleadoRepository:
    """
    Repositorio para el manejo de nóminas de empleados.
    """
    
    def get_by_id(self, nomina_id: int) -> NominaEmpleado | None:
        """Obtiene una nómina por su ID con todos los detalles"""
        try:
            return NominaEmpleado.objects.select_related(
                'empleado',
                'periodo',
            ).prefetch_related(
                'detalles_devengados',
                'detalles_deducciones',
                'aportes_empleador',
                'provisiones',
            ).get(pk=nomina_id)
        except NominaEmpleado.DoesNotExist:
            return None
    
    def get_by_periodo(self, periodo_id: int) -> list[NominaEmpleado]:
        """Obtiene todas las nóminas de un período"""
        return list(NominaEmpleado.objects.filter(
            periodo_id=periodo_id
        ).select_related(
            'empleado',
        ).prefetch_related(
            'detalles_devengados',
            'detalles_deducciones',
        ).order_by('empleado__primer_apellido', 'empleado__primer_nombre'))
    
    def get_by_empleado(
        self,
        empleado_id: int,
        anio: int | None = None,
        limit: int | None = None,
    ) -> list[NominaEmpleado]:
        """Obtiene las nóminas de un empleado"""
        queryset = NominaEmpleado.objects.filter(
            empleado_id=empleado_id
        ).select_related(
            'periodo',
        )
        
        if anio:
            queryset = queryset.filter(periodo__anio=anio)
        
        queryset = queryset.order_by('-periodo__anio', '-periodo__mes', '-periodo__quincena')
        
        if limit:
            queryset = queryset[:limit]
        
        return list(queryset)
    
    def get_by_empleado_periodo(
        self,
        empleado_id: int,
        periodo_id: int,
    ) -> NominaEmpleado | None:
        """Obtiene la nómina de un empleado en un período específico"""
        try:
            return NominaEmpleado.objects.select_related(
                'empleado',
                'periodo',
            ).prefetch_related(
                'detalles_devengados',
                'detalles_deducciones',
                'aportes_empleador',
                'provisiones',
            ).get(
                empleado_id=empleado_id,
                periodo_id=periodo_id,
            )
        except NominaEmpleado.DoesNotExist:
            return None
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> NominaEmpleado:
        """Crea una nueva nómina de empleado"""
        # Extraer detalles
        devengados = datos.pop('devengados', [])
        deducciones = datos.pop('deducciones', [])
        aportes = datos.pop('aportes', [])
        provisiones = datos.pop('provisiones', [])
        
        # Crear nómina
        nomina = NominaEmpleado.objects.create(**datos)
        
        # Crear detalles de devengados
        for devengado in devengados:
            DetalleDevengado.objects.create(nomina=nomina, **devengado)
        
        # Crear detalles de deducciones
        for deduccion in deducciones:
            DetalleDeduccion.objects.create(nomina=nomina, **deduccion)
        
        # Crear aportes del empleador
        for aporte in aportes:
            AporteEmpleador.objects.create(nomina=nomina, **aporte)
        
        # Crear provisiones
        for provision in provisiones:
            ProvisionPrestacion.objects.create(nomina=nomina, **provision)
        
        return nomina
    
    @transaction.atomic
    def update(self, nomina_id: int, datos: dict[str, Any]) -> NominaEmpleado:
        """Actualiza una nómina existente"""
        nomina = self.get_by_id(nomina_id)
        if not nomina:
            raise ValueError(f"Nómina {nomina_id} no encontrada")
        
        # Extraer detalles
        devengados = datos.pop('devengados', None)
        deducciones = datos.pop('deducciones', None)
        aportes = datos.pop('aportes', None)
        provisiones = datos.pop('provisiones', None)
        
        # Actualizar campos de la nómina
        for campo, valor in datos.items():
            if hasattr(nomina, campo):
                setattr(nomina, campo, valor)
        nomina.save()
        
        # Actualizar devengados (eliminar y recrear)
        if devengados is not None:
            DetalleDevengado.objects.filter(nomina=nomina).delete()
            for devengado in devengados:
                DetalleDevengado.objects.create(nomina=nomina, **devengado)
        
        # Actualizar deducciones
        if deducciones is not None:
            DetalleDeduccion.objects.filter(nomina=nomina).delete()
            for deduccion in deducciones:
                DetalleDeduccion.objects.create(nomina=nomina, **deduccion)
        
        # Actualizar aportes
        if aportes is not None:
            AporteEmpleador.objects.filter(nomina=nomina).delete()
            for aporte in aportes:
                AporteEmpleador.objects.create(nomina=nomina, **aporte)
        
        # Actualizar provisiones
        if provisiones is not None:
            ProvisionPrestacion.objects.filter(nomina=nomina).delete()
            for provision in provisiones:
                ProvisionPrestacion.objects.create(nomina=nomina, **provision)
        
        return nomina
    
    @transaction.atomic
    def delete_by_periodo(self, periodo_id: int) -> int:
        """Elimina todas las nóminas de un período (para recálculo)"""
        # Primero eliminar detalles
        nominas = NominaEmpleado.objects.filter(periodo_id=periodo_id)
        nomina_ids = list(nominas.values_list('id', flat=True))
        
        DetalleDevengado.objects.filter(nomina_id__in=nomina_ids).delete()
        DetalleDeduccion.objects.filter(nomina_id__in=nomina_ids).delete()
        AporteEmpleador.objects.filter(nomina_id__in=nomina_ids).delete()
        ProvisionPrestacion.objects.filter(nomina_id__in=nomina_ids).delete()
        
        # Eliminar nóminas
        count, _ = nominas.delete()
        return count
    
    def exists(self, nomina_id: int) -> bool:
        """Verifica si existe una nómina"""
        return NominaEmpleado.objects.filter(pk=nomina_id).exists()
    
    def exists_empleado_periodo(self, empleado_id: int, periodo_id: int) -> bool:
        """Verifica si existe una nómina para el empleado en el período"""
        return NominaEmpleado.objects.filter(
            empleado_id=empleado_id,
            periodo_id=periodo_id,
        ).exists()
    
    def get_acumulado_anual(self, empleado_id: int, anio: int) -> dict:
        """Obtiene el acumulado anual de un empleado"""
        acumulado = NominaEmpleado.objects.filter(
            empleado_id=empleado_id,
            periodo__anio=anio,
            periodo__estado__in=['cerrado', 'pagado'],
        ).aggregate(
            total_devengados=Sum('total_devengados'),
            total_deducciones=Sum('total_deducciones'),
            total_neto=Sum('neto_pagar'),
            total_ibc=Sum('ibc_salud'),
            meses_cotizados=Count('id'),
        )
        
        return {
            'anio': anio,
            'total_devengados': acumulado['total_devengados'] or Decimal('0'),
            'total_deducciones': acumulado['total_deducciones'] or Decimal('0'),
            'total_neto': acumulado['total_neto'] or Decimal('0'),
            'total_ibc': acumulado['total_ibc'] or Decimal('0'),
            'meses_cotizados': acumulado['meses_cotizados'] or 0,
        }
    
    def get_devengados(self, nomina_id: int) -> list[DetalleDevengado]:
        """Obtiene los detalles de devengados de una nómina"""
        return list(DetalleDevengado.objects.filter(
            nomina_id=nomina_id
        ).order_by('orden'))
    
    def get_deducciones(self, nomina_id: int) -> list[DetalleDeduccion]:
        """Obtiene los detalles de deducciones de una nómina"""
        return list(DetalleDeduccion.objects.filter(
            nomina_id=nomina_id
        ).order_by('orden'))
    
    def get_aportes_empleador(self, nomina_id: int) -> list[AporteEmpleador]:
        """Obtiene los aportes del empleador de una nómina"""
        return list(AporteEmpleador.objects.filter(
            nomina_id=nomina_id
        ))
    
    def get_provisiones(self, nomina_id: int) -> list[ProvisionPrestacion]:
        """Obtiene las provisiones de una nómina"""
        return list(ProvisionPrestacion.objects.filter(
            nomina_id=nomina_id
        ))
