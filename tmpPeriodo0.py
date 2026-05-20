import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/PeriodoNominaPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git total: {len(lines)} lines")

# Show structure
keywords = ['export ', 'interface ', 'type ', 'const ', 'function ', 'return (']
for i, l in enumerate(lines):
    stripped = l.strip()
    if any(stripped.startswith(k) for k in keywords):
        preview = stripped[:90].replace('\n','')
        print(f"  {i:4d}: {preview}")
