import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.presupuestal.infrastructure.models import RubroPresupuestal
from apps.presupuestal.infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal
from decimal import Decimal

# Buscar rubro
codigo_rubro = '2.1.2.02.01.005'
rubros = RubroPresupuestal.objects.filter(codigo_completo=codigo_rubro)

print(f'\nBUSQUEDA DE RUBRO: {codigo_rubro}')
print(f'Rubros encontrados: {rubros.count()}')

for rubro in rubros:
    print(f'\nRUBRO ENCONTRADO:')
    print(f'  ID: {rubro.id}')
    print(f'  Codigo: {rubro.codigo_completo}')
    print(f'  Nombre: {rubro.nombre_cuenta}')
    print(f'  Vigencia: {rubro.vigencia}')
    print(f'  Tipo: {rubro.tipo_presupuesto}')
    inicial = float(rubro.presupuesto_inicial)
    actual = float(rubro.presupuesto_actual)
    ejecutado = float(rubro.ejecutado)
    disponible = float(rubro.disponible)
    print(f'  Presupuesto Inicial: {inicial:,.0f}')
    print(f'  Presupuesto Actual BD: {actual:,.0f}')
    print(f'  Ejecutado: {ejecutado:,.0f}')
    print(f'  Disponible BD: {disponible:,.0f}')
    
    # Buscar modificaciones EJECUTADAS
    print(f'\nMODIFICACIONES EJECUTADAS:')
    detalles = DetalleModificacionPresupuestal.objects.filter(
        rubro_id=rubro.id,
        solicitud__estado='EJECUTADO'
    ).select_related('solicitud', 'solicitud__acto_administrativo')
    
    if detalles.count() == 0:
        print('  No hay modificaciones ejecutadas')
    else:
        aumentos = Decimal('0')
        disminuciones = Decimal('0')
        creditos = Decimal('0')
        contracreditos = Decimal('0')
        
        for detalle in detalles:
            tipo = detalle.tipo_movimiento
            monto = float(detalle.monto)
            if detalle.solicitud.acto_administrativo:
                fecha = detalle.solicitud.acto_administrativo.fecha_generacion
                acto = detalle.solicitud.acto_administrativo.numero_acto
            else:
                fecha = 'Sin fecha'
                acto = 'Sin acto'
            
            print(f'  - {tipo}: {monto:,.0f} (Acto: {acto}, Fecha: {fecha})')
            
            if tipo == 'AUMENTO':
                aumentos += detalle.monto
            elif tipo == 'DISMINUCION':
                disminuciones += detalle.monto
            elif tipo == 'CREDITO':
                creditos += detalle.monto
            elif tipo == 'CONTRACREDITO':
                contracreditos += detalle.monto
        
        print(f'\nRESUMEN MODIFICACIONES:')
        print(f'  Total Aumentos: {float(aumentos):,.0f}')
        print(f'  Total Disminuciones: {float(disminuciones):,.0f}')
        print(f'  Total Creditos: {float(creditos):,.0f}')
        print(f'  Total Contracreditos: {float(contracreditos):,.0f}')
        
        presupuesto_calculado = (
            rubro.presupuesto_inicial +
            aumentos -
            disminuciones +
            creditos -
            contracreditos
        )
        
        print(f'\nCALCULO CORRECTO:')
        print(f'  Inicial: {inicial:,.0f}')
        print(f'  + Aumentos: {float(aumentos):,.0f}')
        print(f'  - Disminuciones: {float(disminuciones):,.0f}')
        print(f'  + Creditos: {float(creditos):,.0f}')
        print(f'  - Contracreditos: {float(contracreditos):,.0f}')
        print(f'  = Esperado: {float(presupuesto_calculado):,.0f}')
        print(f'  BD Actual: {actual:,.0f}')
        
        diferencia = rubro.presupuesto_actual - presupuesto_calculado
        if abs(diferencia) > Decimal('0.01'):
            print(f'\n  DISCREPANCIA: {float(diferencia):,.0f}')
        else:
            print(f'\n  Correcto')
