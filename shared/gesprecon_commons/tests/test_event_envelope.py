"""Tests del envelope de eventos."""

import uuid

import pytest
from gesprecon_commons import EventEnvelope, build_event
from pydantic import ValidationError


class TestEventEnvelope:
    def test_construccion_minima(self):
        env = EventEnvelope(
            event_type="core.tenant.provisioned.v1",
            tenant_id=uuid.uuid4(),
            producer="core-platform",
            data={"empresa_id": str(uuid.uuid4())},
        )
        assert env.event_type == "core.tenant.provisioned.v1"
        assert isinstance(env.event_id, uuid.UUID)
        assert env.occurred_at.tzinfo is not None
        assert env.schema_version == "1.0.0"

    def test_extra_forbid(self):
        with pytest.raises(ValidationError):
            EventEnvelope(  # type: ignore[call-arg]
                event_type="x",
                tenant_id=uuid.uuid4(),
                producer="p",
                data={},
                campo_extra="no permitido",
            )

    def test_to_broker_dict(self):
        tid = uuid.uuid4()
        env = EventEnvelope(
            event_type="iam.usuario.creado.v1",
            tenant_id=tid,
            producer="iam-service",
            data={"usuario_id": "abc"},
        )
        d = env.to_broker_dict()
        assert d["tenant_id"] == str(tid)
        assert d["event_type"] == "iam.usuario.creado.v1"
        assert d["producer"] == "iam-service"
        assert d["data"] == {"usuario_id": "abc"}
        assert "T" in d["occurred_at"]  # ISO-8601


class TestBuildEvent:
    def test_helper_construye_envelope(self):
        tid = uuid.uuid4()
        env = build_event(
            event_type="core.vigencia.cerrada.v1",
            tenant_id=tid,
            producer="core-platform",
            data={"vigencia_id": "uuid", "anio": 2026},
        )
        assert isinstance(env, EventEnvelope)
        assert env.tenant_id == tid
        assert env.data["anio"] == 2026

    def test_trace_id_opcional(self):
        env = build_event(
            event_type="x.y.z.v1",
            tenant_id=uuid.uuid4(),
            producer="p",
            data={},
            trace_id="otel-trace-abc",
        )
        assert env.trace_id == "otel-trace-abc"
