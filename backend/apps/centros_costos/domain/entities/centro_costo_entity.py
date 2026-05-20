"""
Entidad de dominio: CentroCosto

Representa un centro de costos en el dominio.
Un centro de costos identifica una unidad funcional de la entidad
a la que se asignan gastos e ingresos presupuestales.

NOTA: Esta entidad es GLOBAL (no multi-tenant) ya que los centros de costos
son definiciones estándar que aplican a todas las empresas según su tipo.
"""
from dataclasses import dataclass, field
from decimal import Decimal
from datetime import datetime
from typing import Optional, List

from ..value_objects.tipo_entidad import TipoEntidadVO
from ..value_objects.codigo_centro_costo import CodigoCentroCostoVO


@dataclass
class CentroCostoEntity:
    """
    Entidad que representa un Centro de Costos en el dominio

    Un centro de costos es la unidad básica de asignación presupuestal.
    Cada entidad (EICE, Alcaldía, Personería, SGP, SGR) tiene sus
    propios centros de costos según normatividad.

    Atributos:
        id: Identificador único
        codigo: Código del centro de costos (ej: ADM, ACU, C_ADM)
        tipo_entidad: Tipo de entidad (EICE, ALCALDIA, etc.)
        nombre: Nombre descriptivo del centro de costos
        descripcion: Descripción extendida opcional
        orden: Orden para mostrar en listados
        activo: Estado activo/inactivo
        created_at: Fecha de creación
        updated_at: Fecha de actualización
    """

    # Identificación
    id: Optional[int]

    # Identificador único
    codigo: str

    # Tipo de entidad que usa este centro
    tipo_entidad: str

    # Información básica
    nombre: str
    descripcion: Optional[str] = None

    # Control de ordenamiento
    orden: int = 0

    # Control de estado
    activo: bool = True

    # Auditoría
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # Campos calculados (no persistidos)
    _codigo_vo: Optional[CodigoCentroCostoVO] = field(default=None, init=False, repr=False)
    _tipo_entidad_vo: Optional[TipoEntidadVO] = field(default=None, init=False, repr=False)

    @property
    def codigo_vo(self) -> CodigoCentroCostoVO:
        """Retorna el Value Object del código"""
        if self._codigo_vo is None or self._codigo_vo.valor != self.codigo:
            self._codigo_vo = CodigoCentroCostoVO(self.codigo)
        return self._codigo_vo

    @property
    def tipo_entidad_vo(self) -> TipoEntidadVO:
        """Retorna el Value Object del tipo de entidad"""
        if self._tipo_entidad_vo is None or self._tipo_entidad_vo.valor != self.tipo_entidad:
            self._tipo_entidad_vo = TipoEntidadVO(self.tipo_entidad)
        return self._tipo_entidad_vo

    @property
    def es_estandar(self) -> bool:
        """Verifica si el código es estándar"""
        return self.codigo_vo.es_estandar

    @property
    def es_eice(self) -> bool:
        """Verifica si es de EICE"""
        return self.codigo_vo.es_eice

    @property
    def es_sgp(self) -> bool:
        """Verifica si es de SGP"""
        return self.codigo_vo.es_sgp

    @property
    def es_sgr(self) -> bool:
        """Verifica si es de SGR"""
        return self.codigo_vo.es_sgr

    @property
    def es_autonomo(self) -> bool:
        """Verifica si es autónomo (sin distribución específica)"""
        return self.codigo_vo.es_autonomo

    @property
    def grupo(self) -> str:
        """Retorna el grupo del código"""
        return self.codigo_vo.grupo

    @property
    def nombre_completo(self) -> str:
        """Retorna el nombre completo con código"""
        return f"{self.codigo} - {self.nombre}"

    @property
    def requiere_distribucion(self) -> bool:
        """
        Determina si el centro requiere distribución porcentual

        Por defecto, los centros autónomos no requieren distribución.
        """
        return not self.es_autonomo

    @property
    def es_servicio_publico(self) -> bool:
        """
        Verifica si el centro corresponde a un servicio público

        En EICE, ciertos centros representan servicios que se distribuyen:
        - C_SAL: Salud
        - C_EDU: Educación
        - C_ASE: Aseo
        """
        if not self.es_eice:
            return False
        return self.codigo in ['C_SAL', 'C_EDU', 'C_ASE', 'C_OBR', 'C_CUL', 'C_DEP']

    def validar_compatibilidad(self, tipo_entidad_usuario: str) -> bool:
        """
        Valida si el centro es compatible con el tipo de entidad

        Args:
            tipo_entidad_usuario: Tipo de entidad del usuario

        Returns:
            True si es compatible, False en caso contrario
        """
        return self.tipo_entidad == tipo_entidad_usuario

    def activar(self):
        """Activa el centro de costos"""
        self.activo = True
        self.updated_at = datetime.now()

    def desactivar(self):
        """
        Desactiva el centro de costos

        Nota: No se puede desactivar si tiene distribuciones activas
        """
        self.activo = False
        self.updated_at = datetime.now()

    def actualizar_nombre(self, nuevo_nombre: str):
        """Actualiza el nombre del centro de costos"""
        if not nuevo_nombre or not nuevo_nombre.strip():
            raise ValueError("El nombre no puede estar vacío")
        self.nombre = nuevo_nombre.strip()
        self.updated_at = datetime.now()

    def actualizar_descripcion(self, nueva_descripcion: Optional[str]):
        """Actualiza la descripción del centro de costos"""
        self.descripcion = nueva_descripcion.strip() if nueva_descripcion else None
        self.updated_at = datetime.now()

    def actualizar_orden(self, nuevo_orden: int):
        """Actualiza el orden del centro de costos"""
        if nuevo_orden < 0:
            raise ValueError("El orden no puede ser negativo")
        self.orden = nuevo_orden
        self.updated_at = datetime.now()

    def __eq__(self, other) -> bool:
        """Comparación de igualdad basada en tipo_entidad y código"""
        if not isinstance(other, CentroCostoEntity):
            return False
        return (
            self.tipo_entidad == other.tipo_entidad
            and self.codigo == other.codigo
        )

    def __hash__(self) -> int:
        """Hash basado en tipo_entidad y código"""
        return hash((self.tipo_entidad, self.codigo))

    def __str__(self) -> str:
        """Representación como string"""
        return self.nombre_completo

    def __repr__(self) -> str:
        """Representación para debugging"""
        return (
            f"CentroCostoEntity(id={self.id}, codigo='{self.codigo}', "
            f"nombre='{self.nombre}', tipo_entidad='{self.tipo_entidad}', "
            f"activo={self.activo})"
        )


@dataclass
class CentroCostoConDistribucion:
    """
    Entidad que representa un Centro de Costos con sus distribuciones

    Incluye información de distribución porcentual para una empresa y vigencia.
    """

    centro: CentroCostoEntity
    porcentaje: Decimal = Decimal('0.00')
    monto_asignado: Decimal = Decimal('0.00')

    @property
    def tiene_distribucion(self) -> bool:
        """Verifica si tiene alguna distribución configurada"""
        return self.porcentaje > 0 or self.monto_asignado > 0

    def __str__(self) -> str:
        """Representación como string"""
        return f"{self.centro} ({self.porcentaje}%)"

    def __repr__(self) -> str:
        """Representación para debugging"""
        return (
            f"CentroCostoConDistribucion(centro={self.centro.codigo}, "
            f"porcentaje={self.porcentaje}, monto={self.monto_asignado})"
        )


@dataclass
class ListaCentrosCostos:
    """
    Contenedor para una lista de centros de costos

    Permite operaciones de conjunto y filtrado sobre centros.
    """

    centros: List[CentroCostoEntity]
    tipo_entidad: Optional[str] = None

    def __len__(self) -> int:
        return len(self.centros)

    def __iter__(self):
        return iter(self.centros)

    def __getitem__(self, index):
        return self.centros[index]

    @property
    def activos(self) -> List[CentroCostoEntity]:
        """Retorna solo los centros activos"""
        return [c for c in self.centros if c.activo]

    @property
    def servicios_publicos(self) -> List[CentroCostoEntity]:
        """Retorna solo los centros que son servicios públicos (para EICE)"""
        return [c for c in self.centros if c.es_servicio_publico]

    @property
    def autonomicos(self) -> List[CentroCostoEntity]:
        """Retorna solo los centros autónomos"""
        return [c for c in self.centros if c.es_autonomo]

    @property
    def requeridos(self) -> List[CentroCostoEntity]:
        """Retorna solo los centros que requieren distribución"""
        return [c for c in self.centros if c.requiere_distribucion]

    def filtrar_por_codigo(self, codigo: str) -> Optional[CentroCostoEntity]:
        """Busca un centro por código"""
        for centro in self.centros:
            if centro.codigo == codigo:
                return centro
        return None

    def obtener_por_ids(self, ids: List[int]) -> List[CentroCostoEntity]:
        """Obtiene centros por una lista de IDs"""
        ids_set = set(ids)
        return [c for c in self.centros if c.id in ids_set]

    def ordenar_por(self, campo: str = 'orden', descendente: bool = False) -> 'ListaCentrosCostos':
        """Retorna una nueva lista ordenada"""
        key_func = lambda c: getattr(c, campo, 0)
        nueva_lista = sorted(self.centros, key=key_func, reverse=descendente)
        return ListaCentrosCostos(centros=nueva_lista, tipo_entidad=self.tipo_entidad)

    def agrupar_por_grupo(self) -> dict[str, List[CentroCostoEntity]]:
        """Agrupa los centros por grupo (ESTANDAR, EICE, SGP, SGR)"""
        resultado: dict[str, List[CentroCostoEntity]] = {}
        for centro in self.centros:
            grupo = centro.grupo
            if grupo not in resultado:
                resultado[grupo] = []
            resultado[grupo].append(centro)
        return resultado

    def __str__(self) -> str:
        """Representación como string"""
        tipo = f" de {self.tipo_entidad}" if self.tipo_entidad else ""
        return f"ListaCentrosCostos{tipo}: {len(self.centros)} centros"
