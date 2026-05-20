from django.db import migrations


def mover_bpin_a_rubros(apps, schema_editor):
    CDP = apps.get_model('presupuestal', 'CertificadoDisponibilidadPresupuestal')
    for cdp in CDP.objects.exclude(codigo_bpin='').exclude(codigo_bpin__isnull=True):
        detalle = cdp.detalles.first()
        if detalle and detalle.rubro_presupuestal and not detalle.rubro_presupuestal.codigo_bpin:
            rubro = detalle.rubro_presupuestal
            rubro.codigo_bpin = cdp.codigo_bpin
            rubro.save(update_fields=['codigo_bpin'])


def revertir_bpin(apps, schema_editor):
    pass  # No reversible sin pérdida


class Migration(migrations.Migration):
    dependencies = [
        ('presupuestal', '0043_rubro_bpin_fields'),
    ]
    operations = [
        migrations.RunPython(mover_bpin_a_rubros, revertir_bpin),
    ]
