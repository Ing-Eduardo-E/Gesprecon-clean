"""
Validador maestro del dominio Beneficiarios.

Este módulo es el punto único de entrada para las validaciones y la
normalización de datos. El modelo Django lo invoca desde ``clean()`` para
preservar el comportamiento histórico de ``full_clean()`` en ``save()``.

Decisiones de diseño:
- Las normalizaciones MUTAN el objeto (igual que un ``pre_save``):
  esto garantiza consistencia entre lo validado y lo persistido.
- Las validaciones lanzan ``django.core.exceptions.ValidationError``
  con diccionarios ``{campo: mensaje}`` para que DRF las exponga
  campo a campo.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError

from apps.beneficiarios.domain.rules.validador_cuenta import validar_numero_cuenta
from apps.beneficiarios.domain.rules.validador_email import validar_email_formato
from apps.beneficiarios.domain.rules.validador_nit import validar_dv_nit
from apps.beneficiarios.domain.services.normalizadores import (
    normalizar_email,
    normalizar_identificacion,
    normalizar_numero_cuenta,
    normalizar_texto,
)

if TYPE_CHECKING:
    from apps.beneficiarios.models import Beneficiario


# Importaciones diferidas dentro de funciones para evitar ciclos al cargar
# el modelo en tiempo de import.


def aplicar_normalizacion(instance: Beneficiario) -> None:
    """
    Normaliza in-place los campos del beneficiario antes de validar.

    Idempotente: aplicar dos veces produce el mismo resultado.
    """
    instance.numero_identificacion = normalizar_identificacion(instance.numero_identificacion)
    instance.email = normalizar_email(instance.email) or None
    instance.primer_nombre = normalizar_texto(instance.primer_nombre)
    instance.segundo_nombre = normalizar_texto(instance.segundo_nombre) or None
    instance.primer_apellido = normalizar_texto(instance.primer_apellido)
    instance.segundo_apellido = normalizar_texto(instance.segundo_apellido) or None
    instance.razon_social = normalizar_texto(instance.razon_social) or None
    instance.direccion = normalizar_texto(instance.direccion)
    instance.numero_cuenta = normalizar_numero_cuenta(instance.numero_cuenta) or None


def validar_beneficiario(instance: Beneficiario) -> None:
    """
    Punto único de validación del modelo Beneficiario.

    Orden:
    1. Normalizar campos (in-place).
    2. Validar reglas de negocio.
    3. Validar unicidad (sólo en creación).

    Raises:
        ValidationError: con diccionario ``{campo: [mensajes]}``.
    """
    # Importación local para evitar ciclo modelo ↔ dominio.
    from apps.beneficiarios.models import Beneficiario, TipoIdentificacion, TipoPersona

    errores: dict[str, list[str]] = {}

    # 1. Normalizar antes de validar.
    aplicar_normalizacion(instance)

    # 2. Dirección
    direccion = (instance.direccion or "").strip()
    if not direccion:
        errores.setdefault("direccion", []).append("La dirección es obligatoria")
    elif len(direccion) < 10:
        errores.setdefault("direccion", []).append("La dirección debe tener al menos 10 caracteres")

    # 3. Datos según tipo de persona
    if instance.tipo_persona == TipoPersona.NATURAL:
        if not instance.primer_nombre or not instance.primer_apellido:
            errores.setdefault("tipo_persona", []).append(
                "Persona natural requiere nombre y apellido"
            )
    elif instance.tipo_persona == TipoPersona.JURIDICA:
        if not instance.razon_social:
            errores.setdefault("razon_social", []).append("Persona jurídica requiere razón social")

    # 4. NIT: validar DV si viene con guión.
    if instance.tipo_identificacion == TipoIdentificacion.NIT:
        try:
            validar_dv_nit(instance.numero_identificacion or "")
        except ValueError as e:
            errores.setdefault("numero_identificacion", []).append(str(e))

    # 5. Email
    if instance.email:
        try:
            validar_email_formato(instance.email)
        except ValueError as e:
            errores.setdefault("email", []).append(str(e))

    # 6. Número de cuenta
    if instance.numero_cuenta:
        try:
            validar_numero_cuenta(instance.numero_cuenta)
        except ValueError as e:
            errores.setdefault("numero_cuenta", []).append(str(e))

    # 7. Unicidad por tenant (empresa) — solo en creación.
    if instance.pk is None and instance.numero_identificacion:
        existe = Beneficiario.objects.filter(
            empresa_id=instance.empresa_id,
            numero_identificacion=instance.numero_identificacion,
        ).exists()
        if existe:
            errores.setdefault("numero_identificacion", []).append(
                f"Ya existe un beneficiario con identificación "
                f"{instance.numero_identificacion} en esta empresa"
            )

    if errores:
        raise ValidationError(errores)
