"""URLs de organizations — montadas en ``/api/iam/``."""

from __future__ import annotations

from rest_framework.routers import DefaultRouter

from organizations.views import OrganizationViewSet

app_name = "organizations"

router = DefaultRouter()
router.register("organizations", OrganizationViewSet, basename="organization")

urlpatterns = router.urls
