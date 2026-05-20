import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/FlujoLiquidacionNominaModal.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Total lines: {len(lines)}")
print("\n=== EmpleadoLiquidacion + formData (70-130) ===")
print("".join(lines[70:131]))
print("\n=== iniciarLiquidacion summary (128-157) ===")
print("".join(lines[128:158]))
print("\n=== procesarPaso summary start+end (155-175 + 340-360) ===")
print("--- INICIO ---")
print("".join(lines[155:176]))
print("--- FIN ---")
print("".join(lines[340:360]))
