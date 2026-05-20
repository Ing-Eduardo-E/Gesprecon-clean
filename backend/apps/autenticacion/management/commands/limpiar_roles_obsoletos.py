"""
Comando para limpiar roles obsoletos del sistema
"""
from django.core.management.base import BaseCommand
from apps.autenticacion.models.autenticacion.rol import Rol


class Command(BaseCommand):
    help = "Elimina roles obsoletos manteniendo solo los 3 roles simplificados del sistema"
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--confirmar',
            action='store_true',
            help='Confirma la eliminación de roles'
        )
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        self.stdout.write(
            self.style.SUCCESS('    Limpieza de Roles Obsoletos')
        )
        self.stdout.write(
            self.style.SUCCESS('=' * 60)
        )
        
        # Roles válidos del sistema simplificado
        ROLES_VALIDOS = ['SUPERADMIN', 'ADMIN_GENERAL', 'USUARIO']
        
        # Obtener roles a eliminar
        roles_a_eliminar = Rol.objects.exclude(codigo__in=ROLES_VALIDOS)
        
        if roles_a_eliminar.count() == 0:
            self.stdout.write(
                self.style.SUCCESS('\n✅ No hay roles obsoletos para eliminar')
            )
            return
        
        self.stdout.write(f'\n>> Roles a eliminar: {roles_a_eliminar.count()}\n')
        
        # Mostrar roles
        for rol in roles_a_eliminar:
            usuarios_count = rol.usuarios.count() if hasattr(rol, 'usuarios') else 0
            self.stdout.write(f'   - {rol.nombre} ({rol.codigo}) - {usuarios_count} usuarios')
        
        # Verificar usuarios asignados
        roles_con_usuarios = [r for r in roles_a_eliminar if r.usuarios.count() > 0]
        
        if roles_con_usuarios:
            self.stdout.write(
                self.style.WARNING(
                    f'\n⚠️  {len(roles_con_usuarios)} roles tienen usuarios asignados'
                )
            )
            self.stdout.write('Roles con usuarios:')
            for rol in roles_con_usuarios:
                self.stdout.write(f'   - {rol.nombre}: {rol.usuarios.count()} usuarios')
            self.stdout.write(
                self.style.ERROR(
                    '\n❌ No se pueden eliminar roles con usuarios asignados.'
                    '\n   Primero reasigna los usuarios a roles válidos.'
                )
            )
            return
        
        # Confirmar eliminación
        if not options['confirmar']:
            self.stdout.write(
                self.style.WARNING(
                    '\n⚠️  Ejecuta con --confirmar para eliminar los roles'
                )
            )
            return
        
        # Eliminar roles
        count = roles_a_eliminar.count()
        roles_a_eliminar.delete()
        
        self.stdout.write(
            self.style.SUCCESS(f'\n✅ {count} roles obsoletos eliminados exitosamente')
        )
        
        # Mostrar roles finales
        self.stdout.write('\n>> Roles activos en el sistema:')
        roles_finales = Rol.objects.all().order_by('nivel_jerarquico')
        for rol in roles_finales:
            usuarios_count = rol.usuarios.count() if hasattr(rol, 'usuarios') else 0
            self.stdout.write(f'   {rol.nivel_jerarquico}. {rol.nombre} ({rol.codigo}) - {usuarios_count} usuarios')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n{'=' * 60}'
                f'\n✅ Limpieza completada. Total de roles: {roles_finales.count()}'
                f'\n{'=' * 60}\n'
            )
        )
