"""
Backend de email personalizado para Resend.
Resend usa HTTP API en lugar de SMTP, lo que funciona en Railway.
"""
import resend
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class ResendEmailBackend(BaseEmailBackend):
    """
    Backend de email que usa la API de Resend.
    
    Configuración requerida en settings.py o variables de entorno:
    - RESEND_API_KEY: API key de Resend
    - DEFAULT_FROM_EMAIL: Email remitente (debe estar verificado en Resend)
    """
    
    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.api_key = getattr(settings, 'RESEND_API_KEY', None)
        if self.api_key:
            resend.api_key = self.api_key
    
    def send_messages(self, email_messages):
        """
        Envía uno o más mensajes de email usando Resend API.
        
        Returns:
            int: Número de mensajes enviados exitosamente
        """
        if not self.api_key:
            if not self.fail_silently:
                raise ValueError("RESEND_API_KEY no está configurado")
            return 0
        
        num_sent = 0
        for message in email_messages:
            try:
                # Preparar el mensaje para Resend
                params = {
                    "from": message.from_email or settings.DEFAULT_FROM_EMAIL,
                    "to": list(message.to),
                    "subject": message.subject,
                }
                
                # Agregar CC si existe
                if message.cc:
                    params["cc"] = list(message.cc)
                
                # Agregar BCC si existe
                if message.bcc:
                    params["bcc"] = list(message.bcc)
                
                # Agregar reply_to si existe
                if message.reply_to:
                    params["reply_to"] = list(message.reply_to)
                
                # Determinar si es HTML o texto plano
                if hasattr(message, 'alternatives') and message.alternatives:
                    # Buscar contenido HTML en las alternativas
                    for content, mimetype in message.alternatives:
                        if mimetype == 'text/html':
                            params["html"] = content
                            break
                    # También incluir texto plano como fallback
                    if message.body:
                        params["text"] = message.body
                elif message.content_subtype == 'html':
                    params["html"] = message.body
                else:
                    params["text"] = message.body
                
                # Enviar usando Resend
                response = resend.Emails.send(params)
                
                if response and response.get('id'):
                    num_sent += 1
                    
            except Exception as e:
                if not self.fail_silently:
                    raise
                # Log del error
                import logging
                logger = logging.getLogger('apps.autenticacion')
                logger.error(f"Error enviando email via Resend: {str(e)}")
        
        return num_sent
