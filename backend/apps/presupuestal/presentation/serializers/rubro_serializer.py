"""
Serializers para Rubros Presupuestales
Capa de presentación - Transformación de datos entre API y dominio
"""
from rest_framework import serializers
from decimal import Decimal

from ...infrastructure.models.rubro import RubroPresupuestal
from ...domain.value_objects.tipos_presupuestales import (
    TipoCuenta,
    TipoPresupuesto,
    # CentroCostos eliminado - ahora se usa FK a centros_costos.CentroCostoModel
)


class RubroPresupuestalSerializer(serializers.ModelSerializer):
    """
    Serializer completo para Rubros Presupuestales
    Incluye todos los campos y propiedades calculadas
    """
    # Propiedades calculadas (readonly)
    es_cuenta_final = serializers.BooleanField(read_only=True)
    es_auxiliar = serializers.BooleanField(read_only=True)
    puede_eliminarse = serializers.BooleanField(read_only=True)
    puede_modificar_presupuesto_inicial = serializers.BooleanField(read_only=True)
    puede_editarse = serializers.BooleanField(read_only=True)


    # Campos relacionados con nombres legibles
    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    tipo_presupuesto_display = serializers.CharField(
        source='get_tipo_presupuesto_display',
        read_only=True
    )

    class Meta:
        model = RubroPresupuestal
        fields = [
            # Identificación
            'id',
            'empresa',
            'empresa_nombre',
            'vigencia',
            'codigo_completo',
            'nivel',
            'tipo',
            'tipo_display',

            # Información básica
            'nombre_cuenta',
            'definicion',
            'soporte_legal',
            'tipo_presupuesto',
            'tipo_presupuesto_display',

            # Centro de costos
            'centro_costos',

            # Campos contables
            'cuipo',
            'contabilidad_1',
            'contabilidad_2',
            'contraloria',

            # Valores presupuestales
            'presupuesto_inicial',
            'presupuesto_actual',
            'ejecutado',
            'disponible',

            # Control de aprobación
            'presupuesto_aprobado',
            'creado_post_aprobacion',

            # Auditoría
            'activo',
            'created_at',
            'updated_at',
            'created_by',

            # Propiedades calculadas
            'es_cuenta_final',
            'es_auxiliar',
            'puede_eliminarse',
            'puede_modificar_presupuesto_inicial',
            'puede_editarse',
        ]
        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
            'disponible',  # Calculado automáticamente
        ]

    def validate(self, data):
        """
        Validaciones adicionales a nivel de serializer
        
        Normativa colombiana (Decreto 111/1996, Art. 79):
        - En BORRADOR: Cuentas tipo C DEBEN tener presupuesto_inicial > 0
        - POST-APROBACIÓN: Cuentas tipo C PUEDEN tener presupuesto_inicial = 0
          (El valor se asignará vía modificación presupuestal)
        """
        import logging
        logger = logging.getLogger(__name__)
        
        # Validar que cuentas tipo C tengan valor (solo en borrador)
        if data.get('tipo') == TipoCuenta.CUENTA_FINAL:
            presupuesto_inicial = data.get('presupuesto_inicial')
            presupuesto_aprobado = data.get('presupuesto_aprobado', False)
            es_post_aprobacion = data.get('creado_post_aprobacion', False)
            
            logger.info(f"🔍 VALIDACIÓN RUBRO - tipo: C, presupuesto_inicial: {presupuesto_inicial}, "
                       f"presupuesto_aprobado: {presupuesto_aprobado}, "
                       f"creado_post_aprobacion: {es_post_aprobacion}")
            
            if presupuesto_inicial is None or Decimal(str(presupuesto_inicial)) == Decimal('0'):
                # Solo validar estrictamente en borrador Y si no es post-aprobación
                if not presupuesto_aprobado and not es_post_aprobacion:
                    logger.warning(f"❌ RECHAZANDO RUBRO - valor 0 no permitido en borrador sin flag post-aprobación")
                    raise serializers.ValidationError({
                        'presupuesto_inicial': 'Las cuentas tipo C deben tener un presupuesto inicial mayor a 0 en borrador'
                    })
                else:
                    logger.info(f"✅ PERMITIENDO VALOR 0 - presupuesto_aprobado={presupuesto_aprobado}, es_post_aprobacion={es_post_aprobacion}")
                # En estado aprobado o post-aprobación: permitir valor 0

        # Validar centro de costos solo para cuentas tipo C
        # Nota: centro_costos ahora es una ForeignKey, no un string con choices
        centro_costos = data.get('centro_costos')
        if centro_costos and data.get('tipo') != TipoCuenta.CUENTA_FINAL:
            raise serializers.ValidationError({
                'centro_costos': 'El centro de costos solo puede asignarse a cuentas finales (tipo C)'
            })

        return data


class CuentaFinalSelectorSerializer(serializers.Serializer):
    """
    Serializer ultraligero para el selector de rubros en nómina y otros módulos.
    Compatible con RubroPresupuestalEntity (dataclass) y con el modelo ORM.
    Expone solo los campos necesarios para llenar un <select>:
      - id
      - codigo_completo
      - nombre  (alias de nombre_cuenta, compatible con la interfaz RubroOption del frontend)
      - disponible
    """
    id = serializers.IntegerField()
    codigo_completo = serializers.CharField()
    nombre = serializers.SerializerMethodField()
    disponible = serializers.DecimalField(max_digits=15, decimal_places=2)

    def get_nombre(self, obj):
        """Extrae el nombre del rubro desde nombre_cuenta (entidad o modelo)."""
        return getattr(obj, 'nombre_cuenta', '') or ''


class RubroPresupuestalListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado para listados de rubros
    Solo campos esenciales para mejor performance
    """
    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    es_cuenta_final = serializers.BooleanField(read_only=True)

    class Meta:
        model = RubroPresupuestal
        fields = [
            'id',
            'empresa',
            'empresa_nombre',
            'vigencia',
            'codigo_completo',
            'nivel',
            'tipo',
            'tipo_display',
            'nombre_cuenta',
            'tipo_presupuesto',
            'centro_costos',
            'cuipo',
            'contabilidad_1',
            'contabilidad_2',
            'contraloria',
            'presupuesto_inicial',
            'presupuesto_actual',
            'ejecutado',
            'disponible',
            'presupuesto_aprobado',
            'es_cuenta_final',
            'activo',
        ]


class RubroPresupuestalCreateSerializer(serializers.ModelSerializer):
    """
    Serializer específico para creación de rubros
    Validaciones según estado de aprobación del presupuesto
    
    Normativa colombiana (Decreto 111/1996):
    - Art. 79: Permite "establecer nuevos servicios autorizados por la ley"
    - Art. 81: Créditos adicionales requieren fuente de financiamiento clara
    
    Reglas de validación:
    - En BORRADOR: Cuentas tipo C DEBEN tener presupuesto_inicial > 0
    - POST-APROBACIÓN: Cuentas tipo C PUEDEN tener presupuesto_inicial = 0
      (El valor se asignará vía ADICIÓN o CRÉDITO en modificación presupuestal)
    """

    class Meta:
        model = RubroPresupuestal
        fields = [
            'empresa',
            'vigencia',
            'codigo_completo',
            'nivel',
            'tipo',
            'nombre_cuenta',
            'definicion',
            'soporte_legal',
            'tipo_presupuesto',
            'centro_costos',
            'presupuesto_inicial',
            'creado_post_aprobacion',
            'created_by',
        ]

    def validate(self, data):
        """Validaciones específicas para creación según estado de aprobación"""
        # Validar unicidad del código
        if RubroPresupuestal.objects.filter(
            empresa=data['empresa'],
            vigencia=data['vigencia'],
            codigo_completo=data['codigo_completo']
        ).exists():
            raise serializers.ValidationError({
                'codigo_completo': f"Ya existe un rubro con el código {data['codigo_completo']} para esta empresa y vigencia"
            })

        # Validaciones de negocio según estado de aprobación
        if data.get('tipo') == TipoCuenta.CUENTA_FINAL:
            presupuesto_inicial = data.get('presupuesto_inicial')
            es_post_aprobacion = data.get('creado_post_aprobacion', False)
            
            if presupuesto_inicial is None or Decimal(str(presupuesto_inicial)) == Decimal('0'):
                if not es_post_aprobacion:
                    # En BORRADOR: cuentas tipo C deben tener valor > 0
                    raise serializers.ValidationError({
                        'presupuesto_inicial': 'Las cuentas tipo C deben tener un presupuesto inicial mayor a 0 en borrador'
                    })
                # POST-APROBACIÓN: Se permite valor 0
                # El valor se asignará mediante modificación presupuestal (ADICIÓN o CRÉDITO)

        return data


class ResumenPresupuestalSerializer(serializers.Serializer):
    """
    Serializer para resúmenes presupuestales
    No tiene modelo asociado, solo para datos calculados
    """
    presupuesto_inicial = serializers.DecimalField(max_digits=15, decimal_places=2)
    ejecutado = serializers.DecimalField(max_digits=15, decimal_places=2)
    disponible = serializers.DecimalField(max_digits=15, decimal_places=2)
    porcentaje_ejecucion = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )


class ImportarCSVSerializer(serializers.Serializer):
    """
    Serializer para importar rubros desde archivo CSV
    """
    archivo = serializers.FileField(required=True)
    empresa_id = serializers.IntegerField(required=False)
    vigencia = serializers.IntegerField(required=True, min_value=2000, max_value=2100)
    tipo_presupuesto = serializers.ChoiceField(
        choices=[TipoPresupuesto.INGRESO, TipoPresupuesto.GASTO],
        required=True
    )
    modo = serializers.ChoiceField(
        choices=['solo_nuevos', 'actualizar', 'reemplazar'],
        required=False,
        default='solo_nuevos'
    )
    limpiar_existentes = serializers.BooleanField(required=False, default=False)
