import pathlib, re, subprocess

BASE = pathlib.Path(r"I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages")
SRC  = BASE / "NovedadPage.tsx"
HLP  = BASE / "NovedadHelpers.tsx"

result = subprocess.run(
    ["git", "show", "HEAD:frontend/src/modules/nomina/pages/NovedadPage.tsx"],
    cwd=r"I:\Proyectos2025\Gesprecon",
    capture_output=True, text=True, encoding="utf-8"
)
lines = result.stdout.splitlines(keepends=True)

tipos_start=46; comp_start=74; form_if=237; list_return=487

# ─── HELPERS FILE ────────────────────────────────────────────────────────────
HLP_HEADER = """\
import React from 'react';
import { UseFormReturn } from 'react-hook-form';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Form, FormControl, FormField, FormItem, FormLabel, FormMessage,
} from '@/components/ui/form';
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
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

# Constants: tipos_start to comp_start (lines 46-73)
const_text = "".join(lines[tipos_start:comp_start])
const_text = const_text.replace("const TIPOS_NOVEDAD", "export const TIPOS_NOVEDAD")
const_text = const_text.replace("const baseNovedadSchema", "export const baseNovedadSchema")

# Form JSX: lines form_if+1 to list_return (form return + closing brace of if)
form_block = "".join(lines[form_if+1:list_return])

# Replace state setters in onClick handlers
form_block = re.sub(
    r'setShowForm\(false\);\s+setSelectedNovedad\(null\);\s+form\.reset\(\);',
    'onClose();',
    form_block
)
form_block = form_block.replace("form.handleSubmit(handleSubmit)", "form.handleSubmit(onSubmit)")
form_block = form_block.replace("novedadMutation.isPending", "isPending")

FORM_COMPONENT = """\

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

helpers_content = HLP_HEADER + const_text + FORM_COMPONENT + form_block
HLP.write_text(helpers_content, encoding="utf-8")
print(f"Helpers: {helpers_content.count(chr(10))} lines")

# ─── MAIN FILE ──────────────────────────────────────────────────────────────
# Imports: lines 0..tipos_start, remove "import * as z from 'zod';"
orig_imports = "".join(lines[0:tipos_start])
orig_imports = orig_imports.replace("import * as z from 'zod';\n", "")

HELPERS_IMPORT = """import {
  TIPOS_NOVEDAD,
  baseNovedadSchema,
  NovedadFormCard,
} from './NovedadHelpers';

"""

# Component setup: lines comp_start..form_if
setup = "".join(lines[comp_start:form_if])

# New form call (replaces ~250 lines)
FORM_CALL = """\
  // Si está mostrando el formulario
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

# Vue principal + export default
list_view = "".join(lines[list_return:])

main_content = orig_imports + HELPERS_IMPORT + setup + FORM_CALL + list_view
SRC.write_text(main_content, encoding="utf-8")
print(f"Main: {main_content.count(chr(10))} lines")
