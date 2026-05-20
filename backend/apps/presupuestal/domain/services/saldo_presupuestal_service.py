"""
Servicio de Dominio: Cálculo de Saldo Presupuestal Actualizado
===============================================================

Este servicio proporciona funciones centralizadas para calcular el saldo
actualizado de cualquier rubro presupuestal, considerando:
- Presupuesto inicial
- Adiciones (por Modificación Automática y Ejecución Manual)
- Reducciones (por Modificación Automática y Ejecución Manual)
- Traslados (Contracréditos y Créditos)

IMPORTANTE: Este servicio debe ser usado por TODOS los documentos presupuestales:
- CDPs (Certificados de Disponibilidad Presupuestal)
- RPs (Registros Presupuestales)
- Obligaciones
- Pagos Presupuestales
- Cualquier otro documento que requiera verificar saldo disponible

Autor: Sistema Gesprecon
Fecha: 2025-11-25
"""
from decimal import Decimal
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from datetime import date, datetime
from django.db.models import Sum, Q, F
from django.db import models


@dataclass
class SaldoPresupuestalDTO:
    """DTO con información completa del saldo de un rubro"""
    rubro_id: int
    codigo_completo: str
    nombre_cuenta: str
    tipo_presupuesto: str  # 'INGRESO' o 'GASTO'
    
    # Saldos principales
    presupuesto_inicial: Decimal
    presupuesto_modificado: Decimal  # = presupuesto_inicial + adiciones - reducciones + creditos - contracreditos
    ejecutado: Decimal
    disponible: Decimal  # = presupuesto_modificado - ejecutado
    
    # Desglose de modificaciones
    total_adiciones: Decimal  # M.A. + E.M. de adiciones
    total_reducciones: Decimal  # M.A. + E.M. de reducciones
    total_creditos: Decimal  # Traslados recibidos
    total_contracreditos: Decimal  # Traslados enviados
    
    # Adiciones desglosadas
    adiciones_mod_automatica: Decimal  # Por aprobación automática
    adiciones_ej_manual: Decimal  # Por ejecución manual
    
    # Reducciones desglosadas
    reducciones_mod_automatica: Decimal
    reducciones_ej_manual: Decimal
    
    # Periodo consultado
    fecha_desde: Optional[date] = None
    fecha_hasta: Optional[date] = None


@dataclass
class ResumenModificacionesRubro:
    """
    Resumen de modificaciones para el reporte
    
    Nomenclatura:
    - ma: Meses Anteriores (acumulado desde inicio del año hasta período anterior)
    - em: Este Mes/Período (modificaciones del período seleccionado)
    - total: ma + em
    """
    rubro_id: int
    codigo_completo: str
    nombre_cuenta: str
    nivel: int
    tipo: str  # 'A' o 'C'
    presupuesto_inicial: Decimal
    
    # Adiciones
    adiciones_ma: Decimal  # Meses Anteriores
    adiciones_em: Decimal  # Este Mes/Período
    total_adiciones: Decimal
    
    # Reducciones
    reducciones_ma: Decimal  # Meses Anteriores
    reducciones_em: Decimal  # Este Mes/Período
    total_reducciones: Decimal
    
    # Traslados (para gastos)
    creditos_ma: Decimal  # Meses Anteriores
    creditos_em: Decimal  # Este Mes/Período
    creditos: Decimal  # Total
    contracreditos_ma: Decimal  # Meses Anteriores
    contracreditos_em: Decimal  # Este Mes/Período
    contracreditos: Decimal  # Total
    
    # Resultado
    presupuesto_modificado: Decimal


class SaldoPresupuestalService:
    """
    Servicio para calcular saldos presupuestales actualizados.
    
    USO:
        from apps.presupuestal.domain.services.saldo_presupuestal_service import SaldoPresupuestalService
        
        # Obtener saldo actualizado de un rubro
        saldo = SaldoPresupuestalService.obtener_saldo_actualizado(rubro_id, vigencia)
        
        # Verificar disponibilidad antes de emitir CDP
        disponible = SaldoPresupuestalService.verificar_disponibilidad(rubro_id, monto_requerido, vigencia)
    """
    
    @staticmethod
    def obtener_saldo_actualizado(
        rubro_id: int,
        vigencia: int,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        empresa_id: Optional[int] = None
    ) -> SaldoPresupuestalDTO:
        """
        Calcula el saldo actualizado de un rubro considerando todas las modificaciones.
        
        Args:
            rubro_id: ID del rubro presupuestal
            vigencia: Año fiscal
            fecha_desde: Fecha inicio del periodo (opcional)
            fecha_hasta: Fecha fin del periodo (opcional)
            empresa_id: ID de la empresa (opcional, se toma del rubro)
            
        Returns:
            SaldoPresupuestalDTO con toda la información del saldo
        """
        from apps.presupuestal.infrastructure.models import RubroPresupuestal
        from apps.presupuestal.infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal
        from apps.presupuestal.infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
        from apps.presupuestal.domain.value_objects.estados_modificacion import TipoMovimiento, EstadoModificacion
        
        # Obtener el rubro
        try:
            rubro = RubroPresupuestal.objects.get(id=rubro_id, vigencia=vigencia)
        except RubroPresupuestal.DoesNotExist:
            raise ValueError(f"Rubro {rubro_id} no encontrado para vigencia {vigencia}")
        
        # Filtro base para modificaciones EJECUTADAS
        filtro_base = Q(
            rubro_id=rubro_id,
            solicitud__estado=EstadoModificacion.EJECUTADO,
            solicitud__vigencia_fiscal=vigencia
        )
        
        # Aplicar filtros de fecha si se especifican (usando fecha del acto administrativo)
        if fecha_desde:
            filtro_base &= Q(solicitud__acto_administrativo__fecha_generacion__gte=fecha_desde)
        if fecha_hasta:
            filtro_base &= Q(solicitud__acto_administrativo__fecha_generacion__lte=fecha_hasta)
        
        if empresa_id:
            filtro_base &= Q(empresa_id=empresa_id)
        
        # Calcular adiciones (AUMENTO)
        adiciones = DetalleModificacionPresupuestal.objects.filter(
            filtro_base,
            tipo_movimiento=TipoMovimiento.AUMENTO
        ).aggregate(
            # Por ahora no distinguimos M.A. vs E.M., usamos el total
            total=Sum('monto')
        )
        total_adiciones = adiciones['total'] or Decimal('0.00')
        
        # Calcular reducciones (DISMINUCION)
        reducciones = DetalleModificacionPresupuestal.objects.filter(
            filtro_base,
            tipo_movimiento=TipoMovimiento.DISMINUCION
        ).aggregate(
            total=Sum('monto')
        )
        total_reducciones = reducciones['total'] or Decimal('0.00')
        
        # Calcular créditos (traslados recibidos)
        creditos = DetalleModificacionPresupuestal.objects.filter(
            filtro_base,
            tipo_movimiento=TipoMovimiento.CREDITO
        ).aggregate(
            total=Sum('monto')
        )
        total_creditos = creditos['total'] or Decimal('0.00')
        
        # Calcular contracréditos (traslados enviados)
        contracreditos = DetalleModificacionPresupuestal.objects.filter(
            filtro_base,
            tipo_movimiento=TipoMovimiento.CONTRACREDITO
        ).aggregate(
            total=Sum('monto')
        )
        total_contracreditos = contracreditos['total'] or Decimal('0.00')
        
        # Calcular presupuesto modificado
        presupuesto_inicial = rubro.presupuesto_inicial or Decimal('0.00')
        presupuesto_modificado = (
            presupuesto_inicial
            + total_adiciones
            - total_reducciones
            + total_creditos
            - total_contracreditos
        )
        
        # Calcular disponible considerando CDPs certificados y RPs ejecutados
        ejecutado = rubro.ejecutado or Decimal('0.00')
        cdps_certificados = rubro.cdps_certificados or Decimal('0.00')
        disponible = presupuesto_modificado - ejecutado - cdps_certificados
        
        return SaldoPresupuestalDTO(
            rubro_id=rubro.id,
            codigo_completo=rubro.codigo_completo,
            nombre_cuenta=rubro.nombre_cuenta,
            tipo_presupuesto=rubro.tipo_presupuesto,
            presupuesto_inicial=presupuesto_inicial,
            presupuesto_modificado=presupuesto_modificado,
            ejecutado=ejecutado,
            disponible=disponible,
            total_adiciones=total_adiciones,
            total_reducciones=total_reducciones,
            total_creditos=total_creditos,
            total_contracreditos=total_contracreditos,
            adiciones_mod_automatica=total_adiciones,  # TODO: Separar cuando se implemente
            adiciones_ej_manual=Decimal('0.00'),
            reducciones_mod_automatica=total_reducciones,
            reducciones_ej_manual=Decimal('0.00'),
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta
        )
    
    @staticmethod
    def verificar_disponibilidad(
        rubro_id: int,
        monto_requerido: Decimal,
        vigencia: int,
        empresa_id: Optional[int] = None
    ) -> Tuple[bool, Decimal, str]:
        """
        Verifica si hay saldo disponible suficiente para emitir un documento.
        
        Args:
            rubro_id: ID del rubro
            monto_requerido: Monto que se quiere comprometer
            vigencia: Año fiscal
            empresa_id: ID de la empresa (opcional)
            
        Returns:
            Tuple con:
            - bool: True si hay disponibilidad
            - Decimal: Saldo disponible actual
            - str: Mensaje descriptivo
        """
        saldo = SaldoPresupuestalService.obtener_saldo_actualizado(
            rubro_id=rubro_id,
            vigencia=vigencia,
            empresa_id=empresa_id
        )
        
        if saldo.disponible >= monto_requerido:
            return (
                True,
                saldo.disponible,
                f"Disponibilidad suficiente. Saldo: ${saldo.disponible:,.2f}"
            )
        else:
            faltante = monto_requerido - saldo.disponible
            return (
                False,
                saldo.disponible,
                f"Saldo insuficiente. Disponible: ${saldo.disponible:,.2f}, "
                f"Requerido: ${monto_requerido:,.2f}, Faltante: ${faltante:,.2f}"
            )
    
    @staticmethod
    def obtener_reporte_modificaciones(
        empresa_id: int,
        vigencia: int,
        tipo_presupuesto: str,  # 'INGRESO' o 'GASTO'
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        # Nuevos parámetros para separar M.A. y E.M.
        fecha_ma_inicio: Optional[date] = None,
        fecha_ma_fin: Optional[date] = None,
        fecha_em_inicio: Optional[date] = None,
        fecha_em_fin: Optional[date] = None
    ) -> List[ResumenModificacionesRubro]:
        """
        Genera el reporte de modificaciones presupuestales para el dashboard.
        
        Retorna una lista jerárquica de rubros con sus adiciones y reducciones.
        Soporta separación de Meses Anteriores (M.A.) y Este Mes (E.M.).
        
        Args:
            empresa_id: ID de la empresa
            vigencia: Año fiscal
            tipo_presupuesto: 'INGRESO' o 'GASTO'
            fecha_desde: Fecha inicio del periodo (legacy, usado si no se especifican ma/em)
            fecha_hasta: Fecha fin del periodo (legacy, usado si no se especifican ma/em)
            fecha_ma_inicio: Fecha inicio período Meses Anteriores
            fecha_ma_fin: Fecha fin período Meses Anteriores
            fecha_em_inicio: Fecha inicio período Este Mes
            fecha_em_fin: Fecha fin período Este Mes
            
        Returns:
            Lista de ResumenModificacionesRubro ordenada jerárquicamente
        """
        from apps.presupuestal.infrastructure.models import RubroPresupuestal
        from apps.presupuestal.infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal
        from apps.presupuestal.domain.value_objects.estados_modificacion import TipoMovimiento, EstadoModificacion
        
        # Obtener todos los rubros del tipo especificado
        rubros = RubroPresupuestal.objects.filter(
            empresa_id=empresa_id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto,
            activo=True
        ).order_by('codigo_completo')
        
        # Determinar si usar lógica separada M.A./E.M. o legacy
        usar_separacion_periodos = (fecha_ma_inicio or fecha_ma_fin or fecha_em_inicio or fecha_em_fin)
        
        # Función auxiliar para consultar modificaciones por rango de fechas
        def consultar_modificaciones(fecha_inicio: Optional[date], fecha_fin: Optional[date]) -> Dict:
            """Consulta modificaciones ejecutadas en un rango de fechas"""
            filtro = Q(
                solicitud__estado=EstadoModificacion.EJECUTADO,
                solicitud__vigencia_fiscal=vigencia,
                empresa_id=empresa_id,
                rubro__tipo_presupuesto=tipo_presupuesto
            )
            
            # Usamos la fecha del acto administrativo que avala la modificación
            if fecha_inicio:
                filtro &= Q(solicitud__acto_administrativo__fecha_generacion__gte=fecha_inicio)
            if fecha_fin:
                filtro &= Q(solicitud__acto_administrativo__fecha_generacion__lte=fecha_fin)
            
            resultado = {}
            detalles = DetalleModificacionPresupuestal.objects.filter(
                filtro
            ).values('rubro_id', 'tipo_movimiento').annotate(
                total=Sum('monto')
            )
            
            for detalle in detalles:
                rubro_id = detalle['rubro_id']
                if rubro_id not in resultado:
                    resultado[rubro_id] = {
                        'adiciones': Decimal('0.00'),
                        'reducciones': Decimal('0.00'),
                        'creditos': Decimal('0.00'),
                        'contracreditos': Decimal('0.00'),
                    }
                
                tipo = detalle['tipo_movimiento']
                monto = detalle['total'] or Decimal('0.00')
                
                if tipo == TipoMovimiento.AUMENTO:
                    resultado[rubro_id]['adiciones'] = monto
                elif tipo == TipoMovimiento.DISMINUCION:
                    resultado[rubro_id]['reducciones'] = monto
                elif tipo == TipoMovimiento.CREDITO:
                    resultado[rubro_id]['creditos'] = monto
                elif tipo == TipoMovimiento.CONTRACREDITO:
                    resultado[rubro_id]['contracreditos'] = monto
            
            return resultado
        
        # Obtener modificaciones
        modificaciones_ma = {}  # Meses Anteriores
        modificaciones_em = {}  # Este Mes/Período
        
        if usar_separacion_periodos:
            # Consultas separadas para M.A. y E.M.
            if fecha_ma_inicio or fecha_ma_fin:
                modificaciones_ma = consultar_modificaciones(fecha_ma_inicio, fecha_ma_fin)
            if fecha_em_inicio or fecha_em_fin:
                modificaciones_em = consultar_modificaciones(fecha_em_inicio, fecha_em_fin)
        else:
            # Modo legacy: todo va a E.M. (Este Mes) para mantener compatibilidad
            modificaciones_em = consultar_modificaciones(fecha_desde, fecha_hasta)
        
        # Combinar resultados de M.A. y E.M.
        modificaciones_por_rubro = {}
        
        # Procesar todos los rubro_ids encontrados en ambos periodos
        todos_rubro_ids = set(modificaciones_ma.keys()) | set(modificaciones_em.keys())
        
        for rubro_id in todos_rubro_ids:
            ma = modificaciones_ma.get(rubro_id, {
                'adiciones': Decimal('0.00'),
                'reducciones': Decimal('0.00'),
                'creditos': Decimal('0.00'),
                'contracreditos': Decimal('0.00'),
            })
            em = modificaciones_em.get(rubro_id, {
                'adiciones': Decimal('0.00'),
                'reducciones': Decimal('0.00'),
                'creditos': Decimal('0.00'),
                'contracreditos': Decimal('0.00'),
            })
            
            modificaciones_por_rubro[rubro_id] = {
                'adiciones_ma': ma['adiciones'],
                'adiciones_em': em['adiciones'],
                'reducciones_ma': ma['reducciones'],
                'reducciones_em': em['reducciones'],
                'creditos_ma': ma['creditos'],
                'creditos_em': em['creditos'],
                'contracreditos_ma': ma['contracreditos'],
                'contracreditos_em': em['contracreditos'],
            }
        
        # Construir resultado
        resultado = []
        
        for rubro in rubros:
            mods = modificaciones_por_rubro.get(rubro.id, {
                'adiciones_ma': Decimal('0.00'),
                'adiciones_em': Decimal('0.00'),
                'reducciones_ma': Decimal('0.00'),
                'reducciones_em': Decimal('0.00'),
                'creditos_ma': Decimal('0.00'),
                'creditos_em': Decimal('0.00'),
                'contracreditos_ma': Decimal('0.00'),
                'contracreditos_em': Decimal('0.00'),
            })
            
            presupuesto_inicial = rubro.presupuesto_inicial or Decimal('0.00')
            
            # Separar M.A. y E.M.
            adiciones_ma = mods['adiciones_ma']
            adiciones_em = mods['adiciones_em']
            total_adiciones = adiciones_ma + adiciones_em
            
            reducciones_ma = mods['reducciones_ma']
            reducciones_em = mods['reducciones_em']
            total_reducciones = reducciones_ma + reducciones_em
            
            # Créditos y contracréditos (separados por período)
            creditos_ma = mods['creditos_ma']
            creditos_em = mods['creditos_em']
            creditos = creditos_ma + creditos_em
            contracreditos_ma = mods['contracreditos_ma']
            contracreditos_em = mods['contracreditos_em']
            contracreditos = contracreditos_ma + contracreditos_em
            
            presupuesto_modificado = (
                presupuesto_inicial
                + total_adiciones
                - total_reducciones
                + creditos
                - contracreditos
            )
            
            resultado.append(ResumenModificacionesRubro(
                rubro_id=rubro.id,
                codigo_completo=rubro.codigo_completo,
                nombre_cuenta=rubro.nombre_cuenta,
                nivel=rubro.nivel,
                tipo=rubro.tipo,
                presupuesto_inicial=presupuesto_inicial,
                adiciones_ma=adiciones_ma,
                adiciones_em=adiciones_em,
                total_adiciones=total_adiciones,
                reducciones_ma=reducciones_ma,
                reducciones_em=reducciones_em,
                total_reducciones=total_reducciones,
                creditos_ma=creditos_ma,
                creditos_em=creditos_em,
                creditos=creditos,
                contracreditos_ma=contracreditos_ma,
                contracreditos_em=contracreditos_em,
                contracreditos=contracreditos,
                presupuesto_modificado=presupuesto_modificado
            ))
        
        return resultado
    
    @staticmethod
    def calcular_totales_jerarquicos(
        rubros: List[ResumenModificacionesRubro]
    ) -> List[ResumenModificacionesRubro]:
        """
        Calcula los totales acumulados para rubros agregadores (tipo A).
        
        LÓGICA:
        1. Los rubros tipo 'C' (cuentas finales) mantienen sus valores originales
        2. Los rubros tipo 'A' (agregadores) deben mostrar la suma de TODOS sus descendientes tipo C
        3. Un rubro padre suma solo sus hijos DIRECTOS que ya tienen los totales calculados
        
        La acumulación se hace de abajo hacia arriba (bottom-up):
        - Primero procesamos los niveles más profundos
        - Los padres suman los valores ya calculados de sus hijos directos
        
        Args:
            rubros: Lista de rubros con sus modificaciones individuales
            
        Returns:
            Lista con los totales calculados jerárquicamente
        """
        from copy import deepcopy
        
        # Crear copia profunda para no modificar los originales
        rubros_dict = {}
        for r in rubros:
            # Crear nuevo objeto con valores copiados
            rubros_dict[r.codigo_completo] = ResumenModificacionesRubro(
                rubro_id=r.rubro_id,
                codigo_completo=r.codigo_completo,
                nombre_cuenta=r.nombre_cuenta,
                nivel=r.nivel,
                tipo=r.tipo,
                presupuesto_inicial=r.presupuesto_inicial if r.tipo == 'C' else Decimal('0.00'),
                adiciones_ma=r.adiciones_ma if r.tipo == 'C' else Decimal('0.00'),
                adiciones_em=r.adiciones_em if r.tipo == 'C' else Decimal('0.00'),
                total_adiciones=r.total_adiciones if r.tipo == 'C' else Decimal('0.00'),
                reducciones_ma=r.reducciones_ma if r.tipo == 'C' else Decimal('0.00'),
                reducciones_em=r.reducciones_em if r.tipo == 'C' else Decimal('0.00'),
                total_reducciones=r.total_reducciones if r.tipo == 'C' else Decimal('0.00'),
                creditos_ma=r.creditos_ma if r.tipo == 'C' else Decimal('0.00'),
                creditos_em=r.creditos_em if r.tipo == 'C' else Decimal('0.00'),
                creditos=r.creditos if r.tipo == 'C' else Decimal('0.00'),
                contracreditos_ma=r.contracreditos_ma if r.tipo == 'C' else Decimal('0.00'),
                contracreditos_em=r.contracreditos_em if r.tipo == 'C' else Decimal('0.00'),
                contracreditos=r.contracreditos if r.tipo == 'C' else Decimal('0.00'),
                presupuesto_modificado=r.presupuesto_modificado if r.tipo == 'C' else Decimal('0.00')
            )
        
        # Obtener el nivel máximo para procesar de abajo hacia arriba
        nivel_max = max(r.nivel for r in rubros) if rubros else 0
        
        # Procesar nivel por nivel, desde el más profundo hacia arriba
        for nivel_actual in range(nivel_max, 0, -1):
            # Encontrar rubros del nivel actual
            rubros_nivel = [
                codigo for codigo, r in rubros_dict.items() 
                if r.nivel == nivel_actual
            ]
            
            for codigo in rubros_nivel:
                rubro = rubros_dict[codigo]
                
                # Solo acumular los valores de cuentas que YA tienen datos
                # (tipo C tienen sus propios valores, tipo A ya tienen la suma de sus hijos)
                
                # Buscar el padre inmediato
                partes = codigo.split('.')
                if len(partes) > 1:
                    codigo_padre = '.'.join(partes[:-1])
                    
                    if codigo_padre in rubros_dict:
                        padre = rubros_dict[codigo_padre]
                        
                        # Acumular valores del hijo al padre
                        padre.presupuesto_inicial += rubro.presupuesto_inicial
                        padre.adiciones_ma += rubro.adiciones_ma
                        padre.adiciones_em += rubro.adiciones_em
                        padre.total_adiciones += rubro.total_adiciones
                        padre.reducciones_ma += rubro.reducciones_ma
                        padre.reducciones_em += rubro.reducciones_em
                        padre.total_reducciones += rubro.total_reducciones
                        padre.creditos_ma += rubro.creditos_ma
                        padre.creditos_em += rubro.creditos_em
                        padre.creditos += rubro.creditos
                        padre.contracreditos_ma += rubro.contracreditos_ma
                        padre.contracreditos_em += rubro.contracreditos_em
                        padre.contracreditos += rubro.contracreditos
                        padre.presupuesto_modificado += rubro.presupuesto_modificado
        
        return list(rubros_dict.values())
