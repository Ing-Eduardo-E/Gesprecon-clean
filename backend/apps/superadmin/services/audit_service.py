"""
Servicio de auditoría para acciones de SuperAdmin
Sistema GESPRECON - Auditoría completa
"""
import logging
from typing import Dict, Any, Optional
from django.utils import timezone
from django.contrib.auth import get_user_model

logger = logging.getLogger('apps.superadmin.audit')
User = get_user_model()


class SuperAdminAuditService:
    """
    Servicio reutilizable para auditoría de acciones de SuperAdmin
    
    Registra todas las acciones críticas realizadas por SuperAdministradores:
    - Activación/Desactivación de empresas
    - Creación/Modificación de empresas
    - Gestión de usuarios SuperAdmin
    - Accesos al sistema
    """

    def log_empresa_creation(self, empresa, created_by) -> None:
        """
        Registrar creación de empresa
        
        Args:
            empresa: Instancia de la empresa creada
            created_by: Usuario SuperAdmin que creó
        """
        try:
            audit_data = {
                "accion": "CREAR_EMPRESA",
                "empresa_id": empresa.id,
                "empresa_nombre": empresa.nombre,
                "empresa_nit": empresa.nit,
                "superadmin_email": created_by.email,
                "fecha": timezone.now(),
                "detalles": {
                    "nombre": empresa.nombre,
                    "nit": empresa.nit,
                    "tipo": empresa.tipo,
                    "email": empresa.email,
                    "activa": empresa.activa
                }
            }
            
            # Log crítico para auditoría
            logger.critical(f"AUDIT_CREATE_EMPRESA: {audit_data}")
            
            # TODO: Implementar almacenamiento en BD de auditoría si se requiere
            
        except Exception as e:
            logger.error(f"Error registrando auditoría de creación de empresa: {str(e)}")

    def log_empresa_update(self, empresa, updated_by, changed_data: Dict[str, Any]) -> None:
        """
        Registrar actualización de empresa
        
        Args:
            empresa: Empresa actualizada
            updated_by: SuperAdmin que actualizó
            changed_data: Datos que se cambiaron
        """
        try:
            audit_data = {
                "accion": "ACTUALIZAR_EMPRESA",
                "empresa_id": empresa.id,
                "empresa_nombre": empresa.nombre,
                "superadmin_email": updated_by.email,
                "fecha": timezone.now(),
                "cambios": changed_data,
                "estado_actual": {
                    "nombre": empresa.nombre,
                    "nit": empresa.nit,
                    "activa": empresa.activa,
                    "email": empresa.email
                }
            }
            
            logger.warning(f"AUDIT_UPDATE_EMPRESA: {audit_data}")
            
        except Exception as e:
            logger.error(f"Error registrando auditoría de actualización: {str(e)}")

    def log_empresa_activation(self, empresa, activated_by, motivo: Optional[str] = None,
                             vigencia_dias: int = 365) -> None:
        """
        Registrar activación de empresa
        
        Args:
            empresa: Empresa activada
            activated_by: SuperAdmin que activó
            motivo: Motivo de activación
            vigencia_dias: Días de vigencia otorgados
        """
        try:
            audit_data = {
                "accion": "ACTIVAR_EMPRESA",
                "empresa_id": empresa.id,
                "empresa_nombre": empresa.nombre,
                "empresa_nit": empresa.nit,
                "superadmin_email": activated_by.email,
                "fecha": timezone.now(),
                "detalles": {
                    "motivo": motivo or "Sin motivo especificado",
                    "vigencia_dias_otorgados": vigencia_dias,
                    "fecha_vencimiento_estimada": timezone.now() + timezone.timedelta(days=vigencia_dias)
                }
            }
            
            # Log crítico - activación es acción importante
            logger.critical(f"AUDIT_ACTIVATE_EMPRESA: {audit_data}")
            
        except Exception as e:
            logger.error(f"Error registrando auditoría de activación: {str(e)}")

    def log_empresa_deactivation(self, empresa, deactivated_by, motivo: str) -> None:
        """
        Registrar desactivación de empresa - CRÍTICO
        
        Args:
            empresa: Empresa desactivada
            deactivated_by: SuperAdmin que desactivó
            motivo: Motivo obligatorio de desactivación
        """
        try:
            # Obtener estadísticas de usuarios afectados
            from apps.comun.models.empresa import Empresa
            from django.db.models import Count
            
            usuarios_afectados = User.objects.filter(empresa=empresa).aggregate(
                total=Count('id'),
                activos=Count('id', filter={'is_active': True})
            )
            
            audit_data = {
                "accion": "DESACTIVAR_EMPRESA",
                "empresa_id": empresa.id,
                "empresa_nombre": empresa.nombre,
                "empresa_nit": empresa.nit,
                "superadmin_email": deactivated_by.email,
                "fecha": timezone.now(),
                "motivo": motivo,
                "impacto": {
                    "usuarios_totales_afectados": usuarios_afectados['total'],
                    "usuarios_activos_afectados": usuarios_afectados['activos']
                },
                "severidad": "CRITICO"
            }
            
            # Log CRÍTICO - desactivación es acción crítica
            logger.critical(f"AUDIT_DEACTIVATE_EMPRESA: {audit_data}")
            
        except Exception as e:
            logger.error(f"Error registrando auditoría de desactivación: {str(e)}")

    def log_superadmin_access(self, superadmin_user, endpoint: str, 
                            method: str = 'GET', ip_address: str = None) -> None:
        """
        Registrar acceso de SuperAdmin a endpoints críticos
        
        Args:
            superadmin_user: Usuario SuperAdmin
            endpoint: Endpoint accedido
            method: Método HTTP
            ip_address: IP de origen
        """
        try:
            audit_data = {
                "accion": "ACCESO_SUPERADMIN",
                "superadmin_email": superadmin_user.email,
                "endpoint": endpoint,
                "method": method,
                "ip_address": ip_address,
                "fecha": timezone.now(),
                "user_agent": None  # TODO: Capturar desde request si está disponible
            }
            
            logger.info(f"AUDIT_SUPERADMIN_ACCESS: {audit_data}")
            
        except Exception as e:
            logger.error(f"Error registrando acceso de SuperAdmin: {str(e)}")

    def log_sistema_statistics_access(self, superadmin_user, 
                                    statistics_type: str = 'general') -> None:
        """
        Registrar consulta de estadísticas del sistema
        
        Args:
            superadmin_user: SuperAdmin consultando
            statistics_type: Tipo de estadísticas consultadas
        """
        try:
            audit_data = {
                "accion": "CONSULTA_ESTADISTICAS",
                "superadmin_email": superadmin_user.email,
                "tipo_estadisticas": statistics_type,
                "fecha": timezone.now()
            }
            
            logger.info(f"AUDIT_STATS_ACCESS: {audit_data}")
            
        except Exception as e:
            logger.error(f"Error registrando consulta de estadísticas: {str(e)}")

    def log_bulk_operation(self, superadmin_user, operation: str,
                          affected_count: int, details: Dict[str, Any] = None) -> None:
        """
        Registrar operaciones masivas (futuras)

        Args:
            superadmin_user: SuperAdmin ejecutando
            operation: Tipo de operación masiva
            affected_count: Cantidad de elementos afectados
            details: Detalles adicionales
        """
        try:
            audit_data = {
                "accion": "OPERACION_MASIVA",
                "operacion": operation,
                "superadmin_email": superadmin_user.email,
                "elementos_afectados": affected_count,
                "fecha": timezone.now(),
                "detalles": details or {},
                "severidad": "ALTO" if affected_count > 10 else "MEDIO"
            }

            logger.warning(f"AUDIT_BULK_OPERATION: {audit_data}")

        except Exception as e:
            logger.error(f"Error registrando operación masiva: {str(e)}")

    def log_licencia_management(self, empresa, dias_licencia: int,
                               gestionado_por, motivo: Optional[str] = None) -> None:
        """
        Registrar gestión de licencia de empresa - IMPORTANTE

        Args:
            empresa: Empresa cuya licencia se gestionó
            dias_licencia: Días de licencia asignados
            gestionado_por: SuperAdmin que gestionó
            motivo: Motivo de la gestión (opcional)
        """
        try:
            audit_data = {
                "accion": "GESTIONAR_LICENCIA",
                "empresa_id": empresa.id,
                "empresa_nombre": empresa.nombre,
                "empresa_nit": empresa.nit,
                "superadmin_email": gestionado_por.email,
                "fecha": timezone.now(),
                "detalles": {
                    "dias_licencia": dias_licencia,
                    "fecha_activacion": empresa.fecha_activacion_licencia,
                    "fecha_vencimiento": empresa.fecha_vencimiento_licencia,
                    "motivo": motivo or "Sin motivo especificado",
                    "tipo_licencia": self._get_tipo_licencia(dias_licencia)
                },
                "severidad": "MEDIO"
            }

            # Log de auditoría crítica
            logger.warning(f"AUDIT_MANAGE_LICENCIA: {audit_data}")

        except Exception as e:
            logger.error(f"Error registrando auditoría de gestión de licencia: {str(e)}")

    def _get_tipo_licencia(self, dias: int) -> str:
        """Helper para determinar el tipo de licencia por días"""
        if dias <= 7:
            return "PRUEBA_SEMANAL"
        elif dias <= 30:
            return "PRUEBA_MENSUAL"
        elif dias <= 90:
            return "TRIMESTRAL"
        elif dias <= 180:
            return "SEMESTRAL"
        elif dias <= 365:
            return "ANUAL"
        else:
            return "PERSONALIZADA"

    def log_admin_estado_change(self, usuario, estado_anterior: bool,
                               estado_nuevo: bool, motivo: str, modificado_por) -> None:
        """
        Registrar cambio de estado (activar/desactivar) de administrador - IMPORTANTE

        Args:
            usuario: Usuario administrador afectado
            estado_anterior: Estado anterior (is_active)
            estado_nuevo: Estado nuevo (is_active)
            motivo: Motivo obligatorio del cambio
            modificado_por: SuperAdmin que realizó el cambio
        """
        try:
            accion = "ACTIVAR_ADMIN" if estado_nuevo else "DESACTIVAR_ADMIN"

            audit_data = {
                "accion": accion,
                "usuario_id": usuario.id,
                "usuario_email": usuario.email,
                "usuario_nombre": usuario.get_full_name() or usuario.email,
                "empresa_id": usuario.empresa.id if usuario.empresa else None,
                "empresa_nombre": usuario.empresa.nombre if usuario.empresa else None,
                "superadmin_email": modificado_por.email,
                "fecha": timezone.now(),
                "detalles": {
                    "estado_anterior": estado_anterior,
                    "estado_nuevo": estado_nuevo,
                    "motivo": motivo
                },
                "severidad": "ALTO" if not estado_nuevo else "MEDIO"
            }

            # Log crítico - cambiar estado de admin es acción importante
            logger.critical(f"AUDIT_{accion}: {audit_data}")

        except Exception as e:
            logger.error(f"Error registrando auditoría de cambio de estado de admin: {str(e)}")

    def log_admin_email_change(self, usuario, email_anterior: str,
                              email_nuevo: str, motivo: str, modificado_por) -> None:
        """
        Registrar cambio de email de administrador - IMPORTANTE

        Args:
            usuario: Usuario administrador afectado
            email_anterior: Email anterior
            email_nuevo: Email nuevo
            motivo: Motivo obligatorio del cambio
            modificado_por: SuperAdmin que realizó el cambio
        """
        try:
            audit_data = {
                "accion": "CAMBIAR_EMAIL_ADMIN",
                "usuario_id": usuario.id,
                "email_anterior": email_anterior,
                "email_nuevo": email_nuevo,
                "usuario_nombre": usuario.get_full_name() or email_nuevo,
                "empresa_id": usuario.empresa.id if usuario.empresa else None,
                "empresa_nombre": usuario.empresa.nombre if usuario.empresa else None,
                "superadmin_email": modificado_por.email,
                "fecha": timezone.now(),
                "detalles": {
                    "motivo": motivo
                },
                "severidad": "ALTO"
            }

            # Log crítico - cambiar email es acción de seguridad importante
            logger.critical(f"AUDIT_CAMBIAR_EMAIL_ADMIN: {audit_data}")

        except Exception as e:
            logger.error(f"Error registrando auditoría de cambio de email de admin: {str(e)}")

    def generate_audit_report(self, fecha_inicio = None, fecha_fin = None) -> Dict[str, Any]:
        """
        Generar reporte de auditoría (futuro)

        Args:
            fecha_inicio: Fecha de inicio del reporte
            fecha_fin: Fecha de fin del reporte

        Returns:
            Dict: Reporte de auditoría
        """
        # TODO: Implementar cuando se tenga modelo de auditoría en BD
        return {
            "message": "Funcionalidad de reportes pendiente de implementación",
            "suggested_implementation": "Crear modelo AuditLog en models/"
        }