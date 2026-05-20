from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DeudorViewSet

router = DefaultRouter()
router.register(r'', DeudorViewSet, basename='deudor')

urlpatterns = [
    path('', include(router.urls)),
]
