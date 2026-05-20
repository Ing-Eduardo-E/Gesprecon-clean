"""Demo manual end-to-end — ejecutar con:

    DJANGO_SETTINGS_MODULE=iam_service.settings.test \
    uv run --package iam-service python -m tests.manual_demo

Genera un usuario, hace login, refresca, decodifica los JWT y muestra el
documento JWKS publicado. Útil para tomar capturas en el reporte de B3.
"""

from __future__ import annotations

import json
import os
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "iam_service.settings.test")

import django  # noqa: E402

django.setup()

from django.test.utils import setup_test_environment  # noqa: E402
from django.test.runner import DiscoverRunner  # noqa: E402

# Crear DB en memoria.
_runner = DiscoverRunner(verbosity=0, interactive=False)
setup_test_environment()
_old_config = _runner.setup_databases()

try:
    import jwt  # noqa: E402
    from rest_framework.test import APIClient  # noqa: E402

    from jwks.services import build_jwks_payload, ensure_active_key  # noqa: E402
    from roles.models import Role, UserRole  # noqa: E402
    from users.models import User  # noqa: E402

    active = ensure_active_key()
    print(f"\n[1] Clave activa: kid={active.kid}\n")

    user = User.objects.create_user(
        email="demo@gesprecon.local",
        password="P4ssw0rd-Demo-2026!",
        nombre_completo="Demo Eduardo",
        tenant_id=uuid.uuid4(),
    )
    role, _ = Role.objects.get_or_create(
        code="presupuesto.editor", defaults={"name": "Editor Presupuestal"}
    )
    UserRole.objects.create(user=user, role=role)

    client = APIClient()

    print("[2] POST /auth/login/")
    login = client.post(
        "/auth/login/",
        {"email": user.email, "password": "P4ssw0rd-Demo-2026!"},
        format="json",
    ).json()
    print(json.dumps(login, indent=2)[:500], "...\n")

    access_payload = jwt.decode(
        login["access_token"],
        active.public_key_pem,
        algorithms=["RS256"],
        audience="gesprecon-api",
        issuer="iam.gesprecon.local",
    )
    print("[3] Access decodificado:")
    print(json.dumps(access_payload, indent=2), "\n")

    print("[4] POST /auth/refresh/ (rotación)")
    refresh = client.post(
        "/auth/refresh/",
        {"refresh_token": login["refresh_token"]},
        format="json",
    ).json()
    print(f"    nuevo refresh != viejo: {refresh['refresh_token'] != login['refresh_token']}")
    print("    intentar usar el viejo:",
          client.post('/auth/refresh/', {"refresh_token": login["refresh_token"]},
                      format="json").status_code)

    print("\n[5] POST /auth/logout/ (revoca rotado)")
    out = client.post(
        "/auth/logout/",
        {"refresh_token": refresh["refresh_token"]},
        format="json",
    )
    print(f"    status: {out.status_code}\n")

    print("[6] GET /.well-known/jwks.json")
    print(json.dumps(build_jwks_payload(), indent=2))

finally:
    _runner.teardown_databases(_old_config)
