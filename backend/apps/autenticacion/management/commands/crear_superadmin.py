"""
Comando de Django para crear el SuperAdministrador único del sistema GESPRECON
"""
import os
import sys
from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.db import transaction
from django.contrib.auth import get_user_model
from apps.autenticacion.models.autenticacion.rol import Rol
from getpass import getpass
import re

Usuario = get_user_model()


class Command(BaseCommand):
    help = """
    Crea el SuperAdministrador único para el sistema GESPRECON.
    
    Este comando:
    - Verifica que no exista ya un SuperAdministrador
    - Crea un usuario con rol SuperAdministrador sin empresa asociada
    - Valida que el email y contraseña cumplan los requisitos
    - Solo permite crear UN SuperAdministrador por instalación
    
    Uso:
        python manage.py crear_superadmin
        python manage.py crear_superadmin --email admin@gesprecon.system
    """
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            help='Email del SuperAdministrador (opcional, se puede ingresar interactivamente)'
        )
        parser.add_argument(
            '--no-input',
            action='store_true',
            help='No solicitar entrada interactiva. Requiere --email'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        self.stdout.write(
            self.style.SUCCESS('    GESPRECON - Creación de SuperAdministrador')
        )
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        
        try:
            # Verificar que exista el rol SUPERADMIN
            try:
                superadmin_rol = Rol.objects.get(codigo='SUPERADMIN')
            except Rol.DoesNotExist:
                raise CommandError(
                    self.style.ERROR(
                        "\n[ERROR] ERROR: No existe el rol SUPERADMIN en el sistema.\n"
                        "Ejecuta primero: python manage.py crear_roles_sistema"
                    )
                )
            
            # Verificar si ya existe un SuperAdministrador
            if Usuario.objects.filter(rol__codigo='SUPERADMIN').exists():
                raise CommandError(
                    self.style.ERROR(
                        "\n[ERROR] ERROR: Ya existe un SuperAdministrador en el sistema.\n"
                        "Solo puede haber uno por instalación.\n"
                        "Si necesitas reemplazarlo, usa el comando 'resetear_superadmin'."
                    )
                )
            
            # Obtener datos del SuperAdministrador
            if options['no_input']:
                if not options['email']:
                    raise CommandError("--email es requerido cuando se usa --no-input")
                email = options['email']
                password = os.environ.get('SUPERADMIN_PASSWORD')
                if not password:
                    raise CommandError(
                        "Variable de entorno SUPERADMIN_PASSWORD requerida con --no-input"
                    )
            else:
                email = self._get_email(options.get('email'))
                password = self._get_password()
            
            # Obtener datos personales
            first_name, last_name, telefono = self._get_personal_data(options['no_input'])
            
            # Crear el SuperAdministrador
            self._create_superadmin(email, password, first_name, last_name, telefono, superadmin_rol)
            
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING("\n\n[WARNING] Operación cancelada por el usuario.")
            )
            sys.exit(1)
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"\n[ERROR] Error inesperado: {e}")
            )
            sys.exit(1)
    
    def _get_email(self, provided_email=None):
        """Obtiene y valida el email del SuperAdministrador"""
        if provided_email:
            email = provided_email
        else:
            self.stdout.write("\n>> Configuracion del SuperAdministrador:")
            self.stdout.write("   (Usa 'superadmin@gesprecon.system' para valor por defecto)")
            
            email = input("\n> Email del SuperAdministrador: ").strip()
            if not email:
                email = "superadmin@gesprecon.system"
        
        # Validar formato de email
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise CommandError(f"[ERROR] Email invalido: {email}")
        
        # Verificar que no exista otro usuario con ese email
        if Usuario.objects.filter(email=email).exists():
            raise CommandError(f"[ERROR] Ya existe un usuario con el email: {email}")
        
        self.stdout.write(f"[OK] Email: {email}")
        return email
    
    def _get_password(self):
        """Obtiene y valida la contraseña"""
        self.stdout.write("\n>> Configuracion de contrasena:")
        self.stdout.write("   Requisitos: mínimo 8 caracteres, al menos una mayúscula,")
        self.stdout.write("   una minúscula, un número y un carácter especial.")
        
        while True:
            password = getpass("\n> Contraseña: ")
            if not password:
                self.stdout.write("[ERROR] La contraseña es obligatoria")
                continue
            
            # Validar contraseña
            if len(password) < 8:
                self.stdout.write("[ERROR] La contraseña debe tener al menos 8 caracteres")
                continue
            
            if not re.search(r'[A-Z]', password):
                self.stdout.write("[ERROR] La contraseña debe tener al menos una mayúscula")
                continue
            
            if not re.search(r'[a-z]', password):
                self.stdout.write("[ERROR] La contraseña debe tener al menos una minúscula")
                continue
            
            if not re.search(r'\d', password):
                self.stdout.write("[ERROR] La contraseña debe tener al menos un número")
                continue
            
            if not re.search(r'[!@#$%^&*(),.?\":{}|<>]', password):
                self.stdout.write("[ERROR] La contraseña debe tener al menos un carácter especial")
                continue
            
            # Confirmar contraseña
            confirm_password = getpass("> Confirmar contraseña: ")
            if password != confirm_password:
                self.stdout.write("[ERROR] Las contraseñas no coinciden")
                continue
            
            self.stdout.write("[OK] Contraseña configurada correctamente")
            return password
    
    def _get_personal_data(self, no_input=False):
        """Obtiene los datos personales del SuperAdministrador"""
        if no_input:
            return "SuperAdministrador", "Sistema", "+57-300-0000000"
        
        self.stdout.write("\n>> Datos personales:")
        
        first_name = input("> Nombres: ").strip()
        if not first_name:
            first_name = "SuperAdministrador"
        
        last_name = input("> Apellidos: ").strip()
        if not last_name:
            last_name = "Sistema"
        
        while True:
            telefono = input("> Teléfono/Celular (ej: +57-300-1234567): ").strip()
            if not telefono:
                telefono = "+57-300-0000000"
                break
            
            # Validar formato de teléfono
            if not re.match(r'^\+?[\d\s\-\(\)]{7,15}$', telefono):
                self.stdout.write("[ERROR] Formato de teléfono inválido. Use: +57-300-1234567")
                continue
            
            break
        
        return first_name, last_name, telefono
    
    def _create_superadmin(self, email, password, first_name, last_name, telefono, rol):
        """Crea el SuperAdministrador en la base de datos"""
        self.stdout.write("\n> Creando SuperAdministrador...")
        
        try:
            with transaction.atomic():
                # Crear usuario con método estándar
                superadmin = Usuario.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    telefono=telefono,
                    empresa=None,  # SuperAdmin no tiene empresa
                    rol=rol,
                    is_first_login=False,  # SuperAdmin no necesita cambiar contraseña
                    is_staff=True,  # Acceso al admin de Django
                    is_superuser=True  # Permisos de superusuario
                )
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f"\n[OK] SuperAdministrador creado exitosamente!\n"
                        f"   Email: {superadmin.email}\n"
                        f"   Nombre: {superadmin.get_full_name()}\n"
                        f"   Telefono: {superadmin.telefono}\n"
                        f"   Rol: {superadmin.rol.nombre}\n"
                        f"   Empresa: No asociado (SuperAdmin único)\n"
                    )
                )
                
                self.stdout.write(
                    self.style.WARNING(
                        "[WARNING] IMPORTANTE:\n"
                        "   - Guarda estas credenciales en un lugar seguro\n"
                        "   - Solo puede existir un SuperAdministrador\n"
                        "   - Úsalo para crear empresas y administradores desde Django Admin\n"
                        "   - El SuperAdmin tiene acceso completo a todo el sistema\n"
                    )
                )
                
                # Mostrar próximos pasos
                self.stdout.write(
                    self.style.SUCCESS(
                        "\n>> Proximos pasos:\n"
                        "   1. Inicia el servidor: python manage.py runserver\n"
                        "   2. Accede al admin: http://localhost:8000/admin/\n"
                        "   3. Crea empresas: Comun > Empresas\n"
                        "   4. Crea usuarios administrativos por empresa\n"
                        "   5. Usa comando verificar_sistema para diagnosticos\n"
                    )
                )
                
        except ValidationError as e:
            raise CommandError(f"[ERROR] Error de validación: {e}")
        except Exception as e:
            raise CommandError(f"[ERROR] Error al crear SuperAdministrador: {e}")
    
    def _get_user_confirmation(self, message):
        """Obtiene confirmación del usuario"""
        while True:
            response = input(f"{message} (s/N): ").strip().lower()
            if response in ['s', 'si', 'sí', 'y', 'yes']:
                return True
            elif response in ['n', 'no', '']:
                return False
            else:
                self.stdout.write("[ERROR] Responda 's' para sí o 'n' para no")