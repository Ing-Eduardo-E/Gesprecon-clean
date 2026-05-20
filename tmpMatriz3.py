import pathlib, re

BASE  = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
SRC   = BASE / "MatrizPilaPage.tsx"
HLP   = BASE / "MatrizPilaHelpers.tsx"

lines = SRC.read_text(encoding="utf-8").splitlines(keepends=True)

# Key 0-based indices already verified:
# constants+types+CeldaNovedad: 87-204
# MatrizPilaPage(): 205-726
# formatCurrency def: 325 (approx 3 lines: 325,326,327)
# stats: 411-498  leyenda: 645-667  modal: 668-725  table: 532-644

def idx(needle, start=0):
    for i, l in enumerate(lines[start:], start):
        if needle in l:
            return i
    return -1

table_start = idx("Tabla matriz")   # 532
leyenda_start = idx("Leyenda de tipos")  # 645
modal_start = idx("Modal detalle de novedad")  # 668

# Find end of table section (right before leyenda)
table_end = leyenda_start  # not inclusive

# ───────────────────────────────────────────────────────────────────────────────
# HELPERS FILE
# ───────────────────────────────────────────────────────────────────────────────
HLP_HEADER = """\
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { Skeleton } from '@/components/ui/skeleton';
import { ScrollArea, ScrollBar } from '@/components/ui/scroll-area';
import { User } from 'lucide-react';

"""

# constants, interfaces, CeldaNovedad (lines 87-204)
const_text = "".join(lines[87:205])
for old, new in [
    ("const TIPOS_NOVEDAD_PILA =", "export const TIPOS_NOVEDAD_PILA ="),
    ("type TipoNovedadPila = ", "export type TipoNovedadPila = "),
    ("const COLUMNAS_PILA:", "export const COLUMNAS_PILA:"),
    ("const TIPO_NOVEDAD_MAP:", "export const TIPO_NOVEDAD_MAP:"),
    ("interface PeriodoNomina {", "export interface PeriodoNomina {"),
    ("interface EmpleadoFila {", "export interface EmpleadoFila {"),
    ("function CeldaNovedad(", "export function CeldaNovedad("),
]:
    const_text = const_text.replace(old, new, 1)

# formatCurrency exported
FMT_UTIL = """\

// ── Utilidades ────────────────────────────────────────────────────────────────
export const formatCurrency = (v: number) =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 0 }).format(v);

"""

# MatrizPilaTable component: lines table_start to table_end
table_text = "".join(lines[table_start:table_end])

# Replace onClick lambda from setState calls to onVerDetalle prop call
table_text = table_text.replace(
    "? () => {\n                                  setDetalleSeleccionado({\n                                    empleado: emp.nombre,\n                                    tipo,\n                                    novedad: emp.novedades[tipo]!,\n                                  });\n                                  setModalDetalleOpen(true);\n                                }",
    "? () => onVerDetalle(emp.nombre, tipo, emp.novedades[tipo]!)"
)

# Also try with different whitespace (Windows CRLF) - just look for the pattern
if "setDetalleSeleccionado" in table_text:
    # Use regex for robustness
    import re as _re
    table_text = _re.sub(
        r'\? \(\) => \{\s+setDetalleSeleccionado\(\{\s+empleado: emp\.nombre,\s+tipo,\s+novedad: emp\.novedades\[tipo\]!,\s+\}\);\s+setModalDetalleOpen\(true\);\s+\}',
        '? () => onVerDetalle(emp.nombre, tipo, emp.novedades[tipo]!)',
        table_text,
        flags=_re.MULTILINE
    )

# Wrap in component function
# The table section JSX starts with "      {/* Tabla matriz */}" and needs to become the component body
# We strip the outer "{periodoSeleccionado && (" conditional by making it an if(!periodoSeleccionado) return null

TABLE_COMPONENT_HEADER = """\

// ── MatrizPilaTable ───────────────────────────────────────────────────────────
interface MatrizPilaTableProps {
  periodoSeleccionado: string;
  matrizFiltrada: EmpleadoFila[];
  cargandoMatriz: boolean;
  filtroEmpleado: string;
  onVerDetalle: (emp: string, tipo: TipoNovedadPila, novedad: NonNullable<EmpleadoFila['novedades'][TipoNovedadPila]>) => void;
}

export function MatrizPilaTable({
  periodoSeleccionado,
  matrizFiltrada,
  cargandoMatriz,
  filtroEmpleado,
  onVerDetalle,
}: MatrizPilaTableProps) {
  if (!periodoSeleccionado) return null;
  return (
"""

# Remove the "{/* Tabla matriz */}" comment line and the outer "{periodoSeleccionado && (" wrapper
# and the closing ")}" at the end
# The table_text starts with "      {/* Tabla matriz */}\n      {periodoSeleccionado && (\n"
# and the last useful line before leyenda is "      )}\n"

# Strip first line (comment) + "periodoSeleccionado && ("
table_lines = table_text.splitlines(keepends=True)
# Find the actual Card start (skip comment + condition wrapper)
card_start = 0
for ii, tl in enumerate(table_lines):
    if '<Card>' in tl or '<Card\n' in tl or 'CardHeader' in tl:
        card_start = ii
        break

# Find last "})" line to trim
card_end = len(table_lines)
for ii in range(len(table_lines)-1, -1, -1):
    tl = table_lines[ii].strip()
    if tl in (')}', '})', ')}\n'):
        card_end = ii  # exclusive
        break

inner_table = "".join(table_lines[card_start:card_end])

TABLE_COMPONENT_FOOTER = "\n  );\n}\n"

# Build helpers content
helpers_content = (
    HLP_HEADER +
    const_text +
    FMT_UTIL +
    TABLE_COMPONENT_HEADER +
    inner_table +
    TABLE_COMPONENT_FOOTER
)

HLP.write_text(helpers_content, encoding="utf-8")
print(f"Helpers written: {helpers_content.count(chr(10))} lines")

# ───────────────────────────────────────────────────────────────────────────────
# MAIN FILE
# ───────────────────────────────────────────────────────────────────────────────
MAIN_IMPORTS = """\
import { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import api from '@/services/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { toast } from 'sonner';
import { RefreshCw, CheckCircle2, XCircle, AlertTriangle, Info, Download, Search, FileText, Calendar, User, DollarSign, Loader2, Filter, Shield, TrendingUp, ChevronRight, Eye } from 'lucide-react';
import {
  type TipoNovedadPila,
  type PeriodoNomina,
  type EmpleadoFila,
  TIPOS_NOVEDAD_PILA,
  COLUMNAS_PILA,
  TIPO_NOVEDAD_MAP,
  formatCurrency,
  MatrizPilaTable,
} from './MatrizPilaHelpers';

"""

# Component body: lines 205-end
# We need to:
# 1. Comment-skip formatCurrency lines (325-327 approx)
# 2. Replace table section (table_start to table_end) with component call
# 3. Remove leyenda (645-667)
# 4. Remove modal (668-725) but keep the dialog open/close state

# Find exact formatCurrency boundaries in component
fmt_start = idx("const formatCurrency =", 205)
fmt_end = fmt_start
while fmt_end < len(lines)-1 and lines[fmt_end].strip():
    fmt_end += 1
# fmt_end is the first empty line after formatCurrency

print(f"fmt_start={fmt_start}, fmt_end={fmt_end}")
print(f"table_start={table_start}, table_end={table_end}")
print(f"leyenda_start={leyenda_start}, modal_start={modal_start}")

# Build main component sections
# Part 1: lines 205..fmt_start (state+queries, before formatCurrency)
p1 = "".join(lines[205:fmt_start])
# Part 2: lines fmt_end..table_start (handlers + render header + alert + stats section)
p2 = "".join(lines[fmt_end:table_start])
# Part 3: MatrizPilaTable call
P3 = """\
        <MatrizPilaTable
          periodoSeleccionado={periodoSeleccionado}
          matrizFiltrada={matrizFiltrada}
          cargandoMatriz={cargandoMatriz}
          filtroEmpleado={filtroEmpleado}
          onVerDetalle={(emp, tipo, novedad) => {
            setDetalleSeleccionado({ empleado: emp, tipo, novedad });
            setModalDetalleOpen(true);
          }}
        />
"""
# Part 4: leyenda + modal → build from leyenda_start to 726 (export default at 726)
# Keep leyenda as-is (it's small), keep modal as-is
p4 = "".join(lines[leyenda_start:727])

main_content = MAIN_IMPORTS + p1 + p2 + P3 + p4
SRC.write_text(main_content, encoding="utf-8")
print(f"Main written: {main_content.count(chr(10))} lines")
