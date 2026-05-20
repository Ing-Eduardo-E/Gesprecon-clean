"""
Servicio para provisionamiento de Tenants
Sistema GESPRECON - Multi-Tenancy

Este servicio crea bases de datos automáticamente cuando se registra una nueva empresa.
"""
import os
import logging
import psycopg2
from typing import Optional, Dict, Any
from django.conf import settings
from django.core.management import call_command
from django.db import connections
from django.utils import timezone
from django.utils.text import slugify
import unicodedata

from apps.comun.models import Tenant, TenantStatus

logger = logging.getLogger('apps.comun.tenant')


class TenantProvisionService:
    """
    Servicio para provisionar nuevos tenants.
    
    Crea la base de datos, ejecuta migraciones y activa el tenant.
    """
    
    def __init__(self):
        self.db_config = settings.DATABASES['default']
    
    def generar_subdomain(self, nombre_empresa: str, nit: str) -> str:
        """
        Genera un subdominio único basado en el nombre de la empresa.
        
        Args:
            nombre_empresa: Nombre de la empresa
            nit: NIT de la empresa (usado como fallback)
            
        Returns:
            str: Subdominio generado (ej: 'personeria-alban')
        """
        # Normalizar: remover acentos y caracteres especiales
        nombre = unicodedata.normalize('NFKD', nombre_empresa)
        nombre = nombre.encode('ASCII', 'ignore').decode('ASCII')
        
        # Convertir a slug
        subdomain = slugify(nombre)
        
        # Si el slug es muy corto, usar parte del NIT
        if len(subdomain) < 3:
            nit_clean = nit.replace('-', '').replace('.', '')[:8]
            subdomain = f"empresa-{nit_clean}"
        
        # Truncar si es muy largo
        if len(subdomain) > 50:
            subdomain = subdomain[:50]
        
        # Verificar unicidad
        base_subdomain = subdomain
        counter = 1
        while Tenant.objects.filter(subdomain=subdomain).exists():
            subdomain = f"{base_subdomain}-{counter}"
            counter += 1
        
        return subdomain
    
    def provision_tenant(
        self,
        nombre: str,
        subdomain: str,
        email_admin: str,
        max_usuarios: int = 10,
        skip_migrate: bool = False,
        auto_activate: bool = True
    ) -> Tenant:
        """
        Provisiona un nuevo tenant completo.
        
        Args:
            nombre: Nombre comercial del tenant
            subdomain: Subdominio único
            email_admin: Email del administrador
            max_usuarios: Límite de usuarios
            skip_migrate: Si es True, no ejecuta migraciones
            auto_activate: Si es True, activa el tenant automáticamente
            
        Returns:
            Tenant: Instancia del tenant creado
            
        Raises:
            Exception: Si falla la creación
        """
        logger.info(f"Iniciando provisionamiento de tenant: {subdomain}")
        
        # 1. Crear registro de tenant
        tenant = Tenant.objects.create(
            nombre=nombre,
            subdomain=subdomain,
            email_admin=email_admin,
            max_usuarios=max_usuarios,
            estado=TenantStatus.PENDIENTE,
            db_host=self.db_config.get('HOST', 'localhost'),
            db_port=self.db_config.get('PORT', '5432')
        )
        
        db_name = tenant.db_name
        logger.info(f"Tenant creado: {tenant.nombre} -> BD: {db_name}")
        
        try:
            # 2. Crear base de datos
            self._create_database(db_name)
            
            # 3. Configurar conexión
            db_alias = f"tenant_{subdomain}"
            self._ensure_connection(tenant, db_alias)
            
            # 4. Ejecutar migraciones
            if not skip_migrate:
                self._run_migrations(db_alias)
            
            # 5. Activar si corresponde
            if auto_activate:
                tenant.estado = TenantStatus.ACTIVO
                tenant.fecha_activacion = timezone.now()
                tenant.save(update_fields=['estado', 'fecha_activacion'])
            
            logger.info(f"✅ Tenant {subdomain} provisionado exitosamente")
            return tenant
            
        except Exception as e:
            # Rollback: eliminar registro si falló
            logger.error(f"❌ Error provisionando tenant {subdomain}: {e}")
            tenant.estado = TenantStatus.SUSPENDIDO
            tenant.save(update_fields=['estado'])
            raise
    
    def _create_database(self, db_name: str) -> None:
        """Crea la base de datos PostgreSQL"""
        logger.info(f"Creando base de datos: {db_name}")
        
        conn = psycopg2.connect(
            dbname='postgres',
            user=self.db_config['USER'],
            password=self.db_config['PASSWORD'],
            host=self.db_config['HOST'],
            port=self.db_config['PORT']
        )
        conn.autocommit = True
        cursor = conn.cursor()
        
        # Verificar si ya existe
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            [db_name]
        )
        
        if cursor.fetchone():
            logger.info(f"BD '{db_name}' ya existe")
        else:
            cursor.execute(f'CREATE DATABASE "{db_name}"')
            logger.info(f"BD '{db_name}' creada")
        
        cursor.close()
        conn.close()
    
    def _ensure_connection(self, tenant: Tenant, db_alias: str) -> None:
        """Configura la conexión dinámica para el tenant"""
        if db_alias not in connections.databases:
            connections.databases[db_alias] = tenant.get_db_config()
            logger.info(f"Conexión {db_alias} configurada")
    
    def _run_migrations(self, db_alias: str) -> None:
        """Ejecuta migraciones en la BD del tenant"""
        logger.info(f"Ejecutando migraciones en {db_alias}...")
        
        # Apps de negocio que necesitan migraciones
        apps_to_migrate = [
            'comun',
            'presupuestal',
            'nomina',
            'contabilidad',
            'contratacion',
            'comercial',
            'beneficiarios',
            'deudores',
        ]
        
        for app in apps_to_migrate:
            try:
                call_command('migrate', app, database=db_alias, verbosity=0)
                logger.info(f"  ✓ {app}")
            except Exception as e:
                logger.warning(f"  ⚠ {app}: {e}")
    
    def provision_for_empresa(
        self,
        nombre_empresa: str,
        nit: str,
        email_admin: str,
        max_usuarios: int = 10
    ) -> Tenant:
        """
        Provisiona un tenant para una empresa nueva.
        
        Este método es llamado automáticamente cuando se crea una empresa
        desde el panel SuperAdmin.
        
        Args:
            nombre_empresa: Nombre de la empresa
            nit: NIT de la empresa
            email_admin: Email del administrador
            max_usuarios: Límite de usuarios
            
        Returns:
            Tenant: Tenant provisionado
        """
        subdomain = self.generar_subdomain(nombre_empresa, nit)
        
        return self.provision_tenant(
            nombre=nombre_empresa,
            subdomain=subdomain,
            email_admin=email_admin,
            max_usuarios=max_usuarios,
            skip_migrate=False,
            auto_activate=True
        )
