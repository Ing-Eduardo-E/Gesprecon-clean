"""
Comando para crear los roles predefinidos del sistema GESPRECON
Jerarquía simplificada para flexibilidad con permisos granulares
"""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from apps.autenticacion.models.autenticacion.rol import Rol


class Command(BaseCommand):
    help = """
    Crea los roles predefinidos del sistema GESPRECON.

    Estructura jerárquica simplificada:
    - SuperAdministrador (nivel 1): Administrador único del sistema
    - Administrador General (nivel 2): Administrador de empresa
    - Usuario (nivel 3): Usuario operativo con permisos asignables

    Los permisos se asignan directamente a usuarios según necesidades.
    Esto permite máxima flexibilidad para empresas de cualquier tamaño.

    Este comando es idempotente - puede ejecutarse múltiples veces sin problemas.
    """

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Resetea todos los roles del sistema antes de crearlos'
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        self.stdout.write(
            self.style.SUCCESS('    GESPRECON - Creación de Roles del Sistema')
        )
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )

        if options['reset']:
            self._reset_roles()

        self._crear_roles_sistema()

        # Mostrar resumen
        self._mostrar_resumen()

    def _reset_roles(self):
        """Elimina todos los roles del sistema (excepto los que tienen usuarios)"""
        self.stdout.write("\n[RESET] Reseteando roles del sistema...")

        # Verificar roles con usuarios
        roles_con_usuarios = Rol.objects.filter(usuarios__isnull=False).distinct()
        if roles_con_usuarios.exists():
            self.stdout.write(
                self.style.WARNING(
                    f"[WARNING] Encontrados {roles_con_usuarios.count()} roles con usuarios asignados."
                )
            )
            for rol in roles_con_usuarios:
                count = rol.usuarios.count()
                self.stdout.write(f"   - {rol.nombre}: {count} usuarios")

            if not self._confirmar("¿Continuar con el reset? (los roles con usuarios no se eliminarán)"):
                self.stdout.write("Operación cancelada.")
                return

        # Eliminar roles sin usuarios
        roles_sin_usuarios = Rol.objects.filter(usuarios__isnull=True)
        count = roles_sin_usuarios.count()
        roles_sin_usuarios.delete()

        self.stdout.write(
            self.style.SUCCESS(f"[OK] {count} roles sin usuarios eliminados.")
        )

    def _crear_roles_sistema(self):
        """Crea todos los roles predefinidos del sistema"""
        self.stdout.write("\n>> Creando estructura de roles...")

        # Definición completa de roles
        roles_data = self._get_roles_definition()

        with transaction.atomic():
            # Crear roles por nivel jerárquico
            for nivel in sorted(roles_data.keys()):
                self.stdout.write(f"\n>> Creando roles de Nivel {nivel}:")

                for rol_data in roles_data[nivel]:
                    rol, created = self._crear_o_actualizar_rol(rol_data)

                    status = "[CREADO]" if created else "[ACTUALIZADO]"
                    self.stdout.write(f"   {status}: {rol.nombre}")

    def _get_roles_definition(self):
        """Retorna la definición simplificada de roles"""
        return {
            1: [  # SuperAdministrador
                {
                    'codigo': 'SUPERADMIN',
                    'nombre': 'SuperAdministrador',
                    'descripcion': 'Administrador único del sistema con acceso total',
                    'nivel_jerarquico': 1,
                    'rol_padre_codigo': None,
                    'es_sistema': True,
                }
            ],
            2: [  # Administrador General
                {
                    'codigo': 'ADMIN_GENERAL',
                    'nombre': 'Administrador General',
                    'descripcion': 'Administrador general de la empresa con acceso completo',
                    'nivel_jerarquico': 2,
                    'rol_padre_codigo': 'SUPERADMIN',
                    'es_sistema': True,
                }
            ],
            3: [  # Usuario Operativo
                {
                    'codigo': 'USUARIO',
                    'nombre': 'Usuario',
                    'descripcion': 'Usuario operativo con permisos configurables según necesidades',
                    'nivel_jerarquico': 3,
                    'rol_padre_codigo': 'ADMIN_GENERAL',
                    'es_sistema': True,
                }
            ]
        }

    def _crear_o_actualizar_rol(self, rol_data):
        """Crea o actualiza un rol específico"""
        # Buscar rol padre si existe
        rol_padre = None
        if rol_data['rol_padre_codigo']:
            try:
                rol_padre = Rol.objects.get(codigo=rol_data['rol_padre_codigo'])
            except Rol.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f"[WARNING] Rol padre no encontrado: {rol_data['rol_padre_codigo']}")
                )

        # Crear o actualizar rol
        rol, created = Rol.objects.update_or_create(
            codigo=rol_data['codigo'],
            defaults={
                'nombre': rol_data['nombre'],
                'descripcion': rol_data['descripcion'],
                'nivel_jerarquico': rol_data['nivel_jerarquico'],
                'rol_padre': rol_padre,
                'es_sistema': rol_data['es_sistema'],
                'activo': True
            }
        )

        return rol, created

    def _mostrar_resumen(self):
        """Muestra resumen de roles creados"""
        self.stdout.write("\n" + "=" * 60)
        self.stdout.write("\n>> RESUMEN DEL SISTEMA DE ROLES:\n")

        total_roles = Rol.objects.count()
        roles_sistema = Rol.objects.filter(es_sistema=True).count()

        self.stdout.write(f"   [STATS] Total de roles: {total_roles}")
        self.stdout.write(f"   [SECURITY] Roles del sistema: {roles_sistema}")

        # Mostrar jerarquía
        self.stdout.write("\n>> Jerarquía de roles:")
        for nivel in range(1, 4):  # Solo 3 niveles ahora
            roles_nivel = Rol.objects.filter(nivel_jerarquico=nivel).order_by('nombre')
            if roles_nivel.exists():
                self.stdout.write(f"\n   Nivel {nivel}:")
                for rol in roles_nivel:
                    usuarios_count = rol.usuarios.count() if hasattr(rol, 'usuarios') else 0
                    padre_info = f" (bajo {rol.rol_padre.nombre})" if rol.rol_padre else ""
                    self.stdout.write(
                        f"     - {rol.nombre}{padre_info} - {usuarios_count} usuarios"
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"\n{'=' * 60}"
                f"\n[EXITO] Sistema de roles configurado correctamente."
                f"\n"
                f"\n[IMPORTANTE]:"
                f"\n   - Los permisos se asignan directamente a usuarios"
                f"\n   - Los roles son etiquetas organizacionales opcionales"
                f"\n   - Un usuario puede tener multiples permisos sin necesidad"
                f"\n     de crear roles especificos"
                f"\n"
                f"\n[PROXIMO PASO]:"
                f"\n   python manage.py crear_superadmin"
                f"\n{'=' * 60}\n"
            )
        )

    def _confirmar(self, mensaje):
        """Solicita confirmación del usuario"""
        while True:
            response = input(f"{mensaje} (s/N): ").strip().lower()
            if response in ['s', 'si', 'sí', 'y', 'yes']:
                return True
            elif response in ['n', 'no', '']:
                return False
            else:
                self.stdout.write("[ERROR] Responda 's' para si o 'n' para no")
