"""
Script para limpiar datos de CDPs (Certificados de Disponibilidad Presupuestal)
Con backup automático y confirmación de seguridad

USAR SOLO EN DESARROLLO/PRUEBAS
"""
import os
import sys
from datetime import datetime
from django.core.management import call_command

# Agregar el path del proyecto
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from apps.presupuestal.models import (
    CertificadoDisponibilidadPresupuestal,
    CDPDetalle,
)

def crear_backup():
    """Crear backup de los datos antes de eliminar"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = f"backup_cdps_{timestamp}.json"
    
    print("=" * 60)
    print("CREANDO BACKUP DE SEGURIDAD")
    print("=" * 60)
    
    try:
        call_command(
            "dumpdata",
            "presupuestal.CertificadoDisponibilidadPresupuestal",
            "presupuestal.CDPDetalle",
            output=backup_file,
            indent=2
        )
        print(f"✅ Backup creado: {backup_file}")
        return backup_file
    except Exception as e:
        print(f"❌ Error al crear backup: {e}")
        return None

def mostrar_estadisticas():
    """Mostrar estadísticas de los datos a eliminar"""
    total_cdps = CertificadoDisponibilidadPresupuestal.objects.count()
    total_detalles = CDPDetalle.objects.count()
    
    cdps_por_estado = {}
    for estado in ["ELABORADO", "CERTIFICADO", "ANULADO", "EXPIRADO"]:
        count = CertificadoDisponibilidadPresupuestal.objects.filter(estado=estado).count()
        if count > 0:
            cdps_por_estado[estado] = count
    
    print("\n" + "=" * 60)
    print("DATOS A ELIMINAR")
    print("=" * 60)
    print(f"Total CDPs: {total_cdps}")
    print(f"Total Detalles/Rubros: {total_detalles}")
    print("\nCDPs por Estado:")
    for estado, count in cdps_por_estado.items():
        print(f"  - {estado}: {count}")
    print("=" * 60)
    
    return total_cdps

def limpiar_cdps():
    """Eliminar todos los CDPs y sus detalles"""
    print("\n" + "=" * 60)
    print("ELIMINANDO DATOS")
    print("=" * 60)
    
    try:
        # Eliminar detalles primero
        detalles_eliminados = CDPDetalle.objects.all().delete()
        print(f"✅ Detalles eliminados: {detalles_eliminados[0]}")
        
        # Eliminar CDPs
        cdps_eliminados = CertificadoDisponibilidadPresupuestal.objects.all().delete()
        print(f"✅ CDPs eliminados: {cdps_eliminados[0]}")
        
        print("\n✅ LIMPIEZA COMPLETADA EXITOSAMENTE")
        return True
    except Exception as e:
        print(f"\n❌ ERROR durante la eliminación: {e}")
        return False

def main():
    print("\n" + "╔" + "═" * 58 + "╗")
    print("║" + " " * 10 + "LIMPIEZA DE DATOS CDP - MODO PRUEBAS" + " " * 11 + "║")
    print("╚" + "═" * 58 + "╝")
    
    # Mostrar estadísticas
    total_cdps = mostrar_estadisticas()
    
    if total_cdps == 0:
        print("\n✅ No hay CDPs para eliminar. Base de datos ya está limpia.")
        return
    
    # Confirmación
    print("\n⚠️  ADVERTENCIA: Esta acción eliminará TODOS los datos de CDPs")
    print("⚠️  Se creará un backup automáticamente antes de eliminar")
    print("\n¿Deseas continuar? (escribe 'SI ELIMINAR' para confirmar): ", end="")
    
    confirmacion = input().strip()
    
    if confirmacion != "SI ELIMINAR":
        print("\n❌ Operación cancelada por el usuario")
        return
    
    # Crear backup
    backup_file = crear_backup()
    if not backup_file:
        print("\n❌ No se pudo crear el backup. Operación cancelada por seguridad.")
        return
    
    # Limpiar datos
    if limpiar_cdps():
        print("\n" + "=" * 60)
        print("VERIFICACIÓN FINAL")
        print("=" * 60)
        print(f"CDPs restantes: {CertificadoDisponibilidadPresupuestal.objects.count()}")
        print(f"Detalles restantes: {CDPDetalle.objects.count()}")
        print(f"Backup guardado en: {backup_file}")
        print("\n✅ Ahora puedes importar los nuevos datos y probar los cambios")

if __name__ == "__main__":
    main()
