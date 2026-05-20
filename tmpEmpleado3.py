import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/EmpleadoDetail.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print("=== InformacionPersonalTab (395-478) ===")
print("".join(lines[395:479]))
print("\n=== NovedadesTab start (596-625) ===")
print("".join(lines[596:626]))
print("\n=== ContratosTab start (667-695) ===")
print("".join(lines[667:696]))
