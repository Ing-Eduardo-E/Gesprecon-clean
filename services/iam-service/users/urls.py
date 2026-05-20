"""URLs de users — montadas en ``/api/iam/``."""

from __future__ import annotations

from rest_framework.routers import DefaultRouter

from users.views import UserViewSet

app_name = "users"

router = DefaultRouter()
router.register("users", UserViewSet, basename="user")

urlpatterns = router.urls
