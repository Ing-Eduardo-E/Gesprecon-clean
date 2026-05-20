"""
Servicio de gestión de Administradores de Empresas para SuperAdmin
Sistema GESPRECON - Control completo de usuarios administradores
"""
import logging
from typing import Dict, Any, List, Optional
from django.db.models import QuerySet, Q, Count, Max
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError

from apps.comun.models.empresa import Empresa
from apps.autenticacion.models.autenticacion.rol import Rol
from apps.autenticacion.models.autenticacion.usuario import Usuario
from .audit_service import SuperAdminAuditService

logger = logging.getLogger('apps.superadmin.admin_empresa')


class SuperAdminUsuarioEmpresaService:
    """
    Servicio para gestión de usuarios administradores de empresas

    Permite a SuperAdmin:
    - Listar administradores por empresa
    - Activar/Desactivar administradores
    - Cambiar email de administradores
    - Ver estadísticas de administradores
    """

    def __init__(self):
        self.audit_service = SuperAdminAuditService()

    def get_admins_by_empresa(
        self,
        empresa_id: str,
        include_inactive: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Obtener todos los administradores de una empresa específica

        Args:
            empresa_id: ID de la empresa
            include_inactive: Si incluir administradores inactivos

        Returns:
            Lista de administradores con información completa

        Raises:
            ValidationError: Si empresa no existe
        """
        try:
            empresa = Empresa.objects.get(id=empresa_id)
        except Empresa.DoesNotExist:
            raise ValidationError({"empresa_id": f"Empresa con ID {empresa_id} no existe"})

        # Obtener rol de administrador general
        try:
            rol_admin = Rol.objects.get(codigo='ADMIN_GENERAL')
        except Rol.DoesNotExist:
            logger.error("Rol ADMIN_GENERAL no existe en el sistema")
            raise ValidationError({"sistema": "Rol de administrador no configurado"})

        # Query base - usuarios con rol ADMIN_GENERAL de esta empresa
        queryset = Usuario.objects.filter(
            empresa=empresa,
            rol=rol_admin
        ).select_related('empresa', 'rol', 'created_by')

        # Filtrar por estado si se requiere
        if not include_inactive:
            queryset = queryset.filter(is_active=True)

        # Ordenar por fecha de creación (más reciente primero)
        queryset = queryset.order_by('-date_joined')

        # Serializar resultados
        admins_data = []
        for usuario in queryset:
            # Determinar estado de activación
            estado_activacion = 'activo' if usuario.is_active else 'inactivo'
            
            admins_data.append({
                'id': str(usuario.id),
                'email': usuario.email,
                'first_name': usuario.first_name,
                'last_name': usuario.last_name,
                'nombre_completo': usuario.get_full_name() or usuario.email,
                'telefono': usuario.telefono if hasattr(usuario, 'telefono') else '',
                'is_active': usuario.is_active,
                'is_first_login': usuario.is_first_login,
                'date_joined': usuario.date_joined,
                'last_login': usuario.last_login,
                'created_at': usuario.created_at if hasattr(usuario, 'created_at') else usuario.date_joined,
                'updated_at': usuario.updated_at if hasattr(usuario, 'updated_at') else usuario.date_joined,
                'estado_activacion': estado_activacion,
                'empresa_info': {
                    'id': str(empresa.id),
                    'nombre': empresa.nombre,
                    'nit': empresa.nit,
                    'tipo': empresa.tipo,
                    'departamento': empresa.departamento,
                    'activa': empresa.activa
                } if empresa else None,
                'rol_info': {
                    'id': str(usuario.rol.id),
                    'codigo': usuario.rol.codigo,
                    'nombre': usuario.rol.nombre
                } if usuario.rol else None,
                'creado_por_info': {
                    'id': str(usuario.created_by.id),
                    'email': usuario.created_by.email,
                    'nombre': usuario.created_by.get_full_name()
                } if usuario.created_by else None
            })

        logger.info(
            f"Se obtuvieron {len(admins_data)} administradores para empresa {empresa.nombre} "
            f"(ID: {empresa_id})"
        )

        return admins_data

    def get_all_admins_sistema(
        self,
        filtros: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Obtener todos los administradores del sistema con filtros

        Args:
            filtros: Diccionario con filtros opcionales:
                - empresa_id: Filtrar por empresa específica
                - empresa_nombre: Búsqueda en nombre de empresa
                - activo: True/False para filtrar por estado
                - search: Búsqueda en nombre o email de usuario
                - departamento: Filtrar por departamento de empresa
                - tipo_empresa: Filtrar por tipo de empresa (EICE/PUBLICA)

        Returns:
            Dict con:
                - usuarios: Lista de administradores
                - total: Total de resultados
                - filtros_aplicados: Filtros que se aplicaron
        """
        filtros = filtros or {}

        # Query base - solo usuarios con rol ADMIN_GENERAL
        try:
            rol_admin = Rol.objects.get(codigo='ADMIN_GENERAL')
            logger.info(f"✅ Rol ADMIN_GENERAL encontrado: ID={rol_admin.id}, Nombre={rol_admin.nombre}")
        except Rol.DoesNotExist:
            logger.error("Rol ADMIN_GENERAL no existe en el sistema")
            return {
                'usuarios': [],
                'total': 0,
                'filtros_aplicados': filtros,
                'error': 'Rol de administrador no configurado'
            }

        queryset = Usuario.objects.filter(
            rol=rol_admin
        ).select_related('empresa', 'rol', 'created_by')
        
        logger.info(f"🔍 Query inicial - Total usuarios con rol ADMIN_GENERAL: {queryset.count()}")
        logger.info(f"🔍 Filtros recibidos: {filtros}")

        # Aplicar filtros
        if filtros.get('empresa_id'):
            queryset = queryset.filter(empresa_id=filtros['empresa_id'])

        if filtros.get('empresa_nombre'):
            queryset = queryset.filter(
                empresa__nombre__icontains=filtros['empresa_nombre']
            )

        if filtros.get('activo') is not None:
            queryset = queryset.filter(is_active=filtros['activo'])

        if filtros.get('search'):
            search_term = filtros['search']
            queryset = queryset.filter(
                Q(email__icontains=search_term) |
                Q(first_name__icontains=search_term) |
                Q(last_name__icontains=search_term)
            )

        if filtros.get('departamento'):
            queryset = queryset.filter(empresa__departamento=filtros['departamento'])

        if filtros.get('tipo_empresa'):
            queryset = queryset.filter(empresa__tipo=filtros['tipo_empresa'])

        # Ordenar
        ordering = filtros.get('ordering', '-date_joined')
        queryset = queryset.order_by(ordering)

        # Contar total
        total = queryset.count()

        # Serializar resultados
        usuarios_data = []
        for usuario in queryset:
            # Determinar estado de activación
            estado_activacion = 'activo' if usuario.is_active else 'inactivo'
            
            usuarios_data.append({
                'id': str(usuario.id),
                'email': usuario.email,
                'first_name': usuario.first_name,
                'last_name': usuario.last_name,
                'nombre_completo': usuario.get_full_name() or usuario.email,
                'telefono': usuario.telefono if hasattr(usuario, 'telefono') else '',
                'is_active': usuario.is_active,
                'is_first_login': usuario.is_first_login,
                'date_joined': usuario.date_joined,
                'last_login': usuario.last_login,
                'created_at': usuario.created_at if hasattr(usuario, 'created_at') else usuario.date_joined,
                'updated_at': usuario.updated_at if hasattr(usuario, 'updated_at') else usuario.date_joined,
                'estado_activacion': estado_activacion,
                'empresa_info': {
                    'id': str(usuario.empresa.id),
                    'nombre': usuario.empresa.nombre,
                    'nit': usuario.empresa.nit,
                    'tipo': usuario.empresa.tipo,
                    'departamento': usuario.empresa.departamento,
                    'activa': usuario.empresa.activa
                } if usuario.empresa else None,
                'rol_info': {
                    'id': str(usuario.rol.id),
                    'codigo': usuario.rol.codigo,
                    'nombre': usuario.rol.nombre
                } if usuario.rol else None,
                'creado_por_info': {
                    'id': str(usuario.created_by.id),
                    'email': usuario.created_by.email,
                    'nombre': usuario.created_by.get_full_name()
                } if usuario.created_by else None
            })

        logger.info(f"Se obtuvieron {total} administradores del sistema con filtros: {filtros}")

        return {
            'usuarios': usuarios_data,
            'total': total,
            'filtros_aplicados': filtros
        }

    def toggle_admin_estado(
        self,
        usuario_id: str,
        motivo: str,
        superadmin_user
    ) -> Dict[str, Any]:
        """
        Activar o desactivar un administrador de empresa

        Args:
            usuario_id: ID del usuario administrador
            motivo: Razón del cambio de estado (obligatorio)
            superadmin_user: Usuario SuperAdmin que ejecuta la acción

        Returns:
            Dict con información del usuario actualizado

        Raises:
            ValidationError: Si hay errores de validación
        """
        # Validaciones
        if not motivo or not motivo.strip():
            raise ValidationError({"motivo": "El motivo es obligatorio"})

        try:
            usuario = Usuario.objects.select_related('empresa', 'rol').get(id=usuario_id)
        except Usuario.DoesNotExist:
            raise ValidationError({"usuario_id": f"Usuario con ID {usuario_id} no existe"})

        # Verificar que es un administrador
        if not usuario.rol or usuario.rol.codigo != 'ADMIN_GENERAL':
            raise ValidationError({
                "usuario_id": "El usuario no es un administrador de empresa"
            })

        # No se puede desactivar a un SuperAdmin desde aquí
        if usuario.es_superadmin:
            raise ValidationError({
                "usuario_id": "No se puede modificar el estado de un SuperAdmin desde este módulo"
            })

        # Si se está desactivando, verificar que no es el último admin activo de la empresa
        if usuario.is_active and usuario.empresa:
            admins_activos = Usuario.objects.filter(
                empresa=usuario.empresa,
                rol__codigo='ADMIN_GENERAL',
                is_active=True
            ).exclude(id=usuario_id).count()

            if admins_activos == 0:
                raise ValidationError({
                    "estado": [f"No se puede desactivar al único administrador activo de {usuario.empresa.nombre}. "
                               "Primero debe crear o activar otro administrador."]
                })

        # Cambiar estado
        nuevo_estado = not usuario.is_active
        estado_anterior = usuario.is_active

        usuario.is_active = nuevo_estado
        usuario.save(update_fields=['is_active'])

        # Auditoría
        self.audit_service.log_admin_estado_change(
            usuario=usuario,
            estado_anterior=estado_anterior,
            estado_nuevo=nuevo_estado,
            motivo=motivo,
            modificado_por=superadmin_user
        )

        accion = "activado" if nuevo_estado else "desactivado"
        logger.warning(
            f"Admin {usuario.email} (ID: {usuario_id}) {accion} por {superadmin_user.email}. "
            f"Motivo: {motivo}"
        )

        return {
            'usuario_id': str(usuario.id),
            'email': usuario.email,
            'nombre_completo': usuario.get_full_name() or usuario.email,
            'is_active': usuario.is_active,
            'empresa': {
                'id': str(usuario.empresa.id),
                'nombre': usuario.empresa.nombre
            } if usuario.empresa else None,
            'mensaje': f"Administrador {accion} exitosamente",
            'motivo': motivo,
            'modificado_por': superadmin_user.email,
            'fecha_modificacion': timezone.now()
        }

    def change_admin_email(
        self,
        usuario_id: str,
        nuevo_email: str,
        motivo: str,
        superadmin_user
    ) -> Dict[str, Any]:
        """
        Cambiar el email de un administrador de empresa

        Args:
            usuario_id: ID del usuario administrador
            nuevo_email: Nuevo correo electrónico
            motivo: Razón del cambio (obligatorio)
            superadmin_user: Usuario SuperAdmin que ejecuta la acción

        Returns:
            Dict con información del usuario actualizado

        Raises:
            ValidationError: Si hay errores de validación
        """
        # Validaciones
        if not motivo or not motivo.strip():
            raise ValidationError({"motivo": "El motivo es obligatorio"})

        if not nuevo_email or not nuevo_email.strip():
            raise ValidationError({"nuevo_email": "El nuevo email es obligatorio"})

        # Validar formato de email
        from django.core.validators import validate_email as django_validate_email
        try:
            django_validate_email(nuevo_email)
        except DjangoValidationError:
            raise ValidationError({"nuevo_email": "El email no tiene un formato válido"})

        try:
            usuario = Usuario.objects.select_related('empresa', 'rol').get(id=usuario_id)
        except Usuario.DoesNotExist:
            raise ValidationError({"usuario_id": f"Usuario con ID {usuario_id} no existe"})

        # Verificar que es un administrador
        if not usuario.rol or usuario.rol.codigo != 'ADMIN_GENERAL':
            raise ValidationError({
                "usuario_id": "El usuario no es un administrador de empresa"
            })

        # No se puede modificar email de SuperAdmin desde aquí
        if usuario.es_superadmin:
            raise ValidationError({
                "usuario_id": "No se puede modificar el email de un SuperAdmin desde este módulo"
            })

        # Verificar que el nuevo email no esté en uso
        if Usuario.objects.filter(email=nuevo_email).exclude(id=usuario_id).exists():
            raise ValidationError({
                "nuevo_email": f"El email {nuevo_email} ya está registrado en el sistema"
            })

        # Guardar email anterior para auditoría
        email_anterior = usuario.email

        # Cambiar email (el modelo Usuario no tiene username, solo email)
        usuario.email = nuevo_email
        usuario.save(update_fields=['email'])

        # Auditoría
        self.audit_service.log_admin_email_change(
            usuario=usuario,
            email_anterior=email_anterior,
            email_nuevo=nuevo_email,
            motivo=motivo,
            modificado_por=superadmin_user
        )

        # Enviar notificación por email al nuevo correo
        from apps.autenticacion.services.autenticacion.notificacion_service import NotificacionService
        try:
            notificacion_result = NotificacionService.enviar_notificacion_cambio_email(
                usuario=usuario,
                email_anterior=email_anterior,
                email_nuevo=nuevo_email,
                motivo=motivo,
                modificado_por=superadmin_user
            )
            email_enviado = notificacion_result.get('success', False)
            email_mensaje = notificacion_result.get('message', '')
        except Exception as e:
            logger.error(f"Error enviando notificación de cambio de email: {str(e)}")
            email_enviado = False
            email_mensaje = f"Error al enviar notificación: {str(e)}"

        logger.warning(
            f"Email de admin cambiado: {email_anterior} -> {nuevo_email} "
            f"(Usuario ID: {usuario_id}) por {superadmin_user.email}. Motivo: {motivo}"
        )

        return {
            'usuario_id': str(usuario.id),
            'email_anterior': email_anterior,
            'email_nuevo': usuario.email,
            'nombre_completo': usuario.get_full_name() or usuario.email,
            'empresa': {
                'id': str(usuario.empresa.id),
                'nombre': usuario.empresa.nombre
            } if usuario.empresa else None,
            'mensaje': "Email de administrador cambiado exitosamente",
            'motivo': motivo,
            'modificado_por': superadmin_user.email,
            'fecha_modificacion': timezone.now(),
            'notificacion_enviada': email_enviado,
            'notificacion_mensaje': email_mensaje
        }

    def get_estadisticas_admins(self) -> Dict[str, Any]:
        """
        Obtener estadísticas generales de administradores del sistema

        Returns:
            Dict con estadísticas agregadas
        """
        try:
            rol_admin = Rol.objects.get(codigo='ADMIN_GENERAL')
        except Rol.DoesNotExist:
            return {
                'error': 'Rol de administrador no configurado',
                'total_admins': 0
            }

        # Contar administradores
        total_admins = Usuario.objects.filter(rol=rol_admin).count()
        admins_activos = Usuario.objects.filter(rol=rol_admin, is_active=True).count()
        admins_inactivos = total_admins - admins_activos

        # Admins por empresa
        admins_por_empresa = Usuario.objects.filter(
            rol=rol_admin
        ).values('empresa__nombre', 'empresa__id').annotate(
            total=Count('id'),
            activos=Count('id', filter=Q(is_active=True))
        ).order_by('-total')[:10]  # Top 10 empresas con más admins

        # Último admin creado
        ultimo_admin = Usuario.objects.filter(rol=rol_admin).order_by('-date_joined').first()

        # Admins que nunca han iniciado sesión
        admins_sin_login = Usuario.objects.filter(
            rol=rol_admin,
            last_login__isnull=True
        ).count()

        return {
            'total_admins': total_admins,
            'admins_activos': admins_activos,
            'admins_inactivos': admins_inactivos,
            'admins_sin_login': admins_sin_login,
            'porcentaje_activos': round((admins_activos / total_admins * 100), 2) if total_admins > 0 else 0,
            'admins_por_empresa': list(admins_por_empresa),
            'ultimo_admin_creado': {
                'email': ultimo_admin.email,
                'fecha': ultimo_admin.date_joined,
                'empresa': ultimo_admin.empresa.nombre if ultimo_admin.empresa else None
            } if ultimo_admin else None
        }
