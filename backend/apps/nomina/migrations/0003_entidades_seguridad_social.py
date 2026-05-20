# Generated migration - Entidades de Seguridad Social Colombia 2025
# Agrega campos extendidos a catálogos (codigo_pila, nit, nombre_corto, etc.)
# y FK de ARL al modelo Empleado

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('nomina', '0002_auditoriacalculo_configuracioncontable_and_more'),
    ]

    operations = [
        # ── EPS ────────────────────────────────────────────────────────────
        migrations.AddField(
            model_name='eps',
            name='codigo_pila',
            field=models.CharField(
                blank=True, db_index=True, max_length=20, null=True,
                help_text='Código oficial planilla PILA'
            ),
        ),
        migrations.AddField(
            model_name='eps',
            name='nit',
            field=models.CharField(
                blank=True, max_length=15, null=True,
                help_text='NIT con dígito de verificación'
            ),
        ),
        migrations.AddField(
            model_name='eps',
            name='nombre_corto',
            field=models.CharField(blank=True, max_length=60, null=True),
        ),
        migrations.AddField(
            model_name='eps',
            name='tipo_regimen',
            field=models.CharField(
                choices=[
                    ('CONTRIBUTIVO', 'Régimen Contributivo'),
                    ('SUBSIDIADO', 'Régimen Subsidiado'),
                    ('AMBOS', 'Contributivo y Subsidiado'),
                ],
                default='CONTRIBUTIVO',
                max_length=15,
            ),
        ),
        migrations.AddField(
            model_name='eps',
            name='departamentos_cobertura',
            field=models.JSONField(
                blank=True, default=list,
                help_text='Códigos DANE de departamentos (vacío = cobertura nacional)'
            ),
        ),

        # ── FondoPension ───────────────────────────────────────────────────
        migrations.AddField(
            model_name='fondopension',
            name='codigo_pila',
            field=models.CharField(blank=True, db_index=True, max_length=20, null=True),
        ),
        migrations.AddField(
            model_name='fondopension',
            name='nit',
            field=models.CharField(blank=True, max_length=15, null=True),
        ),
        migrations.AddField(
            model_name='fondopension',
            name='nombre_corto',
            field=models.CharField(blank=True, max_length=60, null=True),
        ),
        migrations.AddField(
            model_name='fondopension',
            name='tipo',
            field=models.CharField(
                choices=[
                    ('PRIVADO', 'Fondo Privado (RAIS)'),
                    ('PUBLICO', 'Colpensiones (Prima Media)'),
                ],
                default='PRIVADO',
                max_length=10,
            ),
        ),

        # ── FondoCesantias ─────────────────────────────────────────────────
        migrations.AddField(
            model_name='fondocesantias',
            name='codigo_pila',
            field=models.CharField(blank=True, db_index=True, max_length=20, null=True),
        ),
        migrations.AddField(
            model_name='fondocesantias',
            name='nit',
            field=models.CharField(blank=True, max_length=15, null=True),
        ),
        migrations.AddField(
            model_name='fondocesantias',
            name='nombre_corto',
            field=models.CharField(blank=True, max_length=60, null=True),
        ),
        migrations.AddField(
            model_name='fondocesantias',
            name='es_fna',
            field=models.BooleanField(
                default=False,
                help_text='Es el Fondo Nacional del Ahorro'
            ),
        ),

        # ── CajaCompensacion ───────────────────────────────────────────────
        migrations.AddField(
            model_name='cajacompensacion',
            name='codigo_pila',
            field=models.CharField(blank=True, db_index=True, max_length=20, null=True),
        ),
        migrations.AddField(
            model_name='cajacompensacion',
            name='nit',
            field=models.CharField(blank=True, max_length=15, null=True),
        ),
        migrations.AddField(
            model_name='cajacompensacion',
            name='nombre_corto',
            field=models.CharField(blank=True, max_length=60, null=True),
        ),
        migrations.AddField(
            model_name='cajacompensacion',
            name='departamento',
            field=models.CharField(
                blank=True, max_length=60, null=True,
                help_text='Departamento principal de operación'
            ),
        ),
        migrations.AddField(
            model_name='cajacompensacion',
            name='codigo_departamento',
            field=models.CharField(
                blank=True, db_index=True, max_length=5, null=True,
                help_text='Código DANE del departamento'
            ),
        ),
        migrations.AlterModelOptions(
            name='cajacompensacion',
            options={
                'ordering': ['departamento', 'nombre'],
                'verbose_name': 'Caja de Compensación',
                'verbose_name_plural': 'Cajas de Compensación',
            },
        ),

        # ── ARL ────────────────────────────────────────────────────────────
        migrations.AddField(
            model_name='arl',
            name='codigo_pila',
            field=models.CharField(blank=True, db_index=True, max_length=20, null=True),
        ),
        migrations.AddField(
            model_name='arl',
            name='nit',
            field=models.CharField(blank=True, max_length=15, null=True),
        ),
        migrations.AddField(
            model_name='arl',
            name='nombre_corto',
            field=models.CharField(blank=True, max_length=60, null=True),
        ),
        migrations.AddField(
            model_name='arl',
            name='tipo',
            field=models.CharField(
                choices=[
                    ('PRIVADA', 'Privada'),
                    ('PUBLICA', 'Pública'),
                ],
                default='PRIVADA',
                max_length=10,
            ),
        ),

        # ── Empleado: FK a ARL ─────────────────────────────────────────────
        migrations.AddField(
            model_name='empleado',
            name='arl',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='empleados',
                to='nomina.arl',
            ),
        ),
    ]
