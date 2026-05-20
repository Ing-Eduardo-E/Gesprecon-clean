from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0052_add_estado_en_pago_liquidacion_prestaciones'),
    ]

    operations = [
        migrations.AddField(
            model_name='liquidacionprestaciones',
            name='desglose_calculo',
            field=models.JSONField(
                blank=True,
                null=True,
                help_text='Desglose detallado del cálculo por prestación (snapshot inmutable)',
            ),
        ),
    ]
