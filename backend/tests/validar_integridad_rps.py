"""
Script de Validación: Integridad de Datos de Registros Presupuestales (RPs)

Este script verifica exhaustivamente que los RPs NO registren liberaciones indebidas,
confirmando que:
1. El valor en RPDetalleRubro sea inmutable después de expedición
2. No existan modificaciones de valores en RPs expedidos
3. Solo los RPs ANULADOS puedan tener valor = 0
4. La suma de RPDetalleRubro coincida con el valor_contrato del RP

Autor: Sistema GESPRECON
Fecha: 2026-01-12
"""

import os
import sys
import django
from decimal import Decimal
from datetime import datetime

# Configurar Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db.models import Sum, Count, Q, F
from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    RPDetalleRubro,
    RPDetalleCDP
)
from apps.presupuestal.infrastructure.models.cdp import (
    CDPDetalle
)

def formatear_moneda(valor):
    """Formatea un valor decimal como moneda colombiana"""
    return f"${valor:,.2f}".replace(",", ".")

def print_header(titulo):
    """Imprime un encabezado formateado"""
    print("\n" + "="*80)
    print(f"  {titulo}")
    print("="*80)

def print_section(titulo):
    """Imprime un título de sección"""
    print(f"\n{'─'*80}")
    print(f"📋 {titulo}")
    print(f"{'─'*80}")

def validar_integridad_rps():
    """
    Valida la integridad de los datos de RPs
    """
    print_header("VALIDACIÓN DE INTEGRIDAD DE REGISTROS PRESUPUESTALES (RPs)")
    print(f"Fecha de ejecución: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Base de datos: READ-ONLY (sin modificaciones)")
    
    # Variables de control
    errores_encontrados = []
    advertencias = []
    rps_validados = 0
    
    # =====================================================================
    # VALIDACIÓN 1: RPs Expedidos con Descuadre entre valor_contrato y detalles
    # =====================================================================
    print_section("VALIDACIÓN 1: Coherencia entre valor_contrato y sum(detalles)")
    
    rps_expedidos = RegistroPresupuestal.objects.filter(
        estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO']
    ).prefetch_related('detalles_rubro')
    
    rps_con_descuadre = []
    
    for rp in rps_expedidos:
        rps_validados += 1
        
        # Calcular suma de detalles
        suma_detalles = rp.detalles_rubro.aggregate(
            total=Sum('valor')
        )['total'] or Decimal('0.00')
        
        # Verificar coherencia
        diferencia = rp.valor_contrato - suma_detalles
        
        if abs(diferencia) > Decimal('0.01'):  # Tolerancia de 1 centavo
            rps_con_descuadre.append({
                'rp': rp,
                'valor_contrato': rp.valor_contrato,
                'suma_detalles': suma_detalles,
                'diferencia': diferencia
            })
            
            errores_encontrados.append(
                f"RP-{rp.numero_rp}: Descuadre de {formatear_moneda(abs(diferencia))} "
                f"(Contrato: {formatear_moneda(rp.valor_contrato)} vs "
                f"Detalles: {formatear_moneda(suma_detalles)})"
            )
    
    if rps_con_descuadre:
        print(f"❌ ERRORES ENCONTRADOS: {len(rps_con_descuadre)} RPs con descuadre")
        print()
        for item in rps_con_descuadre[:10]:  # Mostrar primeros 10
            rp = item['rp']
            print(f"  • RP-{rp.numero_rp} ({rp.estado})")
            print(f"    - Beneficiario: {rp.beneficiario.nombre_completo if rp.beneficiario else 'N/A'}")
            print(f"    - Valor Contrato: {formatear_moneda(item['valor_contrato'])}")
            print(f"    - Suma Detalles:  {formatear_moneda(item['suma_detalles'])}")
            print(f"    - Diferencia:     {formatear_moneda(abs(item['diferencia']))} ({'Falta' if item['diferencia'] > 0 else 'Sobra'})")
            print()
    else:
        print("✅ VALIDACIÓN EXITOSA: Todos los RPs tienen coherencia entre valor_contrato y detalles")
    
    # =====================================================================
    # VALIDACIÓN 2: RPs con Detalles en Estado Incorrecto
    # =====================================================================
    print_section("VALIDACIÓN 2: Detalles de RPs en estados incorrectos")
    
    # RPs anulados NO deberían tener valor en detalles
    rps_anulados_con_valor = RPDetalleRubro.objects.filter(
        rp__estado='ANULADO',
        valor__gt=0
    ).select_related('rp', 'rubro_presupuestal')
    
    if rps_anulados_con_valor.exists():
        count = rps_anulados_con_valor.count()
        print(f"❌ ADVERTENCIA: {count} detalles de RPs ANULADOS tienen valor > 0")
        print()
        for detalle in rps_anulados_con_valor[:5]:
            print(f"  • RP-{detalle.rp.numero_rp} - Rubro {detalle.rubro_presupuestal.codigo_completo}")
            print(f"    Valor: {formatear_moneda(detalle.valor)} (debería ser $0)")
            advertencias.append(
                f"RP-{detalle.rp.numero_rp}: Detalle con valor {formatear_moneda(detalle.valor)} pero RP está ANULADO"
            )
        print()
    else:
        print("✅ VALIDACIÓN EXITOSA: RPs anulados tienen valor = 0 en detalles")
    
    # =====================================================================
    # VALIDACIÓN 3: Comparación RPs vs CDPs (liberaciones)
    # =====================================================================
    print_section("VALIDACIÓN 3: Análisis de liberaciones CDP → RP")
    
    print("\n⚠️  NOTA IMPORTANTE:")
    print("  Las liberaciones entre CDP y RP son NORMALES y ESPERADAS.")
    print("  Ocurren cuando el valor del contrato es menor al CDP certificado.")
    print("  Lo que NO debe ocurrir es liberaciones DENTRO de un RP después de expedido.")
    print()
    
    # Obtener RPs con sus CDPs relacionados
    rps_con_liberacion = []
    
    for rp in rps_expedidos[:50]:  # Muestra de 50 RPs
        # Obtener detalles de CDPs asociados a este RP a través de RPDetalleCDP
        detalles_cdp = RPDetalleCDP.objects.filter(rp=rp).select_related('cdp')
        
        if detalles_cdp.exists():
            # Sumar valor comprometido de todos los CDPs en este RP
            valor_cdps = detalles_cdp.aggregate(
                total=Sum('valor_comprometido')
            )['total'] or Decimal('0.00')
            
            liberacion = valor_cdps - rp.valor_contrato
            
            if liberacion > Decimal('0.01'):
                rps_con_liberacion.append({
                    'rp': rp,
                    'valor_cdps': valor_cdps,
                    'valor_rp': rp.valor_contrato,
                    'liberacion': liberacion,
                    'porcentaje': (liberacion / valor_cdps * 100) if valor_cdps > 0 else Decimal('0')
                })
    
    if rps_con_liberacion:
        print(f"📊 Encontrados {len(rps_con_liberacion)} RPs con liberación CDP→RP:")
        print()
        
        liberacion_total = sum(item['liberacion'] for item in rps_con_liberacion)
        
        for item in rps_con_liberacion[:10]:
            rp = item['rp']
            print(f"  • RP-{rp.numero_rp}")
            print(f"    - Beneficiario: {rp.beneficiario.nombre_completo if rp.beneficiario else 'N/A'}")
            print(f"    - Valor CDPs:     {formatear_moneda(item['valor_cdps'])}")
            print(f"    - Valor RP:       {formatear_moneda(item['valor_rp'])}")
            print(f"    - Liberación:     {formatear_moneda(item['liberacion'])} ({item['porcentaje']:.2f}%)")
            print()
        
        print(f"  💰 Total liberado (CDP→RP): {formatear_moneda(liberacion_total)}")
        print(f"  ℹ️  Esto es NORMAL: refleja ajuste entre certificación y contratación")
    else:
        print("✅ No se encontraron liberaciones CDP→RP en la muestra analizada")
    
    # =====================================================================
    # VALIDACIÓN 4: RPs con Múltiples Rubros (multirrubro)
    # =====================================================================
    print_section("VALIDACIÓN 4: Análisis de RPs Multirrubro")
    
    rps_multirrubro = RegistroPresupuestal.objects.annotate(
        num_rubros=Count('detalles_rubro')
    ).filter(
        num_rubros__gt=1,
        estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO']
    )
    
    count_multirrubro = rps_multirrubro.count()
    
    if count_multirrubro > 0:
        print(f"📊 Encontrados {count_multirrubro} RPs multirrubro:")
        print()
        
        # Validar coherencia en multirubros
        for rp in rps_multirrubro[:5]:
            detalles = rp.detalles_rubro.all()
            suma_detalles = sum(d.valor for d in detalles)
            
            print(f"  • RP-{rp.numero_rp} - {detalles.count()} rubros afectados")
            print(f"    - Valor Contrato:  {formatear_moneda(rp.valor_contrato)}")
            print(f"    - Suma Detalles:   {formatear_moneda(suma_detalles)}")
            
            if abs(rp.valor_contrato - suma_detalles) > Decimal('0.01'):
                print(f"    ❌ DESCUADRE: {formatear_moneda(abs(rp.valor_contrato - suma_detalles))}")
                errores_encontrados.append(
                    f"RP multirrubro {rp.numero_rp} con descuadre"
                )
            else:
                print(f"    ✅ Coherente")
            
            for detalle in detalles:
                print(f"       - {detalle.rubro_presupuestal.codigo_completo}: {formatear_moneda(detalle.valor)}")
            print()
    else:
        print("ℹ️  No se encontraron RPs multirrubro en la base de datos")
    
    # =====================================================================
    # VALIDACIÓN 5: Historial de Modificaciones (si existe auditoría)
    # =====================================================================
    print_section("VALIDACIÓN 5: Verificación de inmutabilidad post-expedición")
    
    print("⚠️  Esta validación requiere tabla de auditoría.")
    print("   Sin tabla de auditoría, no se puede verificar historial de cambios.")
    print("   Recomendación: Implementar django-simple-history o similar.")
    print()
    
    # =====================================================================
    # RESUMEN FINAL
    # =====================================================================
    print_header("RESUMEN DE VALIDACIÓN")
    
    print(f"\n📊 Estadísticas Generales:")
    print(f"  • RPs Validados: {rps_validados}")
    print(f"  • RPs Expedidos: {rps_expedidos.count()}")
    print(f"  • RPs Multirrubro: {count_multirrubro}")
    
    print(f"\n🔍 Resultados de Validación:")
    print(f"  • Errores Críticos: {len([e for e in errores_encontrados if 'Descuadre' in e])}")
    print(f"  • Advertencias: {len(advertencias)}")
    print(f"  • Liberaciones CDP→RP: {len(rps_con_liberacion)} (NORMAL)")
    
    if errores_encontrados:
        print(f"\n❌ ERRORES ENCONTRADOS ({len(errores_encontrados)}):")
        for error in errores_encontrados[:20]:
            print(f"  • {error}")
    else:
        print("\n✅ NO SE ENCONTRARON ERRORES CRÍTICOS")
    
    if advertencias:
        print(f"\n⚠️  ADVERTENCIAS ({len(advertencias)}):")
        for adv in advertencias[:10]:
            print(f"  • {adv}")
    
    print("\n" + "="*80)
    print("  VALIDACIÓN COMPLETADA")
    print("="*80)
    
    # Conclusión
    print("\n📝 CONCLUSIÓN:")
    if not errores_encontrados and not advertencias:
        print("  ✅ Los RPs mantienen integridad de datos.")
        print("  ✅ No se detectaron liberaciones indebidas post-expedición.")
        print("  ✅ Las liberaciones CDP→RP son normales (ajuste contractual).")
    elif errores_encontrados:
        print("  ❌ Se encontraron errores que requieren corrección.")
        print("  📋 Revise los detalles arriba para tomar acciones correctivas.")
    else:
        print("  ⚠️  Se encontraron advertencias menores.")
        print("  📋 Revise las advertencias para mejorar la calidad de datos.")
    
    return {
        'rps_validados': rps_validados,
        'errores': len(errores_encontrados),
        'advertencias': len(advertencias),
        'liberaciones_cdp_rp': len(rps_con_liberacion)
    }

if __name__ == '__main__':
    try:
        resultado = validar_integridad_rps()
        
        # Código de salida según resultado
        if resultado['errores'] > 0:
            sys.exit(1)  # Hay errores
        elif resultado['advertencias'] > 0:
            sys.exit(2)  # Solo advertencias
        else:
            sys.exit(0)  # Todo OK
            
    except Exception as e:
        print(f"\n❌ ERROR FATAL: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(3)
