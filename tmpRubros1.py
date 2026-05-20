import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/ConfiguracionRubrosPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print("=== IMPORTS (0-61) ===")
print("".join(lines[0:62]))
print(f"\n=== GIT TOTAL: {len(lines)} lines ===")
print("\n=== MAIN COMPONENT (571-590) ===")
print("".join(lines[571:591]))
