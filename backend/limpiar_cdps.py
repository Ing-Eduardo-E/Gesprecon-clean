"""
Script para eliminar TODOS los CDPs y reiniciar numeración
IMPORTANTE: También restaura los saldos de los rubros afectados
"""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from decimal import Decimal
from django.db import connection, transaction
from apps.presupuestal.models import CertificadoDisponibilidadPresupuestal, CDPDetalle, RubroPresupuestal
from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import RPDetalleCDP

print("="*70)
print("SCRIPT DE LIMPIEZA TOTAL DE CDPs")
print("="*70)
print("Este script eliminará TODOS los CDPs y restaurará los saldos de rubros")
print("="*70)

# Obtener nombre real de la tabla
tabla_cdp = CertificadoDisponibilidadPresupuestal._meta.db_table
tabla_detalle = CDPDetalle._meta.db_table

print(f'\nTabla CDP: {tabla_cdp}')
print(f'Tabla Detalle: {tabla_detalle}')

# Contar antes
total_cdps = CertificadoDisponibilidadPresupuestal.objects.count()
total_detalles = CDPDetalle.objects.count()
total_rps = RPDetalleCDP.objects.count()

print(f'\n📊 Estado actual:')
print(f'  - CDPs: {total_cdps}')
print(f'  - Detalles: {total_detalles}')
print(f'  - Relaciones RP-CDP: {total_rps}')

if total_cdps == 0:
    print("\n✓ No hay CDPs para eliminar.")
    exit(0)

print("\n" + "="*70)
confirmacion = input("¿ELIMINAR TODOS LOS CDPs? (escriba 'SI' para confirmar): ")

if confirmacion != 'SI':
    print("❌ Operación cancelada por el usuario.")
    exit(0)

print("\n" + "="*70)
print("INICIANDO LIMPIEZA...")
print("="*70)

try:
    with transaction.atomic():
        # 1. Restaurar saldos de rubros afectados
        print("\n1️⃣ Restaurando saldos de rubros...")
        rubros_afectados = {}
        
        for detalle in CDPDetalle.objects.select_related('cdp', 'rubro_presupuestal'):
            cdp = detalle.cdp
            rubro = detalle.rubro_presupuestal
            
            if rubro.id not in rubros_afectados:
                rubros_afectados[rubro.id] = {
                    'rubro': rubro,
                    'valor_liberado': Decimal('0.00')
                }
            
            # Solo liberar si el CDP estaba certificado
            if cdp.estado == 'CERTIFICADO':
                rubros_afectados[rubro.id]['valor_liberado'] += detalle.valor
        
        # Aplicar restauración de saldos
        for rubro_data in rubros_afectados.values():
            rubro = rubro_data['rubro']
            valor_liberado = rubro_data['valor_liberado']
            
            if valor_liberado > 0:
                rubro.ejecutado -= valor_liberado
                rubro.disponible += valor_liberado
                rubro.save(update_fields=['ejecutado', 'disponible'])
                print(f"  ✓ Rubro {rubro.codigo_completo}: liberados ${valor_liberado:,.2f}")
        
        print(f"  ✓ {len(rubros_afectados)} rubros actualizados")
        
        # 2. Eliminar relaciones RP-CDP
        print("\n2️⃣ Eliminando relaciones RP-CDP...")
        rps_eliminados = RPDetalleCDP.objects.count()
        RPDetalleCDP.objects.all().delete()
        print(f"  ✓ {rps_eliminados} relaciones eliminadas")
        
        # 3. Eliminar detalles y CDPs
        print("\n3️⃣ Eliminando detalles de CDPs...")
        CDPDetalle.objects.all().delete()
        print(f"  ✓ {total_detalles} detalles eliminados")
        
        print("\n4️⃣ Eliminando CDPs...")
        CertificadoDisponibilidadPresupuestal.objects.all().delete()
        print(f"  ✓ {total_cdps} CDPs eliminados")
        
        # 5. Reiniciar secuencias
        print(f'\n5️⃣ Reiniciando secuencias...')
        with connection.cursor() as cursor:
            # Obtener las secuencias de la base de datos
            cursor.execute(f"""
                SELECT pg_get_serial_sequence('{tabla_cdp}', 'id')
            """)
            seq_cdp = cursor.fetchone()[0]
            
            cursor.execute(f"""
                SELECT pg_get_serial_sequence('{tabla_detalle}', 'id')
            """)
            seq_detalle = cursor.fetchone()[0]
            
            print(f'  Secuencia CDP: {seq_cdp}')
            print(f'  Secuencia Detalle: {seq_detalle}')
            
            if seq_cdp:
                cursor.execute(f"ALTER SEQUENCE {seq_cdp} RESTART WITH 1")
            if seq_detalle:
                cursor.execute(f"ALTER SEQUENCE {seq_detalle} RESTART WITH 1")
        
        print(f'\n{"="*70}')
        print('✓ LIMPIEZA COMPLETADA EXITOSAMENTE')
        print(f'{"="*70}')
        print(f'CDPs actuales: {CertificadoDisponibilidadPresupuestal.objects.count()}')
        print('El próximo CDP será: CDP-2025-0001')
        print(f'{"="*70}')

except Exception as e:
    print(f"\n❌ ERROR durante la limpieza:")
    print(f"   {str(e)}")
    print("   La transacción ha sido revertida.")
    import traceback
    traceback.print_exc()
