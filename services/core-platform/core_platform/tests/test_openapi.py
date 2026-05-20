"""Test smoke del schema OpenAPI generado por drf-spectacular."""

from __future__ import annotations

import yaml
from django.test import TestCase
from django.test.utils import override_settings

from core_platform.testing import ensure_public_tenant


@override_settings(ALLOWED_HOSTS=["*"])
class OpenAPISchemaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ensure_public_tenant()

    def test_schema_endpoint_devuelve_200(self):
        resp = self.client.get("/api/schema/", HTTP_HOST="public.localhost")
        self.assertEqual(resp.status_code, 200)

    def test_schema_contiene_paths_y_components_minimos(self):
        resp = self.client.get("/api/schema/", HTTP_HOST="public.localhost")
        self.assertEqual(resp.status_code, 200)
        schema = yaml.safe_load(resp.content)

        self.assertIn("paths", schema)
        self.assertIn("components", schema)

        paths = schema["paths"]
        # ≥ 22 endpoints documentados
        self.assertGreaterEqual(len(paths), 22, f"Solo {len(paths)} paths")

        # Algunos endpoints obligatorios
        expected_substrings = [
            "/api/empresas/",
            "/api/departamentos/",
            "/api/municipios/",
            "/api/catalogos-entidades/",
            "/api/vigencias/",
            "/api/festivos/",
        ]
        for sub in expected_substrings:
            self.assertTrue(
                any(sub in p for p in paths),
                f"No se encontró ningún path que contenga {sub!r}",
            )

        schemas = schema["components"].get("schemas", {})
        self.assertGreaterEqual(
            len(schemas), 20,
            f"Solo {len(schemas)} schemas en components",
        )
