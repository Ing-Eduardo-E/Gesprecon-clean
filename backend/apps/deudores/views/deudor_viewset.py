import io
from django.db import models, transaction
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django_filters.rest_framework import DjangoFilterBackend
import openpyxl

from ..models import Deudor, EstadoDeudor
from ..serializers import (
    DeudorSerializer,
    DeudorListSerializer,
    DeudorSelectSerializer,
    DeudorCreateSerializer,
    DeudorImportSerializer
)


class DeudorViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de Deudores.
    
    Endpoints:
    - GET /api/deudores/ - Lista paginada
    - POST /api/deudores/ - Crear deudor
    - GET /api/deudores/{id}/ - Detalle
    - PUT/PATCH /api/deudores/{id}/ - Actualizar
    - DELETE /api/deudores/{id}/ - Eliminar
    - GET /api/deudores/select/ - Lista para selectores
    - POST /api/deudores/importar_excel/ - Importación masiva
    - GET /api/deudores/plantilla_excel/ - Descargar plantilla
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tipo_deudor', 'tipo_persona', 'estado', 'empresa']
    search_fields = ['numero_identificacion', 'razon_social', 'primer_nombre', 'primer_apellido', 'codigo_cliente', 'numero_cuenta_servicio']
    ordering_fields = ['numero_identificacion', 'razon_social', 'created_at', 'estado']
    ordering = ['razon_social', 'primer_apellido', 'primer_nombre']

    def get_queryset(self):
        """Filtra por empresa del usuario"""
        user = self.request.user
        if hasattr(user, 'empresa_id') and user.empresa_id:
            return Deudor.objects.filter(empresa_id=user.empresa_id)
        return Deudor.objects.none()

    def get_serializer_class(self):
        """Usa serializer según la acción"""
        if self.action == 'list':
            return DeudorListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return DeudorCreateSerializer
        elif self.action == 'select':
            return DeudorSelectSerializer
        return DeudorSerializer

    def perform_create(self, serializer):
        """Asigna empresa y usuario al crear"""
        serializer.save(
            empresa_id=self.request.user.empresa_id,
            created_by=self.request.user
        )

    def perform_update(self, serializer):
        """Asigna usuario al actualizar"""
        serializer.save(updated_by=self.request.user)

    @action(detail=False, methods=['get'])
    def select(self, request):
        """
        Lista de deudores para selectores.
        Solo activos, sin paginación.
        """
        queryset = self.get_queryset().filter(estado=EstadoDeudor.ACTIVO)
        
        # Filtro por búsqueda
        search = request.query_params.get('search', '')
        if search:
            queryset = queryset.filter(
                models.Q(numero_identificacion__icontains=search) |
                models.Q(razon_social__icontains=search) |
                models.Q(primer_nombre__icontains=search) |
                models.Q(primer_apellido__icontains=search) |
                models.Q(codigo_cliente__icontains=search)
            )[:50]  # Limitar resultados
        else:
            queryset = queryset[:100]

        serializer = DeudorSelectSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, FormParser])
    def importar_excel(self, request):
        """
        Importar deudores desde archivo Excel.
        
        Columnas esperadas:
        - tipo_deudor, tipo_persona, tipo_identificacion
        - numero_identificacion, digito_verificacion
        - primer_nombre, segundo_nombre, primer_apellido, segundo_apellido
        - razon_social, direccion, ciudad, departamento
        - telefono, celular, email
        - codigo_cliente, numero_cuenta_servicio, estrato, zona, ruta
        """
        archivo = request.FILES.get('archivo')
        if not archivo:
            return Response(
                {'error': 'Debe enviar un archivo Excel'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Leer Excel
            wb = openpyxl.load_workbook(io.BytesIO(archivo.read()))
            ws = wb.active

            # Obtener encabezados
            headers = [cell.value.lower().replace(' ', '_') if cell.value else '' for cell in ws[1]]

            resultados = {
                'creados': 0,
                'actualizados': 0,
                'errores': []
            }

            empresa_id = request.user.empresa_id

            with transaction.atomic():
                for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                    if not any(row):  # Saltar filas vacías
                        continue

                    # Crear diccionario con los datos
                    datos = {}
                    for i, header in enumerate(headers):
                        if header and i < len(row):
                            valor = row[i]
                            if valor is not None and str(valor).strip():
                                datos[header] = str(valor).strip()

                    # Validar datos mínimos
                    if not datos.get('numero_identificacion'):
                        resultados['errores'].append({
                            'fila': idx,
                            'error': 'Número de identificación es requerido'
                        })
                        continue

                    # Serializar y validar
                    serializer = DeudorImportSerializer(data=datos)
                    if not serializer.is_valid():
                        resultados['errores'].append({
                            'fila': idx,
                            'error': serializer.errors
                        })
                        continue

                    # Buscar si existe
                    deudor_existente = Deudor.objects.filter(
                        empresa_id=empresa_id,
                        numero_identificacion=datos['numero_identificacion']
                    ).first()

                    if deudor_existente:
                        # Actualizar
                        for key, value in serializer.validated_data.items():
                            if value:
                                setattr(deudor_existente, key, value)
                        deudor_existente.updated_by = request.user
                        deudor_existente.save()
                        resultados['actualizados'] += 1
                    else:
                        # Crear nuevo
                        Deudor.objects.create(
                            empresa_id=empresa_id,
                            created_by=request.user,
                            **serializer.validated_data
                        )
                        resultados['creados'] += 1

            return Response(resultados, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {'error': f'Error al procesar archivo: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def importar_masivo(self, request):
        """
        Importar deudores desde datos JSON (procesados por frontend).
        
        Body esperado:
        {
            "deudores": [
                {
                    "tipo_deudor": "USUARIO_SERVICIO",
                    "tipo_persona": "NATURAL",
                    "tipo_identificacion": "CC",
                    "numero_identificacion": "123456789",
                    ...
                },
                ...
            ]
        }
        
        Este endpoint es más eficiente para importaciones grandes ya que
        el frontend procesa el Excel y envía los datos ya validados.
        """
        deudores_data = request.data.get('deudores', [])
        
        if not deudores_data:
            return Response(
                {'error': 'Debe enviar una lista de deudores'},
                status=status.HTTP_400_BAD_REQUEST
            )

        resultados = {
            'creados': 0,
            'actualizados': 0,
            'errores': []
        }

        empresa_id = request.user.empresa_id

        with transaction.atomic():
            for idx, datos in enumerate(deudores_data, start=1):
                # Validar datos mínimos
                numero_identificacion = datos.get('numero_identificacion', '').strip()
                if not numero_identificacion:
                    resultados['errores'].append({
                        'fila': idx,
                        'error': 'Número de identificación es requerido'
                    })
                    continue

                # Serializar y validar
                serializer = DeudorImportSerializer(data=datos)
                if not serializer.is_valid():
                    resultados['errores'].append({
                        'fila': idx,
                        'error': serializer.errors
                    })
                    continue

                # Buscar si existe (por número de identificación)
                deudor_existente = Deudor.objects.filter(
                    empresa_id=empresa_id,
                    numero_identificacion=numero_identificacion
                ).first()

                if deudor_existente:
                    # Actualizar existente
                    for key, value in serializer.validated_data.items():
                        if value is not None and value != '':
                            setattr(deudor_existente, key, value)
                    deudor_existente.updated_by = request.user
                    deudor_existente.save()
                    resultados['actualizados'] += 1
                else:
                    # Crear nuevo
                    Deudor.objects.create(
                        empresa_id=empresa_id,
                        created_by=request.user,
                        **serializer.validated_data
                    )
                    resultados['creados'] += 1

        return Response(resultados, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def plantilla_excel(self, request):
        """
        Genera y descarga plantilla Excel para importación.
        """
        from django.http import HttpResponse

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Deudores"

        # Encabezados
        encabezados = [
            'tipo_deudor', 'tipo_persona', 'tipo_identificacion',
            'numero_identificacion', 'digito_verificacion',
            'primer_nombre', 'segundo_nombre', 'primer_apellido', 'segundo_apellido',
            'razon_social', 'direccion', 'ciudad', 'departamento',
            'telefono', 'celular', 'email',
            'codigo_cliente', 'numero_cuenta_servicio', 'estrato', 'zona', 'ruta'
        ]

        for col, header in enumerate(encabezados, 1):
            ws.cell(row=1, column=col, value=header)

        # Fila de ejemplo
        ejemplo = [
            'USUARIO_SERVICIO', 'NATURAL', 'CC',
            '12345678', '',
            'Juan', 'Carlos', 'Pérez', 'Gómez',
            '', 'Calle 123 #45-67', 'Bogotá', 'Cundinamarca',
            '6011234567', '3001234567', 'juan@email.com',
            'CLI001', 'CTA001', '3', 'Norte', 'R01'
        ]

        for col, valor in enumerate(ejemplo, 1):
            ws.cell(row=2, column=col, value=valor)

        # Instrucciones
        ws_instrucciones = wb.create_sheet("Instrucciones")
        instrucciones = [
            ["Campo", "Valores válidos"],
            ["tipo_deudor", "GOBIERNO_NACIONAL, GOBERNACION, MUNICIPIO, ENTIDAD_TERRITORIAL, ENTIDAD_PUBLICA, EMPRESA_PRIVADA, PERSONA_NATURAL, USUARIO_SERVICIO, CONTRIBUYENTE, ARRENDATARIO, OTRO"],
            ["tipo_persona", "NATURAL, JURIDICA"],
            ["tipo_identificacion", "CC, CE, NIT, PASAPORTE, TI, RC, NUIP"],
            ["estrato", "1, 2, 3, 4, 5, 6"],
            ["", ""],
            ["NOTA", "Para persona NATURAL: requiere primer_nombre y primer_apellido"],
            ["NOTA", "Para persona JURIDICA: requiere razon_social"],
        ]

        for row_idx, row_data in enumerate(instrucciones, 1):
            for col_idx, valor in enumerate(row_data, 1):
                ws_instrucciones.cell(row=row_idx, column=col_idx, value=valor)

        # Preparar respuesta
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename=plantilla_deudores.xlsx'
        return response
