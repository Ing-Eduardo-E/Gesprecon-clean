# Generated migration for adding CDP relationships

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    """
    Migración para agregar relaciones con CDP al módulo de contratación.
    
    Según SIA OBSERVA (Contraloría General de la República de Colombia):
    - Los procesos de contratación se inician con CDP certificado (etapa pre-contractual)
    - Los estudios previos se elaboran con respaldo del CDP
    - El RP se expide después de la adjudicación para perfeccionar el contrato
    """

    dependencies = [
        ('contratacion', '0001_initial'),
        ('presupuestal', '0022_add_cdps_certificados_to_rubro'),
    ]

    operations = [
        # Agregar CDP a ProcesoContratacionModel
        migrations.AddField(
            model_name='procesocontratacionmodel',
            name='cdp',
            field=models.ForeignKey(
                help_text='CDP certificado que respalda este proceso de contratación (etapa pre-contractual)',
                on_delete=django.db.models.deletion.PROTECT,
                related_name='procesos_contratacion',
                to='presupuestal.certificadodisponibilidadpresupuestal',
                verbose_name='CDP Asociado',
                null=True,
                blank=True,
            ),
        ),
        
        # Agregar CDP a EstudioPrevioModel
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='cdp',
            field=models.ForeignKey(
                help_text='CDP certificado que respalda este estudio previo (etapa pre-contractual)',
                on_delete=django.db.models.deletion.PROTECT,
                related_name='estudios_previos',
                to='presupuestal.certificadodisponibilidadpresupuestal',
                verbose_name='CDP Asociado',
                null=True,
                blank=True,
            ),
        ),
        
        # Actualizar help_text del campo registro_presupuestal en EstudioPrevioModel
        migrations.AlterField(
            model_name='estudiopreviomodel',
            name='registro_presupuestal',
            field=models.ForeignKey(
                blank=True,
                help_text='RP asociado después de adjudicación (etapa contractual)',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='estudios_previos',
                to='presupuestal.registropresupuestal',
            ),
        ),
    ]
