"""
Views para exportación de reportes de Contraloría (Rendición de Cuentas)

Formatos CSV siguiendo las especificaciones del SIA - Sistema Integral de Auditoría
de la Contraloría Departamental de Nariño.

Reglas generales CSV:
- Archivo de texto plano
- Nombre: Formato_AAAAMM_IDIDID.csv (aaaamm=vigencia, ididid=formato)
- Campos separados por coma
- Sin separador de miles, punto decimal
- Negativos con signo menos adelante (ej: -9000)
- Texto con comas va entre comillas dobles
- Fechas: YYYY/MM/DD
- Sin valor: "ND" para texto, 0 para numéricos
- Máximo 4096KB por archivo
"""
import csv
import calendar
from decimal import Decimal
from datetime import datetime, date
from io import StringIO

from django.http import HttpResponse
from django.db.models import Sum, Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from apps.presupuestal.infrastructure.models import (
    RubroPresupuestal,
    IngresoReconocido,
    IngresoRecaudado,
    DetalleModificacionPresupuestal,
    RegistroPresupuestal,
    RPDetalleRubro,
    PPDetalleRubro,
)


def get_periodo_corte(vigencia: int, mes: int):
    """
    Calcula las fechas de inicio y fin del período de corte.
    
    Args:
        vigencia: Año fiscal
        mes: Mes de corte (1-12)
        
    Returns:
        tuple: (fecha_desde, fecha_hasta) como strings 'YYYY-MM-DD'
    """
    # Fecha desde: 1 de enero de la vigencia
    fecha_desde = f"{vigencia}-01-01"
    
    # Fecha hasta: último día del mes seleccionado
    ultimo_dia = calendar.monthrange(vigencia, mes)[1]
    fecha_hasta = f"{vigencia}-{mes:02d}-{ultimo_dia:02d}"
    
    return fecha_desde, fecha_hasta


def format_decimal(value, decimals=2):
    """Formatea número decimal sin separador de miles"""
    if value is None:
        return "0"
    val = Decimal(str(value))
    if decimals == 0:
        return str(int(val))
    return f"{val:.{decimals}f}"


def format_date(date_value):
    """Formatea fecha en YYYY/MM/DD"""
    if date_value is None:
        return "ND"
    if isinstance(date_value, str):
        return date_value.replace('-', '/')
    return date_value.strftime('%Y/%m/%d')


def format_text(text):
    """Formatea texto - usa ND si está vacío, y escapa comas"""
    if text is None or str(text).strip() == '':
        return "ND"
    text = str(text)
    # Si contiene comas o comillas, encerrar en comillas dobles
    if ',' in text or '"' in text:
        text = text.replace('"', '""')  # Escapar comillas existentes
        return f'"{text}"'
    return text


def get_codigo_contraloria(rubro):
    """Obtiene el código de contraloría del rubro, o el CUIPO si no existe"""
    if rubro.contraloria and rubro.contraloria.strip():
        return rubro.contraloria.strip()
    # Fallback a CUIPO si no hay código de contraloría
    if rubro.cuipo and rubro.cuipo.strip():
        return rubro.cuipo.strip()
    # Si no hay ninguno, usar código completo sin puntos
    return rubro.codigo_completo.replace('.', '')


class ContraloriaF06ExportView(APIView):
    """
    FORMATO 6 - F06_AGR - Ejecución Presupuestal de Ingresos
    
    Columnas:
    A - Código Rubro Presupuestal (I) - Código Ingreso Presupuestal
    B - Nombre Rubro Presupuestal (C) - Carácter
    C - Presupuesto Inicial (D) - Numérico decimal
    D - Adiciones (D) - Numérico decimal
    E - Reducciones (D) - Numérico decimal
    F - Recaudos (D) - Numérico decimal
    """
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')  # Mes hasta el cual reportar (1-12)
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener empresa del usuario
        empresa = request.user.empresa
        
        # Calcular período de corte (desde 1 de enero hasta último día del mes seleccionado)
        fecha_desde, fecha_hasta = get_periodo_corte(vigencia, mes)
        
        # Obtener rubros de INGRESOS (tipo C = cuenta final)
        rubros = RubroPresupuestal.objects.filter(
            empresa=empresa,
            vigencia=vigencia,
            tipo_presupuesto='INGRESO',
            tipo='C',  # Solo cuentas finales
            activo=True
        ).order_by('codigo_completo')
        
        # Preparar CSV
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F06_AGR
        writer.writerow([
            'Codigo Rubro Presupuestal',
            'Nombre Rubro Presupuestal',
            'Presupuesto Inicial',
            'Adiciones',
            'Reducciones',
            'Recaudos'
        ])
        
        for rubro in rubros:
            codigo = get_codigo_contraloria(rubro)
            nombre = format_text(rubro.nombre_cuenta)
            
            presupuesto_inicial = rubro.presupuesto_inicial or Decimal('0')
            
            # Calcular adiciones del período (desde inicio año hasta mes seleccionado)
            adiciones = DetalleModificacionPresupuestal.objects.filter(
                rubro=rubro,
                presupuesto_afectado='INGRESOS',
                tipo_movimiento='AUMENTO',
                solicitud__estado='EJECUTADO',
                solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
                solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
            ).aggregate(
                total=Sum('monto')
            )['total'] or Decimal('0')
            
            # Calcular reducciones del período
            reducciones = DetalleModificacionPresupuestal.objects.filter(
                rubro=rubro,
                presupuesto_afectado='INGRESOS',
                tipo_movimiento='DISMINUCION',
                solicitud__estado='EJECUTADO',
                solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
                solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
            ).aggregate(
                total=Sum('monto')
            )['total'] or Decimal('0')
            
            # Calcular recaudos del período
            recaudos = IngresoRecaudado.objects.filter(
                rubro_ingreso=rubro,
                empresa=empresa,
                vigencia__anio=vigencia,
                fecha_recaudo__gte=fecha_desde,
                fecha_recaudo__lte=fecha_hasta,
                estado__in=['RECAUDADO', 'CONCILIADO']
            ).aggregate(
                total=Sum('valor_recaudado')
            )['total'] or Decimal('0')
            
            # Escribir fila
            writer.writerow([
                codigo,
                nombre,
                format_decimal(presupuesto_inicial),
                format_decimal(adiciones),
                format_decimal(reducciones),
                format_decimal(recaudos)
            ])
        
        # Crear respuesta HTTP con el archivo CSV
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F06_AGR.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF06AExportView(APIView):
    """
    FORMATO 6A - F06A_25_CDN - Relación de Ingresos
    
    Columnas:
    A - Código Presupuestal (I) - Código Ingreso Presupuestal
    B - Fecha De Recaudo (F) - Fecha YYYY/MM/DD
    C - Número De Recibo (C) - Carácter
    D - Recibido De (C) - Carácter
    E - Concepto Recaudo (C) - Carácter
    F - Valor (D) - Numérico decimal
    G - No.Cuenta Bancaria Destino (C) - Carácter
    H - Banco (C) - Código de banco (B1-B28)
    """
    
    BANCOS = {
        'BANCO DE OCCIDENTE': 'B1',
        'BANCO DE COLOMBIA': 'B2',
        'BANCOLOMBIA': 'B2',
        'BANCO POPULAR': 'B3',
        'BANCO AGRARIO': 'B4',
        'BANCO DE BOGOTA': 'B5',
        'DAVIVIENDA': 'B6',
        'COLMENA': 'B7',
        'AV VILLAS': 'B8',
        'BANCO CAJA SOCIAL': 'B9',
        'BANCO SANTANDER': 'B10',
        'COLPATRIA': 'B11',
        'BBVA': 'B12',
        'LLOYDS TSB BANK': 'B13',
        'MEGABANCO': 'B14',
        'CITIBANK': 'B15',
        'BOSTON BANK': 'B16',
        'BANCO UNION': 'B17',
        'BANCO TEQUENDAMA': 'B18',
        'BANCO SUPERIOR': 'B19',
        'BANCO SUDAMERIS': 'B20',
        'BANCO MERCANTIL': 'B21',
        'BANCO DE CREDITO': 'B22',
        'BANCO HSBC': 'B23',
        'COOMEVA FINANCIERA': 'B24',
        'COFINAL': 'B25',
        'COOACREMAT': 'B26',
        'FINAMERICA': 'B27',
        'OTROS': 'B28'
    }
    
    def get_codigo_banco(self, nombre_banco):
        """Obtiene el código de banco según la lista de la Contraloría"""
        if not nombre_banco:
            return 'B28'  # Otros
        
        nombre_upper = nombre_banco.upper()
        
        for banco, codigo in self.BANCOS.items():
            if banco in nombre_upper:
                return codigo
        
        return 'B28'  # Otros
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        # Calcular período de corte
        fecha_desde, fecha_hasta = get_periodo_corte(vigencia, mes)
        
        # Obtener recaudos del período
        recaudos = IngresoRecaudado.objects.filter(
            empresa=empresa,
            vigencia__anio=vigencia,
            fecha_recaudo__gte=fecha_desde,
            fecha_recaudo__lte=fecha_hasta,
            estado__in=['RECAUDADO', 'CONCILIADO']
        ).select_related(
            'ingreso_reconocido',
            'rubro_ingreso',
            'tercero'
        ).order_by('fecha_recaudo')
        
        # Preparar CSV
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F06A_25_CDN
        writer.writerow([
            'Codigo Presupuestal',
            'Fecha De Recaudo',
            'Numero De Recibo',
            'Recibido De',
            'Concepto Recaudo',
            'Valor',
            'No. Cuenta Bancaria Destino',
            'Banco'
        ])
        
        for recaudo in recaudos:
            rubro = recaudo.rubro_ingreso
            codigo = get_codigo_contraloria(rubro)
            
            fecha = format_date(recaudo.fecha_recaudo)
            numero_recibo = format_text(recaudo.numero_recaudo or recaudo.numero_transaccion)
            
            # Recibido de (tercero pagador)
            tercero = recaudo.tercero
            recibido_de = format_text(tercero.nombre if tercero else 'ND')
            
            concepto_text = format_text(recaudo.concepto)
            valor = format_decimal(recaudo.valor_recaudado)
            
            # Cuenta bancaria y banco
            cuenta_bancaria = format_text(recaudo.cuenta_bancaria)
            banco = self.get_codigo_banco(recaudo.banco)
            
            writer.writerow([
                codigo,
                fecha,
                numero_recibo,
                recibido_de,
                concepto_text,
                valor,
                cuenta_bancaria,
                banco
            ])
        
        # Crear respuesta
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F06A_25_CDN.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF07ExportView(APIView):
    """
    FORMATO 7 - F07_AGR - Ejecución Presupuestal de Gastos (13 columnas)
    
    Columnas:
    A - Código Rubro Presupuestal (G)
    B - Nombre Rubro Presupuestal (C)
    C - Código Del Programa (C)
    D - Apropiación Inicial (D)
    E - Crédito (D)
    F - Contracréditos (D)
    G - Aplazamientos (D)
    H - Desaplazamientos (D)
    I - Reducciones (D)
    J - Adiciones (D)
    K - Compromisos Registro Presupuestal (D)
    L - Obligaciones (D)
    M - Pagos (D)
    """
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        # Calcular período de corte
        fecha_desde, fecha_hasta = get_periodo_corte(vigencia, mes)
        
        # Rubros de GASTOS (cuentas finales)
        rubros = RubroPresupuestal.objects.filter(
            empresa=empresa,
            vigencia=vigencia,
            tipo_presupuesto='GASTO',
            tipo='C',
            activo=True
        ).order_by('codigo_completo')
        
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F07_AGR (13 columnas)
        writer.writerow([
            'Codigo Rubro Presupuestal',
            'Nombre Rubro Presupuestal',
            'Codigo Del Programa',
            'Apropiacion Inicial',
            'Credito',
            'Contracreditos',
            'Aplazamientos',
            'Desaplazamientos',
            'Reducciones',
            'Adiciones',
            'Compromisos Registro Presupuestal',
            'Obligaciones',
            'Pagos'
        ])
        
        for rubro in rubros:
            codigo = get_codigo_contraloria(rubro)
            nombre = format_text(rubro.nombre_cuenta)
            # Código del programa - usar código padre o ND
            codigo_programa = format_text(getattr(rubro, 'codigo_programa', None) or 'ND')
            presupuesto_inicial = rubro.presupuesto_inicial or Decimal('0')
            
            # Créditos (CREDITO, aumenta el rubro)
            creditos = DetalleModificacionPresupuestal.objects.filter(
                rubro=rubro,
                presupuesto_afectado='GASTOS',
                tipo_movimiento='CREDITO',
                solicitud__estado='EJECUTADO',
                solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
                solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
            ).aggregate(
                total=Sum('monto')
            )['total'] or Decimal('0')
            
            # Contracréditos (CONTRACREDITO, disminuye el rubro)
            contracreditos = DetalleModificacionPresupuestal.objects.filter(
                rubro=rubro,
                presupuesto_afectado='GASTOS',
                tipo_movimiento='CONTRACREDITO',
                solicitud__estado='EJECUTADO',
                solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
                solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
            ).aggregate(
                total=Sum('monto')
            )['total'] or Decimal('0')
            
            # Aplazamientos
            aplazamientos = DetalleModificacionPresupuestal.objects.filter(
                rubro=rubro,
                presupuesto_afectado='GASTOS',
                tipo_movimiento='APLAZAMIENTO',
                solicitud__estado='EJECUTADO',
                solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
                solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
            ).aggregate(
                total=Sum('monto')
            )['total'] or Decimal('0')
            
            # Desaplazamientos
            desaplazamientos = DetalleModificacionPresupuestal.objects.filter(
                rubro=rubro,
                presupuesto_afectado='GASTOS',
                tipo_movimiento='DESAPLAZAMIENTO',
                solicitud__estado='EJECUTADO',
                solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
                solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
            ).aggregate(
                total=Sum('monto')
            )['total'] or Decimal('0')
            
            # Reducciones (DISMINUCION para GASTOS)
            reducciones = DetalleModificacionPresupuestal.objects.filter(
                rubro=rubro,
                presupuesto_afectado='GASTOS',
                tipo_movimiento='DISMINUCION',
                solicitud__estado='EJECUTADO',
                solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
                solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
            ).aggregate(
                total=Sum('monto')
            )['total'] or Decimal('0')
            
            # Adiciones (AUMENTO para GASTOS)
            adiciones = DetalleModificacionPresupuestal.objects.filter(
                rubro=rubro,
                presupuesto_afectado='GASTOS',
                tipo_movimiento='AUMENTO',
                solicitud__estado='EJECUTADO',
                solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
                solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
            ).aggregate(
                total=Sum('monto')
            )['total'] or Decimal('0')
            
            # Compromisos (RPs expedidos)
            compromisos = RPDetalleRubro.objects.filter(
                rp__empresa=empresa,
                rp__vigencia_fiscal=vigencia,
                rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO'],
                rp__fecha_expedicion__gte=fecha_desde,
                rp__fecha_expedicion__lte=fecha_hasta,
                rubro_presupuestal=rubro
            ).aggregate(total=Sum('valor'))['total'] or Decimal('0')
            
            # Obligaciones (OPs causadas)
            from apps.presupuestal.infrastructure.models import OPDetalleRubro
            obligaciones = OPDetalleRubro.objects.filter(
                op__empresa=empresa,
                op__vigencia_fiscal=vigencia,
                op__estado__in=['CAUSADA', 'PAGADA'],
                op__fecha_causacion__gte=fecha_desde,
                op__fecha_causacion__lte=fecha_hasta,
                rubro_presupuestal=rubro
            ).aggregate(total=Sum('valor'))['total'] or Decimal('0')
            
            # Pagos (PPs confirmados)
            pagos = PPDetalleRubro.objects.filter(
                pp__empresa=empresa,
                pp__vigencia_fiscal=vigencia,
                pp__estado='PAGADO',
                pp__fecha_expedicion__gte=fecha_desde,
                pp__fecha_expedicion__lte=fecha_hasta,
                rubro_presupuestal=rubro
            ).aggregate(total=Sum('valor'))['total'] or Decimal('0')
            
            writer.writerow([
                codigo,
                nombre,
                codigo_programa,
                format_decimal(presupuesto_inicial),
                format_decimal(creditos),
                format_decimal(contracreditos),
                format_decimal(aplazamientos),
                format_decimal(desaplazamientos),
                format_decimal(reducciones),
                format_decimal(adiciones),
                format_decimal(compromisos),
                format_decimal(obligaciones),
                format_decimal(pagos)
            ])
        
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F07_AGR.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF07AExportView(APIView):
    """
    FORMATO 7A - F07A_25_CDN - Relación de Compromisos (10 columnas)
    
    Detalle de RPs expedidos durante el período con información del CDP
    
    Columnas:
    A - Código Rubro Presupuestal (G)
    B - Nombre Rubro Presupuestal (C)
    C - Número Del CDP (C)
    D - Fecha Del CDP (F) AAAA/MM/DD
    E - Valor Del CDP (D)
    F - Fecha De Registro Presupuestal (F) AAAA/MM/DD
    G - Valor Del Registro Presupuestal (D)
    H - Beneficiario (C)
    I - Cédula O NIT (N)
    J - Detalle Del Compromiso (C)
    """
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        # Calcular período de corte
        fecha_desde, fecha_hasta = get_periodo_corte(vigencia, mes)
        
        # Obtener detalles de RP con CDP
        from apps.presupuestal.infrastructure.models import RPDetalleCDP
        detalles_rp = RPDetalleRubro.objects.filter(
            rp__empresa=empresa,
            rp__vigencia_fiscal=vigencia,
            rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO'],
            rp__fecha_expedicion__gte=fecha_desde,
            rp__fecha_expedicion__lte=fecha_hasta
        ).select_related(
            'rp',
            'rp__beneficiario',
            'rubro_presupuestal'
        ).order_by('rp__fecha_expedicion')
        
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F07A_25_CDN (10 columnas)
        writer.writerow([
            'Codigo Rubro Presupuestal',
            'Nombre Rubro Presupuestal',
            'Numero Del Cdp',
            'Fecha Del Cdp',
            'Valor Del Cdp',
            'Fecha De Registro Presupuestal',
            'Valor Del Registro Presupuestal',
            'Beneficiario',
            'Cedula O Nit',
            'Detalle Del Compromiso'
        ])
        
        for detalle in detalles_rp:
            rp = detalle.rp
            rubro = detalle.rubro_presupuestal
            
            codigo = get_codigo_contraloria(rubro)
            nombre = format_text(rubro.nombre_cuenta)
            
            # Obtener CDP asociado al RP
            cdp_detalle = RPDetalleCDP.objects.filter(rp=rp).first()
            if cdp_detalle and cdp_detalle.cdp:
                cdp = cdp_detalle.cdp
                numero_cdp = format_text(cdp.numero_cdp)
                fecha_cdp = format_date(cdp.fecha_expedicion)
                valor_cdp = format_decimal(cdp.valor_total)
            else:
                numero_cdp = "ND"
                fecha_cdp = "ND"
                valor_cdp = "0"
            
            fecha_rp = format_date(rp.fecha_expedicion)
            valor_rp = format_decimal(detalle.valor)
            
            # Beneficiario
            beneficiario = rp.beneficiario
            nombre_beneficiario = format_text(beneficiario.nombre_completo if beneficiario else 'ND')
            documento = format_text(beneficiario.numero_identificacion if beneficiario else 'ND')
            
            detalle_compromiso = format_text(rp.objeto_contrato)
            
            writer.writerow([
                codigo,
                nombre,
                numero_cdp,
                fecha_cdp,
                valor_cdp,
                fecha_rp,
                valor_rp,
                nombre_beneficiario,
                documento,
                detalle_compromiso
            ])
        
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F07A_25_CDN.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF08AExportView(APIView):
    """
    FORMATO 8A - F08A_AGR - Modificaciones al Presupuesto de Ingresos (5 columnas)
    
    Columnas:
    A - Código Rubro Presupuestal (I) Ingreso
    B - Acto Administrativo (C)
    C - Fecha (F) AAAA/MM/DD
    D - Adición (D)
    E - Reducción (D)
    """
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        # Calcular período de corte
        fecha_desde, fecha_hasta = get_periodo_corte(vigencia, mes)
        
        # Obtener detalles de modificaciones de ingresos
        detalles = DetalleModificacionPresupuestal.objects.filter(
            empresa=empresa,
            presupuesto_afectado='INGRESOS',
            solicitud__estado='EJECUTADO',
            solicitud__vigencia_fiscal=vigencia,
            solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
            solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
        ).select_related(
            'rubro',
            'solicitud',
            'solicitud__acto_administrativo'
        ).order_by('solicitud__acto_administrativo__fecha_generacion')
        
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F08A_AGR (5 columnas)
        writer.writerow([
            'Codigo Rubro Presupuestal',
            'Acto Administrativo',
            'Fecha',
            'Adicion',
            'Reduccion'
        ])
        
        for detalle in detalles:
            rubro = detalle.rubro
            codigo = get_codigo_contraloria(rubro)
            
            # Acto administrativo
            acto = detalle.solicitud.acto_administrativo
            acto_text = format_text(f"{acto.tipo_acto} {acto.numero_acto}" if acto else 'ND')
            fecha = format_date(acto.fecha_generacion if acto else detalle.solicitud.created_at)
            
            # Determinar si es adición o reducción
            if detalle.tipo_movimiento == 'AUMENTO':
                adicion = format_decimal(detalle.monto)
                reduccion = "0"
            else:
                adicion = "0"
                reduccion = format_decimal(detalle.monto)
            
            writer.writerow([
                codigo,
                acto_text,
                fecha,
                adicion,
                reduccion
            ])
        
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F08A_AGR.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF7B1ExportView(APIView):
    """
    FORMATO F7B1 - F7B1_25_CDN - Relación de Pagos (16 columnas)
    
    Columnas:
    A - Fecha De Pago (F) AAAA/MM/DD
    B - Código Presupuestal (G)
    C - Tipo De Pago (C) TP1-TP5, C1-C12
    D - Fuente De Financiación (C) FF1-FF11
    E - No. De Comprobante (C)
    F - Beneficiario (C)
    G - Cédula O NIT (N)
    H - Detalle De Pago (C)
    I - Valor Comprobante De Pago (D)
    J - Descuentos Seg. Social (D)
    K - Descuentos Retenciones (D)
    L - Otros Descuentos (D)
    M - Neto Pagado (D)
    N - Banco (C) B1-B28
    O - No. De Cuenta (C)
    P - No. De Cheque O ND (C)
    """
    
    # Tipos de Pago según Contraloría
    TIPOS_PAGO = {
        'TP1': 'Nómina',
        'TP2': 'Contribuciones Inherentes a la Nómina',
        'TP3': 'Prestaciones Sociales',
        'TP4': 'Viáticos y Gastos de Transporte',
        'TP5': 'Servicio de la Deuda',
        'C1': 'Contratos de Prestación de Servicios',
        'C2': 'Consultorías',
        'C3': 'Mantenimiento y Reparación',
        'C4': 'Obra Pública',
        'C5': 'Compra Ventas y Suministro',
        'C6': 'Concesión',
        'C7': 'Comodatos',
        'C8': 'Arrendamientos',
        'C9': 'Seguros',
        'C10': 'Convenios',
        'C11': 'Empréstitos',
        'C12': 'Otros'
    }
    
    # Fuentes de Financiación según Contraloría
    FUENTES_FINANCIACION = {
        'FF1': 'Recursos Propios',
        'FF2': 'SGP Sector Educación',
        'FF3': 'SGP Sector Salud',
        'FF4': 'SGP Agua Potable y Saneamiento Básico',
        'FF5': 'SGP Recreación y Deporte',
        'FF6': 'SGP Cultura',
        'FF7': 'Convenios',
        'FF8': 'Asignaciones Especiales',
        'FF9': 'Créditos',
        'FF10': 'Otros',
        'FF11': 'Regalías'
    }
    
    BANCOS = {
        'BANCO DE OCCIDENTE': 'B1',
        'BANCOLOMBIA': 'B2',
        'BANCO POPULAR': 'B3',
        'BANCO AGRARIO': 'B4',
        'BANCO DE BOGOTA': 'B5',
        'DAVIVIENDA': 'B6',
        'COLMENA': 'B7',
        'AV VILLAS': 'B8',
        'BANCO CAJA SOCIAL': 'B9',
        'BANCO SANTANDER': 'B10',
        'COLPATRIA': 'B11',
        'BBVA': 'B12',
        'LLOYDS TSB BANK': 'B13',
        'MEGABANCO': 'B14',
        'CITIBANK': 'B15',
        'BOSTON BANK': 'B16',
        'BANCO UNION': 'B17',
        'BANCO TEQUENDAMA': 'B18',
        'BANCO SUPERIOR': 'B19',
        'BANCO SUDAMERIS': 'B20',
        'BANCO MERCANTIL': 'B21',
        'BANCO DE CREDITO': 'B22',
        'BANCO HSBC': 'B23',
        'COOMEVA FINANCIERA': 'B24',
        'COFINAL': 'B25',
        'COOACREMAT': 'B26',
        'FINAMERICA': 'B27',
        'OTROS': 'B28'
    }
    
    def get_codigo_banco(self, nombre_banco):
        if not nombre_banco:
            return 'B28'
        nombre_upper = nombre_banco.upper()
        for banco, codigo in self.BANCOS.items():
            if banco in nombre_upper:
                return codigo
        return 'B28'
    
    def get_tipo_pago(self, nombre_rubro):
        """
        Determina el tipo de pago basándose en el nombre del rubro.
        TP1-TP5 para gastos de nómina, prestaciones, etc.
        C1-C12 para contratos
        """
        if not nombre_rubro:
            return 'C12'
        
        nombre_upper = nombre_rubro.upper()
        
        # Nómina y personal
        if 'NOMINA' in nombre_upper or 'SALARIO' in nombre_upper or 'SUELDO' in nombre_upper:
            return 'TP1'
        if 'SEGURIDAD SOCIAL' in nombre_upper or 'PARAFISCAL' in nombre_upper or 'APORTES' in nombre_upper:
            return 'TP2'
        if 'PRESTACION' in nombre_upper or 'CESANTIA' in nombre_upper or 'PRIMA' in nombre_upper or 'VACACION' in nombre_upper:
            return 'TP3'
        if 'VIATICO' in nombre_upper or 'TRANSPORTE' in nombre_upper:
            return 'TP4'
        if 'DEUDA' in nombre_upper or 'INTERES' in nombre_upper or 'AMORTIZACION' in nombre_upper:
            return 'TP5'
        
        # Contratos
        if 'PRESTACION DE SERVICIO' in nombre_upper or 'HONORARIO' in nombre_upper:
            return 'C1'
        if 'CONSULTORIA' in nombre_upper or 'ASESORIA' in nombre_upper:
            return 'C2'
        if 'MANTENIMIENTO' in nombre_upper or 'REPARACION' in nombre_upper:
            return 'C3'
        if 'OBRA' in nombre_upper or 'CONSTRUCCION' in nombre_upper or 'INFRAESTRUCTURA' in nombre_upper:
            return 'C4'
        if 'COMPRA' in nombre_upper or 'SUMINISTRO' in nombre_upper or 'ADQUISICION' in nombre_upper:
            return 'C5'
        if 'ARRENDAMIENTO' in nombre_upper or 'ARRIENDO' in nombre_upper:
            return 'C8'
        if 'SEGURO' in nombre_upper or 'POLIZA' in nombre_upper:
            return 'C9'
        if 'CONVENIO' in nombre_upper:
            return 'C10'
        
        return 'C12'
    
    def get_fuente_financiacion(self, nombre_rubro):
        """
        Determina la fuente de financiación basándose en el nombre del rubro.
        """
        if not nombre_rubro:
            return 'FF1'
        
        nombre_upper = nombre_rubro.upper()
        
        if 'SGP' in nombre_upper or 'SISTEMA GENERAL DE PARTICIPACION' in nombre_upper:
            if 'EDUCACION' in nombre_upper:
                return 'FF2'
            if 'SALUD' in nombre_upper:
                return 'FF3'
            if 'AGUA' in nombre_upper or 'SANEAMIENTO' in nombre_upper:
                return 'FF4'
            if 'DEPORTE' in nombre_upper or 'RECREACION' in nombre_upper:
                return 'FF5'
            if 'CULTURA' in nombre_upper:
                return 'FF6'
            return 'FF2'
        
        if 'CONVENIO' in nombre_upper:
            return 'FF7'
        if 'REGALIA' in nombre_upper:
            return 'FF11'
        if 'CREDITO' in nombre_upper or 'EMPRESTITO' in nombre_upper:
            return 'FF9'
        
        return 'FF1'
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        # Calcular período de corte
        fecha_desde, fecha_hasta = get_periodo_corte(vigencia, mes)
        
        # Obtener detalles de PP
        detalles_pp = PPDetalleRubro.objects.filter(
            pp__empresa=empresa,
            pp__vigencia_fiscal=vigencia,
            pp__estado='PAGADO',
            pp__fecha_expedicion__gte=fecha_desde,
            pp__fecha_expedicion__lte=fecha_hasta
        ).select_related(
            'pp',
            'pp__op',
            'pp__op__rp',
            'pp__op__rp__beneficiario',
            'rubro_presupuestal'
        ).order_by('pp__fecha_expedicion')
        
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F7B1_25_CDN (16 columnas)
        writer.writerow([
            'Fecha De Pago',
            'Codigo Presupuestal',
            'Tipo De Pago',
            'Fuente De Financiacion',
            'No. De Comprobante',
            'Beneficiario',
            'Cedula O Nit',
            'Detalle De Pago',
            'Valor Comprobante De Pago',
            'Descuentos Seg. Social',
            'Descuentos Retenciones',
            'Otros Descuentos',
            'Neto Pagado',
            'Banco',
            'No. De Cuenta',
            'No. De Cheque O Nd'
        ])
        
        for detalle in detalles_pp:
            pp = detalle.pp
            rubro = detalle.rubro_presupuestal
            op = pp.op
            rp = op.rp if op else None
            beneficiario = rp.beneficiario if rp else None
            
            fecha_pago = format_date(pp.fecha_expedicion)
            codigo = get_codigo_contraloria(rubro)
            
            # Tipo de pago y fuente - determinar automáticamente basándose en el rubro
            tipo_pago = self.get_tipo_pago(rubro.nombre_cuenta if rubro else None)
            fuente = self.get_fuente_financiacion(rubro.nombre_cuenta if rubro else None)
            
            numero_comprobante = format_text(pp.numero_comprobante_pago or pp.numero_pp)
            nombre_beneficiario = format_text(beneficiario.nombre_completo if beneficiario else 'ND')
            documento = format_text(beneficiario.numero_identificacion if beneficiario else 'ND')
            detalle_pago = format_text(pp.concepto_pago)
            
            valor_comprobante = format_decimal(pp.valor_pago)
            desc_seg_social = format_decimal(getattr(pp, 'descuento_seguridad_social', 0))
            desc_retenciones = format_decimal(getattr(pp, 'descuento_retenciones', 0))
            otros_desc = format_decimal(getattr(pp, 'otros_descuentos', 0))
            
            # Calcular neto pagado
            neto = pp.valor_pago - Decimal(str(getattr(pp, 'descuento_seguridad_social', 0) or 0)) \
                   - Decimal(str(getattr(pp, 'descuento_retenciones', 0) or 0)) \
                   - Decimal(str(getattr(pp, 'otros_descuentos', 0) or 0))
            neto_pagado = format_decimal(neto)
            
            banco = self.get_codigo_banco(pp.banco)
            numero_cuenta = format_text(pp.numero_cuenta)
            numero_cheque = format_text(pp.numero_cheque or 'ND')
            
            writer.writerow([
                fecha_pago,
                codigo,
                tipo_pago,
                fuente,
                numero_comprobante,
                nombre_beneficiario,
                documento,
                detalle_pago,
                valor_comprobante,
                desc_seg_social,
                desc_retenciones,
                otros_desc,
                neto_pagado,
                banco,
                numero_cuenta,
                numero_cheque
            ])
        
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F7B1_25_CDN.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF7B2ExportView(APIView):
    """
    FORMATO F7B2 - F7B2_25_CDN - Relación de Pagos Sin Afectación PPTAL (11 columnas)
    
    Pagos que no afectan el presupuesto (aportes seguridad social, transferencias de fondos, etc.)
    
    Columnas:
    A - Fecha De Pago (F) AAAA/MM/DD
    B - No. De Comprobante (C)
    C - Beneficiario (C)
    D - Cédula O NIT (N)
    E - Detalle De Pago (C)
    F - Valor Comprobante De Pago (D)
    G - Descuentos (D)
    H - Neto Pagado (D)
    I - Banco (C) B1-B28
    J - No. De Cuenta (C)
    K - No. De Cheque O ND (C)
    """
    
    BANCOS = {
        'BANCO DE OCCIDENTE': 'B1',
        'BANCOLOMBIA': 'B2',
        'BANCO POPULAR': 'B3',
        'BANCO AGRARIO': 'B4',
        'BANCO DE BOGOTA': 'B5',
        'DAVIVIENDA': 'B6',
        'COLMENA': 'B7',
        'AV VILLAS': 'B8',
        'BANCO CAJA SOCIAL': 'B9',
        'BANCO SANTANDER': 'B10',
        'COLPATRIA': 'B11',
        'BBVA': 'B12',
        'LLOYDS TSB BANK': 'B13',
        'MEGABANCO': 'B14',
        'CITIBANK': 'B15',
        'BOSTON BANK': 'B16',
        'BANCO UNION': 'B17',
        'BANCO TEQUENDAMA': 'B18',
        'BANCO SUPERIOR': 'B19',
        'BANCO SUDAMERIS': 'B20',
        'BANCO MERCANTIL': 'B21',
        'BANCO DE CREDITO': 'B22',
        'BANCO HSBC': 'B23',
        'COOMEVA FINANCIERA': 'B24',
        'COFINAL': 'B25',
        'COOACREMAT': 'B26',
        'FINAMERICA': 'B27',
        'OTROS': 'B28'
    }
    
    def get_codigo_banco(self, nombre_banco):
        if not nombre_banco:
            return 'B28'
        nombre_upper = nombre_banco.upper()
        for banco, codigo in self.BANCOS.items():
            if banco in nombre_upper:
                return codigo
        return 'B28'
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F7B2_25_CDN (11 columnas)
        writer.writerow([
            'Fecha De Pago',
            'No. De Comprobante',
            'Beneficiario',
            'Cedula O Nit',
            'Detalle De Pago',
            'Valor Comprobante De Pago',
            'Descuentos',
            'Neto Pagado',
            'Banco',
            'No. De Cuenta',
            'No. De Cheque O Nd'
        ])
        
        # NOTA: Este formato es para pagos sin afectación presupuestal
        # Actualmente el sistema no tiene un modelo específico para esto
        # Se genera el archivo con encabezados pero sin datos
        # hasta que se implemente el modelo correspondiente
        
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F7B2_25_CDN.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF08BExportView(APIView):
    """
    FORMATO 8B - F08B_AGR - Modificaciones al Presupuesto de Egresos (9 columnas)
    
    Columnas:
    A - Código Rubro Presupuestal (G) Gasto
    B - Acto Administrativo (C)
    C - Fecha (F) AAAA/MM/DD
    D - Adición (D)
    E - Reducción (D)
    F - Crédito (D)
    G - Contracrédito (D)
    H - Aplazamiento (D)
    I - Desaplazamiento (D)
    """
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        # Calcular período de corte
        fecha_desde, fecha_hasta = get_periodo_corte(vigencia, mes)
        
        # Obtener detalles de modificaciones de gastos
        detalles = DetalleModificacionPresupuestal.objects.filter(
            empresa=empresa,
            presupuesto_afectado='GASTOS',
            solicitud__estado='EJECUTADO',
            solicitud__vigencia_fiscal=vigencia,
            solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde,
            solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta
        ).select_related(
            'rubro',
            'solicitud',
            'solicitud__acto_administrativo'
        ).order_by('solicitud__acto_administrativo__fecha_generacion')
        
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F08B_AGR (9 columnas)
        writer.writerow([
            'Codigo Rubro Presupuestal',
            'Acto Administrativo',
            'Fecha',
            'Adicion',
            'Reduccion',
            'Credito',
            'Contracredito',
            'Aplazamiento',
            'Desaplazamiento'
        ])
        
        for detalle in detalles:
            rubro = detalle.rubro
            codigo = get_codigo_contraloria(rubro)
            
            # Acto administrativo
            acto = detalle.solicitud.acto_administrativo
            acto_text = format_text(f"{acto.tipo_acto} {acto.numero_acto}" if acto else 'ND')
            fecha = format_date(acto.fecha_generacion if acto else detalle.solicitud.created_at)
            
            # Inicializar todos los valores en 0
            adicion = Decimal('0')
            reduccion = Decimal('0')
            credito = Decimal('0')
            contracredito = Decimal('0')
            aplazamiento = Decimal('0')
            desaplazamiento = Decimal('0')
            
            # Asignar según tipo de movimiento
            if detalle.tipo_movimiento == 'AUMENTO':
                adicion = detalle.monto
            elif detalle.tipo_movimiento == 'DISMINUCION':
                reduccion = detalle.monto
            elif detalle.tipo_movimiento == 'CREDITO':
                credito = detalle.monto
            elif detalle.tipo_movimiento == 'CONTRACREDITO':
                contracredito = detalle.monto
            elif detalle.tipo_movimiento == 'APLAZAMIENTO':
                aplazamiento = detalle.monto
            elif detalle.tipo_movimiento == 'DESAPLAZAMIENTO':
                desaplazamiento = detalle.monto
            
            writer.writerow([
                codigo,
                acto_text,
                fecha,
                format_decimal(adicion),
                format_decimal(reduccion),
                format_decimal(credito),
                format_decimal(contracredito),
                format_decimal(aplazamiento),
                format_decimal(desaplazamiento)
            ])
        
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F08B_AGR.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF10ExportView(APIView):
    """
    FORMATO F10 - F10_25_CDN - Ejecución Reserva Presupuestal (9 columnas)
    
    Columnas:
    A - Código Rubro Presupuestal (G) Gasto
    B - Nombre Rubro Presupuestal (C)
    C - Vigencia De La Reserva Constituida (Año) (N)
    D - Valor Reserva Constituida (D)
    E - No.Acta De Modificación O Cancelación De La Reserva (C)
    F - Fecha Del Acta (F) AAAA/MM/DD
    G - Valor De La Modificación (D)
    H - Valor Reserva Definitiva (D)
    I - Valor Pagado (D)
    """
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F10_25_CDN (9 columnas)
        writer.writerow([
            'Codigo Rubro Presupuestal',
            'Nombre Rubro Presupuestal',
            'Vigencia De La Reserva Constituida (Ano)',
            'Valor Reserva Constituida',
            'No.Acta De Modificacion O Cancelacion De La Reserva',
            'Fecha Del Acta',
            'Valor De La Modificacion',
            'Valor Reserva Definitiva',
            'Valor Pagado'
        ])
        
        # NOTA: Este formato requiere el modelo de Reservas Presupuestales
        # Actualmente genera archivo con encabezados pero sin datos
        # hasta que se implemente el módulo de Reservas
        
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F10_25_CDN.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaF11ExportView(APIView):
    """
    FORMATO F11 - F11_25_CDN - Cuentas Por Pagar (16 columnas)
    
    Determina el comportamiento de pagos de compromisos ejecutados y no cancelados
    durante la vigencia fiscal anterior (Cuentas por Pagar).
    
    Columnas:
    A - Código Rubro Presupuestal (G) Gasto
    B - Descripción Del Rubro (C)
    C - Cuenta Por Pagar Constituida (D)
    D - Fecha De Pago (F) AAAA/MM/DD
    E - No. De Comprobante (C)
    F - Beneficiario (C)
    G - Cédula O NIT (N)
    H - Detalle De Pago (C)
    I - Valor Comprobante De Pago (D)
    J - Descuentos Seg. Social (D)
    K - Descuentos Retenciones (D)
    L - Otros Descuentos (D)
    M - Neto Pagado (D)
    N - Banco (C) B1-B28
    O - No. De Cuenta (C)
    P - No. De Cheque O ND (C)
    """
    
    BANCOS = {
        'BANCO DE OCCIDENTE': 'B1',
        'BANCOLOMBIA': 'B2',
        'BANCO POPULAR': 'B3',
        'BANCO AGRARIO': 'B4',
        'BANCO DE BOGOTA': 'B5',
        'DAVIVIENDA': 'B6',
        'COLMENA': 'B7',
        'AV VILLAS': 'B8',
        'BANCO CAJA SOCIAL': 'B9',
        'BANCO SANTANDER': 'B10',
        'COLPATRIA': 'B11',
        'BBVA': 'B12',
        'LLOYDS TSB BANK': 'B13',
        'MEGABANCO': 'B14',
        'CITIBANK': 'B15',
        'BOSTON BANK': 'B16',
        'BANCO UNION': 'B17',
        'BANCO TEQUENDAMA': 'B18',
        'BANCO SUPERIOR': 'B19',
        'BANCO SUDAMERIS': 'B20',
        'BANCO MERCANTIL': 'B21',
        'BANCO DE CREDITO': 'B22',
        'BANCO HSBC': 'B23',
        'COOMEVA FINANCIERA': 'B24',
        'COFINAL': 'B25',
        'COOACREMAT': 'B26',
        'FINAMERICA': 'B27',
        'OTROS': 'B28'
    }
    
    def get_codigo_banco(self, nombre_banco):
        if not nombre_banco:
            return 'B28'
        nombre_upper = nombre_banco.upper()
        for banco, codigo in self.BANCOS.items():
            if banco in nombre_upper:
                return codigo
        return 'B28'
    
    def get(self, request):
        vigencia = request.query_params.get('vigencia')
        mes = request.query_params.get('mes')
        
        if not vigencia:
            return Response(
                {"error": "Se requiere el parámetro 'vigencia'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia = int(vigencia)
            mes = int(mes) if mes else 12
        except ValueError:
            return Response(
                {"error": "Parámetros inválidos"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = request.user.empresa
        
        # Calcular período de corte
        fecha_desde, fecha_hasta = get_periodo_corte(vigencia, mes)
        
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Escribir encabezados según F11_25_CDN (16 columnas)
        writer.writerow([
            'Codigo Rubro Presupuestal',
            'Descripcion Del Rubro',
            'Cuenta Por Pagar Constituida',
            'Fecha De Pago',
            'No. De Comprobante',
            'Beneficiario',
            'Cedula O Nit',
            'Detalle De Pago',
            'Valor Comprobante De Pago',
            'Descuentos Seg. Social',
            'Descuentos Retenciones',
            'Otros Descuentos',
            'Neto Pagado',
            'Banco',
            'No. De Cuenta',
            'No. De Cheque O Nd'
        ])
        
        # Cuentas por Pagar: Pagos realizados en la vigencia actual
        # sobre Obligaciones (OPs) de vigencias anteriores
        # Es decir: PP.vigencia = vigencia actual, OP.vigencia < vigencia actual
        detalles_pp = PPDetalleRubro.objects.filter(
            pp__empresa=empresa,
            pp__vigencia_fiscal=vigencia,  # Pago en vigencia actual
            pp__estado='PAGADO',
            pp__fecha_expedicion__gte=fecha_desde,
            pp__fecha_expedicion__lte=fecha_hasta,
            pp__op__vigencia_fiscal__lt=vigencia  # OP de vigencia anterior
        ).select_related(
            'pp',
            'pp__op',
            'pp__op__rp',
            'pp__op__rp__beneficiario',
            'rubro_presupuestal'
        ).order_by('pp__fecha_expedicion')
        
        for detalle in detalles_pp:
            pp = detalle.pp
            rubro = detalle.rubro_presupuestal
            op = pp.op
            rp = op.rp if op else None
            beneficiario = rp.beneficiario if rp else None
            
            codigo = get_codigo_contraloria(rubro)
            descripcion_rubro = format_text(rubro.nombre_cuenta)
            
            # Cuenta por pagar constituida = valor de la OP original
            cuenta_por_pagar = format_decimal(op.valor_total if op else 0)
            
            fecha_pago = format_date(pp.fecha_expedicion)
            numero_comprobante = format_text(pp.numero_comprobante_pago or pp.numero_pp)
            nombre_beneficiario = format_text(beneficiario.nombre_completo if beneficiario else 'ND')
            documento = format_text(beneficiario.numero_identificacion if beneficiario else 'ND')
            detalle_pago = format_text(pp.concepto_pago)
            
            valor_comprobante = format_decimal(pp.valor_pago)
            desc_seg_social = format_decimal(getattr(pp, 'descuento_seguridad_social', 0))
            desc_retenciones = format_decimal(getattr(pp, 'descuento_retenciones', 0))
            otros_desc = format_decimal(getattr(pp, 'otros_descuentos', 0))
            
            # Calcular neto pagado
            neto = pp.valor_pago - Decimal(str(getattr(pp, 'descuento_seguridad_social', 0) or 0)) \
                   - Decimal(str(getattr(pp, 'descuento_retenciones', 0) or 0)) \
                   - Decimal(str(getattr(pp, 'otros_descuentos', 0) or 0))
            neto_pagado = format_decimal(neto)
            
            banco = self.get_codigo_banco(pp.banco)
            numero_cuenta = format_text(pp.numero_cuenta)
            numero_cheque = format_text(pp.numero_cheque or 'ND')
            
            writer.writerow([
                codigo,
                descripcion_rubro,
                cuenta_por_pagar,
                fecha_pago,
                numero_comprobante,
                nombre_beneficiario,
                documento,
                detalle_pago,
                valor_comprobante,
                desc_seg_social,
                desc_retenciones,
                otros_desc,
                neto_pagado,
                banco,
                numero_cuenta,
                numero_cheque
            ])
        
        vigencia_str = f"{vigencia}{mes:02d}"
        filename = f"Formato_{vigencia_str}_F11_25_CDN.csv"
        
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response


class ContraloriaListaFormatosView(APIView):
    """
    Lista de formatos disponibles para la Contraloría
    """
    
    def get(self, request):
        formatos = [
            {
                'id': 'F06_AGR',
                'nombre': 'FORMATO 6. Ejecución Presupuestal de Ingresos',
                'descripcion': 'Presupuesto inicial, adiciones, reducciones y recaudos por rubro',
                'columnas': 6,
                'endpoint': '/presupuestal/reportes/contraloria/f06/',
                'tipo': 'ingresos'
            },
            {
                'id': 'F06A_25_CDN',
                'nombre': 'FORMATO 6A. Relación de Ingresos',
                'descripcion': 'Detalle de cada recaudo: fecha, tercero, valor, banco',
                'columnas': 8,
                'endpoint': '/presupuestal/reportes/contraloria/f06a/',
                'tipo': 'ingresos'
            },
            {
                'id': 'F07_AGR',
                'nombre': 'FORMATO 7. Ejecución Presupuestal de Gastos',
                'descripcion': 'Apropiación, modificaciones, compromisos, obligaciones y pagos',
                'columnas': 13,
                'endpoint': '/presupuestal/reportes/contraloria/f07/',
                'tipo': 'gastos'
            },
            {
                'id': 'F07A_25_CDN',
                'nombre': 'FORMATO 7A. Relación de Compromisos',
                'descripcion': 'Detalle de RPs con información del CDP asociado',
                'columnas': 10,
                'endpoint': '/presupuestal/reportes/contraloria/f07a/',
                'tipo': 'gastos'
            },
            {
                'id': 'F08A_AGR',
                'nombre': 'FORMATO 8A. Modificaciones al Presupuesto de Ingresos',
                'descripcion': 'Historial de modificaciones por acto administrativo',
                'columnas': 5,
                'endpoint': '/presupuestal/reportes/contraloria/f08a/',
                'tipo': 'ingresos'
            },
            {
                'id': 'F08B_AGR',
                'nombre': 'FORMATO 8B. Modificaciones al Presupuesto de Egresos',
                'descripcion': 'Adiciones, reducciones, créditos, contracréditos, aplazamientos',
                'columnas': 9,
                'endpoint': '/presupuestal/reportes/contraloria/f08b/',
                'tipo': 'gastos'
            },
            {
                'id': 'F7B1_25_CDN',
                'nombre': 'FORMATO 7B1. Relación de Pagos',
                'descripcion': 'Detalle completo de pagos: beneficiario, descuentos, banco',
                'columnas': 16,
                'endpoint': '/presupuestal/reportes/contraloria/f7b1/',
                'tipo': 'gastos'
            },
            {
                'id': 'F7B2_25_CDN',
                'nombre': 'FORMATO 7B2. Pagos Sin Afectación Presupuestal',
                'descripcion': 'Pagos de aportes, transferencias y otros sin afectación',
                'columnas': 11,
                'endpoint': '/presupuestal/reportes/contraloria/f7b2/',
                'tipo': 'gastos'
            },
            {
                'id': 'F10_25_CDN',
                'nombre': 'FORMATO 10. Ejecución Reserva Presupuestal',
                'descripcion': 'Reservas constituidas, modificaciones y pagos',
                'columnas': 9,
                'endpoint': '/presupuestal/reportes/contraloria/f10/',
                'tipo': 'gastos'
            },
            {
                'id': 'F11_25_CDN',
                'nombre': 'FORMATO 11. Cuentas Por Pagar',
                'descripcion': 'Pagos de compromisos de vigencia anterior',
                'columnas': 16,
                'endpoint': '/presupuestal/reportes/contraloria/f11/',
                'tipo': 'gastos'
            }
        ]
        
        return Response({
            'titulo': 'Formatos de Rendición de Cuentas - Contraloría',
            'descripcion': 'Formatos CSV para el Sistema Integral de Auditoría (SIA)',
            'formatos': formatos
        })


