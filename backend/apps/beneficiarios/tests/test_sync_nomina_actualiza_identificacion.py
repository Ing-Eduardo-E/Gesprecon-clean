"""
F3.6.3 Bloque D — Cambios de identificación del Beneficiario.

``tipo_identificacion`` y ``numero_identificacion`` son ``@property`` en
Empleado (se leen desde Beneficiario). El servicio no escribe nada pero
no debe romper.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_sync_nomina_actualiza_identificacion -v 2 --keepdb
"""

from __future__ import annotations

import datetime
from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.beneficiarios.domain.services.sync_nomina import (
    sincronizar_empleado_si_existe,
)
from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa
from apps.nomina.infrastructure.models.empleados import Empleado

_User: Any = get_user_model()
_SEQ = [831_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363D-ID {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"id{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _empleado_con_beneficiario(empresa: Empresa, tipo_id="CC", nid=None):
    n = _nxt()
    beneficiario = Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion=tipo_id,
        numero_identificacion=nid or str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        clase_empleado="CARRERA_ADMINISTRATIVA",
        primer_nombre="PEDRO",
        primer_apellido="GIL",
        direccion="Calle 80 No 10-20 Bogotá",
        created_by="test",
    )
    empleado = Empleado.objects.create(
        empresa=empresa,
        beneficiario=beneficiario,
        codigo=f"E{n}",
        cargo="Auxiliar",
        tipo_contrato=Empleado.TipoContrato.PROVISIONAL,
        fecha_ingreso=datetime.date(2024, 6, 1),
        salario_base=Decimal("2000000.00"),
    )
    return beneficiario, empleado


class SyncNominaActualizaIdentificacionTests(TestCase):
    def test_servicio_ignora_campos_identificacion(self):
        empresa = _empresa()
        beneficiario, _empleado = _empleado_con_beneficiario(empresa)
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["tipo_identificacion", "numero_identificacion"],
        )
        self.assertFalse(result["sincronizado"])
        self.assertEqual(result["motivo"], "nada_que_sincronizar")

    def test_property_en_empleado_refleja_cambio_de_identificacion(self):
        empresa = _empresa()
        beneficiario, empleado = _empleado_con_beneficiario(empresa, nid="1111111")
        beneficiario.numero_identificacion = "2222222"
        beneficiario.save(update_fields=["numero_identificacion"])
        empleado.refresh_from_db()
        self.assertEqual(empleado.numero_identificacion, "2222222")
        self.assertEqual(empleado.tipo_identificacion, "CC")

    def test_sin_empleado_vinculado_no_sincroniza(self):
        empresa = _empresa()
        n = _nxt()
        beneficiario = Beneficiario.objects.create(
            empresa=empresa,
            tipo_identificacion="CC",
            numero_identificacion=str(n),
            tipo_persona="NATURAL",
            tipo_beneficiario="EMPLEADO",
            clase_empleado="CARRERA_ADMINISTRATIVA",
            primer_nombre="SIN",
            primer_apellido="VINCULO",
            direccion="Calle 80 No 10-20 Bogotá",
            created_by="test",
        )
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["tipo_cuenta", "numero_cuenta"],
        )
        self.assertFalse(result["sincronizado"])
        self.assertEqual(result["motivo"], "sin_empleado")
