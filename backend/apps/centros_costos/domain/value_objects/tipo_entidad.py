"""
Value Object: TipoEntidad

Define los tipos de entidad pública colombiana para centros de costos.

Tipos de entidades según normatividad colombiana:
- EICE: Empresas Industriales y Comerciales del Estado
- ALCALDIA: Alcaldías municipales
- PERSONERIA: Personerías municipales
- SGP: Sistema General de Participaciones
  - SGP_SALUD: Sector Salud
  - SGP_EDUCACION: Sector Educación
  - SGP_AGO: Agua Potable y Saneamiento Básico
- SGR: Sistema General de Regalías
  - SGR_MINERIA: Sector Minería
  - SGR_HIDROCARBUROS: Sector Hidrocarburos
"""
from django.db import models
from enum import Enum


class TipoEntidadEnum(str, Enum):
    """
    Enumeración de tipos de entidad para centros de costos
    """
    EICE = 'EICE'
    ALCALDIA = 'ALCALDIA'
    PERSONERIA = 'PERSONERIA'
    SGP_SALUD = 'SGP_SALUD'
    SGP_EDUCACION = 'SGP_EDUCACION'
    SGP_AGO = 'SGP_AGO'
    SGR_MINERIA = 'SGR_MINERIA'
    SGR_HIDROCARBUROS = 'SGR_HIDROCARBUROS'


class TipoEntidad(models.TextChoices):
    """
    Tipos de Entidad para Centros de Costos

    Basado en normatividad colombiana para entidades públicas.
    Se utiliza para clasificar los centros de costos según el tipo
    de entidad que los utiliza.
    """

    # Entidades Territoriales
    ALCALDIA = 'ALCALDIA', 'Alcaldía Municipal'

    # Control Fiscal
    PERSONERIA = 'PERSONERIA', 'Personería Municipal'

    # Empresas Industriales y Comerciales
    EICE = 'EICE', 'EICE (Empresas Industriales y Comerciales)'

    # Sistema General de Participaciones (SGP)
    SGP_SALUD = 'SGP_SALUD', 'SGP - Sector Salud'
    SGP_EDUCACION = 'SGP_EDUCACION', 'SGP - Sector Educación'
    SGP_AGO = 'SGP_AGO', 'SGP - Agua y Saneamiento'

    # Sistema General de Regalías (SGR)
    SGR_MINERIA = 'SGR_MINERIA', 'SGR - Sector Minería'
    SGR_HIDROCARBUROS = 'SGR_HIDROCARBUROS', 'SGR - Sector Hidrocarburos'

    @classmethod
    def es_eice(cls, tipo: str) -> bool:
        """Verifica si el tipo es EICE"""
        return tipo == cls.EICE

    @classmethod
    def es_sgp(cls, tipo: str) -> bool:
        """Verifica si el tipo pertenece al SGP"""
        return tipo in [cls.SGP_SALUD, cls.SGP_EDUCACION, cls.SGP_AGO]

    @classmethod
    def es_sgr(cls, tipo: str) -> bool:
        """Verifica si el tipo pertenece al SGR"""
        return tipo in [cls.SGR_MINERIA, cls.SGR_HIDROCARBUROS]

    @classmethod
    def tiene_centros_propios(cls, tipo: str) -> bool:
        """
        Determina si el tipo de entidad tiene sus propios centros de costos

        - EICE: Tiene centros propios (ADM, ACU, ALC, ASE, etc.)
        - ALCALDIA/PERSONERIA: Usan códigos estándar
        - SGP/SGR: Usan códigos específicos del sector
        """
        return cls.es_eice(tipo) or cls.es_sgp(tipo) or cls.es_sgr(tipo)

    @classmethod
    def obtener_por_grupo(cls, grupo: str) -> list[str]:
        """
        Obtiene los tipos de entidad por grupo

        Args:
            grupo: Nombre del grupo ('SGP', 'SGR', 'TERRITORIAL')

        Returns:
            Lista de tipos de entidad del grupo
        """
        if grupo == 'SGP':
            return [cls.SGP_SALUD, cls.SGP_EDUCACION, cls.SGP_AGO]
        elif grupo == 'SGR':
            return [cls.SGR_MINERIA, cls.SGR_HIDROCARBUROS]
        elif grupo == 'TERRITORIAL':
            return [cls.ALCALDIA, cls.PERSONERIA]
        elif grupo == 'EICE':
            return [cls.EICE]
        return []

    @classmethod
    def obtener_codigos_permitidos(cls, tipo: str) -> list[str]:
        """
        Obtiene los códigos permitidos para un tipo de entidad

        Esto se usará en combinación con CodigoCentroCosto
        """
        from .codigo_centro_costo import CodigoCentroCosto

        if cls.es_eice(tipo):
            # EICE usa sus propios códigos
            return [c for c in CodigoCentroCosto.values if c.startswith('C')]
        elif cls.es_sgp(tipo):
            # SGP usa códigos específicos
            return [c for c in CodigoCentroCosto.values if c.startswith('S')]
        elif cls.es_sgr(tipo):
            # SGR usa códigos específicos
            return [c for c in CodigoCentroCosto.values if c.startswith('R')]
        else:
            # Alcaldía/Personería (PÚBLICAS) usan solo ADM
            return ['ADM']

    @classmethod
    def obtener_codigos_servicios_publicos(cls, tipo: str) -> list[str]:
        """
        Obtiene los códigos de servicios públicos para un tipo de entidad

        Aplicable principalmente para EICE.

        Args:
            tipo: Tipo de entidad

        Returns:
            Lista de códigos de servicios públicos
        """
        from .codigo_centro_costo import CodigoCentroCosto

        # Para EICE, servicios públicos son: ASEO, SALUD, EDUCACION, AGUA
        codigos_servicios = ['C_ASE', 'C_SAL', 'C_EDU', 'C_OBR']

        if cls.es_eice(tipo):
            return [c for c in codigos_servicios if c in CodigoCentroCosto.values]

        # Para otros tipos, no aplica
        return []


class TipoEntidadVO:
    """
    Value Object para Tipo de Entidad

    Encapsula la lógica de validación y operaciones relacionadas
    con el tipo de entidad para centros de costos.
    """

    def __init__(self, valor: str):
        """
        Inicializa el Value Object

        Args:
            valor: Código del tipo de entidad

        Raises:
            ValueError: Si el tipo de entidad no es válido
        """
        self._valor = valor
        self._validar()

    def _validar(self):
        """Valida que el tipo de entidad sea válido"""
        if self._valor not in TipoEntidad.values:
            raise ValueError(
                f"Tipo de entidad inválido: {self._valor}. "
                f"Valores válidos: {list(TipoEntidad.values)}"
            )

    @property
    def valor(self) -> str:
        """Retorna el valor del tipo de entidad"""
        return self._valor

    @property
    def nombre(self) -> str:
        """Retorna el nombre legible del tipo de entidad"""
        return TipoEntidad(self._valor).label

    @property
    def es_eice(self) -> bool:
        """Verifica si es EICE"""
        return TipoEntidad.es_eice(self._valor)

    @property
    def es_sgp(self) -> bool:
        """Verifica si pertenece al SGP"""
        return TipoEntidad.es_sgp(self._valor)

    @property
    def es_sgr(self) -> bool:
        """Verifica si pertenece al SGR"""
        return TipoEntidad.es_sgr(self._valor)

    @property
    def tiene_centros_propios(self) -> bool:
        """Verifica si tiene centros propios"""
        return TipoEntidad.tiene_centros_propios(self._valor)

    @property
    def codigos_permitidos(self) -> list[str]:
        """Obtiene los códigos de centro permitidos"""
        return TipoEntidad.obtener_codigos_permitidos(self._valor)

    def __eq__(self, other) -> bool:
        """Comparación de igualdad"""
        if not isinstance(other, (TipoEntidadVO, str)):
            return False
        return str(self) == str(other)

    def __str__(self) -> str:
        """Representación como string"""
        return self._valor

    def __repr__(self) -> str:
        """Representación para debugging"""
        return f"TipoEntidadVO(valor='{self._valor}', nombre='{self.nombre}')"

    def __hash__(self) -> int:
        """Hash para uso en sets/dicts"""
        return hash(self._valor)
