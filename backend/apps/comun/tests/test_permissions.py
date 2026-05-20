"""
Tests para apps/comun/permissions.py
Ciclo TDD: Red-Green-Refactor

Verifica las clases Permission DRF centralizadas:
- IsSuperAdmin
- IsAdminGeneral
- IsAdminOrSuperAdmin
- HasPermiso(codigo)
- EmpresaDataIsolation
"""
import pytest
from unittest.mock import MagicMock, PropertyMock

from apps.comun.permissions import (
    IsSuperAdmin,
    IsAdminGeneral,
    IsAdminOrSuperAdmin,
    HasPermiso,
    EmpresaDataIsolation,
)
from apps.comun.models import Empresa
from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.rol import Rol
from apps.autenticacion.models.autenticacion.permiso import Permiso


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_request(user):
    """Crea un request mock con el usuario dado."""
    request = MagicMock()
    request.user = user
    return request


def _make_anon_request():
    """Crea un request mock con usuario anónimo."""
    request = MagicMock()
    request.user = MagicMock()
    request.user.is_authenticated = False
    return request


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def empresa(db):
    return Empresa.objects.create(
        nombre="Empresa Test RBAC",
        nit="901111111-1",
        email="rbac@test.gov.co",
        tipo="PUBLICA",
        departamento="CUNDINAMARCA",
        ciudad="Bogotá D.C.",
        anio_base_vigencia=2024,
    )


@pytest.fixture
def empresa_b(db):
    return Empresa.objects.create(
        nombre="Empresa B RBAC",
        nit="902222222-2",
        email="b@test.gov.co",
        tipo="PUBLICA",
        departamento="ANTIOQUIA",
        ciudad="Medellín",
        anio_base_vigencia=2024,
    )


@pytest.fixture
def rol_superadmin(db):
    rol, _ = Rol.objects.get_or_create(
        codigo="SUPERADMIN",
        defaults={
            "nombre": "SuperAdministrador",
            "descripcion": "Admin sistema",
            "nivel_jerarquico": 1,
            "es_sistema": True,
        },
    )
    return rol


@pytest.fixture
def rol_admin_general(db):
    rol, _ = Rol.objects.get_or_create(
        codigo="ADMIN_GENERAL",
        defaults={
            "nombre": "Administrador General",
            "descripcion": "Admin empresa",
            "nivel_jerarquico": 2,
            "es_sistema": True,
        },
    )
    return rol


@pytest.fixture
def rol_usuario(db):
    rol, _ = Rol.objects.get_or_create(
        codigo="USUARIO",
        defaults={
            "nombre": "Usuario",
            "descripcion": "Usuario operativo",
            "nivel_jerarquico": 3,
            "es_sistema": True,
        },
    )
    return rol


@pytest.fixture
def superadmin(db, rol_superadmin):
    u = Usuario.objects.create_user(
        email="superadmin@test.sys",
        password="test1234",
        is_staff=True,
        is_superuser=True,
    )
    u.rol = rol_superadmin
    u.empresa = None
    u.save(skip_validation=True)
    return u


@pytest.fixture
def admin_general(db, empresa, rol_admin_general):
    u = Usuario.objects.create_user(
        email="admin@empresa-rbac.com",
        password="test1234",
    )
    u.rol = rol_admin_general
    u.empresa = empresa
    u.save(skip_validation=True)
    return u


@pytest.fixture
def usuario_sin_permisos(db, empresa, rol_usuario):
    u = Usuario.objects.create_user(
        email="user@empresa-rbac.com",
        password="test1234",
    )
    u.rol = rol_usuario
    u.empresa = empresa
    u.save(skip_validation=True)
    return u


@pytest.fixture
def permiso_presupuesto_ver(db):
    p, _ = Permiso.objects.get_or_create(
        codigo="presupuesto.ver",
        defaults={
            "nombre": "Ver Presupuesto",
            "descripcion": "Ver información presupuestal",
            "modulo": "PRESUPUESTO",
            "activo": True,
        },
    )
    return p


@pytest.fixture
def usuario_con_permiso(db, empresa, rol_usuario, permiso_presupuesto_ver):
    u = Usuario.objects.create_user(
        email="user_perm@empresa-rbac.com",
        password="test1234",
    )
    u.rol = rol_usuario
    u.empresa = empresa
    u.save(skip_validation=True)
    u.permisos.add(permiso_presupuesto_ver)
    return u


# ---------------------------------------------------------------------------
# Tests: IsSuperAdmin
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestIsSuperAdmin:

    def test_superadmin_tiene_acceso(self, superadmin):
        """SUPERADMIN debe pasar la verificación."""
        perm = IsSuperAdmin()
        req = _make_request(superadmin)
        assert perm.has_permission(req, None) is True

    def test_admin_general_no_tiene_acceso(self, admin_general):
        """ADMIN_GENERAL NO debe pasar IsSuperAdmin."""
        perm = IsSuperAdmin()
        req = _make_request(admin_general)
        assert perm.has_permission(req, None) is False

    def test_usuario_no_tiene_acceso(self, usuario_sin_permisos):
        """USUARIO regular NO debe pasar IsSuperAdmin."""
        perm = IsSuperAdmin()
        req = _make_request(usuario_sin_permisos)
        assert perm.has_permission(req, None) is False

    def test_anonimo_no_tiene_acceso(self):
        """Usuario anónimo NO debe pasar IsSuperAdmin."""
        perm = IsSuperAdmin()
        req = _make_anon_request()
        assert perm.has_permission(req, None) is False

    def test_usuario_inactivo_no_tiene_acceso(self, superadmin):
        """SuperAdmin inactivo NO debe pasar la verificación."""
        superadmin.is_active = False
        superadmin.save(skip_validation=True)
        perm = IsSuperAdmin()
        req = _make_request(superadmin)
        assert perm.has_permission(req, None) is False

    def test_has_object_permission_delega_a_has_permission(self, superadmin):
        """has_object_permission debe ser equivalente a has_permission."""
        perm = IsSuperAdmin()
        req = _make_request(superadmin)
        obj = MagicMock()
        assert perm.has_object_permission(req, None, obj) is True


# ---------------------------------------------------------------------------
# Tests: IsAdminGeneral
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestIsAdminGeneral:

    def test_admin_general_tiene_acceso(self, admin_general):
        """ADMIN_GENERAL debe pasar la verificación."""
        perm = IsAdminGeneral()
        req = _make_request(admin_general)
        assert perm.has_permission(req, None) is True

    def test_superadmin_no_tiene_acceso(self, superadmin):
        """SUPERADMIN NO debe pasar IsAdminGeneral (usa sus propios endpoints)."""
        perm = IsAdminGeneral()
        req = _make_request(superadmin)
        assert perm.has_permission(req, None) is False

    def test_usuario_no_tiene_acceso(self, usuario_sin_permisos):
        """USUARIO regular NO debe pasar IsAdminGeneral."""
        perm = IsAdminGeneral()
        req = _make_request(usuario_sin_permisos)
        assert perm.has_permission(req, None) is False

    def test_anonimo_no_tiene_acceso(self):
        """Usuario anónimo NO debe pasar IsAdminGeneral."""
        perm = IsAdminGeneral()
        req = _make_anon_request()
        assert perm.has_permission(req, None) is False


# ---------------------------------------------------------------------------
# Tests: IsAdminOrSuperAdmin
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestIsAdminOrSuperAdmin:

    def test_superadmin_tiene_acceso(self, superadmin):
        perm = IsAdminOrSuperAdmin()
        assert perm.has_permission(_make_request(superadmin), None) is True

    def test_admin_general_tiene_acceso(self, admin_general):
        perm = IsAdminOrSuperAdmin()
        assert perm.has_permission(_make_request(admin_general), None) is True

    def test_usuario_no_tiene_acceso(self, usuario_sin_permisos):
        perm = IsAdminOrSuperAdmin()
        assert perm.has_permission(_make_request(usuario_sin_permisos), None) is False

    def test_anonimo_no_tiene_acceso(self):
        perm = IsAdminOrSuperAdmin()
        assert perm.has_permission(_make_anon_request(), None) is False


# ---------------------------------------------------------------------------
# Tests: HasPermiso (factory)
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestHasPermiso:

    def test_usuario_con_permiso_asignado_tiene_acceso(self, usuario_con_permiso):
        """Usuario con 'presupuesto.ver' asignado debe pasar."""
        perm = HasPermiso("presupuesto.ver")
        req = _make_request(usuario_con_permiso)
        assert perm.has_permission(req, None) is True

    def test_usuario_sin_permiso_no_tiene_acceso(self, usuario_sin_permisos):
        """Usuario sin permisos asignados NO debe pasar."""
        perm = HasPermiso("presupuesto.ver")
        req = _make_request(usuario_sin_permisos)
        assert perm.has_permission(req, None) is False

    def test_admin_general_tiene_acceso_sin_permiso_explicito(self, admin_general):
        """ADMIN_GENERAL tiene todos los permisos implícitamente."""
        perm = HasPermiso("presupuesto.ver")
        req = _make_request(admin_general)
        assert perm.has_permission(req, None) is True

    def test_superadmin_tiene_acceso_sin_permiso_explicito(self, superadmin):
        """SUPERADMIN tiene todos los permisos implícitamente."""
        perm = HasPermiso("presupuesto.ver")
        req = _make_request(superadmin)
        assert perm.has_permission(req, None) is True

    def test_permiso_inexistente_retorna_false(self, usuario_sin_permisos):
        """Un código de permiso que no existe debe retornar False."""
        perm = HasPermiso("modulo.permiso_que_no_existe_en_bd")
        req = _make_request(usuario_sin_permisos)
        assert perm.has_permission(req, None) is False

    def test_anonimo_no_tiene_acceso(self):
        perm = HasPermiso("presupuesto.ver")
        req = _make_anon_request()
        assert perm.has_permission(req, None) is False

    def test_factory_retorna_instancias_distintas(self):
        """Cada llamada a HasPermiso() retorna una instancia independiente."""
        p1 = HasPermiso("modulo.a")
        p2 = HasPermiso("modulo.b")
        assert p1 is not p2
        assert p1.codigo_permiso == "modulo.a"
        assert p2.codigo_permiso == "modulo.b"

    def test_mensaje_de_error_contiene_codigo(self):
        """El mensaje de error debe identificar el permiso requerido."""
        perm = HasPermiso("presupuesto.crear")
        assert "presupuesto.crear" in perm.message


# ---------------------------------------------------------------------------
# Tests: EmpresaDataIsolation
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestEmpresaDataIsolation:

    def _make_obj(self, empresa):
        obj = MagicMock()
        obj.empresa = empresa
        obj.pk = 1
        obj.__class__.__name__ = "MockModel"
        return obj

    def test_usuario_accede_a_objeto_de_su_empresa(self, admin_general, empresa):
        """Usuario puede acceder a objeto de su propia empresa."""
        perm = EmpresaDataIsolation()
        req = _make_request(admin_general)
        obj = self._make_obj(empresa)
        assert perm.has_object_permission(req, None, obj) is True

    def test_usuario_no_accede_a_objeto_de_otra_empresa(self, admin_general, empresa_b):
        """Usuario NO puede acceder a objeto de otra empresa."""
        perm = EmpresaDataIsolation()
        req = _make_request(admin_general)
        obj = self._make_obj(empresa_b)
        assert perm.has_object_permission(req, None, obj) is False

    def test_superadmin_accede_a_cualquier_empresa(self, superadmin, empresa, empresa_b):
        """SuperAdmin puede acceder a objetos de cualquier empresa."""
        perm = EmpresaDataIsolation()
        req = _make_request(superadmin)
        for emp in (empresa, empresa_b):
            obj = self._make_obj(emp)
            assert perm.has_object_permission(req, None, obj) is True

    def test_anonimo_no_tiene_acceso(self, empresa):
        """Usuario anónimo nunca debe pasar has_object_permission."""
        perm = EmpresaDataIsolation()
        req = _make_anon_request()
        obj = self._make_obj(empresa)
        assert perm.has_object_permission(req, None, obj) is False

    def test_objeto_sin_campo_empresa_retorna_false(self, admin_general):
        """Objeto sin atributo 'empresa' debe rechazarse de forma segura."""
        perm = EmpresaDataIsolation()
        req = _make_request(admin_general)
        obj = MagicMock(spec=[])  # objeto sin atributos
        assert perm.has_object_permission(req, None, obj) is False
