"""
Views: Preferencias de Usuario
Sistema GESPRECON - Backend

Endpoints API para gestionar las preferencias de usuario.
"""

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse

from apps.autenticacion.models import PreferenciasUsuario
from apps.autenticacion.serializers.preferencias import (
    PreferenciasUsuarioSerializer,
    PreferenciasUpdateSerializer
)


class PreferenciasUsuarioView(APIView):
    """
    Vista para obtener y actualizar preferencias del usuario autenticado.
    
    GET: Obtiene las preferencias del usuario actual
    PUT: Actualiza todas las preferencias
    PATCH: Actualiza preferencias parcialmente
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="Obtener preferencias del usuario",
        description="Obtiene las preferencias del usuario autenticado actual",
        responses={
            200: PreferenciasUsuarioSerializer,
            401: OpenApiResponse(description="No autenticado"),
        }
    )
    def get(self, request):
        """Obtiene las preferencias del usuario actual"""
        try:
            preferencias = PreferenciasUsuario.get_or_create_for_user(request.user)
            serializer = PreferenciasUsuarioSerializer(preferencias)
            
            return Response({
                'success': True,
                'data': serializer.data,
                'message': 'Preferencias obtenidas correctamente'
            })
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e),
                'message': 'Error al obtener preferencias'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @extend_schema(
        summary="Actualizar todas las preferencias",
        description="Actualiza todas las preferencias del usuario",
        request=PreferenciasUpdateSerializer,
        responses={
            200: PreferenciasUsuarioSerializer,
            400: OpenApiResponse(description="Datos inválidos"),
            401: OpenApiResponse(description="No autenticado"),
        }
    )
    def put(self, request):
        """Actualiza todas las preferencias del usuario"""
        try:
            preferencias = PreferenciasUsuario.get_or_create_for_user(request.user)
            serializer = PreferenciasUpdateSerializer(
                preferencias, 
                data=request.data
            )
            
            if serializer.is_valid():
                serializer.save()
                
                # Retornar datos actualizados
                response_serializer = PreferenciasUsuarioSerializer(preferencias)
                return Response({
                    'success': True,
                    'data': response_serializer.data,
                    'message': 'Preferencias actualizadas correctamente'
                })
            
            return Response({
                'success': False,
                'errors': serializer.errors,
                'message': 'Error de validación'
            }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e),
                'message': 'Error al actualizar preferencias'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @extend_schema(
        summary="Actualizar preferencias parcialmente",
        description="Actualiza solo los campos enviados",
        request=PreferenciasUpdateSerializer,
        responses={
            200: PreferenciasUsuarioSerializer,
            400: OpenApiResponse(description="Datos inválidos"),
            401: OpenApiResponse(description="No autenticado"),
        }
    )
    def patch(self, request):
        """Actualiza preferencias parcialmente"""
        try:
            preferencias = PreferenciasUsuario.get_or_create_for_user(request.user)
            serializer = PreferenciasUpdateSerializer(
                preferencias, 
                data=request.data, 
                partial=True
            )
            
            if serializer.is_valid():
                serializer.save()
                
                # Retornar datos actualizados
                response_serializer = PreferenciasUsuarioSerializer(preferencias)
                return Response({
                    'success': True,
                    'data': response_serializer.data,
                    'message': 'Preferencias actualizadas correctamente'
                })
            
            return Response({
                'success': False,
                'errors': serializer.errors,
                'message': 'Error de validación'
            }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e),
                'message': 'Error al actualizar preferencias'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PreferenciasResetView(APIView):
    """
    Vista para restablecer preferencias a valores por defecto.
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="Restablecer preferencias",
        description="Restablece todas las preferencias a sus valores por defecto",
        responses={
            200: PreferenciasUsuarioSerializer,
            401: OpenApiResponse(description="No autenticado"),
        }
    )
    def post(self, request):
        """Restablece las preferencias a valores por defecto"""
        try:
            preferencias = PreferenciasUsuario.get_or_create_for_user(request.user)
            preferencias.reset_to_defaults()
            
            serializer = PreferenciasUsuarioSerializer(preferencias)
            
            return Response({
                'success': True,
                'data': serializer.data,
                'message': 'Preferencias restablecidas a valores por defecto'
            })
        except Exception as e:
            return Response({
                'success': False,
                'error': str(e),
                'message': 'Error al restablecer preferencias'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
