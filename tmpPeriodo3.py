import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/PeriodoNominaPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
# Detail view: 338-597
print("=== DETAIL VIEW start (338-360) ===")
print("".join(lines[338:360]))
print("\n=== DETAIL ACTIONS (384-436) ===")
print("".join(lines[384:437]))
print("\n=== NEAR END OF DETAIL (580-600) ===")
print("".join(lines[580:601]))
