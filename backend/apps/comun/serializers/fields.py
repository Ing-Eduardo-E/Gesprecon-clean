"""
Custom serializer fields para GESPRECON
"""
from rest_framework import serializers
from datetime import date, datetime


class NaiveDateField(serializers.DateField):
    """
    DateField que maneja fechas sin timezone.
    Evita conversiones de timezone para fechas civiles (fecha de expedición, 
    fecha de nacimiento, etc.) que no deberían cambiar según la zona horaria.
    
    Problema resuelto:
    - Antes: Usuario ingresa 01-07-2025 → Se guarda 30-06-2025 (por conversión UTC)
    - Ahora: Usuario ingresa 01-07-2025 → Se guarda 01-07-2025 (sin conversión)
    
    Uso:
        from apps.comun.serializers.fields import NaiveDateField
        
        class MiSerializer(serializers.Serializer):
            fecha_expedicion = NaiveDateField(required=False, allow_null=True)
    """
    
    def to_internal_value(self, value):
        """
        Convertir string/datetime a date sin conversión de timezone
        
        Soporta formatos:
        - ISO: 2025-07-01
        - Colombiano: 01-07-2025, 01/07/2025
        """
        if value is None:
            return None
            
        if isinstance(value, date) and not isinstance(value, datetime):
            # Ya es un objeto date puro, retornarlo directamente
            return value
        
        if isinstance(value, datetime):
            # Si viene datetime, extraer solo la fecha sin conversión de timezone
            # Usar constructor date() para evitar conversiones de timezone
            return date(value.year, value.month, value.day)
        
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None
            
            # Intentar diferentes formatos
            formats = [
                '%Y-%m-%d',      # ISO: 2025-07-01
                '%d-%m-%Y',      # Colombiano: 01-07-2025
                '%d/%m/%Y',      # Colombiano: 01/07/2025
                '%Y/%m/%d',      # Alternativo: 2025/07/01
            ]
            
            for fmt in formats:
                try:
                    # Parsear directamente a date sin timezone
                    dt = datetime.strptime(value, fmt)
                    return dt.date()
                except ValueError:
                    continue
            
            # Si ningún formato funciona, intentar el parser por defecto
            # pero asegurarse de retornar solo la fecha
            try:
                result = super().to_internal_value(value)
                if isinstance(result, datetime):
                    return result.date()
                return result
            except Exception:
                self.fail('invalid', format='YYYY-MM-DD, DD-MM-YYYY o DD/MM/YYYY')
        
        # Para otros tipos, usar el comportamiento por defecto
        result = super().to_internal_value(value)
        if isinstance(result, datetime):
            return result.date()
        return result
    
    def to_representation(self, value):
        """
        Convertir date a string ISO (YYYY-MM-DD)
        """
        if value is None:
            return None
        
        # Si es datetime, convertir a date primero
        if isinstance(value, datetime):
            value = value.date()
        
        # Retornar en formato ISO estándar
        if isinstance(value, date):
            return value.isoformat()  # Formato: YYYY-MM-DD
        
        return super().to_representation(value)
