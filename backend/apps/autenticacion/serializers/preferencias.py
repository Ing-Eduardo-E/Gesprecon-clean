"""
Serializers: Preferencias de Usuario
Sistema GESPRECON - Backend

Serializers para las preferencias de usuario.
"""

from rest_framework import serializers
from apps.autenticacion.models import PreferenciasUsuario


class PreferenciasUsuarioSerializer(serializers.ModelSerializer):
    """Serializer completo para PreferenciasUsuario"""
    
    class Meta:
        model = PreferenciasUsuario
        fields = [
            'id',
            # Apariencia
            'tema',
            'color_acento',
            'tamano_fuente',
            'sidebar_compacto',
            # Notificaciones
            'notif_email_activadas',
            'notif_push_activadas',
            'notif_sonido',
            'notif_resumen_diario',
            'notif_presupuestal',
            'notif_contable',
            'notif_comercial',
            'notif_sistema',
            # Dashboard
            'modulo_inicial',
            'widgets_visibles',
            # Tablas
            'filas_por_pagina',
            'densidad_tabla',
            # Regional
            'formato_fecha',
            'formato_moneda',
            # Auditoría
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def to_representation(self, instance):
        """Convierte los nombres de campos a camelCase para el frontend"""
        data = super().to_representation(instance)
        
        # Convertir snake_case a camelCase para consistencia con frontend
        camel_case_data = {
            'id': data['id'],
            # Apariencia
            'tema': data['tema'],
            'colorAcento': data['color_acento'],
            'tamanoFuente': data['tamano_fuente'],
            'sidebarCompacto': data['sidebar_compacto'],
            # Notificaciones
            'notifEmailActivadas': data['notif_email_activadas'],
            'notifPushActivadas': data['notif_push_activadas'],
            'notifSonido': data['notif_sonido'],
            'notifResumenDiario': data['notif_resumen_diario'],
            'notifPresupuestal': data['notif_presupuestal'],
            'notifContable': data['notif_contable'],
            'notifComercial': data['notif_comercial'],
            'notifSistema': data['notif_sistema'],
            # Dashboard
            'moduloInicial': data['modulo_inicial'],
            'widgetsVisibles': data['widgets_visibles'],
            # Tablas
            'filasPorPagina': data['filas_por_pagina'],
            'densidadTabla': data['densidad_tabla'],
            # Regional
            'formatoFecha': data['formato_fecha'],
            'formatoMoneda': data['formato_moneda'],
            # Auditoría
            'createdAt': data['created_at'],
            'updatedAt': data['updated_at'],
        }
        
        return camel_case_data
    
    def to_internal_value(self, data):
        """Convierte campos camelCase del frontend a snake_case"""
        # Mapeo de camelCase a snake_case
        field_mapping = {
            'colorAcento': 'color_acento',
            'tamanoFuente': 'tamano_fuente',
            'sidebarCompacto': 'sidebar_compacto',
            'notifEmailActivadas': 'notif_email_activadas',
            'notifPushActivadas': 'notif_push_activadas',
            'notifSonido': 'notif_sonido',
            'notifResumenDiario': 'notif_resumen_diario',
            'notifPresupuestal': 'notif_presupuestal',
            'notifContable': 'notif_contable',
            'notifComercial': 'notif_comercial',
            'notifSistema': 'notif_sistema',
            'moduloInicial': 'modulo_inicial',
            'widgetsVisibles': 'widgets_visibles',
            'filasPorPagina': 'filas_por_pagina',
            'densidadTabla': 'densidad_tabla',
            'formatoFecha': 'formato_fecha',
            'formatoMoneda': 'formato_moneda',
        }
        
        # Convertir campos camelCase a snake_case
        converted_data = {}
        for key, value in data.items():
            # Usar el mapeo si existe, sino usar el campo original
            converted_key = field_mapping.get(key, key)
            converted_data[converted_key] = value
        
        return super().to_internal_value(converted_data)


class PreferenciasUpdateSerializer(serializers.ModelSerializer):
    """Serializer para actualización parcial de preferencias"""
    
    class Meta:
        model = PreferenciasUsuario
        fields = [
            'tema',
            'color_acento',
            'tamano_fuente',
            'sidebar_compacto',
            'notif_email_activadas',
            'notif_push_activadas',
            'notif_sonido',
            'notif_resumen_diario',
            'notif_presupuestal',
            'notif_contable',
            'notif_comercial',
            'notif_sistema',
            'modulo_inicial',
            'widgets_visibles',
            'filas_por_pagina',
            'densidad_tabla',
            'formato_fecha',
            'formato_moneda',
        ]
    
    def to_internal_value(self, data):
        """Convierte campos camelCase del frontend a snake_case"""
        field_mapping = {
            'colorAcento': 'color_acento',
            'tamanoFuente': 'tamano_fuente',
            'sidebarCompacto': 'sidebar_compacto',
            'notifEmailActivadas': 'notif_email_activadas',
            'notifPushActivadas': 'notif_push_activadas',
            'notifSonido': 'notif_sonido',
            'notifResumenDiario': 'notif_resumen_diario',
            'notifPresupuestal': 'notif_presupuestal',
            'notifContable': 'notif_contable',
            'notifComercial': 'notif_comercial',
            'notifSistema': 'notif_sistema',
            'moduloInicial': 'modulo_inicial',
            'widgetsVisibles': 'widgets_visibles',
            'filasPorPagina': 'filas_por_pagina',
            'densidadTabla': 'densidad_tabla',
            'formatoFecha': 'formato_fecha',
            'formatoMoneda': 'formato_moneda',
        }
        
        converted_data = {}
        for key, value in data.items():
            converted_key = field_mapping.get(key, key)
            converted_data[converted_key] = value
        
        return super().to_internal_value(converted_data)
