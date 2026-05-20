import pathlib, subprocess
result = subprocess.run(
    ["git", "show", "HEAD:frontend/src/modules/nomina/pages/PlanillasPage.tsx"],
    cwd=r"I:\Proyectos2025\Gesprecon",
    capture_output=True, text=True, encoding="utf-8"
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git: {len(lines)} lines")
def idx(needle, start=0):
    for i,l in enumerate(lines[start:], start):
        if needle in l: return i
    return -1
markers = ["interface ", "const ESTADOS", "function PlanillasPage", "export default",
           "function DetalleModal", "const DetalleModal", "return ("]
for m in markers:
    i = idx(m)
    if i >= 0:
        print(f"  {i:4d}: {lines[i].rstrip()[:80]}")
