"""
Validadores reutilizables para fechas hábiles en GESPRECON.

Este módulo proporciona validadores y helpers para asegurar que las fechas
de documentos oficiales (CDPs, RPs, OPs, Contratos, Actas, etc.) se generen
únicamente en días hábiles, considerando:
- Festivos nacionales colombianos (Ley 51 de 1983)
- Fines de semana (sábados y domingos)
- Festivos personalizados por empresa

Uso en serializers DRF:
    fecha_expedicion = serializers.DateField(
        validators=[FechaHabilValidator()]
    )

Uso con mensaje personalizado:
    fecha_expedicion = serializers.DateField(
        validators=[FechaHabilValidator(
            mensaje="La fecha de expedición del CDP debe ser día hábil"
        )]
    )
"""

from rest_framework import serializers
from datetime import date, timedelta
from typing import Optional, Dict, Any
from django.db import models


class FechaHabilValidator:
    """
    Validador reutilizable para campos de fecha que deben ser días hábiles.

    El validador verifica que la fecha no sea:
    - Fin de semana (sábado o domingo)
    - Festivo nacional colombiano
    - Festivo personalizado de la empresa

    Args:
        mensaje: Mensaje de error personalizado
        sugerir_siguiente: Si True, incluye la fecha sugerida en el error
        empresa_id_field: Nombre del campo en el serializer con el empresa_id

    Example:
        class CDPSerializer(serializers.ModelSerializer):
            fecha_expedicion = serializers.DateField(
                validators=[FechaHabilValidator(
                    mensaje="La fecha de expedición del CDP debe ser día hábil"
                )]
            )
    """

    def __init__(
        self,
        mensaje: Optional[str] = None,
        sugerir_siguiente: bool = True,
        empresa_id_field: str = 'empresa_id'
    ):
        self.mensaje = mensaje or "La fecha debe ser un día hábil"
        self.sugerir_siguiente = sugerir_siguiente
        self.empresa_id_field = empresa_id_field
        self.context = None

    def __call__(self, value: date) -> date:
        """Valida que la fecha sea día hábil."""
        empresa_id = self._obtener_empresa_id()

        resultado = validar_fecha_habil(
            fecha=value,
            empresa_id=empresa_id,
            campo=self.mensaje.split()[0] if ' ' in self.mensaje else 'fecha'
        )

        if not resultado['es_valida']:
            error_msg = f"{self.mensaje}. {resultado['mensaje']}"
            if self.sugerir_siguiente and resultado['fecha_sugerida']:
                error_msg += f". Fecha sugerida: {resultado['fecha_sugerida'].isoformat()}"
            raise serializers.ValidationError(error_msg)

        return value

    def set_context(self, serializer_field):
        """Captura el contexto del serializer para obtener empresa_id."""
        self.context = getattr(serializer_field, 'context', {})

    def _obtener_empresa_id(self) -> Optional[int]:
        """
        Obtiene el empresa_id del contexto si está disponible.

        Busca en orden de prioridad:
        1. Campo self.empresa_id_field en validated_data
        2. request.user.empresa
        3. Campo 'empresa' en el serializer
        """
        if self.context:
            # Intentar desde validated_data si existe
            validated_data = self.context.get('validated_data', {})
            if self.empresa_id_field in validated_data:
                return validated_data[self.empresa_id_field]

            # Intentar desde 'empresa' directo
            if 'empresa' in validated_data and validated_data['empresa']:
                return validated_data['empresa'].id if hasattr(validated_data['empresa'], 'id') else validated_data['empresa']

            # Intentar desde request.user.empresa
            request = self.context.get('request')
            if request and hasattr(request, 'user'):
                if hasattr(request.user, 'empresa_id') and request.user.empresa_id:
                    return request.user.empresa_id
                if hasattr(request.user, 'empresa') and request.user.empresa:
                    return request.user.empresa.id

        return None


def validar_fecha_habil(
    fecha: date,
    empresa_id: Optional[int] = None,
    campo: str = "fecha"
) -> Dict[str, Any]:
    """
    Función helper para validar fecha hábil fuera de serializers.

    Esta función puede usarse en servicios, commands o cualquier lugar
    donde se necesite validar una fecha sin usar DRF.

    Args:
        fecha: Fecha a validar
        empresa_id: ID de la empresa para festivos personalizados
        campo: Nombre del campo para mensajes de error

    Returns:
        Dict con:
            - campo: nombre del campo validado
            - fecha: fecha validada (ISO string)
            - es_valida: bool indicando si es válida
            - mensaje: mensaje de error si no es válida
            - fecha_sugerida: fecha sugerida si no es válida

    Example:
        resultado = validar_fecha_habil(
            fecha=date(2026, 3, 14),  # Sábado
            empresa_id=1,
            campo="fecha_expedicion"
        )
        if not resultado['es_valida']:
            print(resultado['mensaje'])
            print(f"Fecha sugerida: {resultado['fecha_sugerida']}")
    """
    from apps.comun.utils.festivos_colombianos import es_festivo_colombiano, obtener_nombre_festivo

    # Verificar si es fin de semana
    es_fds = fecha.weekday() >= 5  # 5=Sábado, 6=Domingo

    # Verificar si es festivo
    es_festivo = es_festivo_colombiano(fecha)

    # Verificar festivos de empresa si se proporciona empresa_id
    festivo_empresa = None
    if empresa_id and not es_fds and not es_festivo:
        from apps.configuracion.models import FestivoEmpresa
        # Buscar festivo recurrente o del mismo año
        festivo_qs = FestivoEmpresa.objects.filter(
            empresa_id=empresa_id,
            activo=True
        ).filter(
            models.Q(fecha=fecha) |
            models.Q(es_recurrente=True, fecha__month=fecha.month, fecha__day=fecha.day)
        ).first()

        if festivo_qs:
            es_festivo = True
            festivo_empresa = festivo_qs.nombre

    # Es día hábil si no es fin de semana ni festivo
    es_valida = not es_fds and not es_festivo

    if es_valida:
        return {
            'campo': campo,
            'fecha': fecha.isoformat(),
            'es_valida': True,
            'mensaje': None,
            'fecha_sugerida': None
        }

    # Construir mensaje de error
    mensaje = ""
    if es_fds:
        dia_semana = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'][fecha.weekday()]
        mensaje = f"La fecha {fecha} cae en {dia_semana} (fin de semana)"
    elif es_festivo:
        nombre_festivo = festivo_empresa or obtener_nombre_festivo(fecha) or 'festivo'
        mensaje = f"La fecha {fecha} es {nombre_festivo}"

    # Calcular fecha sugerida
    fecha_sugerida = fecha + timedelta(days=1)
    while True:
        es_fds_sugerida = fecha_sugerida.weekday() >= 5
        es_festivo_sugerida = es_festivo_colombiano(fecha_sugerida)

        if empresa_id and not es_fds_sugerida and not es_festivo_sugerida:
            from apps.configuracion.models import FestivoEmpresa
            from django.db import models
            festivo_qs = FestivoEmpresa.objects.filter(
                empresa_id=empresa_id,
                activo=True
            ).filter(
                models.Q(fecha=fecha_sugerida) |
                models.Q(es_recurrente=True, fecha__month=fecha_sugerida.month, fecha__day=fecha_sugerida.day)
            ).first()
            if festivo_qs:
                es_festivo_sugerida = True

        if not es_fds_sugerida and not es_festivo_sugerida:
            break
        fecha_sugerida += timedelta(days=1)

    return {
        'campo': campo,
        'fecha': fecha.isoformat(),
        'es_valida': False,
        'mensaje': mensaje,
        'fecha_sugerida': fecha_sugerida
    }


def ajustar_a_dia_habil(
    fecha: date,
    direccion: str = 'siguiente',
    empresa_id: Optional[int] = None
) -> date:
    """
    Ajusta una fecha al día hábil más cercano.

    Args:
        fecha: Fecha a ajustar
        direccion: 'siguiente' (default) o 'anterior'
        empresa_id: ID de la empresa para festivos personalizados

    Returns:
        Fecha ajustada al día hábil más cercano

    Example:
        # Ajustar al siguiente día hábil
        fecha_ajustada = ajustar_a_dia_habil(date(2026, 3, 14))  # Sábado → Lunes 16

        # Ajustar al día hábil anterior
        fecha_ajustada = ajustar_a_dia_habil(date(2026, 3, 16), 'anterior')  # Lunes → Viernes 13
    """
    fecha_actual = fecha
    delta = timedelta(days=1 if direccion == 'siguiente' else -1)

    while True:
        resultado = validar_fecha_habil(fecha_actual, empresa_id)
        if resultado['es_valida']:
            return fecha_actual
        fecha_actual += delta


# Exportar para uso externo
__all__ = [
    'FechaHabilValidator',
    'validar_fecha_habil',
    'ajustar_a_dia_habil'
]
