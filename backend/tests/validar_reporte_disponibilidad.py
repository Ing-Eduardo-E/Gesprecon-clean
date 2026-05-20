"""
Script de validación: Reporte de Disponibilidad Presupuestal
Verifica que el cálculo del saldo disponible refleja correctamente las liberaciones
SIN MODIFICAR LA BASE DE DATOS (solo lectura)
"""
import os
import sys
import django
from decimal import Decimal

# Configurar Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.presupuestal.infrastructure.models import RubroPresupuestal
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal, CDPDetalle
from django.contrib.auth import get_user_model

User = get_user_model()

def validar_calculo_disponibilidad():
    """Valida que el cálculo de disponibilidad sea consistente"""
    
    print("\n" + "="*80)
    print("VALIDACIÓN: Reporte de Disponibilidad Presupuestal")
    print("="*80)
    
    # Obtener rubros tipo C (cuentas finales) que tengan CDPs
    rubros_con_cdps = RubroPresupuestal.objects.filter(
        tipo='C',
        activo=True
    ).exclude(
        presupuesto_actual=Decimal('0.00')
    )[:10]  # Limitar a 10 para no saturar
    
    if not rubros_con_cdps.exists():
        print("\n⚠️  No hay rubros con presupuesto para validar")
        return
    
    print(f"\n📊 Validando {rubros_con_cdps.count()} rubros...\n")
    
    total_validaciones = 0
    validaciones_correctas = 0
    validaciones_incorrectas = 0
    
    for rubro in rubros_con_cdps:
        # Obtener CDPs certificados históricos para este rubro
        cdps_historicos = CDPDetalle.objects.filter(
            rubro_presupuestal=rubro,
            cdp__estado='CERTIFICADO',
            cdp__vigencia_fiscal=rubro.vigencia
        )
        
        valor_cdps_historicos = sum(
            detalle.valor for detalle in cdps_historicos
        ) if cdps_historicos.exists() else Decimal('0.00')
        
        # Calcular disponible según fórmula ANTIGUA (incorrecta)
        disponible_antiguo = rubro.presupuesto_actual - valor_cdps_historicos
        
        # Obtener disponible según fórmula NUEVA (correcta)
        disponible_nuevo = rubro.disponible
        
        # Calcular manualmente según modelo
        disponible_calculado = rubro.presupuesto_actual - rubro.ejecutado - rubro.cdps_certificados
        
        total_validaciones += 1
        
        # Verificar que disponible_nuevo == disponible_calculado
        if abs(disponible_nuevo - disponible_calculado) < Decimal('0.01'):
            validaciones_correctas += 1
            estado = "✅"
        else:
            validaciones_incorrectas += 1
            estado = "❌"
        
        # Mostrar solo si hay diferencia o si hay actividad
        if valor_cdps_historicos > 0 or rubro.ejecutado > 0:
            print(f"{estado} Rubro: {rubro.codigo_completo}")
            print(f"   Presupuesto Actual: ${rubro.presupuesto_actual:,.2f}")
            print(f"   CDPs Históricos: ${valor_cdps_historicos:,.2f}")
            print(f"   Ejecutado: ${rubro.ejecutado:,.2f}")
            print(f"   CDPs Reservados: ${rubro.cdps_certificados:,.2f}")
            print(f"   ")
            print(f"   Disponible ANTIGUO (presup - cdps_hist): ${disponible_antiguo:,.2f}")
            print(f"   Disponible NUEVO (campo modelo): ${disponible_nuevo:,.2f}")
            print(f"   Disponible CALCULADO (presup - ejec - cdps): ${disponible_calculado:,.2f}")
            
            if abs(disponible_antiguo - disponible_nuevo) > Decimal('0.01'):
                diferencia = disponible_nuevo - disponible_antiguo
                print(f"   🔄 DIFERENCIA (liberaciones): ${diferencia:,.2f}")
            
            if abs(disponible_nuevo - disponible_calculado) > Decimal('0.01'):
                print(f"   ⚠️  ERROR: disponible del modelo NO coincide con cálculo manual")
            
            print()
    
    # Resumen
    print("="*80)
    print("RESUMEN DE VALIDACIÓN")
    print("="*80)
    print(f"Total rubros validados: {total_validaciones}")
    print(f"Validaciones correctas: {validaciones_correctas} ✅")
    print(f"Validaciones incorrectas: {validaciones_incorrectas} ❌")
    
    if validaciones_incorrectas == 0:
        print("\n🎉 ÉXITO: Todos los cálculos son consistentes")
        print("   El campo 'disponible' del modelo refleja correctamente:")
        print("   disponible = presupuesto_actual - ejecutado - cdps_certificados")
    else:
        print("\n⚠️  ADVERTENCIA: Se encontraron inconsistencias")
        print("   Verificar que el modelo RubroPresupuestal se actualice correctamente")
    
    print("="*80)

def validar_escenario_liberacion():
    """Busca un escenario real donde haya habido liberaciones"""
    
    print("\n" + "="*80)
    print("BÚSQUEDA DE ESCENARIOS CON LIBERACIONES")
    print("="*80)
    
    # Buscar rubros donde ejecutado + cdps_certificados < suma de CDPs históricos
    rubros = RubroPresupuestal.objects.filter(tipo='C', activo=True)
    
    escenarios_encontrados = 0
    
    for rubro in rubros[:50]:  # Revisar primeros 50
        cdps_historicos = CDPDetalle.objects.filter(
            rubro_presupuestal=rubro,
            cdp__estado='CERTIFICADO',
            cdp__vigencia_fiscal=rubro.vigencia
        )
        
        if not cdps_historicos.exists():
            continue
            
        valor_cdps_historicos = sum(detalle.valor for detalle in cdps_historicos)
        compromisos_actuales = rubro.ejecutado + rubro.cdps_certificados
        
        # Si los compromisos actuales son menores que los CDPs históricos,
        # significa que hubo liberaciones
        if valor_cdps_historicos > compromisos_actuales + Decimal('1.00'):
            escenarios_encontrados += 1
            liberacion = valor_cdps_historicos - compromisos_actuales
            
            print(f"\n🔄 Escenario #{escenarios_encontrados}: {rubro.codigo_completo}")
            print(f"   Presupuesto: ${rubro.presupuesto_actual:,.2f}")
            print(f"   CDPs Históricos: ${valor_cdps_historicos:,.2f}")
            print(f"   Ejecutado: ${rubro.ejecutado:,.2f}")
            print(f"   CDPs Reservados: ${rubro.cdps_certificados:,.2f}")
            print(f"   Compromisos Actuales: ${compromisos_actuales:,.2f}")
            print(f"   Liberación Detectada: ${liberacion:,.2f}")
            print(f"   ")
            print(f"   Disponible ANTIGUO: ${rubro.presupuesto_actual - valor_cdps_historicos:,.2f}")
            print(f"   Disponible NUEVO: ${rubro.disponible:,.2f}")
            print(f"   Incremento por liberación: ${liberacion:,.2f}")
            
            if escenarios_encontrados >= 3:
                break
    
    if escenarios_encontrados == 0:
        print("\n📝 No se encontraron escenarios con liberaciones en los datos actuales")
        print("   Esto es normal si no se han expedido RPs con diferencias")
    
    print("="*80)

if __name__ == "__main__":
    try:
        print("\n🔍 Iniciando validación (SOLO LECTURA)...\n")
        validar_calculo_disponibilidad()
        validar_escenario_liberacion()
        print("\n✅ Validación completada sin modificar la base de datos\n")
    except Exception as e:
        print(f"\n❌ Error durante la validación: {str(e)}")
        import traceback
        traceback.print_exc()
