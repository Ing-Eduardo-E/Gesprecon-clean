"""
Sincronización de doble escritura — Etapa E2.

Cuando se crea/actualiza/elimina un ResponsableDocumento (modelo viejo en
presupuestal), este módulo refleja el cambio en ResponsableSistema (modelo
nuevo en configuracion). Las lecturas siguen yendo del modelo viejo hasta E3.

Idempotente: se puede ejecutar muchas veces sin generar duplicados, gracias
al campo `legacy_responsable_documento` (OneToOne) que ancla la correspondencia.

Ver ANALISIS_RESPONSABLES_SISTEMA.md (v2) §7.5.
"""
from __future__ import annotations

import logging

from django.conf import settings
from django.db import transaction

logger = logging.getLogger(__name__)


# Mapeos — duplicados intencionalmente desde la migración 0007 para que
# este módulo sea autocontenido (las migraciones no pueden importar de aquí).
TIPO_MAP = {
    'ORDENADOR':          'ORDENADOR_GASTO',
    'CONTADOR':           'CONTADOR',
    'TESORERO':           'TESORERO',
    'JEFE_PRESUPUESTO':   'JEFE_PRESUPUESTO',
    'REVISOR_FISCAL':     'REVISOR_FISCAL',
    'SECRETARIO_GENERAL': 'SECRETARIO_GENERAL',
    'SUPERVISOR':         'SUPERVISOR_CONTRATOS',
    'JEFE_NOMINA':        'JEFE_NOMINA',
    'GERENTE':            'REPRESENTANTE_LEGAL',
    'OTRO':               'OTRO',
}

ROL_FIELDS_MAP = {
    'rol_en_cdp':                       'CDP',
    'rol_en_rp':                        'RP',
    'rol_en_obligacion':                'OP',
    'rol_en_pago':                      'PP',
    'rol_en_comprobante_egreso':        'COMPROBANTE_EGRESO',
    'rol_en_comprobante_pila':          'COMPROBANTE_PILA',
    'rol_en_nomina':                    'COLILLA_NOMINA',
    'rol_en_liquidacion_laboral':       'LIQUIDACION_LABORAL',
    'rol_en_prima_cesantias':           'PRIMA_CESANTIAS',
    'rol_en_estudio_previo':            'ESTUDIO_PREVIO',
    'rol_en_contrato':                  'CONTRATO',
    'rol_en_acta_inicio':               'ACTA_INICIO',
    'rol_en_informe_supervision':       'INFORME_SUPERVISION',
    'rol_en_acta_liquidacion_contrato': 'ACTA_LIQUIDACION_CTO',
    'rol_en_factura_comercial':         'FACTURA_COMERCIAL',
    'rol_en_acuerdo_pago':              'ACUERDO_PAGO',
}


def _dual_write_habilitado() -> bool:
    """Feature flag — permite desactivar sin redeploy."""
    return getattr(settings, 'DUAL_WRITE_RESPONSABLES', True)


@transaction.atomic
def sync_from_responsable_documento(old_instance) -> object | None:
    """
    Crea o actualiza el ResponsableSistema correspondiente al instance viejo.

    Args:
        old_instance: instancia de presupuestal.ResponsableDocumento

    Returns:
        ResponsableSistema actualizado, o None si dual write está desactivado.
    """
    if not _dual_write_habilitado():
        return None

    # Import diferido para evitar circular en arranque.
    from apps.configuracion.models import (
        ResponsableRolDocumento,
        ResponsableSistema,
    )

    tipo_original = old_instance.tipo_responsable or 'OTRO'
    nuevo_tipo = TIPO_MAP.get(tipo_original, 'OTRO')

    obs = (old_instance.observaciones or '').strip()
    if tipo_original not in TIPO_MAP:
        marker = f'[migrado: tipo original "{tipo_original}" sin mapping]'
        if marker not in obs:
            obs = f'{marker} {obs}'.strip()
    elif TIPO_MAP[tipo_original] != tipo_original:
        marker = f'[migrado: tipo original "{tipo_original}" -> "{nuevo_tipo}"]'
        if marker not in obs:
            obs = f'{marker} {obs}'.strip()

    defaults = {
        'empresa_id':           old_instance.empresa_id,
        'tipo_responsable':     nuevo_tipo,
        'tipo_vinculo':         'PLANTA',
        'beneficiario_id':      old_instance.beneficiario_id,
        'nombre_manual':        old_instance.nombre_manual or '',
        'cargo_manual':         old_instance.cargo_manual or '',
        'es_activo':            bool(old_instance.es_activo),
        'orden_visualizacion':  old_instance.orden_visualizacion or 0,
        'observaciones':        obs,
    }

    sis, _created = ResponsableSistema.objects.update_or_create(
        legacy_responsable_documento_id=old_instance.pk,
        defaults=defaults,
    )

    # Sincronizar roles documento×rol
    # Estrategia: borrar y recrear (simple, correcto, evita drift).
    # Volumen esperado: <20 roles por responsable, no es problema.
    sis.roles_documento.all().delete()
    nuevos = []
    for campo_old, tipo_doc in ROL_FIELDS_MAP.items():
        rol_valor = getattr(old_instance, campo_old, None)
        if rol_valor:
            nuevos.append(ResponsableRolDocumento(
                responsable=sis,
                tipo_documento=tipo_doc,
                rol=rol_valor,
            ))
    if nuevos:
        ResponsableRolDocumento.objects.bulk_create(nuevos)

    logger.debug(
        'Dual-write sync: ResponsableDocumento#%s -> ResponsableSistema#%s (%s)',
        old_instance.pk, sis.pk, 'created' if _created else 'updated',
    )
    return sis


def sync_delete_responsable_documento(old_instance) -> None:
    """
    Cuando se borra un ResponsableDocumento, desactivamos el ResponsableSistema
    correspondiente (no lo borramos para preservar la cadena de auditoría con
    AsignacionResponsableDocumento).
    """
    if not _dual_write_habilitado():
        return

    from apps.configuracion.models import ResponsableSistema

    ResponsableSistema.objects.filter(
        legacy_responsable_documento_id=old_instance.pk,
    ).update(es_activo=False, legacy_responsable_documento=None)

    logger.debug(
        'Dual-write sync: ResponsableDocumento#%s borrado -> ResponsableSistema desactivado',
        old_instance.pk,
    )
