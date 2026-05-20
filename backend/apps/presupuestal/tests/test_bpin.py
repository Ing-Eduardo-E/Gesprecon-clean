from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status as http_status
from apps.comun.models import Empresa
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal


class EmpresaUsaBPINTest(TestCase):
    def test_alcaldia_usa_bpin(self):
        e = Empresa(subtipo_entidad='ALCALDIA')
        self.assertTrue(e.usa_bpin)

    def test_gobernacion_usa_bpin(self):
        e = Empresa(subtipo_entidad='GOBERNACION')
        self.assertTrue(e.usa_bpin)

    def test_concejo_no_usa_bpin(self):
        e = Empresa(subtipo_entidad='CONCEJO')
        self.assertFalse(e.usa_bpin)

    def test_eice_no_usa_bpin(self):
        e = Empresa(subtipo_entidad='EICE_ACUEDUCTO')
        self.assertFalse(e.usa_bpin)

    def test_sin_subtipo_no_usa_bpin(self):
        e = Empresa(subtipo_entidad='')
        self.assertFalse(e.usa_bpin)


class RubroBPINTest(TestCase):
    def setUp(self):
        self.empresa = Empresa.objects.create(
            nombre='Alcaldía Test', nit='900000001-1', tipo='PUBLICA',
            subtipo_entidad='ALCALDIA', email='test@alcaldia.gov.co'
        )
        self.rubro_inversion = RubroPresupuestal(
            empresa=self.empresa, vigencia=2025,
            codigo_completo='2.2.01.01.001.01', nivel=7, tipo='C',
            nombre_cuenta='Construcción vías', tipo_presupuesto='GASTO',
            presupuesto_inicial=1000000, created_by='test',
            creado_post_aprobacion=True,
        )
        self.rubro_inversion.save()
        self.rubro_func = RubroPresupuestal(
            empresa=self.empresa, vigencia=2025,
            codigo_completo='2.1.01.01.001.01', nivel=7, tipo='C',
            nombre_cuenta='Sueldo básico', tipo_presupuesto='GASTO',
            presupuesto_inicial=2000000, created_by='test',
            creado_post_aprobacion=True,
        )
        self.rubro_func.save()

    def test_es_inversion_true_para_codigo_22(self):
        self.assertTrue(self.rubro_inversion.es_inversion)

    def test_es_inversion_false_para_funcionamiento(self):
        self.assertFalse(self.rubro_func.es_inversion)

    def test_campos_bpin_nulos_por_defecto(self):
        self.assertIsNone(self.rubro_inversion.codigo_bpin)
        self.assertIsNone(self.rubro_inversion.producto_meta)
        self.assertIsNone(self.rubro_inversion.unidad_medida)
        self.assertIsNone(self.rubro_inversion.meta_fisica)

    def test_guardar_campos_bpin(self):
        self.rubro_inversion.codigo_bpin = '2025-0234-000001'
        self.rubro_inversion.producto_meta = '1500 niños atendidos'
        self.rubro_inversion.unidad_medida = 'Niños'
        self.rubro_inversion.meta_fisica = 1500
        self.rubro_inversion.save()
        r = RubroPresupuestal.objects.get(pk=self.rubro_inversion.pk)
        self.assertEqual(r.codigo_bpin, '2025-0234-000001')
        self.assertEqual(r.meta_fisica, 1500)


class RubroBPINEndpointTest(TestCase):
    def setUp(self):
        self.empresa = Empresa.objects.create(
            nombre='Alcaldía EP', nit='900000003-1', tipo='PUBLICA',
            subtipo_entidad='ALCALDIA', email='ep@alcaldia.gov.co'
        )
        self.rubro = RubroPresupuestal.objects.create(
            empresa=self.empresa, vigencia=2025,
            codigo_completo='2.2.01.01.002.01', nivel=7, tipo='C',
            nombre_cuenta='Obras EP', tipo_presupuesto='GASTO',
            presupuesto_inicial=5000000, created_by='test',
            creado_post_aprobacion=True,
        )
        User = get_user_model()
        self.user = User.objects.create_user(
            email='admin@alcaldia.gov.co', password='test123',
            empresa=self.empresa
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_patch_bpin_exitoso(self):
        url = f'/api/presupuestal/rubros/{self.rubro.pk}/bpin/'
        resp = self.client.patch(url, {
            'codigo_bpin': '2025-0234-000001',
            'producto_meta': '12 km construidos',
            'unidad_medida': 'km',
            'meta_fisica': '12.00',
        }, format='json')
        self.assertEqual(resp.status_code, http_status.HTTP_200_OK)
        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.codigo_bpin, '2025-0234-000001')

    def test_patch_bpin_rubro_funcionamiento_rechazado(self):
        rubro_func = RubroPresupuestal.objects.create(
            empresa=self.empresa, vigencia=2025,
            codigo_completo='2.1.01.01.002.01', nivel=7, tipo='C',
            nombre_cuenta='Sueldo EP', tipo_presupuesto='GASTO',
            presupuesto_inicial=3000000, created_by='test',
            creado_post_aprobacion=True,
        )
        url = f'/api/presupuestal/rubros/{rubro_func.pk}/bpin/'
        resp = self.client.patch(url, {'codigo_bpin': 'X'}, format='json')
        self.assertEqual(resp.status_code, http_status.HTTP_400_BAD_REQUEST)
