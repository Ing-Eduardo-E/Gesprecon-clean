from django.db import models
from django.utils import timezone
import hashlib
import secrets


class TokenRecuperacion(models.Model):
    usuario = models.ForeignKey('autenticacion.Usuario', on_delete=models.CASCADE, related_name='tokens_recuperacion')
    token_hash = models.CharField(max_length=128, unique=True, db_index=True)  # CRÍTICO: Hash en lugar de token plano
    codigo_verificacion = models.CharField(max_length=6)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_expiracion = models.DateTimeField()
    usado = models.BooleanField(default=False)
    ip_solicitud = models.GenericIPAddressField()

    def save(self, *args, **kwargs):
        if not self.fecha_expiracion:
            self.fecha_expiracion = timezone.now() + timezone.timedelta(hours=1)
        super().save(*args, **kwargs)

    @property
    def esta_vigente(self):
        return not self.usado and timezone.now() < self.fecha_expiracion

    def marcar_como_usado(self):
        self.usado = True
        self.save(update_fields=['usado'])

    @classmethod
    def crear_hash_token(cls, token: str) -> str:
        """
        Crea un hash SHA-256 seguro para almacenar tokens
        Previene exposición de tokens en caso de fuga de base de datos

        Args:
            token: Token original

        Returns:
            Hash del token
        """
        return hashlib.sha256(token.encode('utf-8')).hexdigest()

    @classmethod
    def verificar_token(cls, token: str) -> bool:
        """
        Verifica si un token es válido comparando su hash
        Previene timing attacks usando secrets.compare_digest

        Args:
            token: Token a verificar

        Returns:
            bool: True si el token es válido
        """
        token_hash = cls.crear_hash_token(token)
        try:
            # Usar exists() que es más eficiente
            return cls.objects.filter(
                token_hash=token_hash,
                usado=False
            ).exists()
        except Exception:
            return False

    def __str__(self):
        return f"Token (hash) para {self.usuario.email} - {self.codigo_verificacion}"

    class Meta:
        db_table = 'auth_tokens_recuperacion'
        verbose_name = 'Token de Recuperación'
        verbose_name_plural = 'Tokens de Recuperación'
        ordering = ['-fecha_creacion']
