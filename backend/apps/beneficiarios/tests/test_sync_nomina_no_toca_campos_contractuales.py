"""
F3.6.3 Bloque D — El servicio NO toca campos contractuales del Empleado.

Aunque el caller los liste por error en ``campos_cambiados``, el servicio
debe descartarlos antes de invocar ``save()``. Los campos contractuales
viven exclusivamente en el dominio nómina.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_sync_nomina_no_toca_campos_contractuales -v 2 --keepdb
"""

from __future__ import annotations

import datetime
from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.beneficiarios.domain.services.sync_nomina import (
    CAMPOS_CONTRACTUALES,
    sincronizar_empleado_si_existe,
)
from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa
from apps.nomina.infrastructure.models.empleados import Empleado

_User: Any = get_user_model()
_SEQ = [833_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363D-CTR {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"ctr{n}@test.co",
        ciudad="Bogota D.C.",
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
        primer_nombre="ROCIO",
        primer_apellido="CONTRATO",
        direccion="Calle 80 No 10-20 Bogotá",
        tipo_cuenta="AHORROS",
        numero_cuenta="333333333",
        created_by="test",
    )
    empleado = Empleado.objects.create(
        empresa=empresa,
        beneficiario=beneficiario,
        codigo=f"E{n}",
        cargo="Director",
        tipo_contrato=Empleado.TipoContrato.CARRERA_ADMINISTRATIVA,
        fecha_ingreso=datetime.date(2024, 1, 1),
        salario_base=Decimal("8000000.00"),
        tipo_cuenta="AHORROS",
        numero_cuenta="333333333",
    )
    return beneficiario, empleado


class SyncNominaNoTocaContractualesTests(TestCase):
    def test_constantes_incluyen_campos_clave(self):
        for campo in ("cargo", "salario_base", "tipo_contrato", "fecha_ingreso"):
            self.assertIn(campo, CAMPOS_CONTRACTUALES)

    def test_pasar_cargo_no_modifica_empleado(self):
        empresa = _empresa()
        beneficiario, empleado = _empleado_con_beneficiario(empresa)
        cargo_original = empleado.cargo
        salario_original = empleado.salario_base
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["cargo", "salario_base", "tipo_contrato"],
        )
        self.assertFalse(result["sincronizado"])
        self.assertEqual(result["motivo"], "nada_que_sincronizar")
        empleado.refresh_from_db()
        self.assertEqual(empleado.cargo, cargo_original)
        self.assertEqual(empleado.salario_base, salario_original)

    def test_pasar_mix_contractual_y_bancario_solo_sincroniza_bancario(self):
        empresa = _empresa()
        beneficiario, empleado = _empleado_con_beneficiario(empresa)
        beneficiario.numero_cuenta = "444444444"
        beneficiario.save(update_fields=["numero_cuenta"])
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["cargo", "salario_base", "numero_cuenta", "fecha_ingreso"],
        )
        self.assertTrue(result["sincronizado"])
        self.assertEqual(result["campos"], ["numero_cuenta"])
        empleado.refresh_from_db()
        self.assertEqual(empleado.numero_cuenta, "444444444")
        # cargo y salario intactos
        self.assertEqual(empleado.cargo, "Director")
        self.assertEqual(empleado.salario_base, Decimal("8000000.00"))

    def test_banco_excluido_aunque_se_liste(self):
        empresa = _empresa()
        beneficiario, empleado = _empleado_con_beneficiario(empresa)
        banco_empleado_antes = empleado.banco_id
        result = sincronizar_empleado_si_existe(
            beneficiario,
            campos_cambiados=["banco", "banco_id"],
        )
        self.assertFalse(result["sincronizado"])
        empleado.refresh_from_db()
        self.assertEqual(empleado.banco_id, banco_empleado_antes)
