import pathlib

src = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\components\layout\NominaLayout.tsx")
dest_helpers = src.parent / "NominaLayoutHelpers.tsx"

orig = src.read_text(encoding="utf-8").splitlines(keepends=True)
print(f"Total: {len(orig)} lines")

# Find split points
nomina_layout_start = None
for i, line in enumerate(orig):
    if "// NominaLayout - Componente Principal" in line and nomina_layout_start is None:
        nomina_layout_start = i

print(f"NominaLayout section starts at 0-idx={nomina_layout_start} (line {nomina_layout_start+1})")

# Helpers: everything BEFORE "NominaLayout - Componente Principal"
helpers_lines = orig[:nomina_layout_start]

# Main: trim to only needed imports + NominaLayout section
main_imports = (
    "import { useState, useEffect } from 'react';\n"
    "import { Outlet, useNavigate, useLocation } from 'react-router-dom';\n"
    "import { cn } from '@/lib/utils';\n"
    "import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';\n"
    "import {\n"
    "  Sidebar,\n"
    "  LayoutHeader,\n"
    "  MENU_ITEMS,\n"
    "  SIDEBAR_WIDTH_KEY,\n"
    "  SIDEBAR_COLLAPSED_KEY,\n"
    "} from './NominaLayoutHelpers';\n"
    "import type { Vigencia } from './NominaLayoutHelpers';\n"
    "\n"
)
main_body = "".join(orig[nomina_layout_start:])

helpers_content = "".join(helpers_lines)
main_content = main_imports + main_body

dest_helpers.write_text(helpers_content, encoding="utf-8")
src.write_text(main_content, encoding="utf-8")

print(f"Helpers: {len(helpers_content.splitlines())} lines")
print(f"Main:    {len(main_content.splitlines())} lines")