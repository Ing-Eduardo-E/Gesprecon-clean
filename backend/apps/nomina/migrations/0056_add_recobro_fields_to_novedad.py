"""
Migración: agrega campos de recobro EPS/ARL al modelo Novedad.

Las novedades por incapacidad o licencia de maternidad/paternidad
generan un derecho de recobro: la empresa anticipa el salario completo
y luego recupera ese valor de la EPS o la ARL.
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0055_add_ce_retroactivo_to_simulacion'),
    ]

    operations = [
        migrations.AddField(
            model_name='novedad',
            name='genera_recobro',
            field=models.BooleanField(
                default=False,
                help_text='Indica si esta novedad genera recobro a EPS o ARL',
            ),
        ),
        migrations.AddField(
            model_name='novedad',
            name='tipo_entidad_recobro',
            field=models.CharField(
                blank=True,
                choices=[('eps', 'EPS (Salud)'), ('arl', 'ARL (Riesgos Laborales)')],
                help_text='Entidad a la que se le cobra: EPS o ARL',
                max_length=5,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name='novedad',
            name='valor_recobro_esperado',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text='Valor esperado a recuperar de la EPS/ARL',
                max_digits=15,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name='novedad',
            name='recobro_cobrado',
            field=models.BooleanField(
                default=False,
                help_text='True cuando se ha recibido el reembolso de la EPS/ARL',
            ),
        ),
    ]
