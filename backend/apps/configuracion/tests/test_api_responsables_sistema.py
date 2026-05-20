"""
Tests para la API REST de ResponsableSistema — Etapa E4 backend.
"""
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.comun.models import Empresa
from apps.configuracion.models import (
    ResponsableRolDocumento,
    ResponsableSistema,
)


def _empresa(suffix: str) -> Empresa:
    h = abs(hash('e4-' + suffix)) % 100000
    return Empresa.objects.create(
        nombre=f'Empresa E4 {suffix}',
        nit=f'9{h:08d}-1',
        email=f'e4-{h}@test.local',
        representante_legal='Rep Legal E4',
    )


def _usuario(empresa: Empresa, email_suffix: str):
    User = get_user_model()
    return User.objects.create_user(
        email=f'user-{email_suffix}@test.local',
        password='Test123!@#xy',
        first_name='User',
        last_name=email_suffix.upper(),
        empresa=empresa,
    )


URL_LIST = '/api/configuracion/responsables-sistema/'


class ResponsableSistemaAPITests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.empresa_a = _empresa('A')
        self.empresa_b = _empresa('B')
        self.user_a = _usuario(self.empresa_a, 'a')
        self.user_b = _usuario(self.empresa_b, 'b')
        self.client = APIClient()

    # ---- list ----
    def test_list_filtra_por_empresa_del_usuario(self):
        ResponsableSistema.objects.create(
            empresa=self.empresa_a, tipo_responsable='CONTADOR',
            nombre_manual='Contador A',
        )
        ResponsableSistema.objects.create(
            empresa=self.empresa_b, tipo_responsable='CONTADOR',
            nombre_manual='Contador B',
        )
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.get(URL_LIST)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        nombres = {r['nombre_manual'] for r in resp.data['results']}
        self.assertEqual(nombres, {'Contador A'})

    def test_list_anonimo_rechazado(self):
        resp = self.client.get(URL_LIST)
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    # ---- create ----
    def test_create_asigna_empresa_del_usuario_automaticamente(self):
        self.client.force_authenticate(user=self.user_a)
        payload = {
            'tipo_responsable': 'CONTADOR',
            'tipo_vinculo': 'PLANTA',
            'nombre_manual': 'Nueva Contadora',
            'cargo_manual': 'Contadora General',
            'roles_documento': [
                {'tipo_documento': 'COMPROBANTE_EGRESO', 'rol': 'APROBO', 'orden': 0},
                {'tipo_documento': 'CDP', 'rol': 'REVISO', 'orden': 1},
            ],
        }
        resp = self.client.post(URL_LIST, payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.data)
        sis = ResponsableSistema.objects.get(pk=resp.data['id'])
        self.assertEqual(sis.empresa_id, self.empresa_a.pk)
        self.assertEqual(sis.roles_documento.count(), 2)

    def test_create_falla_sin_persona(self):
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.post(URL_LIST, {
            'tipo_responsable': 'CONTADOR',
            'tipo_vinculo': 'PLANTA',
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    # ---- update ----
    def test_update_reemplaza_roles(self):
        sis = ResponsableSistema.objects.create(
            empresa=self.empresa_a, tipo_responsable='CONTADOR',
            nombre_manual='Edit',
        )
        ResponsableRolDocumento.objects.create(
            responsable=sis, tipo_documento='CDP', rol='APROBO',
        )
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.patch(
            f'{URL_LIST}{sis.pk}/',
            {'roles_documento': [{'tipo_documento': 'RP', 'rol': 'REVISO', 'orden': 0}]},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.data)
        roles = list(sis.roles_documento.values_list('tipo_documento', 'rol'))
        self.assertEqual(roles, [('RP', 'REVISO')])

    def test_no_puede_editar_de_otra_empresa(self):
        sis_b = ResponsableSistema.objects.create(
            empresa=self.empresa_b, tipo_responsable='CONTADOR',
            nombre_manual='De B',
        )
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.patch(
            f'{URL_LIST}{sis_b.pk}/',
            {'nombre_manual': 'Hackeado'},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)
        sis_b.refresh_from_db()
        self.assertEqual(sis_b.nombre_manual, 'De B')

    # ---- @action firmantes ----
    def test_action_firmantes_devuelve_lista_con_fallback(self):
        from django.test import override_settings
        with override_settings(READ_FROM_RESPONSABLES_SISTEMA=True):
            ResponsableSistema.objects.create(
                empresa=self.empresa_a, tipo_responsable='CONTADOR',
                nombre_manual='Ana Firma', cargo_manual='Contadora',
            )
            self.client.force_authenticate(user=self.user_a)
            resp = self.client.get(f'{URL_LIST}firmantes/?tipo_documento=CDP')
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            self.assertEqual(resp.data['tipo_documento'], 'CDP')
            self.assertIsInstance(resp.data['firmantes'], list)
            self.assertGreaterEqual(len(resp.data['firmantes']), 1)

    # ---- @action opciones ----
    def test_action_opciones_devuelve_catalogos(self):
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.get(f'{URL_LIST}opciones/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('tipos_responsable', resp.data)
        self.assertIn('tipos_documento', resp.data)
        self.assertIn('roles_documento', resp.data)
        # Sanity check: deben tener al menos las opciones nuevas
        tipos = {o['value'] for o in resp.data['tipos_responsable']}
        self.assertIn('CONTADOR', tipos)
        self.assertIn('SUPERVISOR_CONTRATOS', tipos)

    # ---- PII ----
    def test_pii_oculta_para_no_autorizados(self):
        sis = ResponsableSistema.objects.create(
            empresa=self.empresa_a, tipo_responsable='CONTADOR',
            nombre_manual='Con TP', numero_tarjeta_profesional='TP-12345',
        )
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.get(f'{URL_LIST}{sis.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['numero_tarjeta_profesional'], '***')

    def test_pii_visible_para_superuser(self):
        sis = ResponsableSistema.objects.create(
            empresa=self.empresa_a, tipo_responsable='CONTADOR',
            nombre_manual='Con TP', numero_tarjeta_profesional='TP-12345',
        )
        self.user_a.is_superuser = True
        self.user_a.save()
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.get(f'{URL_LIST}{sis.pk}/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['numero_tarjeta_profesional'], 'TP-12345')

    # ---- @action activos ----
    def test_action_activos_excluye_inactivos(self):
        ResponsableSistema.objects.create(
            empresa=self.empresa_a, tipo_responsable='CONTADOR',
            nombre_manual='Activo', es_activo=True,
        )
        ResponsableSistema.objects.create(
            empresa=self.empresa_a, tipo_responsable='TESORERO',
            nombre_manual='Inactivo', es_activo=False,
        )
        self.client.force_authenticate(user=self.user_a)
        resp = self.client.get(f'{URL_LIST}activos/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        nombres = {r['nombre_manual'] for r in resp.data}
        self.assertEqual(nombres, {'Activo'})
