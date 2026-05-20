# Back-fill: asignar legacy_responsable_documento a registros ya migrados por 0007.
#
# La migración 0007 creó ResponsableSistema desde ResponsableDocumento pero antes
# de que existiera el campo `legacy_responsable_documento`. Esta migración
# reconstruye la asociación 1:1 mediante matching por (empresa, persona, tipo,
# orden_visualizacion). Idempotente: solo asigna a los que aún no tienen ancla.
#
# Ver ANALISIS_RESPONSABLES_SISTEMA.md (v2) §7.5 — Etapa E2.
from django.db import migrations


# Mismo TIPO_MAP que en 0007 / sync_responsables.py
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


def forwards(apps, schema_editor):
    Old = apps.get_model('presupuestal', 'ResponsableDocumento')
    Sis = apps.get_model('configuracion', 'ResponsableSistema')

    for r in Old.objects.all().iterator(chunk_size=200):
        nuevo_tipo = TIPO_MAP.get(r.tipo_responsable or 'OTRO', 'OTRO')
        # Buscar Sis sin ancla, mismo empresa+persona+tipo
        candidatos = Sis.objects.filter(
            legacy_responsable_documento__isnull=True,
            empresa_id=r.empresa_id,
            tipo_responsable=nuevo_tipo,
            beneficiario_id=r.beneficiario_id,
            nombre_manual=(r.nombre_manual or ''),
            orden_visualizacion=(r.orden_visualizacion or 0),
        )
        # Si hay una y solo una, asociarla (criterio conservador para evitar
        # asociaciones erróneas en presencia de duplicados).
        match = candidatos.first()
        if match and candidatos.count() == 1:
            match.legacy_responsable_documento_id = r.pk
            match.save(update_fields=['legacy_responsable_documento'])


def reverse(apps, schema_editor):
    Sis = apps.get_model('configuracion', 'ResponsableSistema')
    Sis.objects.filter(legacy_responsable_documento__isnull=False).update(
        legacy_responsable_documento=None,
    )


class Migration(migrations.Migration):

    dependencies = [
        ('configuracion', '0008_add_legacy_responsable_documento'),
        ('presupuestal', '0048_extend_responsable_documento_all_modules'),
    ]

    operations = [
        migrations.RunPython(forwards, reverse, atomic=True),
    ]
