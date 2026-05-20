"""
Migración: Enriquecer ParametroNomina con campos completos de parámetros legales.

Agrega todos los campos que antes existían solo en ParametrosAnuales (global)
para que ParametroNomina (por empresa+vigencia) sea la fuente única de verdad.

Los nuevos campos tienen defaults legales colombianos para no romper registros
existentes, pero NUEVOS registros deben ser creados explícitamente por el
Administrador General de cada empresa.
"""
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0046_add_observaciones_aprobacion_retroactivo'),
    ]

    operations = [
        # UVT y Umbral
        migrations.AddField(
            model_name='parametronomina',
            name='uvt',
            field=models.DecimalField(
                max_digits=15,
                decimal_places=2,
                default=Decimal('0'),
                verbose_name='UVT (Unidad de Valor Tributario)',
                help_text='Unidad de Valor Tributario según Resolución DIAN del año.',
            ),
        ),
        migrations.AddField(
            model_name='parametronomina',
            name='umbral_bonificacion_servicios',
            field=models.DecimalField(
                max_digits=15,
                decimal_places=2,
                default=Decimal('0'),
                verbose_name='Umbral Bonificación por Servicios',
                help_text=(
                    'Umbral para bonificación por servicios prestados (Decreto 473/2022). '
                    'Actualizar con el decreto territorial anual.'
                ),
            ),
        ),
        # Tasas seguridad social — empleado
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_salud_empleado',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.04000'),
                verbose_name='Tasa Salud Empleado',
                help_text='Aporte de salud del empleado. Legal: 4%.',
            ),
        ),
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_pension_empleado',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.04000'),
                verbose_name='Tasa Pensión Empleado',
                help_text='Aporte de pensión del empleado. Legal: 4%.',
            ),
        ),
        # Tasas seguridad social — empleador
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_salud_empleador',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.08500'),
                verbose_name='Tasa Salud Empleador',
                help_text='Aporte patronal de salud. Legal: 8.5%.',
            ),
        ),
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_pension_empleador',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.12000'),
                verbose_name='Tasa Pensión Empleador',
                help_text='Aporte patronal de pensión. Legal: 12%.',
            ),
        ),
        # Parafiscales
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_caja_compensacion',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.04000'),
                verbose_name='Tasa Caja de Compensación',
                help_text='Aporte a Caja de Compensación. Legal: 4%.',
            ),
        ),
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_icbf',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.03000'),
                verbose_name='Tasa ICBF',
                help_text='Aporte al ICBF. Legal: 3%. Sector público no exonerado.',
            ),
        ),
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_sena',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.00500'),
                verbose_name='Tasa SENA',
                help_text='Aporte al SENA. Sector público: 0.5%.',
            ),
        ),
        # Aportes especiales sector público
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_esap',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.00500'),
                verbose_name='Tasa ESAP',
                help_text='Aporte a la ESAP. Legal: 0.5%. Solo sector público.',
            ),
        ),
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_ministerio_educacion',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.01000'),
                verbose_name='Tasa Ministerio de Educación',
                help_text='Aporte al MEN para educación superior. Legal: 1%. Solo sector público.',
            ),
        ),
        # Prestaciones
        migrations.AddField(
            model_name='parametronomina',
            name='tasa_intereses_cesantias',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.12000'),
                verbose_name='Tasa Intereses Cesantías',
                help_text='Intereses sobre cesantías. Legal: 12% anual (Art. 99 Ley 50/1990).',
            ),
        ),
        migrations.AddField(
            model_name='parametronomina',
            name='porcentaje_bonificacion_bajo',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.50000'),
                verbose_name='% Bonificación Servicios (salario ≤ umbral)',
                help_text='Legal: 50% cuando (asig. básica + gastos rep.) ≤ umbral.',
            ),
        ),
        migrations.AddField(
            model_name='parametronomina',
            name='porcentaje_bonificacion_alto',
            field=models.DecimalField(
                max_digits=8,
                decimal_places=5,
                default=Decimal('0.35000'),
                verbose_name='% Bonificación Servicios (salario > umbral)',
                help_text='Legal: 35% cuando (asig. básica + gastos rep.) > umbral.',
            ),
        ),
    ]
