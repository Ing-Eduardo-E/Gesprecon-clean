"""
Script para recalcular saldos de rubros presupuestales
Útil después de limpiar CDPs manualmente sin anular
"""
import os
import sys
from decimal import Decimal

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.models import CertificadoDisponibilidadPresupuestal

def recalcular_saldos_rubros():
    """
    Recalcula el saldo disponible de todos los rubros de tipo GASTO
    basándose únicamente en los CDPs activos y certificados
    """
    print("=" * 70)
    print("RECALCULANDO SALDOS DE RUBROS PRESUPUESTALES")
    print("=" * 70)
    
    # Obtener todos los rubros de GASTO y filtrar cuentas finales
    rubros_gasto = RubroPresupuestal.objects.filter(
        tipo_presupuesto="GASTO",
        tipo="C"  # Tipo C = Cuenta final/movimiento
    )
    
    print(f"\nTotal de rubros de GASTO (cuentas finales): {rubros_gasto.count()}")
    
    rubros_modificados = 0
    total_liberado = Decimal("0")
    
    for rubro in rubros_gasto:
        # Guardar valores originales
        ejecutado_original = rubro.ejecutado
        disponible_original = rubro.disponible
        
        # Calcular ejecutado real desde CDPs CERTIFICADOS activos
        cdps_certificados = CertificadoDisponibilidadPresupuestal.objects.filter(
            estado="CERTIFICADO",
            activo=True,
            detalles__rubro_presupuestal=rubro
        ).distinct()
        
        ejecutado_real = Decimal("0")
        for cdp in cdps_certificados:
            for detalle in cdp.detalles.filter(rubro_presupuestal=rubro):
                ejecutado_real += detalle.valor
        
        # Recalcular disponible
        disponible_real = rubro.presupuesto_actual - ejecutado_real
        
        # Solo actualizar si hay diferencia
        if ejecutado_original != ejecutado_real or disponible_original != disponible_real:
            diferencia_liberada = ejecutado_original - ejecutado_real
            
            rubro.ejecutado = ejecutado_real
            rubro.disponible = disponible_real
            rubro.save(update_fields=["ejecutado", "disponible", "updated_at"])
            
            rubros_modificados += 1
            total_liberado += diferencia_liberada
            
            if diferencia_liberada > 0:
                print(f"\n✅ {rubro.codigo_completo} - {rubro.nombre_cuenta[:40]}...")
                print(f"   Ejecutado: {ejecutado_original:,.2f} → {ejecutado_real:,.2f}")
                print(f"   Disponible: {disponible_original:,.2f} → {disponible_real:,.2f}")
                print(f"   💰 Liberado: {diferencia_liberada:,.2f}")
    
    print("\n" + "=" * 70)
    print("RESUMEN")
    print("=" * 70)
    print(f"Rubros verificados: {rubros_gasto.count()}")
    print(f"Rubros corregidos: {rubros_modificados}")
    print(f"Total presupuesto liberado: ${total_liberado:,.2f}")
    print("\n✅ RECÁLCULO COMPLETADO")
    print("=" * 70)

if __name__ == "__main__":
    recalcular_saldos_rubros()
