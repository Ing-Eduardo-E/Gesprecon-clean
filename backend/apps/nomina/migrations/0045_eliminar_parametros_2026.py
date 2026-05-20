"""
Elimina el registro ParametrosAnuales del año 2026 que fue creado
automáticamente por la migración 0016. Solo el administrador debe
crear parámetros de años futuros bajo demanda.
"""
from django.db import migrations


def eliminar_parametros_2026(apps, schema_editor):
    ParametrosAnuales = apps.get_model('nomina', 'ParametrosAnuales')
    deleted, _ = ParametrosAnuales.objects.filter(anio=2026).delete()
    if deleted:
        print(f'  Eliminado registro ParametrosAnuales anio=2026 ({deleted} fila(s))')
    else:
        print('  No existia registro ParametrosAnuales anio=2026 (ya limpio)')


def restaurar_parametros_2026(apps, schema_editor):
    """Reverse: recrea el registro 2026 con los valores del Decreto 1469/2025."""
    ParametrosAnuales = apps.get_model('nomina', 'ParametrosAnuales')
    if not ParametrosAnuales.objects.filter(anio=2026).exists():
        ParametrosAnuales.objects.create(
            anio=2026,
            smlmv=1_750_905,
            auxilio_transporte=249_095,
            subsidio_alimentacion=0,
            auxilio_conectividad_digital=249_095,
            uvt=54_000,
            tope_auxilio_transporte=3_501_810,
            tope_maximo_ibc=43_772_625,
            tope_minimo_ibc=1_750_905,
            umbral_bonificacion_servicios=3_411_263,
        )


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0044_retroactivo_aportes_patronales'),
    ]

    operations = [
        migrations.RunPython(
            eliminar_parametros_2026,
            restaurar_parametros_2026,
        ),
    ]
