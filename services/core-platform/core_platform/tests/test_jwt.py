"""Tests del JWTAuthentication."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.test import RequestFactory, TestCase
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.request import Request

from core_platform.auth.jwt_validator import JWTAuthentication
from core_platform.testing import inject_jwks_singleton, make_jwt


class JWTAuthenticationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        inject_jwks_singleton()

    def setUp(self):
        self.auth = JWTAuthentication()
        self.factory = RequestFactory()

    def _req(self, token: str) -> Request:
        wsgi = self.factory.get("/api/empresas/", HTTP_AUTHORIZATION=f"Bearer {token}")
        return Request(wsgi)

    def test_token_valido_autentica(self):
        token = make_jwt(scopes=["empresas:read"])
        result = self.auth.authenticate(self._req(token))
        self.assertIsNotNone(result)
        user, payload = result
        self.assertTrue(user.is_authenticated)
        self.assertEqual(user.scopes, ["empresas:read"])
        self.assertEqual(payload["iss"], settings.JWT_ISSUER)

    def test_sin_authorization_retorna_none(self):
        wsgi = self.factory.get("/api/empresas/")
        result = self.auth.authenticate(Request(wsgi))
        self.assertIsNone(result)

    def test_token_expirado_falla(self):
        token = make_jwt(expired=True)
        with self.assertRaises(AuthenticationFailed) as ctx:
            self.auth.authenticate(self._req(token))
        self.assertIn("expirado", str(ctx.exception).lower())

    def test_issuer_invalido_falla(self):
        token = make_jwt(issuer="https://otro.invalido")
        with self.assertRaises(AuthenticationFailed):
            self.auth.authenticate(self._req(token))

    def test_audience_invalida_falla(self):
        token = make_jwt(audience="otra-api")
        with self.assertRaises(AuthenticationFailed):
            self.auth.authenticate(self._req(token))

    def test_kid_desconocido_falla(self):
        token = make_jwt(kid="kid-inexistente")
        with self.assertRaises(AuthenticationFailed):
            self.auth.authenticate(self._req(token))

    def test_token_malformado_falla(self):
        with self.assertRaises(AuthenticationFailed):
            self.auth.authenticate(self._req("no-es-un-jwt"))

    def test_tenant_id_se_propaga_a_remote_user(self):
        tid = str(uuid.uuid4())
        token = make_jwt(tenant_id=tid)
        user, _ = self.auth.authenticate(self._req(token))
        self.assertEqual(str(user.tenant_id), tid)
