import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/EmpleadoDetail.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print("=== IMPORTS first 30 ===")
print("".join(lines[0:30]))
print("\n=== JSX structure (tab sections) ===")
for i, l in enumerate(lines[345:], start=345):
    stripped = l.strip()
    if stripped.startswith('{/* ') or stripped.startswith('<TabsContent') or stripped.startswith('<div className="space') or stripped.startswith('activeTab') or stripped.startswith('value="') or (i < 400 and stripped):
        print(f"  {i:4d}: {stripped[:100]}")
