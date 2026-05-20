"""
Migración: Crea el modelo PlantillaProcesoModel

Permite guardar plantillas reutilizables para procesos de contratación recurrentes.
"""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import apps.contratacion.domain.enums.modalidad_seleccion
import apps.contratacion.domain.enums.tipo_contratacion


class Migration(migrations.Migration):

    dependencies = [
        ('contratacion', '0004_estudio_previo_justificacion_split'),
        ('comun', '0010_add_subtipo_entidad'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PlantillaProcesoModel',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(
                    help_text='Nombre descriptivo para identificar la plantilla (ej: "Contador PSP Trimestral")',
                    max_length=200,
                    verbose_name='Nombre de la Plantilla',
                )),
                ('descripcion', models.TextField(blank=True, default='', verbose_name='Descripción')),
                ('tipo_contratacion', models.CharField(
                    choices=apps.contratacion.domain.enums.tipo_contratacion.TipoContratacion.get_choices(),
                    max_length=50,
                    verbose_name='Tipo de Contratación',
                )),
                ('modalidad_seleccion', models.CharField(
                    choices=apps.contratacion.domain.enums.modalidad_seleccion.ModalidadSeleccion.get_choices(),
                    max_length=50,
                    verbose_name='Modalidad de Selección',
                )),
                ('objeto_template', models.TextField(
                    help_text='Texto base del objeto. Se puede personalizar al crear el proceso.',
                    verbose_name='Objeto del Contrato (Template)',
                )),
                ('justificacion_template', models.TextField(blank=True, default='', verbose_name='Justificación (Template)')),
                ('justificacion_tecnica_template', models.TextField(blank=True, default='', verbose_name='Justificación Técnica (Template)')),
                ('justificacion_legal_template', models.TextField(blank=True, default='', verbose_name='Justificación Legal (Template)')),
                ('justificacion_economica_template', models.TextField(blank=True, default='', verbose_name='Justificación Económica (Template)')),
                ('obligaciones_contratista', models.JSONField(
                    blank=True,
                    default=list,
                    help_text='Lista de obligaciones como array JSON: ["Obligación 1", "Obligación 2"]',
                    verbose_name='Obligaciones del Contratista',
                )),
                ('obligaciones_contratante', models.JSONField(
                    blank=True,
                    default=list,
                    verbose_name='Obligaciones del Contratante',
                )),
                ('plazo_dias', models.IntegerField(
                    blank=True,
                    null=True,
                    verbose_name='Plazo en Días',
                )),
                ('forma_pago', models.TextField(blank=True, default='', verbose_name='Forma de Pago')),
                ('activa', models.BooleanField(default=True, verbose_name='Plantilla Activa')),
                ('fecha_creacion', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')),
                ('fecha_actualizacion', models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='plantillas_proceso',
                    to='comun.empresa',
                    verbose_name='Empresa',
                )),
                ('creado_por', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='plantillas_proceso_creadas',
                    to=settings.AUTH_USER_MODEL,
                    verbose_name='Creado por',
                )),
            ],
            options={
                'verbose_name': 'Plantilla de Proceso',
                'verbose_name_plural': 'Plantillas de Procesos',
                'db_table': 'contratacion_plantilla_proceso',
                'ordering': ['nombre'],
                'unique_together': {('empresa', 'nombre')},
            },
        ),
    ]
