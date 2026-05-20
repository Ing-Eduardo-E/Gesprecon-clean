"""URLs read-only montadas bajo `/api/core/`.

Public read-only (F3.1):
    GET  /api/core/users/, /api/core/users/{id}/
    GET  /api/core/tenants/, /api/core/tenants/{id}/

Internas (F3.2 — requieren JWT + scope iam.admin + X-Internal-Token):
    POST /api/core/tenants/internal/sync/
    POST /api/core/tenants/internal/refresh/
    GET  /api/core/tenants/internal/domains/
"""

from __future__ import annotations

from django.urls import path
from rest_framework.routers import DefaultRouter

from user_readmodel.internal_views import (
    InternalDomainsListView,
    InternalTenantsRefreshView,
    InternalTenantsSyncView,
)
from user_readmodel.views import TenantReadViewSet, UserReadViewSet

app_name = "user_readmodel"

router = DefaultRouter()
router.register("users", UserReadViewSet, basename="user-read")
router.register("tenants", TenantReadViewSet, basename="tenant-read")

urlpatterns = router.urls + [
    path("tenants/internal/sync/",
         InternalTenantsSyncView.as_view(), name="tenants-internal-sync"),
    path("tenants/internal/refresh/",
         InternalTenantsRefreshView.as_view(), name="tenants-internal-refresh"),
    path("tenants/internal/domains/",
         InternalDomainsListView.as_view(), name="tenants-internal-domains"),
]
