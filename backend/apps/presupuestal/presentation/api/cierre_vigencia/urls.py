from django.urls import path
from . import views

app_name = 'cierre-vigencia'

urlpatterns = [
    path('preview/', views.CierreVigenciaPreviewView.as_view(), name='preview'),
    path('ejecutar/', views.CierreVigenciaExecuteView.as_view(), name='ejecutar'),
]
