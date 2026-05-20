import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/FlujoLiquidacionNominaModal.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git total: {len(lines)} lines")
print(f"JSX starts at 400, JSX lines = {len(lines)-400}")

# Show main JSX sections (comments in JSX)
print("\n=== JSX structure analysis (400-end) ===")
for i, l in enumerate(lines[400:], start=400):
    stripped = l.strip()
    if stripped.startswith('{/* ') or stripped.startswith('<Card') or stripped.startswith('<div className="space') or (stripped.startswith('{paso') and 'Actual' in stripped):
        print(f"  {i:4d}: {stripped[:100]}")
