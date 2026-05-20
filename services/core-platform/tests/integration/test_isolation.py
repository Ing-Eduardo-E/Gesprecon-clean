"""Test de aislamiento multi-tenant: datos TENANT no leak entre schemas."""

from __future__ import annotations

import uuid

from django.db import connection
from django_tenants.test.cases import TenantTestCase
from django_tenants.utils import schema_context

from tenants.models import Empresa, EmpresaDomain
from vigencias.models import EstadoVigencia, VigenciaFiscal


class MultiTenantIsolationTests(TenantTestCase):
    @classmethod
    def get_test_schema_name(cls):
        return "iso_a"

    @classmethod
    def get_test_tenant_domain(cls):
        return "tenant-iso-a.localhost"

    @classmethod
    def setup_tenant(cls, tenant: Empresa):
        tenant.nombre = f"Empresa Iso A {uuid.uuid4().hex[:6]}"
        tenant.nit = f"9{str(uuid.uuid4().int)[:8]}-1"
        tenant.tipo = "PUBLICA"
        tenant.departamento = "CUNDINAMARCA"
        tenant.ciudad = "Bogotá"
        tenant.codigo_dane_municipio = "11001"
        tenant.email = "iso-a@gesprecon.local"
        return tenant

    @classmethod
    def setup_domain(cls, domain: EmpresaDomain):
        domain.is_primary = True
        return domain

    @classmethod
    def tearDownClass(cls):
        # Workaround: el collector de Django consulta tablas tenant desde public.
        # Drop schema + DELETE crudo de empresas/domains para evitar cascade.
        from django.db import connection
        connection.set_schema_to_public()
        ids = [str(cls.tenant.pk)]
        schemas = [cls.tenant.schema_name]
        if getattr(cls, "_tenant_b_id", None):
            ids.append(str(cls._tenant_b_id))
            schemas.append(cls._tenant_b_schema)
        with connection.cursor() as cur:
            for schema in schemas:
                cur.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            for tid in ids:
                cur.execute('DELETE FROM empresas_dominios WHERE tenant_id = %s', [tid])
                cur.execute('DELETE FROM empresas WHERE id = %s', [tid])
        cls.remove_allowed_test_domain()

    def setUp(self):
        super().setUp()
        # Crear segundo tenant en runtime
        from django.db import transaction
        with schema_context("public"):
            self.tenant_b = Empresa(
                schema_name=f"iso_b_{uuid.uuid4().hex[:8]}",
                nit=f"8{str(uuid.uuid4().int)[:8]}-2",
                tipo="PUBLICA",
                departamento="CUNDINAMARCA",
                ciudad="Bogotá",
                codigo_dane_municipio="11001",
                email="iso-b@gesprecon.local",
                razon_social="Tenant B Test",
            )
            self.tenant_b.save()
            EmpresaDomain.objects.create(
                domain=f"{self.tenant_b.schema_name}.localhost",
                tenant=self.tenant_b,
                is_primary=True,
            )
            type(self)._tenant_b_id = self.tenant_b.id
            type(self)._tenant_b_schema = self.tenant_b.schema_name

    def test_vigencia_creada_en_a_no_visible_en_b(self):
        with schema_context(self.tenant.schema_name):
            VigenciaFiscal.objects.create(
                empresa_id=self.tenant.id,
                anio=2040,
                estado=EstadoVigencia.ABIERTA,
            )
            count_a = VigenciaFiscal.objects.filter(anio=2040).count()

        with schema_context(self.tenant_b.schema_name):
            count_b = VigenciaFiscal.objects.filter(anio=2040).count()

        self.assertEqual(count_a, 1)
        self.assertEqual(count_b, 0)

    def test_empresa_es_shared_visible_desde_ambos_schemas(self):
        with schema_context(self.tenant.schema_name):
            visible_a = Empresa.objects.filter(id=self.tenant_b.id).exists()

        with schema_context(self.tenant_b.schema_name):
            visible_b = Empresa.objects.filter(id=self.tenant.id).exists()

        self.assertTrue(visible_a, "Empresa (SHARED) debería ser visible desde schema A")
        self.assertTrue(visible_b, "Empresa (SHARED) debería ser visible desde schema B")
