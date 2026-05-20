"""
URLs para el módulo de gestión de usuarios
"""
from django.urls import path
from .views.usuario_views import (
    listar_roles_disponibles,
    crear_usuario,
    listar_usuarios,
    detalle_usuario,
    reenviar_notificacion,
    cambiar_estado_usuario,
    activar_cuenta_usuario,
    obtener_permisos_usuario,
    asignar_permisos_usuario,
    remover_permisos_usuario,
    listar_todos_permisos,
    editar_usuario,
    cambiar_email_usuario
)

app_name = 'gestion_usuarios'

urlpatterns = [
    # Endpoints para Admin General
    path('roles/', listar_roles_disponibles, name='listar_roles'),
    path('crear/', crear_usuario, name='crear_usuario'),
    path('listar/', listar_usuarios, name='listar_usuarios'),
    path('<int:usuario_id>/', detalle_usuario, name='detalle_usuario'),
    path('<int:usuario_id>/editar/', editar_usuario, name='editar_usuario'),
    path('<int:usuario_id>/cambiar-email/', cambiar_email_usuario, name='cambiar_email_usuario'),
    path('reenviar-notificacion/', reenviar_notificacion, name='reenviar_notificacion'),
    path('<int:usuario_id>/cambiar-estado/', cambiar_estado_usuario, name='cambiar_estado_usuario'),
    
    # Gestión de permisos
    path('permisos/disponibles/', listar_todos_permisos, name='listar_permisos'),
    path('<int:usuario_id>/permisos/', obtener_permisos_usuario, name='obtener_permisos'),
    path('<int:usuario_id>/permisos/asignar/', asignar_permisos_usuario, name='asignar_permisos'),
    path('<int:usuario_id>/permisos/remover/', remover_permisos_usuario, name='remover_permisos'),
    
    # Endpoint público para activación
    path('activar-cuenta/', activar_cuenta_usuario, name='activar_cuenta'),
]