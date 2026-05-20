import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/PeriodoNominaPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print("=== IMPORTS (0-62) ===")
print("".join(lines[0:63]))
print("\n=== CREATE FORM STATE (87-104) ===")
print("".join(lines[87:105]))
print("\n=== LIST VIEW START (600-635) ===")
print("".join(lines[600:636]))
