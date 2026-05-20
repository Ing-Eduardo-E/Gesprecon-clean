"""
Comando consolidado para configurar datos iniciales del sistema GESPRECON.
Ejecuta en orden:
1.  Crear roles del sistema
2.  Crear permisos del sistema
3.  Cargar catálogos de nómina (bancos, tipos de novedad, festivos)
4.  Cargar catálogos presupuestales (CGN, CCPET, EICE, Contraloría)
5.  Cargar entidades de seguridad social (EPS, AFP, ARL, CCF, FondoCesantias)
6.  Cargar conceptos predefinidos de nómina
7.  Cargar parámetros anuales 2025
8.  Cargar parámetros anuales 2026
9.  Cargar catálogo de centros de costo (ADM, ACU, ALC, ASE)
10. Crear SuperAdministrador (si hay variables de entorno configuradas)
"""
import os
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.contrib.auth import get_user_model
from apps.autenticacion.models.autenticacion.rol import Rol

Usuario = get_user_model()


class Command(BaseCommand):
    help = """
    Configura datos iniciales del sistema GESPRECON.
    
    Este comando consolida la creación de:
    - Roles del sistema (SuperAdmin, Administrador, Usuario)
    - Permisos del sistema
    - Catálogos de nómina (bancos, tipos de novedad, festivos)
    - Catálogos presupuestales (CGN, CCPET, EICE, Contraloría)
    - Entidades de seguridad social (EPS, AFP, ARL, CCF, FondoCesantias)
    - Conceptos predefinidos de nómina (~60 conceptos estándar Colombia)
    - Parámetros anuales 2025 y 2026 (SMLMV, auxilio transporte, UVT, etc.)
    - Catálogo de centros de costo (ADM, ACU, ALC, ASE)
    - SuperAdministrador (opcional, usando variables de entorno)
    
    Variables de entorno para SuperAdmin automático:
    - SUPERADMIN_EMAIL: Email del SuperAdministrador
    - SUPERADMIN_PASSWORD: Contraseña del SuperAdministrador
    
    Uso:
        python manage.py setup_initial_data
    """

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS('    GESPRECON - Configuración Inicial del Sistema'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        
        # 1. Crear roles del sistema
        self.stdout.write(self.style.NOTICE('\n📋 Paso 1: Creando roles del sistema...'))
        try:
            call_command('crear_roles_sistema')
            self.stdout.write(self.style.SUCCESS('✅ Roles creados correctamente'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Roles: {str(e)}'))
        
        # 2. Crear permisos del sistema
        self.stdout.write(self.style.NOTICE('\n🔐 Paso 2: Creando permisos del sistema...'))
        try:
            call_command('crear_permisos_sistema')
            self.stdout.write(self.style.SUCCESS('✅ Permisos creados correctamente'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Permisos: {str(e)}'))

        # 3. Cargar catálogos de nómina (bancos, tipos de novedad, festivos)
        self.stdout.write(self.style.NOTICE('\n🏦 Paso 3: Cargando catálogos de nómina...'))
        try:
            call_command('cargar_datos_nomina')
            self.stdout.write(self.style.SUCCESS('✅ Catálogos de nómina cargados'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Catálogos nómina: {str(e)}'))

        # 4. Cargar catálogos presupuestales (CGN, CCPET, EICE, Contraloría)
        self.stdout.write(self.style.NOTICE('\n📊 Paso 4: Cargando catálogos presupuestales...'))
        try:
            call_command('importar_catalogos_presupuestales')
            self.stdout.write(self.style.SUCCESS('✅ Catálogos presupuestales cargados'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Catálogos presupuestales: {str(e)}'))

        # 5. Cargar entidades de seguridad social
        self.stdout.write(self.style.NOTICE('\n🏥 Paso 5: Cargando entidades de seguridad social...'))
        try:
            call_command('cargar_entidades_seguridad_social', verbosity=1)
            self.stdout.write(self.style.SUCCESS('✅ Entidades de seguridad social cargadas (EPS, AFP, ARL, CCF, FondoCesantias)'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Entidades seguridad social: {str(e)}'))

        # 6. (Eliminado) Carga de conceptos de nómina.
        # El modelo ConceptoNomina fue retirado en la migración 0059.
        # Si en el futuro se reemplaza por otro catálogo, agregar aquí la llamada al nuevo command.

        # 7. Cargar parámetros anuales 2025
        self.stdout.write(self.style.NOTICE('\n📅 Paso 7: Cargando parámetros anuales 2025...'))
        try:
            call_command('seed_parametros_anuales', anio=2025, verbosity=1)
            self.stdout.write(self.style.SUCCESS('✅ Parámetros 2025 cargados (SMLMV $1,423,500, AT $200,000)'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Parámetros 2025: {str(e)}'))

        # 8. Cargar parámetros anuales 2026
        self.stdout.write(self.style.NOTICE('\n📅 Paso 8: Cargando parámetros anuales 2026...'))
        try:
            call_command('seed_parametros_anuales', anio=2026, verbosity=1)
            self.stdout.write(self.style.SUCCESS('✅ Parámetros 2026 cargados (SMLMV $1,750,905, AT $249,095)'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Parámetros 2026: {str(e)}'))

        # 9. Cargar catálogo de centros de costo
        self.stdout.write(self.style.NOTICE('\n🏢 Paso 9: Cargando catálogo de centros de costo...'))
        try:
            call_command('crear_catalogo_centros_costo', verbosity=1)
            self.stdout.write(self.style.SUCCESS('✅ Centros de costo cargados (ADM, ACU, ALC, ASE)'))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'⚠️ Centros de costo: {str(e)}'))

        # 10. Crear SuperAdministrador si hay variables de entorno
        superadmin_email = os.environ.get('SUPERADMIN_EMAIL')
        superadmin_password = os.environ.get('SUPERADMIN_PASSWORD')
        
        if superadmin_email and superadmin_password:
            self.stdout.write(self.style.NOTICE('\n👤 Paso 10: Creando/Actualizando SuperAdministrador...'))
            try:
                # Verificar si ya existe
                superadmin_rol = Rol.objects.filter(codigo='SUPERADMIN').first()
                if superadmin_rol:
                    # Buscar por email primero, luego por rol
                    existing = Usuario.objects.filter(email=superadmin_email).first()
                    if existing:
                        # Actualizar contraseña y asegurar permisos
                        existing.set_password(superadmin_password)
                        existing.rol = superadmin_rol
                        existing.is_staff = True
                        existing.is_superuser = True
                        existing.is_active = True
                        existing.save()
                        self.stdout.write(self.style.SUCCESS(
                            f'✅ SuperAdmin actualizado: {existing.email} (contraseña reseteada)'
                        ))
                    else:
                        # Crear el SuperAdmin
                        user = Usuario.objects.create_superuser(
                            email=superadmin_email,
                            password=superadmin_password,
                            first_name='Super',
                            last_name='Administrador'
                        )
                        user.rol = superadmin_rol
                        user.save()
                        self.stdout.write(self.style.SUCCESS(
                            f'✅ SuperAdmin creado: {superadmin_email}'
                        ))
                else:
                    self.stdout.write(self.style.ERROR(
                        '❌ No existe el rol SUPERADMIN. Ejecute crear_roles_sistema primero.'
                    ))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'❌ Error creando SuperAdmin: {str(e)}'))
        else:
            self.stdout.write(self.style.NOTICE(
                '\n📝 Paso 10: SuperAdmin no configurado (variables SUPERADMIN_EMAIL y '
                'SUPERADMIN_PASSWORD no definidas)'
            ))
        
        self.stdout.write(self.style.SUCCESS('\n' + '=' * 60))
        self.stdout.write(self.style.SUCCESS('    ✅ Configuración inicial completada'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
