import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/EmpleadoDetail.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
# Find actual TabsContent line numbers
for i, l in enumerate(lines[380:420], start=380):
    stripped = l.strip()
    if stripped.startswith('<TabsContent') or stripped.startswith('<Tabs ') or stripped.startswith('<TabsList') or stripped.startswith('{/*'):
        print(f"  {i:4d}: {stripped[:80]}")
