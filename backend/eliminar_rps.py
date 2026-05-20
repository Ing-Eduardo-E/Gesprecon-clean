import os
import sys
import django

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection, transaction

with connection.cursor() as cursor:
    with transaction.atomic():
        estados = ['BORRADOR', 'EXPEDIDO']
        
        cursor.execute('SELECT id, numero_rp, estado FROM presupuestal_rp WHERE estado IN %s', (tuple(estados),))
        rps = cursor.fetchall()
        
        if not rps:
            print('No hay RPs en estado BORRADOR o EXPEDIDO')
        else:
            print(f'Se eliminaran {len(rps)} RPs:')
            for rp in rps:
                print(f'  - RP {rp[1]} Estado: {rp[2]}')
            
            rp_ids = tuple(rp[0] for rp in rps)
            
            # Eliminar cronograma de pagos
            cursor.execute('DELETE FROM presupuestal_cronograma_pago WHERE rp_id IN %s', (rp_ids,))
            cronograma = cursor.rowcount
            print(f'Eliminadas {cronograma} cuotas del cronograma')
            
            # Eliminar detalles CDP
            cursor.execute('DELETE FROM presupuestal_rp_detalle_cdp WHERE rp_id IN %s', (rp_ids,))
            detalles_cdp = cursor.rowcount
            print(f'Eliminados {detalles_cdp} detalles CDP')
            
            # Eliminar detalles rubros
            cursor.execute('DELETE FROM presupuestal_rp_detalle_rubro WHERE rp_id IN %s', (rp_ids,))
            detalles_rubros = cursor.rowcount
            print(f'Eliminados {detalles_rubros} detalles rubros')
            
            # Eliminar RPs
            cursor.execute('DELETE FROM presupuestal_rp WHERE id IN %s', (rp_ids,))
            rps_eliminados = cursor.rowcount
            print(f'Eliminados {rps_eliminados} RPs')
            print('\nProceso completado exitosamente!')
