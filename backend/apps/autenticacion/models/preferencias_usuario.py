"""
Modelo: Preferencias de Usuario
Sistema GESPRECON - Backend

Almacena las preferencias personalizables del área de trabajo del usuario.
Incluye: tema, notificaciones, dashboard, tablas y formato regional.
"""

from django.db import models


class PreferenciasUsuario(models.Model):
    """Preferencias personalizables del área de trabajo del usuario"""
    
    # === RELACIÓN CON USUARIO ===
    usuario = models.OneToOneField(
        'autenticacion.Usuario',
        on_delete=models.CASCADE,
        related_name='preferencias',
        verbose_name='Usuario'
    )
    
    # === TEMA Y APARIENCIA ===
    TEMA_CHOICES = [
        ('system', 'Detectar automáticamente'),
        ('light', 'Claro'),
        ('dark', 'Oscuro'),
    ]
    tema = models.CharField(
        max_length=20,
        choices=TEMA_CHOICES,
        default='system',
        verbose_name='Tema',
        help_text='Tema visual de la aplicación'
    )
    
    COLOR_ACENTO_CHOICES = [
        ('blue', 'Azul (por defecto)'),
        ('purple', 'Púrpura'),
        ('green', 'Verde'),
        ('orange', 'Naranja'),
    ]
    color_acento = models.CharField(
        max_length=20,
        choices=COLOR_ACENTO_CHOICES,
        default='blue',
        verbose_name='Color de acento'
    )
    
    TAMANO_FUENTE_CHOICES = [
        ('small', 'Pequeño'),
        ('medium', 'Mediano'),
        ('large', 'Grande'),
    ]
    tamano_fuente = models.CharField(
        max_length=10,
        choices=TAMANO_FUENTE_CHOICES,
        default='medium',
        verbose_name='Tamaño de fuente'
    )
    
    sidebar_compacto = models.BooleanField(
        default=False,
        verbose_name='Sidebar compacto'
    )
    
    # === NOTIFICACIONES ===
    notif_email_activadas = models.BooleanField(
        default=True,
        verbose_name='Notificaciones por email'
    )
    notif_push_activadas = models.BooleanField(
        default=True,
        verbose_name='Notificaciones push'
    )
    notif_sonido = models.BooleanField(
        default=True,
        verbose_name='Sonido de notificaciones'
    )
    notif_resumen_diario = models.BooleanField(
        default=False,
        verbose_name='Resumen diario por email'
    )
    
    # Tipos de notificaciones por módulo
    notif_presupuestal = models.BooleanField(
        default=True,
        verbose_name='Notificaciones presupuestales'
    )
    notif_contable = models.BooleanField(
        default=True,
        verbose_name='Notificaciones contables'
    )
    notif_comercial = models.BooleanField(
        default=True,
        verbose_name='Notificaciones comerciales'
    )
    notif_sistema = models.BooleanField(
        default=True,
        verbose_name='Notificaciones del sistema'
    )
    
    # === DASHBOARD ===
    MODULO_INICIAL_CHOICES = [
        ('dashboard', 'Inicio'),
        ('presupuestal', 'Presupuestal'),
        ('contabilidad', 'Contabilidad'),
        ('comercial', 'Comercial'),
    ]
    modulo_inicial = models.CharField(
        max_length=30,
        choices=MODULO_INICIAL_CHOICES,
        default='dashboard',
        verbose_name='Módulo inicial'
    )
    
    widgets_visibles = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Widgets visibles',
        help_text='Lista de widgets visibles en el dashboard'
    )
    
    # === TABLAS Y LISTAS ===
    FILAS_POR_PAGINA_CHOICES = [
        (10, '10 filas'),
        (20, '20 filas'),
        (50, '50 filas'),
        (100, '100 filas'),
    ]
    filas_por_pagina = models.IntegerField(
        choices=FILAS_POR_PAGINA_CHOICES,
        default=20,
        verbose_name='Filas por página'
    )
    
    DENSIDAD_TABLA_CHOICES = [
        ('compact', 'Compacta'),
        ('normal', 'Normal'),
        ('relaxed', 'Espaciada'),
    ]
    densidad_tabla = models.CharField(
        max_length=10,
        choices=DENSIDAD_TABLA_CHOICES,
        default='normal',
        verbose_name='Densidad de tabla'
    )
    
    # === FORMATO REGIONAL ===
    FORMATO_FECHA_CHOICES = [
        ('DD/MM/YYYY', 'Día/Mes/Año (DD/MM/YYYY)'),
        ('YYYY-MM-DD', 'Año-Mes-Día (YYYY-MM-DD)'),
    ]
    formato_fecha = models.CharField(
        max_length=20,
        choices=FORMATO_FECHA_CHOICES,
        default='DD/MM/YYYY',
        verbose_name='Formato de fecha'
    )
    
    FORMATO_MONEDA_CHOICES = [
        ('COP', 'Peso Colombiano (COP)'),
        ('USD', 'Dólar (USD)'),
    ]
    formato_moneda = models.CharField(
        max_length=20,
        choices=FORMATO_MONEDA_CHOICES,
        default='COP',
        verbose_name='Formato de moneda'
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Última actualización')
    
    class Meta:
        db_table = 'preferencias_usuario'
        verbose_name = 'Preferencias de Usuario'
        verbose_name_plural = 'Preferencias de Usuarios'
    
    def __str__(self):
        return f"Preferencias de {self.usuario.email}"
    
    @classmethod
    def get_or_create_for_user(cls, usuario):
        """Obtiene o crea las preferencias para un usuario"""
        preferencias, created = cls.objects.get_or_create(usuario=usuario)
        return preferencias
    
    def reset_to_defaults(self):
        """Restablece todas las preferencias a valores por defecto"""
        self.tema = 'system'
        self.color_acento = 'blue'
        self.tamano_fuente = 'medium'
        self.sidebar_compacto = False
        self.notif_email_activadas = True
        self.notif_push_activadas = True
        self.notif_sonido = True
        self.notif_resumen_diario = False
        self.notif_presupuestal = True
        self.notif_contable = True
        self.notif_comercial = True
        self.notif_sistema = True
        self.modulo_inicial = 'dashboard'
        self.widgets_visibles = []
        self.filas_por_pagina = 20
        self.densidad_tabla = 'normal'
        self.formato_fecha = 'DD/MM/YYYY'
        self.formato_moneda = 'COP'
        self.save()
        return self
