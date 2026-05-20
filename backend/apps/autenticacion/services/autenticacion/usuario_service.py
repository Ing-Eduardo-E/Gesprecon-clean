import logging
from typing import Dict, Any, List, Optional
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth.hashers import make_password

from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.rol import Rol
from apps.comun.models.empresa import Empresa

logger = logging.getLogger('apps.autenticacion')

class UsuarioService:
    """
    Servicio para gestión de usuarios
    """
    
    @staticmethod
    def crear_usuario(
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        telefono: str,
        empresa_id: Optional[int] = None,
        rol_id: Optional[int] = None,
        created_by: Optional[Usuario] = None
    ) -> Usuario:
        """
        Crear nuevo usuario con validaciones
        
        Args:
            email: Email del usuario
            password: Contraseña
            first_name: Nombre
            last_name: Apellido
            telefono: Teléfono
            empresa_id: ID de empresa (opcional para SuperAdmin)
            rol_id: ID de rol
            created_by: Usuario que crea (para auditoría)
            
        Returns:
            Usuario creado
            
        Raises:
            ValidationError: Si hay errores de validación
        """
        try:
            with transaction.atomic():
                # Obtener rol si se proporciona
                rol = None
                if rol_id:
                    try:
                        rol = Rol.objects.get(id=rol_id, activo=True)
                    except Rol.DoesNotExist:
                        raise ValidationError('Rol especificado no existe.')
                
                # Obtener empresa si se proporciona
                empresa = None
                if empresa_id:
                    try:
                        empresa = Empresa.objects.get(id=empresa_id, activa=True)
                    except Empresa.DoesNotExist:
                        raise ValidationError('Empresa especificada no existe.')
                
                # Validaciones de negocio
                if rol and rol.codigo == 'SUPERADMIN':
                    if empresa:
                        raise ValidationError('SuperAdministrador no puede tener empresa.')
                    # Verificar único SuperAdmin
                    if Usuario.objects.filter(rol__codigo='SUPERADMIN').exists():
                        raise ValidationError('Ya existe un SuperAdministrador.')
                elif rol and rol.codigo != 'SUPERADMIN':
                    if not empresa:
                        raise ValidationError('Usuario normal debe tener empresa.')
                
                # Crear usuario
                usuario = Usuario.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    telefono=telefono,
                    empresa=empresa,
                    rol=rol,
                    created_by=created_by,
                    is_first_login=True
                )
                
                logger.info(f"Usuario creado: {email} por {created_by}")
                return usuario
                
        except Exception as e:
            logger.error(f"Error creando usuario {email}: {str(e)}")
            raise
    
    @staticmethod
    def actualizar_usuario(
        usuario_id: int,
        datos: Dict[str, Any],
        updated_by: Optional[Usuario] = None
    ) -> Usuario:
        """
        Actualizar datos de usuario
        
        Args:
            usuario_id: ID del usuario
            datos: Diccionario con datos a actualizar
            updated_by: Usuario que actualiza
            
        Returns:
            Usuario actualizado
        """
        try:
            with transaction.atomic():
                usuario = Usuario.objects.select_related('rol', 'empresa').get(id=usuario_id)
                
                # Campos permitidos para actualización
                campos_permitidos = [
                    'first_name', 'last_name', 'telefono', 'is_active'
                ]
                
                for campo, valor in datos.items():
                    if campo in campos_permitidos:
                        setattr(usuario, campo, valor)
                
                # Validar y guardar
                usuario.full_clean()
                usuario.save()
                
                logger.info(f"Usuario {usuario.email} actualizado por {updated_by}")
                return usuario
                
        except Usuario.DoesNotExist:
            logger.error(f"Usuario con ID {usuario_id} no existe")
            raise ValidationError('Usuario no encontrado.')
        except Exception as e:
            logger.error(f"Error actualizando usuario {usuario_id}: {str(e)}")
            raise
    
    @staticmethod
    def cambiar_password(
        usuario: Usuario,
        old_password: str,
        new_password: str
    ) -> bool:
        """
        Cambiar contraseña de usuario
        
        Args:
            usuario: Instancia del usuario
            old_password: Contraseña actual
            new_password: Nueva contraseña
            
        Returns:
            bool: True si fue exitoso
        """
        try:
            logger.info(f"[CAMBIO_PASSWORD] Iniciando cambio de contraseña para usuario: {usuario.email}")
            logger.info(f"[CAMBIO_PASSWORD] Usuario ID: {usuario.id}")
            logger.info(f"[CAMBIO_PASSWORD] Hash actual antes del cambio: {usuario.password[:50]}...")
            
            with transaction.atomic():
                # Verificar contraseña actual
                logger.info(f"[CAMBIO_PASSWORD] Verificando contraseña actual para {usuario.email}")
                if not usuario.check_password(old_password):
                    logger.warning(f"[CAMBIO_PASSWORD] ERROR! Contraseña actual incorrecta para {usuario.email}")
                    raise ValidationError('Contraseña actual incorrecta.')
                
                logger.info(f"[CAMBIO_PASSWORD] CORRECTO! Contraseña actual verificada correctamente para {usuario.email}")
                
                # Validar nueva contraseña
                logger.info(f"[CAMBIO_PASSWORD] Validando nueva contraseña para {usuario.email}")
                from django.contrib.auth.password_validation import validate_password
                validate_password(new_password, usuario)
                
                logger.info(f"[CAMBIO_PASSWORD] CORRECTO! Nueva contraseña validada para {usuario.email}")
                
                # Cambiar contraseña
                logger.info(f"[CAMBIO_PASSWORD] Aplicando cambio de contraseña para {usuario.email}")
                old_hash = usuario.password
                usuario.set_password(new_password)
                usuario.is_first_login = False
                usuario.last_password_change = timezone.now()
                
                new_hash = usuario.password
                logger.info(f"[CAMBIO_PASSWORD] Hash cambió de {old_hash[:30]}... a {new_hash[:30]}...")
                
                # Guardar cambios
                logger.info(f"[CAMBIO_PASSWORD] Guardando cambios en la base de datos para {usuario.email}")
                usuario.save(update_fields=['password', 'is_first_login', 'updated_at'])
                
                logger.info(f"[CAMBIO_PASSWORD] CORRECTO! Cambios guardados exitosamente para {usuario.email}")
                
                # Verificar que el cambio se aplicó
                logger.info(f"[CAMBIO_PASSWORD] Verificando que el cambio se aplicó correctamente")
                usuario.refresh_from_db()
                
                final_hash = usuario.password
                logger.info(f"[CAMBIO_PASSWORD] Hash final después de refresh_from_db: {final_hash[:50]}...")
                
                # Probar la nueva contraseña
                test_result = usuario.check_password(new_password)
                logger.info(f"[CAMBIO_PASSWORD] Test de nueva contraseña: {test_result}")
                
                # Probar la contraseña anterior para asegurar que ya no funciona
                old_test_result = usuario.check_password(old_password)
                logger.info(f"[CAMBIO_PASSWORD] Test de contraseña anterior: {old_test_result}")
                
                if test_result:
                    logger.info(f"[CAMBIO_PASSWORD] EXITO TOTAL! Verificación exitosa! Nueva contraseña funciona para {usuario.email}")
                    return True
                else:
                    logger.error(f"[CAMBIO_PASSWORD] ERROR CRITICO: Nueva contraseña NO funciona después del guardado para {usuario.email}")
                    logger.error(f"[CAMBIO_PASSWORD] Hash esperado vs real - Esperado: {new_hash[:50]}... Real: {final_hash[:50]}...")
                    return False
            
        except ValidationError:
            # Re-raise ValidationError para que se maneje correctamente en la vista
            raise
        except Exception as e:
            logger.error(f"[CAMBIO_PASSWORD] ERROR CRITICO cambiando contraseña para {usuario.email}: {str(e)}")
            logger.error(f"[CAMBIO_PASSWORD] Tipo de error: {type(e).__name__}")
            import traceback
            logger.error(f"[CAMBIO_PASSWORD] Stack trace: {traceback.format_exc()}")
            raise
    
    @staticmethod
    def reset_password(usuario: Usuario, new_password: str) -> str:
        """
        Resetear contraseña (admin o recuperación)
        
        Args:
            usuario: Instancia del usuario
            new_password: Nueva contraseña
            
        Returns:
            str: Nueva contraseña temporal si se generó automáticamente
        """
        try:
            # Si no se proporciona contraseña, generar una temporal
            if not new_password:
                import secrets
                import string
                alphabet = string.ascii_letters + string.digits
                new_password = ''.join(secrets.choice(alphabet) for i in range(12))
            
            # Establecer nueva contraseña
            usuario.set_password(new_password)
            usuario.is_first_login = True
            usuario.save(update_fields=[
                'password', 'is_first_login'
            ])

            logger.info(f"Contraseña reseteada para usuario: {usuario.email}")
            return new_password
            
        except Exception as e:
            logger.error(f"Error reseteando contraseña para {usuario.email}: {str(e)}")
            raise
    
    @staticmethod
    def desactivar_usuario(usuario_id: int, motivo: str, deactivated_by: Usuario) -> bool:
        """
        Desactivar usuario
        
        Args:
            usuario_id: ID del usuario
            motivo: Motivo de desactivación
            deactivated_by: Usuario que desactiva
            
        Returns:
            bool: True si fue exitoso
        """
        try:
            usuario = Usuario.objects.get(id=usuario_id)
            
            # No permitir desactivar SuperAdmin
            if usuario.rol and usuario.rol.codigo == 'SUPERADMIN':
                raise ValidationError('No se puede desactivar el SuperAdministrador.')
            
            usuario.is_active = False
            usuario.save(update_fields=['is_active'])
            
            logger.warning(f"Usuario {usuario.email} desactivado por {deactivated_by.email}. Motivo: {motivo}")
            return True
            
        except Usuario.DoesNotExist:
            logger.error(f"Usuario con ID {usuario_id} no existe")
            raise ValidationError('Usuario no encontrado.')
        except Exception as e:
            logger.error(f"Error desactivando usuario {usuario_id}: {str(e)}")
            raise
    
    @staticmethod
    def obtener_usuarios_empresa(empresa_id: int, incluir_inactivos: bool = False) -> List[Usuario]:
        """
        Obtener usuarios de una empresa
        
        Args:
            empresa_id: ID de la empresa
            incluir_inactivos: Si incluir usuarios inactivos
            
        Returns:
            List[Usuario]: Lista de usuarios
        """
        try:
            queryset = Usuario.objects.filter(empresa_id=empresa_id).select_related('rol')
            
            if not incluir_inactivos:
                queryset = queryset.filter(is_active=True)
            
            return list(queryset.order_by('first_name', 'last_name'))
            
        except Exception as e:
            logger.error(f"Error obteniendo usuarios de empresa {empresa_id}: {str(e)}")
            return []
    
    @staticmethod
    def verificar_permisos_usuario(usuario: Usuario, permiso_requerido: str) -> bool:
        """
        Verificar si usuario tiene un permiso específico
        
        Args:
            usuario: Instancia del usuario
            permiso_requerido: Código del permiso
            
        Returns:
            bool: True si tiene el permiso
        """
        # SuperAdmin tiene todos los permisos
        if usuario.rol and usuario.rol.codigo == 'SUPERADMIN':
            return True
        
        # Verificar permisos específicos del rol
        # Aquí se implementaría la lógica de permisos según el sistema
        # Por ahora, verificación básica
        
        permisos_basicos = {
            'ADMIN_EMPRESA': ['crear_usuario', 'editar_usuario', 'ver_usuarios'],
            'USUARIO_GESTOR': ['crear_cdp', 'editar_cdp', 'ver_cdp'],
            'USUARIO_CONSULTA': ['ver_cdp', 'ver_reportes']
        }
        
        if usuario.rol and usuario.rol.codigo in permisos_basicos:
            return permiso_requerido in permisos_basicos[usuario.rol.codigo]
        
        return False