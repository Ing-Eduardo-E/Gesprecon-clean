# Generated manually on 2025-11-27 for RP (Registros Presupuestales)

import django.core.validators
import django.db.models.deletion
from decimal import Decimal
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('presupuestal', '0008_add_modificacion_reconocimiento'),
        ('beneficiarios', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('comun', '0001_initial'),
    ]

    operations = [
        # Crear tabla presupuestal_rp
        migrations.CreateModel(
            name='RegistroPresupuestal',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('numero_rp', models.CharField(help_text='Formato: RP-YYYY-NNNN (auto-generado)', max_length=20, unique=True, verbose_name='Número RP')),
                ('vigencia_fiscal', models.PositiveIntegerField(db_index=True, help_text='Año fiscal del RP', verbose_name='Vigencia Fiscal')),
                ('numero_contrato', models.CharField(max_length=50, unique=True, verbose_name='Número de Contrato', help_text='Número del contrato o acto administrativo')),
                ('objeto_contrato', models.TextField(help_text='Descripción detallada del objeto del contrato', verbose_name='Objeto del Contrato')),
                ('tipo_contrato', models.CharField(choices=[('OBRA_PUBLICA', 'Obra Pública'), ('CONSULTORIA', 'Consultoría'), ('PRESTACION_SERVICIOS', 'Prestación de Servicios'), ('SUMINISTRO', 'Suministro'), ('CONCESION', 'Concesión'), ('INTERADMINISTRATIVO', 'Interadministrativo'), ('CONVENIO_ASOCIACION', 'Convenio de Asociación'), ('ARRENDAMIENTO', 'Arrendamiento'), ('COMODATO', 'Comodato'), ('ENCARGO_FIDUCIARIO', 'Encargo Fiduciario'), ('FIDUCIA_PUBLICA', 'Fiducia Pública'), ('EMPRESTITO', 'Empréstito')], max_length=30, verbose_name='Tipo de Contrato')),
                ('modalidad_seleccion', models.CharField(choices=[('LICITACION_PUBLICA', 'Licitación Pública'), ('SELECCION_ABREVIADA', 'Selección Abreviada'), ('CONCURSO_MERITOS', 'Concurso de Méritos'), ('CONTRATACION_DIRECTA', 'Contratación Directa'), ('MINIMA_CUANTIA', 'Mínima Cuantía'), ('SUBASTA_INVERSA', 'Subasta Inversa'), ('REGIMEN_ESPECIAL', 'Régimen Especial')], max_length=30, verbose_name='Modalidad de Selección')),
                ('valor_cdp_total', models.DecimalField(decimal_places=2, help_text='Suma de todos los CDPs relacionados', max_digits=18, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))], verbose_name='Valor Total CDPs')),
                ('valor_contrato', models.DecimalField(decimal_places=2, help_text='Valor del contrato adjudicado', max_digits=18, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))], verbose_name='Valor del Contrato')),
                ('valor_diferencia', models.DecimalField(decimal_places=2, default=Decimal('0.00'), help_text='Diferencia CDP - Contrato a liberar al presupuesto', max_digits=18, verbose_name='Diferencia a Liberar')),
                ('estado', models.CharField(choices=[('BORRADOR', 'Borrador'), ('EXPEDIDO', 'Expedido'), ('ANULADO', 'Anulado'), ('EJECUTADO', 'Ejecutado'), ('PARCIALMENTE_EJECUTADO', 'Parcialmente Ejecutado')], db_index=True, default='BORRADOR', max_length=25, verbose_name='Estado')),
                ('tiene_cronograma', models.BooleanField(default=False, verbose_name='Tiene Cronograma de Pagos')),
                ('tipo_pago', models.CharField(help_text='TP1-TP5 o C1-C12 según Contraloría', max_length=5, verbose_name='Tipo de Pago')),
                ('fuente_financiacion', models.CharField(help_text='FF1-FF11 según códigos de Contraloría', max_length=10, verbose_name='Fuente de Financiación')),
                ('es_nómina', models.BooleanField(default=False, help_text='True si el RP es para pago de nómina', verbose_name='Es Nómina')),
                ('fecha_elaboracion', models.DateField(auto_now_add=True, verbose_name='Fecha de Elaboración')),
                ('fecha_expedicion', models.DateField(blank=True, help_text='Fecha en que se expide el RP', null=True, verbose_name='Fecha de Expedición')),
                ('fecha_inicio_contrato', models.DateField(verbose_name='Fecha de Inicio del Contrato')),
                ('fecha_fin_contrato', models.DateField(verbose_name='Fecha de Fin del Contrato')),
                ('fecha_anulacion', models.DateField(blank=True, null=True, verbose_name='Fecha de Anulación')),
                ('observaciones', models.TextField(blank=True, null=True, verbose_name='Observaciones')),
                ('motivo_anulacion', models.TextField(blank=True, null=True, verbose_name='Motivo de Anulación')),
                ('activo', models.BooleanField(default=True, help_text='False si está anulado', verbose_name='Activo')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')),
                ('beneficiario', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='registros_presupuestales', to='beneficiarios.beneficiario', verbose_name='Beneficiario/Contratista')),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='rps_creados', to=settings.AUTH_USER_MODEL, verbose_name='Creado Por')),
                ('empresa', models.ForeignKey(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name='registros_presupuestales', to='comun.empresa', verbose_name='Empresa')),
                ('updated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='rps_actualizados', to=settings.AUTH_USER_MODEL, verbose_name='Actualizado Por')),
            ],
            options={
                'verbose_name': 'Registro Presupuestal',
                'verbose_name_plural': 'Registros Presupuestales',
                'db_table': 'presupuestal_rp',
                'ordering': ['-created_at'],
            },
        ),
        # Crear tabla presupuestal_rp_detalle_cdp
        migrations.CreateModel(
            name='RPDetalleCDP',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('valor_comprometido', models.DecimalField(decimal_places=2, help_text='Cantidad del CDP utilizada en este RP', max_digits=18, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))], verbose_name='Valor Comprometido')),
                ('valor_disponible_cdp', models.DecimalField(decimal_places=2, default=Decimal('0.00'), help_text='Saldo disponible en el CDP al momento de crear este detalle', max_digits=18, verbose_name='Disponible del CDP')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')),
                ('cdp', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='rps_detalles', to='presupuestal.certificadodisponibilidadpresupuestal', verbose_name='CDP')),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='rp_detalles_cdp_creados', to=settings.AUTH_USER_MODEL, verbose_name='Creado Por')),
                ('rp', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cdps', to='presupuestal.registropresupuestal', verbose_name='Registro Presupuestal')),
            ],
            options={
                'verbose_name': 'Detalle CDP en RP',
                'verbose_name_plural': 'Detalles CDP en RP',
                'db_table': 'presupuestal_rp_detalle_cdp',
                'unique_together': {('rp', 'cdp')},
            },
        ),
        # Crear tabla presupuestal_rp_detalle_rubro
        migrations.CreateModel(
            name='RPDetalleRubro',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('valor', models.DecimalField(decimal_places=2, help_text='Porción del RP asignada a este rubro', max_digits=18, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))], verbose_name='Valor Distribuido')),
                ('porcentaje', models.DecimalField(decimal_places=2, help_text='Porcentaje del RP asignado a este rubro', max_digits=5, verbose_name='Porcentaje')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='rp_detalles_rubro_creados', to=settings.AUTH_USER_MODEL, verbose_name='Creado Por')),
                ('rp', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='detalles_rubro', to='presupuestal.registropresupuestal', verbose_name='Registro Presupuestal')),
                ('rubro_presupuestal', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='rps_detalles', to='presupuestal.rubropresupuestal', verbose_name='Rubro Presupuestal')),
            ],
            options={
                'verbose_name': 'Detalle Rubro en RP',
                'verbose_name_plural': 'Detalles Rubro en RP',
                'db_table': 'presupuestal_rp_detalle_rubro',
                'unique_together': {('rp', 'rubro_presupuestal')},
            },
        ),
        # Crear tabla presupuestal_cronograma_pago
        migrations.CreateModel(
            name='CronogramaPago',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('numero_cuota', models.PositiveIntegerField(verbose_name='Número de Cuota')),
                ('valor_cuota', models.DecimalField(decimal_places=2, help_text='Valor de la cuota', max_digits=18, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))], verbose_name='Valor de la Cuota')),
                ('porcentaje_cuota', models.DecimalField(decimal_places=2, help_text='Porcentaje del RP que representa esta cuota', max_digits=5, verbose_name='Porcentaje de la Cuota')),
                ('descripcion', models.TextField(blank=True, help_text='Descripción de la cuota (ej: Adelanto, Mensualidad 1, etc.)', null=True, verbose_name='Descripción')),
                ('fecha_pago_programada', models.DateField(verbose_name='Fecha de Pago Programada')),
                ('fecha_pago_real', models.DateField(blank=True, null=True, verbose_name='Fecha de Pago Real')),
                ('estado', models.CharField(choices=[('PLANIFICADO', 'Planificado'), ('PROGRAMADO', 'Programado'), ('PAGADO', 'Pagado'), ('CANCELADO', 'Cancelado')], default='PLANIFICADO', max_length=20, verbose_name='Estado')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cronograma_pagos_creados', to=settings.AUTH_USER_MODEL, verbose_name='Creado Por')),
                ('rp', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='cronograma_pagos', to='presupuestal.registropresupuestal', verbose_name='Registro Presupuestal')),
            ],
            options={
                'verbose_name': 'Cronograma de Pago',
                'verbose_name_plural': 'Cronogramas de Pago',
                'db_table': 'presupuestal_cronograma_pago',
                'ordering': ['numero_cuota'],
                'unique_together': {('rp', 'numero_cuota')},
            },
        ),
        # Agregar índices
        migrations.AddIndex(
            model_name='registropresupuestal',
            index=models.Index(fields=['empresa', 'vigencia_fiscal'], name='presup_rp_empresa_vigencia_idx'),
        ),
        migrations.AddIndex(
            model_name='registropresupuestal',
            index=models.Index(fields=['empresa', 'estado'], name='presup_rp_empresa_estado_idx'),
        ),
        migrations.AddIndex(
            model_name='registropresupuestal',
            index=models.Index(fields=['numero_rp'], name='presup_rp_numero_idx'),
        ),
        migrations.AddIndex(
            model_name='registropresupuestal',
            index=models.Index(fields=['numero_contrato'], name='presup_rp_contrato_idx'),
        ),
        migrations.AddIndex(
            model_name='registropresupuestal',
            index=models.Index(fields=['fecha_elaboracion'], name='presup_rp_fecha_idx'),
        ),
        migrations.AddIndex(
            model_name='rpdetallecdp',
            index=models.Index(fields=['rp', 'cdp'], name='presup_rp_cdp_idx'),
        ),
        migrations.AddIndex(
            model_name='rpdetallecdp',
            index=models.Index(fields=['cdp'], name='presup_rp_cdp_fk_idx'),
        ),
        migrations.AddIndex(
            model_name='rpdetallerubro',
            index=models.Index(fields=['rp'], name='presup_rp_rubro_idx'),
        ),
        migrations.AddIndex(
            model_name='rpdetallerubro',
            index=models.Index(fields=['rubro_presupuestal'], name='presup_rp_rubro_fk_idx'),
        ),
        migrations.AddIndex(
            model_name='cronogramapago',
            index=models.Index(fields=['rp', 'numero_cuota'], name='presup_cronograma_rp_idx'),
        ),
        migrations.AddIndex(
            model_name='cronogramapago',
            index=models.Index(fields=['fecha_pago_programada'], name='presup_cronograma_fecha_idx'),
        ),
        # Agregar constraint único en RegistroPresupuestal
        migrations.AddConstraint(
            model_name='registropresupuestal',
            constraint=models.UniqueConstraint(fields=['empresa', 'numero_contrato'], name='unique_empresa_contrato'),
        ),
    ]
