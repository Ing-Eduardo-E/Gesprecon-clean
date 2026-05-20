"""Tests de acciones cerrar/abrir vigencia (validaciones 409)."""

from __future__ import annotations

import datetime as dt
import uuid

from django.urls import reverse  # noqa: F401
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from core_platform.testing import (
    auth_header,
    inject_jwks_singleton,
    make_jwt,
)
from tenants.models import Empresa, EmpresaDomain
from vigencias.models import EstadoVigencia, VigenciaFiscal


class VigenciaActionsTests(TenantTestCase):
    """Usa TenantTestCase para crear un schema real (TENANT app)."""

    @classmethod
    def get_test_schema_name(cls):
        return "tenant_actions"

    @classmethod
    def setup_tenant(cls, tenant: Empresa):
        tenant.nombre = f"Empresa Actions {uuid.uuid4().hex[:6]}"
        tenant.nit = f"9{str(uuid.uuid4().int)[:8]}-1"
        tenant.tipo = "PUBLICA"
        tenant.departamento = "CUNDINAMARCA"
        tenant.ciudad = "Bogotá"
        tenant.codigo_dane_municipio = "11001"
        tenant.email = "test-tenant@gesprecon.local"
        return tenant

    @classmethod
    def setup_domain(cls, domain: EmpresaDomain):
        domain.is_primary = True
        return domain

    @classmethod
    def get_test_tenant_domain(cls):
        return "tenant-actions.localhost"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        inject_jwks_singleton()

    @classmethod
    def tearDownClass(cls):
        # Workaround: el collector de Django consulta tablas tenant desde public.
        # Drop schema + DELETE crudo de empresas/domains para evitar cascade.
        from django.db import connection
        connection.set_schema_to_public()
        with connection.cursor() as cur:
            cur.execute(f'DROP SCHEMA IF EXISTS "{cls.tenant.schema_name}" CASCADE')
            cur.execute('DELETE FROM empresas_dominios WHERE tenant_id = %s', [str(cls.tenant.pk)])
            cur.execute('DELETE FROM empresas WHERE id = %s', [str(cls.tenant.pk)])
        cls.remove_allowed_test_domain()

    def setUp(self):
        super().setUp()
        self.client = TenantClient(self.tenant)
        self.token = make_jwt(scopes=["vigencias:read", "vigencias:write"])
        self.headers = auth_header(self.token, host=self.get_test_tenant_domain())

    def _crear_vigencia(self, *, anio: int, estado: str = EstadoVigencia.FUTURA):
        return VigenciaFiscal.objects.create(
            empresa_id=self.tenant.id,
            anio=anio,
            estado=estado,
            fecha_apertura=dt.date(anio, 1, 1),
        )

    def test_cerrar_vigencia_ya_cerrada_retorna_409(self):
        vig = self._crear_vigencia(anio=2030, estado=EstadoVigencia.CERRADA)
        url = f"/api/vigencias/{vig.id}/cerrar/"
        resp = self.client.post(url, **self.headers)
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["error"], "already_closed")

    def test_abrir_vigencia_ya_abierta_retorna_409(self):
        vig = self._crear_vigencia(anio=2031, estado=EstadoVigencia.ABIERTA)
        resp = self.client.post(f"/api/vigencias/{vig.id}/abrir/", **self.headers)
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["error"], "already_open")

    def test_abrir_con_otra_vigencia_ya_abierta_retorna_409(self):
        self._crear_vigencia(anio=2032, estado=EstadoVigencia.ABIERTA)
        otra = self._crear_vigencia(anio=2033, estado=EstadoVigencia.CERRADA)
        resp = self.client.post(f"/api/vigencias/{otra.id}/abrir/", **self.headers)
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["error"], "conflict")

    def test_cerrar_vigencia_abierta_funciona(self):
        vig = self._crear_vigencia(anio=2034, estado=EstadoVigencia.ABIERTA)
        resp = self.client.post(f"/api/vigencias/{vig.id}/cerrar/", **self.headers)
        self.assertEqual(resp.status_code, 200)
        vig.refresh_from_db()
        self.assertEqual(vig.estado, EstadoVigencia.CERRADA)
        self.assertIsNotNone(vig.fecha_cierre)
