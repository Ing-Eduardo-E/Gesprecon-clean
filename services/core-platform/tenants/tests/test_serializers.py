"""Tests del serializer de Empresa."""

from __future__ import annotations

import uuid

from django.test import TestCase

from tenants.serializers import EmpresaCreateSerializer


def _base_payload(**overrides):
    suffix = str(uuid.uuid4().int)[:8]
    data = {
        "schema_name": f"emp_{suffix}",
        "nombre": "Empresa Test",
        "nit": f"9{suffix}-1",
        "tipo": "PUBLICA",
        "departamento": "CUNDINAMARCA",
        "ciudad": "Bogotá",
        "codigo_dane_municipio": "11001",
        "email": "test@gesprecon.local",
    }
    data.update(overrides)
    return data


class EmpresaCreateSerializerTests(TestCase):
    def test_payload_valido(self):
        ser = EmpresaCreateSerializer(data=_base_payload())
        self.assertTrue(ser.is_valid(), ser.errors)

    def test_nit_rechaza_formato_invalido(self):
        ser = EmpresaCreateSerializer(data=_base_payload(nit="abc-xyz"))
        self.assertFalse(ser.is_valid())
        self.assertIn("nit", ser.errors)

    def test_nit_rechaza_sin_dv(self):
        ser = EmpresaCreateSerializer(data=_base_payload(nit="123456789"))
        self.assertFalse(ser.is_valid())
        self.assertIn("nit", ser.errors)

    def test_schema_name_requerido_en_create(self):
        payload = _base_payload()
        del payload["schema_name"]
        ser = EmpresaCreateSerializer(data=payload)
        self.assertFalse(ser.is_valid())
        self.assertIn("schema_name", ser.errors)

    def test_departamento_invalido_rechazado(self):
        ser = EmpresaCreateSerializer(data=_base_payload(departamento="XYZ_INEXISTENTE"))
        self.assertFalse(ser.is_valid())
        self.assertIn("departamento", ser.errors)

    def test_email_invalido_rechazado(self):
        ser = EmpresaCreateSerializer(data=_base_payload(email="no-es-email"))
        self.assertFalse(ser.is_valid())
        self.assertIn("email", ser.errors)
