import pathlib, subprocess
result = subprocess.run(
    ["git", "show", "HEAD:frontend/src/modules/nomina/components/GenerarAsientoContableModal.tsx"],
    cwd=r"I:\Proyectos2025\Gesprecon",
    capture_output=True, text=True, encoding="utf-8"
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git: {len(lines)} lines")
markers = ["interface ", "type ", "const ", "function ", "export default", "export function", "return ("]
seen = set()
for i,l in enumerate(lines):
    stripped = l.strip()
    for m in markers:
        if stripped.startswith(m) and i not in seen:
            seen.add(i)
            print(f"  {i:4d}: {stripped[:80]}")
