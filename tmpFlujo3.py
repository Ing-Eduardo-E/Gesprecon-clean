import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/FlujoLiquidacionNominaModal.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Total: {len(lines)} git lines")
print("\n=== Card 1 Configuracion (413-499) ===")
print("".join(lines[413:500]))
