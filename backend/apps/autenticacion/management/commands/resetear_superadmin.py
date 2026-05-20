"""
Comando de Django para resetear la contraseña del SuperAdministrador del sistema GESPRECON
"""
import os
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model

Usuario = get_user_model()


class Command(BaseCommand):
    help = """
    Resetea la contraseña del SuperAdministrador del sistema GESPRECON.
    
    Este comando:
    - Busca el usuario SuperAdministrador existente
    - Actualiza su contraseña con la proporcionada
    
    Variables de entorno:
    - SUPERADMIN_EMAIL: Email del SuperAdministrador (opcional)
    - SUPERADMIN_PASSWORD: Nueva contraseña (requerida con --no-input)
    
    Uso:
        python manage.py resetear_superadmin
        python manage.py resetear_superadmin --no-input  (usa variables de entorno)
    """
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            help='Email del SuperAdministrador a resetear'
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Nueva contraseña para el SuperAdministrador'
        )
        parser.add_argument(
            '--no-input',
            action='store_true',
            help='No solicitar entrada interactiva. Usa variables de entorno.'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        self.stdout.write(
            self.style.SUCCESS('    GESPRECON - Reseteo de SuperAdministrador')
        )
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        
        try:
            # Buscar el SuperAdministrador
            superadmin = Usuario.objects.filter(rol__codigo='SUPERADMIN').first()
            
            if not superadmin:
                # Si no existe, intentar buscarlo por email de las variables de entorno
                email = options.get('email') or os.environ.get('SUPERADMIN_EMAIL')
                if email:
                    superadmin = Usuario.objects.filter(email=email).first()
                
                if not superadmin:
                    raise CommandError(
                        self.style.ERROR(
                            "\n[ERROR] No existe un SuperAdministrador en el sistema.\n"
                            "Ejecuta primero: python manage.py crear_superadmin"
                        )
                    )
            
            # Obtener la nueva contraseña
            if options['no_input']:
                password = options.get('password') or os.environ.get('SUPERADMIN_PASSWORD')
                if not password:
                    raise CommandError(
                        "Variable de entorno SUPERADMIN_PASSWORD o --password requerida con --no-input"
                    )
            else:
                password = options.get('password')
                if not password:
                    from getpass import getpass
                    password = getpass('Nueva contraseña: ')
                    password_confirm = getpass('Confirmar contraseña: ')
                    if password != password_confirm:
                        raise CommandError("Las contraseñas no coinciden")
            
            # Actualizar la contraseña
            superadmin.set_password(password)
            superadmin.is_active = True
            superadmin.is_staff = True
            superadmin.is_superuser = True
            superadmin.save()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n✅ Contraseña del SuperAdministrador ({superadmin.email}) reseteada correctamente."
                )
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"   El usuario puede iniciar sesión con las nuevas credenciales."
                )
            )
            
        except KeyboardInterrupt:
            self.stdout.write(
                self.style.WARNING("\n\n[WARNING] Operación cancelada por el usuario.")
            )
