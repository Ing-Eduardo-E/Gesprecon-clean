"""
Management command para importar todos los catálogos presupuestales:
- CatalogoContable CGN (Entidades Públicas + EICE)
- CatalogoCCPET (Ingresos + Gastos territoriales)
- CatalogoEICE (Ingresos + Gastos EICE)
- CatalogoContraloria (Ingresos + Gastos)

Operación idempotente: usa get_or_create / bulk_create con ignore_conflicts.
Uso:
    python manage.py importar_catalogos_presupuestales
    python manage.py importar_catalogos_presupuestales --solo cgn
    python manage.py importar_catalogos_presupuestales --solo ccpet
    python manage.py importar_catalogos_presupuestales --solo contraloria
    python manage.py importar_catalogos_presupuestales --limpiar
"""
import csv
import io
from pathlib import Path
from django.core.management.base import BaseCommand
from django.db import transaction


DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "data" / "catalogos"
ENCODINGS = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "iso-8859-1"]


def _open_csv(filepath):
    for enc in ENCODINGS:
        try:
            text = filepath.read_text(encoding=enc)
            reader = csv.DictReader(io.StringIO(text))
            return list(reader)
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise RuntimeError(f"No se pudo leer {filepath}")


def _calcular_clase_nivel(codigo):
    codigo_limpio = str(codigo).replace(".", "").strip()
    clase = int(codigo_limpio[0]) if codigo_limpio else 1
    nivel = len(codigo_limpio)
    return clase, nivel


class Command(BaseCommand):
    help = "Importa todos los catálogos presupuestales (CGN, CCPET, EICE, Contraloría). Operación idempotente."

    def add_arguments(self, parser):
        parser.add_argument(
            "--solo",
            choices=["cgn", "ccpet", "contraloria"],
            help="Importar únicamente el catálogo indicado.",
        )
        parser.add_argument(
            "--limpiar",
            action="store_true",
            help="Limpiar las tablas antes de importar (NO idempotente, usar con cuidado).",
        )

    def handle(self, *args, **options):
        solo = options.get("solo")
        limpiar = options.get("limpiar", False)

        self.stdout.write(self.style.SUCCESS("=" * 65))
        self.stdout.write(self.style.SUCCESS("   GESPRECON – Importación de Catálogos Presupuestales"))
        self.stdout.write(self.style.SUCCESS("=" * 65))

        with transaction.atomic():
            if not solo or solo == "cgn":
                self._cargar_cgn(limpiar)
            if not solo or solo == "ccpet":
                self._cargar_ccpet(limpiar)
            if not solo or solo == "contraloria":
                self._cargar_contraloria(limpiar)

        self.stdout.write(self.style.SUCCESS("\n✓  Importación completada.\n"))

    # ─────────────────────────────────────────────────────────────────────────
    def _cargar_cgn(self, limpiar=False):
        from apps.presupuestal.infrastructure.models import CatalogoContable

        self.stdout.write(self.style.NOTICE("\n>> Catálogo Contable CGN"))
        archivos = [
            (DATA_DIR / "cgn" / "CatalogoContable_EntidadesPublicas.csv", "PUBLICA"),
            (DATA_DIR / "cgn" / "CatalogoContable_EICE.csv",              "EICE"),
        ]
        for filepath, tipo_entidad in archivos:
            if not filepath.exists():
                self.stdout.write(self.style.WARNING(f"  [SKIP] {filepath.name} no encontrado"))
                continue
            if limpiar:
                CatalogoContable.objects.filter(tipo_entidad=tipo_entidad).delete()
                self.stdout.write(f"  [LIMPIAR] {tipo_entidad} borrado")

            rows = _open_csv(filepath)
            existing = set(
                CatalogoContable.objects.filter(tipo_entidad=tipo_entidad)
                .values_list("codigo", flat=True)
            )
            batch = []
            for row in rows:
                codigo = row.get("CÓDIGO", row.get("CODIGO", "")).strip()
                denominacion = row.get("DENOMINACIÓN", row.get("DENOMINACION", "")).strip()
                if not codigo or codigo in existing:
                    continue
                clase, nivel = _calcular_clase_nivel(codigo)
                batch.append(CatalogoContable(
                    codigo=codigo,
                    denominacion=denominacion,
                    tipo_entidad=tipo_entidad,
                    clase_contable=clase,
                    nivel=nivel,
                    naturaleza="DEBITO",
                ))
                existing.add(codigo)
            if batch:
                CatalogoContable.objects.bulk_create(batch, batch_size=500, ignore_conflicts=True)
            total = CatalogoContable.objects.filter(tipo_entidad=tipo_entidad).count()
            self.stdout.write(f"  {tipo_entidad}: {len(batch)} nuevos  ({total} total)")

    # ─────────────────────────────────────────────────────────────────────────
    def _cargar_ccpet(self, limpiar=False):
        from apps.presupuestal.infrastructure.models import (
            CatalogoCCPETIngresos, CatalogoCCPETGastos,
            CatalogoEICEIngresos, CatalogoEICEGastos,
        )

        self.stdout.write(self.style.NOTICE("\n>> Catálogos CCPET / EICE"))
        ccpet_dir = DATA_DIR / "ccpet"
        mapa = [
            (CatalogoCCPETIngresos, ccpet_dir / "CCPET_Anexo_1A_Ingresos_Territoriales.csv", "CCPET Ingresos T."),
            (CatalogoEICEIngresos,  ccpet_dir / "CCPET_Anexo_1B_Ingresos_EICE.csv",           "EICE Ingresos"),
            (CatalogoCCPETGastos,   ccpet_dir / "CCPET_Anexo_2A_Gastos_Territoriales.csv",    "CCPET Gastos T."),
            (CatalogoEICEGastos,    ccpet_dir / "CCPET_Anexo_2B_Gastos_EICE.csv",             "EICE Gastos"),
        ]
        for Model, filepath, label in mapa:
            if not filepath.exists():
                self.stdout.write(self.style.WARNING(f"  [SKIP] {filepath.name} no encontrado"))
                continue
            if limpiar:
                Model.objects.all().delete()

            rows = _open_csv(filepath)
            existing = set(Model.objects.values_list("codigo_completo", flat=True))
            batch = []
            for row in rows:
                codigo = row.get("Código Completo", "").strip()
                if not codigo or codigo in existing:
                    continue
                try:
                    nivel = int(row.get("Nivel", "1").strip())
                except ValueError:
                    nivel = 1
                tipo  = row.get("Tipo", "A").strip()
                nombre = row.get("Nombre de la Cuenta", "").strip()
                if not nombre:
                    continue
                batch.append(Model(
                    codigo_completo=codigo,
                    nivel=nivel,
                    tipo=tipo,
                    nombre_cuenta=nombre,
                ))
                existing.add(codigo)
            if batch:
                Model.objects.bulk_create(batch, batch_size=500, ignore_conflicts=True)
            total = Model.objects.count()
            self.stdout.write(f"  {label}: {len(batch)} nuevos  ({total} total)")

    # ─────────────────────────────────────────────────────────────────────────
    def _cargar_contraloria(self, limpiar=False):
        from apps.presupuestal.infrastructure.models import CatalogoContraloria

        self.stdout.write(self.style.NOTICE("\n>> Catálogo Contraloría"))
        archivos = [
            (DATA_DIR / "ContraloriaIngresos.csv", "INGRESO", "NOMBRE DE LA CUENTA DE INGRESOS"),
            (DATA_DIR / "ContraloriaGastos.csv",   "GASTO",   "NOMBRE DE LA CUENTA DE GASTOS"),
        ]
        for filepath, tipo, nombre_col in archivos:
            if not filepath.exists():
                self.stdout.write(self.style.WARNING(f"  [SKIP] {filepath.name} no encontrado"))
                continue
            if limpiar:
                CatalogoContraloria.objects.filter(tipo_presupuesto=tipo).delete()

            rows = _open_csv(filepath)
            existing = set(
                CatalogoContraloria.objects.filter(tipo_presupuesto=tipo)
                .values_list("codigo", flat=True)
            )
            batch = []
            for row in rows:
                codigo = row.get("CODIGO CUENTA", "").strip()
                nombre = row.get(nombre_col, "").strip()
                if not codigo or codigo in existing:
                    continue
                batch.append(CatalogoContraloria(
                    codigo=codigo,
                    nombre=nombre,
                    tipo_presupuesto=tipo,
                ))
                existing.add(codigo)
            if batch:
                CatalogoContraloria.objects.bulk_create(batch, batch_size=200, ignore_conflicts=True)
            total = CatalogoContraloria.objects.filter(tipo_presupuesto=tipo).count()
            self.stdout.write(f"  {tipo}: {len(batch)} nuevos  ({total} total)")