from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from django.db import transaction

from apps.comun.models import Empresa
from apps.presupuestal.infrastructure.models.pagos.pac_model import (
    ProgramaAnualCaja,
    FuenteFinanciacionPAC
)
from apps.presupuestal.presentation.serializers.pagos.pac_serializers import ProgramaAnualCajaSerializer


class ProgramaAnualCajaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión del PAC (Programa Anual Mensualizado de Caja)
    """
    queryset = ProgramaAnualCaja.objects.all()
    serializer_class = ProgramaAnualCajaSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None  # El PAC tiene máximo 48 registros (12 meses x 4 fuentes)
    
    def get_queryset(self):
        usuario = self.request.user
        qs = super().get_queryset()
        
        # Filtrar por empresa del usuario
        if hasattr(usuario, 'empresa') and usuario.empresa:
            qs = qs.filter(empresa=usuario.empresa)
            
        # Filtros adicionales
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(vigencia_fiscal=vigencia)
            
        return qs.order_by('vigencia_fiscal', 'mes', 'fuente_financiacion')

    @action(detail=False, methods=['POST'])
    def inicializar_vigencia(self, request):
        """
        Inicializa el PAC para una vigencia completa (12 meses x Fuentes)
        con valores en cero si no existen.
        """
        empresa_id = request.data.get('empresa_id') or (request.user.empresa.id if hasattr(request.user, 'empresa') and request.user.empresa else None)
        vigencia = request.data.get('vigencia')
        
        if not vigencia:
            return Response(
                {'error': 'Debe especificar la vigencia fiscal'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        try:
            empresa = Empresa.objects.get(id=empresa_id)
            creados = 0
            
            with transaction.atomic():
                for mes in range(1, 13):
                    for fuente, nombre_fuente in FuenteFinanciacionPAC.choices:
                        obj, created = ProgramaAnualCaja.objects.get_or_create(
                            empresa=empresa,
                            vigencia_fiscal=vigencia,
                            mes=mes,
                            fuente_financiacion=fuente,
                            defaults={
                                'cupo_aprobado': 0,
                                'cupo_inicial': 0,
                                'created_by': request.user
                            }
                        )
                        if created:
                            creados += 1
                            
            return Response({
                'message': f'Se inicializaron {creados} registros de PAC para la vigencia {vigencia}',
                'created_count': creados
            })
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['POST'])
    def anticipar(self, request):
        """
        Realiza una operación de anticipo de PAC
        Requerido: mes_origen, mes_destino, fuente, monto
        """
        try:
            data = request.data
            empresa = request.user.empresa if hasattr(request.user, 'empresa') else None
            vigencia = data.get('vigencia')
            mes_origen = data.get('mes_origen') # De donde saco plata (mes futuro)
            mes_destino = data.get('mes_destino') # Donde necesito plata (mes actual/cercano)
            fuente = data.get('fuente')
            monto = data.get('monto')
            
            # Validaciones básicas
            if not all([vigencia, mes_origen, mes_destino, fuente, monto]):
                return Response({'error': 'Faltan datos requeridos'}, status=400)
                
            if int(mes_origen) <= int(mes_destino):
                return Response({'error': 'En un anticipo, el mes origen debe ser posterior al destino'}, status=400)

            with transaction.atomic():
                # Obtener PACs
                pac_origen = ProgramaAnualCaja.objects.get(
                    empresa=empresa, vigencia_fiscal=vigencia,
                    mes=mes_origen, fuente_financiacion=fuente
                )
                pac_destino = ProgramaAnualCaja.objects.get(
                    empresa=empresa, vigencia_fiscal=vigencia,
                    mes=mes_destino, fuente_financiacion=fuente
                )
                
                # Ejecutar lógica del modelo
                pac_destino.anticipar(monto, pac_origen, request.user)
                
            return Response({'message': 'Anticipo realizado correctamente'})
            
        except ProgramaAnualCaja.DoesNotExist:
            return Response({'error': 'No se encontró el registro PAC especificado'}, status=404)
        except Exception as e:
            return Response({'error': str(e)}, status=400)

