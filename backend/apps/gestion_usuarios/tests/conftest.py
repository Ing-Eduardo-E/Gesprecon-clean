import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.autenticacion.models.autenticacion.rol import Rol
from apps.comun.models.empresa import Empresa

User = get_user_model()


# ---------------------------------------------------------------------------
# Override settings necesarios para toda la suite
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def test_settings(settings):
    """
    Garantiza que las variables de configuración opcionales existan durante
    todos los tests de este módulo, sin alterar la configuración de producción.

    pytest-django inyecta el fixture `settings` que modifica django.conf.settings
    de forma aislada por test (revertido automáticamente al final de cada test).
    """
    settings.FRONTEND_URL = "http://localhost:5173"
    settings.DEFAULT_FROM_EMAIL = "gesprecon-test@test.co"


# ---------------------------------------------------------------------------
# Empresa
# ---------------------------------------------------------------------------

@pytest.fixture
def empresa(db):
    """Empresa de prueba reutilizable."""
    obj, _ = Empresa.objects.get_or_create(
        nit="900111222-1",
        defaults={
            "nombre": "Alcaldía de Prueba Tests",
            "tipo": "PUBLICA",
            "email": "contacto@alcaldia-prueba.co",
        },
    )
    return obj


# ---------------------------------------------------------------------------
# Roles  (get_or_create: la BD de tests puede tener datos precargados)
# ---------------------------------------------------------------------------

@pytest.fixture
def rol_admin_general(db):
    """Rol ADMIN_GENERAL – puede crear y gestionar usuarios de su empresa."""
    rol, _ = Rol.objects.get_or_create(
        codigo="ADMIN_GENERAL",
        defaults={
            "nombre": "Administrador General",
            "descripcion": "Administrador de la empresa",
            "nivel_jerarquico": 2,
            "activo": True,
            "es_sistema": True,
        },
    )
    return rol


@pytest.fixture
def rol_usuario_estandar(db):
    """Rol USUARIO_ESTANDAR – empleado estándar sin privilegios de admin."""
    rol, _ = Rol.objects.get_or_create(
        codigo="USUARIO_ESTANDAR",
        defaults={
            "nombre": "Usuario Estándar",
            "descripcion": "Operador de bajo nivel",
            "nivel_jerarquico": 3,
            "activo": True,
            "es_sistema": False,
        },
    )
    return rol


@pytest.fixture
def rol_superadmin(db):
    """Rol SUPERADMIN – sólo para pruebas que requieren super privilegios."""
    rol, _ = Rol.objects.get_or_create(
        codigo="SUPERADMIN",
        defaults={
            "nombre": "Super Administrador",
            "descripcion": "Administrador del sistema",
            "nivel_jerarquico": 1,
            "activo": True,
            "es_sistema": True,
        },
    )
    return rol


# ---------------------------------------------------------------------------
# Usuarios
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_usuario(db, empresa, rol_admin_general):
    """
    Usuario con rol ADMIN_GENERAL que realizará peticiones a la API.
    is_first_login=False → ya activó su cuenta.
    """
    email = "admin.test.suite@alcaldia-prueba.co"
    user = User.objects.filter(email=email).first()
    if not user:
        user = User.objects.create_user(
            email=email,
            password="AdminSeguro2024!",
            first_name="Carlos",
            last_name="Administrador",
            empresa=empresa,
            rol=rol_admin_general,
            is_active=True,
            is_first_login=False,
        )
    else:
        user.set_password("AdminSeguro2024!")
        user.empresa = empresa
        user.rol = rol_admin_general
        user.is_active = True
        user.is_first_login = False
        user.save()
    return user


@pytest.fixture
def usuario_pendiente(db, empresa, rol_usuario_estandar):
    """
    Usuario recién creado que todavía no activó su cuenta.
    is_first_login=True → target de reenvío de notificaciones.
    """
    email = "pendiente.test.suite@alcaldia-prueba.co"
    user = User.objects.filter(email=email).first()
    if not user:
        user = User.objects.create_user(
            email=email,
            password="ContrasenaTemp123!",
            first_name="María",
            last_name="Pérez",
            empresa=empresa,
            rol=rol_usuario_estandar,
            is_active=True,
            is_first_login=True,
        )
    else:
        user.set_password("ContrasenaTemp123!")
        user.empresa = empresa
        user.rol = rol_usuario_estandar
        user.is_active = True
        user.is_first_login = True
        user.save()
    return user


# ---------------------------------------------------------------------------
# Cliente API
# ---------------------------------------------------------------------------

@pytest.fixture
def api_client():
    """Cliente DRF sin autenticación."""
    return APIClient()


@pytest.fixture
def api_client_admin(api_client, admin_usuario):
    """
    Cliente DRF autenticado como ADMIN_GENERAL.
    Usa force_authenticate para evitar depender del flujo JWT en unit tests.
    """
    api_client.force_authenticate(user=admin_usuario)
    return api_client


# ---------------------------------------------------------------------------
# Helpers para mocking de emails async
# ---------------------------------------------------------------------------

class SyncThread:
    """
    Sustituto de threading.Thread que ejecuta el target de forma SÍNCRONA.
    Permite verificar los argumentos que send_mail recibe dentro del hilo.
    """

    def __init__(self, target=None, daemon=None, **kwargs):
        self._target = target

    def start(self):
        if self._target:
            self._target()


@pytest.fixture
def sync_thread_class():
    """Devuelve la clase SyncThread para inyectar en patches."""
    return SyncThread
