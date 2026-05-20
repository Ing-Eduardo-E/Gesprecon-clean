"""
Servicio de validación de modificaciones presupuestales
Implementa reglas de negocio normativas (Decreto 111/1996)

NOTA 2025-11-25: Sistema de certificaciones simplificado
Las certificaciones ahora se manejan directamente a través del ActoAdministrativo
"""
from decimal import Decimal
from rest_framework.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.domain.value_objects.estados_modificacion import TipoMovimiento, TipoModificacion
from apps.presupuestal.domain.value_objects.tipos_presupuestales import TipoCuenta
from apps.comun.models.empresa import TipoEmpresa


class ValidacionModificacionService:
    """
    Servicio de dominio para validaciones normativas de modificaciones presupuestales
    """
    
    @staticmethod
    def obtener_conceptos_requeridos(tipo_modificacion, empresa, detalles=None):
        """
        Determina los conceptos previos requeridos según el tipo de modificación y entidad
        
        NOTA: Sistema simplificado - Las certificaciones ahora se manejan
        a través del ActoAdministrativo (PDF obligatorio)
        
        Args:
            tipo_modificacion: Tipo de modificación (ADICION, REDUCCION, etc.)
            empresa: Instancia de Empresa
            detalles: QuerySet o lista de detalles (opcional, para verificar inversión)
            
        Returns:
            list: Lista vacía (sistema simplificado)
        """
        # Sistema simplificado: certificaciones a través de ActoAdministrativo
        return []

    @staticmethod
    def validar_certificaciones_requeridas(solicitud):
        """
        Valida que existan las certificaciones obligatorias para una solicitud
        
        NOTA: Sistema simplificado - La validación ahora es a través del ActoAdministrativo
        """
        # Sistema simplificado: validar que tenga acto administrativo
        if not solicitud.acto_administrativo:
            raise ValidationError({
                'acto_administrativo': ['Se requiere un acto administrativo para ejecutar la modificación']
            })

    @staticmethod
    def validar_traslado_mismo_tipo_cuenta(detalles):
        """
        Valida que los traslados (créditos/contracréditos) solo se realicen entre
        cuentas del mismo tipo (Inversión con Inversión, Funcionamiento con Funcionamiento)
        
        Requisito normativo: Decreto 111 de 1996 prohíbe mezclar recursos entre clasificaciones
        
        Args:
            detalles: Lista de diccionarios con datos de detalles de modificación
            
        Raises:
            ValidationError: Si se intenta trasladar entre tipos de cuenta diferentes
        """
        # Separar créditos y contracréditos
        creditos = []
        contracreditos = []
        
        for detalle in detalles:
            tipo_mov = detalle.get('tipo_movimiento')
            
            # Solo validar para movimientos de traslado
            if tipo_mov == TipoMovimiento.CREDITO:
                if 'rubro' in detalle and detalle['rubro']:
                    try:
                        rubro = RubroPresupuestal.objects.get(id=detalle['rubro'])
                        creditos.append({
                            'rubro': rubro,
                            'tipo': rubro.tipo,
                            'codigo': rubro.codigo_completo,
                            'nombre': rubro.nombre_cuenta
                        })
                    except RubroPresupuestal.DoesNotExist:
                        raise ValidationError(f'El rubro con ID {detalle["rubro"]} no existe')
            
            elif tipo_mov == TipoMovimiento.CONTRACREDITO:
                if 'rubro' in detalle and detalle['rubro']:
                    try:
                        rubro = RubroPresupuestal.objects.get(id=detalle['rubro'])
                        contracreditos.append({
                            'rubro': rubro,
                            'tipo': rubro.tipo,
                            'codigo': rubro.codigo_completo,
                            'nombre': rubro.nombre_cuenta
                        })
                    except RubroPresupuestal.DoesNotExist:
                        raise ValidationError(f'El rubro con ID {detalle["rubro"]} no existe')
        
        # Si no hay traslados, no validar
        if not creditos and not contracreditos:
            return
        
        # Validar que todos los créditos sean del mismo tipo
        if creditos:
            tipos_credito = set(c['tipo'] for c in creditos)
            if len(tipos_credito) > 1:
                raise ValidationError(
                    'Todos los rubros que reciben recursos (CRÉDITO) deben ser del mismo tipo. '
                    f'Se encontraron tipos: {", ".join(tipos_credito)}'
                )
        
        # Validar que todos los contracréditos sean del mismo tipo
        if contracreditos:
            tipos_contracredito = set(c['tipo'] for c in contracreditos)
            if len(tipos_contracredito) > 1:
                raise ValidationError(
                    'Todos los rubros que ceden recursos (CONTRACRÉDITO) deben ser del mismo tipo. '
                    f'Se encontraron tipos: {", ".join(tipos_contracredito)}'
                )
        
        # Validar que créditos y contracréditos sean del mismo tipo
        if creditos and contracreditos:
            tipo_credito = creditos[0]['tipo']
            tipo_contracredito = contracreditos[0]['tipo']
            
            if tipo_credito != tipo_contracredito:
                raise ValidationError(
                    f'No se pueden realizar traslados entre diferentes tipos de cuenta. '
                    f'Rubros origen (CONTRACRÉDITO): Tipo {tipo_contracredito} '
                    f'({", ".join(c["codigo"] for c in contracreditos)}). '
                    f'Rubros destino (CRÉDITO): Tipo {tipo_credito} '
                    f'({", ".join(c["codigo"] for c in creditos)}). '
                    f'NORMATIVA: Decreto 111 de 1996 prohíbe mezclar recursos de '
                    f'Inversión (Tipo C) con Funcionamiento (Tipo A).'
                )
    
    @staticmethod
    def validar_equilibrio_traslados(detalles):
        """
        Valida que el total de créditos sea igual al total de contracréditos
        
        Args:
            detalles: Lista de diccionarios con datos de detalles de modificación
            
        Raises:
            ValidationError: Si los montos no están equilibrados
        """
        total_creditos = Decimal('0.00')
        total_contracreditos = Decimal('0.00')
        
        for detalle in detalles:
            tipo_mov = detalle.get('tipo_movimiento')
            monto = Decimal(str(detalle.get('monto', 0)))
            
            if tipo_mov == TipoMovimiento.CREDITO:
                total_creditos += monto
            elif tipo_mov == TipoMovimiento.CONTRACREDITO:
                total_contracreditos += monto
        
        # Si hay traslados, validar equilibrio
        if total_creditos > 0 or total_contracreditos > 0:
            diferencia = abs(total_creditos - total_contracreditos)
            
            if diferencia > Decimal('0.01'):  # Tolerancia de 1 centavo por redondeos
                raise ValidationError(
                    f'Los traslados presupuestales deben estar equilibrados. '
                    f'Total CRÉDITOS: ${total_creditos:,.2f}, '
                    f'Total CONTRACRÉDITOS: ${total_contracreditos:,.2f}, '
                    f'Diferencia: ${diferencia:,.2f}'
                )
