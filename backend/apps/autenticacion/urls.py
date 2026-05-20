from django.urls import path
from apps.autenticacion.views import (
    # Auth views
    login_view,
    refresh_token_view,
    logout_view,
    validate_password_view,
    register_view,
    mis_permisos_view,
    # Usuario views
    registro_usuario_view,
    lista_usuarios_view,
    detalle_usuario_view,
    actualizar_usuario_view,
    cambiar_password_view,
    reset_password_view,
    desactivar_usuario_view,
    perfil_usuario_view,
    # Recuperación views
    solicitar_recuperacion_view,
    validar_codigo_view,
    restablecer_password_view,
    limpiar_tokens_view,
    # Notificación views
    enviar_notificacion_usuario_creado_view,
    enviar_password_temporal_view,
    reenviar_credenciales_view,
    test_email_view
)
# Import the new simple view directly
from apps.autenticacion.views.autenticacion.usuario_views import SimpleChangePasswordView
# Import preferencias views
from apps.autenticacion.views.preferencias_views import (
    PreferenciasUsuarioView,
    PreferenciasResetView
)

app_name = 'autenticacion'

urlpatterns = [
    # === AUTENTICACIÓN ===
    path('login/', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('refresh/', refresh_token_view, name='refresh_token'),
    path('logout/', logout_view, name='logout'),
    path('validate-password/', validate_password_view, name='validate_password'),
    path('mis-permisos/', mis_permisos_view, name='mis_permisos'),

    # === USUARIOS ===
    path('usuarios/', lista_usuarios_view, name='lista_usuarios'),
    path('usuarios/registro/', registro_usuario_view, name='registro_usuario'),
    path('usuarios/perfil/', perfil_usuario_view, name='perfil_usuario'),
    path('usuarios/<int:usuario_id>/', detalle_usuario_view, name='detalle_usuario'),
    path('usuarios/<int:usuario_id>/actualizar/', actualizar_usuario_view, name='actualizar_usuario'),
    path('usuarios/<int:usuario_id>/reset-password/', reset_password_view, name='reset_password'),
    path('usuarios/<int:usuario_id>/desactivar/', desactivar_usuario_view, name='desactivar_usuario'),
    # Original complex implementation (backup)
    path('usuarios/cambiar-password-complex/', cambiar_password_view, name='cambiar_password_complex'),
    # Simple working implementation - based on previous project architecture
    path('usuarios/cambiar-password/', SimpleChangePasswordView.as_view(), name='cambiar_password'),
    
    # === PREFERENCIAS DE USUARIO ===
    path('usuarios/me/preferencias/', PreferenciasUsuarioView.as_view(), name='preferencias_usuario'),
    path('usuarios/me/preferencias/reset/', PreferenciasResetView.as_view(), name='preferencias_reset'),
    
    # === RECUPERACIÓN DE CONTRASEÑA ===
    path('recuperacion/solicitar/', solicitar_recuperacion_view, name='solicitar_recuperacion'),
    path('recuperacion/validar-codigo/', validar_codigo_view, name='validar_codigo'),
    path('recuperacion/restablecer/', restablecer_password_view, name='restablecer_password'),
    
    # === MANTENIMIENTO ===
    path('mantenimiento/limpiar-tokens/', limpiar_tokens_view, name='limpiar_tokens'),
    
    # === NOTIFICACIONES ===
    path('notificaciones/usuario-creado/', enviar_notificacion_usuario_creado_view, name='notificacion_usuario_creado'),
    path('notificaciones/password-temporal/', enviar_password_temporal_view, name='notificacion_password_temporal'),
    path('notificaciones/reenviar-credenciales/<int:usuario_id>/', reenviar_credenciales_view, name='reenviar_credenciales'),
    
    # === TESTING (TEMPORAL) ===
    path('test/email/', test_email_view, name='test_email'),
]
