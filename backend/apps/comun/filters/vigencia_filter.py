from rest_framework import filters
from django.db.models.fields.related import ForeignKey
from apps.comun.utils.empresa_context import get_vigencia_activa

class GlobalVigenciaFilterBackend(filters.BaseFilterBackend):
    """
    Filtra automáticamente cualquier queryset que tenga los campos
    'vigencia_fiscal' o 'vigencia' utilizando el contexto de la sesión.
    """
    def filter_queryset(self, request, queryset, view):
        # Ignorar si la vista dice expresamente que no quiere este filtro
        if getattr(view, 'ignore_global_vigencia_filter', False):
            return queryset
            
        vigencia = get_vigencia_activa(request)
        if not vigencia:
            return queryset

        model = queryset.model
        has_vigencia = False
        has_vigencia_fiscal = False
        
        # Revisamos los campos del modelo base
        for field in model._meta.get_fields():
            if field.name == 'vigencia':
                has_vigencia = True
            elif field.name == 'vigencia_fiscal':
                has_vigencia_fiscal = True
                
        if has_vigencia_fiscal:
            field_obj = model._meta.get_field('vigencia_fiscal')
            if isinstance(field_obj, ForeignKey):
                # Es un ForeignKey a VigenciaFiscal
                return queryset.filter(vigencia_fiscal__anio=vigencia)
            else:
                return queryset.filter(vigencia_fiscal=vigencia)
        elif has_vigencia:
            field_obj = model._meta.get_field('vigencia')
            if isinstance(field_obj, ForeignKey):
                # Es un ForeignKey a VigenciaFiscal
                return queryset.filter(vigencia__anio=vigencia)
            else:
                return queryset.filter(vigencia=vigencia)

        return queryset
