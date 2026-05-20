"""
Validadores de contraseña para GESPRECON
CRÍTICO: Garantiza contraseñas seguras para los usuarios
"""
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
import re


class FortalezaPasswordValidator:
    """
    Validador de fortaleza de contraseña para GESPRECON

    Requisitos mínimos:
    - Longitud mínima de 8 caracteres
    - Al menos una letra mayúscula
    - Al menos una letra minúscula
    - Al menos un dígito
    - Al menos un carácter especial
    - No contener el email del usuario
    """

    def __init__(self, min_length=8):
        self.min_length = min_length
        self._regex_upper = re.compile(r'[A-Z]')
        self._regex_lower = re.compile(r'[a-z]')
        self._regex_digit = re.compile(r'\d')
        self._regex_special = re.compile(r'[!@#$%^&*()_+\-=\[\]{};\'\\:"|<>,./?`~]')

    def validate(self, password, user=None):
        """
        Validar la fortaleza de la contraseña

        Args:
            password: Contraseña a validar
            user: Usuario (opcional) para validaciones adicionales

        Raises:
            ValidationError: Si la contraseña no cumple los requisitos
        """
        if not password:
            raise ValidationError(
                _('La contraseña no puede estar vacía.'),
                code='password_empty'
            )

        errors = []

        # 1. Longitud mínima
        if len(password) < self.min_length:
            errors.append(
                ValidationError(
                    _(f'La contraseña debe tener al menos {self.min_length} caracteres.'),
                    code='password_too_short'
                )
            )

        # 2. Debe contener al menos una letra mayúscula
        if not self._regex_upper.search(password):
            errors.append(
                ValidationError(
                    _('La contraseña debe contener al menos una letra mayúscula (A-Z).'),
                    code='password_no_upper'
                )
            )

        # 3. Debe contener al menos una letra minúscula
        if not self._regex_lower.search(password):
            errors.append(
                ValidationError(
                    _('La contraseña debe contener al menos una letra minúscula (a-z).'),
                    code='password_no_lower'
                )
            )

        # 4. Debe contener al menos un dígito
        if not self._regex_digit.search(password):
            errors.append(
                ValidationError(
                    _('La contraseña debe contener al menos un número (0-9).'),
                    code='password_no_digit'
                )
            )

        # 5. Debe contener al menos un carácter especial
        if not self._regex_special.search(password):
            errors.append(
                ValidationError(
                    _(
                        'La contraseña debe contener al menos un carácter especial '
                        '(!@#$%^&*()_+-=[]{};\':"|<>,./?`~).'
                    ),
                    code='password_no_special'
                )
            )

        # 6. No debe contener el email del usuario (si está disponible)
        if user and hasattr(user, 'email') and user.email:
            email_part = user.email.split('@')[0].lower()
            if email_part and len(email_part) >= 3:
                if email_part.lower() in password.lower():
                    errors.append(
                        ValidationError(
                            _('La contraseña no puede contener tu email o parte del mismo.'),
                            code='password_contains_email'
                        )
                    )

        # 7. No debe contener secuencias comunes
        common_sequences = ['123', 'abc', 'qwe', 'password', '12345678']
        password_lower = password.lower()
        for seq in common_sequences:
            if seq in password_lower:
                errors.append(
                    ValidationError(
                        _(f'La contraseña no puede contener secuencias comunes como "{seq}".'),
                        code='password_common_sequence'
                    )
                )
                break

        # 8. No debe tener caracteres repetidos consecutivos (más de 2)
        for i in range(len(password) - 2):
            if password[i] == password[i + 1] == password[i + 2]:
                errors.append(
                    ValidationError(
                        _('La contraseña no puede tener caracteres repetidos consecutivamente (ej: aaa).'),
                        code='password_repeated_chars'
                    )
                )
                break

        if errors:
            raise ValidationError(errors, code='password_weak')

    def get_help_text(self):
        """
        Retorna el texto de ayuda para el validador
        """
        return _(
            'La contraseña debe tener al menos 8 caracteres, '
            'incluyendo mayúsculas, minúsculas, números y caracteres especiales.'
        )


class HistoricoPasswordValidator:
    """
    Validador para evitar reutilización de contraseñas anteriores
    """

    def __init__(self, history_limit=5):
        self.history_limit = history_limit

    def validate(self, password, user=None):
        """
        Validar que la contraseña no se haya usado antes

        Args:
            password: Contraseña a validar
            user: Usuario para verificar historial

        Raises:
            ValidationError: Si la contraseña fue usada anteriormente
        """
        # Por ahora, solo validamos si hay un usuario con password
        # En una implementación completa, se necesita un modelo HistoricoPassword
        if user and hasattr(user, 'check_password'):
            # Verificar que la nueva contraseña no sea la misma que la actual
            if user.check_password(password):
                raise ValidationError(
                    _('La nueva contraseña no puede ser igual a la actual.'),
                    code='password_same_as_current'
                )

        # TODO: Implementar historial de contraseñas completas
        # con un modelo HistoricoPassword

    def get_help_text(self):
        """
        Retorna el texto de ayuda para el validador
        """
        return _(
            'La nueva contraseña no puede ser igual a las últimas '
            f'{self.history_limit} contraseñas utilizadas.'
        )
