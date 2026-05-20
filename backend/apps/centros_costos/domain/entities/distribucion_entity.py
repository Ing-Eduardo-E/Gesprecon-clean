"""
Entidad de dominio: Distribucion

Representa la distribución porcentual de recursos por centro de costos
para una empresa y vigencia fiscal específica.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from apps.comun.utils.money import m2
from datetime import datetime
from typing import Optional, Dict, List


@dataclass
class DistribucionEntity:
    """
    Entidad que representa una Distribución Presupuestal

    Define qué porcentaje de los recursos se asigna a cada centro de costos
    para una empresa y vigencia fiscal específica.

    Atributos:
        id: Identificador único
        empresa_id: ID de la empresa (tenant)
        vigencia_id: ID de la vigencia fiscal
        centro_costo_id: ID del centro de costos
        porcentaje: Porcentaje de distribución (0-100)
        activo: Estado activo/inactivo
        created_at: Fecha de creación
        updated_at: Fecha de actualización
    """

    # Identificación
    empresa_id: int
    vigencia_id: int
    centro_costo_id: int
    id: Optional[int] = None

    # Valor de distribución
    porcentaje: Decimal = field(default_factory=lambda: Decimal('0.00'))

    # Control de estado
    activo: bool = True

    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # Campos relacionales para respuestas (no persistidos)
    _centro_codigo: Optional[str] = field(default=None, init=False, repr=False)
    _centro_nombre: Optional[str] = field(default=None, init=False, repr=False)
    _vigencia_anio: Optional[int] = field(default=None, init=False, repr=False)

    @property
    def centro_codigo(self) -> Optional[str]:
        """Retorna el código del centro de costos (si fue cargado)"""
        return self._centro_codigo

    @property
    def centro_nombre(self) -> Optional[str]:
        """Retorna el nombre del centro de costos (si fue cargado)"""
        return self._centro_nombre

    @property
    def vigencia_anio(self) -> Optional[int]:
        """Retorna el año de la vigencia (si fue cargado)"""
        return self._vigencia_anio

    def set_centro_info(self, codigo: str, nombre: str):
        """Establece la información del centro de costos"""
        self._centro_codigo = codigo
        self._centro_nombre = nombre

    def set_vigencia_info(self, anio: int):
        """Establece la información de la vigencia"""
        self._vigencia_anio = anio

    @property
    def clave_compuesta(self) -> str:
        """
        Clave única compuesta de la distribución

        Formato: {empresa_id}|{vigencia_id}|{centro_costo_id}
        """
        return f"{self.empresa_id}|{self.vigencia_id}|{self.centro_costo_id}"

    @property
    def porcentaje_valido(self) -> bool:
        """Verifica que el porcentaje esté en rango válido"""
        return Decimal('0') <= self.porcentaje <= Decimal('100')

    def actualizar_porcentaje(self, nuevo_porcentaje: Decimal):
        """
        Actualiza el porcentaje de distribución

        Args:
            nuevo_porcentaje: Nuevo porcentaje (0-100)

        Raises:
            ValueError: Si el porcentaje no es válido
        """
        if nuevo_porcentaje < Decimal('0') or nuevo_porcentaje > Decimal('100'):
            raise ValueError(
                f"El porcentaje debe estar entre 0 y 100. Valor recibido: {nuevo_porcentaje}"
            )

        self.porcentaje = nuevo_porcentaje
        self.updated_at = datetime.now()

    def activar(self):
        """Activa la distribución"""
        self.activo = True
        self.updated_at = datetime.now()

    def desactivar(self):
        """Desactiva la distribución"""
        self.activo = False
        self.updated_at = datetime.now()

    def es_compatible_con(self, otra: 'DistribucionEntity') -> bool:
        """
        Verifica si dos distribuciones son compatibles

        Son compatibles si tienen la misma empresa y vigencia
        """
        return (
            self.empresa_id == otra.empresa_id
            and self.vigencia_id == otra.vigencia_id
        )

    def __eq__(self, other) -> bool:
        """Comparación de igualdad basada en clave compuesta"""
        if not isinstance(other, DistribucionEntity):
            return False
        return self.clave_compuesta == other.clave_compuesta

    def __hash__(self) -> int:
        """Hash basado en clave compuesta"""
        return hash(self.clave_compuesta)

    def __lt__(self, other: 'DistribucionEntity') -> bool:
        """Comparación para ordenamiento (por porcentaje descendente)"""
        return self.porcentaje < other.porcentaje

    def __str__(self) -> str:
        """Representación como string"""
        centro = self._centro_nombre or self._centro_codigo or f"ID:{self.centro_costo_id}"
        return (
            f"Distribucion: {centro} ({self.porcentaje}%) - "
            f"Empresa {self.empresa_id}, Vigencia {self._vigencia_anio or self.vigencia_id}"
        )

    def __repr__(self) -> str:
        """Representación para debugging"""
        return (
            f"DistribucionEntity(id={self.id}, empresa_id={self.empresa_id}, "
            f"vigencia_id={self.vigencia_id}, centro_costo_id={self.centro_costo_id}, "
            f"porcentaje={self.porcentaje})"
        )


@dataclass
class DistribucionPorVigencia:
    """
    Agrupa todas las distribuciones de una vigencia

    Contiene distribuciones por centro de costos para una vigencia específica.
    """

    empresa_id: int
    vigencia_id: int
    vigencia_anio: Optional[int] = None
    distribuciones: List[DistribucionEntity] = field(default_factory=list)

    @property
    def total_porcentaje(self) -> Decimal:
        """Retorna la suma de todos los porcentajes activos"""
        return sum(d.porcentaje for d in self.distribuciones if d.activo) or Decimal('0.00')

    @property
    def total_centros(self) -> int:
        """Retorna el total de centros configurados"""
        return len(self.distribuciones)

    @property
    def centros_activos(self) -> int:
        """Retorna el número de centros activos"""
        return sum(1 for d in self.distribuciones if d.activo)

    @property
    def es_completa(self) -> bool:
        """Verifica si la suma es 100% (con tolerancia)"""
        return abs(self.total_porcentaje - Decimal('100')) < Decimal('0.01')

    @property
    def esta_vacia(self) -> bool:
        """Verifica si no tiene distribuciones"""
        return len(self.distribuciones) == 0

    @property
    def porcentaje_faltante(self) -> Decimal:
        """Retorna el porcentaje faltante para completar 100%"""
        return max(Decimal('0'), Decimal('100') - self.total_porcentaje)

    @property
    def porcentaje_excedente(self) -> Decimal:
        """Retorna el porcentaje excedente sobre 100%"""
        return max(Decimal('0'), self.total_porcentaje - Decimal('100'))

    @property
    def es_valida(self) -> bool:
        """Verifica si la configuración es válida"""
        return self.es_completa and not self.esta_vacia

    @property
    def tiene_negativos(self) -> bool:
        """Verifica si hay porcentajes negativos"""
        return any(d.porcentaje < 0 for d in self.distribuciones)

    def agregar_distribucion(self, distribucion: DistribucionEntity):
        """Agrega una distribución a la lista"""
        # Verificar si ya existe y actualizar
        for i, d in enumerate(self.distribuciones):
            if d.centro_costo_id == distribucion.centro_costo_id:
                self.distribuciones[i] = distribucion
                return
        self.distribuciones.append(distribucion)

    def eliminar_distribucion(self, centro_costo_id: int):
        """Elimina una distribución de la lista"""
        self.distribuciones = [
            d for d in self.distribuciones
            if d.centro_costo_id != centro_costo_id
        ]

    def obtener_distribucion(self, centro_costo_id: int) -> Optional[DistribucionEntity]:
        """Obtiene una distribución específica"""
        for d in self.distribuciones:
            if d.centro_costo_id == centro_costo_id:
                return d
        return None

    def ordenar_por_porcentaje(self, descendente: bool = True):
        """Ordena las distribuciones por porcentaje"""
        self.distribuciones.sort(
            key=lambda d: d.porcentaje,
            reverse=descendente
        )

    def obtener_errores(self) -> List[str]:
        """Retorna una lista de errores de validación"""
        errores = []

        if self.esta_vacia:
            errores.append("No hay distribuciones configuradas")
            return errores

        if self.tiene_negativos:
            errores.append("Hay porcentajes negativos")

        if not self.es_completa:
            errores.append(
                f"La distribución está incompleta: "
                f"{self.total_porcentaje}% distribuido, "
                f"{self.porcentaje_faltante}% faltante"
            )

        return errores

    def obtener_resumen(self) -> Dict:
        """
        Obtiene un resumen de la distribución

        Returns:
            Diccionario con información del resumen
        """
        return {
            'empresa_id': self.empresa_id,
            'vigencia_id': self.vigencia_id,
            'vigencia_anio': self.vigencia_anio,
            'total_porcentaje': m2(self.total_porcentaje),
            'total_centros': self.total_centros,
            'centros_activos': self.centros_activos,
            'es_completa': self.es_completa,
            'porcentaje_faltante': m2(self.porcentaje_faltante),
            'porcentaje_excedente': m2(self.porcentaje_excedente),
            'es_valida': self.es_valida,
            'tiene_negativos': self.tiene_negativos,
        }

    def __str__(self) -> str:
        """Representación como string"""
        return (
            f"DistribucionPorVigencia: Empresa {self.empresa_id}, "
            f"Vigencia {self.vigencia_anio or self.vigencia_id} - "
            f"{self.total_porcentaje}% distribuido ({self.total_centros} centros)"
        )

    def __repr__(self) -> str:
        """Representación para debugging"""
        return (
            f"DistribucionPorVigencia(empresa_id={self.empresa_id}, "
            f"vigencia_id={self.vigencia_id}, "
            f"total={self.total_porcentaje}%, "
            f"count={self.total_centros})"
        )


@dataclass
class DistribucionCompleta:
    """
    Representa una distribución completa con información detallada

    Incluye información de la empresa, vigencia y centro de costos.
    """

    distribucion: DistribucionEntity
    empresa_nombre: Optional[str] = None
    vigencia_anio: Optional[int] = None
    centro_codigo: Optional[str] = None
    centro_nombre: Optional[str] = None

    def a_dict(self) -> dict:
        """Convierte a diccionario para respuesta API"""
        return {
            'id': self.distribucion.id,
            'empresa_id': self.distribucion.empresa_id,
            'empresa_nombre': self.empresa_nombre,
            'vigencia_id': self.distribucion.vigencia_id,
            'vigencia_anio': self.vigencia_anio,
            'centro_costo_id': self.distribucion.centro_costo_id,
            'centro_codigo': self.centro_codigo,
            'centro_nombre': self.centro_nombre,
            'porcentaje': m2(self.distribucion.porcentaje),
            'activo': self.distribucion.activo,
            'created_at': self.distribucion.created_at.isoformat() if self.distribucion.created_at else None,
            'updated_at': self.distribucion.updated_at.isoformat() if self.distribucion.updated_at else None,
        }
