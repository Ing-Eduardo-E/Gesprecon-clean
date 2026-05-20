import pathlib
BASE = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
lines = (BASE / "NovedadPage.tsx").read_text(encoding="utf-8").splitlines(keepends=True)
for m in ["if (showForm)", "// Retorno principal", "return (", "return("]:
    for i,l in enumerate(lines):
        if m in l:
            print(f"  0-idx {i:4d}: {l.rstrip()[:80]}")
# Find all "return (" occurrences
print("--- All return ( ---")
for i,l in enumerate(lines):
    if "return (" in l and ("if" not in l) and not l.strip().startswith("//"):
        print(f"  0-idx {i:4d}: {l.rstrip()[:80]}")
