"""
F3.6.3 Bloque D — Cambios de nombres del Beneficiario se reflejan en el
Empleado de nómina vía property (no hay copia material que mantener).

El servicio ``sincronizar_empleado_si_existe`` ignora silenciosamente los
campos personales porque viven como ``@property`` en Empleado y se leen
desde Beneficiario.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_sync_nomina_actualiza_nombres -v 2 --keepdb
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
_SEQ = [830_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363D-NOM {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"nom{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _empleado_con_beneficiario(empresa: Empresa) -> tuple[Beneficiario, Empleado]:
    n = _nxt()
    beneficiario = Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        clase_empleado="CARRERA_ADMINISTRATIVA",
        primer_nombre="MARIA",
        primer_apellido="LOPEZ",
        direccion="Calle 80 No 10-20 Bogotá",
        created_by="test",
    )
    empleado = Empleado.objects.create(
        empresa=empresa,
        beneficiario=beneficiario,
        codigo=f"E{n}",
        cargo="Profesional",
        tipo_contrato=Empleado.TipoContrato.CARRERA_ADMINISTRATIVA,
        fecha_ingreso=datetime.date(2024, 1, 1),
        salario_base=Decimal("3000000.00"),
    )
    return beneficiario, empleado


class SyncNominaActualizaNombresTests(TestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.partial_update = BeneficiarioViewSet.as_view({"patch": "partial_update"})

    def test_servicio_ignora_campos_personales_silenciosamente(self):
        beneficiario, _empleado = _empleado_con_beneficiario(self.empresa)
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["primer_nombre", "segundo_apellido"],
        )
        self.assertFalse(result["sincronizado"])
        self.assertEqual(result["campos"], [])
        self.assertEqual(result["motivo"], "nada_que_sincronizar")

    def test_patch_nombres_se_persiste_y_empleado_lee_via_property(self):
        beneficiario, empleado = _empleado_con_beneficiario(self.empresa)
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"primer_nombre": "LUCIA", "primer_apellido": "RAMIREZ"},
            format="json",
        )
        force_authenticate(request, user=self.user)
        response = self.partial_update(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

        beneficiario.refresh_from_db()
        empleado.refresh_from_db()
        self.assertEqual(beneficiario.primer_nombre, "LUCIA")
        # property en Empleado refleja el cambio sin tocar sus columnas
        self.assertIn("LUCIA", empleado.nombre_completo)
