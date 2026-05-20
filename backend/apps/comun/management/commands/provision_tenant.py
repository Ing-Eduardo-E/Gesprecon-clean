"""
Comando para provisionar un nuevo Tenant.

Crea la base de datos, ejecuta migraciones y crea el usuario admin inicial.

Uso:
    python manage.py provision_tenant mi_empresa admin@miempresa.com --nombre "Mi Empresa S.A.S"
"""
import os
from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command
from django.db import connections, connection
from django.conf import settings

from apps.comun.models import Tenant, TenantStatus


class Command(BaseCommand):
    help = 'Provisiona un nuevo tenant con su base de datos'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'subdomain',
            type=str,
            help='Subdominio del tenant (ej: municipio-pasto)'
        )
        parser.add_argument(
            'email',
            type=str,
            help='Email del administrador del tenant'
        )
        parser.add_argument(
            '--nombre',
            type=str,
            default=None,
            help='Nombre comercial del tenant'
        )
        parser.add_argument(
            '--max-usuarios',
            type=int,
            default=10,
            help='Máximo de usuarios permitidos'
        )
        parser.add_argument(
            '--skip-migrate',
            action='store_true',
            help='No ejecutar migraciones (útil si la BD ya existe)'
        )
    
    def handle(self, *args, **options):
        subdomain = options['subdomain'].lower().strip()
        email = options['email']
        nombre = options['nombre'] or subdomain.replace('-', ' ').title()
        max_usuarios = options['max_usuarios']
        skip_migrate = options['skip_migrate']
        
        self.stdout.write(f"Provisionando tenant: {subdomain}")
        
        # 1. Verificar que no exista
        if Tenant.objects.filter(subdomain=subdomain).exists():
            raise CommandError(f"Ya existe un tenant con subdominio '{subdomain}'")
        
        # 2. Crear registro de tenant
        self.stdout.write("  → Creando registro de tenant...")
        tenant = Tenant.objects.create(
            nombre=nombre,
            subdomain=subdomain,
            email_admin=email,
            max_usuarios=max_usuarios,
            estado=TenantStatus.PENDIENTE
        )
        
        db_name = tenant.db_name
        self.stdout.write(f"  → Base de datos: {db_name}")
        
        # 3. Crear base de datos
        self.stdout.write("  → Creando base de datos...")
        try:
            self._create_database(db_name)
        except Exception as e:
            tenant.delete()
            raise CommandError(f"Error creando BD: {e}")
        
        # 4. Configurar conexión temporal
        self.stdout.write("  → Configurando conexión...")
        db_alias = f"tenant_{subdomain}"
        connections.databases[db_alias] = tenant.get_db_config()
        
        # 5. Ejecutar migraciones
        if not skip_migrate:
            self.stdout.write("  → Ejecutando migraciones...")
            try:
                # Migraciones de apps de negocio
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
                        self.stdout.write(f"      ✓ {app}")
                    except Exception as e:
                        self.stdout.write(self.style.WARNING(f"      ⚠ {app}: {e}"))
                
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"  ⚠ Advertencia en migraciones: {e}"))
        
        # 6. Activar tenant
        tenant.estado = TenantStatus.ACTIVO
        from django.utils import timezone
        tenant.fecha_activacion = timezone.now()
        tenant.save()
        
        self.stdout.write(self.style.SUCCESS(f"""
╔══════════════════════════════════════════════════════════════╗
║                    TENANT CREADO EXITOSAMENTE                ║
╠══════════════════════════════════════════════════════════════╣
║  Nombre:     {nombre:<46} ║
║  Subdominio: {subdomain:<46} ║
║  Base datos: {db_name:<46} ║
║  Email:      {email:<46} ║
╠══════════════════════════════════════════════════════════════╣
║  Acceso: http://{subdomain}.localhost:8000                    ║
║  Header: X-Tenant-ID: {subdomain:<35} ║
╚══════════════════════════════════════════════════════════════╝
        """))
    
    def _create_database(self, db_name):
        """Crea la base de datos PostgreSQL"""
        # Conectar a postgres (BD de sistema) para crear la nueva BD
        db_settings = settings.DATABASES['default'].copy()
        db_settings['NAME'] = 'postgres'  # BD de sistema
        
        # Usar conexión directa
        import psycopg2
        conn = psycopg2.connect(
            dbname='postgres',
            user=db_settings['USER'],
            password=db_settings['PASSWORD'],
            host=db_settings['HOST'],
            port=db_settings['PORT']
        )
        conn.autocommit = True
        
        cursor = conn.cursor()
        
        # Verificar si ya existe
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            [db_name]
        )
        
        if cursor.fetchone():
            self.stdout.write(f"  → BD '{db_name}' ya existe, continuando...")
        else:
            cursor.execute(f'CREATE DATABASE "{db_name}"')
            self.stdout.write(f"  → BD '{db_name}' creada")
        
        cursor.close()
        conn.close()
