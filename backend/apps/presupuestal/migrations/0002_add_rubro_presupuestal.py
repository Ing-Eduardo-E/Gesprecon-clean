# Generated manually for Gesprecon v2.0
# Adds RubroPresupuestal model with clean architecture

from django.db import migrations, models
import django.db.models.deletion
from decimal import Decimal


class Migration(migrations.Migration):

    dependencies = [
        ('presupuestal', '0001_initial'),
        ('comun', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='RubroPresupuestal',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('vigencia', models.PositiveIntegerField(
                    verbose_name='Vigencia Fiscal',
                    help_text='Año fiscal del presupuesto (ej: 2025)',
                    db_index=True
                )),
                ('codigo_completo', models.CharField(
                    max_length=50,
                    verbose_name='Código Completo',
                    help_text='Código jerárquico completo del rubro (ej: 1.1.01.001)'
                )),
                ('nivel', models.PositiveIntegerField(
                    verbose_name='Nivel',
                    help_text='Nivel jerárquico del rubro (1-10)'
                )),
                ('tipo', models.CharField(
                    max_length=1,
                    choices=[('A', 'Auxiliar'), ('C', 'Cuenta Final')],
                    verbose_name='Tipo de Cuenta',
                    help_text='A=Auxiliar (agrupación), C=Cuenta Final (ejecutable)'
                )),
                ('nombre_cuenta', models.CharField(
                    max_length=500,
                    verbose_name='Nombre de la Cuenta'
                )),
                ('definicion', models.TextField(
                    blank=True,
                    null=True,
                    verbose_name='Definición',
                    help_text='Descripción detallada del concepto presupuestal'
                )),
                ('soporte_legal', models.TextField(
                    blank=True,
                    null=True,
                    verbose_name='Soporte Legal',
                    help_text='Marco normativo que sustenta este rubro'
                )),
                ('tipo_presupuesto', models.CharField(
                    max_length=10,
                    choices=[('INGRESO', 'Ingresos'), ('GASTO', 'Gastos')],
                    verbose_name='Tipo de Presupuesto',
                    help_text='Clasifica entre Ingresos y Gastos'
                )),
                ('centro_costos', models.CharField(
                    max_length=3,
                    choices=[
                        ('ACU', 'Acueducto'),
                        ('ALC', 'Alcantarillado'),
                        ('ASE', 'Aseo'),
                        ('ADM', 'Administrativo')
                    ],
                    blank=True,
                    null=True,
                    verbose_name='Centro de Costos',
                    help_text='Centro de costos para servicios públicos (solo EICE y solo cuentas finales tipo C)'
                )),
                ('cuipo', models.CharField(
                    max_length=50,
                    blank=True,
                    null=True,
                    verbose_name='Código CUIPO',
                    help_text='Código presupuestal sin puntos (ej: 11020600606). Se calcula automáticamente.'
                )),
                ('contabilidad_1', models.CharField(
                    max_length=20,
                    blank=True,
                    null=True,
                    verbose_name='Contabilidad 1',
                    help_text='Primer código de homologación contable. Para Ingresos: Cuenta 13 (Cuentas por Cobrar), Para Gastos: Cuenta 2 (Pasivos)'
                )),
                ('contabilidad_2', models.CharField(
                    max_length=20,
                    blank=True,
                    null=True,
                    verbose_name='Contabilidad 2',
                    help_text='Segundo código de homologación contable. Para Ingresos: Cuenta 4 (Ingresos), Para Gastos: Cuentas 5 y 6 (Costos)'
                )),
                ('contraloria', models.CharField(
                    max_length=100,
                    blank=True,
                    null=True,
                    verbose_name='Contraloría',
                    help_text='Código de contraloría (definición pendiente)'
                )),
                ('presupuesto_inicial', models.DecimalField(
                    max_digits=15,
                    decimal_places=2,
                    null=True,
                    blank=True,
                    verbose_name='Presupuesto Inicial',
                    help_text='Valor presupuestado inicialmente (solo para cuentas finales)'
                )),
                ('presupuesto_actual', models.DecimalField(
                    max_digits=15,
                    decimal_places=2,
                    default=Decimal('0.00'),
                    verbose_name='Presupuesto Actual',
                    help_text='Valor presupuestado vigente (incluye modificaciones)'
                )),
                ('ejecutado', models.DecimalField(
                    max_digits=15,
                    decimal_places=2,
                    default=Decimal('0.00'),
                    verbose_name='Ejecutado',
                    help_text='Valor ejecutado del presupuesto'
                )),
                ('disponible', models.DecimalField(
                    max_digits=15,
                    decimal_places=2,
                    default=Decimal('0.00'),
                    verbose_name='Disponible',
                    help_text='Valor disponible (presupuesto_actual - ejecutado)'
                )),
                ('presupuesto_aprobado', models.BooleanField(
                    default=False,
                    verbose_name='Presupuesto Aprobado',
                    help_text='Indica si el presupuesto inicial de este rubro ya fue aprobado'
                )),
                ('creado_post_aprobacion', models.BooleanField(
                    default=False,
                    verbose_name='Creado Post-Aprobación',
                    help_text='Indica si este rubro fue creado después de aprobar el presupuesto'
                )),
                ('activo', models.BooleanField(
                    default=True,
                    verbose_name='Activo'
                )),
                ('created_at', models.DateTimeField(
                    auto_now_add=True,
                    verbose_name='Fecha de creación'
                )),
                ('updated_at', models.DateTimeField(
                    auto_now=True,
                    verbose_name='Fecha de actualización'
                )),
                ('created_by', models.CharField(
                    max_length=100,
                    verbose_name='Creado por',
                    help_text='Usuario que creó el registro'
                )),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    to='comun.empresa',
                    verbose_name='Empresa',
                    help_text='Empresa a la que pertenece este rubro'
                )),
            ],
            options={
                'verbose_name': 'Rubro Presupuestal',
                'verbose_name_plural': 'Rubros Presupuestales',
                'db_table': 'rubros_presupuestales',
                'ordering': ['empresa', 'vigencia', 'tipo_presupuesto', 'codigo_completo'],
                'indexes': [
                    models.Index(fields=['empresa', 'vigencia'], name='rubros_pres_empresa_vig_idx'),
                    models.Index(fields=['empresa', 'vigencia', 'tipo_presupuesto'], name='rubros_pres_emp_vig_tipo_idx'),
                    models.Index(fields=['empresa', 'vigencia', 'codigo_completo'], name='rubros_pres_emp_vig_cod_idx'),
                    models.Index(fields=['empresa', 'vigencia', 'activo'], name='rubros_pres_emp_vig_act_idx'),
                ],
            },
        ),
        migrations.AddConstraint(
            model_name='rubropresupuestal',
            constraint=models.UniqueConstraint(
                fields=['empresa', 'vigencia', 'codigo_completo'],
                name='unique_codigo_rubro_empresa_vigencia'
            ),
        ),
    ]
