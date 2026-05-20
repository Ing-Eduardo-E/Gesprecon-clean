"""
Script para eliminar CDPs específicos: 2025-0091 hasta 2025-0107
"""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from decimal import Decimal
from apps.presupuestal.models import (
    CertificadoDisponibilidadPresupuestal, 
    CDPDetalle, 
    RubroPresupuestal
)
from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import RPDetalleCDP
from django.db import transaction

# Rango de CDPs a eliminar
inicio = 91
fin = 107

print("="*70)
print("SCRIPT DE ELIMINACIÓN DE CDPs")
print("="*70)
print(f"CDPs a eliminar: CDP-2025-{inicio:04d} hasta CDP-2025-{fin:04d}")
print("="*70)

# Generar lista de números de CDP
numeros_cdp = [f'CDP-2025-{i:04d}' for i in range(inicio, fin + 1)]

# Buscar CDPs
cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
    numero_cdp__in=numeros_cdp
).order_by('numero_cdp')

if not cdps.exists():
    print("No se encontraron CDPs en el rango especificado.")
    exit(0)

print(f"\n✓ Encontrados: {cdps.count()} CDPs")
print("-"*70)

# Mostrar información de los CDPs
for cdp in cdps:
    print(f"\nCDP: {cdp.numero_cdp}")
    print(f"  Estado: {cdp.estado}")
    print(f"  Valor: ")
    print(f"  Fecha: {cdp.fecha_elaboracion}")
    print(f"  Objeto: {cdp.objeto_gasto[:50]}...")
    
    # Verificar detalles
    detalles = CDPDetalle.objects.filter(cdp=cdp)
    print(f"  Detalles: {detalles.count()} líneas")
    for detalle in detalles:
        print(f"    - Rubro {detalle.rubro_presupuestal.codigo_completo}: ")
    
    # Verificar RPs relacionados
    rps_relacionados = RPDetalleCDP.objects.filter(cdp=cdp)
    if rps_relacionados.exists():
        print(f"  ⚠️ ADVERTENCIA: Tiene {rps_relacionados.count()} RPs relacionados:")
        for rp_detalle in rps_relacionados:
            print(f"    - RP {rp_detalle.rp.numero_rp}: ")

print("\n" + "="*70)
confirmacion = input("¿Desea eliminar estos CDPs? (escriba 'ELIMINAR' para confirmar): ")

if confirmacion != 'ELIMINAR':
    print("❌ Operación cancelada por el usuario.")
    exit(0)

# Proceder con la eliminación
print("\n" + "="*70)
print("INICIANDO ELIMINACIÓN...")
print("="*70)

try:
    with transaction.atomic():
        # Estadísticas
        total_cdps = 0
        total_detalles = 0
        total_rps_afectados = 0
        rubros_afectados = {}
        
        for cdp in cdps:
            print(f"\nEliminando CDP {cdp.numero_cdp}...")
            
            # 1. Obtener detalles antes de eliminar
            detalles = CDPDetalle.objects.filter(cdp=cdp)
            total_detalles += detalles.count()
            
            # Registrar rubros afectados para recalcular saldos
            for detalle in detalles:
                rubro = detalle.rubro_presupuestal
                if rubro.id not in rubros_afectados:
                    rubros_afectados[rubro.id] = {
                        'rubro': rubro,
                        'valor_liberado': Decimal('0.00')
                    }
                
                # Solo liberar si estaba certificado
                if cdp.estado == 'CERTIFICADO':
                    rubros_afectados[rubro.id]['valor_liberado'] += detalle.valor
            
            # 2. Verificar y eliminar RPs relacionados
            rps_detalles = RPDetalleCDP.objects.filter(cdp=cdp)
            if rps_detalles.exists():
                print(f"  ⚠️ Eliminando {rps_detalles.count()} relaciones con RPs...")
                total_rps_afectados += rps_detalles.count()
                rps_detalles.delete()
            
            # 3. Eliminar detalles del CDP
            print(f"  Eliminando {detalles.count()} detalles...")
            detalles.delete()
            
            # 4. Eliminar CDP
            cdp.delete()
            total_cdps += 1
            print(f"  ✓ CDP eliminado")
        
        # 5. Recalcular saldos de rubros afectados
        if rubros_afectados:
            print(f"\n{'='*70}")
            print("RECALCULANDO SALDOS DE RUBROS AFECTADOS...")
            print(f"{'='*70}")
            
            for rubro_data in rubros_afectados.values():
                rubro = rubro_data['rubro']
                valor_liberado = rubro_data['valor_liberado']
                
                if valor_liberado > 0:
                    # Liberar el saldo (aumentar disponible, reducir ejecutado)
                    rubro.ejecutado -= valor_liberado
                    rubro.disponible += valor_liberado
                    rubro.save(update_fields=['ejecutado', 'disponible'])
                    
                    print(f"  ✓ Rubro {rubro.codigo_completo}")
                    print(f"    Valor liberado: ")
                    print(f"    Nuevo disponible: ")
        
        print(f"\n{'='*70}")
        print("RESUMEN DE ELIMINACIÓN")
        print(f"{'='*70}")
        print(f"✓ CDPs eliminados: {total_cdps}")
        print(f"✓ Detalles eliminados: {total_detalles}")
        print(f"✓ Relaciones RP-CDP eliminadas: {total_rps_afectados}")
        print(f"✓ Rubros actualizados: {len(rubros_afectados)}")
        print(f"{'='*70}")
        print("✓ ELIMINACIÓN COMPLETADA EXITOSAMENTE")
        print(f"{'='*70}")

except Exception as e:
    print(f"\n❌ ERROR durante la eliminación:")
    print(f"   {str(e)}")
    print("   La transacción ha sido revertida.")
    import traceback
    traceback.print_exc()
