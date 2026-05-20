"""
Script para certificar masivamente todos los CDPs en estado ELABORADO
"""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.db import transaction
from apps.presupuestal.models import CertificadoDisponibilidadPresupuestal
from django.contrib.auth import get_user_model

User = get_user_model()

print("="*70)
print("SCRIPT DE CERTIFICACION MASIVA DE CDPs")
print("="*70)
print("Este script certificara TODOS los CDPs en estado ELABORADO")
print("="*70)

# Contar CDPs en estado ELABORADO - ORDENAR ASCENDENTEMENTE
cdps_elaborados = CertificadoDisponibilidadPresupuestal.objects.filter(
    estado='ELABORADO',
    activo=True
).order_by('numero_cdp')  # ✅ ORDEN ASCENDENTE: CDP-2025-0001, 0002, 0003...

total_elaborados = cdps_elaborados.count()

print(f'\nEstado actual:')
print(f'  - CDPs en estado ELABORADO: {total_elaborados}')

if total_elaborados == 0:
    print("\nNo hay CDPs en estado ELABORADO para certificar.")
    exit(0)

# Mostrar algunos ejemplos
print(f'\nPrimeros 5 CDPs a certificar:')
for cdp in cdps_elaborados[:5]:
    print(f'  - {cdp.numero_cdp}: ${cdp.valor_total:,.2f}')

print("\n" + "="*70)
confirmacion = input("CERTIFICAR TODOS LOS CDPs EN ELABORADO? (escriba SI para confirmar): ")

if confirmacion != 'SI':
    print("Operacion cancelada por el usuario.")
    exit(0)

print("\n" + "="*70)
print("INICIANDO CERTIFICACION...")
print("="*70)

# Obtener usuario admin
try:
    usuario = User.objects.filter(is_active=True, is_superuser=True).first()
    if not usuario:
        usuario = User.objects.filter(is_active=True).first()
    if not usuario:
        print("Error: No se encontro ningun usuario activo en el sistema")
        exit(1)
    print(f"Usuario para certificacion: {usuario.username}")
except Exception as e:
    print(f"Error al obtener usuario: {e}")
    exit(1)

certificados = 0
errores = []

with transaction.atomic():
    for cdp in cdps_elaborados:
        try:
            # Usar el metodo certificar del modelo
            cdp.certificar(usuario)
            certificados += 1
            
            if certificados <= 5 or certificados % 10 == 0:
                print(f"  OK {cdp.numero_cdp} certificado (${cdp.valor_total:,.2f})")
                
        except Exception as e:
            errores.append(f'{cdp.numero_cdp}: {str(e)}')
            print(f"  ERROR en {cdp.numero_cdp}: {str(e)}")

print("\n" + "="*70)
print("CERTIFICACION COMPLETADA")
print("="*70)
print(f'CDPs certificados: {certificados}')
print(f'Errores: {len(errores)}')

if errores:
    print(f'\nErrores encontrados:')
    for error in errores[:10]:
        print(f'  - {error}')

print("="*70)
