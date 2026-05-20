"""
Mapper: DistribucionMapper

Convierte entre entidades de dominio y modelos Django.
"""
from typing import List, Optional

from decimal import Decimal
from apps.comun.utils.money import m2

from ...domain.entities.distribucion_entity import (
    DistribucionEntity,
    DistribucionPorVigencia,
    DistribucionCompleta
)
from ..models.distribucion_centro_costos_model import DistribucionCentroCostosModel
from ..models.historico_distribucion import HistoricoDistribucionModel


class DistribucionMapper:
    """
    Mapper para conversión entre entidad y modelo de Distribucion
    """

    @staticmethod
    def entidad_a_modelo(entidad: DistribucionEntity) -> DistribucionCentroCostosModel:
        """
        Convierte una entidad de dominio a modelo Django

        Args:
            entidad: Entidad de dominio DistribucionEntity

        Returns:
            Instancia de DistribucionCentroCostosModel (sin guardar)
        """
        modelo = DistribucionCentroCostosModel(
            empresa_id=entidad.empresa_id,
            vigencia_id=entidad.vigencia_id,
            centro_costo_id=entidad.centro_costo_id,
            porcentaje=entidad.porcentaje,
            activo=entidad.activo,
        )

        if entidad.id:
            modelo.id = entidad.id

        return modelo

    @staticmethod
    def modelo_a_entidad(modelo: DistribucionCentroCostosModel) -> DistribucionEntity:
        """
        Convierte un modelo Django a entidad de dominio

        Args:
            modelo: Modelo Django DistribucionCentroCostosModel

        Returns:
            Entidad de dominio DistribucionEntity
        """
        entidad = DistribucionEntity(
            id=modelo.id,
            empresa_id=modelo.empresa_id,
            vigencia_id=modelo.vigencia_id,
            centro_costo_id=modelo.centro_costo_id,
            porcentaje=modelo.porcentaje,
            activo=modelo.activo,
            created_at=modelo.created_at,
            updated_at=modelo.updated_at,
        )

        # Agregar información relacionada si está cargada
        if hasattr(modelo, 'centro_costo') and modelo.centro_costo:
            entidad.set_centro_info(
                modelo.centro_costo.codigo,
                modelo.centro_costo.nombre
            )

        if hasattr(modelo, 'vigencia') and modelo.vigencia:
            entidad.set_vigencia_info(modelo.vigencia.anio)

        return entidad

    @staticmethod
    def lista_modelos_a_entidades(
        modelos: List[DistribucionCentroCostosModel]
    ) -> List[DistribucionEntity]:
        """
        Convierte una lista de modelos a entidades

        Args:
            modelos: Lista de modelos Django

        Returns:
            Lista de entidades de dominio
        """
        return [
            DistribucionMapper.modelo_a_entidad(m)
            for m in modelos
        ]

    @staticmethod
    def lista_entidades_a_modelos(
        entidades: List[DistribucionEntity]
    ) -> List[DistribucionCentroCostosModel]:
        """
        Convierte una lista de entidades a modelos

        Args:
            entidades: Lista de entidades de dominio

        Returns:
            Lista de modelos Django (sin guardar)
        """
        return [
            DistribucionMapper.entidad_a_modelo(e)
            for e in entidades
        ]

    @staticmethod
    def distribucion_por_vigencia_a_dict(
        distribucion: DistribucionPorVigencia
    ) -> dict:
        """
        Convierte una distribución por vigencia a diccionario

        Args:
            distribucion: Entidad DistribucionPorVigencia

        Returns:
            Diccionario con los datos planificados
        """
        return {
            'empresa_id': distribucion.empresa_id,
            'vigencia_id': distribucion.vigencia_id,
            'vigencia_anio': distribucion.vigencia_anio,
            'total_porcentaje': m2(distribucion.total_porcentaje),
            'total_centros': distribucion.total_centros,
            'centros_activos': distribucion.centros_activos,
            'es_completa': distribucion.es_completa,
            'porcentaje_faltante': m2(distribucion.porcentaje_faltante),
            'porcentaje_excedente': m2(distribucion.porcentaje_excedente),
            'es_valida': distribucion.es_valida,
            'distribuciones': [
                {
                    'id': d.id,
                    'centro_costo_id': d.centro_costo_id,
                    'centro_codigo': d.centro_codigo,
                    'centro_nombre': d.centro_nombre,
                    'porcentaje': m2(d.porcentaje),
                    'activo': d.activo,
                }
                for d in distribucion.distribuciones
            ],
        }

    @staticmethod
    def dict_a_entidad(datos: dict) -> DistribucionEntity:
        """
        Crea una entidad desde un diccionario

        Args:
            datos: Diccionario con datos de distribución

        Returns:
            Entidad de dominio DistribucionEntity
        """
        entidad = DistribucionEntity(
            id=datos.get('id'),
            empresa_id=datos.get('empresa_id'),
            vigencia_id=datos.get('vigencia_id'),
            centro_costo_id=datos.get('centro_costo_id'),
            porcentaje=Decimal(str(datos.get('porcentaje', 0))),
            activo=datos.get('activo', True),
        )

        # Agregar información opcional si está presente
        if 'centro_codigo' in datos:
            entidad.set_centro_info(
                datos['centro_codigo'],
                datos.get('centro_nombre')
            )

        if 'vigencia_anio' in datos:
            entidad.set_vigencia_info(datos['vigencia_anio'])

        return entidad

    @staticmethod
    def historico_a_dict(historico: HistoricoDistribucionModel) -> dict:
        """
        Convierte un registro histórico a diccionario

        Args:
            historico: Modelo HistoricoDistribucionModel

        Returns:
            Diccionario con los datos del histórico
        """
        return {
            'id': historico.id,
            'empresa_id': historico.empresa_id,
            'vigencia_origen_id': historico.vigencia_origen_id,
            'vigencia_destino_id': historico.vigencia_destino_id,
            'vigencia_origen_anio': historico.vigencia_origen.anio if historico.vigencia_origen else None,
            'vigencia_destino_anio': historico.vigencia_destino.anio if historico.vigencia_destino else None,
            'numero_registros': historico.numero_registros,
            'suma_porcentajes': m2(historico.suma_porcentajes) if historico.suma_porcentajes else 0.0,
            'motivo': historico.motivo,
            'usuario': historico.usuario,
            'fecha_creacion': historico.fecha_creacion.isoformat() if historico.fecha_creacion else None,
        }

    @staticmethod
    def distribucion_completa_a_dict(distribucion: DistribucionCompleta) -> dict:
        """
        Convierte una distribución completa a diccionario

        Args:
            distribucion: DistribucionCompleta

        Returns:
            Diccionario con todos los datos
        """
        return distribucion.a_dict()
