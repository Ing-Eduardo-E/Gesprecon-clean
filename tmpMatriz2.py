import pathlib, re

BASE  = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
SRC   = BASE / "MatrizPilaPage.tsx"
HLP   = BASE / "MatrizPilaHelpers.tsx"

lines = SRC.read_text(encoding="utf-8").splitlines(keepends=True)
print(f"Total lines: {len(lines)}")

# Section boundaries (0-based indices):
# imports:            0 - 86
# constants+types:    87 - 204  (TIPOS_NOVEDAD_PILA...CeldaNovedad ends before line 205)
# CeldaNovedad:       149 - 204
# MatrizPilaPage():   205 - 726
#   stats section:    410 - 497  (both tar-cards + resumen por tipo)
#   filtros:          499 - 532
#   tabla:            532 - 644
#   leyenda:          645 - 667
#   modal:            668 - 725
# export default:     726

# ── find exact start of each block within the component ──
def idx(needle):
    for i, l in enumerate(lines):
        if needle in l:
            return i
    return -1

stats_start   = idx("Tarjetas de estadísticas")   # 411 → 0-idx 410
filtros_start = idx("Filtros */}")                  # 500 → 0-idx 499
leyenda_start = idx("Leyenda de tipos")             # 646 → 0-idx 645
modal_start   = idx("Modal detalle de novedad")     # 669 → 0-idx 668

print(f"stats={stats_start}, filtros={filtros_start}, leyenda={leyenda_start}, modal={modal_start}")

# Resumen = first line BEFORE filtros_start that starts a new /* section
resumen_end   = filtros_start     # the stats block ends right before filtros

# We also need to find formatCurrency definition inside the component
fmt_idx = idx("const formatCurrency = ")
print(f"formatCurrency at 0-idx {fmt_idx}")
