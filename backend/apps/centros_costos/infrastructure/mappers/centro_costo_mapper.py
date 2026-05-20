"""
Mapper: CentroCostoMapper

Convierte entre entidades de dominio y modelos Django.
"""
from typing import List, Optional
from apps.comun.utils.money import m2

from ...domain.entities.centro_costo_entity import (
    CentroCostoEntity,
    CentroCostoConDistribucion,
    ListaCentrosCostos
)
from ..models.centro_costo_model import CentroCostoModel


class CentroCostoMapper:
    """
    Mapper para conversión entre entidad y modelo de CentroCosto
    """

    @staticmethod
    def entidad_a_modelo(entidad: CentroCostoEntity) -> CentroCostoModel:
        """
        Convierte una entidad de dominio a modelo Django

        Args:
            entidad: Entidad de dominio CentroCostoEntity

        Returns:
            Instancia de CentroCostoModel (sin guardar)
        """
        modelo = CentroCostoModel(
            codigo=entidad.codigo,
            tipo_entidad=entidad.tipo_entidad,
            nombre=entidad.nombre,
            descripcion=entidad.descripcion,
            orden=entidad.orden,
            activo=entidad.activo,
        )

        if entidad.id:
            modelo.id = entidad.id

        return modelo

    @staticmethod
    def modelo_a_entidad(modelo: CentroCostoModel) -> CentroCostoEntity:
        """
        Convierte un modelo Django a entidad de dominio

        Args:
            modelo: Modelo Django CentroCostoModel

        Returns:
            Entidad de dominio CentroCostoEntity
        """
        return CentroCostoEntity(
            id=modelo.id,
            codigo=modelo.codigo,
            tipo_entidad=modelo.tipo_entidad,
            nombre=modelo.nombre,
            descripcion=modelo.descripcion,
            orden=modelo.orden,
            activo=modelo.activo,
            created_at=modelo.created_at,
            updated_at=modelo.updated_at,
        )

    @staticmethod
    def lista_modelos_a_entidades(
        modelos: List[CentroCostoModel]
    ) -> ListaCentrosCostos:
        """
        Convierte una lista de modelos a entidades

        Args:
            modelos: Lista de modelos Django

        Returns:
            ListaCentrosCostos con las entidades de dominio
        """
        entidades = [
            CentroCostoMapper.modelo_a_entidad(m)
            for m in modelos
        ]
        return ListaCentrosCostos(centros=entidades)

    @staticmethod
    def lista_entidades_a_modelos(
        entidades: List[CentroCostoEntity]
    ) -> List[CentroCostoModel]:
        """
        Convierte una lista de entidades a modelos

        Args:
            entidades: Lista de entidades de dominio

        Returns:
            Lista de modelos Django (sin guardar)
        """
        return [
            CentroCostoMapper.entidad_a_modelo(e)
            for e in entidades
        ]

    @staticmethod
    def entidad_con_distribucion_a_dict(
        entidad: CentroCostoConDistribucion
    ) -> dict:
        """
        Convierte una entidad con distribución a diccionario

        Útil para serializar respuestas API.

        Args:
            entidad: Entidad CentroCostoConDistribucion

        Returns:
            Diccionario con los datos planificados
        """
        from decimal import Decimal

        return {
            'centro': {
                'id': entidad.centro.id,
                'codigo': entidad.centro.codigo,
                'nombre': entidad.centro.nombre,
                'tipo_entidad': entidad.centro.tipo_entidad,
                'activo': entidad.centro.activo,
                'descripcion': entidad.centro.descripcion,
                'orden': entidad.centro.orden,
            },
            'porcentaje': m2(entidad.porcentaje) if entidad.porcentaje else 0.0,
            'monto_asignado': m2(entidad.monto_asignado) if entidad.monto_asignado else 0.0,
            'tiene_distribucion': entidad.tiene_distribucion,
        }

    @staticmethod
    def dict_a_entidad_base(datos: dict) -> CentroCostoEntity:
        """
        Crea una entidad base desde un diccionario

        Útil para crear entidades desde datos de formularios o API.

        Args:
            datos: Diccionario con datos de centro de costos

        Returns:
            Entidad de dominio CentroCostoEntity
        """
        return CentroCostoEntity(
            id=datos.get('id'),
            codigo=datos.get('codigo'),
            nombre=datos.get('nombre'),
            tipo_entidad=datos.get('tipo_entidad'),
            descripcion=datos.get('descripcion'),
            orden=datos.get('orden', 0),
            activo=datos.get('activo', True),
        )

    @staticmethod
    def lista_a_dict(lista: ListaCentrosCostos) -> dict:
        """
        Convierte una ListaCentrosCostos a diccionario para respuesta API

        Args:
            lista: ListaCentrosCostos

        Returns:
            Diccionario con la información de la lista
        """
        return {
            'tipo_entidad': lista.tipo_entidad,
            'total': len(lista.centros),
            'activos': len(lista.activos),
            'servicios_publicos': len(lista.servicios_publicos),
            'centros': [
                {
                    'id': c.id,
                    'codigo': c.codigo,
                    'nombre': c.nombre,
                    'tipo_entidad': c.tipo_entidad,
                    'activo': c.activo,
                    'descripcion': c.descripcion,
                    'orden': c.orden,
                    'requiere_distribucion': c.requiere_distribucion,
                    'es_servicio_publico': c.es_servicio_publico,
                    'es_autonomo': c.es_autonomo,
                    'grupo': c.grupo,
                }
                for c in lista.centros
            ]
        }
