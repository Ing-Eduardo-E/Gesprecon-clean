import logging
from typing import Dict, Any, Optional, cast
from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.exceptions import ValidationError, AuthenticationFailed

from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.intento_login import IntentoLogin

logger = logging.getLogger('apps.autenticacion')

class AuthService:
    """
    Servicio para manejo de autenticación con JWT
    """
    
    @staticmethod
    def login(email: str, password: str, ip_address: Optional[str] = None, user_agent: str = '', remember_me: bool = False) -> Dict[str, Any]:
        """
        Realizar login de usuario

        Args:
            email: Email del usuario
            password: Contraseña del usuario
            ip_address: IP de la solicitud (opcional)
            user_agent: User agent del navegador (opcional)
            remember_me: Si True, el refresh token dura 7 días; si False, 8 horas

        Returns:
            Dict con tokens y información del usuario

        Raises:
            AuthenticationFailed: Si las credenciales son inválidas o la cuenta está bloqueada
        """
        try:
            # CRÍTICO: Verificar si está bloqueado por intentos fallidos anteriores
            if ip_address:
                bloqueado, motivo = IntentoLogin.esta_bloqueado(email, ip_address)
                if bloqueado:
                    logger.warning(f"Login rechazado por bloqueo: {email} desde {ip_address}")
                    IntentoLogin.registrar_intento(
                        email=email,
                        ip_address=ip_address,
                        exitoso=False,
                        fallo_motivo='CUENTA_BLOQUEADA',
                        user_agent=user_agent
                    )
                    raise AuthenticationFailed(motivo)

            # Autenticar usuario
            user_auth = authenticate(username=email, password=password)

            if not user_auth:
                logger.warning(f"Intento de login fallido para email: {email}")
                # CRÍTICO: Registrar intento fallido por credenciales inválidas
                if ip_address:
                    IntentoLogin.registrar_intento(
                        email=email,
                        ip_address=ip_address,
                        exitoso=False,
                        fallo_motivo='CREDENCIALES_INVALIDAS',
                        user_agent=user_agent
                    )
                raise AuthenticationFailed('Credenciales inválidas.')
            
            # Cast to Usuario for type checking
            user = cast(Usuario, user_auth)

            if not user.is_active:
                logger.warning(f"Login rechazado para usuario inactivo: {email}")
                # CRÍTICO: Registrar intento fallido
                if ip_address:
                    IntentoLogin.registrar_intento(
                        email=email,
                        ip_address=ip_address,
                        exitoso=False,
                        fallo_motivo='USUARIO_INACTIVO',
                        user_agent=user_agent
                    )
                raise AuthenticationFailed('Cuenta de usuario deshabilitada.')

            # CRÍTICO: Eliminada validación de contraseña temporal expirada
            # El campo notification_expiry fue eliminado por seguridad
            # Los tokens de recuperación tienen su propia expiración

            # Verificar que la empresa del usuario esté activa
            if user.empresa and not user.empresa.activa:
                logger.warning(f"Login rechazado para usuario con empresa desactivada: {email} - Empresa: {user.empresa.nombre}")
                # CRÍTICO: Registrar intento fallido
                if ip_address:
                    IntentoLogin.registrar_intento(
                        email=email,
                        ip_address=ip_address,
                        exitoso=False,
                        fallo_motivo='EMPRESA_DESACTIVADA',
                        user_agent=user_agent
                    )
                raise AuthenticationFailed(
                    'Su empresa se encuentra temporalmente desactivada. '
                    'Para mayor información, comuníquese con nuestro equipo de soporte: '
                    'soporte@gesprecon.com | Tel: 324-555-0123'
                )
            
            # Generar tokens JWT
            # SEGURIDAD: el lifetime del refresh token varía según remember_me
            # - remember_me=True  → 7 días  (sobrevive cierre de navegador)
            # - remember_me=False → 8 horas (sesión de trabajo típica)
            from datetime import timedelta
            refresh = RefreshToken.for_user(user)
            if not remember_me:
                refresh.set_exp(lifetime=timedelta(hours=8))
                refresh_max_age = 8 * 60 * 60          # 8 horas en segundos
            else:
                refresh_max_age = 7 * 24 * 60 * 60     # 7 días en segundos
            # Claim para poder reconstruir max_age al rotar refresh (ver refresh_token)
            refresh['remember_me'] = bool(remember_me)
            access_token = refresh.access_token
            
            # Actualizar último login
            user.last_login = timezone.now()
            user.save(update_fields=['last_login'])
            
            # Preparar datos del usuario
            user_data = {
                'id': user.id,  # type: ignore[attr-defined]
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'telefono': user.telefono,
                'is_first_login': user.is_first_login,
                'empresa': None,
                'rol': None
            }
            
            # Agregar información de empresa
            if user.empresa:
                user_data['empresa'] = {
                    'id': user.empresa.id,
                    'nombre': user.empresa.nombre,
                    'nit': user.empresa.nit,
                    'tipo': user.empresa.tipo,
                    'usa_bpin': user.empresa.usa_bpin,
                    'logotipo_url': user.empresa.logotipo.url if user.empresa.logotipo else None
                }
            
            # Agregar información de rol
            if user.rol:
                # Determinar módulos accesibles según el rol
                modulos_accesibles = AuthService._get_modulos_accesibles(user)

                user_data['rol'] = {
                    'id': user.rol.id,
                    'codigo': user.rol.codigo,
                    'nombre': user.rol.nombre,
                    'descripcion': user.rol.descripcion,
                    'nivel_jerarquico': user.rol.nivel_jerarquico,
                    'modulos': modulos_accesibles
                }
            
            logger.info(f"Login exitoso para usuario: {email}")

            # CRÍTICO: Registrar intento exitoso
            if ip_address:
                IntentoLogin.registrar_intento(
                    email=email,
                    ip_address=ip_address,
                    exitoso=True,
                    user_agent=user_agent
                )

            return {
                'access_token': str(access_token),
                'refresh_token': str(refresh),
                'refresh_max_age': refresh_max_age,
                'user': user_data,
                'token_type': 'Bearer',
                'expires_in': access_token.payload['exp'] - access_token.payload['iat']  # type: ignore[operator]
            }
            
        except Exception as e:
            if isinstance(e, AuthenticationFailed):
                raise

            # CRÍTICO: Registrar intento fallido por error interno
            if ip_address:
                IntentoLogin.registrar_intento(
                    email=email,
                    ip_address=ip_address,
                    exitoso=False,
                    fallo_motivo='ERROR_INTERNO',
                    user_agent=user_agent
                )

            logger.error(f"Error en login para {email}: {str(e)}")
            raise AuthenticationFailed('Error interno en la autenticación.')
    
    @staticmethod
    def refresh_token(refresh_token_str: str) -> Dict[str, Any]:
        """
        Renovar token de acceso
        
        Args:
            refresh_token_str: Token de renovación
            
        Returns:
            Dict con nuevo token de acceso
            
        Raises:
            ValidationError: Si el token es inválido
        """
        try:
            refresh = RefreshToken(refresh_token_str)  # type: ignore[arg-type]
            access_token = refresh.access_token

            # Preservar remember_me claim al rotar. Si el token entrante no lo
            # trae (emitido antes de este fix), asumir False para no extender
            # sesiones accidentalmente.
            remember_me = bool(refresh.payload.get('remember_me', False))

            # Rotación: invalidar el token anterior y emitir uno nuevo
            from django.conf import settings as django_settings
            from datetime import timedelta
            new_refresh_str = refresh_token_str  # default: mismo token
            if django_settings.SIMPLE_JWT.get('ROTATE_REFRESH_TOKENS', False):
                if django_settings.SIMPLE_JWT.get('BLACKLIST_AFTER_ROTATION', False):
                    try:
                        refresh.blacklist()
                    except AttributeError:
                        pass
                refresh.set_jti()
                if remember_me:
                    refresh.set_exp()  # usa SIMPLE_JWT default (7d)
                    refresh_max_age = 7 * 24 * 60 * 60
                else:
                    refresh.set_exp(lifetime=timedelta(hours=8))
                    refresh_max_age = 8 * 60 * 60
                refresh.set_iat()
                refresh['remember_me'] = remember_me
                new_refresh_str = str(refresh)
            else:
                # Sin rotación: el max_age debe seguir al exp restante
                import time
                exp = refresh.payload.get('exp', 0)
                refresh_max_age = max(int(exp - time.time()), 0)

            return {
                'access_token': str(access_token),
                'refresh_token': new_refresh_str,
                'refresh_max_age': refresh_max_age,
                'token_type': 'Bearer',
                'expires_in': access_token.payload['exp'] - access_token.payload['iat']  # type: ignore[operator]
            }
            
        except Exception as e:
            logger.warning(f"Token refresh fallido: {str(e)}")
            raise ValidationError('Token de renovación inválido o expirado.')
    
    @staticmethod
    def logout(refresh_token_str: str) -> bool:
        """
        Realizar logout (blacklist del token)
        CRÍTICO: Invalida el refresh token para prevenir reuso

        Args:
            refresh_token_str: Token de renovación para invalidar

        Returns:
            bool: True si fue exitoso
        """
        try:
            token = RefreshToken(refresh_token_str)  # type: ignore[arg-type]

            # Blacklist del refresh token - requiere token_blacklist app instalada
            try:
                from rest_framework_simplejwt.token_blacklist import OutstandingToken, BlacklistedToken

                # Verificar si el token ya está en blacklist
                if BlacklistedToken.objects.filter(token__token=str(token)).exists():
                    logger.info("Token ya está en blacklist")
                    return True

                # Crear registro de blacklist
                outstanding_token = OutstandingToken.objects.get(token=str(token))
                BlacklistedToken.objects.create(token=outstanding_token)

                logger.info(f"Logout exitoso: refresh token blacklisteado para usuario")
                return True

            except OutstandingToken.DoesNotExist:
                # El token no existe, puede ser un refresh token rotado anteriormente
                logger.warning(f"Token de refresh no encontrado en OutstandingToken (puede ser rotado)")
                return True
            except Exception as blacklist_error:
                logger.error(f"Error en blacklist del token: {str(blacklist_error)}")
                # Fallback: usar método directo del token
                try:
                    token.blacklist()
                    logger.info("Token blacklist exitoso (método directo)")
                    return True
                except AttributeError:
                    logger.warning("Método blacklist no disponible, token expirará naturalmente")
                    return True

        except Exception as e:
            logger.warning(f"Error en logout: {str(e)}")
            # No fallar completamente por seguridad - el token expirará naturalmente
            return True
    
    @staticmethod
    def validate_password_strength(password: str) -> Dict[str, Any]:
        """
        Validar fortaleza de contraseña
        
        Args:
            password: Contraseña a validar
            
        Returns:
            Dict con resultado de validación
        """
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError
        
        try:
            validate_password(password)
            return {'valid': True, 'errors': []}
            
        except DjangoValidationError as e:
            return {'valid': False, 'errors': e.messages}
    
    @staticmethod
    def get_user_from_token(token_str: str) -> Optional[Usuario]:
        """
        Obtener usuario desde token JWT
        
        Args:
            token_str: Token JWT
            
        Returns:
            Usuario si el token es válido, None si no
        """
        try:
            from rest_framework_simplejwt.tokens import AccessToken
            
            token = AccessToken(token_str)  # type: ignore[arg-type]
            user_id = token.payload.get('user_id')
            
            if user_id:
                return Usuario.objects.select_related('empresa', 'rol').get(
                    id=user_id, 
                    is_active=True
                )
            
            return None
            
        except Exception as e:
            logger.debug(f"Token inválido: {str(e)}")
            return None
    
    @staticmethod
    def require_password_change(user: Usuario) -> bool:
        """
        Determinar si el usuario debe cambiar su contraseña

        Args:
            user: Instancia del usuario

        Returns:
            bool: True si debe cambiar contraseña
        """
        # Debe cambiar si es el primer login
        if user.is_first_login:
            return True

        # Verificar si la contraseña es muy antigua (opcional)
        if user.last_password_change:
            days_since_change = (timezone.now() - user.last_password_change).days
            if days_since_change > 90:  # 90 días de política
                return True

        return False

    @staticmethod
    def _get_modulos_accesibles(user: Usuario) -> list:
        """
        Obtiene la lista de módulos accesibles para un usuario según su rol.

        - SuperAdmin y Admin General: Acceso a todos los módulos
        - Usuarios regulares: Módulos según permisos asignados

        Args:
            user: Instancia del usuario

        Returns:
            Lista de códigos de módulos accesibles
        """
        from apps.autenticacion.models.autenticacion.permiso import Permiso

        # Lista completa de módulos del sistema
        TODOS_LOS_MODULOS = [
            'presupuestal',
            'contabilidad',
            'beneficiarios',
            'nomina',
            'tesoreria',
            'facturacion',
            'configuracion'
        ]

        # SuperAdmin y Administrador General tienen acceso a todos los módulos
        if user.rol and user.rol.codigo in ['SUPERADMIN', 'ADMIN_GENERAL']:
            return TODOS_LOS_MODULOS

        # Para usuarios regulares, determinar módulos según permisos
        if not hasattr(user, 'permisos') or not user.permisos.exists():
            return []

        # Obtener módulos únicos de los permisos del usuario
        modulos_permisos = user.permisos.filter(
            activo=True
        ).values_list('modulo', flat=True).distinct()

        # Mapear nombres de módulos del backend a nombres del frontend
        MODULO_MAPPING = {
            'VIGENCIAS': 'presupuestal',
            'PRESUPUESTO': 'presupuestal',
            'CONTABLE': 'contabilidad',
            'COMERCIAL': 'facturacion',
            'CONTRATACION': 'beneficiarios',
        }

        modulos_accesibles = set()
        for modulo in modulos_permisos:
            if modulo in MODULO_MAPPING:
                modulos_accesibles.add(MODULO_MAPPING[modulo])

        return list(modulos_accesibles)