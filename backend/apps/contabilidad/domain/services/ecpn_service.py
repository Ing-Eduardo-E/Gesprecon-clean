"""
Servicio de Estado de Cambios en el Patrimonio Neto (ECPN)
RCP - CGN: Obligatorio según NICSP (GOB) / NIC 1 (EICE)

El ECPN muestra las variaciones del patrimonio neto entre dos fechas:
  - Saldo inicial de cada componente patrimonial
  - Resultado del ejercicio
  - Cambios por revaluación, ajustes, correcciones
  - Saldo final de cada componente patrimonial

Incluye presentación comparativa (vigencia actual vs anterior).
"""
from decimal import Decimal
from apps.comun.utils.money import m2
from typing import Dict, Any, List, Optional
from django.db.models import Sum, Q

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class ECPNService:
    """
    Genera el Estado de Cambios en el Patrimonio Neto.
    
    Según CGN:
    - GOB (Res. 533/2015): grupo 31 Hacienda Pública
    - EICE (Res. 414/2014): grupo 32 Patrimonio Institucional
    
    Columnas del ECPN:
    - Capital / Hacienda Pública (310x / 320x)
    - Reservas (316x / 321x)
    - Resultados del Ejercicio (3110 / 3230)
    - Resultados de Ejercicios Anteriores (3109 / 3225)
    - Superávit por Revaluación / Otros (312x / 322x)
    - Total Patrimonio
    """
    
    # Agrupaciones patrimoniales GOB (Res. 533/2015)
    GRUPOS_GOB = [
        {'codigo': '3105', 'nombre': 'Capital Fiscal', 'prefijos': ['3105']},
        {'codigo': '3109', 'nombre': 'Resultados Ejercicios Anteriores', 'prefijos': ['3109']},
        {'codigo': '3110', 'nombre': 'Resultado del Ejercicio', 'prefijos': ['3110']},
        {'codigo': '3120', 'nombre': 'Patrimonio Público Incorporado', 'prefijos': ['3120']},
        {'codigo': '3125', 'nombre': 'Impactos por Transición al Nuevo Marco', 'prefijos': ['3125']},
        {'codigo': '3145', 'nombre': 'Ganancias o Pérdidas por Inversiones', 'prefijos': ['3145']},
    ]
    
    # Agrupaciones patrimoniales EICE (Res. 414/2014)
    GRUPOS_EICE = [
        {'codigo': '3205', 'nombre': 'Capital Suscrito y Pagado', 'prefijos': ['3205']},
        {'codigo': '3210', 'nombre': 'Prima en Colocación de Acciones', 'prefijos': ['3210']},
        {'codigo': '3215', 'nombre': 'Reservas', 'prefijos': ['3215']},
        {'codigo': '3225', 'nombre': 'Resultados de Ejercicios Anteriores', 'prefijos': ['3225']},
        {'codigo': '3230', 'nombre': 'Resultado del Ejercicio', 'prefijos': ['3230']},
        {'codigo': '3240', 'nombre': 'Superávit por Revaluación', 'prefijos': ['3240']},
        {'codigo': '3270', 'nombre': 'Ganancias o Pérdidas', 'prefijos': ['3270']},
    ]
    
    @classmethod
    def generar_ecpn(
        cls,
        empresa,
        vigencia: int,
        tipo_entidad: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Genera el Estado de Cambios en el Patrimonio Neto.
        
        Para cada componente patrimonial calcula:
        - saldo_inicial: saldo al inicio de la vigencia (apertura)
        - movimientos_debito: total débitos del período
        - movimientos_credito: total créditos del período  
        - saldo_final: saldo al cierre del período
        - variacion: saldo_final - saldo_inicial
        
        Incluye datos comparativos de la vigencia anterior.
        """
        from apps.contabilidad.infrastructure.models import (
            AsientoContable, EstadoComprobante, LibroMayor
        )
        
        if not tipo_entidad:
            tipo_entidad = 'EICE' if empresa.tipo == 'EICE' else 'PUBLICA'
        
        grupos = cls.GRUPOS_EICE if tipo_entidad == 'EICE' else cls.GRUPOS_GOB
        
        # === VIGENCIA ACTUAL ===
        componentes = cls._calcular_componentes(
            empresa, vigencia, tipo_entidad, grupos
        )
        
        total_saldo_inicial = sum(c['saldo_inicial'] for c in componentes)
        total_saldo_final = sum(c['saldo_final'] for c in componentes)
        total_variacion = total_saldo_final - total_saldo_inicial
        
        # === VIGENCIA ANTERIOR (comparativo) ===
        comparativo = None
        try:
            componentes_ant = cls._calcular_componentes(
                empresa, vigencia - 1, tipo_entidad, grupos
            )
            if any(c['saldo_final'] != 0 for c in componentes_ant):
                comparativo = {
                    'vigencia': vigencia - 1,
                    'componentes': componentes_ant,
                    'total_saldo_inicial': sum(c['saldo_inicial'] for c in componentes_ant),
                    'total_saldo_final': sum(c['saldo_final'] for c in componentes_ant),
                    'total_variacion': sum(c['saldo_final'] for c in componentes_ant) - sum(c['saldo_inicial'] for c in componentes_ant),
                }
        except Exception:
            comparativo = None
        
        return {
            'vigencia': vigencia,
            'tipo_entidad': tipo_entidad,
            'componentes': componentes,
            'total_saldo_inicial': m2(total_saldo_inicial),
            'total_saldo_final': m2(total_saldo_final),
            'total_variacion': m2(total_variacion),
            'comparativo': comparativo,
            'metadatos': {
                'empresa': empresa.nombre,
                'nit': empresa.nit,
                'marco_normativo': 'Res. 414/2014 (NIIF)' if tipo_entidad == 'EICE' else 'Res. 533/2015 (NICSP)',
            }
        }
    
    @classmethod
    def _calcular_componentes(
        cls,
        empresa,
        vigencia: int,
        tipo_entidad: str,
        grupos: List[Dict]
    ) -> List[Dict[str, Any]]:
        """Calcula saldo_inicial, movimientos y saldo_final de cada grupo patrimonial."""
        from apps.contabilidad.infrastructure.models import (
            AsientoContable, EstadoComprobante, LibroMayor
        )
        
        componentes = []
        
        for grupo in grupos:
            # Obtener cuentas que pertenecen a este grupo
            q_filter = Q()
            for prefijo in grupo['prefijos']:
                q_filter |= Q(codigo__startswith=prefijo)
            
            cuentas_ids = list(
                CatalogoContable.objects.filter(q_filter).values_list('id', flat=True)
            )
            
            if not cuentas_ids:
                componentes.append({
                    'codigo': grupo['codigo'],
                    'nombre': grupo['nombre'],
                    'saldo_inicial': 0.0,
                    'movimientos_debito': 0.0,
                    'movimientos_credito': 0.0,
                    'saldo_final': 0.0,
                    'variacion': 0.0,
                })
                continue
            
            # Saldo inicial: del libro mayor periodo anterior o asiento de apertura
            saldo_inicial = Decimal('0')
            periodo_dic_ant = f"{vigencia - 1}-12"
            saldos_mayor = LibroMayor.objects.filter(
                empresa=empresa,
                periodo=periodo_dic_ant,
                cuenta_id__in=cuentas_ids
            ).aggregate(total=Sum('saldo_final'))
            
            if saldos_mayor['total']:
                saldo_inicial = saldos_mayor['total']
            else:
                # Intentar desde asiento de apertura
                asientos_apertura = AsientoContable.objects.filter(
                    comprobante__empresa=empresa,
                    comprobante__vigencia=vigencia,
                    comprobante__tipo__codigo='APERTURA',
                    comprobante__estado=EstadoComprobante.CONTABILIZADO,
                    cuenta_id__in=cuentas_ids
                ).aggregate(
                    total_creditos=Sum('credito'),
                    total_debitos=Sum('debito')
                )
                # Patrimonio es naturaleza CRÉDITO
                saldo_inicial = (asientos_apertura['total_creditos'] or Decimal('0')) - \
                                (asientos_apertura['total_debitos'] or Decimal('0'))
            
            # Movimientos del período
            movimientos = AsientoContable.objects.filter(
                comprobante__empresa=empresa,
                comprobante__vigencia=vigencia,
                comprobante__estado=EstadoComprobante.CONTABILIZADO,
                cuenta_id__in=cuentas_ids
            ).exclude(
                comprobante__tipo__codigo='APERTURA'
            ).aggregate(
                total_debitos=Sum('debito'),
                total_creditos=Sum('credito')
            )
            
            debitos = movimientos['total_debitos'] or Decimal('0')
            creditos = movimientos['total_creditos'] or Decimal('0')
            
            # Patrimonio es naturaleza CRÉDITO: saldo final = inicial + créditos - débitos
            saldo_final = saldo_inicial + creditos - debitos
            variacion = saldo_final - saldo_inicial
            
            componentes.append({
                'codigo': grupo['codigo'],
                'nombre': grupo['nombre'],
                'saldo_inicial': m2(saldo_inicial),
                'movimientos_debito': m2(debitos),
                'movimientos_credito': m2(creditos),
                'saldo_final': m2(saldo_final),
                'variacion': m2(variacion),
            })
        
        return componentes
