import subprocess

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/ConfiguracionRubrosPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git total: {len(lines)}")
print(f"Lines 0-19 (imports): {len(lines[0:20])}")
print(f"Lines 20-161 (types/consts): {len(lines[20:162])}")
print(f"Lines 162-570 (sub-components): {len(lines[162:571])}")
print(f"Lines 571-860 (main component): {len(lines[571:])}")

# CRLF lines tend to be counted as 1 less than LF in some tools
# Estimate PS line count as git_count * 0.94 (empirical factor)
types_ps = int(len(lines[20:162]) * 0.94)
comps_ps = int(len(lines[162:571]) * 0.94)
main_ps = int(len(lines[0:20]) * 0.94 + len(lines[571:]) * 0.94)
print(f"\nEstimated PS lines:")
print(f"  Types+consts: {types_ps}")
print(f"  Sub-components: {comps_ps}")  
print(f"  Main file: {main_ps}")
