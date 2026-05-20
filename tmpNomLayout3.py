import subprocess, pathlib

helpers_path = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\components\layout\NominaLayoutHelpers.tsx")
main_path = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\components\layout\NominaLayout.tsx")

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/layout/NominaLayout.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
orig = result.stdout.splitlines(keepends=True)
print(f"Git original: {len(orig)} lines")

# Find split: "// NominaLayout - Componente Principal"
split_idx = None
for i, line in enumerate(orig):
    if '// NominaLayout - Componente Principal' in line:
        split_idx = i
        print(f"Split at 0-idx={i}, line {i+1}: {line.rstrip()}")
        break

# Helpers = everything before the ====== comment above NominaLayout (3 lines before split_idx)
# Look for the separator ========== 2 lines before
helpers_end = split_idx - 2  # before the "// ====...====" + blank line before it
print(f"Helpers end at 0-idx={helpers_end}")

helpers_content = "".join(orig[:helpers_end]) + "\n"
helpers_content += "export { Sidebar, LayoutHeader };\n"
helpers_content += "export { MENU_ITEMS, SIDEBAR_WIDTH_KEY, SIDEBAR_COLLAPSED_KEY };\n"
helpers_content += "export type { MenuItem, Vigencia };\n"

# Main: new imports + NominaLayout section (from split_idx-2 to end, but excluding the ==== comment)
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

# Main body = from the "export function NominaLayout" line onwards
nomina_fn_idx = None
for i in range(split_idx, len(orig)):
    if 'export function NominaLayout(' in orig[i]:
        nomina_fn_idx = i
        break
print(f"NominaLayout function at 0-idx={nomina_fn_idx}")

main_body = "".join(orig[nomina_fn_idx:])
main_content = main_imports + main_body

helpers_path.write_text(helpers_content, encoding='utf-8')
main_path.write_text(main_content, encoding='utf-8')

print(f"Helpers: {len(helpers_content.splitlines())} lines")
print(f"Main:    {len(main_content.splitlines())} lines")