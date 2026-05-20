"""
Validación de email (RFC 5322 simplificado).

No usamos la librería ``email-validator`` para evitar dependencias extra:
basta con un regex razonable + chequeos básicos.
"""

from __future__ import annotations

import re

# RFC 5322 simplificado: local-part @ domain con TLD de al menos 2 chars.
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def validar_email_formato(email: str) -> None:
    """
    Valida formato de email (ya normalizado a minúsculas).

    Raises:
        ValueError: si el formato es inválido.
    """
    if not email:
        return  # Email es opcional; ausencia no es error.
    if len(email) > 254:
        raise ValueError("Email demasiado largo (>254 caracteres)")
    if not _EMAIL_RE.match(email):
        raise ValueError(f"Email inválido: {email!r}")
    # Defensa extra contra puntos consecutivos.
    if ".." in email:
        raise ValueError(f"Email contiene puntos consecutivos: {email!r}")
