# Elimina campos cuenta_clase0_* del modelo RubroPresupuestal.
# Clase 0 (PGCP Res. 354/2007) fue derogada:
#   - EICE: desde 31-dic-2015 (Res. CGN 414/2014, NIIF)
#   - Municipios/Alcaldías: desde 31-dic-2017 (Res. CGN 533/2015, NICSP)
# Desde 2018 el control presupuestal es exclusivo del módulo presupuestal (CICP).
# El módulo contable solo genera asientos a partir de la OP (Clases 1-9 CGC).

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('presupuestal', '0045_remove_cdp_bpin_fields'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='rubropresupuestal',
            name='cuenta_clase0_compromiso',
        ),
        migrations.RemoveField(
            model_name='rubropresupuestal',
            name='cuenta_clase0_obligacion',
        ),
        migrations.RemoveField(
            model_name='rubropresupuestal',
            name='cuenta_clase0_pago',
        ),
    ]
