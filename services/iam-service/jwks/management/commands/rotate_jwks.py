"""``python manage.py rotate_jwks`` — rota la clave de firma JWT.

Salida pensada para que un operador pueda copiar el ``kid`` al instante.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from jwks.services import rotate_active_key


class Command(BaseCommand):
    help = "Genera una nueva JWKSKey activa y degrada la anterior a 'previous'."

    def handle(self, *args, **options):
        key = rotate_active_key()
        self.stdout.write(self.style.SUCCESS(f"Nueva clave activa: {key.kid}"))
        self.stdout.write(f"  alg         : {key.alg}")
        self.stdout.write(f"  use         : {key.use}")
        self.stdout.write(f"  activated_at: {key.activated_at.isoformat()}")
