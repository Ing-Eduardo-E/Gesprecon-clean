import pathlib

src = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages\SimuladorProyeccionPage.tsx")
dest_helpers = src.parent / "SimuladorHelpers.tsx"

orig = src.read_text(encoding="utf-8").splitlines(keepends=True)
print(f"Total: {len(orig)} lines")

# Find the split point "const SimuladorProyeccionPage"
split_idx = None
for i, line in enumerate(orig):
    if "const SimuladorProyeccionPage: React.FC" in line:
        split_idx = i
        print(f"Main component at 0-idx={i}, line {i+1}")
        break

# Helpers file:
# - Needs its own imports for React, TrendingUp, TrendingDown, NivelRiesgoARL
# - Contains types + utilities from lines 26-split_idx
helpers_imports = (
    "import React from 'react';\n"
    "import { TrendingUp, TrendingDown } from 'lucide-react';\n"
    "import type { NivelRiesgoARL } from '../types/aportes.types';\n"
    "\n"
)
# Body = everything from line 27 (0-indexed 26) to split_idx
helpers_body = "".join(orig[26:split_idx])
helpers_content = helpers_imports + helpers_body + "\nexport { fmt, parseSalario, formatInput, DeltaBadge, CONCEPTOS_LABELS, NIVELES_ARL, nextId, FILA_VACIA };\nexport type { EmpleadoFila, Config };\n"

# Main file:
# Replace the old imports (1-26) + helpers block with new imports pointing to helpers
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

dest_helpers.write_text(helpers_content, encoding="utf-8")
src.write_text(main_content, encoding="utf-8")

print(f"Helpers: {len(helpers_content.splitlines())} lines")
print(f"Main:    {len(main_content.splitlines())} lines")