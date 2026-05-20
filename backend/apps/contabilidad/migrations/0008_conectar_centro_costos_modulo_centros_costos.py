# Generated migration to connect contabilidad module with centros_costos module
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('contabilidad', '0007_rename_contabilida_bdme_empresa_idx_contabilida_empresa_3ee1e2_idx_and_more'),
        ('centros_costos', '0001_initial'),
    ]

    operations = [
        # Step 1: Eliminar la FK antigua que apuntaba al modelo interno CentroCosto
        migrations.RemoveField(
            model_name='asientocontable',
            name='centro_costo',
        ),
        # Step 2: Agregar la nueva ForeignKey al CentroCostoModel del módulo centros_costos
        migrations.AddField(
            model_name='asientocontable',
            name='centro_costo',
            field=models.ForeignKey(
                null=True,
                blank=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='asientos_contables',
                to='centros_costos.centrocostomodel'
            ),
        ),
    ]
