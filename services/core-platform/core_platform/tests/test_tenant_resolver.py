"""Tests del TenantResolverMiddleware (404 JSON, hosts públicos, paths exentos)."""

from __future__ import annotations

from unittest.mock import MagicMock

from django.http import HttpResponse
from django.test import RequestFactory, TestCase

from core_platform.middleware.tenant_resolver import TenantResolverMiddleware


class TenantResolverMiddlewareTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.inner = MagicMock(return_value=HttpResponse("ok"))
        self.mw = TenantResolverMiddleware(self.inner)

    def _request(self, path: str, host: str = "testserver"):
        return self.factory.get(path, HTTP_HOST=host)

    def test_path_exento_healthz_pasa_aunque_host_desconocido(self):
        resp = self.mw(self._request("/healthz", host="xyz.invalido"))
        self.assertEqual(resp.status_code, 200)
        self.inner.assert_called_once()

    def test_path_exento_admin_pasa(self):
        resp = self.mw(self._request("/admin/login/"))
        self.assertEqual(resp.status_code, 200)

    def test_path_exento_api_schema_pasa(self):
        resp = self.mw(self._request("/api/schema/"))
        self.assertEqual(resp.status_code, 200)

    def test_host_publico_localhost_pasa(self):
        resp = self.mw(self._request("/api/empresas/", host="localhost"))
        self.assertEqual(resp.status_code, 200)

    def test_host_publico_testserver_pasa(self):
        resp = self.mw(self._request("/api/empresas/", host="testserver"))
        self.assertEqual(resp.status_code, 200)

    def test_host_publico_127_0_0_1_pasa(self):
        resp = self.mw(self._request("/api/empresas/", host="127.0.0.1"))
        self.assertEqual(resp.status_code, 200)

    def test_host_desconocido_404_json(self):
        resp = self.mw(self._request("/api/empresas/", host="desconocido.invalido"))
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp["Content-Type"], "application/json")
        import json
        data = json.loads(resp.content)
        self.assertEqual(data["detail"], "Tenant not found")
        self.assertEqual(data["host"], "desconocido.invalido")
        self.inner.assert_not_called()

    def test_host_con_puerto_strippea_para_validacion(self):
        resp = self.mw(self._request("/api/empresas/", host="localhost:8000"))
        self.assertEqual(resp.status_code, 200)
