import subprocess, os

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/EmpleadoDetail.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Total: {len(lines)} lines")

# Check EditarModal start/end and AgregarNovedadModal start/end
print("\n=== EditarModal (735-760) ===")
print("".join(lines[735:761]))
print("\n=== AgregarNovedadModal (804-830) ===")
print("".join(lines[804:831]))
print("\n=== ConvertirModal start (876-895) ===") 
print("".join(lines[876:896]))
print("\n=== End of file (905-911) ===")
print("".join(lines[905:912]))
