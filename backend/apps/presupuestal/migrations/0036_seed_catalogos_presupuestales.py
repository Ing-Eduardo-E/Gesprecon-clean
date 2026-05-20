"""
Migración de datos para poblar automáticamente los catálogos presupuestales:
- CatalogoContable (CGN): 5150 Entidades Públicas + 3773 EICE
- CatalogoCCPETIngresos: 675 territoriales
- CatalogoCCPETGastos: 1969 territoriales
- CatalogoEICEIngresos: 295 registros
- CatalogoEICEGastos: 2004 registros
- CatalogoContraloria: 49 ingresos + 46 gastos

Esta migración es idempotente (get_or_create / ignore_conflicts) y se ejecuta
automáticamente al correr `python manage.py migrate`.
"""
from django.db import migrations
from pathlib import Path
import csv
import io


_DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "data" / "catalogos"

ENCODINGS = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "iso-8859-1"]


def _open_csv(filepath):
    """Abre un CSV probando encodings hasta encontrar uno válido."""
    for enc in ENCODINGS:
        try:
            text = filepath.read_text(encoding=enc)
            reader = csv.DictReader(io.StringIO(text))
            rows = list(reader)
            return rows
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise RuntimeError(f"No se pudo leer {filepath} con ningún encoding conocido.")


def _calcular_clase_nivel(codigo):
    """Replica la lógica del save() de CatalogoContable."""
    codigo_limpio = str(codigo).replace(".", "").strip()
    clase = int(codigo_limpio[0]) if codigo_limpio else 1
    nivel = len(codigo_limpio)
    return clase, nivel


# ─────────────────────────────────────────────────────────────────────────────
# CATÁLOGO CONTABLE CGN
# ─────────────────────────────────────────────────────────────────────────────
def seed_catalogo_contable(apps, schema_editor):
    CatalogoContable = apps.get_model("presupuestal", "CatalogoContable")
    db_alias = schema_editor.connection.alias

    archivos = [
        (_DATA_DIR / "cgn" / "CatalogoContable_EntidadesPublicas.csv", "PUBLICA"),
        (_DATA_DIR / "cgn" / "CatalogoContable_EICE.csv",              "EICE"),
    ]

    for filepath, tipo_entidad in archivos:
        if not filepath.exists():
            print(f"  [SKIP] {filepath.name} no encontrado")
            continue

        rows = _open_csv(filepath)
        batch = []
        existing_codigos = set(
            CatalogoContable.objects.using(db_alias)
            .filter(tipo_entidad=tipo_entidad)
            .values_list("codigo", flat=True)
        )

        for row in rows:
            codigo = row.get("CÓDIGO", row.get("CODIGO", "")).strip()
            denominacion = row.get("DENOMINACIÓN", row.get("DENOMINACION", "")).strip()
            if not codigo:
                continue
            if codigo in existing_codigos:
                continue
            clase, nivel = _calcular_clase_nivel(codigo)
            batch.append(
                CatalogoContable(
                    codigo=codigo,
                    denominacion=denominacion,
                    tipo_entidad=tipo_entidad,
                    clase_contable=clase,
                    nivel=nivel,
                    naturaleza="DEBITO",
                )
            )
            existing_codigos.add(codigo)

        if batch:
            CatalogoContable.objects.using(db_alias).bulk_create(
                batch, batch_size=500, ignore_conflicts=True
            )


def unseed_catalogo_contable(apps, schema_editor):
    apps.get_model("presupuestal", "CatalogoContable").objects.all().delete()


# ─────────────────────────────────────────────────────────────────────────────
# CATÁLOGOS CCPET / EICE
# ─────────────────────────────────────────────────────────────────────────────
def _seed_ccpet_model(apps, schema_editor, model_name, filepath):
    Model = apps.get_model("presupuestal", model_name)
    db_alias = schema_editor.connection.alias

    if not filepath.exists():
        print(f"  [SKIP] {filepath.name} no encontrado")
        return

    rows = _open_csv(filepath)
    existing = set(
        Model.objects.using(db_alias).values_list("codigo_completo", flat=True)
    )
    batch = []

    for row in rows:
        codigo = row.get("Código Completo", "").strip()
        if not codigo or codigo in existing:
            continue
        try:
            nivel = int(row.get("Nivel", "1").strip())
        except ValueError:
            nivel = 1
        tipo = row.get("Tipo", "A").strip()
        nombre = row.get("Nombre de la Cuenta", "").strip()
        if not nombre:
            continue
        batch.append(
            Model(
                codigo_completo=codigo,
                nivel=nivel,
                tipo=tipo,
                nombre_cuenta=nombre,
            )
        )
        existing.add(codigo)

    if batch:
        Model.objects.using(db_alias).bulk_create(
            batch, batch_size=500, ignore_conflicts=True
        )


def seed_catalogos_ccpet(apps, schema_editor):
    ccpet_dir = _DATA_DIR / "ccpet"
    _seed_ccpet_model(apps, schema_editor, "CatalogoCCPETIngresos",
                       ccpet_dir / "CCPET_Anexo_1A_Ingresos_Territoriales.csv")
    _seed_ccpet_model(apps, schema_editor, "CatalogoEICEIngresos",
                       ccpet_dir / "CCPET_Anexo_1B_Ingresos_EICE.csv")
    _seed_ccpet_model(apps, schema_editor, "CatalogoCCPETGastos",
                       ccpet_dir / "CCPET_Anexo_2A_Gastos_Territoriales.csv")
    _seed_ccpet_model(apps, schema_editor, "CatalogoEICEGastos",
                       ccpet_dir / "CCPET_Anexo_2B_Gastos_EICE.csv")


def unseed_catalogos_ccpet(apps, schema_editor):
    for m in ["CatalogoCCPETIngresos", "CatalogoCCPETGastos",
              "CatalogoEICEIngresos", "CatalogoEICEGastos"]:
        apps.get_model("presupuestal", m).objects.all().delete()


# ─────────────────────────────────────────────────────────────────────────────
# CATÁLOGO CONTRALORÍA
# ─────────────────────────────────────────────────────────────────────────────
def seed_catalogo_contraloria(apps, schema_editor):
    CatalogoContraloria = apps.get_model("presupuestal", "CatalogoContraloria")
    db_alias = schema_editor.connection.alias

    archivos = [
        (_DATA_DIR / "ContraloriaIngresos.csv", "INGRESO", "NOMBRE DE LA CUENTA DE INGRESOS"),
        (_DATA_DIR / "ContraloriaGastos.csv",   "GASTO",   "NOMBRE DE LA CUENTA DE GASTOS"),
    ]

    for filepath, tipo, nombre_col in archivos:
        if not filepath.exists():
            print(f"  [SKIP] {filepath.name} no encontrado")
            continue

        rows = _open_csv(filepath)
        existing = set(
            CatalogoContraloria.objects.using(db_alias)
            .filter(tipo_presupuesto=tipo)
            .values_list("codigo", flat=True)
        )

        batch = []
        for row in rows:
            codigo = row.get("CODIGO CUENTA", "").strip()
            nombre = row.get(nombre_col, "").strip()
            if not codigo or codigo in existing:
                continue
            batch.append(
                CatalogoContraloria(
                    codigo=codigo,
                    nombre=nombre,
                    tipo_presupuesto=tipo,
                )
            )
            existing.add(codigo)

        if batch:
            CatalogoContraloria.objects.using(db_alias).bulk_create(
                batch, batch_size=200, ignore_conflicts=True
            )


def unseed_catalogo_contraloria(apps, schema_editor):
    apps.get_model("presupuestal", "CatalogoContraloria").objects.all().delete()


# ─────────────────────────────────────────────────────────────────────────────
# MIGRACIÓN
# ─────────────────────────────────────────────────────────────────────────────
class Migration(migrations.Migration):

    dependencies = [
        ("presupuestal", "0035_add_centro_costo_to_rp"),
    ]

    operations = [
        migrations.RunPython(
            seed_catalogo_contable,
            unseed_catalogo_contable,
            elidable=True,
        ),
        migrations.RunPython(
            seed_catalogos_ccpet,
            unseed_catalogos_ccpet,
            elidable=True,
        ),
        migrations.RunPython(
            seed_catalogo_contraloria,
            unseed_catalogo_contraloria,
            elidable=True,
        ),
    ]