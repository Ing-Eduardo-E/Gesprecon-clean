"""
REPOSITORIO: Empleados
Capa de acceso a datos para la gestión de empleados.
"""
from datetime import date
from decimal import Decimal
from typing import Any

from apps.nomina.infrastructure.models.empleados import (
    DatosPersonalesEmpleado,
    Empleado,
    HistoricoCargo,
    HistoricoSalario,
    InformacionBancaria,
    InformacionContractual,
    InformacionSeguridadSocial,
    PersonaACargo,
)
from django.db import transaction
from django.db.models import Q


class EmpleadoRepository:
    """
    Repositorio para el manejo de empleados.
    Implementa el patrón Repository para abstraer el acceso a datos.
    """
    
    def get_by_id(self, empleado_id: int) -> Empleado | None:
        """Obtiene un empleado por su ID con todas sus relaciones"""
        try:
            return Empleado.objects.select_related(
                'datos_personales',
                'informacion_contractual',
                'seguridad_social',
                'informacion_bancaria',
            ).prefetch_related(
                'personas_a_cargo',
                'historico_salarios',
                'historico_cargos',
            ).get(pk=empleado_id)
        except Empleado.DoesNotExist:
            return None
    
    def get_by_documento(self, tipo_documento: str, numero_documento: str) -> Empleado | None:
        """Obtiene un empleado por su documento de identidad"""
        try:
            return Empleado.objects.select_related(
                'datos_personales',
                'informacion_contractual',
            ).get(
                tipo_documento=tipo_documento,
                numero_documento=numero_documento
            )
        except Empleado.DoesNotExist:
            return None
    
    def get_by_empresa(
        self,
        empresa_id: int,
        solo_activos: bool = True,
        cargo: str | None = None,
        dependencia: str | None = None,
        nivel_riesgo_arl: int | None = None,
    ) -> list[Empleado]:
        """Obtiene los empleados de una empresa con filtros opcionales"""
        queryset = Empleado.objects.filter(empresa_id=empresa_id)
        
        if solo_activos:
            queryset = queryset.filter(estado='activo')
        
        if cargo:
            queryset = queryset.filter(cargo__icontains=cargo)
        
        if dependencia:
            queryset = queryset.filter(dependencia__icontains=dependencia)
        
        if nivel_riesgo_arl is not None:
            queryset = queryset.filter(nivel_riesgo_arl=nivel_riesgo_arl)
        
        return list(queryset.select_related(
            'datos_personales',
            'informacion_contractual',
        ).order_by('primer_apellido', 'primer_nombre'))
    
    def get_activos_por_periodo(
        self,
        empresa_id: int,
        fecha_inicio: date,
        fecha_fin: date,
    ) -> list[Empleado]:
        """
        Obtiene los empleados activos durante un período.
        Incluye empleados que ingresaron durante el período o que estaban activos al inicio.
        """
        queryset = Empleado.objects.filter(
            empresa_id=empresa_id,
        ).filter(
            # Empleados que ingresaron antes o durante el período
            Q(fecha_ingreso__lte=fecha_fin)
        ).filter(
            # Y que no se han retirado, o se retiraron después del inicio del período
            Q(fecha_retiro__isnull=True) | Q(fecha_retiro__gte=fecha_inicio)
        )
        
        return list(queryset.select_related(
            'datos_personales',
            'informacion_contractual',
            'seguridad_social',
        ).order_by('primer_apellido', 'primer_nombre'))
    
    def get_con_salario_vigente(
        self,
        empresa_id: int,
        fecha: date,
    ) -> list[dict]:
        """
        Obtiene los empleados con su salario vigente a una fecha determinada.
        """
        empleados = self.get_by_empresa(empresa_id, solo_activos=True)
        resultado = []
        
        for empleado in empleados:
            salario_vigente = self.get_salario_vigente(empleado.id, fecha)
            resultado.append({
                'empleado': empleado,
                'salario': salario_vigente,
            })
        
        return resultado
    
    def get_salario_vigente(self, empleado_id: int, fecha: date) -> Decimal | None:
        """
        Obtiene el salario vigente del empleado a una fecha.
        Busca en el histórico de salarios el último cambio antes de la fecha.
        """
        # Primero buscar en histórico
        historico = HistoricoSalario.objects.filter(
            empleado_id=empleado_id,
            fecha_desde__lte=fecha,
        ).filter(
            Q(fecha_hasta__isnull=True) | Q(fecha_hasta__gte=fecha)
        ).order_by('-fecha_desde').first()
        
        if historico:
            return historico.salario_nuevo
        
        # Si no hay histórico, usar el salario actual del empleado
        try:
            empleado = Empleado.objects.get(pk=empleado_id)
            return empleado.salario_basico
        except Empleado.DoesNotExist:
            return None
    
    def get_cargo_vigente(self, empleado_id: int, fecha: date) -> dict | None:
        """
        Obtiene el cargo vigente del empleado a una fecha.
        """
        historico = HistoricoCargo.objects.filter(
            empleado_id=empleado_id,
            fecha_desde__lte=fecha,
        ).filter(
            Q(fecha_hasta__isnull=True) | Q(fecha_hasta__gte=fecha)
        ).order_by('-fecha_desde').first()
        
        if historico:
            return {
                'cargo': historico.cargo_nuevo,
                'dependencia': historico.dependencia_nueva,
                'desde': historico.fecha_desde,
            }
        
        # Si no hay histórico, usar el cargo actual del empleado
        try:
            empleado = Empleado.objects.get(pk=empleado_id)
            return {
                'cargo': empleado.cargo,
                'dependencia': empleado.dependencia,
                'desde': empleado.fecha_ingreso,
            }
        except Empleado.DoesNotExist:
            return None
    
    @transaction.atomic
    def create(self, datos: dict[str, Any]) -> Empleado:
        """Crea un nuevo empleado con todos sus datos relacionados"""
        # Extraer datos relacionados
        datos_personales = datos.pop('datos_personales', {})
        info_contractual = datos.pop('informacion_contractual', {})
        seguridad_social = datos.pop('seguridad_social', {})
        info_bancaria = datos.pop('informacion_bancaria', {})
        personas_a_cargo = datos.pop('personas_a_cargo', [])
        
        # Crear empleado
        empleado = Empleado.objects.create(**datos)
        
        # Crear datos personales
        if datos_personales:
            DatosPersonalesEmpleado.objects.create(
                empleado=empleado,
                **datos_personales
            )
        
        # Crear información contractual
        if info_contractual:
            InformacionContractual.objects.create(
                empleado=empleado,
                **info_contractual
            )
        
        # Crear seguridad social
        if seguridad_social:
            InformacionSeguridadSocial.objects.create(
                empleado=empleado,
                **seguridad_social
            )
        
        # Crear información bancaria
        if info_bancaria:
            InformacionBancaria.objects.create(
                empleado=empleado,
                **info_bancaria
            )
        
        # Crear personas a cargo
        for persona in personas_a_cargo:
            PersonaACargo.objects.create(
                empleado=empleado,
                **persona
            )
        
        # Registrar salario inicial en histórico
        HistoricoSalario.objects.create(
            empleado=empleado,
            salario_anterior=Decimal('0'),
            salario_nuevo=empleado.salario_basico,
            fecha_desde=empleado.fecha_ingreso,
            motivo='Ingreso',
        )
        
        # Registrar cargo inicial en histórico
        HistoricoCargo.objects.create(
            empleado=empleado,
            cargo_anterior='',
            cargo_nuevo=empleado.cargo,
            dependencia_anterior='',
            dependencia_nueva=empleado.dependencia,
            fecha_desde=empleado.fecha_ingreso,
            motivo='Ingreso',
        )
        
        return empleado
    
    @transaction.atomic
    def update(self, empleado_id: int, datos: dict[str, Any]) -> Empleado:
        """Actualiza un empleado existente"""
        empleado = self.get_by_id(empleado_id)
        if not empleado:
            raise ValueError(f"Empleado {empleado_id} no encontrado")
        
        # Extraer datos relacionados
        datos_personales = datos.pop('datos_personales', None)
        info_contractual = datos.pop('informacion_contractual', None)
        seguridad_social = datos.pop('seguridad_social', None)
        info_bancaria = datos.pop('informacion_bancaria', None)
        
        # Actualizar campos del empleado
        for campo, valor in datos.items():
            if hasattr(empleado, campo):
                setattr(empleado, campo, valor)
        empleado.save()
        
        # Actualizar datos personales
        if datos_personales:
            DatosPersonalesEmpleado.objects.update_or_create(
                empleado=empleado,
                defaults=datos_personales
            )
        
        # Actualizar información contractual
        if info_contractual:
            InformacionContractual.objects.update_or_create(
                empleado=empleado,
                defaults=info_contractual
            )
        
        # Actualizar seguridad social
        if seguridad_social:
            InformacionSeguridadSocial.objects.update_or_create(
                empleado=empleado,
                defaults=seguridad_social
            )
        
        # Actualizar información bancaria
        if info_bancaria:
            InformacionBancaria.objects.update_or_create(
                empleado=empleado,
                defaults=info_bancaria
            )
        
        return empleado
    
    @transaction.atomic
    def registrar_cambio_salario(
        self,
        empleado_id: int,
        nuevo_salario: Decimal,
        fecha_efectiva: date,
        motivo: str,
        usuario_id: int | None = None,
    ) -> HistoricoSalario:
        """Registra un cambio de salario"""
        empleado = self.get_by_id(empleado_id)
        if not empleado:
            raise ValueError(f"Empleado {empleado_id} no encontrado")
        
        salario_anterior = empleado.salario_basico
        
        # Cerrar período del salario anterior
        HistoricoSalario.objects.filter(
            empleado=empleado,
            fecha_hasta__isnull=True,
        ).update(fecha_hasta=fecha_efectiva)
        
        # Crear nuevo registro
        historico = HistoricoSalario.objects.create(
            empleado=empleado,
            salario_anterior=salario_anterior,
            salario_nuevo=nuevo_salario,
            fecha_desde=fecha_efectiva,
            motivo=motivo,
            registrado_por_id=usuario_id,
        )
        
        # Actualizar salario actual del empleado
        empleado.salario_basico = nuevo_salario
        empleado.save()
        
        return historico
    
    @transaction.atomic
    def registrar_cambio_cargo(
        self,
        empleado_id: int,
        nuevo_cargo: str,
        fecha_efectiva: date,
        motivo: str | None = None,
        nueva_dependencia: str | None = None,
        usuario_id: int | None = None,
    ) -> HistoricoCargo:
        """Registra un cambio de cargo"""
        empleado = self.get_by_id(empleado_id)
        if not empleado:
            raise ValueError(f"Empleado {empleado_id} no encontrado")
        
        cargo_anterior = empleado.cargo
        dependencia_anterior = empleado.dependencia
        
        # Cerrar período del cargo anterior
        HistoricoCargo.objects.filter(
            empleado=empleado,
            fecha_hasta__isnull=True,
        ).update(fecha_hasta=fecha_efectiva)
        
        # Crear nuevo registro
        historico = HistoricoCargo.objects.create(
            empleado=empleado,
            cargo_anterior=cargo_anterior,
            cargo_nuevo=nuevo_cargo,
            dependencia_anterior=dependencia_anterior,
            dependencia_nueva=nueva_dependencia or dependencia_anterior,
            fecha_desde=fecha_efectiva,
            motivo=motivo or 'Cambio de cargo',
            registrado_por_id=usuario_id,
        )
        
        # Actualizar cargo actual del empleado
        empleado.cargo = nuevo_cargo
        if nueva_dependencia:
            empleado.dependencia = nueva_dependencia
        empleado.save()
        
        return historico
    
    @transaction.atomic
    def retirar(
        self,
        empleado_id: int,
        fecha_retiro: date,
        tipo_retiro: str,
        motivo: str | None = None,
    ) -> Empleado:
        """Retira un empleado"""
        empleado = self.get_by_id(empleado_id)
        if not empleado:
            raise ValueError(f"Empleado {empleado_id} no encontrado")
        
        empleado.estado = 'retirado'
        empleado.fecha_retiro = fecha_retiro
        empleado.tipo_retiro = tipo_retiro
        empleado.motivo_retiro = motivo
        empleado.save()
        
        # Cerrar históricos abiertos
        HistoricoSalario.objects.filter(
            empleado=empleado,
            fecha_hasta__isnull=True,
        ).update(fecha_hasta=fecha_retiro)
        
        HistoricoCargo.objects.filter(
            empleado=empleado,
            fecha_hasta__isnull=True,
        ).update(fecha_hasta=fecha_retiro)
        
        return empleado
    
    @transaction.atomic
    def reactivar(self, empleado_id: int) -> Empleado:
        """Reactiva un empleado retirado"""
        empleado = self.get_by_id(empleado_id)
        if not empleado:
            raise ValueError(f"Empleado {empleado_id} no encontrado")
        
        empleado.estado = 'activo'
        empleado.fecha_retiro = None
        empleado.tipo_retiro = None
        empleado.motivo_retiro = None
        empleado.save()
        
        return empleado
    
    def get_historico_salarios(self, empleado_id: int) -> list[HistoricoSalario]:
        """Obtiene el histórico de salarios de un empleado"""
        return list(HistoricoSalario.objects.filter(
            empleado_id=empleado_id
        ).order_by('-fecha_desde'))
    
    def get_historico_cargos(self, empleado_id: int) -> list[HistoricoCargo]:
        """Obtiene el histórico de cargos de un empleado"""
        return list(HistoricoCargo.objects.filter(
            empleado_id=empleado_id
        ).order_by('-fecha_desde'))
    
    def get_personas_a_cargo(self, empleado_id: int) -> list[PersonaACargo]:
        """Obtiene las personas a cargo de un empleado"""
        return list(PersonaACargo.objects.filter(
            empleado_id=empleado_id
        ).order_by('nombre'))
    
    def count_by_empresa(self, empresa_id: int, solo_activos: bool = True) -> int:
        """Cuenta los empleados de una empresa"""
        queryset = Empleado.objects.filter(empresa_id=empresa_id)
        if solo_activos:
            queryset = queryset.filter(estado='activo')
        return queryset.count()
    
    def exists(self, empleado_id: int) -> bool:
        """Verifica si existe un empleado"""
        return Empleado.objects.filter(pk=empleado_id).exists()
    
    def exists_documento(self, tipo_documento: str, numero_documento: str, exclude_id: int | None = None) -> bool:
        """Verifica si existe un empleado con el documento dado"""
        queryset = Empleado.objects.filter(
            tipo_documento=tipo_documento,
            numero_documento=numero_documento
        )
        if exclude_id:
            queryset = queryset.exclude(pk=exclude_id)
        return queryset.exists()
