"""URLs de roles/scopes — montadas en ``/api/iam/``."""

from __future__ import annotations

from rest_framework.routers import DefaultRouter

from roles.views import RoleViewSet, ScopeViewSet

app_name = "roles"

router = DefaultRouter()
router.register("roles", RoleViewSet, basename="role")
router.register("scopes", ScopeViewSet, basename="scope")

urlpatterns = router.urls
