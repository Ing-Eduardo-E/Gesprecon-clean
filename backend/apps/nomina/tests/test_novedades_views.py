from apps.nomina.infrastructure.models.novedades import Novedad
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class NovedadAprobarRechazarTest(TestCase):
    """Verifica que aprobar/rechazar asignen estados válidos del modelo."""

    def setUp(self):
        from apps.comun.models import Empresa
        self.empresa = Empresa.objects.first()
        if not self.empresa:
            self.skipTest('No hay empresa en BD de test')

        self.user = User.objects.create_user(
            username='tester_novedades',
            password='testpass123',
        )
        self.user.empresa = self.empresa
        self.user.save()

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        from apps.nomina.infrastructure.models.empleados import Empleado
        from apps.nomina.infrastructure.models.nomina import PeriodoNomina
        empleado = Empleado.objects.filter(empresa=self.empresa, estado='activo').first()
        if not empleado:
            self.skipTest('No hay empleados activos')

        periodo = PeriodoNomina.objects.filter(empresa=self.empresa).first()
        if not periodo:
            self.skipTest('No hay períodos de nómina')

        self.novedad = Novedad.objects.create(
            empresa=self.empresa,
            empleado=empleado,
            periodo=periodo,
            tipo='bonificacion',
            categoria='devengado',
            valor=500000,
            fecha_inicio=periodo.fecha_inicio,
            estado='pendiente',
        )

    def test_aprobar_cambia_estado_a_activa(self):
        url = f'/api/nomina/novedades/{self.novedad.id}/aprobar/'
        response = self.client.post(url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.novedad.refresh_from_db()
        self.assertEqual(self.novedad.estado, 'activa')

    def test_rechazar_cambia_estado_a_cancelada(self):
        url = f'/api/nomina/novedades/{self.novedad.id}/rechazar/'
        response = self.client.post(url, {'motivo': 'No aplica'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.novedad.refresh_from_db()
        self.assertEqual(self.novedad.estado, 'cancelada')

    def test_aprobar_no_falla_por_campos_inexistentes(self):
        """aprobado_por y fecha_aprobacion no existen en el modelo."""
        url = f'/api/nomina/novedades/{self.novedad.id}/aprobar/'
        response = self.client.post(url, {}, format='json')
        self.assertNotEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
