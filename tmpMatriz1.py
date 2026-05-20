import pathlib
BASE  = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
lines = (BASE / "MatrizPilaPage.tsx").read_text(encoding="utf-8").splitlines(keepends=True)

markers2 = [
    "Tarjetas de estadísticas",
    "Resumen por tipo de novedad",
    "Filtros */}",
    "Tabla matriz",
    "Leyenda de tipos",
    "Modal detalle",
    "export default MatrizPilaPage",
]
for m in markers2:
    for i,l in enumerate(lines):
        if m in l:
            print(f"  line {i+1:4d} (0-idx {i:4d}): {l.rstrip()[:80]}")
            break
    else:
        print(f"  NOT FOUND: {m!r}")
