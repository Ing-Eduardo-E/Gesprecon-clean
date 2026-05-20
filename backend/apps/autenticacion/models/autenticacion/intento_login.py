"""
Modelo para tracking de intentos de login
CRÍTICO: Previene ataques de fuerza bruta y detecta patrones sospechosos
"""
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone


class IntentoLogin(models.Model):
    """
    Registro de intentos de login para seguridad
    Permite detectar y prevenir ataques de fuerza bruta
    """
    email = models.EmailField(verbose_name='Email')
    ip_address = models.GenericIPAddressField(verbose_name='Dirección IP')
    exitoso = models.BooleanField(default=False, verbose_name='Exitoso')
    fecha_hora = models.DateTimeField(auto_now_add=True, verbose_name='Fecha y hora')
    user_agent = models.TextField(blank=True, verbose_name='User Agent')
    fallo_motivo = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Motivo del fallo'
    )

    class Meta:
        db_table = 'auth_intentos_login'
        verbose_name = 'Intento de Login'
        verbose_name_plural = 'Intentos de Login'
        ordering = ['-fecha_hora']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['ip_address']),
            models.Index(fields=['fecha_hora']),
            models.Index(fields=['exitoso']),
        ]

    def __str__(self):
        estado = "EXITOSO" if self.exitoso else "FALLIDO"
        return f"{self.email} - {estado} ({self.fecha_hora})"

    @classmethod
    def registrar_intento(
        cls,
        email: str,
        ip_address: str,
        exitoso: bool = False,
        fallo_motivo: str = '',
        user_agent: str = ''
    ) -> 'IntentoLogin':
        """
        Registrar un intento de login

        Args:
            email: Email utilizado
            ip_address: Dirección IP de origen
            exitoso: True si el login fue exitoso
            fallo_motivo: Motivo del fallo (si aplica)
            user_agent: User agent del navegador

        Returns:
            Instancia de IntentoLogin creada
        """
        return cls.objects.create(
            email=email,
            ip_address=ip_address,
            exitoso=exitoso,
            fallo_motivo=fallo_motivo,
            user_agent=user_agent
        )

    @classmethod
    def contar_intentos_fallidos(cls, email: str, minutos: int = 15) -> int:
        """
        Contar intentos fallidos recientes para un email

        Args:
            email: Email a verificar
            minutos: Ventana de tiempo en minutos (default: 15)

        Returns:
            int: Cantidad de intentos fallidos
        """
        fecha_limite = timezone.now() - timezone.timedelta(minutes=minutos)
        return cls.objects.filter(
            email=email,
            exitoso=False,
            fecha_hora__gte=fecha_limite
        ).count()

    @classmethod
    def contar_intentos_fallidos_ip(cls, ip_address: str, minutos: int = 15) -> int:
        """
        Contar intentos fallidos recientes desde una IP

        Args:
            ip_address: Dirección IP a verificar
            minutos: Ventana de tiempo en minutos (default: 15)

        Returns:
            int: Cantidad de intentos fallidos
        """
        fecha_limite = timezone.now() - timezone.timedelta(minutes=minutos)
        return cls.objects.filter(
            ip_address=ip_address,
            exitoso=False,
            fecha_hora__gte=fecha_limite
        ).count()

    @classmethod
    def esta_bloqueado(cls, email: str, ip_address: str = None) -> tuple[bool, str]:
        """
        Verificar si un email o IP está bloqueado por muchos intentos fallidos

        Args:
            email: Email a verificar
            ip_address: Dirección IP a verificar (opcional)

        Returns:
            tuple: (bloqueado, motivo)
        """
        # CRÍTICO: Bloquear después de 5 intentos fallidos en 15 minutos
        MAX_INTENTOS_EMAIL = 5
        MAX_INTENTOS_IP = 10
        VENTANA_MINUTOS = 15

        intentos_email = cls.contar_intentos_fallidos(email, VENTANA_MINUTOS)
        if intentos_email >= MAX_INTENTOS_EMAIL:
            return (
                True,
                f'Cuenta temporalmente bloqueada por demasiados intentos fallidos. '
                f'Intente nuevamente en {VENTANA_MINUTOS} minutos.'
            )

        # Verificar también la IP si se proporciona
        if ip_address:
            intentos_ip = cls.contar_intentos_fallidos_ip(ip_address, VENTANA_MINUTOS)
            if intentos_ip >= MAX_INTENTOS_IP:
                return (
                    True,
                    f'Dirección IP temporalmente bloqueada por actividad sospechosa. '
                    f'Intente nuevamente en {VENTANA_MINUTOS} minutos.'
                )

        return (False, '')

    @classmethod
    def limpiar_intentos_antiguos(cls, dias: int = 30) -> int:
        """
        Limpiar intentos de login antiguos (mantenimiento)

        Args:
            dias: Días de antigüedad para eliminar

        Returns:
            int: Cantidad de registros eliminados
        """
        fecha_limite = timezone.now() - timezone.timedelta(days=dias)
        count, _ = cls.objects.filter(fecha_hora__lt=fecha_limite).delete()
        return count
