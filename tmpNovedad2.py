import pathlib, re

BASE = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
SRC  = BASE / "NovedadPage.tsx"
HLP  = BASE / "NovedadHelpers.tsx"

text  = SRC.read_text(encoding="utf-8")
lines = text.splitlines(keepends=True)
print(f"Total: {len(lines)}")

def idx(needle, start=0):
    for i,l in enumerate(lines[start:], start):
        if needle in l: return i
    return -1

form_if    = idx("if (showForm) {")     # 237
list_return = idx("// Vista principal")  # ~488
end_novedad = idx("export default NovedadPage")  # 669
tipos_start = idx("const TIPOS_NOVEDAD =")  # 47
schema_start = idx("const baseNovedadSchema =")  # 63
comp_start   = idx("const NovedadPage:")  # 74
print(f"form_if={form_if}, list_return={list_return}, end={end_novedad}")
print(f"tipos={tipos_start}, schema={schema_start}, comp={comp_start}")

# ─── HELPERS FILE ────────────────────────────────────────────────────────────
# Extract form JSX: lines form_if+1 .. list_return-1 (exclusive)
# The if(showForm) block: line form_if to list_return-2 (which ends with "  }")
# Inside the block: lines form_if+1 = "    return (" ... down to "})" right before "  }"

# Find the return body inside if(showForm): starts at form_if+1
form_return_start = form_if + 1  # "    return ("
# Ends at list_return - 1 (the closing "  }") 
# Actually: lines[form_if+1] = "    return (" and the block ends at list_return-2 which is "  }"
# We want the JSX content between "    return (" and the closing ");" + "  }"

# Let"s extract just the inner content of return (...)
# Find the line with just "    return (" and get everything until "  }"
form_lines = lines[form_return_start:list_return]
# The last few lines of form_lines are:
#   ....
#   "    );"    <- closing of return
#   "  }"       <- closing of if block
# Remove trailing lines (the if-block closing)
form_jsx = "".join(form_lines)

# Replace state setters with onClose()
form_jsx = re.sub(
    r'setShowForm\(false\);\s+setSelectedNovedad\(null\);\s+form\.reset\(\);',
    'onClose();',
    form_jsx
)
# Replace submit handler
form_jsx = form_jsx.replace("form.handleSubmit(handleSubmit)", "form.handleSubmit(onSubmit)")
# Replace isPending
form_jsx = form_jsx.replace("novedadMutation.isPending", "isPending")
# Replace conceptos data reference (it"s passed as prop, stays conceptos)

# Extract constants section (tipos_start to comp_start)
const_lines = "".join(lines[tipos_start:comp_start])
const_lines = const_lines.replace("const TIPOS_NOVEDAD", "export const TIPOS_NOVEDAD")
const_lines = const_lines.replace("const baseNovedadSchema", "export const baseNovedadSchema")
# Also export the type
HLP_HEADER = """\
import React from 'react';
import { UseFormReturn } from 'react-hook-form';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { X as XIcon } from 'lucide-react';
import { EmpleadoSelector } from '../components/EmpleadoSelector';
import { PeriodoSelector } from '../components/PeriodoSelector';
import { Novedad, NovedadFormData } from '../types';
import { gespreconTheme } from '@/lib/theme';
import * as z from 'zod';

"""

FORM_COMP_HEADER = """\

// ─── NovedadFormCard ─────────────────────────────────────────────────────────
interface NovedadFormCardProps {
  form: UseFormReturn<NovedadFormData>;
  selectedNovedad: Novedad | null;
  conceptos: any[];
  tipoNovedad: string;
  isPending: boolean;
  onClose: () => void;
  onSubmit: (data: NovedadFormData) => void;
}

export function NovedadFormCard({
  form,
  selectedNovedad,
  conceptos,
  tipoNovedad: tipoNovedadSeleccionado,
  isPending,
  onClose,
  onSubmit,
}: NovedadFormCardProps) {
"""

helpers_content = HLP_HEADER + const_lines + FORM_COMP_HEADER + form_jsx
HLP.write_text(helpers_content, encoding="utf-8")
print(f"Helpers: {helpers_content.count(chr(10))} lines")

# ─── MAIN FILE ──────────────────────────────────────────────────────────────
# Keep original imports (lines 0-41) but update
# Remove: import * as z from "zod", since schema moves to helpers
# Add: import from helpers

MAIN_IMPORT_ADDITION = """import {
  TIPOS_NOVEDAD,
  baseNovedadSchema,
  NovedadFormCard,
} from './NovedadHelpers';

"""

orig_imports = "".join(lines[0:tipos_start])
# Remove "import * as z from 'zod';" line
orig_imports = orig_imports.replace("import * as z from 'zod';\n", "")

# Component body: lines comp_start to form_if (not inclusive)
setup_lines = "".join(lines[comp_start:form_if])

# New form block (13 lines replacing ~250)
FORM_CALL = """\
  if (showForm) {
    return (
      <NovedadFormCard
        form={form}
        selectedNovedad={selectedNovedad}
        conceptos={conceptos ?? []}
        tipoNovedad={tipoNovedadSeleccionado}
        isPending={novedadMutation.isPending}
        onClose={() => { setShowForm(false); setSelectedNovedad(null); form.reset(); }}
        onSubmit={handleSubmit}
      />
    );
  }

"""

# Rest: list view + export default
list_lines = "".join(lines[list_return:])

main_content = orig_imports + MAIN_IMPORT_ADDITION + setup_lines + FORM_CALL + list_lines
SRC.write_text(main_content, encoding="utf-8")
print(f"Main: {main_content.count(chr(10))} lines")
