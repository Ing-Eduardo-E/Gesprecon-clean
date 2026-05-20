"""
F3.6.3 Bloque D — Sincronización de datos bancarios Beneficiario → Empleado.

``tipo_cuenta`` y ``numero_cuenta`` SÍ son campos materiales en ambos
modelos y se copian cuando cambian.

``banco`` queda excluido porque Beneficiario apunta a ``CatalogoEntidad``
y Empleado a ``nomina.Banco`` (catálogos distintos).

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_sync_nomina_actualiza_datos_bancarios -v 2 --keepdb
"""

from __future__ import annotations

import datetime
from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.domain.services.sync_nomina import (
    sincronizar_empleado_si_existe,
)
from apps.beneficiarios.models import Beneficiario
from apps.beneficiarios.views.beneficiario_views import BeneficiarioViewSet
from apps.comun.models import Empresa
from apps.nomina.infrastructure.models.empleados import Empleado

_User: Any = get_user_model()
_SEQ = [832_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363D-BAN {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"ban{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _empleado_con_beneficiario(empresa: Empresa):
    n = _nxt()
    beneficiario = Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        clase_empleado="CARRERA_ADMINISTRATIVA",
        primer_nombre="ANA",
        primer_apellido="BANCO",
        direccion="Calle 80 No 10-20 Bogotá",
        tipo_cuenta="AHORROS",
        numero_cuenta="111111111",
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
        tipo_cuenta="AHORROS",
        numero_cuenta="111111111",
    )
    return beneficiario, empleado


class SyncNominaActualizaDatosBancariosTests(TestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.partial_update = BeneficiarioViewSet.as_view({"patch": "partial_update"})

    def test_servicio_copia_numero_cuenta_al_empleado(self):
        beneficiario, empleado = _empleado_con_beneficiario(self.empresa)
        beneficiario.numero_cuenta = "222222222"
        beneficiario.save(update_fields=["numero_cuenta"])
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["numero_cuenta"],
        )
        self.assertTrue(result["sincronizado"])
        self.assertEqual(result["campos"], ["numero_cuenta"])
        empleado.refresh_from_db()
        self.assertEqual(empleado.numero_cuenta, "222222222")

    def test_servicio_copia_tipo_cuenta(self):
        beneficiario, empleado = _empleado_con_beneficiario(self.empresa)
        beneficiario.tipo_cuenta = "CORRIENTE"
        beneficiario.save(update_fields=["tipo_cuenta"])
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["tipo_cuenta"],
        )
        self.assertTrue(result["sincronizado"])
        empleado.refresh_from_db()
        self.assertEqual(empleado.tipo_cuenta, "CORRIENTE")

    def test_patch_endpoint_actualiza_numero_cuenta_en_empleado(self):
        beneficiario, empleado = _empleado_con_beneficiario(self.empresa)
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"numero_cuenta": "999000999"},
            format="json",
        )
        force_authenticate(request, user=self.user)
        response = self.partial_update(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        empleado.refresh_from_db()
        self.assertEqual(empleado.numero_cuenta, "999000999")

    def test_sin_cambio_efectivo_no_invoca_save_extra(self):
        beneficiario, empleado = _empleado_con_beneficiario(self.empresa)
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["numero_cuenta"],
        )
        # numero_cuenta es el mismo → no debe sincronizar
        self.assertFalse(result["sincronizado"])
        self.assertEqual(result["motivo"], "sin_cambios_reales")
