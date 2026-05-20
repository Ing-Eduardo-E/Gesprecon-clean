"""
Handler de excepciones personalizado para DRF.
Convierte el tiempo de espera del throttle de segundos a minutos legibles.
"""
import math
from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework.exceptions import Throttled
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    """
    Handler que extiende el de DRF para mejorar los mensajes de throttling.
    Transforma "Disponible en 234 segundos" → "Disponible en 3 minutos y 54 segundos".
    """
    if isinstance(exc, Throttled):
        wait = exc.wait  # float | None (segundos)
        if wait is not None:
            total = math.ceil(wait)
            minutes = total // 60
            seconds = total % 60

            if minutes > 0 and seconds > 0:
                wait_str = (
                    f"{minutes} minuto{'s' if minutes != 1 else ''} "
                    f"y {seconds} segundo{'s' if seconds != 1 else ''}"
                )
            elif minutes > 0:
                wait_str = f"{minutes} minuto{'s' if minutes != 1 else ''}"
            else:
                wait_str = f"{seconds} segundo{'s' if seconds != 1 else ''}"

            return Response(
                {
                    'detail': (
                        f'Demasiados intentos. Por favor espere {wait_str} '
                        f'antes de volver a intentarlo.'
                    ),
                    'throttled': True,
                    'wait_seconds': total,
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

    return drf_exception_handler(exc, context)
