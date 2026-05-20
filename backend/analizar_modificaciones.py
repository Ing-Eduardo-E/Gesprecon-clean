import os
import sys
from decimal import Decimal

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal

def analizar_rubro(rubro_id):
    try:
        rubro = RubroPresupuestal.objects.get(id=rubro_id)
        
        print("\n" + "="*80)
        print(f"ANÁLISIS DE RUBRO ID: {rubro.id}")
        print("="*80)
        print(f"Código: {rubro.codigo_completo}")
        print(f"Nombre: {rubro.nombre_cuenta}")
        print(f"Tipo: {rubro.tipo_presupuesto}")
        
        print("\n" + "-"*80)
        print("VALORES EN BASE DE DATOS")
        print("-"*80)
        print(f"Presupuesto inicial:  ${rubro.presupuesto_inicial:>15,.2f}")
        print(f"Presupuesto actual:   ${rubro.presupuesto_actual:>15,.2f}")
        print(f"Ejecutado:            ${rubro.ejecutado:>15,.2f}")
        print(f"Disponible:           ${rubro.disponible:>15,.2f}")
        
        # Obtener detalles de modificaciones donde la solicitud esté aprobada
        detalles = DetalleModificacionPresupuestal.objects.filter(
            rubro=rubro,
            solicitud__estado="APROBADO"
        ).order_by("created_at")
        
        print("\n" + "-"*80)
        print(f"MODIFICACIONES APROBADAS: {detalles.count()}")
        print("-"*80)
        
        aumentos = Decimal("0")
        disminuciones = Decimal("0")
        creditos = Decimal("0")
        contracreditos = Decimal("0")
        
        for i, detalle in enumerate(detalles, 1):
            print(f"{i}. {detalle.tipo_movimiento:15} ${detalle.monto:>15,.2f}  ({detalle.created_at.strftime(\"%Y-%m-%d\")})")
            
            if detalle.tipo_movimiento == "AUMENTO":
                aumentos += detalle.monto
            elif detalle.tipo_movimiento == "DISMINUCION":
                disminuciones += detalle.monto
            elif detalle.tipo_movimiento == "CREDITO":
                creditos += detalle.monto
            elif detalle.tipo_movimiento == "CONTRACREDITO":
                contracreditos += detalle.monto
        
        print("\n" + "-"*80)
        print("RESUMEN DE MODIFICACIONES")
        print("-"*80)
        print(f"+ Aumentos:           ${aumentos:>15,.2f}")
        print(f"- Disminuciones:      ${disminuciones:>15,.2f}")
        print(f"+ Créditos:           ${creditos:>15,.2f}")
        print(f"- Contracréditos:     ${contracreditos:>15,.2f}")
        
        # Calcular presupuesto modificado correcto
        presupuesto_modificado = (
            rubro.presupuesto_inicial + 
            aumentos - 
            disminuciones + 
            creditos - 
            contracreditos
        )
        
        disponible_calculado = presupuesto_modificado - rubro.ejecutado
        
        print("\n" + "-"*80)
        print("CÁLCULO CORRECTO")
        print("-"*80)
        print(f"Presupuesto inicial:  ${rubro.presupuesto_inicial:>15,.2f}")
        print(f"+ Aumentos:           ${aumentos:>15,.2f}")
        print(f"- Disminuciones:      ${disminuciones:>15,.2f}")
        print(f"+ Créditos:           ${creditos:>15,.2f}")
        print(f"- Contracréditos:     ${contracreditos:>15,.2f}")
        print(f"                      {'-'*17}")
        print(f"= Presup. modificado: ${presupuesto_modificado:>15,.2f}")
        print(f"- Ejecutado:          ${rubro.ejecutado:>15,.2f}")
        print(f"                      {'-'*17}")
        print(f"= Disponible:         ${disponible_calculado:>15,.2f}")
        
        # Mostrar discrepancias
        diff_actual = rubro.presupuesto_actual - presupuesto_modificado
        diff_disponible = rubro.disponible - disponible_calculado
        
        print("\n" + "-"*80)
        print("DISCREPANCIAS")
        print("-"*80)
        print(f"Presupuesto actual:")
        print(f"  BD dice:            ${rubro.presupuesto_actual:>15,.2f}")
        print(f"  Calculado:          ${presupuesto_modificado:>15,.2f}")
        print(f"  Diferencia:         ${diff_actual:>15,.2f}")
        
        print(f"\nDisponible:")
        print(f"  BD dice:            ${rubro.disponible:>15,.2f}")
        print(f"  Calculado:          ${disponible_calculado:>15,.2f}")
        print(f"  Diferencia:         ${diff_disponible:>15,.2f}")
        
        if abs(diff_actual) > 0.01 or abs(diff_disponible) > 0.01:
            print("\n" + "="*80)
            print("⚠️  CORRECCIÓN NECESARIA")
            print("="*80)
        else:
            print("\n" + "="*80)
            print("✅  VALORES CORRECTOS")
            print("="*80)
        
    except RubroPresupuestal.DoesNotExist:
        print(f"ERROR: Rubro con ID {rubro_id} no existe")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        rubro_id = int(sys.argv[1])
    else:
        rubro_id = 80  # Default
    
    analizar_rubro(rubro_id)