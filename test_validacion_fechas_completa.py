import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from datetime import date, datetime
from django.utils import timezone
from apps.comun.serializers.fields import NaiveDateField
from rest_framework import serializers
from decimal import Decimal

print(\"=\"*80)
print(\"VALIDACION COMPLETA DE MANEJO DE FECHAS EN GESPRECON\")
print(\"=\"*80)
print()

# ============================================================================
# TEST 1: NaiveDateField - Parseo de fechas
# ============================================================================
print(\"📅 TEST 1: NaiveDateField - Parseo de Fechas\")
print(\"-\" * 80)

class TestDateSerializer(serializers.Serializer):
    fecha = NaiveDateField()

test_cases = [
    (\"2025-01-03\", \"ISO Standard\"),
    (\"03-01-2025\", \"DD-MM-YYYY\"),
    (\"03/01/2025\", \"DD/MM/YYYY\"),
    (datetime(2025, 1, 3, 14, 30, 0), \"Datetime Excel\"),
    (date(2025, 1, 3), \"Date Object\"),
]

resultados = []
for valor, descripcion in test_cases:
    serializer = TestDateSerializer(data={'fecha': valor})
    if serializer.is_valid():
        fecha_parseada = serializer.validated_data['fecha']
        es_correcto = fecha_parseada == date(2025, 1, 3)
        status = \"✅\" if es_correcto else \"❌\"
        print(f\"{status} {descripcion:20} → {fecha_parseada} | Esperado: 2025-01-03\")
        resultados.append(es_correcto)
    else:
        print(f\"❌ {descripcion:20} → Error: {serializer.errors}\")
        resultados.append(False)

print()

# ============================================================================
# TEST 2: Serializers de Ingresos
# ============================================================================
print(\"💰 TEST 2: Serializers de Ingresos\")
print(\"-\" * 80)

try:
    from apps.presupuestal.presentation.serializers.ingresos.ingreso_reconocido_serializers import (
        CrearReconocimientoSerializer,
        AnularReconocimientoSerializer,
        ModificarReconocimientoSerializer
    )
    from apps.presupuestal.presentation.serializers.ingresos.ingreso_recaudado_serializers import (
        CrearRecaudoSerializer,
        AnularRecaudoSerializer,
        ConciliarRecaudoSerializer
    )
    
    # Verificar que usan NaiveDateField
    serializers_ingresos = [
        (CrearReconocimientoSerializer, ['fecha_reconocimiento', 'fecha_vencimiento']),
        (AnularReconocimientoSerializer, ['fecha_anulacion']),
        (ModificarReconocimientoSerializer, ['fecha_modificacion']),
        (CrearRecaudoSerializer, ['fecha_recaudo']),
        (AnularRecaudoSerializer, ['fecha_anulacion']),
        (ConciliarRecaudoSerializer, ['fecha_conciliacion']),
    ]
    
    for SerializerClass, campos_fecha in serializers_ingresos:
        print(f\"\\n  {SerializerClass.__name__}:\")
        for campo in campos_fecha:
            field = SerializerClass().fields.get(campo)
            if isinstance(field, NaiveDateField):
                print(f\"    ✅ {campo}: NaiveDateField\")
                resultados.append(True)
            else:
                print(f\"    ❌ {campo}: {type(field).__name__} (deberia ser NaiveDateField)\")
                resultados.append(False)
    
except Exception as e:
    print(f\"❌ Error al verificar serializers: {str(e)}\")
    resultados.append(False)

print()

# ============================================================================
# TEST 3: Serializadores CDP y RP
# ============================================================================
print(\"📋 TEST 3: Serializers CDP y RP\")
print(\"-\" * 80)

try:
    from apps.presupuestal.presentation.serializers.cdp.cdp_serializers import CrearCDPSerializer
    from apps.presupuestal.presentation.serializers.rp.rp_serializers import CrearRPSerializer
    
    # CDP
    print(\"\\n  CrearCDPSerializer:\")
    for campo in ['fecha_expedicion', 'fecha_vencimiento']:
        field = CrearCDPSerializer().fields.get(campo)
        if isinstance(field, NaiveDateField):
            print(f\"    ✅ {campo}: NaiveDateField\")
            resultados.append(True)
        else:
            print(f\"    ❌ {campo}: {type(field).__name__}\")
            resultados.append(False)
    
    # RP
    print(\"\\n  CrearRPSerializer:\")
    for campo in ['fecha_inicio_contrato', 'fecha_fin_contrato']:
        field = CrearRPSerializer().fields.get(campo)
        if isinstance(field, NaiveDateField):
            print(f\"    ✅ {campo}: NaiveDateField\")
            resultados.append(True)
        else:
            print(f\"    ❌ {campo}: {type(field).__name__}\")
            resultados.append(False)
    
except Exception as e:
    print(f\"❌ Error al verificar serializers: {str(e)}\")
    resultados.append(False)

print()

# ============================================================================
# TEST 4: Configuracion del Sistema
# ============================================================================
print(\"⚙️  TEST 4: Configuracion del Sistema\")
print(\"-\" * 80)

from django.conf import settings

config_checks = [
    (\"TIME_ZONE\", settings.TIME_ZONE, \"America/Bogota\"),
    (\"USE_TZ\", settings.USE_TZ, True),
]

for nombre, valor, esperado in config_checks:
    es_correcto = valor == esperado
    status = \"✅\" if es_correcto else \"❌\"
    print(f\"{status} {nombre}: {valor} | Esperado: {esperado}\")
    resultados.append(es_correcto)

print(f\"\\nZona horaria activa: {timezone.get_current_timezone()}\")
print()

# ============================================================================
# TEST 5: Preservacion de Fechas sin Timezone
# ============================================================================
print(\"🔒 TEST 5: Preservacion de Fechas sin Timezone\")
print(\"-\" * 80)

# Simular flujo completo: Input → Parseo → Serializacion → Output
input_date = \"2025-01-03\"
print(f\"Input: {input_date}\")

serializer = TestDateSerializer(data={'fecha': input_date})
if serializer.is_valid():
    fecha_parseada = serializer.validated_data['fecha']
    print(f\"Parseado: {fecha_parseada}\")
    
    # Serializar de vuelta
    output_serializer = TestDateSerializer(instance={'fecha': fecha_parseada})
    fecha_output = output_serializer.data['fecha']
    print(f\"Output: {fecha_output}\")
    
    es_correcto = fecha_output == input_date
    status = \"✅\" if es_correcto else \"❌\"
    print(f\"\\n{status} Preservacion completa: {input_date} → {fecha_output}\")
    resultados.append(es_correcto)
else:
    print(f\"❌ Error en parseo: {serializer.errors}\")
    resultados.append(False)

print()

# ============================================================================
# RESUMEN FINAL
# ============================================================================
print(\"=\"*80)
print(\"RESUMEN FINAL\")
print(\"=\"*80)

total_tests = len(resultados)
tests_exitosos = sum(resultados)
tests_fallidos = total_tests - tests_exitosos
porcentaje = (tests_exitosos / total_tests * 100) if total_tests > 0 else 0

print(f\"\\nTotal de pruebas: {total_tests}\")
print(f\"✅ Exitosas: {tests_exitosos} ({porcentaje:.1f}%)\")
print(f\"❌ Fallidas: {tests_fallidos}\")

if tests_fallidos == 0:
    print(\"\\n🎉 TODAS LAS PRUEBAS PASARON EXITOSAMENTE!\")
    print(\"El sistema esta correctamente configurado para manejo de fechas.\")
else:
    print(\"\\n⚠️  ATENCION: Algunas pruebas fallaron.\")
    print(\"Revisa los errores arriba y corrige antes de desplegar.\")

print(\"\\n\" + \"=\"*80)
print(\"FIN DE VALIDACION\")
print(\"=\"*80)
