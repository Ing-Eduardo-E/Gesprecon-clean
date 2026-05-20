"""Tests del context manager de tenant."""

import uuid

import pytest
from gesprecon_commons import (
    TenantNotActiveError,
    get_current_tenant_id,
    require_current_tenant_id,
    tenant_context,
)


class TestTenantContext:
    def test_sin_contexto_es_none(self):
        assert get_current_tenant_id() is None

    def test_activacion(self):
        tid = uuid.uuid4()
        with tenant_context(tid):
            assert get_current_tenant_id() == tid

    def test_restauracion_al_salir(self):
        tid = uuid.uuid4()
        with tenant_context(tid):
            pass
        assert get_current_tenant_id() is None

    def test_anidado(self):
        outer = uuid.uuid4()
        inner = uuid.uuid4()
        with tenant_context(outer):
            assert get_current_tenant_id() == outer
            with tenant_context(inner):
                assert get_current_tenant_id() == inner
            assert get_current_tenant_id() == outer
        assert get_current_tenant_id() is None


class TestRequireCurrentTenantId:
    def test_levanta_si_no_activo(self):
        with pytest.raises(TenantNotActiveError):
            require_current_tenant_id()

    def test_devuelve_uuid_si_activo(self):
        tid = uuid.uuid4()
        with tenant_context(tid):
            assert require_current_tenant_id() == tid
