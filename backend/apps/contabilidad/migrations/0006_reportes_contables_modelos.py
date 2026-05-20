# Generated manually for reportes contables
# Models: CentroServicio, EntidadPublicaCGN, ReglaEliminacionReciproca,
#          OperacionReciproca, DeudorMorosoBDME, AcuerdoPagoBDME,
#          PreguntaECIC, EvaluacionECIC, RespuestaECIC,
#          ReporteGenerado, CalendarioReportes

import django.core.validators
import django.db.models.deletion
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('beneficiarios', '0002_beneficiario_banco_and_more'),
        ('comun', '0003_catalogoentidad'),
        ('contabilidad', '0005_cuentaporcobrar_cuentaporpagar_libroauxiliarcaja_and_more'),
        ('presupuestal', '0001_initial'),
    ]

    operations = [
        # ━━━ CentroServicio ━━━
        migrations.CreateModel(
            name='CentroServicio',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('codigo', models.CharField(
                    choices=[('ACU', 'Acueducto'), ('ALC', 'Alcantarillado'),
                             ('ASE', 'Aseo'), ('ADM', 'Administración (gastos compartidos)')],
                    help_text='ACU=Acueducto, ALC=Alcantarillado, ASE=Aseo, ADM=Administración',
                    max_length=3, verbose_name='Código del Servicio')),
                ('nombre', models.CharField(max_length=100, verbose_name='Nombre del Servicio')),
                ('porcentaje_distribucion', models.DecimalField(
                    decimal_places=2, default=0, max_digits=5,
                    validators=[django.core.validators.MinValueValidator(0),
                                django.core.validators.MaxValueValidator(100)],
                    verbose_name='% distribución gastos compartidos')),
                ('activo', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='centros_servicio', to='comun.empresa')),
            ],
            options={
                'verbose_name': 'Centro de Servicio',
                'verbose_name_plural': 'Centros de Servicio',
                'db_table': 'contabilidad_centro_servicio',
                'ordering': ['empresa', 'codigo'],
                'unique_together': {('empresa', 'codigo')},
            },
        ),

        # ━━━ EntidadPublicaCGN ━━━
        migrations.CreateModel(
            name='EntidadPublicaCGN',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('codigo_cgn', models.CharField(max_length=20, unique=True, verbose_name='Código CGN')),
                ('nombre', models.CharField(max_length=200, verbose_name='Nombre de la Entidad')),
                ('nit', models.CharField(blank=True, max_length=20, verbose_name='NIT')),
                ('tipo_entidad', models.CharField(
                    blank=True, max_length=50,
                    choices=[('ORDEN_NACIONAL', 'Orden Nacional'),
                             ('ORDEN_DEPARTAMENTAL', 'Orden Departamental'),
                             ('ORDEN_MUNICIPAL', 'Orden Municipal'),
                             ('EICE', 'Empresa Industrial y Comercial del Estado'),
                             ('ESE', 'Empresa Social del Estado'),
                             ('ESP', 'Empresa de Servicios Públicos')],
                    verbose_name='Tipo de Entidad')),
                ('activa', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Entidad Pública CGN',
                'verbose_name_plural': 'Entidades Públicas CGN',
                'db_table': 'contabilidad_entidad_publica_cgn',
                'ordering': ['codigo_cgn'],
            },
        ),

        # ━━━ ReglaEliminacionReciproca ━━━
        migrations.CreateModel(
            name='ReglaEliminacionReciproca',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('codigo_regla', models.CharField(max_length=10, verbose_name='Código de Regla')),
                ('descripcion', models.CharField(max_length=300, verbose_name='Descripción')),
                ('cuenta_destino', models.CharField(max_length=20, verbose_name='Cuenta Destino')),
                ('activa', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('cuenta_fuente', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='reglas_reciproca_fuente',
                    to='presupuestal.catalogocontable',
                    verbose_name='Cuenta Fuente')),
            ],
            options={
                'verbose_name': 'Regla de Eliminación Recíproca',
                'verbose_name_plural': 'Reglas de Eliminación Recíprocas',
                'db_table': 'contabilidad_regla_eliminacion_reciproca',
                'ordering': ['codigo_regla'],
                'unique_together': {('codigo_regla', 'cuenta_fuente')},
            },
        ),

        # ━━━ OperacionReciproca ━━━
        migrations.CreateModel(
            name='OperacionReciproca',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('valor', models.DecimalField(
                    decimal_places=2, max_digits=18,
                    validators=[django.core.validators.MinValueValidator(Decimal('0.01'))],
                    verbose_name='Valor')),
                ('periodo', models.CharField(max_length=7, verbose_name='Período')),
                ('observaciones', models.TextField(blank=True, verbose_name='Observaciones')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('comprobante', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='operaciones_reciprocas',
                    to='contabilidad.comprobantecontable')),
                ('cuenta', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='operaciones_reciprocas',
                    to='presupuestal.catalogocontable',
                    verbose_name='Cuenta Fuente')),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='operaciones_reciprocas',
                    to='comun.empresa')),
                ('entidad_reciproca', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='operaciones_con_esta_entidad',
                    to='contabilidad.entidadpublicacgn',
                    verbose_name='Entidad Recíproca')),
                ('regla', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='operaciones',
                    to='contabilidad.reglaeliminacionreciproca',
                    verbose_name='Regla de Eliminación')),
            ],
            options={
                'verbose_name': 'Operación Recíproca',
                'verbose_name_plural': 'Operaciones Recíprocas',
                'db_table': 'contabilidad_operacion_reciproca',
                'ordering': ['periodo', 'regla__codigo_regla'],
            },
        ),
        migrations.AddIndex(
            model_name='operacionreciproca',
            index=models.Index(fields=['empresa', 'periodo'], name='contabilida_empresa_recip_idx'),
        ),
        migrations.AddIndex(
            model_name='operacionreciproca',
            index=models.Index(fields=['entidad_reciproca'], name='contabilida_entidad_recip_idx'),
        ),

        # ━━━ DeudorMorosoBDME ━━━
        migrations.CreateModel(
            name='DeudorMorosoBDME',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('condicion', models.CharField(
                    choices=[('NATURAL', 'Persona Natural'), ('JURIDICA', 'Persona Jurídica')],
                    max_length=10, verbose_name='Condición del Deudor')),
                ('naturaleza', models.CharField(
                    choices=[('PUBLICA', 'Pública'), ('PRIVADA', 'Privada')],
                    max_length=10, verbose_name='Naturaleza del Deudor')),
                ('tipo_identificacion', models.CharField(
                    choices=[('CC', 'Cédula de Ciudadanía'), ('NIT', 'NIT'),
                             ('CE', 'Cédula de Extranjería'), ('TI', 'Tarjeta de Identidad'),
                             ('PA', 'Pasaporte'), ('NUIP', 'NUIP')],
                    max_length=5, verbose_name='Tipo Identificación')),
                ('numero_identificacion', models.CharField(max_length=20, verbose_name='Número Identificación')),
                ('nombre_razon_social', models.CharField(max_length=200, verbose_name='Nombre / Razón Social')),
                ('numero_obligacion', models.CharField(max_length=50, verbose_name='Número de la Obligación')),
                ('valor_obligacion', models.DecimalField(
                    decimal_places=2, max_digits=18,
                    validators=[django.core.validators.MinValueValidator(Decimal('0.01'))],
                    verbose_name='Valor de la Obligación')),
                ('estado_deuda', models.CharField(
                    choices=[('VIGENTE', 'Vigente'), ('EN_ACUERDO', 'En Acuerdo de Pago'),
                             ('ACUERDO_INCUMPLIDO', 'Acuerdo Incumplido'),
                             ('RETIRADO', 'Retirado (pagó o suscribió acuerdo)')],
                    default='VIGENTE', max_length=20, verbose_name='Estado de la Deuda')),
                ('fecha_vencimiento', models.DateField(verbose_name='Fecha de Vencimiento')),
                ('fecha_corte', models.DateField(verbose_name='Fecha de Corte')),
                ('fecha_reporte', models.DateField(blank=True, null=True, verbose_name='Fecha de Reporte')),
                ('reportado_chip', models.BooleanField(default=False, verbose_name='¿Reportado a CHIP?')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('beneficiario', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='registros_bdme',
                    to='beneficiarios.beneficiario')),
                ('cuenta_por_cobrar', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='registros_bdme',
                    to='contabilidad.cuentaporcobrar')),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='deudores_morosos_bdme',
                    to='comun.empresa')),
            ],
            options={
                'verbose_name': 'Deudor Moroso BDME',
                'verbose_name_plural': 'Deudores Morosos BDME',
                'db_table': 'contabilidad_deudor_moroso_bdme',
                'ordering': ['-fecha_corte', 'nombre_razon_social'],
                'unique_together': {('empresa', 'numero_identificacion', 'numero_obligacion', 'fecha_corte')},
            },
        ),
        migrations.AddIndex(
            model_name='deudormorosobdme',
            index=models.Index(fields=['empresa', 'fecha_corte'], name='contabilida_bdme_empresa_idx'),
        ),
        migrations.AddIndex(
            model_name='deudormorosobdme',
            index=models.Index(fields=['estado_deuda'], name='contabilida_bdme_estado_idx'),
        ),
        migrations.AddIndex(
            model_name='deudormorosobdme',
            index=models.Index(fields=['numero_identificacion'], name='contabilida_bdme_numid_idx'),
        ),

        # ━━━ AcuerdoPagoBDME ━━━
        migrations.CreateModel(
            name='AcuerdoPagoBDME',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('numero_acuerdo', models.CharField(max_length=50, verbose_name='Número del Acuerdo')),
                ('fecha_suscripcion', models.DateField(verbose_name='Fecha de Suscripción')),
                ('valor_acuerdo', models.DecimalField(decimal_places=2, max_digits=18, verbose_name='Valor del Acuerdo')),
                ('numero_cuotas', models.PositiveIntegerField(default=1, verbose_name='Número de Cuotas')),
                ('cumplido', models.BooleanField(default=False, verbose_name='¿Cumplido?')),
                ('fecha_incumplimiento', models.DateField(blank=True, null=True, verbose_name='Fecha de Incumplimiento')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('deudor', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='acuerdos_pago',
                    to='contabilidad.deudormorosobdme')),
            ],
            options={
                'verbose_name': 'Acuerdo de Pago BDME',
                'verbose_name_plural': 'Acuerdos de Pago BDME',
                'db_table': 'contabilidad_acuerdo_pago_bdme',
                'ordering': ['-fecha_suscripcion'],
            },
        ),

        # ━━━ PreguntaECIC ━━━
        migrations.CreateModel(
            name='PreguntaECIC',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('codigo', models.CharField(max_length=10, unique=True, verbose_name='Código')),
                ('texto', models.TextField(verbose_name='Texto de la Pregunta')),
                ('categoria', models.CharField(
                    choices=[('POLITICAS', 'Políticas Contables'),
                             ('PROCESO', 'Etapas del Proceso Contable'),
                             ('RENDICION', 'Rendición de Cuentas e Información'),
                             ('RIESGO', 'Gestión del Riesgo Contable')],
                    max_length=20, verbose_name='Categoría')),
                ('orden', models.PositiveIntegerField(default=0, verbose_name='Orden de presentación')),
                ('peso_existencia', models.DecimalField(
                    decimal_places=2, default=Decimal('30.00'), max_digits=5,
                    verbose_name='Peso Existencia (%)')),
                ('peso_efectividad', models.DecimalField(
                    decimal_places=2, default=Decimal('70.00'), max_digits=5,
                    verbose_name='Peso Efectividad (%)')),
                ('activa', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Pregunta ECIC',
                'verbose_name_plural': 'Preguntas ECIC',
                'db_table': 'contabilidad_pregunta_ecic',
                'ordering': ['orden', 'codigo'],
            },
        ),

        # ━━━ EvaluacionECIC ━━━
        migrations.CreateModel(
            name='EvaluacionECIC',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('vigencia', models.PositiveIntegerField(verbose_name='Vigencia')),
                ('fortalezas', models.TextField(blank=True, verbose_name='Fortalezas')),
                ('debilidades', models.TextField(blank=True, verbose_name='Debilidades')),
                ('avances', models.TextField(blank=True, verbose_name='Avances y Mejoras')),
                ('recomendaciones', models.TextField(blank=True, verbose_name='Recomendaciones')),
                ('calificacion_total', models.DecimalField(
                    decimal_places=2, default=Decimal('0.00'), max_digits=5,
                    validators=[django.core.validators.MinValueValidator(0),
                                django.core.validators.MaxValueValidator(5)],
                    verbose_name='Calificación Total')),
                ('fecha_evaluacion', models.DateField(blank=True, null=True, verbose_name='Fecha de Evaluación')),
                ('reportado_chip', models.BooleanField(default=False, verbose_name='¿Reportado a CHIP?')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='evaluaciones_ecic',
                    to='comun.empresa')),
            ],
            options={
                'verbose_name': 'Evaluación ECIC',
                'verbose_name_plural': 'Evaluaciones ECIC',
                'db_table': 'contabilidad_evaluacion_ecic',
                'ordering': ['-vigencia'],
                'unique_together': {('empresa', 'vigencia')},
            },
        ),

        # ━━━ RespuestaECIC ━━━
        migrations.CreateModel(
            name='RespuestaECIC',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('respuesta_existencia', models.CharField(
                    choices=[('SI', 'Sí'), ('PARCIALMENTE', 'Parcialmente'), ('NO', 'No')],
                    max_length=15, verbose_name='Existencia del Control')),
                ('respuesta_efectividad', models.CharField(
                    choices=[('SI', 'Sí'), ('PARCIALMENTE', 'Parcialmente'), ('NO', 'No')],
                    max_length=15, verbose_name='Efectividad del Control')),
                ('puntaje_existencia', models.DecimalField(
                    decimal_places=2, default=Decimal('0.00'), max_digits=5,
                    verbose_name='Puntaje Existencia')),
                ('puntaje_efectividad', models.DecimalField(
                    decimal_places=2, default=Decimal('0.00'), max_digits=5,
                    verbose_name='Puntaje Efectividad')),
                ('puntaje_total', models.DecimalField(
                    decimal_places=2, default=Decimal('0.00'), max_digits=5,
                    verbose_name='Puntaje Total')),
                ('observaciones', models.TextField(blank=True, verbose_name='Observaciones')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('evaluacion', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='respuestas',
                    to='contabilidad.evaluacionecic')),
                ('pregunta', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='respuestas',
                    to='contabilidad.preguntaecic')),
            ],
            options={
                'verbose_name': 'Respuesta ECIC',
                'verbose_name_plural': 'Respuestas ECIC',
                'db_table': 'contabilidad_respuesta_ecic',
                'ordering': ['pregunta__orden'],
                'unique_together': {('evaluacion', 'pregunta')},
            },
        ),

        # ━━━ ReporteGenerado ━━━
        migrations.CreateModel(
            name='ReporteGenerado',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('plataforma', models.CharField(
                    choices=[('CHIP_ICPC', 'CHIP — ICPC'), ('CHIP_BDME', 'CHIP — BDME'),
                             ('CHIP_ECIC', 'CHIP — ECIC'), ('CHIP_CUIPO', 'CHIP — CUIPO'),
                             ('SIA', 'SIA Contralorías'),
                             ('SUI_ANUAL', 'SUI — Anual XBRL'), ('SUI_IFE', 'SUI — IFE'),
                             ('SUI_FC', 'SUI — Formularios FC'),
                             ('WEB', 'Publicación Web')],
                    max_length=20, verbose_name='Plataforma Destino')),
                ('categoria', models.CharField(max_length=20, verbose_name='Categoría del Reporte')),
                ('periodo', models.CharField(max_length=10, verbose_name='Período')),
                ('estado', models.CharField(
                    choices=[('PENDIENTE', 'Pendiente'), ('GENERADO', 'Generado'),
                             ('ENVIADO', 'Enviado'), ('ACEPTADO', 'Aceptado'),
                             ('RECHAZADO', 'Rechazado'), ('ERROR', 'Error')],
                    default='PENDIENTE', max_length=15, verbose_name='Estado')),
                ('nombre_archivo', models.CharField(blank=True, max_length=200, verbose_name='Nombre del Archivo')),
                ('ruta_archivo', models.CharField(blank=True, max_length=500, verbose_name='Ruta del Archivo')),
                ('formato_archivo', models.CharField(
                    blank=True, max_length=10,
                    choices=[('TXT', 'Texto plano'), ('CSV', 'CSV'),
                             ('XBRL', 'XBRL'), ('PDF', 'PDF'), ('XLSX', 'Excel')],
                    verbose_name='Formato')),
                ('tamano_bytes', models.PositiveIntegerField(default=0, verbose_name='Tamaño (bytes)')),
                ('fecha_generacion', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de Generación')),
                ('fecha_envio', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de Envío')),
                ('observaciones', models.TextField(blank=True, verbose_name='Observaciones')),
                ('errores', models.TextField(blank=True, verbose_name='Errores de Validación')),
                ('generado_por', models.CharField(blank=True, max_length=100, verbose_name='Generado por')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='reportes_contables_generados',
                    to='comun.empresa')),
            ],
            options={
                'verbose_name': 'Reporte Generado',
                'verbose_name_plural': 'Reportes Generados',
                'db_table': 'contabilidad_reporte_generado',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='reportegenerado',
            index=models.Index(fields=['empresa', 'plataforma', 'periodo'], name='contabilida_rep_emp_plat_idx'),
        ),
        migrations.AddIndex(
            model_name='reportegenerado',
            index=models.Index(fields=['estado'], name='contabilida_rep_estado_idx'),
        ),
        migrations.AddIndex(
            model_name='reportegenerado',
            index=models.Index(fields=['fecha_generacion'], name='contabilida_rep_fechagen_idx'),
        ),

        # ━━━ CalendarioReportes ━━━
        migrations.CreateModel(
            name='CalendarioReportes',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('plataforma', models.CharField(max_length=20, verbose_name='Plataforma')),
                ('categoria', models.CharField(max_length=20, verbose_name='Categoría del Reporte')),
                ('periodo', models.CharField(max_length=10, verbose_name='Período')),
                ('fecha_corte', models.DateField(verbose_name='Fecha de Corte')),
                ('fecha_limite', models.DateField(verbose_name='Fecha Límite de Envío')),
                ('completado', models.BooleanField(default=False, verbose_name='¿Completado?')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('empresa', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='calendario_reportes_contables',
                    to='comun.empresa')),
                ('reporte', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='entrada_calendario',
                    to='contabilidad.reportegenerado')),
            ],
            options={
                'verbose_name': 'Calendario de Reportes',
                'verbose_name_plural': 'Calendarios de Reportes',
                'db_table': 'contabilidad_calendario_reportes',
                'ordering': ['fecha_limite'],
                'unique_together': {('empresa', 'plataforma', 'categoria', 'periodo')},
            },
        ),
    ]
