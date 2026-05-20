"""
URLs para API de Reportes Presupuestales
"""
from django.urls import path
from .views import (
    ReporteModificacionesIngresosView,
    ReporteModificacionesGastosView,
    ReporteEjecucionIngresosView,
    ReporteEjecucionGastosView,
    ReporteDisponibilidadPresupuestalView,
    ReporteRegistroPresupuestalView,
    SaldoActualizadoRubroView,
    VerificarDisponibilidadView,
    ExportarReporteModificacionesView,
    PreviewReporteModificacionesView,
    ReporteCDPsPorRubroView,
    ReporteRPsPorRubroView,
)
from .movimientos_mensuales_views import ReporteMovimientosMensualesView
from .contraloria_views import (
    ContraloriaF06ExportView,
    ContraloriaF06AExportView,
    ContraloriaF07ExportView,
    ContraloriaF07AExportView,
    ContraloriaF08AExportView,
    ContraloriaF08BExportView,
    ContraloriaF7B1ExportView,
    ContraloriaF7B2ExportView,
    ContraloriaF10ExportView,
    ContraloriaF11ExportView,
    ContraloriaListaFormatosView,
)
from .inpanut_views import reporte_inpanut
from . import documento_pdf_views

urlpatterns = [
    # Reportes de modificaciones (JSON)
    path(
        'modificaciones-ingresos/',
        ReporteModificacionesIngresosView.as_view(),
        name='reporte-modificaciones-ingresos'
    ),
    path(
        'modificaciones-gastos/',
        ReporteModificacionesGastosView.as_view(),
        name='reporte-modificaciones-gastos'
    ),
    
    # Reporte de ejecución de ingresos (JSON)
    path(
        'ejecucion-ingresos/',
        ReporteEjecucionIngresosView.as_view(),
        name='reporte-ejecucion-ingresos'
    ),
    
    # Reporte de ejecución de gastos (JSON)
    path(
        'ejecucion-gastos/',
        ReporteEjecucionGastosView.as_view(),
        name='reporte-ejecucion-gastos'
    ),
    
    # Reporte de disponibilidad presupuestal (JSON)
    path(
        'disponibilidad-presupuestal/',
        ReporteDisponibilidadPresupuestalView.as_view(),
        name='reporte-disponibilidad-presupuestal'
    ),
    
    # Reporte de registro presupuestal (JSON)
    path(
        'registro/',
        ReporteRegistroPresupuestalView.as_view(),
        name='reporte-registro-presupuestal'
    ),
    
    # Reporte de CDPs por rubro (JSON)
    path(
        'cdps-por-rubro/',
        ReporteCDPsPorRubroView.as_view(),
        name='reporte-cdps-por-rubro'
    ),
    
    # Reporte de RPs por rubro (JSON)
    path(
        'rps-por-rubro/',
        ReporteRPsPorRubroView.as_view(),
        name='reporte-rps-por-rubro'
    ),
    
    # Reporte de Movimientos y Saldos Mensuales (JSON)
    path(
        'movimientos-mensuales/',
        ReporteMovimientosMensualesView.as_view(),
        name='reporte-movimientos-mensuales'
    ),
    
    # Exportación de reportes (Excel/PDF)
    path(
        'presupuestales/modificaciones/',
        ExportarReporteModificacionesView.as_view(),
        name='exportar-reporte-modificaciones'
    ),
    
    # Vista previa de reportes
    path(
        'presupuestales/preview/',
        PreviewReporteModificacionesView.as_view(),
        name='preview-reporte-modificaciones'
    ),
    
    # Consulta de saldo actualizado (para CDPs, RPs, etc.)
    path(
        'saldo-rubro/<int:rubro_id>/',
        SaldoActualizadoRubroView.as_view(),
        name='saldo-actualizado-rubro'
    ),
    
    # Verificación de disponibilidad
    path(
        'verificar-disponibilidad/<int:rubro_id>/',
        VerificarDisponibilidadView.as_view(),
        name='verificar-disponibilidad'
    ),
    
    # =============================================
    # CONTRALORÍA - Formatos CSV para Rendición de Cuentas
    # =============================================
    path(
        'contraloria/',
        ContraloriaListaFormatosView.as_view(),
        name='contraloria-lista-formatos'
    ),
    path(
        'contraloria/f06/',
        ContraloriaF06ExportView.as_view(),
        name='contraloria-f06'
    ),
    path(
        'contraloria/f06a/',
        ContraloriaF06AExportView.as_view(),
        name='contraloria-f06a'
    ),
    path(
        'contraloria/f07/',
        ContraloriaF07ExportView.as_view(),
        name='contraloria-f07'
    ),
    path(
        'contraloria/f07a/',
        ContraloriaF07AExportView.as_view(),
        name='contraloria-f07a'
    ),
    path(
        'contraloria/f08a/',
        ContraloriaF08AExportView.as_view(),
        name='contraloria-f08a'
    ),
    path(
        'contraloria/f7b1/',
        ContraloriaF7B1ExportView.as_view(),
        name='contraloria-f7b1'
    ),
    path(
        'contraloria/f7b2/',
        ContraloriaF7B2ExportView.as_view(),
        name='contraloria-f7b2'
    ),
    path(
        'contraloria/f08b/',
        ContraloriaF08BExportView.as_view(),
        name='contraloria-f08b'
    ),
    path(
        'contraloria/f10/',
        ContraloriaF10ExportView.as_view(),
        name='contraloria-f10'
    ),
    path(
        'contraloria/f11/',
        ContraloriaF11ExportView.as_view(),
        name='contraloria-f11'
    ),

    # =============================================
    # INPANUT - Indicador de PAC No Utilizado
    # =============================================
    path(
        'inpanut/',
        reporte_inpanut,
        name='reporte-inpanut'
    ),

    # =============================================
    # DOCUMENTOS PDF INDIVIDUALES
    # =============================================
    path('documentos/cdp/<int:pk>/pdf/', documento_pdf_views.CDPDocumentoPDFView.as_view(), name='cdp-pdf'),
    path('documentos/rp/<int:pk>/pdf/', documento_pdf_views.RPDocumentoPDFView.as_view(), name='rp-pdf'),
    path('documentos/op/<int:pk>/pdf/', documento_pdf_views.OPDocumentoPDFView.as_view(), name='op-pdf'),
    path('documentos/pp/<int:pk>/pdf/', documento_pdf_views.PPDocumentoPDFView.as_view(), name='pp-pdf'),
]
