"""
Script de migración para corregir fechas con offset de timezone.

Este script identifica y corrige fechas que fueron guardadas con un offset
de 1 día debido a conversiones incorrectas de timezone entre frontend y backend.

Problema que resuelve:
---------------------
Fechas ingresadas como 30-01-2025 (Colombia, UTC-5) se guardaron como 29-01-2025
debido a la conversión automática a UTC sin usar las herramientas correctas.

Solución:
---------
1. Analiza las fechas existentes en la base de datos
2. Detecta posibles fechas con offset (comparando con created_at)
3. Genera reporte de fechas a corregir
4. Opcionalmente corrige las fechas sumando 1 día

USO:
----
    # Solo analizar (modo dry-run)
    python manage.py runscript fix_timezone_dates --script-args=--dry-run

    # Analizar y mostrar estadísticas
    python manage.py runscript fix_timezone_dates --script-args=--dry-run --verbose

    # Corregir fechas (ADVERTENCIA: Modifica la base de datos)
    python manage.py runscript fix_timezone_dates --script-args=--fix

    # Corregir solo un módulo específico
    python manage.py runscript fix_timezone_dates --script-args=--fix --module=cdp

IMPORTANTE:
----------
- SIEMPRE hacer backup de la base de datos antes de ejecutar con --fix
- Ejecutar primero con --dry-run para ver qué se va a modificar
- El script NO modifica fechas que parezcan correctas
"""

import sys
from datetime import datetime, timedelta, date
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from django.apps import apps


class DateMigrationReport:
    """Clase para generar reportes de la migración"""

    def __init__(self):
        self.total_records = 0
        self.dates_analyzed = 0
        self.dates_with_offset = 0
        self.dates_corrected = 0
        self.errors = []
        self.warnings = []
        self.corrections = []

    def add_correction(self, model_name, record_id, field_name, old_date, new_date):
        """Registra una corrección de fecha"""
        self.corrections.append({
            'model': model_name,
            'id': record_id,
            'field': field_name,
            'old_date': old_date,
            'new_date': new_date,
        })
        self.dates_corrected += 1

    def add_error(self, message):
        """Registra un error"""
        self.errors.append(message)

    def add_warning(self, message):
        """Registra una advertencia"""
        self.warnings.append(message)

    def print_summary(self):
        """Imprime el resumen del reporte"""
        print("\n" + "="*80)
        print("REPORTE DE MIGRACIÓN DE FECHAS")
        print("="*80)
        print(f"\nRegistros analizados: {self.total_records}")
        print(f"Fechas analizadas: {self.dates_analyzed}")
        print(f"Fechas con posible offset detectadas: {self.dates_with_offset}")
        print(f"Fechas corregidas: {self.dates_corrected}")

        if self.warnings:
            print(f"\n⚠️  ADVERTENCIAS ({len(self.warnings)}):")
            for warning in self.warnings[:10]:  # Mostrar solo las primeras 10
                print(f"  - {warning}")
            if len(self.warnings) > 10:
                print(f"  ... y {len(self.warnings) - 10} advertencias más")

        if self.errors:
            print(f"\n❌ ERRORES ({len(self.errors)}):")
            for error in self.errors[:10]:
                print(f"  - {error}")
            if len(self.errors) > 10:
                print(f"  ... y {len(self.errors) - 10} errores más")

        if self.corrections:
            print(f"\n✅ CORRECCIONES REALIZADAS ({len(self.corrections)}):")
            for correction in self.corrections[:20]:  # Mostrar solo las primeras 20
                print(f"  - {correction['model']} #{correction['id']}.{correction['field']}: "
                      f"{correction['old_date']} → {correction['new_date']}")
            if len(self.corrections) > 20:
                print(f"  ... y {len(self.corrections) - 20} correcciones más")

        print("\n" + "="*80)


def has_timezone_offset(record_date, created_at, tolerance_hours=48):
    """
    Detecta si una fecha tiene offset de timezone.

    Heurística:
    - Si la fecha del registro es 1 día anterior a la fecha de creación
    - Y la diferencia es aproximadamente 1 día (considerando la hora)
    - Es muy probable que sea un offset de timezone

    Args:
        record_date: Fecha del registro (date)
        created_at: Fecha de creación del registro (datetime)
        tolerance_hours: Horas de tolerancia para considerar offset

    Returns:
        bool: True si parece tener offset, False en caso contrario
    """
    if not record_date or not created_at:
        return False

    # Convertir created_at a date para comparar
    created_date = created_at.date()

    # Calcular diferencia en días
    diff_days = (created_date - record_date).days

    # Si la fecha del registro es exactamente 1 día anterior
    # a la fecha de creación, probablemente hay offset
    if diff_days == 1:
        # Verificar que la hora de creación no sea muy temprano
        # (si fue creado a las 2am, es menos probable que sea offset)
        created_hour = created_at.hour
        if created_hour >= 5:  # Creado después de las 5am UTC (12am Colombia)
            return True

    return False


def analyze_and_fix_dates(model, field_mapping, dry_run=True, report=None):
    """
    Analiza y opcionalmente corrige fechas en un modelo.

    Args:
        model: Modelo de Django a analizar
        field_mapping: Dict con {field_name: 'descripción'}
        dry_run: Si es True, solo analiza sin modificar
        report: Objeto DateMigrationReport para registrar resultados

    Returns:
        int: Número de registros procesados
    """
    if report is None:
        report = DateMigrationReport()

    model_name = model.__name__
    print(f"\n🔍 Analizando {model_name}...")

    try:
        records = model.objects.all()
        total = records.count()
        report.total_records += total

        if total == 0:
            print(f"  ℹ️  No hay registros en {model_name}")
            return 0

        corrected = 0

        for record in records:
            for field_name, description in field_mapping.items():
                if not hasattr(record, field_name):
                    continue

                field_value = getattr(record, field_name)
                report.dates_analyzed += 1

                if field_value and hasattr(record, 'created_at'):
                    # Detectar offset
                    if has_timezone_offset(field_value, record.created_at):
                        report.dates_with_offset += 1
                        old_date = field_value
                        new_date = field_value + timedelta(days=1)

                        if dry_run:
                            print(f"  📅 {model_name} #{record.id}.{field_name}: "
                                  f"{old_date} → {new_date} (DRY RUN)")
                            report.add_correction(model_name, record.id, field_name, old_date, new_date)
                        else:
                            try:
                                setattr(record, field_name, new_date)
                                record.save(update_fields=[field_name])
                                print(f"  ✅ {model_name} #{record.id}.{field_name}: "
                                      f"{old_date} → {new_date}")
                                report.add_correction(model_name, record.id, field_name, old_date, new_date)
                                corrected += 1
                            except Exception as e:
                                error_msg = f"Error corrigiendo {model_name} #{record.id}.{field_name}: {str(e)}"
                                report.add_error(error_msg)
                                print(f"  ❌ {error_msg}")

        if corrected > 0:
            print(f"  ✅ {corrected} fechas corregidas en {model_name}")
        else:
            print(f"  ℹ️  No se encontraron fechas con offset en {model_name}")

        return total

    except Exception as e:
        error_msg = f"Error procesando {model_name}: {str(e)}"
        report.add_error(error_msg)
        print(f"  ❌ {error_msg}")
        return 0


def run(*args):
    """
    Función principal del script.

    Argumentos soportados:
        --dry-run: Solo analiza, no modifica
        --fix: Corrige las fechas
        --module=xxx: Solo procesa el módulo especificado (cdp, rp, op, pp)
        --verbose: Muestra más información
    """
    dry_run = '--fix' not in args
    verbose = '--verbose' in args
    target_module = None

    # Detectar módulo específico
    for arg in args:
        if arg.startswith('--module='):
            target_module = arg.split('=')[1].lower()

    print("\n" + "="*80)
    print("SCRIPT DE CORRECCIÓN DE FECHAS CON OFFSET DE TIMEZONE")
    print("="*80)

    if dry_run:
        print("\n⚠️  MODO DRY-RUN: No se modificará la base de datos")
        print("💡 Para corregir fechas, ejecute con --fix")
    else:
        print("\n🔧 MODO FIX: Se corregirán las fechas detectadas")
        print("⚠️  ASEGÚRESE DE TENER UN BACKUP DE LA BASE DE DATOS")
        response = input("\n¿Desea continuar? (escriba 'si' para confirmar): ")
        if response.lower() != 'si':
            print("\n❌ Operación cancelada por el usuario")
            return

    report = DateMigrationReport()

    # Mapeo de modelos y campos a analizar
    modules_to_process = {
        'cdp': {
            'model': 'presupuestal.CertificadoDisponibilidadPresupuestal',
            'fields': {
                'fecha_elaboracion': 'Fecha de elaboración',
                'fecha_expedicion': 'Fecha de expedición',
                'fecha_vencimiento': 'Fecha de vencimiento',
                'fecha_anulacion': 'Fecha de anulación',
            }
        },
        'rp': {
            'model': 'presupuestal.RegistroPresupuestal',
            'fields': {
                'fecha_elaboracion': 'Fecha de elaboración',
                'fecha_expedicion': 'Fecha de expedición',
                'fecha_inicio_contrato': 'Fecha de inicio de contrato',
                'fecha_fin_contrato': 'Fecha de fin de contrato',
                'fecha_anulacion': 'Fecha de anulación',
            }
        },
        'op': {
            'model': 'presupuestal.ObligacionPresupuestal',
            'fields': {
                'fecha_elaboracion': 'Fecha de elaboración',
                'fecha_causacion': 'Fecha de causación',
                'fecha_anulacion': 'Fecha de anulación',
                'documento_fecha': 'Fecha del documento',
            }
        },
        'pp': {
            'model': 'presupuestal.PagoPresupuestal',
            'fields': {
                'fecha_elaboracion': 'Fecha de elaboración',
                'fecha_pago_programada': 'Fecha de pago programada',
                'fecha_pago_real': 'Fecha de pago real',
            }
        },
        'cronograma': {
            'model': 'presupuestal.CronogramaPago',
            'fields': {
                'fecha_pago_programada': 'Fecha de pago programada',
                'fecha_pago_real': 'Fecha de pago real',
            }
        },
    }

    # Filtrar por módulo si se especificó
    if target_module:
        if target_module in modules_to_process:
            modules_to_process = {target_module: modules_to_process[target_module]}
        else:
            print(f"\n❌ Módulo '{target_module}' no reconocido")
            print(f"Módulos disponibles: {', '.join(modules_to_process.keys())}")
            return

    # Procesar cada módulo
    for module_name, config in modules_to_process.items():
        try:
            model = apps.get_model(config['model'])
            analyze_and_fix_dates(model, config['fields'], dry_run, report)
        except LookupError:
            warning_msg = f"Modelo {config['model']} no encontrado (puede no estar instalado)"
            report.add_warning(warning_msg)
            print(f"\n⚠️  {warning_msg}")

    # Imprimir resumen
    report.print_summary()

    if dry_run and report.dates_with_offset > 0:
        print(f"\n💡 Para corregir las {report.dates_with_offset} fechas detectadas, ejecute:")
        print("   python manage.py runscript fix_timezone_dates --script-args=--fix")

    print("\n✅ Script finalizado\n")


if __name__ == "__main__":
    # Permitir ejecutar directamente (no a través de manage.py runscript)
    run(*sys.argv[1:])
