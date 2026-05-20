"""
Migración: Divide el campo justificacion de EstudioPrevioModel en 3 secciones

Según Decreto 1082/2015 Art. 2.2.1.1.2.1.1, los estudios previos deben incluir
justificación técnica, legal y económica por separado.

El campo original 'justificacion' se mantiene como legado para compatibilidad.
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('contratacion', '0003_contratomodel_clausulas_especiales_and_more'),
    ]

    operations = [
        # Hacer el campo justificacion original nullable para legado
        migrations.AlterField(
            model_name='estudiopreviomodel',
            name='justificacion',
            field=models.TextField(
                blank=True,
                default='',
                help_text='Justificación general (campo legado - usar los campos divididos)',
            ),
        ),
        # Agregar campo de justificación técnica
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='justificacion_tecnica',
            field=models.TextField(
                blank=True,
                default='',
                help_text='Descripción técnica de la necesidad y especificaciones del bien o servicio',
                verbose_name='Justificación Técnica',
            ),
        ),
        # Agregar campo de justificación legal
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='justificacion_legal',
            field=models.TextField(
                blank=True,
                default='',
                help_text='Fundamentos jurídicos que soportan la contratación',
                verbose_name='Justificación Legal',
            ),
        ),
        # Agregar campo de justificación económica
        migrations.AddField(
            model_name='estudiopreviomodel',
            name='justificacion_economica',
            field=models.TextField(
                blank=True,
                default='',
                help_text='Análisis de mercado y estimación del valor del contrato',
                verbose_name='Justificación Económica',
            ),
        ),
    ]
