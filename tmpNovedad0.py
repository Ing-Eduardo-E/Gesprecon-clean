import pathlib
BASE = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
lines = (BASE / "NovedadPage.tsx").read_text(encoding="utf-8").splitlines(keepends=True)
print(f"Total: {len(lines)}")
markers = ["interface Novedad {", "type NovedadFormData", "const NovedadPage:", "export default NovedadPage", "return ("]
for m in markers:
    for i,l in enumerate(lines):
        if m in l:
            print(f"  0-idx {i:4d}: {l.rstrip()[:80]}")
            break
