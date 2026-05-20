import subprocess, os

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/FlujoLiquidacionNominaModal.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Total: {len(lines)} lines")
# Show last 15 lines to understand closing
print("=== LAST 15 ===")
for i, l in enumerate(lines[-15:], start=len(lines)-15):
    print(f"{i}: {l.rstrip()}")
# Show meses and tiposQuincena (361-381)
print("\n=== meses/tiposQuincena (360-382) ===")
print("".join(lines[360:383]))
