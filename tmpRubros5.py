import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/ConfiguracionRubrosPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print("=== SECCIONES (73-115) ===")
print("".join(lines[73:116]))
print("\n=== SeccionCard (365-425) ===")
print("".join(lines[365:426]))
