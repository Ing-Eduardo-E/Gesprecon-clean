"""
Migración: Agrega 2 nuevos tipos de beneficiario para el módulo Contratación

Nuevos tipos:
- ESAL: Entidad Sin Ánimo de Lucro (modalidad ESAL, Art. 355 CN)
- INTERVENTOR: Interventor de contratos

Nota: Django TextChoices se validan en Python y no modifican el esquema de BD.
Esta migración sirve como punto de registro del cambio para el historial del proyecto.
"""
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('beneficiarios', '0006_add_tipos_beneficiario_nomina'),
    ]

    operations = [
        # TextChoices se validan en Python — no se necesita DDL en la BD.
        # Usamos SeparateDatabaseAndState para registrar el cambio en el estado
        # de Django sin ejecutar SQL.
        migrations.SeparateDatabaseAndState(
            database_operations=[],  # Sin cambios en la BD
            state_operations=[],     # Sin cambios en el estado del modelo
        ),
    ]
