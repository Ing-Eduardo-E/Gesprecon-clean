import pathlib, subprocess

BASE = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\components")
SRC  = BASE / "GenerarAsientoContableModal.tsx"
HLP  = BASE / "AsientoContableHelpers.tsx"

result = subprocess.run(
    ["git", "show", "HEAD:frontend/src/modules/nomina/components/GenerarAsientoContableModal.tsx"],
    cwd=r"I:\Proyectos2025\Gesprecon",
    capture_output=True, text=True, encoding="utf-8"
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git: {len(lines)} lines")

def idx(needle, start=0):
    for i,l in enumerate(lines[start:], start):
        if needle in l: return i
    return -1

iface_start   = idx("interface LiquidacionNomina {")   # ~26
comp_start    = idx("export const GenerarAsientoContable")  # ~64
gendet_start  = idx("const generarDetallesDesdePlantilla =")  # ~167
fmt_start     = idx("const formatearMoneda = ")         # ~334
tipos_start   = idx("const tiposOrigen = ")             # ~341
return_start  = idx("  return (")                       # ~348 (the Dialog return)
table_card_start = idx("{/* Detalles del asiento */}")  # inside JSX
table_card_end   = idx("{/* Resultado de la operación */}")  # after table

print(f"faces={iface_start}, comp={comp_start}, gendet={gendet_start}")
print(f"fmt={fmt_start}, tipos={tipos_start}, return={return_start}")
print(f"table_start={table_card_start}, table_end={table_card_end}")
