import logging
import os
import secrets
import string
import threading
from typing import Dict, Any, Optional
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from django.urls import reverse

from apps.autenticacion.models.autenticacion.usuario import Usuario

logger = logging.getLogger('apps.autenticacion')


def _enviar_email_async(subject: str, message: str, from_email: str,
                        recipient_list: list, html_message: str = None,
                        log_tag: str = '') -> None:
    """
    Enviar email en un hilo de fondo para no bloquear el request HTTP.
    Gmail SMTP puede tardar 2–10 segundos; esto lo hace transparente al usuario.
    """
    def _send():
        try:
            sent = send_mail(
                subject=subject,
                message=message,
                from_email=from_email,
                recipient_list=recipient_list,
                html_message=html_message,
                fail_silently=False,
            )
            if sent > 0:
                logger.info(f"[EMAIL ASYNC] Enviado correctamente {log_tag}")
            else:
                logger.error(f"[EMAIL ASYNC] send_mail retornó 0 {log_tag}")
        except Exception as exc:
            logger.error(f"[EMAIL ASYNC] Error enviando email {log_tag}: {exc}")

    thread = threading.Thread(target=_send, daemon=True)
    thread.start()

class NotificacionService:
    """
    Servicio para el envío de notificaciones por email a usuarios
    """
    
    # URL base del frontend - configurable vía variable de entorno
    # Por defecto usa localhost:5173 (Vite dev server)
    FRONTEND_BASE_URL = os.environ.get('FRONTEND_URL', 'http://localhost:5173')
    
    @staticmethod
    def generar_password_temporal() -> str:
        """
        Generar contraseña temporal segura
        
        Returns:
            str: Contraseña temporal de 12 caracteres
        """
        # Caracteres permitidos para password temporal
        caracteres = string.ascii_letters + string.digits + "!@#$%*"
        # Asegurar que tenga al menos una mayúscula, minúscula, número y símbolo
        password = (
            secrets.choice(string.ascii_uppercase) +
            secrets.choice(string.ascii_lowercase) + 
            secrets.choice(string.digits) +
            secrets.choice("!@#$%*") +
            ''.join(secrets.choice(caracteres) for _ in range(8))
        )
        
        # Mezclar caracteres
        password_list = list(password)
        secrets.SystemRandom().shuffle(password_list)
        return ''.join(password_list)
    
    @staticmethod
    def enviar_notificacion_usuario_creado(
        usuario: Usuario, 
        password_temporal: str,
        admin_creador: Usuario = None
    ) -> Dict[str, Any]:
        """
        Enviar notificación de bienvenida a usuario recién creado
        
        Args:
            usuario: Usuario recién creado
            password_temporal: Contraseña temporal generada
            admin_creador: Usuario administrador que creó la cuenta
            
        Returns:
            Dict con resultado del envío
        """
        try:
            # URL directa al login del frontend
            login_url = f"{NotificacionService.FRONTEND_BASE_URL}/auth/login"
            
            # Contexto para el template
            # La contraseña temporal expira en 72 horas
            expiracion = timezone.now() + timezone.timedelta(hours=72)
            
            context = {
                'usuario': usuario,
                'password_temporal': password_temporal,
                'login_url': login_url,
                'nombre_completo': usuario.get_full_name(),
                'empresa': usuario.empresa.nombre if usuario.empresa else 'Sistema GESPRECON',
                'admin_creador': admin_creador.get_full_name() if admin_creador else 'Administrador del Sistema',
                'fecha_creacion': timezone.now(),
                'expiracion': expiracion,
                'sistema_nombre': 'GESPRECON',
                'soporte_email': settings.DEFAULT_FROM_EMAIL
            }
            
            # Renderizar templates
            html_message = render_to_string(
                'email/usuario_creado.html',
                context
            )
            
            text_message = render_to_string(
                'email/usuario_creado.txt', 
                context
            )
            
            # Enviar email en segundo plano (no bloquea el request)
            _enviar_email_async(
                subject=f'Bienvenido a GESPRECON - Credenciales de acceso',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[usuario.email],
                html_message=html_message,
                log_tag=f'bienvenida → {usuario.email}',
            )

            logger.info(f"Notificación de bienvenida encolada para: {usuario.email}")
            return {
                'success': True,
                'message': 'Notificación enviada exitosamente',
                'email_sent_to': usuario.email
            }
                
        except Exception as e:
            logger.error(f"Error enviando notificación de usuario creado para {usuario.email}: {str(e)}")
            return {
                'success': False,
                'message': f'Error interno: {str(e)}'
            }
    
    @staticmethod
    def enviar_password_temporal(
        usuario: Usuario, 
        password_temporal: str,
        motivo: str = "restablecimiento"
    ) -> Dict[str, Any]:
        """
        Enviar contraseña temporal por motivos de restablecimiento
        
        Args:
            usuario: Usuario destinatario
            password_temporal: Nueva contraseña temporal
            motivo: Motivo del restablecimiento
            
        Returns:
            Dict con resultado del envío
        """
        try:
            login_url = f"{NotificacionService.FRONTEND_BASE_URL}/auth/login"
            
            # Descripción legible del motivo para mostrar en el email
            MOTIVOS_LEGIBLES = {
                'restablecimiento_por_admin': 'restablecimiento de contraseña por el administrador',
                'primer_acceso': 'creación de cuenta en el sistema',
                'restablecimiento': 'restablecimiento de contraseña',
                'olvido_contrasena': 'recuperación por contraseña olvidada',
            }
            motivo_legible = MOTIVOS_LEGIBLES.get(motivo, motivo.replace('_', ' '))

            context = {
                'usuario': usuario,
                'password_temporal': password_temporal,
                'login_url': login_url,
                'nombre_completo': usuario.get_full_name(),
                'empresa': usuario.empresa.nombre if usuario.empresa else 'Sistema GESPRECON',
                'motivo': motivo_legible,
                'fecha_cambio': timezone.now(),
                'sistema_nombre': 'GESPRECON',
                'soporte_email': settings.DEFAULT_FROM_EMAIL
            }
            
            html_message = render_to_string(
                'email/password_temporal.html',
                context
            )
            
            text_message = render_to_string(
                'email/password_temporal.txt',
                context
            )
            
            # Enviar email en segundo plano
            _enviar_email_async(
                subject=f'Nueva contraseña temporal - GESPRECON',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[usuario.email],
                html_message=html_message,
                log_tag=f'password_temporal → {usuario.email}',
            )

            logger.info(f"Contraseña temporal encolada para: {usuario.email}")
            return {
                'success': True,
                'message': 'Contraseña temporal enviada exitosamente'
            }
                
        except Exception as e:
            logger.error(f"Error enviando contraseña temporal para {usuario.email}: {str(e)}")
            return {
                'success': False,
                'message': f'Error interno: {str(e)}'
            }
    
    @staticmethod
    def enviar_notificacion_cambio_email(
        usuario: Usuario,
        email_anterior: str,
        email_nuevo: str,
        motivo: str,
        modificado_por: Usuario
    ) -> Dict[str, Any]:
        """
        Notificar al usuario sobre cambio de email de acceso
        
        Args:
            usuario: Usuario afectado
            email_anterior: Email anterior
            email_nuevo: Nuevo email
            motivo: Motivo del cambio
            modificado_por: Usuario que realizó el cambio
            
        Returns:
            Dict con resultado del envío
        """
        try:
            login_url = f"{NotificacionService.FRONTEND_BASE_URL}/auth/login"
            
            context = {
                'usuario': usuario,
                'email_anterior': email_anterior,
                'email_nuevo': email_nuevo,
                'motivo': motivo,
                'modificado_por': modificado_por.get_full_name(),
                'login_url': login_url,
                'nombre_completo': usuario.get_full_name(),
                'empresa': usuario.empresa.nombre if usuario.empresa else 'Sistema GESPRECON',
                'fecha_cambio': timezone.now(),
                'sistema_nombre': 'GESPRECON',
                'soporte_email': settings.DEFAULT_FROM_EMAIL
            }
            
            html_message = render_to_string(
                'email/cambio_email.html',
                context
            )
            
            text_message = render_to_string(
                'email/cambio_email.txt',
                context
            )
            
            # Enviar al NUEVO email (ya está actualizado en el usuario)
            sent = send_mail(
                subject='Cambio de Email de Acceso - GESPRECON',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email_nuevo],  # Enviar al nuevo email
                html_message=html_message,
                fail_silently=False
            )
            
            if sent > 0:
                logger.info(f"Notificación de cambio de email enviada: {email_anterior} -> {email_nuevo}")
                return {
                    'success': True,
                    'message': 'Notificación enviada exitosamente',
                    'email_sent_to': email_nuevo
                }
            else:
                logger.error(f"Error enviando notificación de cambio de email a: {email_nuevo}")
                return {
                    'success': False,
                    'message': 'Error enviando la notificación de cambio de email'
                }
                
        except Exception as e:
            logger.error(f"Error enviando notificación de cambio de email para {email_nuevo}: {str(e)}")
            return {
                'success': False,
                'message': f'Error interno: {str(e)}'
            }
    
    @staticmethod
    def enviar_notificacion_cambio_rol(
        usuario: Usuario, 
        rol_anterior: str, 
        rol_nuevo: str,
        admin_modificador: Usuario
    ) -> Dict[str, Any]:
        """
        Notificar al usuario sobre cambio de rol
        
        Args:
            usuario: Usuario afectado
            rol_anterior: Nombre del rol anterior
            rol_nuevo: Nombre del nuevo rol
            admin_modificador: Administrador que hizo el cambio
            
        Returns:
            Dict con resultado del envío
        """
        try:
            dashboard_url = f"{NotificacionService.FRONTEND_BASE_URL}/dashboard"
            
            context = {
                'usuario': usuario,
                'rol_anterior': rol_anterior,
                'rol_nuevo': rol_nuevo,
                'admin_modificador': admin_modificador.get_full_name(),
                'dashboard_url': dashboard_url,
                'nombre_completo': usuario.get_full_name(),
                'empresa': usuario.empresa.nombre if usuario.empresa else 'Sistema GESPRECON',
                'fecha_cambio': timezone.now()
            }
            
            html_message = render_to_string(
                'email/cambio_rol.html',
                context
            )
            
            text_message = render_to_string(
                'email/cambio_rol.txt',
                context
            )
            
            sent = send_mail(
                subject=f'Cambio de rol en GESPRECON',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[usuario.email],
                html_message=html_message,
                fail_silently=False
            )
            
            if sent > 0:
                logger.info(f"Notificación de cambio de rol enviada a: {usuario.email}")
                return {'success': True, 'message': 'Notificación enviada'}
            else:
                return {'success': False, 'message': 'Error enviando notificación'}
                
        except Exception as e:
            logger.error(f"Error enviando notificación de cambio de rol: {str(e)}")
            return {'success': False, 'message': 'Error interno'}
    
    @staticmethod
    def enviar_notificacion_cuenta_desactivada(
        usuario: Usuario,
        motivo: str,
        admin_desactivador: Usuario
    ) -> Dict[str, Any]:
        """
        Notificar al usuario sobre desactivación de cuenta
        
        Args:
            usuario: Usuario desactivado
            motivo: Motivo de la desactivación
            admin_desactivador: Administrador que desactivó
            
        Returns:
            Dict con resultado del envío
        """
        try:
            context = {
                'usuario': usuario,
                'motivo': motivo,
                'admin_desactivador': admin_desactivador.get_full_name(),
                'nombre_completo': usuario.get_full_name(),
                'empresa': usuario.empresa.nombre if usuario.empresa else 'Sistema GESPRECON',
                'fecha_desactivacion': timezone.now(),
                'soporte_email': settings.DEFAULT_FROM_EMAIL
            }
            
            html_message = render_to_string(
                'email/cuenta_desactivada.html',
                context
            )
            
            text_message = render_to_string(
                'email/cuenta_desactivada.txt',
                context
            )
            
            sent = send_mail(
                subject=f'Cuenta desactivada - GESPRECON',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[usuario.email],
                html_message=html_message,
                fail_silently=False
            )
            
            if sent > 0:
                logger.info(f"Notificación de cuenta desactivada enviada a: {usuario.email}")
                return {'success': True, 'message': 'Notificación enviada'}
            else:
                return {'success': False, 'message': 'Error enviando notificación'}
                
        except Exception as e:
            logger.error(f"Error enviando notificación de desactivación: {str(e)}")
            return {'success': False, 'message': 'Error interno'}
    
    @staticmethod
    def enviar_email_prueba(
        email_destino: str,
        tipo_prueba: str = "bienvenida"
    ) -> Dict[str, Any]:
        """
        Enviar email de prueba sin crear usuarios reales
        
        Args:
            email_destino: Email de destino para la prueba
            tipo_prueba: Tipo de email (bienvenida, password_temporal)
            
        Returns:
            Dict con resultado del envío
        """
        try:
            login_url = f"{NotificacionService.FRONTEND_BASE_URL}/auth/login"
            password_temporal = NotificacionService.generar_password_temporal()
            
            # Datos ficticios para la prueba
            usuario_prueba = type('UsuarioPrueba', (), {
                'email': email_destino,
                'first_name': 'Usuario',
                'last_name': 'Prueba',
                'get_full_name': lambda: 'Usuario Prueba'
            })()
            
            admin_prueba = type('AdminPrueba', (), {
                'get_full_name': lambda: 'Administrador Test'
            })()
            
            if tipo_prueba == "bienvenida":
                # Contexto para email de bienvenida
                context = {
                    'usuario': usuario_prueba,
                    'password_temporal': password_temporal,
                    'login_url': login_url,
                    'nombre_completo': 'Usuario Prueba',
                    'empresa': 'Empresa de Prueba S.A.S. ESP',
                    'admin_creador': 'Administrador Test',
                    'fecha_creacion': timezone.now(),
                    'sistema_nombre': 'GESPRECON',
                    'soporte_email': settings.DEFAULT_FROM_EMAIL
                }
                
                html_message = render_to_string('email/usuario_creado.html', context)
                text_message = render_to_string('email/usuario_creado.txt', context)
                subject = f'[PRUEBA] Bienvenido a GESPRECON - Credenciales de acceso'
                
            elif tipo_prueba == "password_temporal":
                # Contexto para contraseña temporal
                context = {
                    'usuario': usuario_prueba,
                    'password_temporal': password_temporal,
                    'login_url': login_url,
                    'nombre_completo': 'Usuario Prueba',
                    'empresa': 'Empresa de Prueba S.A.S. ESP',
                    'motivo': 'prueba del sistema',
                    'fecha_cambio': timezone.now(),
                    'sistema_nombre': 'GESPRECON',
                    'soporte_email': settings.DEFAULT_FROM_EMAIL
                }
                
                html_message = render_to_string('email/password_temporal.html', context)
                text_message = render_to_string('email/password_temporal.txt', context)
                subject = f'[PRUEBA] Nueva contraseña temporal - GESPRECON'
                
            else:
                return {
                    'success': False,
                    'message': f'Tipo de prueba no válido: {tipo_prueba}'
                }
            
            # Enviar email
            sent = send_mail(
                subject=subject,
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email_destino],
                html_message=html_message,
                fail_silently=False
            )
            
            if sent > 0:
                logger.info(f"Email de prueba '{tipo_prueba}' enviado a: {email_destino}")
                return {
                    'success': True,
                    'message': f'Email de prueba enviado exitosamente',
                    'tipo': tipo_prueba,
                    'email_destino': email_destino,
                    'password_temporal': password_temporal,
                    'login_url': login_url
                }
            else:
                logger.error(f"Error enviando email de prueba a: {email_destino}")
                return {
                    'success': False,
                    'message': 'Error enviando el email de prueba'
                }
                
        except Exception as e:
            logger.error(f"Error enviando email de prueba para {email_destino}: {str(e)}")
            return {
                'success': False,
                'message': f'Error interno: {str(e)}'
            }