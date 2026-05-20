# Generated manually — campos requeridos para plantilla 20 secciones (Estudio Previo)

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('contratacion', '0007_add_estudio_previo_ia_fields'),
    ]

    operations = [
        # Sección II — Descripción de la Necesidad
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='descripcion_necesidad',
            field=models.TextField(
                blank=True,
                default='',
                verbose_name='Descripción de la Necesidad',
                help_text='Descripción del problema institucional y justificación (Sección II)',
            ),
        ),
        # Sección V — Lugar de Ejecución
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='lugar_ejecucion',
            field=models.CharField(
                max_length=200,
                blank=True,
                default='',
                verbose_name='Lugar de Ejecución',
                help_text='Municipio o lugar de ejecución del contrato',
            ),
        ),
        # Sección VII — Idoneidad del Contratista
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='idoneidad_contratista',
            field=models.TextField(
                blank=True,
                default='',
                verbose_name='Idoneidad del Contratista',
                help_text='Descripción de idoneidad y condiciones requeridas del contratista',
            ),
        ),
        # UNSPSC — Clasificación de Bienes y Servicios
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='clasificacion_unspsc',
            field=models.JSONField(
                default=list,
                blank=True,
                verbose_name='Clasificación UNSPSC',
                help_text='Lista de {segmento, familia, clase, producto, descripcion}',
            ),
        ),
        # Sección IX.b — Contratos SECOP de Referencia
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='contratos_referencia_secop',
            field=models.JSONField(
                default=list,
                blank=True,
                verbose_name='Contratos SECOP de Referencia',
                help_text='Lista de {entidad, objeto, valor, fecha, contratista}',
            ),
        ),
        # Sección XVI — Requiere Garantías
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='requiere_garantias',
            field=models.BooleanField(
                default=False,
                verbose_name='Requiere Garantías',
                help_text='Si el contrato requiere garantías (Sección XVI)',
            ),
        ),
        # Sección XVI — Detalle de Garantías
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='detalle_garantias',
            field=models.JSONField(
                default=list,
                blank=True,
                verbose_name='Detalle de Garantías',
                help_text='Lista de {tipo, porcentaje, vigencia_meses, descripcion}',
            ),
        ),
        # Sección XX — Nombre del Supervisor
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='supervisor_nombre',
            field=models.CharField(
                max_length=200,
                blank=True,
                default='',
                verbose_name='Nombre del Supervisor',
                help_text='Nombre del funcionario designado supervisor del contrato',
            ),
        ),
        # Sección XX — Cargo del Supervisor
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='supervisor_cargo',
            field=models.CharField(
                max_length=150,
                blank=True,
                default='',
                verbose_name='Cargo del Supervisor',
                help_text='Cargo del supervisor dentro de la entidad',
            ),
        ),
    ]
