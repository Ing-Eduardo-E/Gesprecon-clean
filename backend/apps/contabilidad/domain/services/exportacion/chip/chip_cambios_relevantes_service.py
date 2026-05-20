"""
Servicio: CHIP CGN2025_005 — Cambios Relevantes de Estadísticas GFP

Formulario obligatorio en CHIP para empresas bajo Res. 414 CGN.
Explica variaciones significativas entre vigencias.

Mapeo de columnas:
  CODIGO_CUENTA        ← CatalogoContable.codigo
  DESCRIPCION_CUENTA   ← CatalogoContable.denominacion
  SALDO_ANTERIOR       ← LibroMayor.saldo_final (vigencia-1)
  SALDO_ACTUAL         ← LibroMayor.saldo_final (vigencia)
  VARIACION_ABSOLUTA   ← calculado
  VARIACION_PORCENTUAL ← calculado
  TIPO_CAMBIO          ← 'SIGNIFICATIVO' si |var| > 20% Y > 10 SMMLV
  EXPLICACION          ← desde CambioRelevanteCGN.explicacion
  IMPACTO              ← POSITIVO | NEGATIVO | NEUTRO

Umbral significativo: variación > 20% Y valor absoluto > 10 SMMLV
SMMLV 2024: $1,300,000 → 10 SMMLV = $13,000,000
SMMLV 2025: $1,423,500 → 10 SMMLV = $14,235,000
"""
from decimal import Decimal
from typing import Dict, List

from apps.contabilidad.domain.services.exportacion.utils.formato_plano import FormatoPlanoTXT
from apps.contabilidad.domain.services.xbrl.puc_utils import obtener_saldos_puc
from apps.contabilidad.infrastructure.models.reportes.cambios_relevantes_model import (
    CambioRelevanteCGN,
    TipoCambio,
    ImpactoCambio,
)

FMT = FormatoPlanoTXT

# SMMLV por vigencia — actualizar cada año
SMMLV_POR_VIGENCIA = {
    2023: Decimal('1160000'),
    2024: Decimal('1300000'),
    2025: Decimal('1423500'),
    2026: Decimal('1500000'),  # estimado
}

UMBRAL_VARIACION_PCT = Decimal('20.0')   # 20%
UMBRAL_SMMLV = 10                        # 10 SMMLV


class ChipCambiosRelevantesService:
    """
    Genera CGN2025_005_CAMBIOS_RELEVANTES_ESTADISTICAS_GFP.

    Métodos:
        detectar_cambios_significativos()  → lista candidatos para revisión
        sincronizar_cambios()               → actualiza CambioRelevanteCGN
        generar_cgn2025_005()               → archivo .txt para CHIP
    """

    @staticmethod
    def _umbral_smmlv(vigencia: int) -> Decimal:
        """Valor absoluto mínimo = 10 SMMLV de la vigencia."""
        smmlv = SMMLV_POR_VIGENCIA.get(vigencia, Decimal('1300000'))
        return smmlv * UMBRAL_SMMLV

    @staticmethod
    def _obtener_saldos_anuales(empresa, vigencia: int) -> Dict[str, Decimal]:
        """Saldo final del último período de la vigencia, por código PUC.

        Delega en puc_utils.obtener_saldos_puc para evitar la trampa de
        sumar saldo_final cross-period (saldo_final ya es acumulado).
        """
        return obtener_saldos_puc(empresa, vigencia)

    @classmethod
    def detectar_cambios_significativos(cls, empresa, vigencia: int) -> List[Dict]:
        """
        Compara saldos vigencia vs vigencia-1 y detecta variaciones
        que superen ambos umbrales (>20% Y >10 SMMLV).

        Returns: lista de dicts con datos de cada cambio detectado
        """
        saldos_act = cls._obtener_saldos_anuales(empresa, vigencia)
        saldos_prev = cls._obtener_saldos_anuales(empresa, vigencia - 1)

        umbral_abs = cls._umbral_smmlv(vigencia)
        codigos = set(saldos_act.keys()) | set(saldos_prev.keys())

        cambios = []
        for codigo in codigos:
            actual = saldos_act.get(codigo, Decimal('0'))
            anterior = saldos_prev.get(codigo, Decimal('0'))
            var_abs = actual - anterior

            # Variación porcentual (maneja división por cero)
            if anterior != 0:
                var_pct = (var_abs / abs(anterior)) * Decimal('100')
            elif actual != 0:
                var_pct = Decimal('100.00')   # nuevo saldo desde cero
            else:
                continue   # ambos en cero — no relevante

            # Aplicar umbrales
            es_significativo = (
                abs(var_pct) > UMBRAL_VARIACION_PCT
                and abs(var_abs) > umbral_abs
            )

            if not es_significativo:
                continue

            # Determinar impacto
            if var_abs > 0:
                impacto = ImpactoCambio.POSITIVO
            elif var_abs < 0:
                impacto = ImpactoCambio.NEGATIVO
            else:
                impacto = ImpactoCambio.NEUTRO

            cambios.append({
                'codigo_cuenta': codigo,
                'saldo_anterior': anterior,
                'saldo_actual': actual,
                'variacion_absoluta': var_abs,
                'variacion_porcentual': var_pct.quantize(Decimal('0.01')),
                'tipo_cambio': TipoCambio.SIGNIFICATIVO,
                'impacto': impacto,
            })

        return sorted(cambios, key=lambda c: abs(c['variacion_absoluta']), reverse=True)

    @classmethod
    def sincronizar_cambios(cls, empresa, vigencia: int) -> Dict:
        """
        Detecta cambios significativos y persiste/actualiza los registros
        CambioRelevanteCGN para que el usuario pueda escribir explicaciones.

        Returns: {creados, actualizados, eliminados}
        """
        from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

        detectados = cls.detectar_cambios_significativos(empresa, vigencia)

        codigos_detectados = {c['codigo_cuenta'] for c in detectados}
        creados = 0
        actualizados = 0

        # unique_together=(codigo, tipo_entidad) en CatalogoContable. Sin filtro
        # tipo_entidad, ordering=['tipo_entidad','codigo'] hace que .first()
        # devuelva siempre la fila EICE para cualquier empresa PUBLICA.
        tipo_ent = empresa.tipo

        for c in detectados:
            cuenta = CatalogoContable.objects.filter(
                codigo=c['codigo_cuenta'],
                tipo_entidad=tipo_ent,
            ).first()
            if not cuenta:
                continue

            obj, creada = CambioRelevanteCGN.objects.update_or_create(
                empresa=empresa,
                vigencia=vigencia,
                cuenta=cuenta,
                defaults={
                    'saldo_anterior': c['saldo_anterior'],
                    'saldo_actual': c['saldo_actual'],
                    'variacion_absoluta': c['variacion_absoluta'],
                    'variacion_porcentual': c['variacion_porcentual'],
                    'tipo_cambio': c['tipo_cambio'],
                    'impacto': c['impacto'],
                }
            )
            if creada:
                creados += 1
            else:
                actualizados += 1

        # Filas que dejaron de ser significativas en esta corrida.
        # Preservar trabajo del contador: si tiene explicacion o revisado=True,
        # reclasificar como MENOR (no se exportan en CGN2025_005 pero se conservan
        # para auditoría). Solo las vacías se eliminan físicamente.
        from django.db.models import Q

        obsoletas = CambioRelevanteCGN.objects.filter(
            empresa=empresa,
            vigencia=vigencia,
        ).exclude(cuenta__codigo__in=codigos_detectados)

        reclasificadas = obsoletas.exclude(
            Q(explicacion='') & Q(revisado=False)
        ).update(tipo_cambio=TipoCambio.MENOR)

        eliminados, _ = obsoletas.filter(
            explicacion='',
            revisado=False,
        ).delete()

        return {
            'success': True,
            'creados': creados,
            'actualizados': actualizados,
            'eliminados': eliminados,
            'reclasificadas_menor': reclasificadas,
            'total_detectados': len(detectados),
        }

    @classmethod
    def generar_cgn2025_005(cls, empresa, vigencia: int) -> Dict:
        """
        Genera el archivo plano CGN2025_005.

        Sincroniza primero los cambios detectados, luego lee todos los
        CambioRelevanteCGN de la vigencia y genera el .txt delimitado.
        """
        # 1. Sincronizar cambios con LibroMayor actual
        sync_result = cls.sincronizar_cambios(empresa, vigencia)

        # 2. Leer cambios SIGNIFICATIVO (los MENOR son histórico reclasificado).
        cambios = CambioRelevanteCGN.objects.filter(
            empresa=empresa,
            vigencia=vigencia,
            tipo_cambio=TipoCambio.SIGNIFICATIVO,
        ).select_related('cuenta').order_by('cuenta__codigo')

        if not cambios.exists():
            return {
                'success': True,
                'archivo': '',
                'nombre_archivo': f'CGN2025_005_{vigencia}.txt',
                'registros_count': 0,
                'errores': [],
                'sincronizacion': sync_result,
                'message': 'Sin cambios significativos detectados.',
            }

        # 3. Armar archivo plano
        encabezados = [
            'CODIGO_CUENTA',
            'DESCRIPCION_CUENTA',
            'SALDO_ANTERIOR',
            'SALDO_ACTUAL',
            'VARIACION_ABSOLUTA',
            'VARIACION_PORCENTUAL',
            'TIPO_CAMBIO',
            'EXPLICACION',
            'IMPACTO',
        ]

        registros = []
        pendientes_explicacion = 0

        for c in cambios:
            if not c.explicacion.strip():
                pendientes_explicacion += 1

            registros.append([
                FMT.formatear_texto(c.cuenta.codigo),
                FMT.formatear_texto(c.cuenta.denominacion, max_length=200),
                FMT.formatear_decimal(c.saldo_anterior),
                FMT.formatear_decimal(c.saldo_actual),
                FMT.formatear_decimal(c.variacion_absoluta),
                FMT.formatear_decimal(c.variacion_porcentual),
                FMT.formatear_texto(c.tipo_cambio),
                FMT.formatear_texto(c.explicacion or '', max_length=500),
                FMT.formatear_texto(c.impacto),
            ])

        contenido = FMT.generar_archivo(encabezados, registros)

        errores = []
        if pendientes_explicacion > 0:
            errores.append(
                f'{pendientes_explicacion} cambios sin explicación. '
                'CHIP puede rechazar el reporte si hay explicaciones vacías en cambios significativos.'
            )

        return {
            'success': True,
            'archivo': contenido,
            'nombre_archivo': f'CGN2025_005_{vigencia}.txt',
            'registros_count': len(registros),
            'errores': errores,
            'sincronizacion': sync_result,
        }
