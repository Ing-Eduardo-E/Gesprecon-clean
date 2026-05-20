import pathlib

BASE  = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
lines = (BASE / "MatrizPilaPage.tsx").read_text(encoding="utf-8").splitlines(keepends=True)
print(f"Total: {len(lines)}")

markers = [
    "TIPOS_NOVEDAD_PILA =",
    "type TipoNovedadPila",
    "const COLUMNAS_PILA",
    "TIPO_NOVEDAD_MAP",
    "interface PeriodoNomina",
    "interface EmpleadoFila",
    "function CeldaNovedad(",
    "export function MatrizPilaPage()",
    "Tooltip,",
    "RefreshCw,",
    "from 'lucide-react'",
]
for m in markers:
    for i,l in enumerate(lines):
        if m in l:
            print(f"  {m!r:45s} => line {i+1} (0-idx {i})")
            break
