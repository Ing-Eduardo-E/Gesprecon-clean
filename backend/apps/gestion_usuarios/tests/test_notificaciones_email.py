"""
test_notificaciones_email.py
Suite de pruebas para el flujo de notificaciones por email en GESPRECON.

Cubre:
  Part 1 – Unit tests · NotificacionService
           (apps.autenticacion.services.autenticacion.notificacion_service)
  Part 2 – Unit tests · GestionUsuarioService
           (apps.gestion_usuarios.services.usuario_service)
  Part 3 – Integration tests · API endpoints (DRF / APIClient)

Estrategia de mocking:
  * render_to_string  → se mockea para evitar cargar plantillas HTML reales.
  * _enviar_email_async → función de módulo que despacha el hilo; se mockea
    directamente para validar el contrato de llamada (subject, recipient_list).
  * threading.Thread  → se reemplaza con SyncThread (véase conftest) en los
    tests del pipeline completo, de modo que send_mail se invoca de forma
    síncrona dentro del mismo hilo de test.
  * send_mail         → mock final que evita conexiones SMTP reales.
"""

import pytest
from unittest.mock import patch, MagicMock, call
from rest_framework import status

# ---------------------------------------------------------------------------
# Rutas de módulo usadas en los patches (donde se IMPORTA, no donde se define)
# ---------------------------------------------------------------------------
_NOTIF_SVC = "apps.autenticacion.services.autenticacion.notificacion_service"
_GESTION_SVC = "apps.gestion_usuarios.services.usuario_service"
_GESTION_VIEWS = "apps.gestion_usuarios.views.usuario_views"


# ===========================================================================
# PART 1 · Unit tests · NotificacionService
# ===========================================================================

class TestNotificacionServiceEnviarUsuarioCreado:
    """
    NotificacionService.enviar_notificacion_usuario_creado()
    Valida que el email llegue al destinatario correcto con el asunto adecuado.
    """

    def _build_mock_usuario(self, email="destino@test.com", empresa_nombre="EmpresaTest"):
        """Construye un objeto usuario-simulado sin necesidad de BD."""
        usuario = MagicMock()
        usuario.email = email
        usuario.get_full_name.return_value = "Juan Empleado"
        usuario.empresa.nombre = empresa_nombre
        return usuario

    # ------------------------------------------------------------------
    # 1.1 · Destinatario correcto
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="<html>contenido</html>")
    @patch(f"{_NOTIF_SVC}._enviar_email_async")
    def test_destinatario_es_el_email_del_usuario(self, mock_async, mock_render):
        """El email debe enviarse al correo del usuario recién creado."""
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_mock_usuario(email="nuevo@empresa.com")
        resultado = NotificacionService.enviar_notificacion_usuario_creado(
            usuario=usuario,
            password_temporal="Temp1234!",
            admin_creador=MagicMock(get_full_name=lambda: "Admin"),
        )

        assert resultado["success"] is True
        _, kwargs = mock_async.call_args
        assert "nuevo@empresa.com" in kwargs["recipient_list"]

    # ------------------------------------------------------------------
    # 1.2 · Asunto contiene "GESPRECON" y "Bienvenido"
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="texto plano")
    @patch(f"{_NOTIF_SVC}._enviar_email_async")
    def test_asunto_contiene_credenciales_gesprecon(self, mock_async, mock_render):
        """El subject debe identificar al sistema (GESPRECON) y credenciales."""
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_mock_usuario()
        NotificacionService.enviar_notificacion_usuario_creado(
            usuario=usuario,
            password_temporal="Temp1234!",
        )

        _, kwargs = mock_async.call_args
        asunto = kwargs["subject"].lower()
        assert "gesprecon" in asunto or "bienvenido" in asunto or "credenciales" in asunto

    # ------------------------------------------------------------------
    # 1.3 · Template correcto en render_to_string
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="html")
    @patch(f"{_NOTIF_SVC}._enviar_email_async")
    def test_usa_template_usuario_creado(self, mock_async, mock_render):
        """render_to_string debe ser llamado con 'email/usuario_creado.html'."""
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_mock_usuario()
        NotificacionService.enviar_notificacion_usuario_creado(
            usuario=usuario,
            password_temporal="Temp1234!",
        )

        templates_usados = [c.args[0] for c in mock_render.call_args_list]
        assert "email/usuario_creado.html" in templates_usados

    # ------------------------------------------------------------------
    # 1.4 · Contexto incluye la contraseña temporal
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="html")
    @patch(f"{_NOTIF_SVC}._enviar_email_async")
    def test_contexto_incluye_password_temporal(self, mock_async, mock_render):
        """El contexto del template debe incluir password_temporal."""
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_mock_usuario()
        NotificacionService.enviar_notificacion_usuario_creado(
            usuario=usuario,
            password_temporal="ClaveUnica999!",
        )

        # El primer call a render_to_string es para el template HTML
        primer_call_ctx = mock_render.call_args_list[0].args[1]
        assert primer_call_ctx["password_temporal"] == "ClaveUnica999!"

    # ------------------------------------------------------------------
    # 1.5 · Pipeline completo con hilo síncrono
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="contenido_html")
    @patch(f"{_NOTIF_SVC}.send_mail", return_value=1)
    @patch(f"{_NOTIF_SVC}.threading")
    def test_pipeline_completo_llama_send_mail(
        self, mock_threading, mock_send_mail, mock_render, sync_thread_class
    ):
        """
        Usando SyncThread para ejecutar el hilo síncronamente,
        send_mail debe recibir el email del usuario como destinatario.
        """
        mock_threading.Thread = sync_thread_class  # hilo síncrono

        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_mock_usuario(email="hilo@empresa.com")
        resultado = NotificacionService.enviar_notificacion_usuario_creado(
            usuario=usuario,
            password_temporal="Hilo1234!",
        )

        assert resultado["success"] is True
        assert mock_send_mail.called
        _, smtp_kwargs = mock_send_mail.call_args
        assert "hilo@empresa.com" in smtp_kwargs["recipient_list"]

    # ------------------------------------------------------------------
    # 1.6 · Retorna success=False si render_to_string explota
    # ------------------------------------------------------------------

    @patch(
        f"{_NOTIF_SVC}.render_to_string",
        side_effect=Exception("Template no encontrado"),
    )
    def test_maneja_excepcion_en_render(self, mock_render):
        """Si render_to_string lanza excepción, el resultado debe ser success=False."""
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_mock_usuario()
        resultado = NotificacionService.enviar_notificacion_usuario_creado(
            usuario=usuario,
            password_temporal="Temp!",
        )

        assert resultado["success"] is False


# ---------------------------------------------------------------------------

class TestNotificacionServiceEnviarPasswordTemporal:
    """
    NotificacionService.enviar_password_temporal()
    """

    def _build_usuario(self, email="usuario@test.com"):
        u = MagicMock()
        u.email = email
        u.get_full_name.return_value = "Usuario Test"
        u.empresa.nombre = "Empresa Test"
        return u

    # ------------------------------------------------------------------
    # 2.1 · Destinatario correcto
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="html")
    @patch(f"{_NOTIF_SVC}._enviar_email_async")
    def test_destinatario_es_email_del_usuario(self, mock_async, mock_render):
        """El email temporal debe enviarse al email del usuario destinatario."""
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_usuario("reset@empresa.com")
        resultado = NotificacionService.enviar_password_temporal(
            usuario=usuario,
            password_temporal="NuevaClave99!",
            motivo="restablecimiento",
        )

        assert resultado["success"] is True
        _, kwargs = mock_async.call_args
        assert "reset@empresa.com" in kwargs["recipient_list"]

    # ------------------------------------------------------------------
    # 2.2 · Asunto con "contraseña temporal"
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="html")
    @patch(f"{_NOTIF_SVC}._enviar_email_async")
    def test_asunto_identifica_password_temporal(self, mock_async, mock_render):
        """El subject debe mencionar 'contraseña temporal' o similar."""
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_usuario()
        NotificacionService.enviar_password_temporal(
            usuario=usuario,
            password_temporal="NuevaClave99!",
        )

        _, kwargs = mock_async.call_args
        asunto = kwargs["subject"].lower()
        assert any(
            palabra in asunto
            for palabra in ("contrase", "temporal", "nueva", "password")
        )

    # ------------------------------------------------------------------
    # 2.3 · Template password_temporal.html
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="html")
    @patch(f"{_NOTIF_SVC}._enviar_email_async")
    def test_usa_template_password_temporal(self, mock_async, mock_render):
        """render_to_string debe llamarse con 'email/password_temporal.html'."""
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_usuario()
        NotificacionService.enviar_password_temporal(
            usuario=usuario,
            password_temporal="Clave999!",
        )

        templates = [c.args[0] for c in mock_render.call_args_list]
        assert "email/password_temporal.html" in templates

    # ------------------------------------------------------------------
    # 2.4 · Motivo incluido en el contexto (con mapeo a texto legible)
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="html")
    @patch(f"{_NOTIF_SVC}._enviar_email_async")
    def test_motivo_incluido_en_contexto(self, mock_async, mock_render):
        """
        El motivo se mapea a texto legible antes de pasarlo al template.
        Motivos conocidos tienen traducción; motivos desconocidos usan el
        valor original con guiones bajos reemplazados por espacios.
        """
        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_usuario()

        # Motivo conocido → texto legible
        NotificacionService.enviar_password_temporal(
            usuario=usuario,
            password_temporal="X",
            motivo="olvido_contrasena",
        )
        ctx = mock_render.call_args_list[0].args[1]
        assert ctx["motivo"] == "recuperación por contraseña olvidada"

        mock_render.reset_mock()

        # Motivo desconocido → guiones bajos a espacios
        NotificacionService.enviar_password_temporal(
            usuario=usuario,
            password_temporal="X",
            motivo="motivo_personalizado",
        )
        ctx2 = mock_render.call_args_list[0].args[1]
        assert ctx2["motivo"] == "motivo personalizado"

    # ------------------------------------------------------------------
    # 2.5 · Pipeline con hilo síncrono
    # ------------------------------------------------------------------

    @patch(f"{_NOTIF_SVC}.render_to_string", return_value="html")
    @patch(f"{_NOTIF_SVC}.send_mail", return_value=1)
    @patch(f"{_NOTIF_SVC}.threading")
    def test_pipeline_completo_envia_a_destinatario(
        self, mock_threading, mock_send_mail, mock_render, sync_thread_class
    ):
        """Pipeline completo verifica destinatario en send_mail."""
        mock_threading.Thread = sync_thread_class

        from apps.autenticacion.services.autenticacion.notificacion_service import (
            NotificacionService,
        )

        usuario = self._build_usuario("pipeline@test.com")
        NotificacionService.enviar_password_temporal(
            usuario=usuario,
            password_temporal="Pipeline1!",
        )

        _, kw = mock_send_mail.call_args
        assert "pipeline@test.com" in kw["recipient_list"]


# ===========================================================================
# PART 2 · Unit tests · GestionUsuarioService
# ===========================================================================

@pytest.mark.django_db
class TestCrearUsuarioEmpresa:
    """
    GestionUsuarioService.crear_usuario_empresa()
    Valida creación de usuario, generación/uso de contraseña y errores.
    """

    # ------------------------------------------------------------------
    # 3.1 · Contraseña automática cuando no se provee password_manual
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.GestionUsuarioService.generar_password_temporal",
           return_value="AutoPass999!")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_genera_password_automatica(
        self, mock_async, mock_gen, empresa, rol_usuario_estandar, admin_usuario
    ):
        """Si password_manual es None, debe generarse contraseña aleatoria."""
        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        resultado = GestionUsuarioService.crear_usuario_empresa(
            email="auto@empresa.com",
            first_name="Auto",
            last_name="Prueba",
            telefono="3001234567",
            rol_id=rol_usuario_estandar.id,
            empresa=empresa,
            admin_creador=admin_usuario,
            password_manual=None,
        )

        assert resultado["success"] is True
        assert resultado["password_temporal"] == "AutoPass999!"
        mock_gen.assert_called_once()

    # ------------------------------------------------------------------
    # 3.2 · Se usa password_manual cuando se provee
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.GestionUsuarioService.generar_password_temporal")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_usa_password_manual(
        self, mock_async, mock_gen, empresa, rol_usuario_estandar, admin_usuario
    ):
        """Si se provee password_manual, se usa sin generar una nueva."""
        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        resultado = GestionUsuarioService.crear_usuario_empresa(
            email="manual@empresa.com",
            first_name="Manual",
            last_name="Prueba",
            telefono="3001234567",
            rol_id=rol_usuario_estandar.id,
            empresa=empresa,
            admin_creador=admin_usuario,
            password_manual="Personeria2024*",
        )

        assert resultado["success"] is True
        assert resultado["password_temporal"] == "Personeria2024*"
        # generar_password_temporal no debe invocarse
        mock_gen.assert_not_called()

    # ------------------------------------------------------------------
    # 3.3 · Usuario persiste en BD
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_usuario_creado_en_base_de_datos(
        self, mock_async, empresa, rol_usuario_estandar, admin_usuario
    ):
        """El usuario debe existir en la BD tras la creación."""
        from django.contrib.auth import get_user_model
        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        User = get_user_model()
        resultado = GestionUsuarioService.crear_usuario_empresa(
            email="bd@empresa.com",
            first_name="BDTest",
            last_name="Usuario",
            telefono="",
            rol_id=rol_usuario_estandar.id,
            empresa=empresa,
            admin_creador=admin_usuario,
        )

        assert resultado["success"] is True
        assert User.objects.filter(email="bd@empresa.com").exists()

    # ------------------------------------------------------------------
    # 3.4 · Email duplicado retorna error
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_email_duplicado_retorna_error(
        self, mock_async, empresa, rol_usuario_estandar, admin_usuario
    ):
        """Crear un segundo usuario con el mismo email debe fallar con success=False."""
        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        kwargs = dict(
            email="duplicado@empresa.com",
            first_name="X",
            last_name="Y",
            telefono="",
            rol_id=rol_usuario_estandar.id,
            empresa=empresa,
            admin_creador=admin_usuario,
        )
        GestionUsuarioService.crear_usuario_empresa(**kwargs)
        resultado = GestionUsuarioService.crear_usuario_empresa(**kwargs)

        assert resultado["success"] is False
        assert "email" in resultado.get("error", "").lower() or "registrado" in resultado.get("error", "").lower()

    # ------------------------------------------------------------------
    # 3.5 · Rol inválido retorna error
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_rol_invalido_retorna_error(
        self, mock_async, empresa, admin_usuario
    ):
        """Un rol_id inexistente debe retornar success=False."""
        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        resultado = GestionUsuarioService.crear_usuario_empresa(
            email="sinrol@empresa.com",
            first_name="Sin",
            last_name="Rol",
            telefono="",
            rol_id=9999,  # no existe
            empresa=empresa,
            admin_creador=admin_usuario,
        )

        assert resultado["success"] is False

    # ------------------------------------------------------------------
    # 3.6 · Rol SUPERADMIN bloqueado
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_rol_superadmin_bloqueado(
        self, mock_async, empresa, admin_usuario, rol_superadmin
    ):
        """No se deben crear usuarios con rol SUPERADMIN desde el servicio."""
        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        resultado = GestionUsuarioService.crear_usuario_empresa(
            email="superadmin.nuevo@empresa.com",
            first_name="Nuevo",
            last_name="Super",
            telefono="",
            rol_id=rol_superadmin.id,
            empresa=empresa,
            admin_creador=admin_usuario,
        )

        assert resultado["success"] is False


# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestEnviarNotificacionBienvenidaGestion:
    """
    GestionUsuarioService.enviar_notificacion_bienvenida()
    """

    # ------------------------------------------------------------------
    # 4.1 · _enviar_email_async se invoca con el email del usuario
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="<html/>")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_destinatario_correcto(
        self, mock_async, mock_render, empresa, admin_usuario, usuario_pendiente
    ):
        """La función asíncrona debe recibir el email del usuario como destinatario."""
        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        resultado = GestionUsuarioService.enviar_notificacion_bienvenida(
            usuario=usuario_pendiente,
            password_temporal="Bienvenida1!",
            admin_creador=admin_usuario,
        )

        assert resultado["success"] is True
        _, kwargs = mock_async.call_args
        assert usuario_pendiente.email in kwargs["recipient_list"]

    # ------------------------------------------------------------------
    # 4.2 · Asunto menciona la empresa
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="texto")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_asunto_menciona_gesprecon(
        self, mock_async, mock_render, empresa, admin_usuario, usuario_pendiente
    ):
        """El asunto debe contener el nombre del sistema o la empresa."""
        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        GestionUsuarioService.enviar_notificacion_bienvenida(
            usuario=usuario_pendiente,
            password_temporal="Pass!",
            admin_creador=admin_usuario,
        )

        _, kwargs = mock_async.call_args
        asunto = kwargs["subject"].lower()
        assert "gesprecon" in asunto or empresa.nombre.lower()[:5] in asunto

    # ------------------------------------------------------------------
    # 4.3 · Pipeline completo - send_mail recibe destinatario
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}.send_mail", return_value=1)
    @patch(f"{_GESTION_SVC}.threading")
    def test_pipeline_completo_send_mail(
        self,
        mock_threading,
        mock_send_mail,
        mock_render,
        empresa,
        admin_usuario,
        usuario_pendiente,
        sync_thread_class,
    ):
        """Pipeline completo con hilo síncrono verifica send_mail."""
        mock_threading.Thread = sync_thread_class

        from apps.gestion_usuarios.services.usuario_service import GestionUsuarioService

        GestionUsuarioService.enviar_notificacion_bienvenida(
            usuario=usuario_pendiente,
            password_temporal="Pipeline1!",
            admin_creador=admin_usuario,
        )

        assert mock_send_mail.called
        _, kw = mock_send_mail.call_args
        assert usuario_pendiente.email in kw["recipient_list"]


# ===========================================================================
# PART 3 · Integration tests · API endpoints
# ===========================================================================

@pytest.mark.django_db
class TestCrearUsuarioAPIEndpoint:
    """
    POST /api/usuarios/crear/
    Valida el flujo completo desde la petición HTTP hasta el despacho del email.
    """

    URL = "/api/usuarios/crear/"

    def _payload_auto(self, rol_id):
        return {
            "email": "nuevo.api@empresa.com",
            "first_name": "Nuevo",
            "last_name": "Empleado",
            "telefono": "3101234567",
            "rol": rol_id,
            "generar_password_automatica": True,
        }

    def _payload_manual(self, rol_id):
        return {
            "email": "manual.api@empresa.com",
            "first_name": "Manual",
            "last_name": "API",
            "telefono": "3101234567",
            "rol": rol_id,
            "generar_password_automatica": False,
            "password": "ManualSeguro2024!",
            "password_confirm": "ManualSeguro2024!",
        }

    # ------------------------------------------------------------------
    # 5.1 · Creación con contraseña automática → HTTP 201
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_crear_usuario_auto_retorna_201(
        self, mock_async, mock_render, api_client_admin, rol_usuario_estandar
    ):
        """Admin crea usuario con contraseña auto → respuesta HTTP 201."""
        response = api_client_admin.post(
            self.URL,
            data=self._payload_auto(rol_usuario_estandar.id),
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["success"] is True

    # ------------------------------------------------------------------
    # 5.2 · Creación con contraseña automática → se llama _enviar_email_async
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_auto_password_dispara_email_notificacion(
        self, mock_async, mock_render, api_client_admin, rol_usuario_estandar
    ):
        """Al crear usuario con auto-password, el servicio de email debe invocarse."""
        api_client_admin.post(
            self.URL,
            data=self._payload_auto(rol_usuario_estandar.id),
            format="json",
        )

        assert mock_async.called, "Esperaba que _enviar_email_async fuera llamado"

    # ------------------------------------------------------------------
    # 5.3 · Destinatario del email es el nuevo usuario
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_notificacion_enviada_al_email_del_nuevo_usuario(
        self, mock_async, mock_render, api_client_admin, rol_usuario_estandar
    ):
        """El email de notificación debe enviarse al correo del usuario creado."""
        payload = self._payload_auto(rol_usuario_estandar.id)
        api_client_admin.post(self.URL, data=payload, format="json")

        _, kwargs = mock_async.call_args
        assert payload["email"] in kwargs["recipient_list"]

    # ------------------------------------------------------------------
    # 5.4 · Asunto del email contiene "GESPRECON" o la empresa
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_asunto_email_contiene_empresa_o_gesprecon(
        self, mock_async, mock_render, api_client_admin, rol_usuario_estandar, empresa
    ):
        """El asunto debe identificar al sistema o a la empresa."""
        api_client_admin.post(
            self.URL,
            data=self._payload_auto(rol_usuario_estandar.id),
            format="json",
        )

        _, kwargs = mock_async.call_args
        asunto = kwargs["subject"].lower()
        assert "gesprecon" in asunto or empresa.nombre[:5].lower() in asunto

    # ------------------------------------------------------------------
    # 5.5 · Creación con contraseña manual → HTTP 201
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_crear_usuario_manual_retorna_201(
        self, mock_async, mock_render, api_client_admin, rol_usuario_estandar
    ):
        """Admin crea usuario con contraseña manual → respuesta HTTP 201."""
        response = api_client_admin.post(
            self.URL,
            data=self._payload_manual(rol_usuario_estandar.id),
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED

    # ------------------------------------------------------------------
    # 5.6 · Con contraseña manual también se envía notificación
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_password_manual_dispara_email_notificacion(
        self, mock_async, mock_render, api_client_admin, rol_usuario_estandar
    ):
        """Contraseña manual también debe disparar la notificación por email."""
        api_client_admin.post(
            self.URL,
            data=self._payload_manual(rol_usuario_estandar.id),
            format="json",
        )

        assert mock_async.called

    # ------------------------------------------------------------------
    # 5.7 · Sin authentication → 401
    # ------------------------------------------------------------------

    def test_usuario_no_autenticado_retorna_401(self, api_client, rol_usuario_estandar):
        """Petición sin token debe retornar HTTP 401."""
        response = api_client.post(
            self.URL,
            data=self._payload_auto(rol_usuario_estandar.id),
            format="json",
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    # ------------------------------------------------------------------
    # 5.8 · Email duplicado → 400
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_email_duplicado_retorna_400(
        self, mock_async, mock_render, api_client_admin, rol_usuario_estandar
    ):
        """Crear un usuario con un email ya registrado debe retornar HTTP 400."""
        payload = self._payload_auto(rol_usuario_estandar.id)
        api_client_admin.post(self.URL, data=payload, format="json")
        response = api_client_admin.post(self.URL, data=payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    # ------------------------------------------------------------------
    # 5.9 · Contraseñas que no coinciden → 400
    # ------------------------------------------------------------------

    def test_passwords_no_coinciden_retorna_400(
        self, api_client_admin, rol_usuario_estandar
    ):
        """Si password != password_confirm, la API debe retornar 400."""
        payload = {
            "email": "mismatch@empresa.com",
            "first_name": "X",
            "last_name": "Y",
            "rol": rol_usuario_estandar.id,
            "generar_password_automatica": False,
            "password": "Clave2024!",
            "password_confirm": "ClaveDistinta2024!",
        }

        response = api_client_admin.post(self.URL, data=payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    # ------------------------------------------------------------------
    # 5.10 · Campo password vacío con modo manual → 400
    # ------------------------------------------------------------------

    def test_modo_manual_sin_password_retorna_400(
        self, api_client_admin, rol_usuario_estandar
    ):
        """generar_password_automatica=False sin proveer password debe fallar."""
        payload = {
            "email": "nopass@empresa.com",
            "first_name": "X",
            "last_name": "Y",
            "rol": rol_usuario_estandar.id,
            "generar_password_automatica": False,
            "password": "",
            "password_confirm": "",
        }

        response = api_client_admin.post(self.URL, data=payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    # ------------------------------------------------------------------
    # 5.11 · Respuesta incluye notificacion_enviada
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_respuesta_incluye_flag_notificacion_enviada(
        self, mock_async, mock_render, api_client_admin, rol_usuario_estandar
    ):
        """La respuesta JSON debe exponer 'notificacion_enviada: true'."""
        response = api_client_admin.post(
            self.URL,
            data=self._payload_auto(rol_usuario_estandar.id),
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data.get("notificacion_enviada") is True


# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestReenviarNotificacionAPIEndpoint:
    """
    POST /api/usuarios/reenviar-notificacion/
    Valida el reenvío de credenciales a usuarios que aún no activaron su cuenta.
    """

    URL = "/api/usuarios/reenviar-notificacion/"

    # ------------------------------------------------------------------
    # 6.1 · Reenvío exitoso → HTTP 200 + email disparado
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_reenvio_exitoso_devuelve_200(
        self, mock_async, mock_render, api_client_admin, usuario_pendiente
    ):
        """Admin reenvía notificación a usuario pendiente → HTTP 200."""
        response = api_client_admin.post(
            self.URL,
            data={"usuario_id": usuario_pendiente.id},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data["success"] is True

    # ------------------------------------------------------------------
    # 6.2 · Email enviado al destinatario correcto en el reenvío
    # ------------------------------------------------------------------

    @patch(f"{_GESTION_SVC}.render_to_string", return_value="html")
    @patch(f"{_GESTION_SVC}._enviar_email_async")
    def test_reenvio_envia_al_email_correcto(
        self, mock_async, mock_render, api_client_admin, usuario_pendiente
    ):
        """El email de reenvío debe ir al email del usuario pendiente."""
        api_client_admin.post(
            self.URL,
            data={"usuario_id": usuario_pendiente.id},
            format="json",
        )

        assert mock_async.called
        _, kwargs = mock_async.call_args
        assert usuario_pendiente.email in kwargs["recipient_list"]

    # ------------------------------------------------------------------
    # 6.3 · Serializer rechaza usuario_id inexistente → 400
    # ------------------------------------------------------------------

    def test_usuario_inexistente_retorna_400(self, api_client_admin):
        """
        El serializador ReenviarNotificacionSerializer valida que el usuario_id
        exista en la BD. Si no existe, retorna HTTP 400 (datos inválidos).
        """
        response = api_client_admin.post(
            self.URL,
            data={"usuario_id": 99999},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    # ------------------------------------------------------------------
    # 6.4 · Usuario ya activo → serializador rechaza con 400
    # ------------------------------------------------------------------

    @pytest.mark.django_db
    def test_usuario_ya_activo_retorna_400(self, api_client_admin, admin_usuario):
        """
        El serializador valida is_first_login. Si el usuario ya activó su cuenta
        (is_first_login=False), el serializador retorna HTTP 400.
        """
        response = api_client_admin.post(
            self.URL,
            data={"usuario_id": admin_usuario.id},  # admin ya tiene is_first_login=False
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
