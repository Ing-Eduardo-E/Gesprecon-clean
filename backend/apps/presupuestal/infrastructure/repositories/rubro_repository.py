"""
Implementación concreta del repositorio de Rubros Presupuestales
Traduce entre la capa de dominio y la infraestructura Django ORM
"""
from typing import List, Optional
from decimal import Decimal
from django.db.models import Sum, Q

from ...domain.entities.rubro_entity import RubroPresupuestalEntity
from ...domain.interfaces.rubro_repository import IRubroPresupuestalRepository
from ..models.rubro import RubroPresupuestal


class RubroPresupuestalRepository(IRubroPresupuestalRepository):
    """
    Repositorio concreto que implementa la interfaz IRubroPresupuestalRepository
    Maneja la persistencia usando Django ORM
    """

    def _to_entity(self, model: RubroPresupuestal) -> RubroPresupuestalEntity:
        """Convierte un modelo Django a una entidad de dominio"""
        return RubroPresupuestalEntity(
            id=model.id,
            empresa_id=model.empresa_id,
            vigencia=model.vigencia,
            codigo_completo=model.codigo_completo,
            nivel=model.nivel,
            tipo=model.tipo,
            nombre_cuenta=model.nombre_cuenta,
            definicion=model.definicion,
            soporte_legal=model.soporte_legal,
            tipo_presupuesto=model.tipo_presupuesto,
            centro_costos=model.centro_costos,
            cuipo=model.cuipo,
            contabilidad_1=model.contabilidad_1,
            contabilidad_2=model.contabilidad_2,
            contraloria=model.contraloria,
            presupuesto_inicial=model.presupuesto_inicial,
            presupuesto_actual=model.presupuesto_actual,
            ejecutado=model.ejecutado,
            cdps_certificados=model.cdps_certificados,
            disponible=model.disponible,
            presupuesto_aprobado=model.presupuesto_aprobado,
            creado_post_aprobacion=model.creado_post_aprobacion,
            activo=model.activo,
            created_at=model.created_at,
            updated_at=model.updated_at,
            created_by=model.created_by,
        )

    def _to_model(self, entity: RubroPresupuestalEntity, model: Optional[RubroPresupuestal] = None) -> RubroPresupuestal:
        """Convierte una entidad de dominio a un modelo Django"""
        if model is None:
            model = RubroPresupuestal()

        model.empresa_id = entity.empresa_id
        model.vigencia = entity.vigencia
        model.codigo_completo = entity.codigo_completo
        model.nivel = entity.nivel
        model.tipo = entity.tipo
        model.nombre_cuenta = entity.nombre_cuenta
        model.definicion = entity.definicion
        model.soporte_legal = entity.soporte_legal
        model.tipo_presupuesto = entity.tipo_presupuesto
        model.centro_costos = entity.centro_costos
        model.cuipo = entity.cuipo
        model.contabilidad_1 = entity.contabilidad_1
        model.contabilidad_2 = entity.contabilidad_2
        model.contraloria = entity.contraloria
        model.presupuesto_inicial = entity.presupuesto_inicial
        model.presupuesto_actual = entity.presupuesto_actual
        model.ejecutado = entity.ejecutado
        model.disponible = entity.disponible
        model.presupuesto_aprobado = entity.presupuesto_aprobado
        model.creado_post_aprobacion = entity.creado_post_aprobacion
        model.activo = entity.activo
        model.created_by = entity.created_by

        return model

    # === OPERACIONES CRUD BÁSICAS ===

    def crear(self, rubro: RubroPresupuestalEntity) -> RubroPresupuestalEntity:
        """Crea un nuevo rubro presupuestal"""
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"💾 REPOSITORY - Creando rubro: {rubro.codigo_completo}")
        logger.info(f"   Entity valores ANTES de _to_model:")
        logger.info(f"   - contabilidad_1: {rubro.contabilidad_1} (tipo: {type(rubro.contabilidad_1)})")
        logger.info(f"   - contabilidad_2: {rubro.contabilidad_2} (tipo: {type(rubro.contabilidad_2)})")
        logger.info(f"   - contraloria: {rubro.contraloria} (tipo: {type(rubro.contraloria)})")
        
        model = self._to_model(rubro)
        
        logger.info(f"   Model valores DESPUÉS de _to_model:")
        logger.info(f"   - contabilidad_1: {model.contabilidad_1} (tipo: {type(model.contabilidad_1)})")
        logger.info(f"   - contabilidad_2: {model.contabilidad_2} (tipo: {type(model.contabilidad_2)})")
        logger.info(f"   - contraloria: {model.contraloria} (tipo: {type(model.contraloria)})")
        
        model.save()
        
        logger.info(f"   Model valores DESPUÉS de save():")
        logger.info(f"   - contabilidad_1: {model.contabilidad_1}")
        logger.info(f"   - contabilidad_2: {model.contabilidad_2}")
        logger.info(f"   - contraloria: {model.contraloria}")
        
        return self._to_entity(model)

    def actualizar(self, rubro: RubroPresupuestalEntity) -> RubroPresupuestalEntity:
        """Actualiza un rubro presupuestal existente"""
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"💾 REPOSITORY - Actualizando rubro ID {rubro.id}")
        logger.info(f"   Entity valores ANTES de _to_model:")
        logger.info(f"   - contabilidad_1: {rubro.contabilidad_1}")
        logger.info(f"   - contabilidad_2: {rubro.contabilidad_2}")
        logger.info(f"   - contraloria: {rubro.contraloria}")
        
        model = RubroPresupuestal.objects.get(id=rubro.id)
        
        logger.info(f"   Model valores ANTES de _to_model:")
        logger.info(f"   - contabilidad_1: {model.contabilidad_1}")
        logger.info(f"   - contabilidad_2: {model.contabilidad_2}")
        logger.info(f"   - contraloria: {model.contraloria}")
        
        model = self._to_model(rubro, model)
        
        logger.info(f"   Model valores DESPUÉS de _to_model:")
        logger.info(f"   - contabilidad_1: {model.contabilidad_1}")
        logger.info(f"   - contabilidad_2: {model.contabilidad_2}")
        logger.info(f"   - contraloria: {model.contraloria}")
        
        model.save()
        
        logger.info(f"   Model valores DESPUÉS de save():")
        logger.info(f"   - contabilidad_1: {model.contabilidad_1}")
        logger.info(f"   - contabilidad_2: {model.contabilidad_2}")
        logger.info(f"   - contraloria: {model.contraloria}")
        
        return self._to_entity(model)

    def tiene_hijos(self, rubro_id: int) -> tuple[bool, int]:
        """
        Verifica si un rubro tiene rubros hijos dependientes

        Args:
            rubro_id: ID del rubro a verificar

        Returns:
            tuple: (tiene_hijos: bool, cantidad: int)
            - tiene_hijos: True si tiene al menos un hijo
            - cantidad: Número de rubros hijos encontrados
        """
        try:
            rubro = RubroPresupuestal.objects.get(id=rubro_id)

            # Buscar rubros que comiencen con el código del padre + "."
            # Ejemplo: para "1.1" busca "1.1.01", "1.1.02", etc. (no "1.10")
            codigo_patron = f"{rubro.codigo_completo}."

            hijos = RubroPresupuestal.objects.filter(
                empresa=rubro.empresa,
                vigencia=rubro.vigencia,
                tipo_presupuesto=rubro.tipo_presupuesto,
                codigo_completo__startswith=codigo_patron
            )

            cantidad = hijos.count()
            return (cantidad > 0, cantidad)

        except RubroPresupuestal.DoesNotExist:
            return (False, 0)

    def eliminar(self, rubro_id: int) -> bool:
        """Elimina un rubro presupuestal"""
        try:
            rubro = RubroPresupuestal.objects.get(id=rubro_id)
            rubro.delete()
            return True
        except RubroPresupuestal.DoesNotExist:
            return False

    # === CONSULTAS BÁSICAS ===

    def obtener_por_id(self, rubro_id: int) -> Optional[RubroPresupuestalEntity]:
        """Obtiene un rubro por su ID"""
        try:
            model = RubroPresupuestal.objects.get(id=rubro_id)
            return self._to_entity(model)
        except RubroPresupuestal.DoesNotExist:
            return None

    def obtener_por_codigo(
        self, empresa_id: int, vigencia: int, codigo_completo: str
    ) -> Optional[RubroPresupuestalEntity]:
        """Obtiene un rubro por su código completo"""
        try:
            model = RubroPresupuestal.objects.get(
                empresa_id=empresa_id,
                vigencia=vigencia,
                codigo_completo=codigo_completo
            )
            return self._to_entity(model)
        except RubroPresupuestal.DoesNotExist:
            return None

    # === CONSULTAS DE LISTADO ===

    def listar_por_empresa_vigencia(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: Optional[str] = None
    ) -> List[RubroPresupuestalEntity]:
        """Lista todos los rubros de una empresa para una vigencia"""
        queryset = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            activo=True
        )

        if tipo_presupuesto:
            queryset = queryset.filter(tipo_presupuesto=tipo_presupuesto)

        queryset = queryset.order_by('codigo_completo')

        return [self._to_entity(model) for model in queryset]

    def listar_cuentas_finales(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: str
    ) -> List[RubroPresupuestalEntity]:
        """Lista solo las cuentas finales (tipo C) de una empresa"""
        queryset = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo='C',  # Solo cuentas finales
            tipo_presupuesto=tipo_presupuesto,
            activo=True
        ).order_by('codigo_completo')

        return [self._to_entity(model) for model in queryset]

    def listar_por_nivel(
        self, empresa_id: int, vigencia: int, nivel: int
    ) -> List[RubroPresupuestalEntity]:
        """Lista rubros por nivel jerárquico"""
        queryset = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            nivel=nivel,
            activo=True
        ).order_by('codigo_completo')

        return [self._to_entity(model) for model in queryset]

    # === VALIDACIONES Y VERIFICACIONES ===

    def existe_codigo(
        self, empresa_id: int, vigencia: int, codigo_completo: str
    ) -> bool:
        """Verifica si existe un código para una empresa y vigencia"""
        return RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            codigo_completo=codigo_completo
        ).exists()

    # === CÁLCULOS Y AGREGACIONES ===

    def calcular_total_presupuesto_inicial(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: str
    ) -> Decimal:
        """Calcula el total del presupuesto inicial por tipo"""
        resultado = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto,
            tipo='C',  # Solo cuentas finales
            activo=True
        ).aggregate(total=Sum('presupuesto_inicial'))

        return resultado['total'] or Decimal('0.00')

    def calcular_total_ejecutado(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: str
    ) -> Decimal:
        """Calcula el total ejecutado por tipo"""
        resultado = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto,
            tipo='C',  # Solo cuentas finales
            activo=True
        ).aggregate(total=Sum('ejecutado'))

        return resultado['total'] or Decimal('0.00')

    def calcular_total_disponible(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: str
    ) -> Decimal:
        """Calcula el total disponible por tipo"""
        resultado = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto,
            tipo='C',  # Solo cuentas finales
            activo=True
        ).aggregate(total=Sum('disponible'))

        return resultado['total'] or Decimal('0.00')

    # === OPERACIONES DE APROBACIÓN ===

    def aprobar_presupuesto(
        self, empresa_id: int, vigencia: int
    ) -> int:
        """
        Marca todos los rubros de una empresa/vigencia como aprobados
        Retorna la cantidad de rubros afectados
        """
        resultado = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            activo=True
        ).update(presupuesto_aprobado=True)

        return resultado

    def obtener_rubros_sin_valor(
        self, empresa_id: int, vigencia: int
    ) -> List[RubroPresupuestalEntity]:
        """
        Obtiene rubros tipo C sin valor asignado (validación)
        
        IMPORTANTE: Excluye rubros con creado_post_aprobacion=True porque estos
        fueron creados después de la aprobación inicial y pueden tener valor 0
        (ej: nuevas fuentes de financiamiento, regalías, etc.)
        """
        queryset = RubroPresupuestal.objects.filter(
            Q(empresa_id=empresa_id) &
            Q(vigencia=vigencia) &
            Q(tipo='C') &  # Solo cuentas finales
            Q(activo=True) &
            Q(creado_post_aprobacion=False) &  # Excluir rubros creados post-aprobación
            (Q(presupuesto_inicial__isnull=True) | Q(presupuesto_inicial=0))
        ).order_by('codigo_completo')

        return [self._to_entity(model) for model in queryset]

    def desaprobar_presupuesto(
        self, empresa_id: int, vigencia: int, tipo_presupuesto: Optional[str] = None
    ) -> int:
        """
        Marca rubros de una empresa/vigencia como NO aprobados
        Si se especifica tipo_presupuesto, solo desaprueba ese tipo
        Retorna la cantidad de rubros afectados
        """
        queryset = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            activo=True
        )
        
        if tipo_presupuesto:
            queryset = queryset.filter(tipo_presupuesto=tipo_presupuesto)
        
        resultado = queryset.update(presupuesto_aprobado=False)

        return resultado

    def validar_balance_presupuestal(
        self, empresa_id: int, vigencia: int
    ) -> dict:
        """
        Valida que ingresos = gastos para una vigencia

        Returns:
            Dict con:
            - balanceado: bool
            - total_ingresos: Decimal
            - total_gastos: Decimal
            - diferencia: Decimal
            - ingreso_aprobado: bool
            - gasto_aprobado: bool
            - puede_ejecutar: bool
        """
        from ...domain.value_objects.tipos_presupuestales import TipoPresupuesto
        from ..models.aprobacion_presupuestal import AprobacionPresupuestalInicial

        # Calcular totales
        total_ingresos = self.calcular_total_presupuesto_inicial(
            empresa_id, vigencia, TipoPresupuesto.INGRESO
        )
        total_gastos = self.calcular_total_presupuesto_inicial(
            empresa_id, vigencia, TipoPresupuesto.GASTO
        )

        balanceado = total_ingresos == total_gastos
        diferencia = abs(total_ingresos - total_gastos)

        # Verificar que ambos tipos están aprobados
        ingreso_aprobado = AprobacionPresupuestalInicial.presupuesto_esta_aprobado(
            empresa_id, vigencia, TipoPresupuesto.INGRESO
        )
        gasto_aprobado = AprobacionPresupuestalInicial.presupuesto_esta_aprobado(
            empresa_id, vigencia, TipoPresupuesto.GASTO
        )

        puede_ejecutar = balanceado and ingreso_aprobado and gasto_aprobado

        return {
            'balanceado': balanceado,
            'total_ingresos': total_ingresos,
            'total_gastos': total_gastos,
            'diferencia': diferencia,
            'ingreso_aprobado': ingreso_aprobado,
            'gasto_aprobado': gasto_aprobado,
            'puede_ejecutar': puede_ejecutar
        }
