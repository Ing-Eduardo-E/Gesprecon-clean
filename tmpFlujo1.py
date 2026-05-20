import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/FlujoLiquidacionNominaModal.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git total: {len(lines)} lines")
print("=== LINES 0-70 ===")
for i, l in enumerate(lines[0:71]):
    print(f"{i:3d}: {l.rstrip()}")
print("\n=== LINES 395-420 (JSX return start) ===")
for i, l in enumerate(lines[395:421], start=395):
    print(f"{i:3d}: {l.rstrip()}")
