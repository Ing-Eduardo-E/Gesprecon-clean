from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django import forms
import threading
from .models.autenticacion.usuario import Usuario
from .models.autenticacion.rol import Rol
from .models.autenticacion.token_recuperacion import TokenRecuperacion
from .services.autenticacion.notificacion_service import NotificacionService, _enviar_email_async


# ============================================================================
# FORMULARIO PERSONALIZADO PARA CREACIÓN DE USUARIOS
# ============================================================================

class UsuarioCreacionForm(forms.ModelForm):
    """
    Formulario para crear usuarios desde el panel de administración.
    La contraseña siempre se genera automáticamente: es temporal y de un
    solo uso. El usuario recibirá las credenciales por email y deberá
    cambiar la contraseña en su primer inicio de sesión.
    """

    class Meta:
        model = Usuario
        fields = ('email', 'first_name', 'last_name', 'telefono', 'empresa', 'rol')


# ============================================================================
# ADMIN: Usuario
# ============================================================================

@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Administrador personalizado para el modelo Usuario con validaciones de seguridad"""

    # Formulario personalizado para creación
    add_form = UsuarioCreacionForm
    
    list_display = ('email', 'first_name', 'last_name', 'empresa', 'rol', 'is_active', 'is_first_login', 'created_at')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'rol', 'empresa', 'is_first_login')
    search_fields = ('email', 'first_name', 'last_name', 'empresa__nombre')
    ordering = ('email',)
    filter_horizontal = ('groups', 'user_permissions')
    readonly_fields = ('created_at', 'updated_at', 'last_login', 'date_joined')

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Información Personal', {'fields': ('first_name', 'last_name', 'telefono')}),
        ('Organización', {'fields': ('empresa', 'rol')}),
        ('Permisos', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Seguridad', {'fields': ('is_first_login',)}),
        ('Auditoría', {'fields': ('created_at', 'updated_at', 'last_login', 'date_joined', 'created_by')}),
    )

    add_fieldsets = (
        ('Información Básica', {
            'description': (
                'El sistema generará automáticamente una contraseña temporal segura '
                'y la enviará al correo del usuario. En su primer inicio de sesión '
                'se le pedirá que establezca una contraseña definitiva.'
            ),
            'fields': ('email', 'first_name', 'last_name', 'telefono', 'empresa', 'rol'),
        }),
    )
    def get_fieldsets(self, request, obj=None):
        """Personaliza fieldsets según el tipo de usuario que accede"""
        if not obj:
            return self.add_fieldsets
            
        fieldsets = super().get_fieldsets(request, obj)

        # Si no es superusuario, no puede ver/editar permisos de superusuario
        if not request.user.is_superuser:
            # Remover campos sensibles para usuarios no-superusuario
            modified_fieldsets = []
            for name, data in fieldsets:
                if name == 'Permisos':
                    # Solo mostrar is_active para no-superusuarios
                    fields = list(data['fields'])
                    if 'is_superuser' in fields:
                        fields.remove('is_superuser')
                    if 'user_permissions' in fields:
                        fields.remove('user_permissions')
                    data = data.copy()
                    data['fields'] = tuple(fields)
                modified_fieldsets.append((name, data))
            return modified_fieldsets

        return fieldsets

    def get_queryset(self, request):
        """Filtrar queryset según el usuario que accede"""
        qs = super().get_queryset(request)

        # Los no-superusuarios solo ven usuarios de su empresa
        if not request.user.is_superuser:
            if hasattr(request.user, 'empresa') and request.user.empresa:
                qs = qs.filter(empresa=request.user.empresa)
            else:
                # Si no tiene empresa, no ve nada
                qs = qs.none()

        return qs

    def has_change_permission(self, request, obj=None):
        """Control de permisos para editar usuarios"""
        if not super().has_change_permission(request, obj):
            return False

        # Solo superusuarios pueden editar SuperAdministradores
        if obj and hasattr(obj, 'rol') and obj.rol:
            if obj.rol.codigo == 'SUPERADMIN' and not request.user.is_superuser:
                return False

        # No puede editar usuarios de otras empresas (excepto superusuario)
        if obj and not request.user.is_superuser:
            if hasattr(request.user, 'empresa') and hasattr(obj, 'empresa'):
                if request.user.empresa != obj.empresa:
                    return False

        return True

    def has_delete_permission(self, request, obj=None):
        """Control de permisos para eliminar usuarios"""
        # Solo superusuarios pueden eliminar SuperAdministradores
        if obj and hasattr(obj, 'rol') and obj.rol:
            if obj.rol.codigo == 'SUPERADMIN':
                if not request.user.is_superuser:
                    return False
                # Evitar que se elimine el único SuperAdministrador
                superadmin_count = Usuario.objects.filter(rol__codigo='SUPERADMIN').count()
                if superadmin_count <= 1:
                    return False

        return super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        """Validaciones adicionales al guardar"""
        # Asignar created_by en usuarios nuevos
        if not change:
            obj.created_by = request.user

        # Validación de seguridad para SuperAdministrador
        if hasattr(obj, 'rol') and obj.rol and obj.rol.codigo == 'SUPERADMIN':
            if not request.user.is_superuser:
                raise PermissionDenied("Solo SuperAdministradores pueden crear otros SuperAdministradores")
        
        # En creación siempre se genera contraseña temporal automática.
        # Es de un solo uso: el usuario deberá cambiarla en su primer login.
        password_temporal = None
        if not change:
            password_temporal = NotificacionService.generar_password_temporal()
            obj.set_password(password_temporal)
            obj.is_first_login = True
        
        try:
            super().save_model(request, obj, form, change)
            
            # Enviar email de bienvenida a usuarios nuevos
            if not change and password_temporal:
                resultado = NotificacionService.enviar_notificacion_usuario_creado(
                    usuario=obj,
                    password_temporal=password_temporal,
                    admin_creador=request.user
                )
                
                if resultado['success']:
                    messages.success(
                        request, 
                        f"✓ Usuario {obj.email} creado exitosamente. "
                        f"El email con credenciales se está enviando a {obj.email} en segundo plano."
                    )
                else:
                    messages.warning(
                        request,
                        f"Usuario {obj.email} creado, pero hubo un error al enviar el email: {resultado['message']}"
                    )
            else:
                if not change:
                    messages.success(request, f"✓ Usuario {obj.email} creado exitosamente")
                    
        except Exception as e:
            messages.error(request, f"Error al guardar usuario: {str(e)}")
            raise

    def user_change_password(self, request, id, form_url=''):
        """
        Sobreescribe la vista de cambio de contraseña del admin de Django.

        Por qué es necesario sobreescribirla:
        Django expone el cambio de contraseña como una vista INDEPENDIENTE
        en /admin/.../usuario/{id}/password/ que NO pasa por save_model().
        Por eso la notificación por email nunca se disparaba al restablecer
        la contraseña de un usuario desde el panel de administración.

        Estrategia:
        1. Validar el formulario ANTES de llamar a super() para capturar la
           nueva contraseña en texto plano (después de super() ya está hasheada).
        2. Dejar que Django maneje TODO el flujo normal (hash, save, mensajes,
           redirect) llamando a super().
        3. Si super() retornó un redirect (HTTP 302 = cambio exitoso), enviar
           la notificación al usuario y al admin.
        """
        from django.utils.http import unquote

        usuario = self.get_object(request, unquote(id))
        nueva_password = None

        # Capturar la nueva contraseña en texto plano ANTES de que super() la hashee.
        # NOTA: No usamos form.is_valid() aquí porque en Django 5.x el campo
        # 'usable_password' puede causar que la validación previa falle aunque
        # los datos sean correctos. En su lugar leemos directamente del POST.
        # La seguridad se mantiene porque sólo actuamos si super() retorna 302
        # (es decir, Django ya validó y guardó el cambio correctamente).
        if request.method == 'POST' and usuario is not None:
            nueva_password = request.POST.get('password1')

        # Dejar que Django gestione todo el flujo estándar.
        response = super().user_change_password(request, id, form_url)

        # Un redirect (302) indica que el cambio se guardó correctamente.
        if nueva_password and getattr(response, 'status_code', None) == 302 and usuario is not None:
            # Forzar nuevo primer login para que el usuario cambie la contraseña
            # restablecida por el admin en su próxima sesión.
            usuario.is_first_login = True
            usuario.save(update_fields=['is_first_login'])

            # Enviar notificación al usuario con la nueva contraseña.
            resultado = NotificacionService.enviar_password_temporal(
                usuario=usuario,
                password_temporal=nueva_password,
                motivo='restablecimiento_por_admin',
            )

            if resultado['success']:
                messages.success(
                    request,
                    f"✓ Contraseña actualizada. Se ha enviado una notificación a "
                    f"{usuario.email} con las nuevas credenciales."
                )
            else:
                messages.warning(
                    request,
                    f"Contraseña actualizada, pero no se pudo enviar la notificación "
                    f"a {usuario.email}: {resultado['message']}"
                )

        return response


# ============================================================================
# ADMIN: Rol
# ============================================================================

@admin.register(Rol)
class RolAdmin(admin.ModelAdmin):
    """Administrador para el modelo Rol con protecciones"""

    list_display = ('codigo', 'nombre', 'nivel_jerarquico', 'rol_padre', 'activo', 'es_sistema')
    list_filter = ('activo', 'es_sistema', 'nivel_jerarquico')
    search_fields = ('codigo', 'nombre', 'descripcion')
    ordering = ('nivel_jerarquico', 'codigo')
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        (None, {'fields': ('codigo', 'nombre', 'descripcion')}),
        ('Jerarquía', {'fields': ('nivel_jerarquico', 'rol_padre')}),
        ('Estado', {'fields': ('activo', 'es_sistema')}),
        ('Auditoría', {'fields': ('created_at', 'updated_at')}),
    )

    def get_readonly_fields(self, request, obj=None):
        """Hacer roles del sistema readonly para no-superusuarios"""
        readonly = list(self.readonly_fields)

        # Los roles del sistema solo pueden ser editados por superusuarios
        if obj and obj.es_sistema and not request.user.is_superuser:
            readonly.extend(['codigo', 'nombre', 'nivel_jerarquico', 'rol_padre', 'es_sistema'])
            
        return readonly
    
    def has_delete_permission(self, request, obj=None):
        """No permitir eliminar roles del sistema o roles con usuarios asignados"""
        if obj:
            # No eliminar roles del sistema
            if obj.es_sistema:
                return False
            # No eliminar roles con usuarios asignados
            if obj.usuarios.exists():
                return False
        
        return super().has_delete_permission(request, obj)


# ============================================================================
# ADMIN: Token Recuperación
# ============================================================================

@admin.register(TokenRecuperacion)
class TokenRecuperacionAdmin(admin.ModelAdmin):
    """Administrador para tokens de recuperación de contraseña"""
    
    list_display = ('usuario', 'codigo_verificacion', 'fecha_creacion', 'fecha_expiracion', 'usado', 'esta_vigente')
    list_filter = ('usado', 'fecha_creacion', 'fecha_expiracion')
    search_fields = ('usuario__email', 'codigo_verificacion')
    readonly_fields = ('token_hash', 'fecha_creacion', 'fecha_expiracion', 'esta_vigente')
    ordering = ('-fecha_creacion',)
    
    def esta_vigente(self, obj):
        return obj.esta_vigente
    esta_vigente.boolean = True
    esta_vigente.short_description = 'Vigente'
    
    def has_add_permission(self, request):
        """Solo lectura para tokens (se crean por API)"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Solo lectura para tokens"""
        return False
