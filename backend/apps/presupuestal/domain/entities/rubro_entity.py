"""
Entidad de dominio para Rubro Presupuestal
Representa el concepto de negocio puro sin dependencias de infraestructura
"""
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime
from typing import Optional


@dataclass
class RubroPresupuestalEntity:
    """
    Entidad que representa un rubro presupuestal en el dominio
    Línea específica del presupuesto de una empresa para una vigencia fiscal
    """
    # Identificación
    id: Optional[int]
    empresa_id: int
    vigencia: int
    codigo_completo: str
    nivel: int
    tipo: str  # 'A' (Auxiliar) o 'C' (Cuenta Final)

    # Información básica
    nombre_cuenta: str
    definicion: Optional[str]
    soporte_legal: Optional[str]
    tipo_presupuesto: str  # 'INGRESO' o 'GASTO'

    # Centro de costos (solo para EICE y cuentas tipo C)
    centro_costos: Optional[str] = None

    # Campos contables
    cuipo: Optional[str] = None
    contabilidad_1: Optional[str] = None
    contabilidad_2: Optional[str] = None
    contraloria: Optional[str] = None

    # Valores presupuestales
    presupuesto_inicial: Optional[Decimal] = None
    presupuesto_actual: Decimal = Decimal('0.00')
    ejecutado: Decimal = Decimal('0.00')
    cdps_certificados: Decimal = Decimal('0.00')
    disponible: Decimal = Decimal('0.00')

    # Control de aprobación
    presupuesto_aprobado: bool = False
    creado_post_aprobacion: bool = False

    # Estado y auditoría
    activo: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[str] = None

    @property
    def es_cuenta_final(self) -> bool:
        """Determina si es una cuenta final (tipo C)"""
        return self.tipo == 'C'

    @property
    def es_auxiliar(self) -> bool:
        """Determina si es una cuenta auxiliar (tipo A)"""
        return self.tipo == 'A'

    @property
    def puede_eliminarse(self) -> bool:
        """
        Verifica si el rubro puede ser eliminado según reglas de aprobación
        - En borrador: todo puede eliminarse
        - En aprobado: solo los creados post-aprobación pueden eliminarse
        """
        if not self.presupuesto_aprobado:
            return True
        return self.creado_post_aprobacion

    @property
    def puede_modificar_presupuesto_inicial(self) -> bool:
        """
        Verifica si se puede modificar el presupuesto inicial
        - En borrador: todo puede modificarse
        - En aprobado: solo los creados post-aprobación pueden modificarse
        """
        if not self.presupuesto_aprobado:
            return True
        return self.creado_post_aprobacion

    @property
    def puede_editarse(self) -> bool:
        """
        Verifica si el rubro puede ser editado (nombre, descripción, etc.)
        - En borrador: todo puede editarse
        - En aprobado: solo los creados post-aprobación pueden editarse
        """
        if not self.presupuesto_aprobado:
            return True
        return self.creado_post_aprobacion

    def calcular_disponible(self) -> Decimal:
        """Calcula el saldo disponible"""
        return self.presupuesto_actual - self.ejecutado

    def actualizar_disponible(self):
        """Actualiza el campo disponible con el cálculo"""
        self.disponible = self.calcular_disponible()
