import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/ConfiguracionRubrosPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print("=== ALL IMPORTS (lines 0-61) ===")
for i, l in enumerate(lines[0:62]):
    print(f"{i:3d}: {l}", end='')
print("\n\n=== SeccionInfo interface (62-72) ===")
print("".join(lines[62:73]))
