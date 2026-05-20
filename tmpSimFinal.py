import subprocess, pathlib

helpers_path = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\SimuladorHelpers.tsx")
main_path = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\SimuladorProyeccionPage.tsx")

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/SimuladorProyeccionPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
orig = result.stdout.splitlines(keepends=True)

split_idx = 93  # confirmed: const SimuladorProyeccionPage starts here

helpers_imports = (
    "import React from 'react';\n"
    "import { TrendingUp, TrendingDown } from 'lucide-react';\n"
    "import type { NivelRiesgoARL } from '../types/aportes.types';\n"
    "\n"
)
helpers_body = "".join(orig[26:split_idx])
helpers_exports = (
    "\nexport { fmt, parseSalario, formatInput, DeltaBadge, CONCEPTOS_LABELS, NIVELES_ARL, nextId, FILA_VACIA };\n"
    "export type { EmpleadoFila, Config };\n"
)
helpers_content = helpers_imports + helpers_body + helpers_exports

new_main_imports = (
    "import React, { useState, useMemo, useId } from 'react';\n"
    "import {\n"
    "  Plus, Trash2, RotateCcw,\n"
    "  Calculator, Users, Info, ChevronDown, ChevronUp,\n"
    "} from 'lucide-react';\n"
    "import { Button } from '@/components/ui/button';\n"
    "import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';\n"
    "import { Input } from '@/components/ui/input';\n"
    "import { Label } from '@/components/ui/label';\n"
    "import { Badge } from '@/components/ui/badge';\n"
    "import {\n"
    "  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,\n"
    "} from '@/components/ui/select';\n"
    "import {\n"
    "  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,\n"
    "} from '@/components/ui/table';\n"
    "import {\n"
    "  Tooltip, TooltipContent, TooltipProvider, TooltipTrigger,\n"
    "} from '@/components/ui/tooltip';\n"
    "import { Switch } from '@/components/ui/switch';\n"
    "import { Separator } from '@/components/ui/separator';\n"
    "import { liquidarEmpleado, calcularTotalesConsolidados } from '../services/calculoAportesService';\n"
    "import type { NivelRiesgoARL } from '../types/aportes.types';\n"
    "import {\n"
    "  fmt, parseSalario, formatInput, DeltaBadge,\n"
    "  CONCEPTOS_LABELS, NIVELES_ARL, nextId, FILA_VACIA,\n"
    "} from './SimuladorHelpers';\n"
    "import type { EmpleadoFila, Config } from './SimuladorHelpers';\n"
    "\n"
)

main_body = "".join(orig[split_idx:])
main_content = new_main_imports + main_body

helpers_path.write_text(helpers_content, encoding='utf-8')
main_path.write_text(main_content, encoding='utf-8')

print(f"Helpers: {len(helpers_content.splitlines())} lines")
print(f"Main:    {len(main_content.splitlines())} lines")