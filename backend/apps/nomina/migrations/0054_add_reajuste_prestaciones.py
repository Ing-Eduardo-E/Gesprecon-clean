from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('comun', '0001_initial'),
        ('nomina', '0053_add_desglose_calculo_liquidacion'),
    ]

    operations = [
        migrations.CreateModel(
            name='ReajustePrestaciones',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('estado', models.CharField(
                    choices=[
                        ('calculado', 'Calculado (pendiente liquidar)'),
                        ('liquidado', 'Liquidado (liquidaciones generadas)'),
                        ('cancelado', 'Cancelado'),
                    ],
                    default='calculado',
                    max_length=15,
                )),
                ('total_reajuste', models.DecimalField(decimal_places=2, default=0, max_digits=15)),
                ('total_empleados', models.IntegerField(default=0)),
                ('detalle_empleados', models.JSONField(default=list)),
                ('liquidaciones_generadas_ids', models.JSONField(
                    default=list,
                    help_text='IDs de LiquidacionPrestaciones creadas como reajuste',
                )),
                ('fecha_calculo', models.DateTimeField(auto_now_add=True)),
                ('fecha_liquidacion', models.DateField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='reajustes_prestaciones',
                    to='comun.empresa',
                )),
                ('simulacion', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='reajuste_prestaciones',
                    to='nomina.simulacionretroactivo',
                )),
            ],
            options={
                'verbose_name': 'Reajuste de Prestaciones Sociales',
                'verbose_name_plural': 'Reajustes de Prestaciones Sociales',
                'db_table': 'nomina_reajuste_prestaciones',
            },
        ),
    ]
