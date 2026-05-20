"""
Modelo Django: HistoricoDistribucionModel

Modelo para almacenar snapshots de distribuciones al realizar copias
entre vigencias fiscales.
"""
from django.db import models
from apps.comun.utils.money import m2
import json

from apps.comun.models import Empresa
from apps.comun.models import VigenciaFiscal


class HistoricoDistribucionModel(models.Model):
    """
    Modelo para Histórico de Distribuciones

    Almacena snapshots de distribuciones para permitir auditoría y
    rastreo de cambios entre vigencias fiscales.

    Se crea un registro cada vez que se copia una distribución
    de una vigencia a otra.
    """

    # Relación con empresa
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='historico_distribuciones',
        verbose_name='Empresa',
        help_text='Empresa propietaria de esta distribución'
    )

    # Vigencias involucradas en la copia
    vigencia_origen = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.PROTECT,
        related_name='historico_distribuciones_origen',
        verbose_name='Vigencia Origen',
        help_text='Vigencia desde la cual se copió la distribución'
    )

    vigencia_destino = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.PROTECT,
        related_name='historico_distribuciones_destino',
        verbose_name='Vigencia Destino',
        help_text='Vigencia a la cual se copió la distribución'
    )

    # Snapshot completo de la distribución en formato JSON
    distribucion_snapshot = models.JSONField(
        verbose_name='Snapshot de Distribución',
        help_text='Estructura JSON completa de la distribución copiada'
    )

    # Información adicional
    motivo = models.TextField(
        blank=True,
        null=True,
        verbose_name='Motivo',
        help_text='Motivo por el cual se realizó la copia'
    )

    # Auditoría
    usuario = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name='Usuario',
        help_text='Usuario que realizó la copia'
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación',
        db_index=True
    )

    class Meta:
        verbose_name = 'Histórico de Distribución'
        verbose_name_plural = 'Históricos de Distribuciones'
        db_table = 'historico_distribuciones_centros'
        ordering = ['-fecha_creacion']
        indexes = [
            models.Index(
                fields=['empresa', 'vigencia_destino'],
                name='idx_hist_empresa_vigencia_dest'
            ),
            models.Index(
                fields=['empresa', 'vigencia_origen'],
                name='idx_hist_empresa_vigencia_orig'
            ),
            models.Index(
                fields=['fecha_creacion'],
                name='idx_hist_fecha_creacion'
            ),
        ]

    def __str__(self):
        return (
            f"{self.empresa.nombre} | "
            f"V{self.vigencia_origen.anio} -> V{self.vigencia_destino.anio} | "
            f"{self.fecha_creacion.strftime('%Y-%m-%d %H:%M')}"
        )

    @property
    def numero_registros(self) -> int:
        """Retorna el número de registros en el snapshot"""
        return len(self.distribucion_snapshot or [])

    @property
    def suma_porcentajes(self) -> float:
        """Retorna la suma de porcentajes en el snapshot"""
        if not self.distribucion_snapshot:
            return 0.0
        return sum(item.get('porcentaje', 0) for item in self.distribucion_snapshot)

    @classmethod
    def crear_desde_distribucion(
        cls,
        empresa: Empresa,
        vigencia_origen: VigenciaFiscal,
        vigencia_destino: VigenciaFiscal,
        distribuciones,
        usuario: str = None,
        motivo: str = None
    ):
        """
        Crea un registro histórico desde una distribución activa

        Args:
            empresa: Instancia de Empresa
            vigencia_origen: Instancia de VigenciaFiscal origen
            vigencia_destino: Instancia de VigenciaFiscal destino
            distribuciones: QuerySet o lista de DistribucionCentroCostosModel
            usuario: Usuario que realizó la acción
            motivo: Motivo de la copia

        Returns:
            HistoricoDistribucionModel: Registro creado
        """
        # Construir el snapshot
        snapshot = []
        for dist in distribuciones:
            snapshot.append({
                'centro_costo_id': dist.centro_costo.id,
                'centro_costo_codigo': dist.centro_costo.codigo,
                'centro_costo_nombre': dist.centro_costo.nombre,
                'porcentaje': m2(dist.porcentaje),
                'activo': dist.activo
            })

        return cls.objects.create(
            empresa=empresa,
            vigencia_origen=vigencia_origen,
            vigencia_destino=vigencia_destino,
            distribucion_snapshot=snapshot,
            usuario=usuario,
            motivo=motivo
        )

    @classmethod
    def obtener_por_empresa_vigencia_destino(
        cls,
        empresa_id: int,
        vigencia_destino_id: int
    ):
        """
        Obtiene registros históricos por empresa y vigencia destino

        Args:
            empresa_id: ID de la empresa
            vigencia_destino_id: ID de la vigencia destino

        Returns:
            QuerySet de HistoricoDistribucionModel
        """
        return cls.objects.filter(
            empresa_id=empresa_id,
            vigencia_destino_id=vigencia_destino_id
        ).select_related('vigencia_origen').order_by('-fecha_creacion')

    def aplicar_snapshot_a_nueva_vigencia(self, nuevas_vigencias: dict):
        """
        Método auxiliar para aplicar este snapshot a distribuciones

        NOTA: Este método no crea registros directamente, solo retorna
        la estructura de datos necesaria para que el servicio correspondiente
        cree las distribuciones.

        Args:
            nuevas_vigencias: Dict con mapeo de vigencias

        Returns:
            list: Lista de diccionarios con los datos para crear distribuciones
        """
        resultado = []
        for item in self.distribucion_snapshot:
            resultado.append({
                'centro_costo_id': item['centro_costo_id'],
                'porcentaje': item['porcentaje'],
                'activo': item['activo']
            })
        return resultado
