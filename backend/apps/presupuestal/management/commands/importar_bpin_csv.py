"""
Importa códigos BPIN en rubros de inversión desde un CSV.

Uso:
    python manage.py importar_bpin_csv --file bpin_2025.csv --empresa 1

Formato CSV (con encabezados):
    codigo_rubro,codigo_bpin,producto_meta,unidad_medida,meta_fisica

Ejemplo:
    2.2.01.01.001.01,2025-0234-000001,12 km de vías construidas,km,12
"""
import csv
import io
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.comun.models import Empresa
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal

COLUMNAS_REQUERIDAS = {'codigo_rubro', 'codigo_bpin', 'producto_meta', 'unidad_medida', 'meta_fisica'}
ENCODINGS = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']


class Command(BaseCommand):
    help = 'Importa códigos BPIN en rubros de inversión desde un CSV.'

    def add_arguments(self, parser):
        parser.add_argument('--file', required=True, help='Ruta al archivo CSV')
        parser.add_argument('--empresa', required=True, type=int, help='ID de la empresa')
        parser.add_argument('--dry-run', action='store_true', help='Simular sin guardar')

    def handle(self, *args, **options):
        archivo = Path(options['file'])
        if not archivo.exists():
            raise CommandError(f'Archivo no encontrado: {archivo}')

        try:
            empresa = Empresa.objects.get(pk=options['empresa'])
        except Empresa.DoesNotExist:
            raise CommandError(f'Empresa {options["empresa"]} no encontrada.')

        if not empresa.usa_bpin:
            raise CommandError(
                f'La empresa "{empresa.nombre}" no usa BPIN '
                f'(subtipo_entidad={empresa.subtipo_entidad}). '
                f'Solo Alcaldías y Gobernaciones pueden usar BPIN.'
            )

        rows = None
        for enc in ENCODINGS:
            try:
                texto = archivo.read_text(encoding=enc)
                reader = csv.DictReader(io.StringIO(texto))
                rows = list(reader)
                break
            except (UnicodeDecodeError, UnicodeError):
                continue
        if rows is None:
            raise CommandError('No se pudo leer el archivo CSV con ningún encoding conocido.')

        if rows:
            faltantes = COLUMNAS_REQUERIDAS - set(rows[0].keys())
            if faltantes:
                raise CommandError(f'Columnas faltantes en CSV: {faltantes}')

        actualizados = omitidos = 0

        with transaction.atomic():
            for i, row in enumerate(rows, start=2):
                codigo = row.get('codigo_rubro', '').strip()
                codigo_bpin = row.get('codigo_bpin', '').strip()
                producto_meta = row.get('producto_meta', '').strip()
                unidad_medida = row.get('unidad_medida', '').strip()
                meta_fisica_str = row.get('meta_fisica', '').strip()

                if not codigo or not codigo_bpin:
                    self.stderr.write(f'Fila {i}: codigo_rubro o codigo_bpin vacío — omitida')
                    omitidos += 1
                    continue

                try:
                    rubro = RubroPresupuestal.objects.get(
                        empresa=empresa, codigo_completo=codigo
                    )
                except RubroPresupuestal.DoesNotExist:
                    self.stderr.write(f'Fila {i}: Rubro {codigo} no encontrado — omitido')
                    omitidos += 1
                    continue

                if not rubro.es_inversion:
                    self.stderr.write(
                        f'Fila {i}: Rubro {codigo} no es de inversión (código no empieza con 2.2 ni 23) — omitido'
                    )
                    omitidos += 1
                    continue

                if not options['dry_run']:
                    rubro.codigo_bpin = codigo_bpin
                    rubro.producto_meta = producto_meta or None
                    rubro.unidad_medida = unidad_medida or None
                    try:
                        rubro.meta_fisica = Decimal(meta_fisica_str) if meta_fisica_str else None
                    except InvalidOperation:
                        rubro.meta_fisica = None
                    rubro.save(update_fields=['codigo_bpin', 'producto_meta', 'unidad_medida', 'meta_fisica'])

                actualizados += 1
                self.stdout.write(f'  ✓ {codigo} → BPIN {codigo_bpin}')

            if options['dry_run']:
                self.stdout.write(self.style.WARNING('[DRY RUN] No se guardaron cambios.'))
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS(
            f'\nResultado: {actualizados} actualizados, {omitidos} omitidos'
        ))
