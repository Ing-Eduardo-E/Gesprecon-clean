import subprocess, pathlib

helpers_path = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\SimuladorHelpers.tsx")
main_path = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\SimuladorProyeccionPage.tsx")

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/SimuladorProyeccionPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
orig = result.stdout.splitlines(keepends=True)
print(f"Git: {len(orig)} lines")

# Find the main component
split_idx = None
for i, line in enumerate(orig):
    if "const SimuladorProyeccionPage: React.FC = () =>" in line:
        split_idx = i
        print(f"Main component at 0-idx={i}, line {i+1}: {line.rstrip()}")
        break

# Print a few lines before split
for j in range(max(0,split_idx-5), split_idx+2):
    print(f"  [{j}] {orig[j].rstrip()}")

print(f"\nHelpers will be orig[26:{split_idx}] = {split_idx-26} lines")