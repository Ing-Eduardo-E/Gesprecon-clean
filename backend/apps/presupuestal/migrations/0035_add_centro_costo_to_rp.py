"""
Migración para agregar campos de integración nómina-presupuestal

Agrega:
1. centro_costos a RegistroPresupuestal (FK a centros_costos.CentroCostoModel)
2. cdp_detalle a RPDetalleCDP (FK a CDPDetalle)

Estos campos permiten crear múltiples RPs por centro de costos para entidades EICE.
"""
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('presupuestal', '0034_cambiar_centro_costos_a_fk'),
        ('centros_costos', '0003_migrar_distribuciones'),
    ]

    operations = [
        # Agregar campo centro_costos a RegistroPresupuestal
        migrations.AddField(
            model_name='registropresupuestal',
            name='centro_costos',
            field=models.ForeignKey(
                blank=True,
                help_text='Centro de costos asociado (principalmente para EICE). '
                          'Cuando es EICE, cada RP se vincula a un centro específico.',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='rps_asociados',
                to='centros_costos.centrocostomodel',
                verbose_name='Centro de Costos'
            ),
        ),

        # Agregar campo cdp_detalle a RPDetalleCDP
        migrations.AddField(
            model_name='rpdetallecdp',
            name='cdp_detalle',
            field=models.ForeignKey(
                blank=True,
                help_text='Detalle específico del CDP al que está vinculado este RP. '
                          'Principalmente para EICE donde cada RP se vincula a un detalle por centro.',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='rps_vinculados',
                to='presupuestal.cdpdetalle',
                verbose_name='Detalle del CDP'
            ),
        ),
    ]
