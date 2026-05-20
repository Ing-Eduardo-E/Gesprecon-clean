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

# Known indices (0-based)
iface_start=25; comp_start=55; gendet_start=167
fmt_start=334; tipos_start=341; return_start=348
table_card_start=501; table_card_end=597

def idx(needle, start=0):
    for i,l in enumerate(lines[start:], start):
        if needle in l: return i
    return -1

# Find exact end of generarDetallesDesdePlantilla
onsubmit_start = idx("const onSubmit =", gendet_start)
print(f"onSubmit at {onsubmit_start}")
# gendet block is gendet_start to onsubmit_start (exclusive)

# ─── HELPERS FILE ────────────────────────────────────────────────────────────
HLP_HEADER = """\
import React from 'react'
import type { PlantillaContableNomina } from '../types/integration.types'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { TrendingUp, Eye } from 'lucide-react'

"""

# Interfaces: lines iface_start to comp_start
iface_text = "".join(lines[iface_start:comp_start])
# Add exports
for old, new in [
    ("interface LiquidacionNomina {", "export interface LiquidacionNomina {"),
    ("interface AsientoContable {", "export interface AsientoContable {"),
    ("interface GenerarAsientoContableModalProps {", "export interface GenerarAsientoContableModalProps {"),
]:
    iface_text = iface_text.replace(old, new, 1)

# generarDetallesDesdePlantilla function
gendet_text = "".join(lines[gendet_start:onsubmit_start])
gendet_text = gendet_text.replace("const generarDetallesDesdePlantilla", "export function generarDetallesDesdePlantilla")
# Remove trailing "= " from function conversion
gendet_text = gendet_text.replace("export function generarDetallesDesdePlantilla = (", "export function generarDetallesDesdePlantilla(")
# Remove " => {" from function signature, replace arrow function with regular function
# Actually: "const fn = (params) => { ... }" → "function fn(params) { ... }"
gendet_text = gendet_text.replace(
    "export function generarDetallesDesdePlantilla(plantilla: PlantillaContableNomina, liquidacion: LiquidacionNomina) => {",
    "export function generarDetallesDesdePlantilla(plantilla: PlantillaContableNomina, liquidacion: LiquidacionNomina) {"
)

# formatearMoneda + tiposOrigen
fmt_text = "".join(lines[fmt_start:return_start])
fmt_text = fmt_text.replace("const formatearMoneda", "export const formatearMoneda")
fmt_text = fmt_text.replace("const tiposOrigen", "export const tiposOrigen")

# DetallesAsientoTable component
# table_card is lines table_card_start to table_card_end
table_jsx = "".join(lines[table_card_start:table_card_end])
# The outer container is: "{/* Detalles del asiento */}\n          <Card>...\n          </Card>\n"
# We want to extract the Card content

DETALLE_IFACE = """\

interface DetalleAsiento {
  cuenta_contable: string
  nombre_cuenta: string
  descripcion: string
  nombre_tercero?: string
  centro_costo?: string
  valor_debito: number
  valor_credito: number
}

interface DetallesAsientoTableProps {
  detalles: DetalleAsiento[]
  totalDebito: number
  totalCredito: number
}

"""

TABLE_COMP_HEADER = """\
export function DetallesAsientoTable({ detalles, totalDebito, totalCredito }: DetallesAsientoTableProps) {
  const formatearMoneda2 = (valor: number) =>
    new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP' }).format(valor)
  return (
"""

TABLE_COMP_FOOTER = "\n  );\n}\n"

helpers_content = (
    HLP_HEADER
    + iface_text
    + gendet_text
    + "\n"
    + fmt_text
    + DETALLE_IFACE
    + TABLE_COMP_HEADER
    + table_jsx
    + TABLE_COMP_FOOTER
)
HLP.write_text(helpers_content, encoding="utf-8")
print(f"Helpers: {helpers_content.count(chr(10))} lines")

# ─── MAIN FILE ──────────────────────────────────────────────────────────────
# Keep: lines 0..iface_start (imports)
orig_imports = "".join(lines[0:iface_start])

HELPERS_IMPORT = """import type { LiquidacionNomina, AsientoContable, GenerarAsientoContableModalProps } from './AsientoContableHelpers'
import { generarDetallesDesdePlantilla, formatearMoneda, tiposOrigen, DetallesAsientoTable } from './AsientoContableHelpers'

"""

# Component setup: comp_start to gendet_start
setup1 = "".join(lines[comp_start:gendet_start])

# After gendet, before fmt: onSubmit function
setup2 = "".join(lines[onsubmit_start:fmt_start])

# Return up to table card (return_start to table_card_start)
jsx_before_table = "".join(lines[return_start:table_card_start])

# DetallesAsientoTable call
TABLE_CALL = """\
          {/* Detalles del asiento */}
          <DetallesAsientoTable
            detalles={formData.detalles}
            totalDebito={formData.total_debito}
            totalCredito={formData.total_credito}
          />
"""

# After table: table_card_end to end
jsx_after_table = "".join(lines[table_card_end:])

main_content = (
    orig_imports
    + HELPERS_IMPORT
    + setup1
    + setup2
    + jsx_before_table
    + TABLE_CALL
    + jsx_after_table
)
SRC.write_text(main_content, encoding="utf-8")
print(f"Main: {main_content.count(chr(10))} lines")
