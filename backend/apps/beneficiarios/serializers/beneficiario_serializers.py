"""
Serializers para el módulo de Beneficiarios
"""

from django.core.exceptions import ObjectDoesNotExist
from rest_framework import serializers

from apps.beneficiarios.domain.services.normalizadores import (
    normalizar_email,
    normalizar_identificacion,
    normalizar_numero_cuenta,
)
from apps.beneficiarios.models import (
    Beneficiario,
    TipoBeneficiario,
    TipoPersona,
)
from apps.comun.serializers.fields import NaiveDateField


class BeneficiarioListSerializer(serializers.ModelSerializer):
    """
    Serializer para listar beneficiarios (vista reducida)
    Incluye campos individuales para poder editar correctamente
    """

    nombre_completo = serializers.ReadOnlyField()
    puede_ser_responsable = serializers.ReadOnlyField()
    en_nomina = serializers.SerializerMethodField()
    empleado_id = serializers.SerializerMethodField()

    def get_en_nomina(self, obj):
        try:
            return obj.empleado_nomina is not None
        except Exception:
            return False

    def get_empleado_id(self, obj):
        """Retorna el PK del registro Empleado vinculado (distinto del PK del Beneficiario)."""
        try:
            return obj.empleado_nomina.id
        except Exception:
            return None

    class Meta:
        model = Beneficiario
        fields = [
            "id",
            "tipo_beneficiario",
            "tipo_persona",
            "tipo_identificacion",
            "numero_identificacion",
            # Campos individuales para persona natural
            "primer_nombre",
            "segundo_nombre",
            "primer_apellido",
            "segundo_apellido",
            # Campo para persona jurídica
            "razon_social",
            # Campo computado
            "nombre_completo",
            # Otros campos
            "direccion",
            "ciudad",
            "departamento",
            "telefono",
            "email",
            "cargo",
            "clase_empleado",
            "fecha_nacimiento",
            "estado",
            "puede_ser_responsable",
            "en_nomina",
            "empleado_id",
            "created_at",
        ]


class BeneficiarioDetailSerializer(serializers.ModelSerializer):
    """
    Serializer para detalle completo de beneficiario
    """

    nombre_completo = serializers.ReadOnlyField()
    puede_ser_responsable = serializers.ReadOnlyField()
    empresa_nombre = serializers.CharField(source="empresa.nombre", read_only=True)
    en_nomina = serializers.SerializerMethodField()
    empleado_id = serializers.SerializerMethodField()

    def get_en_nomina(self, obj):
        try:
            return obj.empleado_nomina is not None
        except Exception:
            return False

    def get_empleado_id(self, obj):
        """Retorna el PK del registro Empleado vinculado (distinto del PK del Beneficiario)."""
        try:
            return obj.empleado_nomina.id
        except Exception:
            return None

    # Datos bancarios (F3.6.2 — añadidos al detail)
    banco_nombre = serializers.SerializerMethodField()

    def get_banco_nombre(self, obj):
        try:
            return obj.banco.nombre if obj.banco_id else None
        except Exception:
            return None

    class Meta:
        model = Beneficiario
        fields = [
            "id",
            "empresa",
            "empresa_nombre",
            "tipo_beneficiario",
            "tipo_persona",
            "tipo_identificacion",
            "numero_identificacion",
            "primer_nombre",
            "segundo_nombre",
            "primer_apellido",
            "segundo_apellido",
            "razon_social",
            "nombre_completo",
            "direccion",
            "ciudad",
            "departamento",
            "telefono",
            "celular",
            "email",
            "cargo",
            "clase_empleado",
            "fecha_nacimiento",
            "genero",
            # ── Datos bancarios ──
            "metodo_pago",
            "banco",
            "banco_nombre",
            "tipo_cuenta",
            "numero_cuenta",
            # ── Contacto de emergencia ──
            "contacto_emergencia_nombre",
            "contacto_emergencia_telefono",
            "estado",
            "puede_ser_responsable",
            "en_nomina",
            "empleado_id",
            "created_at",
            "updated_at",
            "created_by",
            "updated_by",
        ]


class BeneficiarioCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear y actualizar beneficiarios
    """

    # Hacer estos campos opcionales a nivel de serializer
    # La validación se hará en validate() según tipo_persona
    primer_nombre = serializers.CharField(max_length=50, required=False, allow_blank=True)
    primer_apellido = serializers.CharField(max_length=50, required=False, allow_blank=True)
    fecha_nacimiento = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = Beneficiario
        fields = [
            "tipo_beneficiario",
            "tipo_persona",
            "tipo_identificacion",
            "numero_identificacion",
            "primer_nombre",
            "segundo_nombre",
            "primer_apellido",
            "segundo_apellido",
            "razon_social",
            "fecha_nacimiento",
            "genero",
            "direccion",  # ← OBLIGATORIO
            "ciudad",
            "departamento",
            "telefono",
            "celular",
            "email",
            "cargo",
            "clase_empleado",
            # ── Datos bancarios (F3.6.2) ──
            "metodo_pago",
            "banco",
            "tipo_cuenta",
            "numero_cuenta",
            # ── Contacto de emergencia ──
            "contacto_emergencia_nombre",
            "contacto_emergencia_telefono",
            "estado",
        ]
        # Campos que se asignan automáticamente
        read_only_fields = ["id", "created_at", "updated_at", "created_by", "updated_by", "empresa"]

    def validate_direccion(self, value):
        """
        Validar que la dirección no esté vacía y tenga longitud mínima
        """
        if not value or not value.strip():
            raise serializers.ValidationError("La dirección es obligatoria")

        if len(value.strip()) < 10:
            raise serializers.ValidationError("La dirección debe tener al menos 10 caracteres")

        return value.strip().upper()  # Convertir a mayúsculas y quitar espacios

    def validate_numero_identificacion(self, value):
        """
        Validar y normalizar número de identificación usando el normalizador
        de dominio (``normalizar_identificacion``): quita puntos / espacios y
        pasa a mayúsculas. Garantiza coincidencia 1:1 con lo que el modelo
        guarda en ``clean_fields()``.
        """
        if not value or not value.strip():
            raise serializers.ValidationError("El número de identificación es obligatorio")
        return normalizar_identificacion(value)

    def validate_segundo_nombre(self, value):
        """Convertir cadena vacía a None"""
        return value.strip() if value and value.strip() else None

    def validate_segundo_apellido(self, value):
        """Convertir cadena vacía a None"""
        return value.strip() if value and value.strip() else None

    def validate_ciudad(self, value):
        """Convertir cadena vacía a None"""
        return value.strip() if value and value.strip() else None

    def validate_departamento(self, value):
        """Convertir cadena vacía a None"""
        return value.strip() if value and value.strip() else None

    def validate_telefono(self, value):
        """Limpiar y normalizar teléfono: eliminar caracteres Unicode especiales"""
        import re

        if not value or not value.strip():
            return None
        # Eliminar TODOS los espacios Unicode y reemplazarlos por espacios normales
        value_clean = re.sub(r"\s+", " ", value)
        # Solo dejar dígitos, espacios normales, +, -, ( y )
        value_clean = re.sub(r"[^\d\s\+\-\(\)]", "", value_clean)
        # Normalizar múltiples espacios a uno solo
        value_clean = " ".join(value_clean.split())
        return value_clean.strip() if value_clean.strip() else None

    def validate_email(self, value):
        """Normalizar email (lowercase + strip) o devolver None si vacío."""
        if not value or not value.strip():
            return None
        return normalizar_email(value)

    def validate_cargo(self, value):
        """Convertir cadena vacía a None."""
        return value.strip() if value and value.strip() else None

    def validate_numero_cuenta(self, value):
        """Normalizar número de cuenta (solo dígitos) o devolver None."""
        if not value or not value.strip():
            return None
        normalizado = normalizar_numero_cuenta(value)
        return normalizado or None

    def validate(self, attrs):
        """
        Validaciones cruzadas
        """
        tipo_persona = attrs.get("tipo_persona")

        # Validar según tipo de persona
        if tipo_persona == TipoPersona.NATURAL:
            if not attrs.get("primer_nombre") or not attrs.get("primer_apellido"):
                raise serializers.ValidationError(
                    {"tipo_persona": "Persona natural requiere primer nombre y primer apellido"}
                )

        elif tipo_persona == TipoPersona.JURIDICA:
            if not attrs.get("razon_social"):
                raise serializers.ValidationError(
                    {"razon_social": "Persona jurídica requiere razón social"}
                )

            # Para personas jurídicas, establecer nombres vacíos si no se proporcionaron
            if not attrs.get("primer_nombre"):
                attrs["primer_nombre"] = ""
            if not attrs.get("primer_apellido"):
                attrs["primer_apellido"] = ""

        # Validaciones transversales por tipo de beneficiario (F3.6.3 - Bloque B).
        # Aplican sobre el estado resultante del PATCH/POST.
        from types import SimpleNamespace

        from apps.beneficiarios.domain.rules.integraciones import (
            validar_consorcio_requiere_razon_social,
            validar_empleado_requiere_clase,
        )

        def _attr(name, default=None):
            if name in attrs:
                return attrs.get(name)
            return getattr(self.instance, name, default) if self.instance else default

        snapshot = SimpleNamespace(
            tipo_beneficiario=_attr("tipo_beneficiario"),
            tipo_persona=_attr("tipo_persona"),
            clase_empleado=_attr("clase_empleado"),
            razon_social=_attr("razon_social"),
        )

        error_empleado = validar_empleado_requiere_clase(snapshot)
        if error_empleado:
            campo = "clase_empleado" if "clase_empleado" in error_empleado else "tipo_persona"
            raise serializers.ValidationError({campo: error_empleado})

        error_consorcio = validar_consorcio_requiere_razon_social(snapshot)
        if error_consorcio:
            raise serializers.ValidationError({"razon_social": error_consorcio})

        # Validar cambio de tipo cuando hay vínculo activo en nómina
        if self.instance:
            nuevo_tipo = attrs.get("tipo_beneficiario")
            tipo_actual = self.instance.tipo_beneficiario
            tipos_nomina = [TipoBeneficiario.EMPLEADO, TipoBeneficiario.APRENDIZ]

            if (
                nuevo_tipo
                and nuevo_tipo != tipo_actual
                and tipo_actual in tipos_nomina
                and nuevo_tipo not in tipos_nomina
            ):
                # Verificar si existe vínculo real con nómina
                try:
                    _ = self.instance.empleado_nomina  # OneToOne reverse
                    raise serializers.ValidationError(
                        {
                            "tipo_beneficiario": (
                                f"Este beneficiario tiene un vínculo activo en Nómina "
                                f"como {self.instance.get_tipo_beneficiario_display()}. "
                                f"Para reclasificarlo, primero desvincúlelo en el módulo "
                                f"Nómina → Empleados y luego actualice el tipo."
                            )
                        }
                    )
                except ObjectDoesNotExist:
                    pass  # No tiene vínculo en nómina, el cambio es seguro

        # Validar unicidad de número de identificación en la empresa
        # La empresa se obtiene del request context
        request = self.context.get("request")
        empresa = request.user.empresa if request and hasattr(request, "user") else None
        numero_identificacion = attrs.get("numero_identificacion")

        if empresa and numero_identificacion:
            existe_query = Beneficiario.objects.filter(
                empresa=empresa, numero_identificacion=numero_identificacion
            )

            # Si estamos actualizando, excluir el beneficiario actual
            if self.instance:
                existe_query = existe_query.exclude(pk=self.instance.pk)

            if existe_query.exists():
                raise serializers.ValidationError(
                    {
                        "numero_identificacion": (
                            f"Ya existe un beneficiario con identificación "
                            f"{numero_identificacion} en esta empresa"
                        )
                    }
                )

        return attrs

    def create(self, validated_data):
        """
        Crear nuevo beneficiario
        """
        beneficiario = Beneficiario.objects.create(**validated_data)
        return beneficiario

    def update(self, instance, validated_data):
        """
        Actualizar beneficiario existente
        """
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance
