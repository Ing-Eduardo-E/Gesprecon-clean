"""
Migración: Agrega campo subtipo_entidad al modelo Empresa

Permite diferenciar el tipo específico de entidad para documentos contractuales:
Alcaldía, Personería, Concejo, EICE-Acueducto, etc.
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('comun', '0009_add_mensual_tipo_periodo'),
    ]

    operations = [
        migrations.AddField(
            model_name='empresa',
            name='subtipo_entidad',
            field=models.CharField(
                blank=True,
                choices=[
                    ('ALCALDIA', 'Alcaldía Municipal'),
                    ('PERSONERIA', 'Personería Municipal'),
                    ('CONCEJO', 'Concejo Municipal'),
                    ('ASAMBLEA', 'Asamblea Departamental'),
                    ('GOBERNACION', 'Gobernación Departamental'),
                    ('CONTRALORIA', 'Contraloría'),
                    ('EICE_ACUEDUCTO', 'EICE - Acueducto'),
                    ('EICE_ALCANTARILLADO', 'EICE - Alcantarillado'),
                    ('EICE_ASEO', 'EICE - Aseo'),
                    ('EICE_GAS', 'EICE - Gas Natural'),
                    ('EICE_ENERGIA', 'EICE - Energía Eléctrica'),
                    ('EICE_MULTIPLE', 'EICE - Servicios Múltiples'),
                ],
                default='',
                help_text='Especifica el tipo de entidad para documentos: Alcaldía, Personería, Concejo, EICE-Acueducto, etc.',
                max_length=30,
                verbose_name='Subtipo de Entidad',
            ),
        ),
    ]
