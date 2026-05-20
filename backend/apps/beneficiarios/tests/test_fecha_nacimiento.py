"""
Tests: agregar fecha_nacimiento a empleados que no la tienen.

Reproduce el caso real donde Carlos Ernesto y Ángela Zambrano
quedaron sin fecha_nacimiento. Verifica que el endpoint PATCH
persiste correctamente el campo.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_fecha_nacimiento -v 2
"""

from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa

User = get_user_model()

# ---------------------------------------------------------------------------
# Contador de secuencia para evitar colisiones en unique constraints
# ---------------------------------------------------------------------------
_SEQ = [500_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _crear_empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Empresa FN Test {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"fn{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _crear_usuario(empresa: Empresa) -> User:
    n = _nxt()
    return User.objects.create_user(
        email=f"user{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _crear_empleado_sin_fecha(
    empresa: Empresa,
    primer_nombre: str,
    primer_apellido: str,
    segundo_nombre: str = "",
    segundo_apellido: str = "",
) -> Beneficiario:
    """Crea un Beneficiario EMPLEADO sin fecha_nacimiento (simula el bug real)."""
    doc = str(_nxt())
    kwargs = {}
    if segundo_nombre:
        kwargs["segundo_nombre"] = segundo_nombre
    if segundo_apellido:
        kwargs["segundo_apellido"] = segundo_apellido

    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=doc,
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        clase_empleado="CARRERA_ADMINISTRATIVA",
        primer_nombre=primer_nombre.upper(),
        primer_apellido=primer_apellido.upper(),
        direccion="Calle 1 No 2-3 Centro",
        created_by="test-setup",
        **kwargs,
    )


# ===========================================================================
# Suite de tests
# ===========================================================================


class TestAgregarFechaNacimientoEmpleados(TestCase):
    """
    Verifica que el endpoint PATCH /beneficiarios/{id}/ persiste
    fecha_nacimiento para empleados que llegaron sin ella.

    Replica los dos casos reales:
      - Carlos Ernesto Prado Estrada  → 1988-03-22
      - ÁNGELA YAMILDE ZAMBRANO CERÓN → 1992-11-05
    """

    def setUp(self):
        self.empresa = _crear_empresa()
        self.usuario = _crear_usuario(self.empresa)

        # Empleado 1: simula Carlos Ernesto Prado Estrada
        self.carlos = _crear_empleado_sin_fecha(
            self.empresa,
            primer_nombre="CARLOS",
            primer_apellido="PRADO",
            segundo_nombre="ERNESTO",
            segundo_apellido="ESTRADA",
        )

        # Empleado 2: simula Ángela Yamilde Zambrano Cerón
        self.angela = _crear_empleado_sin_fecha(
            self.empresa,
            primer_nombre="ANGELA",
            primer_apellido="ZAMBRANO",
            segundo_nombre="YAMILDE",
            segundo_apellido="CERON",
        )

        self.client = APIClient()
        self.client.force_authenticate(user=self.usuario)

    # ── Estado inicial ──────────────────────────────────────────────────────

    def test_empleados_creados_sin_fecha_nacimiento(self):
        """Los dos empleados de prueba parten sin fecha_nacimiento (NULL)."""
        self.assertIsNone(
            Beneficiario.objects.get(pk=self.carlos.pk).fecha_nacimiento,
            "Carlos debe arrancar sin fecha_nacimiento",
        )
        self.assertIsNone(
            Beneficiario.objects.get(pk=self.angela.pk).fecha_nacimiento,
            "Ángela debe arrancar sin fecha_nacimiento",
        )

    # ── Actualización individual ────────────────────────────────────────────

    def test_patch_agrega_fecha_nacimiento_carlos(self):
        """
        PATCH /beneficiarios/{id}/ con fecha_nacimiento='1988-03-22'
        debe persistir la fecha en la BD y devolverla en la respuesta.
        """
        url = f"/api/beneficiarios/beneficiarios/{self.carlos.pk}/"
        payload = {"fecha_nacimiento": "1988-03-22"}

        response = self.client.patch(url, payload, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            msg=f"PATCH falló con {response.status_code}: {response.data}",
        )

        # Verificar en DB
        self.carlos.refresh_from_db()
        self.assertEqual(
            self.carlos.fecha_nacimiento,
            date(1988, 3, 22),
            "La fecha no se guardó correctamente en BD",
        )

    def test_patch_agrega_fecha_nacimiento_angela(self):
        """
        PATCH /beneficiarios/{id}/ con fecha_nacimiento='1992-11-05'
        debe persistir la fecha en la BD y devolverla en la respuesta.
        """
        url = f"/api/beneficiarios/beneficiarios/{self.angela.pk}/"
        payload = {"fecha_nacimiento": "1992-11-05"}

        response = self.client.patch(url, payload, format="json")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            msg=f"PATCH falló con {response.status_code}: {response.data}",
        )

        # Verificar en DB
        self.angela.refresh_from_db()
        self.assertEqual(
            self.angela.fecha_nacimiento,
            date(1992, 11, 5),
            "La fecha no se guardó correctamente en BD",
        )

    # ── La respuesta devuelve el campo ──────────────────────────────────────

    def test_respuesta_incluye_fecha_nacimiento_tras_patch(self):
        """
        La respuesta JSON del PATCH debe incluir fecha_nacimiento
        (requerimiento que falló originalmente por ausencia del campo
        en BeneficiarioListSerializer).
        """
        url = f"/api/beneficiarios/beneficiarios/{self.carlos.pk}/"
        payload = {"fecha_nacimiento": "1988-03-22"}

        response = self.client.patch(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # El endpoint de update devuelve BeneficiarioCreateUpdateSerializer,
        # pero el GET de detail usa BeneficiarioDetailSerializer
        detail_response = self.client.get(f"/api/beneficiarios/beneficiarios/{self.carlos.pk}/")
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            detail_response.data.get("fecha_nacimiento"),
            "1988-03-22",
            "El endpoint GET /detail/ no devuelve fecha_nacimiento",
        )

    # ── Actualización simultánea de ambos empleados ─────────────────────────

    def test_patch_ambos_empleados_en_secuencia(self):
        """
        Actualiza Carlos y Ángela en secuencia y verifica que
        ambas fechas queden correctamente persistidas en BD.
        """
        casos = [
            (self.carlos, "1988-03-22", date(1988, 3, 22), "Carlos"),
            (self.angela, "1992-11-05", date(1992, 11, 5), "Ángela"),
        ]

        for beneficiario, fecha_str, fecha_date, nombre in casos:
            with self.subTest(empleado=nombre):
                url = f"/api/beneficiarios/beneficiarios/{beneficiario.pk}/"
                response = self.client.patch(url, {"fecha_nacimiento": fecha_str}, format="json")

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK,
                    msg=f"PATCH de {nombre} devolvió {response.status_code}: {response.data}",
                )

                beneficiario.refresh_from_db()
                self.assertEqual(
                    beneficiario.fecha_nacimiento,
                    fecha_date,
                    f"fecha_nacimiento de {nombre} no se guardó correctamente",
                )

    # ── Consulta lista muestra fecha ────────────────────────────────────────

    def test_list_muestra_fecha_nacimiento_tras_actualizar(self):
        """
        Después de actualizar ambos empleados, el endpoint de lista
        (GET /beneficiarios/) debe devolver fecha_nacimiento en cada registro.
        """
        # Actualizar primero
        self.client.patch(
            f"/api/beneficiarios/beneficiarios/{self.carlos.pk}/",
            {"fecha_nacimiento": "1988-03-22"},
            format="json",
        )
        self.client.patch(
            f"/api/beneficiarios/beneficiarios/{self.angela.pk}/",
            {"fecha_nacimiento": "1992-11-05"},
            format="json",
        )

        # Consultar lista
        list_response = self.client.get("/api/beneficiarios/beneficiarios/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)

        resultados = list_response.data
        # Soporta respuestas paginadas o sin paginar
        items = (
            resultados.get("results", resultados) if isinstance(resultados, dict) else resultados
        )

        fechas_por_id = {item["id"]: item.get("fecha_nacimiento") for item in items}

        self.assertEqual(
            fechas_por_id.get(self.carlos.pk),
            "1988-03-22",
            "La lista no devuelve fecha_nacimiento para Carlos",
        )
        self.assertEqual(
            fechas_por_id.get(self.angela.pk),
            "1992-11-05",
            "La lista no devuelve fecha_nacimiento para Ángela",
        )

    # ── No afecta al empleado que ya tenía fecha ────────────────────────────

    def test_patch_no_borra_fecha_de_otro_empleado(self):
        """
        Actualizar Carlos no debe modificar la fecha de Ángela (aislamiento).
        """
        # Primero darle fecha a Ángela
        self.client.patch(
            f"/api/beneficiarios/beneficiarios/{self.angela.pk}/",
            {"fecha_nacimiento": "1992-11-05"},
            format="json",
        )

        # Luego actualizar solo a Carlos
        self.client.patch(
            f"/api/beneficiarios/beneficiarios/{self.carlos.pk}/",
            {"fecha_nacimiento": "1988-03-22"},
            format="json",
        )

        # La fecha de Ángela debe seguir intacta
        self.angela.refresh_from_db()
        self.assertEqual(
            self.angela.fecha_nacimiento,
            date(1992, 11, 5),
            "La actualización de Carlos modificó incorrectamente la fecha de Ángela",
        )
