"""
SERIALIZERS: Empleados
Serializers para la gestión de empleados.
Adaptados a la estructura donde Empleado está vinculado a Beneficiario.
"""

from apps.beneficiarios.models import Beneficiario
from apps.comun.serializers.fields import NaiveDateField
from apps.nomina.infrastructure.models.catalogos import (
    ARL,
    EPS,
    CajaCompensacion,
    FondoCesantias,
    FondoPension,
)
from apps.nomina.infrastructure.models.catalogos import (
    Banco as BancoNomina,
)
from apps.nomina.infrastructure.models.empleados import (
    Empleado,
    EmpleadoDocumento,
    HistoricoCargo,
    HistoricoCentroCostos,
    HistoricoSalario,
)
from rest_framework import serializers


class HistoricoSalarioSerializer(serializers.ModelSerializer):
    """Serializer para histórico de salarios"""
    diferencia = serializers.SerializerMethodField()
    porcentaje_cambio = serializers.SerializerMethodField()
    
    class Meta:
        model = HistoricoSalario
        fields = [
            'id', 'salario_anterior', 'salario_nuevo', 'diferencia',
            'porcentaje_cambio', 'fecha_cambio', 'motivo', 'observaciones',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_diferencia(self, obj):
        return float(obj.salario_nuevo - obj.salario_anterior)
    
    def get_porcentaje_cambio(self, obj):
        if obj.salario_anterior and obj.salario_anterior > 0:
            return float(((obj.salario_nuevo - obj.salario_anterior) / obj.salario_anterior) * 100)
        return 0


class HistoricoCargoSerializer(serializers.ModelSerializer):
    """Serializer para histórico de cargos"""
    
    class Meta:
        model = HistoricoCargo
        fields = [
            'id', 'cargo_anterior', 'cargo_nuevo',
            'fecha_cambio', 'motivo', 'observaciones', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class EmpleadoDocumentoSerializer(serializers.ModelSerializer):
    """Serializer para documentos de empleado"""
    
    class Meta:
        model = EmpleadoDocumento
        fields = [
            'id', 'tipo', 'nombre', 'descripcion',
            'url', 'file_key', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class BeneficiarioNestedSerializer(serializers.ModelSerializer):
    """Serializer anidado para datos de Beneficiario"""
    nombre_completo = serializers.ReadOnlyField()
    fecha_nacimiento = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = Beneficiario
        fields = [
            'id', 'tipo_identificacion', 'numero_identificacion',
            'primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido',
            'nombre_completo', 'genero', 'fecha_nacimiento',
            'email', 'telefono', 'celular', 'direccion',
            'ciudad', 'departamento',
        ]
        read_only_fields = ['id']


class EmpleadoListSerializer(serializers.ModelSerializer):
    """Serializer para listar empleados (resumen)"""
    nombre_completo = serializers.CharField(read_only=True)
    numero_identificacion = serializers.CharField(read_only=True)
    tipo_identificacion = serializers.CharField(read_only=True)
    eps_nombre = serializers.CharField(source='eps.nombre', read_only=True, default=None)
    fondo_pension_nombre = serializers.CharField(source='fondo_pension.nombre', read_only=True, default=None)
    centro_costo_codigo = serializers.CharField(source='centro_costo.codigo', read_only=True, default=None)
    centro_costo_nombre = serializers.CharField(source='centro_costo.nombre', read_only=True, default=None)
    # Datos personales del beneficiario vinculado
    email = serializers.SerializerMethodField()
    telefono = serializers.SerializerMethodField()

    class Meta:
        model = Empleado
        fields = [
            'id', 'codigo', 'tipo_identificacion', 'numero_identificacion',
            'nombre_completo', 'cargo', 'area', 'centro_costo', 'centro_costo_codigo',
            'centro_costo_nombre', 'tipo_asignacion_cc',
            'salario_base', 'fecha_ingreso', 'fecha_retiro', 'estado', 'clase_riesgo_arl',
            'tipo_contrato', 'tipo_salario', 'tipo_cotizante_pila',
            'eps_nombre', 'fondo_pension_nombre',
            'email', 'telefono',
            'subsidio_transporte', 'subsidio_alimentacion',
            'auxilio_conectividad', 'es_salario_integral',
        ]

    def get_email(self, obj):
        if obj.beneficiario:
            return obj.beneficiario.email or None
        return None

    def get_telefono(self, obj):
        if obj.beneficiario:
            return obj.beneficiario.telefono or obj.beneficiario.celular or None
        return None


class EmpleadoDetailSerializer(serializers.ModelSerializer):
    """Serializer para detalle completo de empleado"""
    beneficiario = BeneficiarioNestedSerializer(read_only=True)
    nombre_completo = serializers.CharField(read_only=True)
    numero_identificacion = serializers.CharField(read_only=True)
    tipo_identificacion = serializers.CharField(read_only=True)
    
    eps_nombre = serializers.CharField(source='eps.nombre', read_only=True, default=None)
    fondo_pension_nombre = serializers.CharField(source='fondo_pension.nombre', read_only=True, default=None)
    fondo_cesantias_nombre = serializers.CharField(source='fondo_cesantias.nombre', read_only=True, default=None)
    caja_compensacion_nombre = serializers.CharField(source='caja_compensacion.nombre', read_only=True, default=None)
    arl_nombre = serializers.CharField(source='arl.nombre', read_only=True, default=None)
    banco_nombre = serializers.CharField(source='banco.nombre', read_only=True, default=None)
    centro_costo_codigo = serializers.CharField(source='centro_costo.codigo', read_only=True, default=None)
    centro_costo_nombre = serializers.CharField(source='centro_costo.nombre', read_only=True, default=None)

    historico_salarios = HistoricoSalarioSerializer(source='historial_salarios', many=True, read_only=True)
    historico_cargos = HistoricoCargoSerializer(source='historial_cargos', many=True, read_only=True)
    documentos = EmpleadoDocumentoSerializer(many=True, read_only=True)
    
    tiempo_servicio = serializers.SerializerMethodField()
    
    class Meta:
        model = Empleado
        fields = [
            'id', 'empresa_id', 'codigo', 'beneficiario',
            'tipo_identificacion', 'numero_identificacion', 'nombre_completo',
            # Datos laborales
            'cargo', 'area', 'centro_costo', 'centro_costo_codigo', 'centro_costo_nombre',
            'tipo_asignacion_cc',
            'tipo_contrato', 'tipo_salario', 'fecha_ingreso', 'fecha_retiro',
            # Datos salariales y beneficios
            'salario_base', 'subsidio_transporte', 'subsidio_alimentacion', 'auxilio_conectividad',
            'es_salario_integral', 'alto_riesgo_pension', 'tiene_horas_extras',
            # Afiliaciones
            'eps_id', 'eps_nombre',
            'fondo_pension_id', 'fondo_pension_nombre',
            'fondo_cesantias_id', 'fondo_cesantias_nombre',
            'caja_compensacion_id', 'caja_compensacion_nombre',
            'arl_id', 'arl_nombre',
            'clase_riesgo_arl', 'tipo_cotizante_pila',
            # Datos bancarios
            'banco_id', 'banco_nombre', 'tipo_cuenta', 'numero_cuenta',
            # Estado
            'estado', 'notas',
            # Cálculos
            'tiempo_servicio',
            # Relaciones
            'historico_salarios', 'historico_cargos', 'documentos',
            # Auditoría
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_tiempo_servicio(self, obj):
        from datetime import date
        if not obj.fecha_ingreso:
            return None
        fecha_fin = obj.fecha_retiro or date.today()
        dias = (fecha_fin - obj.fecha_ingreso).days
        anios = dias // 365
        meses = (dias % 365) // 30
        dias_restantes = (dias % 365) % 30
        return {
            'total_dias': dias,
            'anios': anios,
            'meses': meses,
            'dias': dias_restantes,
            'descripcion': f"{anios} años, {meses} meses, {dias_restantes} días"
        }


class EmpleadoCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear empleados"""
    
    # Datos del beneficiario a crear
    tipo_identificacion = serializers.CharField(write_only=True)
    numero_identificacion = serializers.CharField(write_only=True)
    primer_nombre = serializers.CharField(write_only=True)
    segundo_nombre = serializers.CharField(required=False, allow_blank=True, write_only=True)
    primer_apellido = serializers.CharField(write_only=True)
    segundo_apellido = serializers.CharField(required=False, allow_blank=True, write_only=True)
    genero = serializers.CharField(required=False, write_only=True)
    fecha_nacimiento = NaiveDateField(required=False, allow_null=True, write_only=True)
    email = serializers.EmailField(required=False, allow_blank=True, write_only=True)
    telefono = serializers.CharField(required=False, allow_blank=True, write_only=True)
    direccion = serializers.CharField(required=False, allow_blank=True, write_only=True)
    
    class Meta:
        model = Empleado
        fields = [
            # Datos del beneficiario
            'tipo_identificacion', 'numero_identificacion',
            'primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido',
            'genero', 'fecha_nacimiento', 'email', 'telefono', 'direccion',
            # Datos del empleado
            'codigo', 'cargo', 'area', 'centro_costo', 'tipo_asignacion_cc',
            'tipo_contrato', 'tipo_salario', 'fecha_ingreso',
            'salario_base', 'subsidio_transporte', 'subsidio_alimentacion', 'auxilio_conectividad',
            'eps_id', 'fondo_pension_id', 'fondo_cesantias_id', 'caja_compensacion_id',
            'arl_id', 'clase_riesgo_arl', 'tipo_cotizante_pila',
            'banco_id', 'tipo_cuenta', 'numero_cuenta',
            'es_salario_integral', 'alto_riesgo_pension', 'tiene_horas_extras',
            'notas',
        ]
    
    def validate_numero_identificacion(self, value):
        """Valida que el documento sea único"""
        empresa_id = self.context.get('empresa_id')
        if Beneficiario.objects.filter(
            empresa_id=empresa_id,
            numero_identificacion=value
        ).exists():
            raise serializers.ValidationError("Ya existe una persona con este documento")
        return value
    
    def validate_salario_base(self, value):
        """Valida que el salario sea positivo"""
        if value <= 0:
            raise serializers.ValidationError("El salario debe ser mayor a cero")
        return value
    
    def create(self, validated_data):
        """Crea el Beneficiario y el Empleado"""
        from django.db import transaction
        
        empresa_id = self.context.get('empresa_id')
        
        # Extraer datos del beneficiario
        beneficiario_data = {
            'empresa_id': empresa_id,
            'tipo_beneficiario': 'EMPLEADO',
            'tipo_identificacion': validated_data.pop('tipo_identificacion'),
            'numero_identificacion': validated_data.pop('numero_identificacion'),
            'primer_nombre': validated_data.pop('primer_nombre'),
            'segundo_nombre': validated_data.pop('segundo_nombre', ''),
            'primer_apellido': validated_data.pop('primer_apellido'),
            'segundo_apellido': validated_data.pop('segundo_apellido', ''),
            'genero': validated_data.pop('genero', 'M'),
            'fecha_nacimiento': validated_data.pop('fecha_nacimiento', None),
            'email': validated_data.pop('email', ''),
            'telefono': validated_data.pop('telefono', ''),
            'direccion': validated_data.pop('direccion', ''),
        }
        
        with transaction.atomic():
            # Crear beneficiario
            beneficiario = Beneficiario.objects.create(**beneficiario_data)
            
            # Crear empleado
            empleado = Empleado.objects.create(
                empresa_id=empresa_id,
                beneficiario=beneficiario,
                **validated_data
            )
        
        return empleado


class EmpleadoUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualizar empleados.
    Permite editar tanto los campos laborales del Empleado como los datos
    personales almacenados en el Beneficiario relacionado.
    """

    # ── Datos personales del Beneficiario ──────────────────────────────
    fecha_nacimiento = NaiveDateField(required=False, allow_null=True)
    primer_nombre = serializers.CharField(required=False, allow_blank=True)
    segundo_nombre = serializers.CharField(required=False, allow_blank=True)
    primer_apellido = serializers.CharField(required=False, allow_blank=True)
    segundo_apellido = serializers.CharField(required=False, allow_blank=True)
    genero = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)
    telefono = serializers.CharField(required=False, allow_blank=True)
    direccion = serializers.CharField(required=False, allow_blank=True)
    ciudad = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    # ── Datos laborales del Empleado (fecha) ────────────────────────────
    fecha_ingreso = NaiveDateField(required=False, allow_null=True)

    # ── Entidades de seguridad social y bancaria (PrimaryKeyRelatedField explícito)
    # DRF infiere los campos _id de FK como ReadOnly si solo se listan en Meta.fields.
    # Se deben declarar explícitamente con source=<nombre_fk> para que sean escribibles.
    eps_id = serializers.PrimaryKeyRelatedField(
        queryset=EPS.objects.all(), source='eps', required=False, allow_null=True
    )
    fondo_pension_id = serializers.PrimaryKeyRelatedField(
        queryset=FondoPension.objects.all(), source='fondo_pension', required=False, allow_null=True
    )
    fondo_cesantias_id = serializers.PrimaryKeyRelatedField(
        queryset=FondoCesantias.objects.all(), source='fondo_cesantias', required=False, allow_null=True
    )
    caja_compensacion_id = serializers.PrimaryKeyRelatedField(
        queryset=CajaCompensacion.objects.all(), source='caja_compensacion', required=False, allow_null=True
    )
    arl_id = serializers.PrimaryKeyRelatedField(
        queryset=ARL.objects.all(), source='arl', required=False, allow_null=True
    )
    banco_id = serializers.PrimaryKeyRelatedField(
        queryset=BancoNomina.objects.all(), source='banco', required=False, allow_null=True
    )

    # ── Centro de costo (resolución por código) ────────────────────────
    centro_costo_codigo = serializers.CharField(
        required=False, allow_null=True, allow_blank=True,
        write_only=True
    )

    class Meta:
        model = Empleado
        fields = [
            # Datos personales (beneficiario)
            'primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido',
            'genero', 'fecha_nacimiento', 'email', 'telefono', 'direccion', 'ciudad',
            # Datos laborales (empleado)
            'codigo', 'cargo', 'area', 'centro_costo', 'centro_costo_codigo', 'tipo_asignacion_cc',
            'tipo_contrato', 'tipo_salario', 'fecha_ingreso',
            'salario_base', 'subsidio_transporte', 'subsidio_alimentacion', 'auxilio_conectividad',
            'eps_id', 'fondo_pension_id', 'fondo_cesantias_id', 'caja_compensacion_id',
            'arl_id', 'clase_riesgo_arl', 'tipo_cotizante_pila',
            'banco_id', 'tipo_cuenta', 'numero_cuenta',
            'es_salario_integral', 'alto_riesgo_pension', 'tiene_horas_extras',
            'estado', 'notas',
        ]
        extra_kwargs = {
            'centro_costo': {'required': False, 'allow_null': True}
        }

    def validate_centro_costo_codigo(self, value):
        """
        Valida que el código de centro de costos sea válido y existe.
        Permite valores nulos o vacíos para empresas que no son EICE.
        Retorna el objeto CentroCostoModel para asignarlo directamente a la FK.
        """
        if not value or value.strip() == '':
            return None

        from apps.centros_costos.infrastructure.models import CentroCostoModel
        try:
            return CentroCostoModel.objects.get(codigo=value, activo=True)
        except CentroCostoModel.DoesNotExist:
            raise serializers.ValidationError(
                f"No existe un centro de costos activo con código '{value}'"
            )

    # Campos personales que pertenecen al Beneficiario (no al modelo Empleado)
    _BENEFICIARIO_FIELDS = [
        'fecha_nacimiento', 'primer_nombre', 'segundo_nombre',
        'primer_apellido', 'segundo_apellido', 'genero',
        'email', 'telefono', 'direccion', 'ciudad',
    ]

    def update(self, instance, validated_data):
        from django.db import transaction

        # Extraer campos del Beneficiario del validated_data
        beneficiario_data = {}
        for field in self._BENEFICIARIO_FIELDS:
            if field in validated_data:
                beneficiario_data[field] = validated_data.pop(field)

        # Resolver centro_costo_codigo → objeto FK (ya fue validado y convertido)
        centro_costo_obj = validated_data.pop('centro_costo_codigo', None)
        if centro_costo_obj is not None:
            validated_data['centro_costo'] = centro_costo_obj

        with transaction.atomic():
            # Actualizar datos personales en el Beneficiario relacionado
            if beneficiario_data and instance.beneficiario_id:
                beneficiario = instance.beneficiario
                changed = []
                for attr, value in beneficiario_data.items():
                    setattr(beneficiario, attr, value)
                    changed.append(attr)
                beneficiario.save(update_fields=changed)

            # Actualizar campos del Empleado
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()

        return instance


class CambioSalarioSerializer(serializers.Serializer):
    """Serializer para cambios de salario"""
    nuevo_salario = serializers.DecimalField(max_digits=14, decimal_places=2)
    fecha_efectiva = NaiveDateField()
    motivo = serializers.CharField(max_length=255)
    
    def validate_nuevo_salario(self, value):
        if value <= 0:
            raise serializers.ValidationError("El salario debe ser mayor a cero")
        return value


class CambioCargoSerializer(serializers.Serializer):
    """Serializer para cambios de cargo"""
    nuevo_cargo = serializers.CharField(max_length=100)
    nueva_area = serializers.CharField(max_length=100, required=False, allow_blank=True)
    fecha_efectiva = NaiveDateField()
    motivo = serializers.CharField(max_length=255, required=False, allow_blank=True)


class RetiroEmpleadoSerializer(serializers.Serializer):
    """Serializer para retiro de empleados"""
    fecha_retiro = NaiveDateField()
    tipo_retiro = serializers.ChoiceField(choices=[
        ('renuncia', 'Renuncia'),
        ('despido_justa_causa', 'Despido con justa causa'),
        ('despido_sin_justa_causa', 'Despido sin justa causa'),
        ('terminacion_contrato', 'Terminación de contrato'),
        ('pension', 'Pensión'),
        ('fallecimiento', 'Fallecimiento'),
        ('otro', 'Otro'),
    ])
    motivo = serializers.CharField(max_length=500, required=False, allow_blank=True)


# Alias para compatibilidad con imports anteriores
class PersonaACargoSerializer(serializers.Serializer):
    """Placeholder para personas a cargo - TODO: implementar si se necesita"""
    pass


class DatosPersonalesSerializer(serializers.Serializer):
    """Placeholder - los datos personales vienen de Beneficiario"""
    pass


class InformacionContractualSerializer(serializers.Serializer):
    """Placeholder - info contractual está en Empleado"""
    pass


class InformacionSeguridadSocialSerializer(serializers.Serializer):
    """Placeholder - info seguridad social está en Empleado"""
    pass


class InformacionBancariaSerializer(serializers.Serializer):
    """Placeholder - info bancaria está en Empleado"""
    pass


class BeneficiarioDisponibleSerializer(serializers.ModelSerializer):
    """
    Serializer para listar beneficiarios tipo=EMPLEADO
    que aún no tienen un registro en nomina_empleados.
    Usado en el endpoint GET /nomina/empleados/disponibles/
    """
    nombre_completo = serializers.ReadOnlyField()

    class Meta:
        model = Beneficiario
        fields = [
            'id',
            'tipo_identificacion',
            'numero_identificacion',
            'primer_nombre',
            'segundo_nombre',
            'primer_apellido',
            'segundo_apellido',
            'nombre_completo',
            'email',
            'telefono',
            'celular',
            'cargo',
        ]


class EmpleadoVincularSerializer(serializers.Serializer):
    """
    Serializer para vincular un Beneficiario existente a nómina.
    Recibe beneficiario_id + datos laborales; NO crea un nuevo Beneficiario.
    Usado en el endpoint POST /nomina/empleados/vincular/
    """
    # Referencia al beneficiario existente
    beneficiario_id = serializers.IntegerField()

    # Datos laborales obligatorios
    codigo = serializers.CharField(max_length=20)
    cargo = serializers.CharField(max_length=255)
    fecha_ingreso = NaiveDateField()
    salario_base = serializers.DecimalField(max_digits=14, decimal_places=2)
    tipo_contrato = serializers.ChoiceField(
        choices=[c[0] for c in Empleado.TipoContrato.choices]
    )
    tipo_salario = serializers.ChoiceField(
        choices=[c[0] for c in Empleado.TipoSalario.choices]
    )
    clase_riesgo_arl = serializers.ChoiceField(
        choices=[c[0] for c in Empleado.ClaseRiesgoARL.choices]
    )

    # Datos laborales opcionales
    area = serializers.CharField(max_length=100, required=False, allow_blank=True)
    centro_costo = serializers.IntegerField(required=False, allow_null=True)
    centro_costo_codigo = serializers.CharField(
        required=False, allow_null=True, allow_blank=True,
        write_only=True
    )
    subsidio_transporte = serializers.BooleanField(default=False)
    subsidio_alimentacion = serializers.BooleanField(default=False)
    auxilio_conectividad = serializers.BooleanField(default=False)
    es_salario_integral = serializers.BooleanField(default=False)
    alto_riesgo_pension = serializers.BooleanField(default=False)

    # Seguridad social
    # Para pasantes/practicantes solo ARL es obligatoria (PILA tipo K).
    # Para empleados regulares todas son obligatorias.
    eps_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    fondo_pension_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    fondo_cesantias_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    caja_compensacion_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    arl_id = serializers.IntegerField()

    # Datos bancarios (opcionales)
    banco_id = serializers.IntegerField(required=False, allow_null=True)
    tipo_cuenta = serializers.ChoiceField(
        choices=['ahorros', 'corriente'],
        required=False, allow_null=True,
    )
    numero_cuenta = serializers.CharField(max_length=30, required=False, allow_blank=True)

    notas = serializers.CharField(required=False, allow_blank=True)

    def validate_salario_base(self, value):
        if value <= 0:
            raise serializers.ValidationError("El salario debe ser mayor a cero")
        return value

    def validate(self, data):
        empresa_id = self.context.get('empresa_id')
        beneficiario_id = data.get('beneficiario_id')

        # Verificar que el beneficiario existe, pertenece a la empresa y es tipo EMPLEADO o APRENDIZ
        try:
            beneficiario = Beneficiario.objects.get(
                id=beneficiario_id,
                empresa_id=empresa_id,
                tipo_beneficiario__in=['EMPLEADO', 'APRENDIZ'],
            )
        except Beneficiario.DoesNotExist:
            raise serializers.ValidationError(
                {'beneficiario_id': 'Beneficiario no encontrado o no es de tipo Empleado/Aprendiz'}
            )

        # Guardar beneficiario para uso en create() — ANTES de cualquier return temprano
        data['_beneficiario'] = beneficiario

        # Verificar que NO está ya vinculado a nómina
        if Empleado.objects.filter(beneficiario_id=beneficiario_id).exists():
            raise serializers.ValidationError(
                {'beneficiario_id': f'{beneficiario.nombre_completo} ya está registrado en nómina'}
            )

        # Verificar código único dentro de la empresa
        if Empleado.objects.filter(empresa_id=empresa_id, codigo=data.get('codigo')).exists():
            raise serializers.ValidationError(
                {'codigo': 'Ya existe un empleado con este código en la empresa'}
            )

        # ── Validar afiliaciones de seguridad social ──────────────────────────
        es_pasante = data.get('tipo_contrato') == 'pasante'

        # Para pasantes: solo ARL es obligatoria (PILA tipo K — solo aporta ARL sobre IBC=SMLMV)
        # Para empleados regulares: las 5 entidades son obligatorias
        if es_pasante:
            _campos_ss = [
                ('arl_id', ARL, 'ARL (Administradora de Riesgos Laborales)'),
            ]
        else:
            # Validar que los 4 campos opcionales estén presentes para empleados regulares
            for campo_requerido, nombre_legible in [
                ('eps_id', 'EPS'),
                ('fondo_pension_id', 'Fondo de pensiones'),
                ('fondo_cesantias_id', 'Fondo de cesantías'),
                ('caja_compensacion_id', 'Caja de compensación'),
            ]:
                if not data.get(campo_requerido):
                    raise serializers.ValidationError(
                        {campo_requerido: f'{nombre_legible} es obligatorio para empleados regulares'}
                    )
            _campos_ss = [
                ('eps_id',              EPS,              'EPS'),
                ('fondo_pension_id',    FondoPension,     'fondo de pensiones (AFP)'),
                ('fondo_cesantias_id',  FondoCesantias,   'fondo de cesantías'),
                ('caja_compensacion_id', CajaCompensacion, 'caja de compensación familiar'),
                ('arl_id',             ARL,              'ARL (Administradora de Riesgos Laborales)'),
            ]
        for campo, modelo_ss, nombre_display in _campos_ss:
            entity_id = data.get(campo)
            if not modelo_ss.objects.filter(id=entity_id).exists():
                raise serializers.ValidationError(
                    {campo: f'El {nombre_display} seleccionado (ID {entity_id}) no existe en el catálogo'}
                )

        # ── Validar SMLMV y subsidio de transporte ──────────────────────────────
        # IMPORTANTE: los parámetros se buscan por el año de la VIGENCIA ACTIVA,
        # NO por el año de fecha_ingreso. La fecha de ingreso es histórica (un
        # empleado puede llevar desde 1997 en la entidad) y no debe condicionar
        # qué parámetros legales usar para validar el salario actual.
        from apps.comun.utils.empresa_context import get_vigencia_activa
        from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
        fecha_ingreso = data.get('fecha_ingreso')
        salario_base = data.get('salario_base')
        smlmv_actual = None

        if fecha_ingreso and salario_base:
            # Determinar el año de referencia: vigencia activa del request → vigencia ABIERTA.
            # NUNCA usar date.today().year como fallback.
            request = self.context.get('request')
            anio_ref = get_vigencia_activa(request) if request else None

            # Buscar parámetros del año de referencia para la empresa del request
            empresa = None
            if request and hasattr(request, 'user') and request.user:
                empresa = request.user.empresa
            elif 'empresa_id' in self.context:
                from apps.comun.models import Empresa
                empresa = Empresa.objects.filter(pk=self.context['empresa_id']).first()
            params_anuales = None
            if empresa:
                from apps.comun.models import VigenciaFiscal
                # Si no se pudo determinar vigencia del request, usar vigencia ABIERTA de la empresa
                if anio_ref is None:
                    vigencia_abierta = VigenciaFiscal.objects.filter(
                        empresa=empresa, estado='ABIERTA'
                    ).order_by('-anio').first()
                    anio_ref = vigencia_abierta.anio if vigencia_abierta else None
                if anio_ref is not None:
                    vigencia = VigenciaFiscal.objects.filter(empresa=empresa, anio=anio_ref).first()
                    if vigencia:
                        params_anuales = ParametroNomina.objects.filter(
                            empresa=empresa, vigencia=vigencia
                        ).first()
            if params_anuales is not None:
                smlmv_actual = params_anuales.salario_minimo_mensual
                # Solo validar si el SMLMV está configurado (> 0). Si el admin aún no
                # llenó los valores, no bloqueamos la vinculación.
                # Pasantes no tienen validación de salario mínimo (su apoyo de sostenimiento
                # puede ser inferior al SMLMV según normativa de aprendices).
                if not es_pasante and smlmv_actual and smlmv_actual > 0 and salario_base < smlmv_actual:
                    raise serializers.ValidationError({
                        'salario_base': (
                            f'El salario ${salario_base:,.0f} es inferior al SMLMV vigente '
                            f'({anio_ref}: ${smlmv_actual:,.0f}). '
                            f'Verifique los parámetros en Configuración → Parámetros de Nómina.'
                        )
                    })

        # ── Validar auxilio de transporte vs 2×SMLMV ───────────────────────────
        if data.get('subsidio_transporte') and smlmv_actual is not None and salario_base:
            tope_transporte = smlmv_actual * 2
            if salario_base > tope_transporte:
                raise serializers.ValidationError({
                    'subsidio_transporte': (
                        f'El salario (${salario_base:,.0f}) supera el tope de 2 SMLMV '
                        f'(${tope_transporte:,.0f}). Este empleado no tiene derecho '
                        f'al auxilio de transporte según la normativa laboral colombiana.'
                    )
                })

        # ── Exclusión mutua: auxilio transporte y auxilio conectividad ──────────
        if data.get('subsidio_transporte') and data.get('auxilio_conectividad'):
            raise serializers.ValidationError({
                'auxilio_conectividad': (
                    'El auxilio de transporte y el auxilio de conectividad son mutuamente excluyentes. '
                    'Un empleado presencial recibe auxilio de transporte; '
                    'un teletrabajador recibe auxilio de conectividad.'
                )
            })

        # Resolver centro_costo_codigo -> objeto CentroCostoModel
        # IMPORTANTE: el centro_costo en nómina SOLO aplica a empresas EICE.
        # Para entidades PÚBLICAS (tipo='PUBLICA') el campo debe quedar en NULL
        # (ver Empleado.help_text: "Solo para EICE").
        # El frontend puede enviar 'ADM' para PUBLICA (lo muestra el selector),
        # pero debemos ignorarlo en lugar de intentar buscarlo en CentroCostoModel
        # donde tipo_entidad usa valores como 'ALCALDIA'/'PERSONERIA', no 'PUBLICA'.
        centro_costo_codigo = data.get('centro_costo_codigo')

        from apps.centros_costos.infrastructure.models import CentroCostoModel
        from apps.comun.models import Empresa as EmpresaModel

        empresa_es_eice = False
        try:
            empresa_obj = EmpresaModel.objects.get(id=empresa_id)
            empresa_es_eice = empresa_obj.es_eice  # True solo cuando tipo='EICE'
        except EmpresaModel.DoesNotExist:
            pass

        if centro_costo_codigo and str(centro_costo_codigo).strip() and empresa_es_eice:
            # Solo EICE resuelve el CC; el tipo_entidad en CentroCostoModel es siempre 'EICE'
            filtro_cc = {
                'codigo': str(centro_costo_codigo).strip(),
                'activo': True,
                'tipo_entidad': 'EICE',
            }
            try:
                centro = CentroCostoModel.objects.get(**filtro_cc)
                data['centro_costo'] = centro
            except CentroCostoModel.DoesNotExist:
                raise serializers.ValidationError(
                    {'centro_costo_codigo': f"No existe CC activo con código '{centro_costo_codigo}' para EICE"}
                )
            except CentroCostoModel.MultipleObjectsReturned:
                # Fallback defensivo (no debería ocurrir con tipo_entidad='EICE')
                centro = CentroCostoModel.objects.filter(**filtro_cc).order_by('id').first()
                data['centro_costo'] = centro
        else:
            # PUBLICA: el CC no aplica → NULL
            # EICE sin código seleccionado → NULL
            data['centro_costo'] = None

        # Limpiar campos auxiliares que no son columnas del modelo Empleado
        data.pop('centro_costo_codigo', None)

        return data

    def create(self, validated_data):
        from django.db import transaction
        beneficiario = validated_data.pop('_beneficiario')
        validated_data.pop('beneficiario_id')
        empresa_id = self.context.get('empresa_id')

        with transaction.atomic():
            empleado = Empleado.objects.create(
                empresa_id=empresa_id,
                beneficiario=beneficiario,
                **validated_data,
            )

            # Registrar salario y cargo inicial en histórico al vincular
            from apps.nomina.infrastructure.models.empleados import HistoricoCargo, HistoricoSalario
            HistoricoSalario.objects.create(
                empleado=empleado,
                salario_anterior=0,
                salario_nuevo=empleado.salario_base,
                fecha_cambio=empleado.fecha_ingreso,
                motivo='Ingreso',
            )
            HistoricoCargo.objects.create(
                empleado=empleado,
                cargo_anterior='',
                cargo_nuevo=empleado.cargo or '',
                fecha_cambio=empleado.fecha_ingreso,
                motivo='Ingreso',
            )

            # ── Histórico de centro de costos (solo EICE) ───────────────────
            if empleado.centro_costo_id:
                from apps.comun.models import Empresa as EmpresaModelCC
                empresa_cc = EmpresaModelCC.objects.filter(id=empresa_id).first()
                if empresa_cc and empresa_cc.es_eice:
                    HistoricoCentroCostos.objects.create(
                        empleado=empleado,
                        centro_costos_anterior='',
                        centro_costos_nuevo=empleado.centro_costo.codigo,
                        fecha_cambio=empleado.fecha_ingreso,
                        motivo='Ingreso',
                    )

        return empleado
