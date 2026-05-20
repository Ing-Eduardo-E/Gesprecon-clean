"""
Tests unitarios para el módulo de días hábiles y festivos
Sistema GESPRECON

Tests para:
- Festivos nacionales de Colombia
- Validación de fechas hábiles
- Cálculo de días hábiles
- Calendario mensual
- CRUD de festivos de empresa
"""

from datetime import date, timedelta
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, force_authenticate

from apps.comun.models import Empresa
from apps.configuracion.models import FestivoEmpresa, TipoFestivo
from apps.configuracion.serializers import (
    FestivoNacionalSerializer,
    FestivoEmpresaSerializer,
    ValidarFechaResponseSerializer,
    CalcularDiasHabilesSerializer,
    ContarDiasHabilesSerializer,
    CalcularDiasHabilesResponseSerializer,
    ContarDiasHabilesResponseSerializer,
    CalendarioMesSerializer,
)
from apps.configuracion.views import FestivoViewSet

User = get_user_model()


class FestivosNacionalesEndpointTests(TestCase):
    """Tests para el endpoint de festivos nacionales"""

    def setUp(self):
        """Configuración inicial"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='password123'
        )
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='900123456-0',
            email='test@example.com',
            tipo='PUBLICA'
        )
        self.user.empresa = self.empresa
        self.user.save()
        self.client = APIClient()
        force_authenticate(self.client, self.user)
        self.base_url = '/api/configuracion/festivos'

    def test_obtener_festivos_nacionales(self):
        """Verifica que se obtengan los 18 festivos de 2026"""
        response = self.client.get(f'{self.base_url}/nacionales/', {'año': 2026})

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['año'], 2026)
        self.assertEqual(len(data['festivos']), 18)

        # Verificar algunos festivos específicos
        fechas = [f['fecha'] for f in data['festivos']]

        # Año nuevo
        self.assertIn('2026-01-01', fechas)  # Año nuevo

        # Día del trabajo
        self.assertIn('2026-05-01', fechas)  # Día del trabajo

        # Independencia
        self.assertIn('2026-07-20', fechas)  # Batalla de Boyacá

        # Navidad
        self.assertIn('2026-12-25', fechas)  # Navidad

    def test_obtener_festivos_nacionales_año_actual(self):
        """Verifica que se obtengan festivos del año actual"""
        year_actual = date.today().year
        response = self.client.get(f'{self.base_url}/nacionales/')

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['año'], year_actual)


class ValidarFechaEndpointTests(TestCase):
    """Tests para el endpoint de validación de fechas"""

    def setUp(self):
        """Configuración inicial"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='password123'
        )
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='900123456-0',
            email='test@example.com',
            tipo='PUBLICA'
        )
        self.user.empresa = self.empresa
        self.user.save()
        self.client = APIClient()
        force_authenticate(self.client, self.user)
        self.base_url = '/api/configuracion/festivos'

    def test_validar_dia_habil_lunes(self):
        """Prueba validar un lunes (día hábil)"""
        response = self.client.get(
            f'{self.base_url}/validar/',
            {'fecha': '2026-03-10'}  # Lunes
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertTrue(data['es_dia_habil'])
        self.assertEqual(data['dia_semana'], 'Lunes')
        self.assertFalse(data['es_fin_de_semana'])
        self.assertFalse(data['es_festivo'])
        self.assertIsNone(data['fecha_sugerida'])

    def test_validar_sabado(self):
        """Prueba validar un sábado (no hábil)"""
        response = self.client.get(
            f'{self.base_url}/validar/',
            {'fecha': '2026-03-14'}  # Sábado
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertFalse(data['es_dia_habil'])
        self.assertTrue(data['es_fin_de_semana'])
        self.assertFalse(data['es_festivo'])
        self.assertIsNotNone(data['fecha_sugerida'])

    def test_validar_domingo(self):
        """Prueba validar un domingo (no hábil)"""
        response = self.client.get(
            f'{self.base_url}/validar/',
            {'fecha': '2026-03-15'}  # Domingo
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertFalse(data['es_dia_habil'])
        self.assertTrue(data['es_fin_de_semana'])
        self.assertFalse(data['es_festivo'])
        self.assertIsNotNone(data['fecha_sugerida'])

    def test_validar_festivo_nacional(self):
        """Prueba validar un festivo nacional (Año nuevo)"""
        response = self.client.get(
            f'{self.base_url}/validar/',
            {'fecha': '2026-01-01'}  # Año nuevo
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertFalse(data['es_dia_habil'])
        self.assertTrue(data['es_festivo'])
        self.assertEqual(data['nombre_festivo'], 'Año Nuevo')
        self.assertIsNotNone(data['fecha_sugerida'])

    def test_validar_festivo_empresa(self):
        """Prueba validar un festivo de empresa"""
        # Crear festivo de empresa primero
        festivo = FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 6, 15),
            nombre='Festivo prueba',
            activo=True
        )

        response = self.client.get(
            f'{self.base_url}/validar/',
            {'fecha': '2026-06-15'}  # Festivo de empresa
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertFalse(data['es_dia_habil'])
        self.assertTrue(data['es_festivo'])
        self.assertEqual(data['nombre_festivo'], 'Festivo prueba')

    def test_validar_fecha_invalido_formato(self):
        """Prueba con formato de fecha incorrecto"""
        response = self.client.get(
            f'{self.base_url}/validar/',
            {'fecha': '2026/03/10'}  # Formato inválido
        )

        self.assertEqual(response.status_code, 400)


class CalcularDiasHabilesEndpointTests(TestCase):
    """Tests para el endpoint de cálculo de días hábiles"""

    def setUp(self):
        """Configuración inicial"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='password123'
        )
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='900123456-0',
            email='test@example.com',
            tipo='PUBLICA'
        )
        self.user.empresa = self.empresa
        self.user.save()
        self.client = APIClient()
        force_authenticate(self.client, self.user)
        self.base_url = '/api/configuracion/festivos'

    def test_calcular_5_dias_habiles(self):
        """Prueba calcular 5 días hábiles desde lunes"""
        response = self.client.post(
            f'{self.base_url}/calcular-dias/',
            {
                'fecha_inicio': '2026-03-10',  # Lunes
                'dias': 5
            }
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['fecha_inicio'], '2026-03-10')
        self.assertEqual(data['dias_habiles'], 5)
        self.assertEqual(data['fecha_resultado'], '2026-03-17')

    def test_calcular_dias_negativos(self):
        """Prueba calcular días hábiles en dirección negativa"""
        response = self.client.post(
            f'{self.base_url}/calcular-dias/',
            {
                'fecha_inicio': '2026-03-17',
                'dias': -5
            }
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['dias_habiles'], -5)
        self.assertEqual(data['fecha_resultado'], '2026-03-10')

    def test_calcular_dias_cero(self):
        """Prueba calcular 0 días hábiles"""
        response = self.client.post(
            f'{self.base_url}/calcular-dias/',
            {
                'fecha_inicio': '2026-03-17',
                'dias': 0
            }
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['dias_habiles'], 0)
        self.assertEqual(data['fecha_resultado'], '2026-03-17')


class ContarDiasHabilesEndpointTests(TestCase):
    """Tests para el endpoint de conteo de días hábiles"""

    def setUp(self):
        """Configuración inicial"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='password123'
        )
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='900123456-0',
            email='test@example.com',
            tipo='PUBLICA'
        )
        self.user.empresa = self.empresa
        self.user.save()
        self.client = APIClient()
        force_authenticate(self.client, self.user)
        self.base_url = '/api/configuracion/festivos'

    def test_contar_dias_habiles_marzo(self):
        """Prueba contar días hábiles de marzo 2026"""
        response = self.client.post(
            f'{self.base_url}/contar-dias/',
            {
                'fecha_inicio': '2026-03-01',
                'fecha_fin': '2026-03-31'
            }
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['fecha_inicio'], '2026-03-01')
        self.assertEqual(data['fecha_fin'], '2026-03-31')
        self.assertIn('dias_habiles', data)
        self.assertGreater(data['dias_habiles'], 15)  # Al menos 15 días hábiles en marzo

    def test_contar_dias_con_fecha_fin_anterior(self):
        """Prueba con fecha fin anterior a fecha inicio"""
        response = self.client.post(
            f'{self.base_url}/contar-dias/',
            {
                'fecha_inicio': '2026-03-31',
                'fecha_fin': '2026-03-01'
            }
        )

        self.assertEqual(response.status_code, 400)


class CalendarioMesEndpointTests(TestCase):
    """Tests para el endpoint de calendario mensual"""

    def setUp(self):
        """Configuración inicial"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='password123'
        )
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='900123456-0',
            email='test@example.com',
            tipo='PUBLICA'
        )
        self.user.empresa = self.empresa
        self.user.save()
        self.client = APIClient()
        force_authenticate(self.client, self.user)
        self.base_url = '/api/configuracion/festivos'

    def test_obtener_calendario_marzo(self):
        """Prueba obtener calendario de marzo 2026"""
        response = self.client.get(
            f'{self.base_url}/calendario/',
            {'año': 2026, 'mes': 3}
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['año'], 2026)
        self.assertEqual(data['mes'], 3)
        self.assertEqual(data['total_dias'], 31)  # Marzo tiene 31 días

        # Verificar estructura
        self.assertIn('dias_habiles', data)
        self.assertIn('dias_no_habiles', data)
        self.assertIn('calendario', data)
        self.assertEqual(len(data['calendario']), 31)

    def test_obtener_calendario_mes_invalido(self):
        """Prueba con mes inválido"""
        response = self.client.get(
            f'{self.base_url}/calendario/',
            {'año': 2026, 'mes': 13}  # Mes inválido
        )

        self.assertEqual(response.status_code, 400)


class FestivoEmpresaCRUDTests(TestCase):
    """Tests para CRUD de festivos de empresa"""

    def setUp(self):
        """Configuración inicial"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='password123'
        )
        self.empresa = Empresa.objects.create(
            nombre='Empresa Test',
            nit='900123456-0',
            email='test@example.com',
            tipo='PUBLICA'
        )
        self.user.empresa = self.empresa
        self.user.save()
        self.client = APIClient()
        force_authenticate(self.client, self.user)
        self.base_url = '/api/configuracion/festivos'

    def test_crear_festivo_empresa(self):
        """Prueba crear un festivo de empresa"""
        festivo_data = {
            'fecha': '2026-05-15',
            'nombre': 'Festivo especial',
            'descripcion': 'Día especial para celebración',
            'es_recurrente': True,
            'activo': True
        }

        response = self.client.post(self.base_url, festivo_data, format='json')

        self.assertEqual(response.status_code, 201)
        data = response.json()

        self.assertEqual(data['fecha'], '2026-05-15')
        self.assertEqual(data['nombre'], 'Festivo especial')
        self.assertEqual(data['descripcion'], 'Día especial para celebración')
        self.assertTrue(data['es_recurrente'])
        self.assertTrue(data['activo'])

    def test_crear_festivo_empresa_festivo_nacional(self):
        """Prueba que no permita crear festivo que es festivo nacional"""
        # Festivo nacional
        FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 1, 1),
            nombre='Festivo prueba nacional',
            activo=True
        )

        festivo_data = {
            'fecha': '2026-01-01',
            'nombre': 'Intentar crear festivo nacional',
        }

        response = self.client.post(
            self.base_url,
            festivo_data,
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_listar_festivos_empresa(self):
        """Prueba listar festivos de empresa"""
        # Crear dos festivos
        FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 5, 1),
            nombre='Festivo 1',
            activo=True
        )
        FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 5, 15),
            nombre='Festivo 2',
            activo=True
        )

        response = self.client.get(self.base_url)

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)

    def test_actualizar_festivo_empresa(self):
        """Prueba actualizar un festivo de empresa"""
        # Crear festivo primero
        festivo = FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 5, 1),
            nombre='Festivo original',
            activo=True
        )

        update_data = {
            'nombre': 'Festivo actualizado',
            'activo': True
        }

        response = self.client.patch(
            f'{self.base_url}/{festivo.id}/',
            update_data,
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(data['nombre'], 'Festivo actualizado')

    def test_eliminar_festivo_empresa(self):
        """Prueba eliminar un festivo de empresa"""
        # Crear festivo primero
        festivo = FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 5, 1),
            nombre='Festivo a eliminar',
            activo=True
        )

        response = self.client.delete(f'{self.base_url}/{festivo.id}/')

        self.assertEqual(response.status_code, 204)

        # Verificar que fue eliminado
        with self.assertRaises(FestivoEmpresa.DoesNotExist):
            FestivoEmpresa.objects.get(id=festivo.id)

    def test_filtrar_por_empresa(self):
        """Prueba que los festivos se filtren por empresa del usuario"""
        # Crear empresa y usuario diferente
        otra_empresa = Empresa.objects.create(
            nombre='Otra Empresa',
            nit='900123456-1',
            email='otra@example.com',
            tipo='PUBLICA'
        )

        # Crear festivo para primera empresa
        FestivoEmpresa.objects.create(
            empresa=self.empresa,
            fecha=date(2026, 5, 1),
            nombre='Festivo empresa 1',
            activo=True
        )

        # Festivo para segunda empresa
        Festivo.objects.create(
            empresa=otra_empresa,
            fecha=date(2026, 5, 1),
            nombre='Festivo empresa 2',
            activo=True
        )

        # Usuario de primera empresa no debe ver festivos de segunda empresa
        self.user = User.objects.get(username='testuser')
        response = self.client.get(self.base_url)

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIsInstance(data, list)
        nombres = [f['nombre'] for f in data]
        self.assertEqual(len(nombres), 1)
        self.assertEqual(nombres[0], 'Festivo empresa 1')


class SerializersDiasHabilesTests(TestCase):
    """Tests para serializers de días hábiles"""

    def test_festivo_nacional_serializer(self):
        """Prueba serializer de festivo nacional"""
        festivo_data = {
            'fecha': '2026-01-01',
            'nombre': 'Año Nuevo',
            'tipo': 'NACIONAL_FIJO',
            'es_ley_emiliani': False
        }

        serializer = FestivoNacionalSerializer(data=festivo_data)
        self.assertTrue(serializer.is_valid())

        self.assertEqual(serializer.data['fecha'], '2026-01-01')
        self.assertEqual(serializer.data['nombre'], 'Año Nuevo')

    def test_validar_fecha_response_serializer(self):
        """Prueba serializer de validación de fecha"""
        response_data = {
            'fecha': '2026-03-10',
            'dia_semana': 'Lunes',
            'es_fin_de_semana': False,
            'es_festivo': False,
            'nombre_festivo': None,
            'es_dia_habil': True
        }

        serializer = ValidarFechaResponseSerializer(data=response_data)
        self.assertTrue(serializer.is_valid())

        self.assertEqual(serializer.data['dia_semana'], 'Lunes')
        self.assertTrue(serializer.data['es_dia_habil'])

    def test_calcular_dias_habiles_serializer(self):
        """Prueba serializer para calcular días hábiles"""
        request_data = {
            'fecha_inicio': '2026-03-10',
            'dias': 5
        }

        serializer = CalcularDiasHabilesSerializer(data=request_data)
        self.assertTrue(serializer.is_valid())

        self.assertEqual(serializer.data['dias'], 5)

    def test_festivo_empresa_serializer(self):
        """Prueba serializer de festivo de empresa"""
        festivo_data = {
            'fecha': '2026-06-15',
            'nombre': 'Festivo prueba',
            'descripcion': 'Descripción',
            'es_recurrente': True,
            'activo': True
        }

        serializer = FestivoEmpresaSerializer(data=festivo_data)
        self.assertTrue(serializer.is_valid())

        self.assertEqual(serializer.data['nombre'], 'Festivo prueba')


class UtilidadesDiasHabilesTests(TestCase):
    """Tests para utilidades y cálculos"""

    def test_obtener_fechas_festivos_2026(self):
        """Prueba obtener fechas festivas de 2026"""
        from apps.configuracion.views import FestivoViewSet

        viewset = FestivoViewSet()
        festivos = viewset._obtener_festivos_nacionales(2026)

        self.assertEqual(len(festivos), 18)

    def test_es_dia_habil_lunes(self):
        """Prueba verificación de día hábil - lunes"""
        from apps.configuracion.views import FestivoViewSet

        viewset = FestivoViewSet()

        self.assertTrue(viewset._es_dia_habil(date(2026, 3, 10)))
        self.assertFalse(viewset._es_dia_habil(date(2026, 3, 14)))  # Sábado
        self.assertFalse(viewset._es_dia_habil(date(2026, 3, 15)))  # Domingo

    def test_agregar_5_dias_habiles(self):
        """Prueba agregar 5 días hábiles a una fecha"""
        from apps.configuracion.views import FestivoViewSet

        viewset = FestivoViewSet()

        # Desde lunes 10, 5 días hábiles = lunes 17 (saltando fin de semana y posiblemente festivo)
        resultado = viewset._agregar_dias_habiles(date(2026, 3, 10), 5)

        self.assertEqual(resultado, date(2026, 3, 17))

    def test_aplicar_ley_emiliani(self):
        """Prueba traslado de festivo según Ley 51 de 1983"""
        from apps.configuracion.views import FestivoViewSet

        viewset = FestivoViewSet()

        # Reyes Magos (6 de enero) se trasladan al lunes siguiente
        fecha_original = date(2026, 1, 6)  # Reyes Magos (6 de enero)
        fecha_trasladada = viewset.aplicar_ley_emiliani(fecha_original)

        self.assertEqual(fecha_trasladada, date(2026, 1, 12))  # Lunes siguiente
