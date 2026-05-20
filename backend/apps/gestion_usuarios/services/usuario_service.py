"""
Servicio para gestión de usuarios por parte del Administrador General
"""
import logging
import secrets
import string
import threading
from typing import Dict, Any, Optional
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.rol import Rol
from apps.comun.models.empresa import Empresa

logger = logging.getLogger('apps.gestion_usuarios')


def _enviar_email_async(subject, message, from_email, recipient_list, html_message=None, log_tag=''):
    """Envía email en hilo daemon para no bloquear el request HTTP."""
    def _send():
        try:
            send_mail(subject=subject, message=message, from_email=from_email,
                      recipient_list=recipient_list, html_message=html_message,
                      fail_silently=False)
            logger.info(f"[EMAIL ASYNC] Enviado {log_tag}")
        except Exception as exc:
            logger.error(f"[EMAIL ASYNC] Error {log_tag}: {exc}")
    threading.Thread(target=_send, daemon=True).start()


class GestionUsuarioService:
    """
    Servicio para gestión de usuarios del Administrador General
    """
    
    @staticmethod
    def generar_password_temporal() -> str:
        """Generar contraseña temporal segura"""
        caracteres = string.ascii_letters + string.digits + "!@#$%"
        return ''.join(secrets.choice(caracteres) for _ in range(12))
    
    @staticmethod
    def crear_usuario_empresa(
        email: str,
        first_name: str,
        last_name: str,
        telefono: str,
        rol_id: int,
        empresa: Empresa,
        admin_creador: Usuario,
        password_manual: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Crear usuario para la empresa del administrador.

        Args:
            password_manual: Si se proporciona se usa como contraseña inicial;
                             si es None se genera una aleatoria segura.
        """
        try:
            with transaction.atomic():
                # Validaciones iniciales
                if Usuario.objects.filter(email=email).exists():
                    raise ValidationError(f'El email {email} ya está registrado.')
                
                # Obtener rol
                try:
                    rol = Rol.objects.get(id=rol_id, activo=True)
                except Rol.DoesNotExist:
                    raise ValidationError('Rol especificado no existe o no está activo.')
                
                # Validar que no sea un rol de sistema reservado
                if rol.codigo in ['SUPERADMIN']:
                    raise ValidationError('No se pueden crear usuarios con roles de sistema.')
                
                # Generar o usar contraseña
                if password_manual:
                    password_temporal = password_manual
                    logger.info(f'Usando contraseña manual para nuevo usuario {email}')
                else:
                    password_temporal = GestionUsuarioService.generar_password_temporal()
                    logger.info(f'Generando contraseña automática para {email}')
                
                # Crear usuario
                usuario = Usuario.objects.create_user(
                    email=email,
                    password=password_temporal,
                    first_name=first_name,
                    last_name=last_name,
                    telefono=telefono,
                    empresa=empresa,
                    rol=rol,
                    is_staff=False,
                    is_active=True,
                    is_first_login=True,
                    created_by=admin_creador
                )
                
                # NO guardar en password_temp - Django ya maneja el password correctamente
                # El campo password ya contiene el hash gracias a create_user()
                
                logger.info(f'Usuario creado: {email} por {admin_creador.email}')
                
                return {
                    'success': True,
                    'usuario': usuario,
                    'password_temporal': password_temporal,
                    'message': f'Usuario {email} creado exitosamente'
                }
                
        except ValidationError as e:
            logger.error(f'Error de validación al crear usuario {email}: {str(e)}')
            return {
                'success': False,
                'error': str(e),
                'message': 'Error de validación en los datos'
            }
        except Exception as e:
            logger.error(f'Error inesperado al crear usuario {email}: {str(e)}')
            return {
                'success': False,
                'error': str(e),
                'message': 'Error interno del sistema'
            }
    
    @staticmethod
    def enviar_notificacion_bienvenida(
        usuario: Usuario,
        password_temporal: str,
        admin_creador: Usuario
    ) -> Dict[str, Any]:
        """
        Enviar notificación de bienvenida con contraseña temporal
        """
        try:
            # URL de activación (72 horas)
            expiracion = timezone.now() + timedelta(hours=72)
            
            # Contexto para el email
            contexto = {
                'usuario': usuario,
                'password_temporal': password_temporal,
                'admin_creador': admin_creador,
                'empresa': usuario.empresa,
                'login_url': f"{settings.FRONTEND_URL}/auth/login",
                'expiracion': expiracion,
                'horas_expiracion': 72
            }
            
            # Renderizar templates
            asunto = f'Bienvenido a GESPRECON - {usuario.empresa.nombre}'
            mensaje_html = render_to_string('gestion_usuarios/emails/bienvenida.html', contexto)
            mensaje_texto = render_to_string('gestion_usuarios/emails/bienvenida.txt', contexto)
            
            # Enviar email en hilo de fondo — no bloquea el request HTTP
            _enviar_email_async(
                subject=asunto,
                message=mensaje_texto,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[usuario.email],
                html_message=mensaje_html,
                log_tag=f'bienvenida_gestion → {usuario.email}',
            )

            logger.info(f'Notificación encolada para {usuario.email}')

            return {
                'success': True,
                'message': f'Notificación enviada a {usuario.email}'
            }
            
        except Exception as e:
            logger.error(f'Error enviando notificación a {usuario.email}: {str(e)}')
            return {
                'success': False,
                'error': str(e),
                'message': 'Error enviando notificación'
            }
    
    @staticmethod
    def reenviar_notificacion(
        usuario_id: int,
        admin_solicitante: Usuario
    ) -> Dict[str, Any]:
        """
        Reenviar notificación si el usuario no activó su cuenta
        """
        try:
            # Obtener usuario
            usuario = Usuario.objects.get(
                id=usuario_id,
                empresa=admin_solicitante.empresa,
                is_first_login=True
            )
            
            # Generar nueva contraseña temporal
            nueva_password = GestionUsuarioService.generar_password_temporal()
            usuario.set_password(nueva_password)
            
            # Actualizar fecha de última notificación y expiración (3 días)
            usuario.last_notification_sent = timezone.now()
            usuario.notification_expiry = timezone.now() + timezone.timedelta(days=3)
            usuario.save()
            
            # Enviar nueva notificación
            resultado = GestionUsuarioService.enviar_notificacion_bienvenida(
                usuario=usuario,
                password_temporal=nueva_password,
                admin_creador=admin_solicitante
            )
            
            if resultado['success']:
                logger.info(f'Notificación reenviada a {usuario.email} por {admin_solicitante.email}')
            
            return resultado
            
        except Usuario.DoesNotExist:
            return {
                'success': False,
                'error': 'Usuario no encontrado o ya activado',
                'message': 'No se puede reenviar la notificación'
            }
        except Exception as e:
            logger.error(f'Error reenviando notificación: {str(e)}')
            return {
                'success': False,
                'error': str(e),
                'message': 'Error interno del sistema'
            }
    
    @staticmethod
    def listar_usuarios_empresa(empresa: Empresa) -> Dict[str, Any]:
        """
        Listar usuarios de la empresa
        """
        try:
            usuarios = Usuario.objects.filter(
                empresa=empresa
            ).select_related('rol', 'empresa', 'created_by').order_by('-created_at')
            
            return {
                'success': True,
                'usuarios': usuarios,
                'total': usuarios.count()
            }
            
        except Exception as e:
            logger.error(f'Error listando usuarios de empresa {empresa.id}: {str(e)}')
            return {
                'success': False,
                'error': str(e),
                'message': 'Error obteniendo lista de usuarios'
            }
    
    @staticmethod
    def obtener_roles_disponibles() -> Dict[str, Any]:
        """
        Obtener roles disponibles para asignación (excluyendo SUPERADMIN)
        """
        try:
            roles = Rol.objects.filter(
                activo=True
            ).exclude(codigo='SUPERADMIN').order_by('nivel_jerarquico', 'nombre')
            
            return {
                'success': True,
                'roles': roles
            }
            
        except Exception as e:
            logger.error(f'Error obteniendo roles disponibles: {str(e)}')
            return {
                'success': False,
                'error': str(e),
                'message': 'Error obteniendo roles'
            }