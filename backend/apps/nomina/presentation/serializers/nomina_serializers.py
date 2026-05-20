"""
SERIALIZERS: Nómina y Periodos
Serializers para períodos de nómina y liquidaciones.
Adaptados a la estructura actual de modelos.
"""

from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.nomina import (
    NominaEmpleado,
    PeriodoNomina,
)
from rest_framework import serializers


class NominaEmpleadoListSerializer(serializers.ModelSerializer):
    """Serializer para listar nóminas de empleados (resumen)"""
    empleado_nombre = serializers.CharField(source='empleado.nombre_completo', read_only=True)
    empleado_documento = serializers.CharField(source='empleado.numero_identificacion', read_only=True)
    empleado_codigo = serializers.CharField(source='empleado.codigo', read_only=True)
    cargo = serializers.CharField(source='empleado.cargo', read_only=True)
    
    class Meta:
        model = NominaEmpleado
        fields = [
            'id', 'empleado_id', 'empleado_codigo', 'empleado_nombre', 'empleado_documento',
            'cargo', 'salario_base', 'dias_trabajados',
            'total_devengados', 'total_deducciones', 'neto_pagar',
            'estado', 'fecha_calculo',
        ]


class NominaEmpleadoDetailSerializer(serializers.ModelSerializer):
    """Serializer para detalle completo de nómina de empleado"""
    empleado_nombre = serializers.CharField(source='empleado.nombre_completo', read_only=True)
    empleado_documento = serializers.CharField(source='empleado.numero_identificacion', read_only=True)
    empleado_codigo = serializers.CharField(source='empleado.codigo', read_only=True)
    cargo = serializers.CharField(source='empleado.cargo', read_only=True)
    area = serializers.CharField(source='empleado.area', read_only=True)
    tipo_contrato = serializers.CharField(source='empleado.tipo_contrato', read_only=True)
    tipo_salario = serializers.CharField(source='empleado.tipo_salario', read_only=True)
    
    # Estructurados para presentación
    devengados = serializers.SerializerMethodField()
    deducciones = serializers.SerializerMethodField()
    aportes_patronales = serializers.SerializerMethodField()
    provisiones = serializers.SerializerMethodField()
    resumen = serializers.SerializerMethodField()
    
    class Meta:
        model = NominaEmpleado
        fields = [
            'id', 'periodo_id', 'empleado_id', 'empleado_codigo',
            'empleado_nombre', 'empleado_documento', 'cargo', 'area',
            'tipo_contrato', 'tipo_salario',
            'salario_base', 'dias_trabajados',
            # Totales
            'total_devengados', 'total_deducciones', 'neto_pagar',
            'total_aportes_patronales', 'total_provisiones', 'costo_total_empleado',
            # IBCs
            'ibc_salud', 'ibc_pension', 'ibc_arl', 'ibc_parafiscales',
            # Desglosados
            'devengados', 'deducciones', 'aportes_patronales', 'provisiones', 'resumen',
            # Estado
            'estado', 'fecha_calculo', 'fecha_pago',
            'notas', 'created_at', 'updated_at',
        ]
    
    def get_devengados(self, obj):
        """Retorna estructura de devengados para presentación"""
        return {
            'sueldo': m2(obj.sueldo),
            'auxilio_transporte': m2(obj.auxilio_transporte),
            'auxilio_alimentacion': m2(obj.auxilio_alimentacion),
            'horas_extras': {
                'diurnas': m2(obj.horas_extras_diurnas),
                'nocturnas': m2(obj.horas_extras_nocturnas),
                'diurnas_festivas': m2(obj.horas_extras_diurnas_festivas),
                'nocturnas_festivas': m2(obj.horas_extras_nocturnas_festivas),
            },
            'recargos': {
                'nocturno': m2(obj.recargo_nocturno),
                'nocturno_festivo': m2(obj.recargo_nocturno_festivo),
                'dominical_festivo': m2(obj.recargo_dominical_festivo),
            },
            'bonificaciones': m2(obj.bonificaciones),
            'comisiones': m2(obj.comisiones),
            'viaticos': m2(obj.viaticos),
            'otros': m2(obj.otros_devengados),
            'incapacidades': m2(obj.incapacidades),
            'licencias_remuneradas': m2(obj.licencias_remuneradas),
            'vacaciones': m2(obj.vacaciones),
            'primas': {
                'servicios': m2(obj.prima_servicios),
                'navidad': m2(obj.prima_navidad),
                'tecnica': m2(obj.prima_tecnica),
                'vacaciones': m2(obj.prima_vacaciones),
            },
            'total': m2(obj.total_devengados),
        }
    
    def get_deducciones(self, obj):
        """Retorna estructura de deducciones para presentación"""
        return {
            'salud': m2(obj.deduccion_salud),
            'pension': m2(obj.deduccion_pension),
            'fsp_solidaridad': m2(obj.deduccion_fsp_solidaridad),
            'fsp_subsistencia': m2(obj.deduccion_fsp_subsistencia),
            'retencion_fuente': m2(obj.retencion_fuente),
            'aporte_voluntario_pension': m2(obj.aporte_voluntario_pension),
            'aporte_afc': m2(obj.aporte_afc),
            'libranzas': m2(obj.libranzas),
            'prestamos': m2(obj.prestamos),
            'anticipos': m2(obj.anticipos),
            'embargos': m2(obj.embargos),
            'sindicato': m2(obj.sindicato),
            'cooperativa': m2(obj.cooperativa),
            'fondo_empleados': m2(obj.fondo_empleados),
            'otros': m2(obj.otros_descuentos),
            'total': m2(obj.total_deducciones),
        }
    
    def get_aportes_patronales(self, obj):
        """Retorna estructura de aportes patronales"""
        return {
            'salud': m2(obj.aporte_salud_patronal),
            'pension': m2(obj.aporte_pension_patronal),
            'arl': m2(obj.aporte_arl),
            'caja_compensacion': m2(obj.aporte_caja_compensacion),
            'icbf': m2(obj.aporte_icbf),
            'sena': m2(obj.aporte_sena),
            'total': m2(obj.total_aportes_patronales),
        }
    
    def get_provisiones(self, obj):
        """Retorna estructura de provisiones"""
        return {
            'cesantias': m2(obj.provision_cesantias),
            'intereses_cesantias': m2(obj.provision_intereses_cesantias),
            'prima_servicios': m2(obj.provision_prima_servicios),
            'vacaciones': m2(obj.provision_vacaciones),
            'prima_navidad': m2(obj.provision_prima_navidad),
            'total': m2(obj.total_provisiones),
        }
    
    def get_resumen(self, obj):
        """Retorna resumen general"""
        return {
            'total_devengados': m2(obj.total_devengados),
            'total_deducciones': m2(obj.total_deducciones),
            'neto_pagar': m2(obj.neto_pagar),
            'total_aportes_patronales': m2(obj.total_aportes_patronales),
            'total_provisiones': m2(obj.total_provisiones),
            'costo_total_empleado': m2(obj.costo_total_empleado),
        }


class PeriodoNominaListSerializer(serializers.ModelSerializer):
    """Serializer para listar períodos de nómina"""
    total_empleados  = serializers.IntegerField(read_only=True, default=0)
    total_devengados = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True, default=0)
    total_deducciones= serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True, default=0)
    total_neto_pagar = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True, default=0)

    rp_global_info   = serializers.SerializerMethodField()
    op_nomina_info   = serializers.SerializerMethodField()
    pp_nomina_info   = serializers.SerializerMethodField()

    class Meta:
        model = PeriodoNomina
        fields = [
            'id', 'codigo', 'notas', 'tipo_periodo', 'anio', 'mes',
            'fecha_inicio', 'fecha_fin', 'fecha_pago',
            'estado', 'total_empleados', 'total_devengados',
            'total_deducciones', 'total_neto_pagar',
            # Documentos presupuestales (nuevo modelo global)
            'rp_global_id', 'rp_global_info',
            'op_nomina_id', 'op_nomina_info',
            'pp_nomina_id', 'pp_nomina_info',
            'created_at', 'updated_at',
        ]

    def _doc_resumen(self, doc, numero_field: str, valor_field: str):
        if not doc:
            return None
        return {
            'id':     doc.id,
            'numero': getattr(doc, numero_field, str(doc.id)),
            'estado': doc.estado,
            'valor':  m2(getattr(doc, valor_field, 0) or 0),
        }

    def get_rp_global_info(self, obj):
        return self._doc_resumen(
            getattr(obj, 'rp_global', None),
            'numero_rp', 'valor_contrato',
        )

    def get_op_nomina_info(self, obj):
        return self._doc_resumen(
            getattr(obj, 'op_nomina', None),
            'numero_op', 'valor_total',
        )

    def get_pp_nomina_info(self, obj):
        return self._doc_resumen(
            getattr(obj, 'pp_nomina', None),
            'numero_pp', 'valor_pagado',
        )


class PeriodoNominaDetailSerializer(serializers.ModelSerializer):
    """Serializer para detalle de período de nómina"""
    nominas          = NominaEmpleadoListSerializer(many=True, read_only=True)
    resumen          = serializers.SerializerMethodField()
    rp_global_info   = serializers.SerializerMethodField()
    op_nomina_info   = serializers.SerializerMethodField()
    pp_nomina_info   = serializers.SerializerMethodField()

    class Meta:
        model = PeriodoNomina
        fields = [
            'id', 'empresa_id', 'codigo', 'notas', 'tipo_periodo',
            'anio', 'mes', 'fecha_inicio', 'fecha_fin', 'fecha_pago',
            'estado', 'resumen', 'nominas',
            # Fechas de documentos
            'fecha_expedicion_documentos', 'fecha_op', 'fecha_pp',
            # Números manuales de referencia
            'numero_rp_nomina', 'numero_op_nomina',
            # Documentos presupuestales vinculados (nuevo modelo global)
            'rp_global_id', 'rp_global_info',
            'op_nomina_id', 'op_nomina_info',
            'pp_nomina_id', 'pp_nomina_info',
            'created_at', 'updated_at',
        ]

    def get_resumen(self, obj):
        """Calcula resumen del período"""
        nominas = obj.nominas.all()
        return {
            'total_empleados':       nominas.count(),
            'total_devengados':      m2(sum(n.total_devengados        for n in nominas)),
            'total_deducciones':     m2(sum(n.total_deducciones       for n in nominas)),
            'total_neto':            m2(sum(n.neto_pagar              for n in nominas)),
            'total_aportes_patronales': m2(sum(n.total_aportes_patronales for n in nominas)),
            'total_provisiones':     m2(sum(n.total_provisiones       for n in nominas)),
            'costo_total':           m2(sum(n.costo_total_empleado    for n in nominas)),
        }

    def _doc_resumen(self, doc, numero_field: str, valor_field: str):
        if not doc:
            return None
        return {
            'id':     doc.id,
            'numero': getattr(doc, numero_field, str(doc.id)),
            'estado': doc.estado,
            'valor':  m2(getattr(doc, valor_field, 0) or 0),
        }

    def get_rp_global_info(self, obj):
        return self._doc_resumen(
            getattr(obj, 'rp_global', None),
            'numero_rp', 'valor_contrato',
        )

    def get_op_nomina_info(self, obj):
        return self._doc_resumen(
            getattr(obj, 'op_nomina', None),
            'numero_op', 'valor_total',
        )

    def get_pp_nomina_info(self, obj):
        return self._doc_resumen(
            getattr(obj, 'pp_nomina', None),
            'numero_pp', 'valor_pagado',
        )

class PeriodoNominaCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear períodos de nómina.
    
    Los campos retroactivos (fecha_* y numero_*) son opcionales.
    Si se proporcionan, se usarán al crear los documentos presupuestales
    para coincidir con documentos físicos ya firmados.
    """
    
    class Meta:
        model = PeriodoNomina
        fields = [
            'tipo_periodo', 'anio', 'mes', 'notas',
            'fecha_inicio', 'fecha_fin', 'fecha_pago',
            # Fecha unica de expedicion para documentos presupuestales
            'fecha_expedicion_documentos',
            # Numeros manuales de referencia
            'numero_rp_nomina', 'numero_op_nomina',
        ]
        extra_kwargs = {
            'notas': {'required': False, 'allow_blank': True, 'allow_null': True},
            'fecha_pago': {'required': False, 'allow_null': True},
            # Retroactivos (todos opcionales)
            'fecha_op':  {'required': False, 'allow_null': True},
            'fecha_pp':  {'required': False, 'allow_null': True},
            'numero_rp_nomina':  {'required': False, 'allow_blank': True, 'allow_null': True},
            'numero_op_nomina':  {'required': False, 'allow_blank': True, 'allow_null': True},
        }
    
    def validate(self, data):
        """Valida que no exista un período igual y que el año pertenezca a una vigencia activa."""
        empresa_id = self.context.get('empresa_id')
        anio = data['anio']

        # ─── Validar vigencia fiscal ───────────────────────────────────────────
        # El año del período DEBE corresponder a una VigenciaFiscal existente
        # (en cualquier estado, para permitir retroactivos sobre vigencias cerradas).
        # Esto impide crear períodos para años sin vigencia configurada y, en
        # especial, evita que un fallback al año del sistema (ej. 2026) pase
        # inadvertidamente al backend cuando la vigencia activa es 2025.
        from apps.comun.models import VigenciaFiscal
        vigencia_qs = VigenciaFiscal.objects.filter(empresa_id=empresa_id, anio=anio)
        if not vigencia_qs.exists():
            raise serializers.ValidationError(
                f"No existe una vigencia fiscal para el año {anio} en esta empresa. "
                f"Cree la vigencia en el módulo de Vigencias antes de registrar períodos de nómina."
            )

        # ─── Validar duplicado ────────────────────────────────────────────────
        if PeriodoNomina.objects.filter(
            empresa_id=empresa_id,
            tipo_periodo=data['tipo_periodo'],
            anio=anio,
            mes=data['mes']
        ).exists():
            raise serializers.ValidationError(
                "Ya existe un período de nómina para este año/mes/tipo"
            )
        return data


class CalcularNominaSerializer(serializers.Serializer):
    """Serializer para calcular nómina de un período"""
    empleados_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="Lista de IDs de empleados. Si no se especifica, calcula todos."
    )
    recalcular = serializers.BooleanField(
        default=False,
        help_text="Si es True, recalcula incluso nóminas ya calculadas"
    )


class AprobarNominaSerializer(serializers.Serializer):
    """Serializer para aprobar nóminas"""
    empleados_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="Lista de IDs de empleados. Si no se especifica, aprueba todos."
    )
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )
    fecha_expedicion_op_pp = serializers.DateField(
        required=False,
        allow_null=True,
        help_text="Fecha de expedición para OP y PP (debe ser día hábil colombiano)."
    )
    planilla_pago_diferido = serializers.BooleanField(
        default=False,
        required=False,
        help_text=(
            "Si es True, la planilla PILA se pagará en fecha diferente. "
            "El comprobante se crea en estado LIQUIDADO hasta que el usuario registre el pago."
        )
    )
    fecha_pago_planilla = serializers.DateField(
        required=False,
        allow_null=True,
        help_text="Fecha prevista de pago de la planilla PILA (cuando planilla_pago_diferido=True)."
    )


class PagarNominaSerializer(serializers.Serializer):
    """Serializer para registrar pago de nóminas"""
    fecha_pago = serializers.DateField()
    metodo_pago = serializers.ChoiceField(
        choices=[
            ('transferencia', 'Transferencia Bancaria'),
            ('cheque', 'Cheque'),
            ('efectivo', 'Efectivo'),
        ],
        default='transferencia'
    )
    referencia = serializers.CharField(max_length=100, required=False, allow_blank=True)
    observaciones = serializers.CharField(max_length=500, required=False, allow_blank=True)


class ReporteNominaSerializer(serializers.Serializer):
    """Serializer para generar reportes de nómina"""
    periodo_id = serializers.IntegerField()
    tipo_reporte = serializers.ChoiceField(choices=[
        ('resumen', 'Resumen General'),
        ('detallado', 'Detallado por Empleado'),
        ('devengados', 'Devengados'),
        ('deducciones', 'Deducciones'),
        ('aportes', 'Aportes Patronales'),
        ('provisiones', 'Provisiones'),
        ('banco', 'Archivo Bancario'),
    ])
    formato = serializers.ChoiceField(
        choices=[('pdf', 'PDF'), ('excel', 'Excel'), ('csv', 'CSV')],
        default='pdf'
    )


class CerrarPeriodoSerializer(serializers.Serializer):
    """Serializer para cerrar un período de nómina"""
    confirmar = serializers.BooleanField(default=True)
    observaciones = serializers.CharField(max_length=500, required=False, allow_blank=True)


class ReabrirPeriodoSerializer(serializers.Serializer):
    """Serializer para reabrir un período de nómina cerrado"""
    motivo = serializers.CharField(max_length=500)
    autorizado_por = serializers.CharField(max_length=255)


class PagarPlanillaPILASerializer(serializers.Serializer):
    """Serializer para registrar el pago efectivo de la planilla PILA en fecha diferida."""
    fecha_pago = serializers.DateField(
        help_text="Fecha en que se realizó el pago de la planilla ante el operador PILA."
    )
    numero_planilla = serializers.CharField(
        max_length=30,
        required=False,
        allow_blank=True,
        help_text="Número de referencia de la planilla transmitida al operador PILA."
    )
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
    )


# Alias para compatibilidad
class DetalleDevengadoSerializer(serializers.Serializer):
    """Placeholder - los devengados están en NominaEmpleado"""
    pass


class DetalleDeduccionSerializer(serializers.Serializer):
    """Placeholder - las deducciones están en NominaEmpleado"""
    pass


class ProvisionPrestacionSerializer(serializers.Serializer):
    """Placeholder - las provisiones están en NominaEmpleado"""
    pass
