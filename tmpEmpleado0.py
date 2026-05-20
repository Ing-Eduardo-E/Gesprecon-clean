import subprocess

for path in [
    'frontend/src/modules/nomina/components/EmpleadoDetail.tsx',
    'frontend/src/modules/nomina/pages/EmpleadoDetailView.tsx',
]:
    result = subprocess.run(
        ['git', 'show', f'HEAD:{path}'],
        cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
    )
    lines = result.stdout.splitlines()
    print(f"{path}: {len(lines)} git lines")

