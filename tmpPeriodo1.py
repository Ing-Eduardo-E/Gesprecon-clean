import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/PeriodoNominaPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
# Find main JSX structure - all Card/section comment lines
print("=== JSX structure (338-914) - Comments and Cards ===")
for i, l in enumerate(lines[338:], start=338):
    stripped = l.strip()
    if stripped.startswith('{/* ') or stripped.startswith('<div className="') or stripped.startswith('<Card') or stripped == 'return (' or stripped.startswith('if (') or stripped.startswith('const '):
        print(f"  {i:4d}: {stripped[:100]}")
