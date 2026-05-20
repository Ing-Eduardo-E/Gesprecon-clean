# Data migration: ResponsableDocumento (presupuestal) -> ResponsableSistema (configuracion)
# Idempotente, transaccional, con reverse_code.
# Ver ANALISIS_RESPONSABLES_SISTEMA.md (v2) §7.
from django.db import migrations, transaction


# §7.1 — Mapping de tipos del modelo viejo al nuevo
TIPO_MAP = {
    'ORDENADOR':         'ORDENADOR_GASTO',
    'CONTADOR':          'CONTADOR',
    'TESORERO':          'TESORERO',
    'JEFE_PRESUPUESTO':  'JEFE_PRESUPUESTO',
    'REVISOR_FISCAL':    'REVISOR_FISCAL',
    'SECRETARIO_GENERAL': 'SECRETARIO_GENERAL',
    'SUPERVISOR':        'SUPERVISOR_CONTRATOS',
    'JEFE_NOMINA':       'JEFE_NOMINA',
    'GERENTE':           'REPRESENTANTE_LEGAL',
    'OTRO':              'OTRO',
}

# §7.2 — Mapping de campos rol_en_X -> filas de ResponsableRolDocumento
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


def forwards(apps, schema_editor):
    Old = apps.get_model('presupuestal', 'ResponsableDocumento')
    Sis = apps.get_model('configuracion', 'ResponsableSistema')
    Rol = apps.get_model('configuracion', 'ResponsableRolDocumento')

    # Idempotencia: si ya hay datos migrados, no hacer nada.
    if Sis.objects.exists():
        return

    with transaction.atomic():
        for r in Old.objects.all().iterator(chunk_size=200):
            tipo_original = r.tipo_responsable or 'OTRO'
            nuevo_tipo = TIPO_MAP.get(tipo_original, 'OTRO')

            obs = (r.observaciones or '').strip()
            if tipo_original not in TIPO_MAP:
                obs = (f'[migrado: tipo original "{tipo_original}" sin mapping] '
                       + obs).strip()
            elif TIPO_MAP[tipo_original] != tipo_original:
                obs = (f'[migrado: tipo original "{tipo_original}" -> "{nuevo_tipo}"] '
                       + obs).strip()

            sis = Sis.objects.create(
                empresa_id=r.empresa_id,
                tipo_responsable=nuevo_tipo,
                tipo_vinculo='PLANTA',
                beneficiario_id=r.beneficiario_id,
                nombre_manual=r.nombre_manual or '',
                cargo_manual=r.cargo_manual or '',
                es_activo=bool(r.es_activo),
                orden_visualizacion=r.orden_visualizacion or 0,
                observaciones=obs,
            )

            # Migrar cada rol_en_X presente
            for campo_old, tipo_doc in ROL_FIELDS_MAP.items():
                rol_valor = getattr(r, campo_old, None)
                if rol_valor:
                    Rol.objects.create(
                        responsable=sis,
                        tipo_documento=tipo_doc,
                        rol=rol_valor,
                    )


def reverse(apps, schema_editor):
    """Permite revertir la data migration sin borrar los datos del modelo viejo."""
    Sis = apps.get_model('configuracion', 'ResponsableSistema')
    Rol = apps.get_model('configuracion', 'ResponsableRolDocumento')
    with transaction.atomic():
        Rol.objects.all().delete()
        Sis.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('configuracion', '0006_responsables_sistema'),
        ('presupuestal', '0048_extend_responsable_documento_all_modules'),
    ]

    operations = [
        migrations.RunPython(forwards, reverse, atomic=False),
    ]
