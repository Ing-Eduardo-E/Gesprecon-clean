"""
Utilidades de búsqueda con soporte para caracteres acentuados.

Este módulo proporciona funciones para realizar búsquedas que sean 
insensibles a acentos, usando la extensión unaccent de PostgreSQL.
"""

from django.db.models.expressions import RawSQL


def get_beneficiarios_ids_unaccent(search):
    """
    Obtener IDs de beneficiarios con búsqueda insensible a acentos.
    
    Usa la extensión unaccent de PostgreSQL para que búsquedas como
    "ANGELA" encuentren registros con "ÁNGELA" y viceversa.
    
    Args:
        search: Término de búsqueda
        
    Returns:
        Lista de IDs de beneficiarios que coinciden con la búsqueda
    """
    from apps.beneficiarios.models.beneficiario import Beneficiario
    
    sql = """
        SELECT id FROM beneficiarios_beneficiario 
        WHERE unaccent(LOWER(COALESCE(primer_nombre, ''))) LIKE unaccent(LOWER(%s))
           OR unaccent(LOWER(COALESCE(segundo_nombre, ''))) LIKE unaccent(LOWER(%s))
           OR unaccent(LOWER(COALESCE(primer_apellido, ''))) LIKE unaccent(LOWER(%s))
           OR unaccent(LOWER(COALESCE(segundo_apellido, ''))) LIKE unaccent(LOWER(%s))
           OR unaccent(LOWER(COALESCE(razon_social, ''))) LIKE unaccent(LOWER(%s))
           OR LOWER(numero_identificacion) LIKE LOWER(%s)
    """
    
    search_pattern = f'%{search}%'
    beneficiarios = Beneficiario.objects.raw(sql, [search_pattern] * 6)
    
    return [b.id for b in beneficiarios]
