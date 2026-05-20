from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from apps.comun.utils.money import m2
from datetime import date, timedelta
from calendar import monthrange

from .models import CentroCostoCatalogo, DistribucionCentroCostoVigencia, FestivoEmpresa, TipoFestivo, ConfigEstampilla, ConfigRetencionTributaria
from .serializers import (
    CentroCostoCatalogoSerializer,
    DistribucionCentroCostoVigenciaSerializer,
    GuardarDistribucionSerializer,
    FestivoNacionalSerializer,
    FestivoEmpresaSerializer,
    ValidarFechaResponseSerializer,
    CalcularDiasHabilesSerializer,
    CalcularDiasHabilesResponseSerializer,
    ContarDiasHabilesSerializer,
    ContarDiasHabilesResponseSerializer,
    CalendarioMesSerializer,
    ConfigEstampillaSerializer,
    ConfigRetencionTributariaSerializer,
)
from apps.comun.models import VigenciaFiscal
from apps.comun.utils import festivos_colombianos, dias_laborales


class CentroCostoCatalogoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CentroCostoCatalogo.objects.filter(activo=True)
    serializer_class = CentroCostoCatalogoSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def por_tipo_entidad(self, request):
        tipo = request.query_params.get('tipo', 'PUBLICA')
        if tipo == 'EICE':
            centros = self.queryset
        else:
            centros = self.queryset.filter(codigo='ADM')
        serializer = self.get_serializer(centros, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def servicios_publicos(self, request):
        centros = self.queryset.filter(es_servicio_publico=True)
        serializer = self.get_serializer(centros, many=True)
        return Response(serializer.data)


class DistribucionCentroCostoVigenciaViewSet(viewsets.ModelViewSet):
    queryset = DistribucionCentroCostoVigencia.objects.select_related(
        'centro_costo', 'empresa', 'vigencia'
    )
    serializer_class = DistribucionCentroCostoVigenciaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        empresa = getattr(self.request.user, 'empresa', None)
        if empresa:
            qs = qs.filter(empresa=empresa)
        vigencia_id = self.request.query_params.get('vigencia')
        if vigencia_id:
            qs = qs.filter(vigencia_id=vigencia_id)
        return qs

    @action(detail=False, methods=['get'])
    def distribucion_vigencia(self, request):
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response({'error': 'Usuario sin empresa'}, status=400)
        vigencia_id = request.query_params.get('vigencia')
        if not vigencia_id:
            return Response({'error': 'Parametro vigencia requerido'}, status=400)
        configuraciones = DistribucionCentroCostoVigencia.objects.filter(
            empresa=empresa,
            vigencia_id=vigencia_id,
            centro_costo__es_servicio_publico=True
        ).select_related('centro_costo')
        distribucion = []
        total = 0
        for c in configuraciones:
            distribucion.append({
                'centro_costo_id': c.centro_costo.id,
                'codigo': c.centro_costo.codigo,
                'nombre': c.centro_costo.nombre,
                'activo': c.activo,
                'porcentaje': m2(c.porcentaje_aporte),
            })
            if c.activo:
                total += float(c.porcentaje_aporte)
        try:
            vigencia = VigenciaFiscal.objects.get(pk=vigencia_id)
            vigencia_anio = vigencia.anio
        except VigenciaFiscal.DoesNotExist:
            vigencia_anio = None
        return Response({
            'vigencia_id': int(vigencia_id),
            'vigencia_anio': vigencia_anio,
            'empresa_id': empresa.id,
            'distribucion': distribucion,
            'total_porcentaje': round(total, 2),
            'es_valido': round(total, 2) == 100.0 and len(distribucion) > 0,
        })

    @action(detail=False, methods=['post'])
    def guardar_distribucion(self, request):
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response({'error': 'Usuario sin empresa'}, status=400)
        serializer = GuardarDistribucionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
        vigencia_id = serializer.validated_data['vigencia_id']
        centros = serializer.validated_data['centros']
        for centro_data in centros:
            DistribucionCentroCostoVigencia.objects.update_or_create(
                empresa=empresa,
                vigencia_id=vigencia_id,
                centro_costo_id=centro_data['centro_costo_id'],
                defaults={
                    'activo': centro_data.get('activo', True),
                    'porcentaje_aporte': centro_data['porcentaje_aporte'],
                }
            )
        return Response({'message': 'Configuracion guardada correctamente'})

    @action(detail=False, methods=['post'])
    def copiar_de_vigencia(self, request):
        empresa = getattr(request.user, 'empresa', None)
        if not empresa:
            return Response({'error': 'Usuario sin empresa'}, status=400)
        vigencia_origen_id = request.data.get('vigencia_origen_id')
        vigencia_destino_id = request.data.get('vigencia_destino_id')
        if not vigencia_origen_id or not vigencia_destino_id:
            return Response({'error': 'Se requieren vigencia_origen_id y vigencia_destino_id'}, status=400)
        origenes = DistribucionCentroCostoVigencia.objects.filter(
            empresa=empresa, vigencia_id=vigencia_origen_id
        )
        copiadas = 0
        for orig in origenes:
            DistribucionCentroCostoVigencia.objects.update_or_create(
                empresa=empresa,
                vigencia_id=vigencia_destino_id,
                centro_costo=orig.centro_costo,
                defaults={'activo': orig.activo, 'porcentaje_aporte': orig.porcentaje_aporte}
            )
            copiadas += 1
        return Response({'message': f'{copiadas} registros copiados correctamente', 'copiadas': copiadas})


class FestivoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de festivos y días hábiles.

    Endpoints:
    - GET /festivos/nacionales/?año=2026 - Lista festivos nacionales
    - GET /festivos/empresa/ - Lista festivos de la empresa
    - POST /festivos/empresa/ - Crear festivo de empresa
    - GET /festivos/validar/?fecha=2026-03-10 - Validar si fecha es hábil
    - POST /festivos/calcular-dias/ - Calcular fecha + N días hábiles
    - POST /festivos/contar-dias/ - Contar días hábiles entre fechas
    - GET /festivos/calendario/?año=2026&mes=3 - Días hábiles del mes
    """
    queryset = FestivoEmpresa.objects.select_related('empresa')
    serializer_class = FestivoEmpresaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filtrar por empresa del usuario autenticado"""
        qs = super().get_queryset()
        empresa = getattr(self.request.user, 'empresa', None)
        if empresa:
            qs = qs.filter(empresa=empresa)
        return qs.filter(activo=True)

    def perform_create(self, serializer):
        """Asignar empresa del usuario al crear"""
        empresa = getattr(self.request.user, 'empresa', None)
        serializer.save(empresa=empresa)

    def perform_update(self, serializer):
        """Asignar empresa al actualizar si no está establecida"""
        empresa = getattr(self.request.user, 'empresa', None)
        serializer.save(empresa=empresa)

    # ==========================================
    # FESTIVOS NACIONALES
    # ==========================================

    @action(detail=False, methods=['get'], url_path='nacionales')
    def nacionales(self, request):
        """Lista todos los festivos nacionales de Colombia para un año."""
        from apps.comun.utils.empresa_context import get_vigencia_activa
        año_param = request.query_params.get('año')
        año = int(año_param) if año_param else (get_vigencia_activa(request) or date.today().year)

        festivos = self._obtener_festivos_nacionales(año)

        serializer = FestivoNacionalSerializer(festivos, many=True)
        return Response({
            'año': año,
            'total': len(festivos),
            'festivos': serializer.data
        })

    # ==========================================
    # TODOS LOS FESTIVOS (NACIONALES + EMPRESA)
    # ==========================================

    @action(detail=False, methods=['get'], url_path='todos')
    def todos(self, request):
        """Lista todos los festivos (nacionales + empresa) para un año."""
        from apps.comun.utils.empresa_context import get_vigencia_activa
        año_param = request.query_params.get('año')
        año = int(año_param) if año_param else (get_vigencia_activa(request) or date.today().year)

        festivos = self._obtener_todos_festivos(año)

        serializer = FestivoNacionalSerializer(festivos, many=True)
        return Response({
            'año': año,
            'total': len(festivos),
            'festivos': serializer.data
        })

    # ==========================================
    # VALIDACIÓN DE FECHAS
    # ==========================================

    @action(detail=False, methods=['get'], url_path='validar')
    def validar(self, request):
        """Valida si una fecha es día hábil y retorna información."""
        fecha_str = request.query_params.get('fecha')
        if not fecha_str:
            return Response(
                {'error': 'El parámetro fecha es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            fecha = date.fromisoformat(fecha_str)
        except ValueError:
            return Response(
                {'error': 'Formato de fecha inválido. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )

        info = self._obtener_info_fecha(fecha)

        # Agregar sugerencia si no es hábil
        if not info['es_dia_habil']:
            siguiente = self._siguiente_dia_habil(fecha)
            info['fecha_sugerida'] = siguiente.isoformat()

        serializer = ValidarFechaResponseSerializer(data=info)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)

    # ==========================================
    # CÁLCULO DE DÍAS HÁBILES
    # ==========================================

    @action(detail=False, methods=['post'], url_path='calcular-dias')
    def calcular_dias(self, request):
        """
        Calcula la fecha resultante de agregar N días hábiles.

        Ejemplo: fecha_inicio=2026-03-10, dias=5 → 2026-03-17
        """
        serializer = CalcularDiasHabilesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        fecha_inicio = serializer.validated_data['fecha_inicio']
        dias = serializer.validated_data['dias']

        fecha_resultado = self._agregar_dias_habiles(fecha_inicio, dias)
        info_resultado = self._obtener_info_fecha(fecha_resultado)

        response_data = {
            'fecha_inicio': fecha_inicio.isoformat(),
            'dias_habiles': dias,
            'fecha_resultado': fecha_resultado.isoformat(),
            'info_resultado': info_resultado
        }

        serializer = CalcularDiasHabilesResponseSerializer(data=response_data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='contar-dias')
    def contar_dias(self, request):
        """
        Cuenta los días hábiles entre dos fechas.

        Ejemplo: fecha_inicio=2026-03-01, fecha_fin=2026-03-31 → 22 días
        """
        serializer = ContarDiasHabilesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        fecha_inicio = serializer.validated_data['fecha_inicio']
        fecha_fin = serializer.validated_data['fecha_fin']

        dias_habiles = self._contar_dias_habiles(fecha_inicio, fecha_fin)
        dias_calendario = (fecha_fin - fecha_inicio).days

        response_data = {
            'fecha_inicio': fecha_inicio.isoformat(),
            'fecha_fin': fecha_fin.isoformat(),
            'dias_habiles': dias_habiles,
            'dias_calendario': dias_calendario
        }

        serializer = ContarDiasHabilesResponseSerializer(data=response_data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)

    # ==========================================
    # CALENDARIO MENSUAL
    # ==========================================

    @action(detail=False, methods=['get'], url_path='calendario')
    def calendario(self, request):
        """
        Retorna información del calendario de un mes.
        Incluye todos los días con su estado (hábil/no hábil).
        """
        from apps.comun.utils.empresa_context import get_vigencia_activa
        año_param = request.query_params.get('año')
        año = int(año_param) if año_param else (get_vigencia_activa(request) or date.today().year)
        mes_param = request.query_params.get('mes')
        mes = int(mes_param) if mes_param else date.today().month

        if not 1 <= mes <= 12:
            return Response(
                {'error': 'El mes debe estar entre 1 y 12'},
                status=status.HTTP_400_BAD_REQUEST
            )

        response_data = self._obtener_calendario_mes(año, mes)

        serializer = CalendarioMesSerializer(data=response_data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)

    # ==========================================
    # MÉTODOS PRIVADOS (Helpers)
    # ==========================================

    def _obtener_festivos_nacionales(self, año: int) -> list:
        """Obtiene todos los festivos nacionales de Colombia para un año."""
        from apps.comun.utils.festivos_colombianos import (
            FESTIVOS_FIJOS,
            FESTIVOS_TRASLADABLES,
            calcular_domingo_pascua,
            mover_a_siguiente_lunes,
            obtener_nombre_festivo
        )

        festivos = []

        # 1. Festivos de fecha fija
        for festivo in FESTIVOS_FIJOS:
            fecha = date(año, festivo['mes'], festivo['dia'])
            festivos.append({
                'fecha': fecha,
                'nombre': festivo['nombre'],
                'tipo': TipoFestivo.NACIONAL_FIJO,
                'es_ley_emiliani': False
            })

        # 2. Festivos Ley Emiliani
        for festivo in FESTIVOS_TRASLADABLES:
            fecha_original = date(año, festivo['mes'], festivo['dia'])
            fecha_trasladada = mover_a_siguiente_lunes(fecha_original)
            festivos.append({
                'fecha': fecha_trasladada,
                'nombre': festivo['nombre'],
                'tipo': TipoFestivo.NACIONAL_EMILIANI,
                'es_ley_emiliani': True
            })

        # 3. Festivos basados en Pascua
        pascua = calcular_domingo_pascua(año)

        # Jueves Santo (3 días antes de Pascua)
        jueves_santo = pascua - timedelta(days=3)
        festivos.append({
            'fecha': jueves_santo,
            'nombre': 'Jueves Santo',
            'tipo': TipoFestivo.NACIONAL_PASCUA,
            'es_ley_emiliani': False
        })

        # Viernes Santo (2 días antes de Pascua)
        viernes_santo = pascua - timedelta(days=2)
        festivos.append({
            'fecha': viernes_santo,
            'nombre': 'Viernes Santo',
            'tipo': TipoFestivo.NACIONAL_PASCUA,
            'es_ley_emiliani': False
        })

        # Ascensión del Señor (43 días después, trasladado)
        fecha_ascension = pascua + timedelta(days=43)
        festivos.append({
            'fecha': mover_a_siguiente_lunes(fecha_ascension),
            'nombre': 'Ascensión del Señor',
            'tipo': TipoFestivo.NACIONAL_PASCUA,
            'es_ley_emiliani': True
        })

        # Corpus Christi (64 días después, trasladado)
        fecha_corpus = pascua + timedelta(days=64)
        festivos.append({
            'fecha': mover_a_siguiente_lunes(fecha_corpus),
            'nombre': 'Corpus Christi',
            'tipo': TipoFestivo.NACIONAL_PASCUA,
            'es_ley_emiliani': True
        })

        # Sagrado Corazón de Jesús (71 días después, trasladado)
        fecha_sagrado = pascua + timedelta(days=71)
        festivos.append({
            'fecha': mover_a_siguiente_lunes(fecha_sagrado),
            'nombre': 'Sagrado Corazón de Jesús',
            'tipo': TipoFestivo.NACIONAL_PASCUA,
            'es_ley_emiliani': True
        })

        # Ordenar por fecha
        festivos.sort(key=lambda x: x['fecha'])
        return festivos

    def _obtener_festivos_empresa(self, año: int) -> list:
        """Obtiene los festivos personalizados de la empresa para un año."""
        empresa = getattr(self.request.user, 'empresa', None)
        if not empresa:
            return []

        festivos_qs = FestivoEmpresa.objects.filter(
            empresa=empresa,
            activo=True
        )

        festivos = []
        for f in festivos_qs:
            fecha = f.fecha
            if f.es_recurrente and fecha.year != año:
                # Ajustar año para festivos recurrentes
                fecha = date(año, fecha.month, fecha.day)

            festivos.append({
                'fecha': fecha,
                'nombre': f.nombre,
                'tipo': TipoFestivo.EMPRESA,
                'es_ley_emiliani': False
            })

        return festivos

    def _obtener_todos_festivos(self, año: int) -> list:
        """Obtiene todos los festivos (nacionales + empresa) para un año."""
        festivos = self._obtener_festivos_nacionales(año)
        festivos.extend(self._obtener_festivos_empresa(año))
        festivos.sort(key=lambda x: x['fecha'])
        return festivos

    def _obtener_fechas_festivas(self, año: int) -> set:
        """Retorna un set de fechas festivas para búsqueda rápida O(1)."""
        festivos = self._obtener_todos_festivos(año)
        return {f['fecha'] for f in festivos}

    def _es_fin_de_semana(self, fecha: date) -> bool:
        """Verifica si es sábado (5) o domingo (6)."""
        return fecha.weekday() >= 5

    def _es_festivo(self, fecha: date) -> bool:
        """Verifica si la fecha es un festivo."""
        festivos = self._obtener_fechas_festivas(fecha.year)
        return fecha in festivos

    def _es_dia_habil(self, fecha: date) -> bool:
        """Verifica si la fecha es un día hábil."""
        if self._es_fin_de_semana(fecha):
            return False
        if self._es_festivo(fecha):
            return False
        return True

    def _obtener_info_fecha(self, fecha: date) -> dict:
        """Retorna información detallada sobre una fecha."""
        es_fds = self._es_fin_de_semana(fecha)
        es_festivo = self._es_festivo(fecha)
        es_habil = not es_fds and not es_festivo

        nombre_festivo = None
        if es_festivo:
            festivos = self._obtener_todos_festivos(fecha.year)
            for f in festivos:
                if f['fecha'] == fecha:
                    nombre_festivo = f['nombre']
                    break

        dias_semana = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']

        return {
            'fecha': fecha.isoformat(),
            'dia_semana': dias_semana[fecha.weekday()],
            'es_fin_de_semana': es_fds,
            'es_festivo': es_festivo,
            'nombre_festivo': nombre_festivo,
            'es_dia_habil': es_habil
        }

    def _siguiente_dia_habil(self, fecha: date) -> date:
        """Retorna el siguiente día hábil a partir de la fecha dada."""
        while not self._es_dia_habil(fecha):
            fecha += timedelta(days=1)
        return fecha

    def _agregar_dias_habiles(self, fecha_inicio: date, dias: int) -> date:
        """Suma una cantidad de días hábiles a una fecha."""
        if dias == 0:
            return self._siguiente_dia_habil(fecha_inicio)

        direccion = 1 if dias > 0 else -1
        dias_restantes = abs(dias)
        fecha_actual = fecha_inicio

        while dias_restantes > 0:
            fecha_actual += timedelta(days=direccion)
            if self._es_dia_habil(fecha_actual):
                dias_restantes -= 1

        return fecha_actual

    def _contar_dias_habiles(self, fecha_inicio: date, fecha_fin: date) -> int:
        """Cuenta los días hábiles entre dos fechas (excluyendo fecha_inicio)."""
        if fecha_inicio >= fecha_fin:
            return 0

        dias_habiles = 0
        fecha_actual = fecha_inicio + timedelta(days=1)

        while fecha_actual <= fecha_fin:
            if self._es_dia_habil(fecha_actual):
                dias_habiles += 1
            fecha_actual += timedelta(days=1)

        return dias_habiles

    def _obtener_calendario_mes(self, año: int, mes: int) -> dict:
        """Retorna información del calendario de un mes."""
        ultimo_dia = monthrange(año, mes)[1]
        dias = []
        dias_habiles_count = 0

        for dia in range(1, ultimo_dia + 1):
            fecha = date(año, mes, dia)
            info = self._obtener_info_fecha(fecha)
            dias.append(info)
            if info['es_dia_habil']:
                dias_habiles_count += 1

        return {
            'año': año,
            'mes': mes,
            'total_dias': ultimo_dia,
            'dias_habiles': dias_habiles_count,
            'dias_no_habiles': ultimo_dia - dias_habiles_count,
            'calendario': dias
        }


class ConfigEstampillaViewSet(viewsets.ModelViewSet):
    """
    CRUD de estampillas fiscales configurables por entidad.

    Endpoints:
    - GET    /configuracion/estampillas/              — lista estampillas de la empresa
    - POST   /configuracion/estampillas/              — crear nueva estampilla
    - GET    /configuracion/estampillas/{id}/         — detalle
    - PATCH  /configuracion/estampillas/{id}/         — editar
    - DELETE /configuracion/estampillas/{id}/         — eliminar
    - POST   /configuracion/estampillas/{id}/toggle/  — activar/desactivar
    - GET    /configuracion/estampillas/activas/      — solo las activas (para motores de pago)
    """
    serializer_class    = ConfigEstampillaSerializer
    permission_classes  = [IsAuthenticated]

    def get_queryset(self):
        empresa = getattr(self.request.user, 'empresa', None)
        qs = ConfigEstampilla.objects.filter(empresa=empresa).select_related('cuenta_contable')
        # Filtro opcional por activa
        activa = self.request.query_params.get('activa')
        if activa is not None:
            qs = qs.filter(activa=activa.lower() == 'true')
        return qs

    def perform_create(self, serializer):
        serializer.save(empresa=self.request.user.empresa)

    @action(detail=True, methods=['post'])
    def toggle(self, request, pk=None):
        """Activa o desactiva una estampilla."""
        estampilla = self.get_object()
        estampilla.activa = not estampilla.activa
        estampilla.save(update_fields=['activa', 'updated_at'])
        return Response({'activa': estampilla.activa})

    @action(detail=False, methods=['get'])
    def activas(self, request):
        """Devuelve solo las estampillas activas — para uso en motores de pago."""
        qs = self.get_queryset().filter(activa=True)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)


class ConfigRetencionTributariaViewSet(viewsets.ModelViewSet):
    """
    CRUD de retenciones tributarias configurables por entidad.

    Endpoints:
    - GET    /configuracion/retenciones/              — lista retenciones de la empresa
    - POST   /configuracion/retenciones/              — crear nueva retención
    - GET    /configuracion/retenciones/{id}/         — detalle
    - PATCH  /configuracion/retenciones/{id}/         — editar
    - DELETE /configuracion/retenciones/{id}/         — eliminar
    - POST   /configuracion/retenciones/{id}/toggle/  — activar/desactivar
    - GET    /configuracion/retenciones/activas/      — solo las activas (para motor de pago)
    """
    serializer_class   = ConfigRetencionTributariaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        empresa = getattr(self.request.user, 'empresa', None)
        qs = ConfigRetencionTributaria.objects.filter(empresa=empresa).select_related('cuenta_contable')
        activa = self.request.query_params.get('activa')
        if activa is not None:
            qs = qs.filter(activa=activa.lower() == 'true')
        return qs

    def perform_create(self, serializer):
        serializer.save(empresa=self.request.user.empresa)

    @action(detail=True, methods=['post'])
    def toggle(self, request, pk=None):
        """Activa o desactiva una retención."""
        retencion = self.get_object()
        retencion.activa = not retencion.activa
        retencion.save(update_fields=['activa', 'updated_at'])
        return Response({'activa': retencion.activa})

    @action(detail=False, methods=['get'])
    def activas(self, request):
        """Devuelve solo las retenciones activas — para uso en motores de pago."""
        qs = self.get_queryset().filter(activa=True)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)
