"""
Script para Corregir Saldos de Rubros Presupuestales
=====================================================

PROBLEMA DETECTADO:
El código anterior duplicaba los compromisos:
- CDP.certificar() sumaba al ejecutado
- RP.expedir() TAMBIÉN sumaba al ejecutado
Resultado: ejecutado duplicado

SOLUCIÓN IMPLEMENTADA:
- CDP solo certifica disponibilidad (NO afecta saldos)
- RP es el que compromete recursos (SÍ afecta saldos)

Este script:
1. Recalcula el ejecutado de cada rubro basándose SOLO en RPs EXPEDIDOS
2. Actualiza el disponible = presupuesto_actual - ejecutado
3. Genera reporte de correcciones realizadas
"""
import os
import sys
from decimal import Decimal
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.db import transaction
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.rp import RPDetalleRubro

def corregir_saldos_rubros():
    """
    Recalcula saldos de rubros basándose SOLO en RPs expedidos
    """
    print("=" * 50)
    print("CORRECCIÓN DE SALDOS PRESUPUESTALES")
    print("=" * 50)
    print()
    print("ANTES: CDP y RP duplicaban el ejecutado")
    print("AHORA: Solo RP afecta el ejecutado")
    print()
    
    # Tipo 'C' son cuentas finales que pueden tener CDP/RP
    rubros = RubroPresupuestal.objects.filter(
        tipo_presupuesto='GASTO',
        tipo='C',  # Tipo C son cuentas finales
        activo=True
    ).order_by('vigencia', 'codigo_completo')
    
    total_rubros = rubros.count()
    print(f"Total de rubros a procesar: {total_rubros}")
    print()
    
    if total_rubros == 0:
        print("⚠️ No hay rubros para procesar")
        return
    
    # Confirmar antes de proceder
    respuesta = input("¿Desea continuar con la corrección? (s/n): ")
    if respuesta.lower() != 's':
        print("Operación cancelada")
        return
    
    rubros_corregidos = 0
    rubros_sin_cambios = 0
    diferencia_total_liberada = Decimal('0.00')
    
    correcciones = []
    
    with transaction.atomic():
        for i, rubro in enumerate(rubros, 1):
            try:
                ejecutado_anterior = rubro.ejecutado
                disponible_anterior = rubro.disponible
                
                # Calcular ejecutado CORRECTO: Solo RPs EXPEDIDOS (no anulados)
                rps_expedidos = RPDetalleRubro.objects.filter(
                    rubro_presupuestal=rubro,
                    rp__activo=True,
                    rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO']
                )
                
                ejecutado_correcto = Decimal('0.00')
                for detalle_rp in rps_expedidos:
                    ejecutado_correcto += detalle_rp.valor
                
                # Redondear a 2 decimales
                ejecutado_correcto = ejecutado_correcto.quantize(Decimal('0.01'))
                
                # Calcular disponible correcto
                disponible_correcto = rubro.presupuesto_actual - ejecutado_correcto
                disponible_correcto = disponible_correcto.quantize(Decimal('0.01'))
                
                # Verificar si hay diferencias
                if ejecutado_anterior != ejecutado_correcto or disponible_anterior != disponible_correcto:
                    diferencia_ejecutado = ejecutado_anterior - ejecutado_correcto
                    diferencia_disponible = disponible_correcto - disponible_anterior
                    
                    # Actualizar rubro
                    rubro.ejecutado = ejecutado_correcto
                    rubro.disponible = disponible_correcto
                    rubro.save(update_fields=['ejecutado', 'disponible', 'updated_at'])
                    
                    rubros_corregidos += 1
                    diferencia_total_liberada += diferencia_ejecutado
                    
                    correcciones.append({
                        'rubro': f"{rubro.codigo_completo} - {rubro.nombre_cuenta}",
                        'vigencia': rubro.vigencia,
                        'ejecutado_anterior': float(ejecutado_anterior),
                        'ejecutado_correcto': float(ejecutado_correcto),
                        'diferencia_liberada': float(diferencia_ejecutado),
                        'disponible_anterior': float(disponible_anterior),
                        'disponible_nuevo': float(disponible_correcto),
                        'cantidad_rps': rps_expedidos.count()
                    })
                    
                    print(f"✅ [{i}/{total_rubros}] {rubro.codigo_completo}")
                    print(f"   Ejecutado: ${ejecutado_anterior:,.2f} → ${ejecutado_correcto:,.2f}")
                    print(f"   Disponible: ${disponible_anterior:,.2f} → ${disponible_correcto:,.2f}")
                    print(f"   Liberado: ${diferencia_ejecutado:,.2f}")
                    print()
                else:
                    rubros_sin_cambios += 1
                    
            except Exception as e:
                print(f"❌ Error en rubro {rubro.codigo_completo}: {str(e)}")
                continue
    
    print()
    print("=" * 50)
    print("RESUMEN DE LA CORRECCIÓN")
    print("=" * 50)
    print(f"Rubros procesados: {total_rubros}")
    print(f"Rubros corregidos: {rubros_corregidos}")
    print(f"Rubros sin cambios: {rubros_sin_cambios}")
    print(f"Total liberado: ${diferencia_total_liberada:,.2f}")
    print()
    
    # Generar archivo de reporte
    if correcciones:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        reporte_file = f"reporte_correccion_saldos_{timestamp}.txt"
        
        with open(reporte_file, 'w', encoding='utf-8') as f:
            f.write("REPORTE DE CORRECCIÓN DE SALDOS PRESUPUESTALES\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Rubros corregidos: {rubros_corregidos}\n")
            f.write(f"Total liberado: ${diferencia_total_liberada:,.2f}\n\n")
            f.write("-" * 80 + "\n\n")
            
            for corr in correcciones:
                f.write(f"Rubro: {corr['rubro']}\n")
                f.write(f"Vigencia: {corr['vigencia']}\n")
                f.write(f"RPs Expedidos: {corr['cantidad_rps']}\n")
                f.write(f"Ejecutado Anterior: ${corr['ejecutado_anterior']:,.2f}\n")
                f.write(f"Ejecutado Correcto: ${corr['ejecutado_correcto']:,.2f}\n")
                f.write(f"Diferencia Liberada: ${corr['diferencia_liberada']:,.2f}\n")
                f.write(f"Disponible Anterior: ${corr['disponible_anterior']:,.2f}\n")
                f.write(f"Disponible Nuevo: ${corr['disponible_nuevo']:,.2f}\n")
                f.write("-" * 80 + "\n")
        
        print(f"✅ Reporte generado: {reporte_file}")

if __name__ == '__main__':
    corregir_saldos_rubros()
