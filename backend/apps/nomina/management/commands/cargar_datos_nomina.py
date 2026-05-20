"""
Comando para cargar datos de catálogo de nómina:
- Bancos de Colombia
- Tipos de Novedad
- Días Festivos (2025 y 2026)

Es idempotente: usa get_or_create para no duplicar registros.
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent / "data" / "nomina"


class Command(BaseCommand):
    help = (
        "Carga datos de catálogo de nómina (bancos, tipos de novedad, festivos). "
        "Operación idempotente: puede ejecutarse varias veces sin duplicar registros."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--solo",
            choices=["bancos", "novedades", "festivos"],
            help="Cargar únicamente el catálogo indicado.",
        )
        parser.add_argument(
            "--anio",
            type=int,
            help="Año de festivos a cargar (por defecto: todos los disponibles).",
        )

    def handle(self, *args, **options):
        solo = options.get("solo")
        anio = options.get("anio")

        self._header()

        with transaction.atomic():
            if not solo or solo == "bancos":
                self._cargar_bancos()
            if not solo or solo == "novedades":
                self._cargar_tipos_novedad()
            if not solo or solo == "festivos":
                self._cargar_festivos(anio_filtro=anio)

        self.stdout.write(self.style.SUCCESS("\n✓  Carga completada exitosamente.\n"))

    # ─────────────────────────────────────────────────────────────────────────
    def _header(self):
        self.stdout.write(self.style.SUCCESS("=" * 60))
        self.stdout.write(self.style.SUCCESS("   GESPRECON – Carga de Catálogos de Nómina"))
        self.stdout.write(self.style.SUCCESS("=" * 60))

    # ─────────────────────────────────────────────────────────────────────────
    def _cargar_bancos(self):
        from apps.nomina.infrastructure.models.catalogos import Banco

        path = DATA_DIR / "bancos_colombia.json"
        if not path.exists():
            self.stdout.write(self.style.WARNING(f"  [SKIP] Archivo no encontrado: {path}"))
            return

        data = json.loads(path.read_text(encoding="utf-8"))
        creados = actualizados = 0

        for item in data:
            obj, created = Banco.objects.get_or_create(
                codigo=item["codigo"],
                defaults={
                    "nombre": item["nombre"],
                    "is_active": item.get("is_active", True),
                },
            )
            if created:
                creados += 1
            else:
                # Actualizar nombre si cambió (sin alterar personalización del usuario)
                changed = False
                if obj.nombre != item["nombre"]:
                    obj.nombre = item["nombre"]
                    changed = True
                if obj.is_active != item.get("is_active", True):
                    obj.is_active = item.get("is_active", True)
                    changed = True
                if changed:
                    obj.save()
                    actualizados += 1

        self.stdout.write(
            f"  Bancos: {creados} creados, {actualizados} actualizados "
            f"({Banco.objects.count()} total)"
        )

    # ─────────────────────────────────────────────────────────────────────────
    def _cargar_tipos_novedad(self):
        from apps.nomina.infrastructure.models.catalogos import TipoNovedad

        path = DATA_DIR / "tipos_novedad.json"
        if not path.exists():
            self.stdout.write(self.style.WARNING(f"  [SKIP] Archivo no encontrado: {path}"))
            return

        data = json.loads(path.read_text(encoding="utf-8"))
        creados = actualizados = 0
        campos_actualizables = [
            "nombre", "descripcion", "categoria",
            "afecta_devengado", "afecta_deduccion",
            "requiere_fechas", "requiere_horas", "requiere_valor",
            "activo",
        ]

        for item in data:
            defaults = {k: item[k] for k in campos_actualizables if k in item}
            obj, created = TipoNovedad.objects.get_or_create(
                codigo=item["codigo"],
                defaults=defaults,
            )
            if created:
                creados += 1
            else:
                changed = False
                for campo in campos_actualizables:
                    if campo in item and getattr(obj, campo) != item[campo]:
                        setattr(obj, campo, item[campo])
                        changed = True
                if changed:
                    obj.save()
                    actualizados += 1

        self.stdout.write(
            f"  Tipos de Novedad: {creados} creados, {actualizados} actualizados "
            f"({TipoNovedad.objects.count()} total)"
        )

    # ─────────────────────────────────────────────────────────────────────────
    def _cargar_festivos(self, anio_filtro=None):

        from apps.nomina.infrastructure.models.catalogos import Festivo

        archivos = sorted(DATA_DIR.glob("festivos_colombia_*.json"))
        if not archivos:
            self.stdout.write(self.style.WARNING("  [SKIP] No se encontraron archivos de festivos."))
            return

        creados_total = 0
        for archivo in archivos:
            data = json.loads(archivo.read_text(encoding="utf-8"))
            creados = 0
            for item in data:
                if anio_filtro and item["anio"] != anio_filtro:
                    continue
                obj, created = Festivo.objects.get_or_create(
                    fecha=item["fecha"],
                    defaults={
                        "descripcion": item.get("descripcion", ""),
                        "anio": item["anio"],
                    },
                )
                if created:
                    creados += 1
            creados_total += creados
            self.stdout.write(f"  Festivos {archivo.stem}: {creados} creados")

        self.stdout.write(
            f"  Festivos total cargados: {creados_total} "
            f"({Festivo.objects.count()} en BD)"
        )
