import logging
import os
import secrets
import string
from typing import Dict, Any, Optional
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.token_recuperacion import TokenRecuperacion

logger = logging.getLogger('apps.autenticacion')

class RecuperacionService:
    """
    Servicio para recuperación de contraseñas
    """
    
    @staticmethod
    def generar_token_recuperacion(email: str, ip_address: str = None) -> Dict[str, Any]:
        """
        Generar token de recuperación para un usuario
        
        Args:
            email: Email del usuario
            ip_address: IP de la solicitud
            
        Returns:
            Dict con información del token generado
            
        Raises:
            ValidationError: Si el usuario no existe o está inactivo
        """
        try:
            # Verificar que el usuario existe y está activo
            try:
                usuario = Usuario.objects.get(email=email, is_active=True)
            except Usuario.DoesNotExist:
                # Por seguridad, no revelamos si el email existe
                logger.warning(f"Intento de recuperación para email inexistente: {email}")
                return {
                    'success': True,
                    'message': 'Si el email existe, se enviará un código de recuperación.'
                }
            
            # Invalidar tokens anteriores del usuario
            TokenRecuperacion.objects.filter(
                usuario=usuario,
                usado=False
            ).update(usado=True)

            # Generar nuevo token y código
            token = RecuperacionService._generar_token_unico()
            codigo = RecuperacionService._generar_codigo_verificacion()

            # CRÍTICO: Crear hash del token para almacenamiento seguro
            token_hash = TokenRecuperacion.crear_hash_token(token)

            # Crear registro del token con hash en lugar del token plano
            token_recuperacion = TokenRecuperacion.objects.create(
                usuario=usuario,
                token_hash=token_hash,
                codigo_verificacion=codigo,
                ip_solicitud=ip_address or '127.0.0.1',
                fecha_expiracion=timezone.now() + timedelta(hours=1)
            )
            
            # Enviar email con el código
            enviado = RecuperacionService._enviar_email_recuperacion(
                usuario=usuario,
                codigo=codigo,
                token=token
            )
            
            if enviado:
                logger.info(f"Email enviado correctamente para recuperación")
                logger.info(f"Token de recuperación generado para: {email}")
                return {
                    'success': True,
                    'message': 'Código de recuperación enviado al email.',
                    'token_id': token_recuperacion.id
                }
            else:
                logger.error(f"Email NO se pudo enviar")
                logger.error(f"Error enviando email de recuperación para: {email}")
                logger.error(f"Marcando token como usado debido a falla de envío")
                # Marcar token como usado si no se pudo enviar
                token_recuperacion.marcar_como_usado()
                return {
                    'success': False,
                    'message': 'Error enviando el email. Intenta más tarde.'
                }
                
        except Exception as e:
            logger.error(f"Error generando token de recuperación para {email}: {str(e)}")
            return {
                'success': False,
                'message': 'Error interno. Intenta más tarde.'
            }
    
    @staticmethod
    def validar_codigo_recuperacion(email: str, codigo: str) -> Dict[str, Any]:
        """
        Validar código de recuperación
        
        Args:
            email: Email del usuario
            codigo: Código de verificación
            
        Returns:
            Dict con resultado de validación
        """
        try:
            # Buscar usuario
            try:
                usuario = Usuario.objects.get(email=email, is_active=True)
            except Usuario.DoesNotExist:
                logger.warning(f"Validación de código para usuario inexistente: {email}")
                return {
                    'valid': False,
                    'message': 'Código inválido.'
                }
            
            # Buscar token vigente
            try:
                token_recuperacion = TokenRecuperacion.objects.get(
                    usuario=usuario,
                    codigo_verificacion=codigo,
                    usado=False
                )
            except TokenRecuperacion.DoesNotExist:
                logger.warning(f"Código inválido para usuario: {email}")
                return {
                    'valid': False,
                    'message': 'Código inválido.'
                }
            
            # Verificar vigencia
            if not token_recuperacion.esta_vigente:
                logger.warning(f"Código expirado para usuario: {email}")
                return {
                    'valid': False,
                    'message': 'El código ha expirado. Solicita uno nuevo.'
                }
            
            logger.info(f"Código validado exitosamente para: {email}")
            return {
                'valid': True,
                'message': 'Código válido.',
                'token_id': token_recuperacion.id
            }
            
        except Exception as e:
            logger.error(f"Error validando código para {email}: {str(e)}")
            return {
                'valid': False,
                'message': 'Error interno.'
            }
    
    @staticmethod
    def restablecer_password(
        email: str,
        codigo: str,
        nueva_password: str
    ) -> Dict[str, Any]:
        """
        Restablecer contraseña usando código de recuperación
        
        Args:
            email: Email del usuario
            codigo: Código de verificación
            nueva_password: Nueva contraseña
            
        Returns:
            Dict con resultado de la operación
        """
        try:
            # Validar código primero
            validacion = RecuperacionService.validar_codigo_recuperacion(email, codigo)
            if not validacion['valid']:
                return validacion
            
            # Obtener usuario y token
            usuario = Usuario.objects.get(email=email, is_active=True)
            token_recuperacion = TokenRecuperacion.objects.get(
                usuario=usuario,
                codigo_verificacion=codigo,
                usado=False
            )
            
            # Validar nueva contraseña
            from django.contrib.auth.password_validation import validate_password
            validate_password(nueva_password, usuario)
            
            # Cambiar contraseña
            usuario.set_password(nueva_password)
            usuario.is_first_login = False
            # CRÍTICO: Eliminado password_temp por seguridad
            # last_password_change y password_temp ya no se guardan en la BD
            usuario.save(update_fields=['password', 'is_first_login'])
            
            # Marcar token como usado
            token_recuperacion.marcar_como_usado()
            
            # Enviar email de confirmación
            RecuperacionService._enviar_email_confirmacion_cambio(usuario)
            
            logger.info(f"Contraseña restablecida exitosamente para: {email}")
            return {
                'success': True,
                'message': 'Contraseña restablecida exitosamente.'
            }
            
        except Exception as e:
            logger.error(f"Error restableciendo contraseña para {email}: {str(e)}")
            return {
                'success': False,
                'message': 'Error interno. No se pudo restablecer la contraseña.'
            }
    
    @staticmethod
    def _generar_token_unico() -> str:
        """Generar token único para recuperación"""
        return secrets.token_urlsafe(64)
    
    @staticmethod
    def _generar_codigo_verificacion() -> str:
        """Generar código de verificación de 6 dígitos"""
        return ''.join(secrets.choice(string.digits) for _ in range(6))
    
    @staticmethod
    def _enviar_email_recuperacion(usuario: Usuario, codigo: str, token: str) -> bool:
        """
        Enviar email con código de recuperación
        
        Args:
            usuario: Usuario destinatario
            codigo: Código de verificación
            token: Token de recuperación
            
        Returns:
            bool: True si se envió exitosamente
        """
        try:
            # URL del frontend configurable
            frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:5173')
            recuperacion_url = f"{frontend_url}/auth/forgot-password"
            
            # Datos del template
            context = {
                'usuario': usuario,
                'codigo': codigo,
                'nombre_completo': f"{usuario.first_name} {usuario.last_name}",
                'empresa': usuario.empresa.nombre if usuario.empresa else 'Sistema',
                'expiracion_minutos': 60,
                'recuperacion_url': recuperacion_url
            }
            
            # Renderizar template HTML
            html_message = render_to_string(
                'email/recuperacion_password.html',
                context
            )
            
            # Renderizar template texto plano
            text_message = render_to_string(
                'email/recuperacion_password.txt',
                context
            )
            
            # Enviar email
            sent = send_mail(
                subject=f'Código de recuperación de contraseña - GESPRECON',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[usuario.email],
                html_message=html_message,
                fail_silently=False
            )
            
            return sent > 0
            
        except Exception as e:
            logger.error(f"Error enviando email de recuperación: {str(e)}")
            return False
    
    @staticmethod
    def _enviar_email_confirmacion_cambio(usuario: Usuario) -> bool:
        """
        Enviar email de confirmación de cambio de contraseña
        
        Args:
            usuario: Usuario destinatario
            
        Returns:
            bool: True si se envió exitosamente
        """
        try:
            context = {
                'usuario': usuario,
                'nombre_completo': f"{usuario.first_name} {usuario.last_name}",
                'empresa': usuario.empresa.nombre if usuario.empresa else 'Sistema',
                'fecha_cambio': timezone.now()
            }
            
            html_message = render_to_string(
                'email/password_cambiado.html',
                context
            )
            
            text_message = render_to_string(
                'email/password_cambiado.txt',
                context
            )
            
            sent = send_mail(
                subject=f'Contraseña restablecida - GESPRECON',
                message=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[usuario.email],
                html_message=html_message,
                fail_silently=False
            )
            
            return sent > 0
            
        except Exception as e:
            logger.error(f"Error enviando confirmación de cambio: {str(e)}")
            return False
    
    @staticmethod
    def limpiar_tokens_expirados() -> int:
        """
        Limpiar tokens expirados (para ejecutar periódicamente)
        
        Returns:
            int: Cantidad de tokens eliminados
        """
        try:
            # Marcar como usados los tokens expirados
            count = TokenRecuperacion.objects.filter(
                fecha_expiracion__lt=timezone.now(),
                usado=False
            ).update(usado=True)
            
            logger.info(f"Se marcaron {count} tokens como expirados")
            return count
            
        except Exception as e:
            logger.error(f"Error limpiando tokens expirados: {str(e)}")
            return 0