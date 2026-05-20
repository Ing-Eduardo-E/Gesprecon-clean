"""
Fixtures para pruebas de Vigencias Fiscales
"""
import pytest
from datetime import date
from unittest.mock import patch, MagicMock
from django.test import RequestFactory
from django.contrib.auth.models import AnonymousUser

from apps.comun.models import Empresa, VigenciaFiscal, EstadoVigencia
from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.rol import Rol


@pytest.fixture
def db(db):
    """
    Fixture de base de datos de pytest-django.
    Este fixture es necesario para cualquier prueba que acceda a la BD.
    """
    # Este fixture viene de pytest-django y ya está configurado
    pass


@pytest.fixture
def empresa(db):
    """
    Fixture de empresa de prueba

    Returns:
        Empresa: Instancia de Empresa creada para pruebas
    """
    return Empresa.objects.create(
        nombre="Empresa Test S.A.",
        nit="900123456-7",
        email="test@empresa.gov.co",
        tipo="PUBLICA",
        departamento="CUNDINAMARCA",
        ciudad="Bogotá D.C.",
        anio_base_vigencia=2024  # Reducido para permitir crear vigencias históricas en pruebas
    )


@pytest.fixture
def empresa_alternativa(db):
    """
    Fixture de empresa alternativa para pruebas de multi-tenant

    Returns:
        Empresa: Segunda instancia de Empresa para pruebas de aislamiento
    """
    return Empresa.objects.create(
        nombre="Empresa Alternativa S.A.",
        nit="900765432-1",
        email="alternativa@empresa.gov.co",
        tipo="PUBLICA",
        departamento="ANTIOQUIA",
        ciudad="Medellín",
        anio_base_vigencia=2024
    )


@pytest.fixture
def rol_superadmin(db):
    """
    Fixture de rol SUPERADMIN

    Returns:
        Rol: Instancia de rol SUPERADMIN
    """
    rol, _ = Rol.objects.get_or_create(
        codigo='SUPERADMIN',
        defaults={
            'nombre': 'Super Administrador',
            'descripcion': 'Administrador del sistema con todos los permisos',
            'nivel_jerarquico':1,
            'es_sistema': True
        }
    )
    return rol


@pytest.fixture
def rol_admin(db):
    """
    Fixture de rol ADMINISTRADOR

    Returns:
        Rol: Instancia de rol ADMINISTRADOR
    """
    rol, _ = Rol.objects.get_or_create(
        codigo='ADMINISTRADOR',
        defaults={
            'nombre': 'Administrador',
            'descripcion': 'Administrador de empresa',
            'nivel_jerarquico': 2,
            'es_sistema': True
        }
    )
    return rol


@pytest.fixture
def rol_presupuesto(db):
    """
    Fixture de rol PRESUPUESTO

    Returns:
        Rol: Instancia de rol PRESUPUESTO
    """
    rol, _ = Rol.objects.get_or_create(
        codigo='PRESUPUESTO',
        defaults={
            'nombre': 'Presupuesto',
            'descripcion': 'Encargado de gestionar presupuesto',
            'nivel_jerarquico': 3,
            'es_sistema': True
        }
    )
    return rol


@pytest.fixture
def rol_usuario_regular(db):
    """
    Fixture de rol de usuario regular (sin permisos especiales)

    Returns:
        Rol: Instancia de rol USUARIO
    """
    rol, _ = Rol.objects.get_or_create(
        codigo='USUARIO',
        defaults={
            'nombre': 'Usuario Regular',
            'descripcion': 'Usuario sin permisos especiales',
            'nivel_jerarquico': 4,
            'es_sistema': False
        }
    )
    return rol


@pytest.fixture
def usuario_empresa(db, empresa, rol_presupuesto):
    """
    Fixture de usuario con empresa y rol de presupuesto

    Returns:
        Usuario: Instancia de Usuario con empresa y rol
    """
    user = Usuario.objects.create_user(
        email="usuario@empresa.gov.co",
        password="password123",
        first_name="Juan",
        last_name="Pérez",
        empresa=empresa,
        rol=rol_presupuesto,
        telefono="+57-300-1234567"
    )
    return user


@pytest.fixture
def usuario_admin(db, empresa, rol_admin):
    """
    Fixture de usuario administrador con empresa

    Returns:
        Usuario: Instancia de Usuario con rol ADMINISTRADOR
    """
    user = Usuario.objects.create_user(
        email="admin@empresa.gov.co",
        password="password123",
        first_name="Admin",
        last_name="Empresa",
        empresa=empresa,
        rol=rol_admin,
        telefono="+57-300-9999999"
    )
    return user


@pytest.fixture
def usuario_superadmin(db, rol_superadmin):
    """
    Fixture de usuario superadministrador (sin empresa)

    Returns:
        Usuario: Instancia de Usuario SUPERADMIN sin empresa
    """
    # Primero creamos el usuario sin empresa (para saltar la validación)
    user = Usuario(
        email="superadmin@gesprecon.com",
        first_name="Super",
        last_name="Admin",
        empresa=None,  # Superadmin no tiene empresa
        rol=rol_superadmin,
        telefono="+57-300-0000000",
        is_staff=True,
        is_superuser=True
    )
    user.set_password("superadmin123")
    user.save(skip_validation=True)
    return user


@pytest.fixture
def usuario_sin_permisos(db, empresa, rol_usuario_regular):
    """
    Fixture de usuario sin permisos especiales

    Returns:
        Usuario: Instancia de Usuario con rol USUARIO (sin permisos)
    """
    user = Usuario.objects.create_user(
        email="regular@empresa.gov.co",
        password="password123",
        first_name="Pedro",
        last_name="Gómez",
        empresa=empresa,
        rol=rol_usuario_regular,
        telefono="+57-300-5555555"
    )
    return user


@pytest.fixture
def usuario_sin_empresa(db, rol_usuario_regular):
    """
    Fixture de usuario sin empresa (debería fallar al crear vigencias)

    Returns:
        Usuario: Instancia de Usuario sin empresa
    """
    # Creamos el usuario directamente con skip_validation
    user = Usuario(
        email="sinempresa@test.com",
        first_name="Sin",
        last_name="Empresa",
        empresa=None,
        rol=rol_usuario_regular,
        telefono="+57-300-1111111"
    )
    user.set_password("password123")
    user.save(skip_validation=True)
    return user


@pytest.fixture
def vigencia_abierta(db, empresa):
    """
    Fixture de vigencia en estado ABIERTA

    Returns:
        VigenciaFiscal: Instancia de vigencia ABIERTA
    """
    from apps.comun.utils.timezone_utils import get_colombia_date_today
    return VigenciaFiscal.objects.create(
        empresa=empresa,
        anio=2025,
        estado=EstadoVigencia.ABIERTA,
        fecha_apertura=get_colombia_date_today()
    )


@pytest.fixture
def vigencia_historica_abierta(db, empresa):
    """
    Fixture de vigencia histórica ABIERTA (para pruebas de secuencialidad)

    Returns:
        VigenciaFiscal: Instancia de vigencia ABIERTA del año base
    """
    return VigenciaFiscal.objects.create(
        empresa=empresa,
        anio=2024,
        estado=EstadoVigencia.ABIERTA,
        fecha_apertura=date(2024, 1, 1)
    )


@pytest.fixture
def vigencia_cerrada(db, empresa, vigencia_abierta):
    """
    Fixture de vigencia en estado CERRADA
    Crea primero vigencia_abierta para cumplir la regla de secuencialidad

    Returns:
        VigenciaFiscal: Instancia de vigencia CERRADA
    """
    from apps.comun.utils.timezone_utils import get_colombia_date_today
    return VigenciaFiscal.objects.create(
        empresa=empresa,
        anio=2026,
        estado=EstadoVigencia.CERRADA,
        fecha_apertura=date(2026, 1, 1),
        fecha_cierre=get_colombia_date_today(),
        tiene_reservas=False,
        tiene_cuentas_pagar=False,
        notas_cierre="Cierre de prueba"
    )


@pytest.fixture
def vigencia_futura(db, empresa, vigencia_abierta):
    """
    Fixture de vigencia en estado FUTURA

    Returns:
        VigenciaFiscal: Instancia de vigencia FUTURA
    """
    # Usamos skip_validation para crear la vigencia futura
    v = VigenciaFiscal(
        empresa=empresa,
        anio=2026,
        estado=EstadoVigencia.FUTURA
    )
    v.save(skip_validation=True)
    return v


@pytest.fixture
def empresa_para_rezago(db):
    """
    Fixture de empresa separada para crear vigencias con rezago

    Returns:
        Empresa: Empresa para pruebas de rezago
    """
    return Empresa.objects.create(
        nombre="Empresa Rezago S.A.",
        nit="900555555-5",
        email="rezago@empresa.gov.co",
        tipo="PUBLICA",
        departamento="CUNDINAMARCA",
        ciudad="Bogotá D.C.",
        anio_base_vigencia=2025
    )


@pytest.fixture
def vigencia_con_rezago(db, empresa_para_rezago):
    """
    Fixture de vigencia con rezago presupuestal

    Returns:
        VigenciaFiscal: Instancia de vigencia con RP y CPP
    """
    # Primero creamos vigencia abierta base
    v_abierta = VigenciaFiscal.objects.create(
        empresa=empresa_para_rezago,
        anio=2025,
        estado=EstadoVigencia.ABIERTA,
        fecha_apertura=date(2025, 1, 1)
    )

    # Luego la cerramos con rezago
    v_abierta.tiene_reservas = True
    v_abierta.tiene_cuentas_pagar = True
    v_abierta.notas_cierre = "Vigencia con rezago pendiente"
    v_abierta.estado = EstadoVigencia.CERRADA
    v_abierta.fecha_cierre = date(2025, 12, 31)
    v_abierta.save()
    return v_abierta


@pytest.fixture
def request_factory():
    """
    Fixture de RequestFactory de Django

    Returns:
        RequestFactory: Instancia para crear requests de prueba
    """
    return RequestFactory()


@pytest.fixture
def authenticated_request(request_factory, usuario_empresa):
    """
    Fixture de request autenticado con usuario de empresa

    Args:
        request_factory: Factory de requests
        usuario_empresa: Usuario con empresa

    Returns:
        HttpRequest: Request autenticado
    """
    request = request_factory.get('/api/vigencias/')
    request.user = usuario_empresa
    return request


@pytest.fixture
def authenticated_request_admin(request_factory, usuario_admin):
    """
    Fixture de request autenticado con usuario administrador

    Args:
        request_factory: Factory de requests
        usuario_admin: Usuario administrador

    Returns:
        HttpRequest: Request autenticado con admin
    """
    request = request_factory.get('/api/vigencias/')
    request.user = usuario_admin
    return request


@pytest.fixture
def authenticated_request_superadmin(request_factory, usuario_superadmin):
    """
    Fixture de request autenticado con usuario superadministrador

    Args:
        request_factory: Factory de requests
        usuario_superadmin: Usuario SUPERADMIN

    Returns:
        HttpRequest: Request autenticado con superadmin
    """
    request = request_factory.get('/api/vigencias/')
    request.user = usuario_superadmin
    return request


@pytest.fixture
def authenticated_request_sin_permisos(request_factory, usuario_sin_permisos):
    """
    Fixture de request autenticado con usuario sin permisos

    Args:
        request_factory: Factory de requests
        usuario_sin_permisos: Usuario sin permisos

    Returns:
        HttpRequest: Request autenticado sin permisos
    """
    request = request_factory.get('/api/vigencias/')
    request.user = usuario_sin_permisos
    return request


@pytest.fixture
def mock_colombia_today_early_december():
    """
    Fixture que mockea la fecha de Colombia al 5 de diciembre
    (antes del 10, no debería permitir vigencias futuras)

    Returns:
        MagicMock: Mock de get_colombia_date_today que retorna 5 de diciembre
    """
    # Patch tanto en el modulo original como en el validador para asegurar que funcione
    with patch('apps.comun.utils.timezone_utils.get_colombia_date_today') as mock:
        with patch('apps.comun.services.vigencia_validator.get_colombia_date_today', new=mock):
            mock.return_value = date(2025, 12, 5)
            yield mock


@pytest.fixture
def mock_colombia_today_after_10th():
    """
    Fixture que mockea la fecha de Colombia al 15 de diciembre
    (después del 10, debería permitir vigencias futuras)

    Returns:
        MagicMock: Mock de get_colombia_date_today que retorna 15 de diciembre
    """
    # Patch tanto en el modulo original como en el validador para asegurar que funcione
    with patch('apps.comun.utils.timezone_utils.get_colombia_date_today') as mock:
        with patch('apps.comun.services.vigencia_validator.get_colombia_date_today', new=mock):
            mock.return_value = date(2025, 12, 15)
            yield mock


@pytest.fixture
def api_client(usuario_empresa):
    """
    Fixture de API client autenticado

    Args:
        usuario_empresa: Usuario con empresa

    Returns:
        APIClient: Cliente de API de DRF autenticado
    """
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=usuario_empresa)
    return client


@pytest.fixture
def api_client_admin(usuario_admin):
    """
    Fixture de API client autenticado como administrador

    Args:
        usuario_admin: Usuario administrador

    Returns:
        APIClient: Cliente de API de DRF autenticado como admin
    """
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=usuario_admin)
    return client


@pytest.fixture
def api_client_superadmin(usuario_superadmin):
    """
    Fixture de API client autenticado como superadministrador

    Args:
        usuario_superadmin: Usuario SUPERADMIN

    Returns:
        APIClient: Cliente de API de DRF autenticado como superadmin
    """
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=usuario_superadmin)
    return client


@pytest.fixture
def api_client_admin_con_empresa(usuario_admin):
    """
    Fixture de API client autenticado como administrador con empresa
    (para pruebas que requieran usuario con permisos y empresa)

    Args:
        usuario_admin: Usuario administrador

    Returns:
        APIClient: Cliente de API de DRF autenticado como admin con empresa
    """
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=usuario_admin)
    return client


@pytest.fixture
def api_client_sin_permisos(usuario_sin_permisos):
    """
    Fixture de API client autenticado sin permisos especiales

    Args:
        usuario_sin_permisos: Usuario sin permisos

    Returns:
        APIClient: Cliente de API de DRF autenticado sin permisos
    """
    from rest_framework.test import APIClient
    client = APIClient()
    client.force_authenticate(user=usuario_sin_permisos)
    return client
