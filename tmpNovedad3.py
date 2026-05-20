import pathlib, re, subprocess

BASE = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
SRC  = BASE / "NovedadPage.tsx"
HLP  = BASE / "NovedadHelpers.tsx"

# Read ORIGINAL from git
result = subprocess.run(
    ["git", "show", "HEAD:frontend/src/modules/nomina/pages/NovedadPage.tsx"],
    cwd=r"I:\Proyectos2025\Gesprecon",
    capture_output=True, text=True, encoding="utf-8"
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git original: {len(lines)} lines")

def idx(needle, start=0):
    for i,l in enumerate(lines[start:], start):
        if needle in l: return i
    return -1

tipos_start  = idx("const TIPOS_NOVEDAD =")
schema_start = idx("const baseNovedadSchema =")
comp_start   = idx("const NovedadPage:")
form_if      = idx("if (showForm) {")
list_return  = idx("// Vista principal")
end_file     = len(lines)
print(f"tipos={tipos_start}, schema={schema_start}, comp={comp_start}")
print(f"form_if={form_if}, list_return={list_return}, end={end_file}")
