"""Helpers de multitenancy."""

from __future__ import annotations

import uuid

from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request


def tenant_id_from_request(request: Request) -> uuid.UUID:
    """Devuelve `request.user.tenant_id` o lanza 403 si falta."""
    user = getattr(request, "user", None)
    tenant_id = getattr(user, "tenant_id", None)
    if not isinstance(tenant_id, uuid.UUID):
        raise PermissionDenied("Token sin `tenant_id`.")
    return tenant_id


def user_id_from_request(request: Request) -> uuid.UUID | None:
    user = getattr(request, "user", None)
    raw = getattr(user, "id", None)
    return raw if isinstance(raw, uuid.UUID) else None
