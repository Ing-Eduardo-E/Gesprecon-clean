"""URLs del módulo de autenticación."""

from __future__ import annotations

from django.urls import path

from authn.views import LoginView, LogoutView, RefreshView, RotateJWKSView

app_name = "authn"

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("refresh/", RefreshView.as_view(), name="refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("jwks/rotate/", RotateJWKSView.as_view(), name="jwks-rotate"),
]
