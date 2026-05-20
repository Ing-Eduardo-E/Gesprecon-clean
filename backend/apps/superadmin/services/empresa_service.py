"""
Servicio para gestión de empresas por SuperAdmin
Sistema GESPRECON - Funciones reutilizables
"""
import logging
from typing import Dict, List, Any, Optional
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta, datetime
from rest_framework.exceptions import ValidationError

from apps.comun.models.empresa import Empresa
from apps.comun.api.serializers.empresa_serializers import EmpresaSerializer, CrearEmpresaSerializer
from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.rol import Rol
from apps.autenticacion.services.autenticacion.notificacion_service import NotificacionService
from apps.comun.services.tenant_service import TenantProvisionService
from .audit_service import SuperAdminAuditService

# Importar casos de uso de vigencias
# TODO: Descomentar cuando se implemente el módulo de vigencias
# from apps.vigencias.application.use_cases.crear_vigencia_inicial_use_case import CrearVigenciaInicialUseCase
# from apps.vigencias.application.dto.datos_cierre_dto import CrearVigenciaInicialDTO
# from apps.vigencias.infrastructure.persistence.vigencia_repository_impl import VigenciaRepositoryImpl

logger = logging.getLogger('apps.superadmin')


class SuperAdminEmpresaService:
    """
    Servicio reutilizable para gestión de empresas por SuperAdmin
    
    Todas las operaciones incluyen:
    - Validaciones de negocio
    - Auditoría automática
    - Logging detallado
    - Manejo de errores
    """
    
    def __init__(self):
        self.audit_service = SuperAdminAuditService()
        self.tenant_service = TenantProvisionService()

    def get_all_empresas_with_stats(self, filters: Optional[Dict[str, Any]] = None, search: str = '', ordering: str = '-created_at') -> List[Dict[str, Any]]:
        """
        Obtener todas las empresas con estadísticas completas

        Args:
            filters: Filtros a aplicar (activa, tipo, departamento)
            search: Término de búsqueda (busca en nombre, NIT, email)
            ordering: Campo de ordenamiento

        Returns:
            List[Dict]: Lista de empresas con estadísticas
        """
        try:
            # Iniciar queryset
            empresas = Empresa.objects.all()

            # Aplicar filtros
            if filters:
                if 'activa' in filters:
                    empresas = empresas.filter(activa=filters['activa'])
                if 'tipo' in filters:
                    empresas = empresas.filter(tipo=filters['tipo'])
                if 'departamento' in filters:
                    empresas = empresas.filter(departamento=filters['departamento'])

            # Aplicar búsqueda (nombre, NIT, email)
            if search:
                empresas = empresas.filter(
                    Q(nombre__icontains=search) |
                    Q(nit__icontains=search) |
                    Q(email__icontains=search)
                )

            # Aplicar ordenamiento
            empresas = empresas.order_by(ordering)
            
            from django.contrib.auth import get_user_model
            User = get_user_model()
            
            empresas_data = []
            for empresa in empresas:
                # Estadísticas de usuarios
                usuarios_stats = User.objects.filter(empresa=empresa).aggregate(
                    total=Count("id"),
                    activos=Count("id", filter=Q(is_active=True)),
                    inactivos=Count("id", filter=Q(is_active=False))
                )

                # Serializar empresa
                serializer = EmpresaSerializer(empresa)
                empresa_data = dict(serializer.data)  # Convertir ReturnDict a dict

                # Agregar estadísticas
                empresa_data.update({
                    "estadisticas_usuarios": {
                        "total": usuarios_stats["total"],
                        "activos": usuarios_stats["activos"],
                        "inactivos": usuarios_stats["inactivos"]
                    },
                    "licencia": {
                        "fecha_activacion": empresa.fecha_activacion_licencia,
                        "fecha_vencimiento": empresa.fecha_vencimiento_licencia,
                        "dias_licencia": empresa.dias_licencia,
                        "licencia_vigente": empresa.licencia_vigente,
                        "dias_restantes": empresa.dias_restantes_licencia,
                        "estado": empresa.estado_licencia
                    }
                })

                empresas_data.append(empresa_data)

            # Log con información de filtros
            filter_info = []
            if filters:
                filter_info.append(f"filtros={filters}")
            if search:
                filter_info.append(f"búsqueda='{search}'")
            filter_str = f" ({', '.join(filter_info)})" if filter_info else ""

            logger.info(f"SuperAdmin consultó {len(empresas_data)} empresas{filter_str}")
            return empresas_data
            
        except Exception as e:
            logger.error(f"Error obteniendo empresas con estadísticas: {str(e)}")
            raise

    def get_empresa_details(self, empresa_id: int) -> Dict[str, Any]:
        """
        Obtener detalles completos de una empresa específica
        
        Args:
            empresa_id: ID de la empresa
            
        Returns:
            Dict: Detalles completos de la empresa
        """
        try:
            empresa = Empresa.objects.get(pk=empresa_id)
            
            # Estadísticas detalladas
            from django.contrib.auth import get_user_model
            User = get_user_model()
            
            usuarios_stats = User.objects.filter(empresa=empresa).aggregate(
                total=Count("id"),
                activos=Count("id", filter=Q(is_active=True)),
                inactivos=Count("id", filter=Q(is_active=False))
            )
            
            # Último acceso
            ultimo_acceso = User.objects.filter(
                empresa=empresa, 
                last_login__isnull=False
            ).order_by("-last_login").first()
            
            # Vigencia
            fecha_vencimiento = empresa.created_at + timedelta(days=365)
            dias_restantes = (fecha_vencimiento - timezone.now()).days
            
            # Serializar
            serializer = EmpresaSerializer(empresa)
            empresa_data = dict(serializer.data)  # Convertir ReturnDict a dict

            # Agregar estadísticas detalladas
            empresa_data.update({
                "estadisticas_detalladas": {
                    "usuarios": {
                        "total": usuarios_stats["total"],
                        "activos": usuarios_stats["activos"],
                        "inactivos": usuarios_stats["inactivos"],
                        "ultimo_acceso": ultimo_acceso.last_login if ultimo_acceso else None
                    },
                    "empresa": {
                        "fecha_registro": empresa.created_at,
                        "fecha_ultima_actualizacion": empresa.updated_at,
                        "activa": empresa.activa
                    }
                },
                "vigencia": {
                    "fecha_vencimiento": fecha_vencimiento,
                    "dias_restantes": dias_restantes,
                    "vencida": dias_restantes < 0,
                    "estado_vigencia": self._get_estado_vigencia(dias_restantes)
                }
            })
            
            logger.info(f"SuperAdmin consultó detalles de empresa {empresa.nombre}")
            return empresa_data
            
        except Empresa.DoesNotExist:
            logger.warning(f"SuperAdmin intentó acceder a empresa inexistente ID: {empresa_id}")
            raise
        except Exception as e:
            logger.error(f"Error obteniendo detalles de empresa {empresa_id}: {str(e)}")
            raise

    def create_empresa(self, data: Dict[str, Any], created_by: Any) -> Dict[str, Any]:
        """
        Crear nueva empresa con validaciones de negocio
        Opcionalmente crea el usuario administrador de la empresa

        Args:
            data: Datos de la empresa. Puede incluir:
                - admin_first_name: Nombre del administrador (opcional)
                - admin_last_name: Apellido del administrador (opcional)
                - admin_email: Email del administrador (opcional)
                - admin_password: Contraseña del administrador (opcional)
            created_by: Usuario que crea (SuperAdmin)

        Returns:
            Dict: Datos de la empresa creada y del admin si fue creado
        """
        try:
            # Convertir QueryDict a dict normal si es necesario
            # QueryDict almacena valores como listas, necesitamos valores simples
            from django.http import QueryDict
            import json
            
            if isinstance(data, QueryDict):
                # Convertir QueryDict a dict con valores simples
                data = {key: data.get(key) for key in data.keys()}
                logger.info(f"✅ QueryDict convertido a dict normal")
            
            # Parsear campos JSON si vienen como strings (desde FormData)
            if 'servicios' in data and isinstance(data['servicios'], str):
                try:
                    data['servicios'] = json.loads(data['servicios'])
                    logger.info(f"✅ Campo 'servicios' parseado de JSON: {data['servicios']}")
                except json.JSONDecodeError:
                    logger.warning(f"⚠️  No se pudo parsear 'servicios' como JSON: {data['servicios']}")
            
            # Convertir booleanos que vienen como strings
            if 'crear_vigencia_inicial' in data and isinstance(data['crear_vigencia_inicial'], str):
                data['crear_vigencia_inicial'] = data['crear_vigencia_inicial'].lower() == 'true'
            
            # Convertir números que vienen como strings
            if 'anio_vigencia_inicial' in data and isinstance(data['anio_vigencia_inicial'], str):
                data['anio_vigencia_inicial'] = int(data['anio_vigencia_inicial'])
            
            # DEBUG: Ver qué datos llegan al backend
            logger.info(f"📥 Datos recibidos en create_empresa (tipo: {type(data)})")
            if 'nit' in data:
                logger.info(f"📥 NIT recibido: '{data['nit']}' (tipo: {type(data.get('nit'))})")
            else:
                logger.warning("⚠️  NIT NO ESTÁ EN data")
            
            # Extraer datos del admin si existen
            admin_data = None
            if all(key in data for key in ['admin_first_name', 'admin_last_name', 'admin_email']):
                admin_data = {
                    'first_name': data.pop('admin_first_name'),
                    'last_name': data.pop('admin_last_name'),
                    'email': data.pop('admin_email'),
                }

            # Remover campos que no están en el modelo Empresa
            # El campo 'sector' viene del frontend pero no existe en el modelo (por ahora)
            data.pop('sector', None)

            # Remover campos de vigencia inicial si existen (se procesan después)
            crear_vigencia = data.pop('crear_vigencia_inicial', False)
            anio_vigencia = data.pop('anio_vigencia_inicial', None)

            # Verificar que el email del admin no exista si se proporcionó
            if admin_data:
                from django.contrib.auth import get_user_model
                User = get_user_model()
                if User.objects.filter(email=admin_data['email']).exists():
                    raise ValidationError(f"Ya existe un usuario con el email {admin_data['email']}")

            # Crear empresa usando CrearEmpresaSerializer (permite escribir nit, tipo, nuid, nups)
            serializer = CrearEmpresaSerializer(data=data)
            serializer.is_valid(raise_exception=True)

            empresa = serializer.save()
            assert isinstance(empresa, Empresa)  # Type assertion para Pylance

            # Asignar licencia automática de 1 año
            ahora = timezone.now()
            empresa.fecha_activacion_licencia = ahora
            empresa.dias_licencia = 365
            empresa.fecha_vencimiento_licencia = ahora + timedelta(days=365)
            empresa.save(update_fields=['fecha_activacion_licencia', 'dias_licencia', 'fecha_vencimiento_licencia'])
            
            # Refrescar para obtener valores actualizados
            empresa.refresh_from_db()
            
            logger.info(
                f"✅ Licencia asignada a empresa {empresa.nombre}: "
                f"Activación={empresa.fecha_activacion_licencia}, "
                f"Vencimiento={empresa.fecha_vencimiento_licencia}, "
                f"Días={empresa.dias_licencia}"
            )

            # === PROVISIONAMIENTO DE TENANT (Multi-Tenancy) ===
            tenant_result = None
            try:
                tenant = self.tenant_service.provision_for_empresa(
                    nombre_empresa=empresa.nombre,
                    nit=empresa.nit,
                    email_admin=empresa.email or data.get('admin_email', ''),
                    max_usuarios=10
                )
                tenant_result = {
                    'id': tenant.id,
                    'subdomain': tenant.subdomain,
                    'db_name': tenant.db_name,
                    'estado': tenant.estado,
                    'provisioned': True
                }
                logger.info(f"✅ Tenant provisionado: {tenant.subdomain} -> {tenant.db_name}")
            except Exception as tenant_error:
                logger.error(f"⚠️ Error provisionando tenant para {empresa.nombre}: {tenant_error}")
                tenant_result = {
                    'provisioned': False,
                    'error': str(tenant_error),
                    'message': 'La empresa fue creada pero el tenant debe ser provisionado manualmente'
                }

            # Crear usuario admin si se proporcionaron los datos
            admin_result = None
            if admin_data:
                admin_result = self._create_empresa_admin(empresa, admin_data, created_by)

            # TODO: Crear vigencia inicial automáticamente (deshabilitado hasta implementar módulo vigencias)
            # vigencia_creada = None
            # vigencia_creada_dto = None
            # anio_vigencia_inicial = anio_vigencia if anio_vigencia else timezone.now().year

            # Log ANTES de intentar crear vigencia
            logger.info(
                f"⏭️ Creación de vigencia inicial omitida (módulo vigencias no implementado) "
                f"para empresa {empresa.nombre} (ID: {empresa.id})"
            )

            # try:
            #     # Crear DTO para vigencia inicial
            #     vigencia_dto = CrearVigenciaInicialDTO(
            #         empresa_id=empresa.id,
            #         anio=anio_vigencia_inicial,
            #         tipo_periodo='TRIMESTRAL'  # Por defecto trimestral
            #     )

            #     # Ejecutar caso de uso
            #     repository = VigenciaRepositoryImpl()
            #     use_case = CrearVigenciaInicialUseCase(repository)
            #     vigencia_creada_dto = use_case.execute(vigencia_dto)

            #     logger.info(
            #         f"✅ Vigencia inicial {anio_vigencia_inicial} creada exitosamente "
            #         f"para empresa {empresa.nombre} (ID: {empresa.id}, Vigencia ID: {vigencia_creada_dto.id})"
            #     )

            # except Exception as e:
            #     # No fallar la creación de empresa si falla la vigencia
            #     # Solo logear el error completo y continuar
            #     import traceback
            #     logger.error(
            #         f"⚠️ ERROR CRÍTICO al crear vigencia inicial para empresa {empresa.nombre} "
            #         f"(ID: {empresa.id}, Año: {anio_vigencia_inicial})"
            #     )
            #     logger.error(f"Tipo de error: {type(e).__name__}")
            #     logger.error(f"Mensaje de error: {str(e)}")
            #     logger.error(f"Traceback completo:\n{traceback.format_exc()}")

            # Auditoría
            self.audit_service.log_empresa_creation(empresa, created_by)

            # Log
            logger.info(f"SuperAdmin {created_by.email} creó empresa {empresa.nombre} con licencia de 1 año")
            if admin_result:
                admin_user = admin_result['usuario']
                logger.info(f"Se creó usuario administrador {admin_user.email} para empresa {empresa.nombre}")

            # Preparar respuesta
            response_data = dict(EmpresaSerializer(empresa).data)  # Convertir a dict
            if admin_result:
                admin_user = admin_result['usuario']
                email_result = admin_result['email_result']
                response_data['admin_created'] = {
                    'id': admin_user.id,
                    'email': admin_user.email,
                    'full_name': admin_user.get_full_name(),
                    'email_sent': email_result['success'],
                    'email_message': email_result['message']
                }

            # Verificar vigencia en BD (diagnóstico)
            from apps.comun.models import VigenciaFiscal
            vigencias_en_bd = VigenciaFiscal.objects.filter(empresa_id=empresa.id)
            vigencia_abierta_en_bd = vigencias_en_bd.filter(estado='ABIERTA').first()

            logger.info(
                f"📊 Diagnóstico vigencias para empresa {empresa.nombre} (ID: {empresa.id}): "
                f"Total en BD={vigencias_en_bd.count()}, "
                f"Abierta en BD={'Sí (ID: ' + str(vigencia_abierta_en_bd.id) + ')' if vigencia_abierta_en_bd else 'No'}"
            )

            # Agregar info de vigencia creada con diagnóstico completo
            if vigencia_creada_dto:
                response_data['vigencia_inicial'] = {
                    'id': vigencia_creada_dto.id,
                    'anio': vigencia_creada_dto.anio,
                    'estado': vigencia_creada_dto.estado,
                    'tipo_periodo': vigencia_creada_dto.tipo_periodo,
                    'es_actual': vigencia_creada_dto.es_actual,
                    'creada': True,
                    'verificada_en_bd': vigencia_abierta_en_bd is not None,
                    'total_vigencias_en_bd': vigencias_en_bd.count()
                }
                logger.info(f"✅ Vigencia incluida en respuesta: ID={vigencia_creada_dto.id}, es_actual={vigencia_creada_dto.es_actual}")
            else:
                response_data['vigencia_inicial'] = {
                    'creada': False,
                    'mensaje': 'No se pudo crear la vigencia inicial. Créala manualmente desde el módulo de Vigencias.',
                    'total_vigencias_en_bd': vigencias_en_bd.count(),
                    'vigencia_abierta_encontrada': vigencia_abierta_en_bd is not None
                }
                logger.warning(
                    f"⚠️ Vigencia NO creada pero hay {vigencias_en_bd.count()} vigencias en BD. "
                    f"¿Existe ABIERTA? {'Sí' if vigencia_abierta_en_bd else 'No'}"
                )

            # Agregar info de tenant provisionado
            if tenant_result:
                response_data['tenant'] = tenant_result

            return response_data

        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error creando empresa: {str(e)}")
            raise ValidationError(f"Error interno al crear empresa: {str(e)}")

    def _create_empresa_admin(self, empresa: Empresa, admin_data: Dict[str, Any], created_by: Any) -> Dict[str, Any]:
        """
        Crear usuario administrador para una empresa y enviar notificación por email

        Args:
            empresa: Instancia de Empresa
            admin_data: Datos del administrador (first_name, last_name, email, password)
            created_by: Usuario que crea (SuperAdmin)

        Returns:
            Dict con datos del usuario creado y resultado del envío de email
        """
        # Obtener el rol ADMIN_GENERAL
        try:
            admin_rol = Rol.objects.get(codigo='ADMIN_GENERAL')
        except Rol.DoesNotExist:
            raise ValidationError("El rol ADMIN_GENERAL no existe en el sistema. Ejecute 'python manage.py crear_roles_sistema'")

        # Generar contraseña temporal segura
        password_temporal = NotificacionService.generar_password_temporal()

        # Crear usuario administrador
        # El CustomUserManager.create_user() no requiere username ya que Usuario.username = None
        admin_user = Usuario.objects.create_user(  # type: ignore[call-arg]
            email=admin_data['email'],
            password=password_temporal,  # Usar contraseña temporal generada
            first_name=admin_data['first_name'],
            last_name=admin_data['last_name'],
            empresa=empresa,
            rol=admin_rol,
            created_by=created_by,
            is_active=True,
            is_first_login=True  # Forzar cambio de contraseña en primer login
        )

        logger.info(f"Usuario administrador {admin_user.email} creado para empresa {empresa.nombre}")

        # Enviar notificación por email con credenciales
        email_result = NotificacionService.enviar_notificacion_usuario_creado(
            usuario=admin_user,
            password_temporal=password_temporal,
            admin_creador=created_by
        )

        if email_result['success']:
            logger.info(f"✅ Email de bienvenida enviado exitosamente a {admin_user.email}")
        else:
            logger.error(f"❌ Error enviando email de bienvenida a {admin_user.email}: {email_result['message']}")

        return {
            'usuario': admin_user,
            'email_result': email_result,
            'password_temporal': password_temporal
        }

    def update_empresa(self, empresa_id: int, data: Dict[str, Any],
                      updated_by: Any, partial: bool = True) -> Dict[str, Any]:
        """
        Actualizar empresa existente
        
        Args:
            empresa_id: ID de la empresa
            data: Datos a actualizar
            updated_by: Usuario que actualiza
            partial: Si es actualización parcial
            
        Returns:
            Dict: Datos de la empresa actualizada
        """
        try:
            # Convertir QueryDict a dict normal si es necesario
            from django.http import QueryDict
            import json
            
            if isinstance(data, QueryDict):
                data = {key: data.get(key) for key in data.keys()}
                logger.info(f"✅ QueryDict convertido a dict normal en update")
            
            # Parsear campos JSON si vienen como strings (desde FormData)
            if 'servicios' in data and isinstance(data['servicios'], str):
                try:
                    data['servicios'] = json.loads(data['servicios'])
                    logger.info(f"✅ Campo 'servicios' parseado de JSON en update: {data['servicios']}")
                except json.JSONDecodeError:
                    logger.warning(f"⚠️  No se pudo parsear 'servicios' como JSON: {data['servicios']}")
            
            empresa = Empresa.objects.get(pk=empresa_id)
            
            # Validar cambios críticos
            if 'nit' in data and data['nit'] != empresa.nit:
                if Empresa.objects.filter(nit=data['nit']).exclude(pk=empresa_id).exists():
                    raise ValidationError(f"Ya existe una empresa con NIT {data['nit']}")
            
            # Actualizar
            serializer = EmpresaSerializer(empresa, data=data, partial=partial)
            serializer.is_valid(raise_exception=True)

            empresa_actualizada = serializer.save()
            assert isinstance(empresa_actualizada, Empresa)  # Type assertion para Pylance

            # Auditoría
            self.audit_service.log_empresa_update(empresa_actualizada, updated_by, data)

            # Log
            logger.info(f"SuperAdmin {updated_by.email} actualizó empresa {empresa_actualizada.nombre}")

            return dict(EmpresaSerializer(empresa_actualizada).data)  # Convertir a dict
                
        except Empresa.DoesNotExist:
            raise
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error actualizando empresa {empresa_id}: {str(e)}")
            raise ValidationError(f"Error interno al actualizar empresa: {str(e)}")

    def activate_empresa(self, empresa_id: int, motivo: Optional[str] = None,
                        vigencia_dias: int = 365, activated_by: Optional[Any] = None) -> Dict[str, Any]:
        """
        Activar empresa y extender vigencia
        
        Args:
            empresa_id: ID de la empresa
            motivo: Motivo de activación
            vigencia_dias: Días de vigencia a otorgar
            activated_by: Usuario que activa
            
        Returns:
            Dict: Resultado de la activación
        """
        try:
            empresa = Empresa.objects.get(pk=empresa_id)
            
            # Validar que no esté ya activa
            estado_anterior = empresa.activa
            
            # Activar
            empresa.activa = True
            empresa.save()
            
            # Calcular nueva fecha de vencimiento
            nueva_vigencia = timezone.now() + timedelta(days=vigencia_dias)
            
            # Auditoría
            self.audit_service.log_empresa_activation(
                empresa, activated_by, motivo, vigencia_dias
            )
            
            # Log
            if activated_by:
                logger.info(f"SuperAdmin {activated_by.email} activó empresa {empresa.nombre}")

            return {
                "empresa_id": empresa.id,
                "nombre": empresa.nombre,
                "activa": True,
                "estado_anterior": estado_anterior,
                "motivo": motivo,
                "vigencia_otorgada_dias": vigencia_dias,
                "fecha_vencimiento_estimada": nueva_vigencia,
                "activada_por": activated_by.email if activated_by else None,
                "fecha_activacion": timezone.now()
            }
            
        except Empresa.DoesNotExist:
            raise
        except Exception as e:
            logger.error(f"Error activando empresa {empresa_id}: {str(e)}")
            raise

    def deactivate_empresa(self, empresa_id: int, motivo: str,
                          deactivated_by: Optional[Any] = None) -> Dict[str, Any]:
        """
        Desactivar empresa con auditoría completa
        
        Args:
            empresa_id: ID de la empresa
            motivo: Motivo obligatorio de desactivación
            deactivated_by: Usuario que desactiva
            
        Returns:
            Dict: Resultado de la desactivación
        """
        try:
            empresa = Empresa.objects.get(pk=empresa_id)
            
            estado_anterior = empresa.activa
            
            # Desactivar
            empresa.activa = False
            empresa.save()
            
            # Auditoría completa
            self.audit_service.log_empresa_deactivation(
                empresa, deactivated_by, motivo
            )
            
            # Log crítico
            if deactivated_by:
                logger.warning(f"SuperAdmin {deactivated_by.email} desactivó empresa {empresa.nombre} - Motivo: {motivo}")

            return {
                "empresa_id": empresa.id,
                "nombre": empresa.nombre,
                "activa": False,
                "estado_anterior": estado_anterior,
                "motivo": motivo,
                "desactivada_por": deactivated_by.email if deactivated_by else None,
                "fecha_desactivacion": timezone.now()
            }
            
        except Empresa.DoesNotExist:
            raise
        except Exception as e:
            logger.error(f"Error desactivando empresa {empresa_id}: {str(e)}")
            raise

    def get_system_statistics(self) -> Dict[str, Any]:
        """
        Obtener estadísticas generales del sistema
        
        Returns:
            Dict: Estadísticas completas
        """
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            
            # Estadísticas de empresas
            empresas_stats = Empresa.objects.aggregate(
                total=Count("id"),
                activas=Count("id", filter=Q(activa=True)),
                inactivas=Count("id", filter=Q(activa=False))
            )
            
            # Estadísticas de usuarios
            usuarios_stats = User.objects.aggregate(
                total=Count("id"),
                activos=Count("id", filter=Q(is_active=True)),
                inactivos=Count("id", filter=Q(is_active=False))
            )
            
            # Empresas por tipo
            empresas_por_tipo = Empresa.objects.values('tipo').annotate(
                count=Count('id')
            ).order_by('tipo')
            
            # Estadísticas de licencias
            ahora = timezone.now()
            fecha_limite_30d = ahora + timedelta(days=30)

            licencias_vigentes = Empresa.objects.filter(
                activa=True,
                fecha_vencimiento_licencia__gt=ahora
            ).count()

            licencias_por_vencer_30d = Empresa.objects.filter(
                activa=True,
                fecha_vencimiento_licencia__gt=ahora,
                fecha_vencimiento_licencia__lte=fecha_limite_30d
            ).count()

            licencias_vencidas = Empresa.objects.filter(
                activa=True,
                fecha_vencimiento_licencia__lte=ahora
            ).count()

            return {
                "empresas": empresas_stats,
                "usuarios": usuarios_stats,
                "empresas_por_tipo": {
                    item['tipo']: item['count'] for item in empresas_por_tipo
                },
                "licencias": {
                    "vigentes": licencias_vigentes,
                    "por_vencer_30d": licencias_por_vencer_30d,
                    "vencidas": licencias_vencidas
                },
                "fecha_consulta": timezone.now(),
                "sistema_activo": True
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas del sistema: {str(e)}")
            raise

    def get_vencimientos(self, dias_anticipacion: int = 30) -> Dict[str, Any]:
        """
        Obtener empresas próximas a vencer o vencidas
        
        Args:
            dias_anticipacion: Días de anticipación para alertas
            
        Returns:
            Dict: Información de vencimientos
        """
        try:
            ahora = timezone.now()
            fecha_limite = ahora - timedelta(days=365 - dias_anticipacion)
            fecha_vencidas = ahora - timedelta(days=365)
            
            # Empresas por vencer
            empresas_por_vencer = Empresa.objects.filter(
                created_at__lte=fecha_limite,
                created_at__gt=fecha_vencidas,
                activa=True
            ).order_by('created_at')
            
            # Empresas vencidas
            empresas_vencidas = Empresa.objects.filter(
                created_at__lte=fecha_vencidas,
                activa=True
            ).order_by('created_at')
            
            # Serializar datos
            por_vencer_data = []
            for empresa in empresas_por_vencer:
                dias_restantes = (empresa.created_at + timedelta(days=365) - ahora).days
                empresa_dict = dict(EmpresaSerializer(empresa).data)  # Convertir a dict
                empresa_dict.update({
                    "dias_restantes": dias_restantes,
                    "fecha_vencimiento": empresa.created_at + timedelta(days=365)
                })
                por_vencer_data.append(empresa_dict)

            vencidas_data = []
            for empresa in empresas_vencidas:
                dias_vencida = (ahora - (empresa.created_at + timedelta(days=365))).days
                empresa_dict = dict(EmpresaSerializer(empresa).data)  # Convertir a dict
                empresa_dict.update({
                    "dias_vencida": dias_vencida,
                    "fecha_vencimiento": empresa.created_at + timedelta(days=365)
                })
                vencidas_data.append(empresa_dict)
            
            return {
                "resumen": {
                    "total_por_vencer": len(por_vencer_data),
                    "total_vencidas": len(vencidas_data),
                    "dias_anticipacion": dias_anticipacion
                },
                "empresas_por_vencer": por_vencer_data,
                "empresas_vencidas": vencidas_data,
                "fecha_consulta": ahora
            }
            
        except Exception as e:
            logger.error(f"Error obteniendo vencimientos: {str(e)}")
            raise

    # Funciones auxiliares reutilizables
    
    def _validate_empresa_data(self, data: Dict[str, Any]) -> None:
        """Validar datos de empresa"""
        required_fields = ['nombre', 'nit', 'tipo']
        for field in required_fields:
            if not data.get(field):
                raise ValidationError(f"El campo {field} es obligatorio")
        
        # Validar tipo
        if data.get('tipo') not in ['PUBLICA', 'EICE']:
            raise ValidationError("El tipo debe ser PUBLICA o EICE")
        
        # Validar NIT (solo números)
        nit = str(data.get('nit', '')).replace('.', '').replace('-', '')
        if not nit.isdigit():
            raise ValidationError("El NIT debe contener solo números")

    def _get_estado_vigencia(self, dias_restantes: int) -> str:
        """Obtener estado legible de vigencia"""
        if dias_restantes < 0:
            return "VENCIDA"
        elif dias_restantes <= 7:
            return "CRITICA"
        elif dias_restantes <= 30:
            return "POR_VENCER"
        else:
            return "VIGENTE"

    def gestionar_licencia(self, empresa_id: int, dias_licencia: int,
                          fecha_inicio: Optional[timezone.datetime] = None,
                          motivo: Optional[str] = None,
                          gestionado_por: Optional[Any] = None) -> Dict[str, Any]:
        """
        Gestionar licencia de empresa (período de prueba o estándar)

        Args:
            empresa_id: ID de la empresa
            dias_licencia: Días de licencia (7, 30, 90, 180, 365, personalizado)
            fecha_inicio: Fecha inicio (opcional, default: ahora)
            motivo: Motivo de la gestión (opcional)
            gestionado_por: Usuario que gestiona (SuperAdmin)

        Returns:
            Dict: Resultado con datos de licencia actualizada
        """
        try:
            empresa = Empresa.objects.get(pk=empresa_id)

            # Validar días de licencia
            if dias_licencia < 1:
                raise ValidationError("Los días de licencia deben ser al menos 1")

            # Establecer fecha de inicio
            if fecha_inicio is None:
                fecha_inicio = timezone.now()

            # Calcular fecha de vencimiento
            fecha_vencimiento = fecha_inicio + timedelta(days=dias_licencia)

            # Estado anterior para auditoría
            estado_anterior = {
                'dias_licencia': empresa.dias_licencia,
                'fecha_activacion': empresa.fecha_activacion_licencia,
                'fecha_vencimiento': empresa.fecha_vencimiento_licencia
            }

            # Actualizar licencia
            empresa.fecha_activacion_licencia = fecha_inicio
            empresa.dias_licencia = dias_licencia
            empresa.fecha_vencimiento_licencia = fecha_vencimiento
            empresa.save()

            # Auditoría
            self.audit_service.log_licencia_management(
                empresa, dias_licencia, gestionado_por, motivo
            )

            # Log
            if gestionado_por:
                logger.info(
                    f"SuperAdmin {gestionado_por.email} gestionó licencia de empresa "
                    f"{empresa.nombre}: {dias_licencia} días (vence: {fecha_vencimiento.strftime('%Y-%m-%d')})"
                )
                if motivo:
                    logger.info(f"Motivo: {motivo}")

            return {
                "empresa_id": empresa.id,
                "nombre": empresa.nombre,
                "dias_licencia": dias_licencia,
                "fecha_activacion_licencia": fecha_inicio,
                "fecha_vencimiento_licencia": fecha_vencimiento,
                "licencia_vigente": empresa.licencia_vigente,
                "dias_restantes": empresa.dias_restantes_licencia,
                "estado_licencia": empresa.estado_licencia,
                "estado_anterior": estado_anterior,
                "motivo": motivo,
                "gestionado_por": gestionado_por.email if gestionado_por else None,
                "fecha_gestion": timezone.now()
            }

        except Empresa.DoesNotExist:
            logger.warning(f"SuperAdmin intentó gestionar licencia de empresa inexistente ID: {empresa_id}")
            raise
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Error gestionando licencia de empresa {empresa_id}: {str(e)}")
            raise ValidationError(f"Error interno al gestionar licencia: {str(e)}")