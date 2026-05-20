"""
ViewSet: Exportación de Reportes Contables
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Endpoints para generar y descargar archivos de reporte para:
  - CHIP:  ICPC (TXT), BDME (TXT), ECIC (TXT)
  - SIA:   F01, F03, F06A (CSV)
  - SUI:   FC01, FC04, FC09 (CSV)

Cada action devuelve:
  {
    success: true,
    archivo: <contenido base64>,
    nombre_archivo: <nombre>,
    registros_count: <n>
  }
"""

import base64
from datetime import datetime, date
from django.utils import timezone

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.http import HttpResponse

from apps.comun.utils.empresa_context import get_user_empresa
from apps.contabilidad.presentation.api.views.base import ContabilidadBaseViewSet

# ── Servicios de exportación ──
from apps.contabilidad.domain.services.exportacion.chip.chip_icpc_service import ChipICPCService
from apps.contabilidad.domain.services.exportacion.chip.chip_bdme_service import ChipBDMEService
from apps.contabilidad.domain.services.exportacion.chip.chip_ecic_service import ChipECICService
from apps.contabilidad.domain.services.exportacion.chip.chip_cambios_relevantes_service import (
    ChipCambiosRelevantesService,
)
from apps.contabilidad.domain.services.exportacion.sia.sia_contralorias_service import SIAContraloriaService
from apps.contabilidad.domain.services.exportacion.sui.sui_export_service import SUIExportService
from apps.contabilidad.domain.services.xbrl_generator_service import XBRLGeneratorService
from apps.contabilidad.domain.services.xbrl.ife_generator_service import IFEGeneratorService

# ── Modelos y serializers ──
from apps.contabilidad.infrastructure.models import (
    CentroServicio,
    EntidadPublicaCGN,
    ReglaEliminacionReciproca,
    OperacionReciproca,
    DeudorMorosoBDME,
    AcuerdoPagoBDME,
    PreguntaECIC,
    EvaluacionECIC,
    RespuestaECIC,
    ReporteGenerado,
    CalendarioReportes,
)
from apps.contabilidad.presentation.api.serializers.reportes_serializers import (
    CentroServicioSerializer,
    EntidadPublicaCGNSerializer,
    ReglaEliminacionReciprocaSerializer,
    OperacionReciprocaSerializer,
    DeudorMorosoBDMESerializer,
    AcuerdoPagoBDMESerializer,
    PreguntaECICSerializer,
    EvaluacionECICSerializer,
    RespuestaECICSerializer,
    ReporteGeneradoSerializer,
    CalendarioReportesSerializer,
)


# ═══════════════════════════════════════════════
# ViewSet principal: Exportación de Reportes
# ═══════════════════════════════════════════════

class ExportacionReportesViewSet(viewsets.ViewSet):
    """
    ViewSet para generación y descarga de reportes contables.
    
    Endpoints:
    ──────────
    POST /exportacion/chip-icpc/           → CGN2015_001 + 002 + CGN2016C01
    POST /exportacion/chip-bdme/           → CGN2009_BDME
    POST /exportacion/chip-ecic/           → CGN2016_ECIC
    POST /exportacion/sia-f01/             → F01 Balance
    POST /exportacion/sia-f03/             → F03 Cuentas Bancarias
    POST /exportacion/sia-f06a/            → F06A Relación Ingresos
    POST /exportacion/sui-fc01/            → FC01 Gastos Operativos
    POST /exportacion/sui-fc04/            → FC04 Subsidios
    POST /exportacion/sui-fc09/            → FC09 Costo Ventas
    GET  /exportacion/dashboard/           → Resumen de reportes
    GET  /exportacion/calendario/          → Calendario de vencimientos
    GET  /exportacion/historial/           → Historial de generaciones
    """
    permission_classes = [IsAuthenticated]

    def _respuesta_error(self, mensaje, status_code=400):
        return Response({
            'success': False,
            'message': mensaje,
        }, status=status_code)

    def _registrar_reporte(self, empresa, plataforma, categoria, periodo,
                           resultado, formato, usuario):
        """Registra un reporte generado en el historial."""
        try:
            archivo = resultado.get('archivo', '')
            reporte = ReporteGenerado.objects.create(
                empresa=empresa,
                plataforma=plataforma,
                categoria=categoria,
                periodo=periodo,
                estado='GENERADO' if resultado.get('success') else 'ERROR',
                nombre_archivo=resultado.get('nombre_archivo', ''),
                formato_archivo=formato,
                tamano_bytes=len(archivo.encode('utf-8') if isinstance(archivo, str) else archivo),
                fecha_generacion=timezone.localtime(timezone.now()),
                generado_por=usuario,
                errores=str(resultado.get('errores', '')),
            )
            return reporte
        except Exception:
            return None

    # ─── CHIP: ICPC ───

    @action(detail=False, methods=['post'], url_path='chip-icpc')
    def chip_icpc(self, request):
        """
        Genera archivos CHIP-ICPC:
        - CGN2015_001: Saldos y Movimientos
        - CGN2015_002: Operaciones Recíprocas
        - CGN2016C01:  Variaciones Significativas
        
        Body: { vigencia: 2024, formulario: "CGN2015_001" | "CGN2015_002" | "CGN2016C01" }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        formulario = request.data.get('formulario', 'CGN2015_001')

        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            vigencia = int(vigencia)
            if formulario == 'CGN2015_001':
                resultado = ChipICPCService.generar_cgn2015_001(empresa, vigencia)
            elif formulario == 'CGN2015_002':
                resultado = ChipICPCService.generar_cgn2015_002(empresa, vigencia)
            elif formulario == 'CGN2016C01':
                resultado = ChipICPCService.generar_cgn2016c01(empresa, vigencia)
            else:
                return self._respuesta_error(f'Formulario no válido: {formulario}')

            self._registrar_reporte(
                empresa, 'CHIP_ICPC', formulario, str(vigencia),
                resultado, 'TXT', request.user.get_full_name(),
            )

            return Response(resultado)
        except Exception as e:
            return self._respuesta_error(f'Error generando {formulario}: {str(e)}', 500)

    # ─── CHIP: BDME ───

    @action(detail=False, methods=['post'], url_path='chip-bdme')
    def chip_bdme(self, request):
        """
        Genera archivo CHIP-BDME (Boletín de Deudores Morosos del Estado).
        
        Body: { vigencia: 2024, semestre: 1|2, smmlv: 1300000 }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        semestre = request.data.get('semestre', 1)
        smmlv = request.data.get('smmlv', 1300000)

        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            vigencia = int(vigencia)
            semestre = int(semestre)
            smmlv_decimal = float(smmlv)

            resultado = ChipBDMEService.generar_reporte_semestral(
                empresa, vigencia, semestre, smmlv_decimal
            )

            self._registrar_reporte(
                empresa, 'CHIP_BDME', 'BDME_SEMESTRAL', f'{vigencia}-S{semestre}',
                resultado, 'TXT', request.user.get_full_name(),
            )

            return Response(resultado)
        except Exception as e:
            return self._respuesta_error(f'Error generando BDME: {str(e)}', 500)

    # ─── CHIP: ECIC ───

    @action(detail=False, methods=['post'], url_path='chip-ecic')
    def chip_ecic(self, request):
        """
        Genera archivo CHIP-ECIC (Evaluación Control Interno Contable).
        
        Body: { vigencia: 2024 }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            vigencia = int(vigencia)
            resultado = ChipECICService.generar_reporte_ecic(empresa, vigencia)

            self._registrar_reporte(
                empresa, 'CHIP_ECIC', 'ECIC', str(vigencia),
                resultado, 'TXT', request.user.get_full_name(),
            )

            return Response(resultado)
        except Exception as e:
            return self._respuesta_error(f'Error generando ECIC: {str(e)}', 500)

    # ─── SIA: F01 Balance ───

    @action(detail=False, methods=['post'], url_path='sia-f01')
    def sia_f01(self, request):
        """
        Genera SIA F01 – Catálogo de Cuentas / Balance.
        
        Body: { vigencia: 2024 }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            resultado = SIAContraloriaService.generar_f01(empresa, int(vigencia))

            self._registrar_reporte(
                empresa, 'SIA', 'F01', str(vigencia),
                resultado, 'CSV', request.user.get_full_name(),
            )

            return Response(resultado)
        except Exception as e:
            return self._respuesta_error(f'Error generando F01: {str(e)}', 500)

    # ─── SIA: F03 Cuentas Bancarias ───

    @action(detail=False, methods=['post'], url_path='sia-f03')
    def sia_f03(self, request):
        """
        Genera SIA F03 – Cuentas Bancarias.
        
        Body: { vigencia: 2024, mes: 12 }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        mes = request.data.get('mes', 12)

        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            resultado = SIAContraloriaService.generar_f03(
                empresa, int(vigencia), int(mes)
            )

            self._registrar_reporte(
                empresa, 'SIA', 'F03', f'{vigencia}-{int(mes):02d}',
                resultado, 'CSV', request.user.get_full_name(),
            )

            return Response(resultado)
        except Exception as e:
            return self._respuesta_error(f'Error generando F03: {str(e)}', 500)

    # ─── SIA: F06A Relación de Ingresos ───

    @action(detail=False, methods=['post'], url_path='sia-f06a')
    def sia_f06a(self, request):
        """
        Genera SIA F06A – Relación de Ingresos.
        
        Body: { vigencia: 2024 }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            resultado = SIAContraloriaService.generar_f06a(empresa, int(vigencia))

            self._registrar_reporte(
                empresa, 'SIA', 'F06A', str(vigencia),
                resultado, 'CSV', request.user.get_full_name(),
            )

            return Response(resultado)
        except Exception as e:
            return self._respuesta_error(f'Error generando F06A: {str(e)}', 500)

    # ─── SUI: FC01 Gastos Operativos ───

    @action(detail=False, methods=['post'], url_path='sui-fc01')
    def sui_fc01(self, request):
        """
        Genera SUI FC01 – Gastos Operativos por Servicio.
        
        Body: { fecha_inicio: "2024-01-01", fecha_fin: "2024-12-31" }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        fecha_inicio = request.data.get('fecha_inicio')
        fecha_fin = request.data.get('fecha_fin')

        if not fecha_inicio or not fecha_fin:
            return self._respuesta_error('Se requieren fecha_inicio y fecha_fin')

        try:
            inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            fin = datetime.strptime(fecha_fin, '%Y-%m-%d').date()

            resultado = SUIExportService.generar_fc01(empresa, inicio, fin)

            self._registrar_reporte(
                empresa, 'SUI_FC', 'FC01', f'{fin.year}',
                resultado, 'CSV', request.user.get_full_name(),
            )

            return Response(resultado)
        except ValueError:
            return self._respuesta_error('Formato de fecha inválido. Use YYYY-MM-DD')
        except Exception as e:
            return self._respuesta_error(f'Error generando FC01: {str(e)}', 500)

    # ─── SUI: FC04 Subsidios ───

    @action(detail=False, methods=['post'], url_path='sui-fc04')
    def sui_fc04(self, request):
        """
        Genera SUI FC04 – Subsidios y Contribuciones.
        
        Body: { vigencia: 2024 }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            resultado = SUIExportService.generar_fc04(empresa, int(vigencia))

            self._registrar_reporte(
                empresa, 'SUI_FC', 'FC04', str(vigencia),
                resultado, 'CSV', request.user.get_full_name(),
            )

            return Response(resultado)
        except Exception as e:
            return self._respuesta_error(f'Error generando FC04: {str(e)}', 500)

    # ─── SUI: FC09 Costo de Ventas ───

    @action(detail=False, methods=['post'], url_path='sui-fc09')
    def sui_fc09(self, request):
        """
        Genera SUI FC09 – Costo de Ventas por Servicio.
        
        Body: { fecha_inicio: "2024-01-01", fecha_fin: "2024-12-31" }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        fecha_inicio = request.data.get('fecha_inicio')
        fecha_fin = request.data.get('fecha_fin')

        if not fecha_inicio or not fecha_fin:
            return self._respuesta_error('Se requieren fecha_inicio y fecha_fin')

        try:
            inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            fin = datetime.strptime(fecha_fin, '%Y-%m-%d').date()

            resultado = SUIExportService.generar_fc09(empresa, inicio, fin)

            self._registrar_reporte(
                empresa, 'SUI_FC', 'FC09', f'{fin.year}',
                resultado, 'CSV', request.user.get_full_name(),
            )

            return Response(resultado)
        except ValueError:
            return self._respuesta_error('Formato de fecha inválido. Use YYYY-MM-DD')
        except Exception as e:
            return self._respuesta_error(f'Error generando FC09: {str(e)}', 500)

    # ─── SUI: R414 ZIP (XBRL Express) ───

    @action(detail=False, methods=['post'], url_path='sui-r414-zip')
    def sui_r414_zip(self, request):
        """
        Genera paquete ZIP R414 para SUI/XBRL Express.

        Body: { vigencia: 2024, servicios: ["acueducto","alcantarillado","aseo"] }
        Returns: archivo ZIP con xlsx + xbrlt + xml + xbrl.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        servicios = request.data.get('servicios') or []

        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            resultado = XBRLGeneratorService.generar_sui_r414(
                empresa, int(vigencia), servicios
            )

            if not resultado.get('success'):
                return self._respuesta_error(resultado.get('message', 'Error'), 400)

            self._registrar_reporte(
                empresa, 'SUI_FC', 'R414_ZIP', str(vigencia),
                {'success': True, 'registros_count': resultado['metadata']['reglas_aplicadas']},
                'ZIP', request.user.get_full_name(),
            )

            response = HttpResponse(
                resultado['zip_bytes'],
                content_type='application/zip',
            )
            response['Content-Disposition'] = (
                f'attachment; filename="{resultado["nombre_archivo"]}"'
            )
            response['X-XBRL-Metadata'] = str(resultado['metadata'])
            return response

        except Exception as e:
            return self._respuesta_error(f'Error generando R414 ZIP: {str(e)}', 500)

    # ─── CHIP: CGN2025_005 Cambios Relevantes ───

    @action(detail=False, methods=['post'], url_path='chip-cambios-relevantes')
    def chip_cambios_relevantes(self, request):
        """
        Genera CGN2025_005_CAMBIOS_RELEVANTES_ESTADISTICAS_GFP.

        Body: { vigencia: 2024 }
        Detecta cambios >20% y >10 SMMLV entre vigencia y vigencia-1,
        sincroniza con tabla CambioRelevanteCGN y genera el .txt plano.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            resultado = ChipCambiosRelevantesService.generar_cgn2025_005(
                empresa, int(vigencia)
            )

            self._registrar_reporte(
                empresa, 'CHIP', 'CGN2025_005', str(vigencia),
                resultado, 'TXT', request.user.get_full_name(),
            )

            return Response(resultado)
        except Exception as e:
            return self._respuesta_error(f'Error generando CGN2025_005: {str(e)}', 500)

    @action(detail=False, methods=['post'], url_path='detectar-cambios-relevantes')
    def detectar_cambios_relevantes(self, request):
        """
        Solo detecta (sin generar archivo) los cambios significativos
        entre vigencia y vigencia-1. Útil para UI de revisión previa.

        Body: { vigencia: 2024 }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        if not vigencia:
            return self._respuesta_error('Se requiere la vigencia')

        try:
            cambios = ChipCambiosRelevantesService.detectar_cambios_significativos(
                empresa, int(vigencia)
            )
            return Response({
                'success': True,
                'vigencia': int(vigencia),
                'total': len(cambios),
                'cambios': cambios,
            })
        except Exception as e:
            return self._respuesta_error(f'Error detectando cambios: {str(e)}', 500)

    # ─── SUI: IFE Trimestral ZIP ───

    @action(detail=False, methods=['post'], url_path='sui-ife-zip')
    def sui_ife_zip(self, request):
        """
        Genera paquete ZIP IFE Trimestral para SUI/XBRL Express.

        Body: { vigencia: 2024, trimestre: 1|2|3|4 }
        Returns: archivo ZIP con xlsx + xbrlt + xml + xbrl.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        vigencia = request.data.get('vigencia')
        trimestre = request.data.get('trimestre')

        if not vigencia or not trimestre:
            return self._respuesta_error('Se requieren vigencia y trimestre')

        try:
            resultado = IFEGeneratorService.generar_ife(
                empresa, int(vigencia), int(trimestre)
            )

            if not resultado.get('success'):
                return self._respuesta_error(resultado.get('message', 'Error'), 400)

            self._registrar_reporte(
                empresa, 'SUI_FC', 'IFE_ZIP', f'{vigencia}-Q{trimestre}',
                {'success': True, 'registros_count': resultado['metadata']['reglas_aplicadas']},
                'ZIP', request.user.get_full_name(),
            )

            response = HttpResponse(
                resultado['zip_bytes'],
                content_type='application/zip',
            )
            response['Content-Disposition'] = (
                f'attachment; filename="{resultado["nombre_archivo"]}"'
            )
            return response

        except Exception as e:
            return self._respuesta_error(f'Error generando IFE ZIP: {str(e)}', 500)

    # ─── Dashboard de Reportes ───

    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """
        Resumen general del estado de reportes:
        - Total generados por plataforma
        - Próximos vencimientos
        - Pendientes y errores
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        from django.db.models import Count, Q

        # Conteos por plataforma
        conteos = ReporteGenerado.objects.filter(
            empresa=empresa
        ).values('plataforma').annotate(
            total=Count('id'),
            generados=Count('id', filter=Q(estado='GENERADO')),
            enviados=Count('id', filter=Q(estado='ENVIADO')),
            aceptados=Count('id', filter=Q(estado='ACEPTADO')),
            errores=Count('id', filter=Q(estado='ERROR')),
        ).order_by('plataforma')

        # Próximos vencimientos (30 días)
        from datetime import timedelta
        hoy = date.today()
        proximos = CalendarioReportes.objects.filter(
            empresa=empresa,
            completado=False,
            fecha_limite__gte=hoy,
            fecha_limite__lte=hoy + timedelta(days=30),
        ).order_by('fecha_limite')[:5]

        proximos_data = CalendarioReportesSerializer(proximos, many=True).data

        # Reportes con error pendientes
        errores = ReporteGenerado.objects.filter(
            empresa=empresa,
            estado='ERROR',
        ).order_by('-created_at')[:5]
        errores_data = ReporteGeneradoSerializer(errores, many=True).data

        # Último reporte generado
        ultimo = ReporteGenerado.objects.filter(
            empresa=empresa,
            estado='GENERADO',
        ).order_by('-fecha_generacion').first()
        ultimo_data = ReporteGeneradoSerializer(ultimo).data if ultimo else None

        return Response({
            'success': True,
            'data': {
                'resumen_plataformas': list(conteos),
                'proximos_vencimientos': proximos_data,
                'reportes_con_error': errores_data,
                'ultimo_generado': ultimo_data,
                'total_reportes': ReporteGenerado.objects.filter(empresa=empresa).count(),
            }
        })

    # ─── Calendario de vencimientos ───

    @action(detail=False, methods=['get'])
    def calendario(self, request):
        """
        Lista los vencimientos de reportes.
        
        Query params:
          ?vigencia=2024
          ?plataforma=CHIP_ICPC
          ?solo_pendientes=true
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        qs = CalendarioReportes.objects.filter(empresa=empresa)

        vigencia = request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(periodo__startswith=vigencia)

        plataforma = request.query_params.get('plataforma')
        if plataforma:
            qs = qs.filter(plataforma=plataforma)

        solo_pendientes = request.query_params.get('solo_pendientes')
        if solo_pendientes == 'true':
            qs = qs.filter(completado=False)

        qs = qs.order_by('fecha_limite')
        serializer = CalendarioReportesSerializer(qs, many=True)

        return Response({
            'success': True,
            'data': serializer.data,
            'total': qs.count(),
        })

    # ─── Historial de generaciones ───

    @action(detail=False, methods=['get'])
    def historial(self, request):
        """
        Lista historial de reportes generados.
        
        Query params:
          ?plataforma=CHIP_ICPC
          ?estado=GENERADO
          ?periodo=2024
          ?limit=20
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return self._respuesta_error('Empresa no encontrada', 404)

        qs = ReporteGenerado.objects.filter(empresa=empresa)

        plataforma = request.query_params.get('plataforma')
        if plataforma:
            qs = qs.filter(plataforma=plataforma)

        estado_filter = request.query_params.get('estado')
        if estado_filter:
            qs = qs.filter(estado=estado_filter)

        periodo = request.query_params.get('periodo')
        if periodo:
            qs = qs.filter(periodo__startswith=periodo)

        limit = int(request.query_params.get('limit', 20))
        qs = qs.order_by('-created_at')[:limit]

        serializer = ReporteGeneradoSerializer(qs, many=True)

        return Response({
            'success': True,
            'data': serializer.data,
        })


# ═══════════════════════════════════════════════
# CRUD ViewSets para modelos de datos maestros
# ═══════════════════════════════════════════════

class CentroServicioViewSet(ContabilidadBaseViewSet):
    """CRUD para Centros de Servicio (SUI)"""
    queryset = CentroServicio.objects.all()
    serializer_class = CentroServicioSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa)
        return self.queryset.none()


class EntidadPublicaCGNViewSet(ContabilidadBaseViewSet):
    """CRUD para Entidades Públicas CGN (catálogo compartido)"""
    queryset = EntidadPublicaCGN.objects.all()
    serializer_class = EntidadPublicaCGNSerializer

    from rest_framework.filters import SearchFilter
    filter_backends = [SearchFilter]
    search_fields = ['codigo_cgn', 'nombre', 'nit']


class OperacionReciprocaViewSet(ContabilidadBaseViewSet):
    """CRUD para Operaciones Recíprocas"""
    queryset = OperacionReciproca.objects.all()
    serializer_class = OperacionReciprocaSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(
                empresa=empresa
            ).select_related(
                'entidad_reciproca', 'cuenta', 'regla', 'comprobante'
            )
        return self.queryset.none()


class DeudorMorosoBDMEViewSet(ContabilidadBaseViewSet):
    """CRUD para Deudores Morosos BDME"""
    queryset = DeudorMorosoBDME.objects.all()
    serializer_class = DeudorMorosoBDMESerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa).prefetch_related('acuerdos_pago')
        return self.queryset.none()


class EvaluacionECICViewSet(ContabilidadBaseViewSet):
    """CRUD para Evaluaciones ECIC"""
    queryset = EvaluacionECIC.objects.all()
    serializer_class = EvaluacionECICSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa).prefetch_related('respuestas')
        return self.queryset.none()

    @action(detail=False, methods=['get'])
    def preguntas(self, request):
        """Lista todas las preguntas ECIC activas"""
        preguntas = PreguntaECIC.objects.filter(activa=True).order_by('orden')
        serializer = PreguntaECICSerializer(preguntas, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
            'total': preguntas.count(),
        })


class ReporteGeneradoViewSet(ContabilidadBaseViewSet):
    """CRUD para Reportes Generados (historial)"""
    queryset = ReporteGenerado.objects.all()
    serializer_class = ReporteGeneradoSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa).order_by('-created_at')
        return self.queryset.none()


class CalendarioReportesViewSet(ContabilidadBaseViewSet):
    """CRUD para Calendario de Reportes"""
    queryset = CalendarioReportes.objects.all()
    serializer_class = CalendarioReportesSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa).order_by('fecha_limite')
        return self.queryset.none()
