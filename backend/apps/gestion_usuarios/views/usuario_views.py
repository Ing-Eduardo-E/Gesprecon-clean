"""
Vistas para gestión de usuarios por Admin General
"""
from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from django.utils import timezone
from django.shortcuts import get_object_or_404

from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.rol import Rol
from apps.autenticacion.services.autenticacion.usuario_service import UsuarioService
from apps.comun.permissions import IsAdminGeneral, IsAdminOrSuperAdmin
from ..serializers.usuario_serializers import (
    UsuarioCreacionSerializer,
    UsuarioListaSerializer,
    UsuarioDetalleSerializer,
    RolSimpleSerializer,
    ReenviarNotificacionSerializer,
    UsuarioActivacionSerializer,
    UsuarioEdicionSerializer,
    CambiarEmailSerializer
)
from ..services.usuario_service import GestionUsuarioService


class UsuariosPagination(PageNumberPagination):
    """Paginación personalizada para usuarios"""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def listar_roles_disponibles(request):
    """
    Obtener lista de roles que puede asignar el Admin General
    """
    try:
        # Excluir SUPERADMIN y roles inactivos
        roles = Rol.objects.filter(
            activo=True
        ).exclude(
            codigo='SUPERADMIN'
        ).order_by('nivel_jerarquico', 'nombre')
        
        serializer = RolSimpleSerializer(roles, many=True)
        
        return Response({
            'success': True,
            'data': serializer.data,
            'message': 'Roles obtenidos exitosamente'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al obtener roles: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def crear_usuario(request):
    """
    Crear nuevo usuario en la empresa
    """
    try:
        serializer = UsuarioCreacionSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response({
                'success': False,
                'errors': serializer.errors,
                'message': 'Datos de entrada inválidos'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Usar el servicio para crear el usuario
        resultado = GestionUsuarioService.crear_usuario_empresa(
            email=serializer.validated_data['email'],
            first_name=serializer.validated_data['first_name'],
            last_name=serializer.validated_data['last_name'],
            telefono=serializer.validated_data.get('telefono', ''),
            rol_id=serializer.validated_data['rol'],
            empresa=request.user.empresa,
            admin_creador=request.user,
            # Si generar_password_automatica=False se usa la contraseña manual
            password_manual=(
                None if serializer.validated_data.get('generar_password_automatica', True)
                else serializer.validated_data.get('password')
            ),
        )
        
        if not resultado['success']:
            return Response({
                'success': False,
                'message': resultado['message'],
                'error': resultado.get('error', '')
            }, status=status.HTTP_400_BAD_REQUEST)
        
        usuario_creado = resultado['usuario']
        password_temporal = resultado['password_temporal']
        
        # Enviar notificación de bienvenida
        notificacion = GestionUsuarioService.enviar_notificacion_bienvenida(
            usuario=usuario_creado,
            password_temporal=password_temporal,
            admin_creador=request.user
        )
        
        # Serializar respuesta
        response_serializer = UsuarioDetalleSerializer(usuario_creado)
        
        return Response({
            'success': True,
            'data': response_serializer.data,
            'message': f'Usuario {usuario_creado.get_full_name()} creado exitosamente. Se ha enviado un email con las credenciales de acceso.',
            'notificacion_enviada': notificacion['success']
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al crear usuario: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def listar_usuarios(request):
    """
    Listar usuarios de la empresa con filtros y paginación
    """
    try:
        # Obtener parámetros de filtro
        search = request.GET.get('search', '')
        rol_id = request.GET.get('rol')
        estado = request.GET.get('estado')  # activo, pendiente, expirado
        
        # Filtrar usuarios de la misma empresa, excluyendo SUPERADMIN
        queryset = Usuario.objects.filter(
            empresa=request.user.empresa
        ).exclude(
            rol__codigo='SUPERADMIN'
        ).select_related('rol', 'created_by')
        
        # Aplicar filtros
        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search)
            )
        
        if rol_id:
            queryset = queryset.filter(rol_id=rol_id)
        
        if estado:
            now = timezone.now()
            if estado == 'activo':
                queryset = queryset.filter(is_first_login=False)
            elif estado == 'pendiente':
                queryset = queryset.filter(
                    Q(is_first_login=True) &
                    (Q(notification_expiry__isnull=True) | Q(notification_expiry__gte=now))
                )
            elif estado == 'expirado':
                queryset = queryset.filter(
                    Q(is_first_login=True) &
                    Q(notification_expiry__lt=now)
                )
        
        # Ordenar por fecha de creación descendente
        queryset = queryset.order_by('-created_at')
        
        # Paginación
        paginator = UsuariosPagination()
        paginated_usuarios = paginator.paginate_queryset(queryset, request)
        
        if paginated_usuarios is not None:
            serializer = UsuarioListaSerializer(paginated_usuarios, many=True)
            # Obtener información de paginación
            total = paginator.page.paginator.count
            pagina_actual = paginator.page.number
            total_paginas = paginator.page.paginator.num_pages
            
            return Response({
                'success': True,
                'data': {
                    'usuarios': serializer.data,
                    'total': total,
                    'pagina': pagina_actual,
                    'total_paginas': total_paginas
                },
                'message': 'Usuarios obtenidos exitosamente'
            })
        
        # Sin paginación si no se puede paginar
        serializer = UsuarioListaSerializer(queryset, many=True)
        return Response({
            'success': True,
            'data': {
                'usuarios': serializer.data,
                'total': len(serializer.data),
                'pagina': 1,
                'total_paginas': 1
            },
            'message': 'Usuarios obtenidos exitosamente'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al obtener usuarios: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def detalle_usuario(request, usuario_id):
    """
    Obtener detalles de un usuario específico
    """
    try:
        usuario = get_object_or_404(
            Usuario,
            id=usuario_id,
            empresa=request.user.empresa
        )
        
        # No permitir ver detalles de SUPERADMIN (guard para rol=None)
        if getattr(usuario.rol, 'codigo', None) == 'SUPERADMIN':
            return Response({
                'success': False,
                'message': 'No autorizado para ver este usuario'
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = UsuarioDetalleSerializer(usuario)
        
        return Response({
            'success': True,
            'data': serializer.data,
            'message': 'Usuario obtenido exitosamente'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al obtener usuario: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def reenviar_notificacion(request):
    """
    Reenviar notificación de bienvenida a usuario
    """
    try:
        # context={'request': request} es CRÍTICO: el serializer usa el request
        # para filtrar por empresa y evitar IDOR entre tenants.
        serializer = ReenviarNotificacionSerializer(
            data=request.data,
            context={'request': request},
        )

        if not serializer.is_valid():
            return Response({
                'success': False,
                'errors': serializer.errors,
                'message': 'Datos de entrada inválidos'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        usuario_id = serializer.validated_data['usuario_id']
        usuario = get_object_or_404(
            Usuario,
            id=usuario_id,
            empresa=request.user.empresa,
            is_first_login=True
        )
        
        # No permitir renvío a SUPERADMIN (guard para rol=None)
        if getattr(usuario.rol, 'codigo', None) == 'SUPERADMIN':
            return Response({
                'success': False,
                'message': 'No autorizado para esta acción'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Usar servicio para reenviar notificación (pasar usuario_id, no el objeto usuario)
        service = GestionUsuarioService()
        resultado = service.reenviar_notificacion(usuario_id, request.user)
        
        if not resultado['success']:
            return Response({
                'success': False,
                'message': resultado.get('message', 'Error al reenviar notificación')
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'success': True,
            'message': f'Notificación reenviada exitosamente a {usuario.get_full_name()}'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al reenviar notificación: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def cambiar_estado_usuario(request, usuario_id):
    """
    Cambiar estado activo/inactivo de un usuario
    """
    try:
        usuario = get_object_or_404(
            Usuario,
            id=usuario_id,
            empresa=request.user.empresa
        )
        
        # No permitir modificar SUPERADMIN (guard para rol=None)
        if getattr(usuario.rol, 'codigo', None) == 'SUPERADMIN':
            return Response({
                'success': False,
                'message': 'No autorizado para modificar este usuario'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # No permitir desactivarse a sí mismo
        if usuario.id == request.user.id:
            return Response({
                'success': False,
                'message': 'No puedes desactivar tu propia cuenta'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Cambiar estado
        usuario.is_active = not usuario.is_active
        usuario.save(update_fields=['is_active', 'updated_at'])
        
        estado_texto = 'activado' if usuario.is_active else 'desactivado'
        
        return Response({
            'success': True,
            'data': {
                'id': usuario.id,
                'is_active': usuario.is_active
            },
            'message': f'Usuario {usuario.get_full_name()} {estado_texto} exitosamente'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al cambiar estado del usuario: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def activar_cuenta_usuario(request):
    """
    Activar cuenta de usuario con contraseña temporal
    """
    try:
        serializer = UsuarioActivacionSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response({
                'success': False,
                'errors': serializer.errors,
                'message': 'Datos de entrada inválidos'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        usuario = serializer.validated_data['usuario']
        password_temporal = serializer.validated_data['password_temporal']
        nueva_password = serializer.validated_data['nueva_password']
        
        # Verificar contraseña temporal
        if not usuario.check_password(password_temporal):
            return Response({
                'success': False,
                'message': 'Contraseña temporal incorrecta'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verificar que no haya expirado
        if usuario.notification_expiry and usuario.notification_expiry < timezone.now():
            return Response({
                'success': False,
                'message': 'El enlace de activación ha expirado. Contacta al administrador para obtener uno nuevo.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Activar cuenta
        usuario.set_password(nueva_password)
        usuario.is_first_login = False
        usuario.last_password_change = timezone.now()
        usuario.notification_expiry = None
        usuario.save(update_fields=[
            'password', 
            'is_first_login', 
            'last_password_change', 
            'notification_expiry',
            'updated_at'
        ])
        
        return Response({
            'success': True,
            'message': 'Cuenta activada exitosamente. Ya puedes iniciar sesión con tu nueva contraseña.'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al activar cuenta: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, IsAdminOrSuperAdmin])
def obtener_permisos_usuario(request, usuario_id):
    """
    Obtener permisos asignados a un usuario
    """
    try:
        usuario = get_object_or_404(
            Usuario,
            id=usuario_id,
            empresa=request.user.empresa
        )
        
        # No permitir ver permisos de SUPERADMIN (guard para rol=None)
        if getattr(usuario.rol, 'codigo', None) == 'SUPERADMIN':
            return Response({
                'success': False,
                'message': 'No autorizado para ver permisos de este usuario'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Obtener permisos agrupados por módulo
        permisos_por_modulo = usuario.obtener_permisos_por_modulo()
        
        return Response({
            'success': True,
            'data': {
                'usuario_id': usuario.id,
                'email': usuario.email,
                'nombre_completo': usuario.get_full_name(),
                'es_admin_empresa': usuario.es_admin_empresa,
                'permisos': permisos_por_modulo
            },
            'message': 'Permisos obtenidos exitosamente'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al obtener permisos: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def asignar_permisos_usuario(request, usuario_id):
    """
    Asignar permisos a un usuario
    Body: { "permisos": ["vigencias.ver_todas", "presupuesto.ver", ...] }
    """
    try:
        
        usuario = get_object_or_404(
            Usuario,
            id=usuario_id,
            empresa=request.user.empresa
        )
        
        # No permitir asignar permisos a SUPERADMIN o ADMIN_GENERAL
        if usuario.rol.codigo in ['SUPERADMIN', 'ADMIN_GENERAL']:
            return Response({
                'success': False,
                'message': 'No se pueden asignar permisos a SuperAdmin o Admin General (tienen todos los permisos)'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validar datos de entrada
        codigos_permisos = request.data.get('permisos', [])
        if not isinstance(codigos_permisos, list):
            return Response({
                'success': False,
                'message': 'El campo "permisos" debe ser una lista de códigos de permisos'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Obtener permisos del sistema
        from apps.autenticacion.models.autenticacion.permiso import Permiso
        permisos = Permiso.objects.filter(codigo__in=codigos_permisos)
        
        if len(permisos) != len(codigos_permisos):
            codigos_encontrados = set(p.codigo for p in permisos)
            codigos_invalidos = set(codigos_permisos) - codigos_encontrados
            return Response({
                'success': False,
                'message': f'Permisos inválidos: {", ".join(codigos_invalidos)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Asignar permisos (reemplaza los existentes)
        usuario.permisos.set(permisos)
        
        # Obtener permisos actualizados
        permisos_por_modulo = usuario.obtener_permisos_por_modulo()
        
        return Response({
            'success': True,
            'data': {
                'usuario_id': usuario.id,
                'permisos_asignados': len(permisos),
                'permisos': permisos_por_modulo
            },
            'message': f'Permisos asignados exitosamente a {usuario.get_full_name()}'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al asignar permisos: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['DELETE'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def remover_permisos_usuario(request, usuario_id):
    """
    Remover permisos específicos de un usuario
    Body: { "permisos": ["vigencias.ver_todas", "presupuesto.ver", ...] }
    Si no se envían permisos, se remueven TODOS
    """
    try:
        usuario = get_object_or_404(
            Usuario,
            id=usuario_id,
            empresa=request.user.empresa
        )
        
        # No permitir remover permisos de SUPERADMIN o ADMIN_GENERAL (guard para rol=None)
        if getattr(usuario.rol, 'codigo', None) in ['SUPERADMIN', 'ADMIN_GENERAL']:
            return Response({
                'success': False,
                'message': 'No se pueden remover permisos de SuperAdmin o Admin General'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Si se especifican permisos, remover solo esos
        codigos_permisos = request.data.get('permisos', [])
        
        if codigos_permisos:
            from apps.autenticacion.models.autenticacion.permiso import Permiso
            permisos_a_remover = Permiso.objects.filter(codigo__in=codigos_permisos)
            usuario.permisos.remove(*permisos_a_remover)
            mensaje = f'{len(permisos_a_remover)} permisos removidos'
        else:
            # Remover todos los permisos
            usuario.permisos.clear()
            mensaje = 'Todos los permisos removidos'
        
        # Obtener permisos actualizados
        permisos_por_modulo = usuario.obtener_permisos_por_modulo()
        
        return Response({
            'success': True,
            'data': {
                'usuario_id': usuario.id,
                'permisos': permisos_por_modulo
            },
            'message': f'{mensaje} de {usuario.get_full_name()}'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al remover permisos: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def listar_todos_permisos(request):
    """
    Listar todos los permisos disponibles agrupados por módulo
    """
    try:
        from apps.autenticacion.models.autenticacion.permiso import Permiso
        
        # Obtener todos los permisos
        permisos = Permiso.objects.all().order_by('modulo', 'nombre')
        
        # Agrupar por módulo
        permisos_por_modulo = {}
        for permiso in permisos:
            if permiso.modulo not in permisos_por_modulo:
                permisos_por_modulo[permiso.modulo] = []
            
            permisos_por_modulo[permiso.modulo].append({
                'codigo': permiso.codigo,
                'nombre': permiso.nombre,
                'descripcion': permiso.descripcion
            })
        
        return Response({
            'success': True,
            'data': permisos_por_modulo,
            'message': f'{len(permisos)} permisos disponibles'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al listar permisos: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def editar_usuario(request, usuario_id):
    """
    Editar información de un usuario
    """
    try:
        usuario = get_object_or_404(
            Usuario,
            id=usuario_id,
            empresa=request.user.empresa
        )
        
        # No permitir modificar SUPERADMIN (guard para rol=None)
        if getattr(usuario.rol, 'codigo', None) == 'SUPERADMIN':
            return Response({
                'success': False,
                'message': 'No autorizado para modificar este usuario'
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = UsuarioEdicionSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response({
                'success': False,
                'errors': serializer.errors,
                'message': 'Datos de entrada inválidos'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Actualizar campos si fueron enviados
        campos_actualizados = []
        
        if 'first_name' in serializer.validated_data:
            usuario.first_name = serializer.validated_data['first_name']
            campos_actualizados.append('first_name')
        
        if 'last_name' in serializer.validated_data:
            usuario.last_name = serializer.validated_data['last_name']
            campos_actualizados.append('last_name')
        
        if 'telefono' in serializer.validated_data:
            usuario.telefono = serializer.validated_data['telefono']
            campos_actualizados.append('telefono')
        
        if 'rol' in serializer.validated_data:
            rol = Rol.objects.get(id=serializer.validated_data['rol'])
            # SEGURIDAD: El Admin General solo puede asignar roles operativos (nivel >= 3)
            # No puede elevar un usuario a ADMIN_GENERAL ni SUPERADMIN
            if rol.nivel_jerarquico < 3:
                return Response({
                    'success': False,
                    'message': 'No puedes asignar roles de nivel superior. Solo puedes asignar roles operativos de usuario.'
                }, status=status.HTTP_403_FORBIDDEN)
            usuario.rol = rol
            campos_actualizados.append('rol')
        
        if campos_actualizados:
            campos_actualizados.append('updated_at')
            usuario.save(update_fields=campos_actualizados)
        
        # Serializar respuesta
        response_serializer = UsuarioDetalleSerializer(usuario)
        
        return Response({
            'success': True,
            'data': response_serializer.data,
            'message': f'Usuario {usuario.get_full_name()} actualizado exitosamente'
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al editar usuario: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@permission_classes([permissions.IsAuthenticated, IsAdminGeneral])
def cambiar_email_usuario(request, usuario_id):
    """
    Cambiar el email de un usuario
    """
    try:
        usuario = get_object_or_404(
            Usuario,
            id=usuario_id,
            empresa=request.user.empresa
        )
        
        # No permitir modificar SUPERADMIN (guard para rol=None)
        if getattr(usuario.rol, 'codigo', None) == 'SUPERADMIN':
            return Response({
                'success': False,
                'message': 'No autorizado para modificar este usuario'
            }, status=status.HTTP_403_FORBIDDEN)
        
        serializer = CambiarEmailSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response({
                'success': False,
                'errors': serializer.errors,
                'message': 'Datos de entrada inválidos'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        email_anterior = usuario.email
        nuevo_email = serializer.validated_data['nuevo_email']
        
        # Actualizar email
        usuario.email = nuevo_email
        usuario.save(update_fields=['email', 'updated_at'])
        
        # Si el usuario aún no ha activado su cuenta, reenviar notificación al nuevo email
        if usuario.is_first_login:
            # Generar nueva contraseña temporal
            password_temporal = GestionUsuarioService.generar_password_temporal()
            usuario.set_password(password_temporal)
            usuario.save(update_fields=['password', 'updated_at'])
            
            # Enviar notificación al nuevo email
            GestionUsuarioService.enviar_notificacion_bienvenida(
                usuario=usuario,
                password_temporal=password_temporal,
                admin_creador=request.user
            )
            
            mensaje = f'Email cambiado de {email_anterior} a {nuevo_email}. Se ha enviado una nueva contraseña temporal al nuevo email.'
        else:
            mensaje = f'Email cambiado de {email_anterior} a {nuevo_email} exitosamente.'
        
        # Serializar respuesta
        response_serializer = UsuarioDetalleSerializer(usuario)
        
        return Response({
            'success': True,
            'data': response_serializer.data,
            'message': mensaje
        })
        
    except Exception as e:
        return Response({
            'success': False,
            'message': f'Error al cambiar email: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)