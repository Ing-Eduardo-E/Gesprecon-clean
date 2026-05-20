from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('contabilidad', '0016_add_liquidacion_prestaciones_to_comprobante_egreso'),
        ('nomina', '0054_add_reajuste_prestaciones'),
    ]

    operations = [
        migrations.AddField(
            model_name='simulacionretroactivo',
            name='ce_retroactivo',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='simulaciones_retroactivo',
                to='contabilidad.comprobanteegresonomina',
            ),
        ),
    ]
