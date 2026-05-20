# Modelos principales de autenticación para Gesprecon

from django.db import models

class Rol(models.Model):
	"""
	Modelo de Roles del sistema con jerarquía específica
	"""
	codigo = models.CharField(max_length=50, unique=True)
	nombre = models.CharField(max_length=100)
	descripcion = models.TextField(blank=True)
	nivel_jerarquico = models.PositiveIntegerField()
	rol_padre = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='roles_hijos')
	activo = models.BooleanField(default=True)
	es_sistema = models.BooleanField(default=False)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	def __str__(self):
		return f"{self.nombre} (Nivel {self.nivel_jerarquico})"

	@property
	def es_superadmin(self):
		return self.codigo == 'SUPERADMIN'

	class Meta:
		db_table = 'roles'
		verbose_name = 'Rol'
		verbose_name_plural = 'Roles'
		ordering = ['nivel_jerarquico', 'nombre']
