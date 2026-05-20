import pathlib
src = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\ConfiguracionNominaPage.tsx")
lines = src.read_text(encoding="utf-8").splitlines(keepends=True)
main_body = "".join(lines[1106:])

"""
result = hdr + main_body
src.write_text(result, encoding="utf-8")
print("lines:", len(result.splitlines()))
