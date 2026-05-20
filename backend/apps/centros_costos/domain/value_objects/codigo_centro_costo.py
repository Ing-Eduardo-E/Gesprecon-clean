"""
Value Object: CodigoCentroCosto

Define los códigos de centros de costos según el tipo de entidad.

Códigos por tipo de entidad:

ESTÁNDAR (Alcaldía, Personería):
- ADM: Administración Central
- ACU: Autónomo (sin centro de costo específico)

EICE (Empresas Industriales y Comerciales):
- C_ADM: Administración
- C_ACU: Autónomo
- C_ALC: Alcaldía
- C_ASE: Aseo
- C_SAL: Salud
- C_EDU: Educación
- C_CUL: Cultura
- C_DEP: Deporte
- C_OBR: Obras Públicas

SGP (Sistema General de Participaciones):
- S_EDU: Educación
- S_SAL: Salud
- S_AGO: Agua y Saneamiento

SGR (Sistema General de Regalías):
- R_MIN: Minería
- R_HID: Hidrocarburos
"""
from django.db import models
from enum import Enum
from typing import List


class CodigoCentroCostoEnum(str, Enum):
    """
    Enumeración de códigos de centro de costos
    """
    # Códigos Estándar
    ADM = 'ADM'
    ACU = 'ACU'

    # Códigos EICE
    C_ADM = 'C_ADM'
    C_ACU = 'C_ACU'
    C_ALC = 'C_ALC'
    C_ASE = 'C_ASE'
    C_SAL = 'C_SAL'
    C_EDU = 'C_EDU'
    C_CUL = 'C_CUL'
    C_DEP = 'C_DEP'
    C_OBR = 'C_OBR'

    # Códigos SGP
    S_EDU = 'S_EDU'
    S_SAL = 'S_SAL'
    S_AGO = 'S_AGO'

    # Códigos SGR
    R_MIN = 'R_MIN'
    R_HID = 'R_HID'


class CodigoCentroCosto(models.TextChoices):
    """
    Códigos de Centro de Costos por Tipo de Entidad

    Define la codificación estándar utilizada para identificar
    centros de costos según el tipo de entidad.
    """

    # ============ CÓDIGOS ESTÁNDAR ============
    # Usados por Alcaldía y Personería
    ADM = 'ADM', 'Administración Central'
    ACU = 'ACU', 'Autónomo (solo para EICE, NO para PÚBLICAS)'

    # ============ CÓDIGOS EICE ============
    # Empresas Industriales y Comerciales
    C_ADM = 'C_ADM', 'Administración (EICE)'
    C_ACU = 'C_ACU', 'Autónomo (EICE)'
    C_ALC = 'C_ALC', 'Alcaldía (EICE)'
    C_ASE = 'C_ASE', 'Aseo (EICE)'
    C_SAL = 'C_SAL', 'Salud (EICE)'
    C_EDU = 'C_EDU', 'Educación (EICE)'
    C_CUL = 'C_CUL', 'Cultura (EICE)'
    C_DEP = 'C_DEP', 'Deporte (EICE)'
    C_OBR = 'C_OBR', 'Obras Públicas (EICE)'

    # ============ CÓDIGOS SGP ============
    # Sistema General de Participaciones
    S_EDU = 'S_EDU', 'Educación (SGP)'
    S_SAL = 'S_SAL', 'Salud (SGP)'
    S_AGO = 'S_AGO', 'Agua y Saneamiento (SGP)'

    # ============ CÓDIGOS SGR ============
    # Sistema General de Regalías
    R_MIN = 'R_MIN', 'Minería (SGR)'
    R_HID = 'R_HID', 'Hidrocarburos (SGR)'

    @classmethod
    def es_estandar(cls, codigo: str) -> bool:
        """Verifica si el código es estándar (ADM, ACU)"""
        return codigo in [cls.ADM, cls.ACU]

    @classmethod
    def es_eice(cls, codigo: str) -> bool:
        """Verifica si el código es de EICE"""
        return codigo.startswith('C_')

    @classmethod
    def es_sgp(cls, codigo: str) -> bool:
        """Verifica si el código es de SGP"""
        return codigo.startswith('S_')

    @classmethod
    def es_sgr(cls, codigo: str) -> bool:
        """Verifica si el código es de SGR"""
        return codigo.startswith('R_')

    @classmethod
    def es_autonomo(cls, codigo: str) -> bool:
        """Verifica si el código indica autónomo"""
        return codigo in [cls.ACU, cls.C_ACU]

    @classmethod
    def es_servicio_publico(cls, codigo: str) -> bool:
        """
        Verifica si el código corresponde a un servicio público

        Aplicable principalmente para EICE:
        - ASEO: Servicios de aseo
        - SALUD: Servicios de salud
        - EDUCACION: Servicios educativos
        - OBRAS: Obras públicas (infraestructura)
        """
        return codigo in [cls.C_ASE, cls.C_SAL, cls.C_EDU, cls.C_OBR]

    @classmethod
    def obtener_grupo(cls, codigo: str) -> str:
        """
        Obtiene el grupo al que pertenece el código

        Returns:
            'ESTANDAR', 'EICE', 'SGP', 'SGR', o 'DESCONOCIDO'
        """
        if cls.es_estandar(codigo):
            return 'ESTANDAR'
        elif cls.es_eice(codigo):
            return 'EICE'
        elif cls.es_sgp(codigo):
            return 'SGP'
        elif cls.es_sgr(codigo):
            return 'SGR'
        return 'DESCONOCIDO'

    @classmethod
    def obtener_por_grupo(cls, grupo: str) -> List[str]:
        """
        Obtiene todos los códigos de un grupo

        Args:
            grupo: 'ESTANDAR', 'EICE', 'SGP', 'SGR'

        Returns:
            Lista de códigos del grupo
        """
        if grupo == 'ESTANDAR':
            return [cls.ADM, cls.ACU]
        elif grupo == 'EICE':
            return [
                cls.C_ADM, cls.C_ACU, cls.C_ALC, cls.C_ASE,
                cls.C_SAL, cls.C_EDU, cls.C_CUL, cls.C_DEP, cls.C_OBR
            ]
        elif grupo == 'SGP':
            return [cls.S_EDU, cls.S_SAL, cls.S_AGO]
        elif grupo == 'SGR':
            return [cls.R_MIN, cls.R_HID]
        return []

    @classmethod
    def obtener_equivalencia_estandar(cls, codigo: str) -> str:
        """
        Obtiene el código estándar equivalente

        Ejemplo: C_ADM -> ADM, C_ACU -> ACU
        """
        if cls.es_autonomo(codigo):
            return cls.ACU
        elif codigo.startswith('C_'):
            return cls.ADM
        return codigo

    @classmethod
    def obtener_por_tipo_entidad(cls, tipo_entidad: str) -> List[str]:
        """
        Obtiene los códigos válidos para un tipo de entidad

        Args:
            tipo_entidad: Tipo de entidad según TipoEntidad

        Returns:
            Lista de códigos permitidos
        """
        from .tipo_entidad import TipoEntidad

        if tipo_entidad == TipoEntidad.EICE:
            return cls.obtener_por_grupo('EICE')
        elif TipoEntidad.es_sgp(tipo_entidad):
            return cls.obtener_por_grupo('SGP')
        elif TipoEntidad.es_sgr(tipo_entidad):
            return cls.obtener_por_grupo('SGR')
        else:
            # Alcaldía y Personería
            return cls.obtener_por_grupo('ESTANDAR')


class CodigoCentroCostoVO:
    """
    Value Object para Código de Centro de Costos

    Encapsula la lógica de validación y operaciones relacionadas
    con el código del centro de costos.
    """

    def __init__(self, valor: str):
        """
        Inicializa el Value Object

        Args:
            valor: Código del centro de costos

        Raises:
            ValueError: Si el código no es válido
        """
        self._valor = valor
        self._validar()

    def _validar(self):
        """Valida que el código sea válido"""
        if self._valor not in CodigoCentroCosto.values:
            raise ValueError(
                f"Código de centro de costos inválido: {self._valor}. "
                f"Valores válidos: {list(CodigoCentroCosto.values)}"
            )

    @property
    def valor(self) -> str:
        """Retorna el valor del código"""
        return self._valor

    @property
    def nombre(self) -> str:
        """Retorna el nombre legible del código"""
        return CodigoCentroCosto(self._valor).label

    @property
    def grupo(self) -> str:
        """Retorna el grupo del código"""
        return CodigoCentroCosto.obtener_grupo(self._valor)

    @property
    def es_estandar(self) -> bool:
        """Verifica si es estándar"""
        return CodigoCentroCosto.es_estandar(self._valor)

    @property
    def es_eice(self) -> bool:
        """Verifica si es de EICE"""
        return CodigoCentroCosto.es_eice(self._valor)

    @property
    def es_sgp(self) -> bool:
        """Verifica si es de SGP"""
        return CodigoCentroCosto.es_sgp(self._valor)

    @property
    def es_sgr(self) -> bool:
        """Verifica si es de SGR"""
        return CodigoCentroCosto.es_sgr(self._valor)

    @property
    def es_autonomo(self) -> bool:
        """Verifica si indica autónomo"""
        return CodigoCentroCosto.es_autonomo(self._valor)

    @property
    def es_servicio_publico(self) -> bool:
        """Verifica si es servicio público"""
        return CodigoCentroCosto.es_servicio_publico(self._valor)

    @property
    def equivalencia_estandar(self) -> str:
        """Obtiene el código estándar equivalente"""
        return CodigoCentroCosto.obtener_equivalencia_estandar(self._valor)

    @property
    def requiere_distribucion(self) -> bool:
        """
        Determina si el código requiere distribución porcentual

        Por defecto, ADM requiere distribución, ACU no.
        """
        return not self.es_autonomo

    def __eq__(self, other) -> bool:
        """Comparación de igualdad"""
        if not isinstance(other, (CodigoCentroCostoVO, str)):
            return False
        return str(self) == str(other)

    def __str__(self) -> str:
        """Representación como string"""
        return self._valor

    def __repr__(self) -> str:
        """Representación para debugging"""
        return f"CodigoCentroCostoVO(valor='{self._valor}', nombre='{self.nombre}')"

    def __hash__(self) -> int:
        """Hash para uso en sets/dicts"""
        return hash(self._valor)


# Referencias para compatibilidad con código que usa enums directamente
EICE_CODES = CodigoCentroCosto.obtener_por_grupo('EICE')
SGP_CODES = CodigoCentroCosto.obtener_por_grupo('SGP')
SGR_CODES = CodigoCentroCosto.obtener_por_grupo('SGR')
ESTANDAR_CODES = CodigoCentroCosto.obtener_por_grupo('ESTANDAR')
