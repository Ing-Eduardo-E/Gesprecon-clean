"""
Clases de paginación personalizadas para el proyecto.
"""
from rest_framework.pagination import PageNumberPagination


class FlexiblePageNumberPagination(PageNumberPagination):
    """
    Paginación que permite al cliente especificar el tamaño de página.
    
    Parámetros de query:
    - page: número de página (default: 1)
    - page_size: cantidad de registros por página (default: 50, max: 500)
    
    Ejemplo: /api/presupuestal/disponibilidades/?page=1&page_size=100
    """
    page_size = 50  # Valor por defecto
    page_size_query_param = 'page_size'  # Permite al cliente especificar el tamaño
    max_page_size = 500  # Límite máximo para evitar consultas excesivas
