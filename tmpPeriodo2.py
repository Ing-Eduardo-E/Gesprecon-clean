import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/PeriodoNominaPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print("=== AROUND FIRST RETURN (334-344) ===")
for i, l in enumerate(lines[334:345], start=334):
    print(f"{i}: {l.rstrip()}")
print("\n=== AROUND SECOND RETURN (595-607) ===")
for i, l in enumerate(lines[595:608], start=595):
    print(f"{i}: {l.rstrip()}")
print("\n=== HELPER FUNCTIONS (294-340) ===")
print("".join(lines[294:341]))
