import subprocess, re, os

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/ConfiguracionRubrosPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Git: {len(lines)} lines")

PAGES = r'I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages'

def add_export(txt):
    txt = re.sub(r'^(interface )', r'export \1', txt, flags=re.MULTILINE)
    txt = re.sub(r'^(const )', r'export \1', txt, flags=re.MULTILINE)
    txt = re.sub(r'^(type )', r'export \1', txt, flags=re.MULTILINE)
    txt = re.sub(r'^(function )', r'export function ', txt, flags=re.MULTILINE)
    return txt

# ─── ARCHIVO 1: ConfiguracionRubrosTypes.ts (lines 20-61) ───────────────────
types_body = add_export("".join(lines[20:62]))
types_file = "// Auto-extracted types from ConfiguracionRubrosPage\n\n" + types_body
with open(os.path.join(PAGES, 'ConfiguracionRubrosTypes.ts'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(types_file)
print(f"Types file: {len(types_file.splitlines())} lines")

# ─── ARCHIVO 2: ConfiguracionRubrosHelpers.tsx (lines 62-570) ───────────────
helpers_imports = """import React from 'react';
import {
  Save, CheckCircle, AlertCircle, Users, TrendingUp, Shield, HeartPulse,
  Layers, ArrowRight, FileCheck, FilePlus, RefreshCw, ChevronRight,
  Clock, Briefcase, Grid3X3,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import type { ConfiguracionRubro, RubroOption, GrupoInfo } from './ConfiguracionRubrosTypes';
import { CC_OPTIONS, makeKey } from './ConfiguracionRubrosTypes';

"""
helpers_body = add_export("".join(lines[62:571]))
helpers_file = helpers_imports + helpers_body
with open(os.path.join(PAGES, 'ConfiguracionRubrosHelpers.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(helpers_file)
print(f"Helpers file: {len(helpers_file.splitlines())} lines")

# ─── ARCHIVO 3: ConfiguracionRubrosPage.tsx (updated) ───────────────────────
# Main component uses: from Types -> CC_OPTIONS, makeKey, ConfiguracionRubro, RubroOption
# Main component uses: from Helpers -> SECCIONES, TODOS_LOS_GRUPOS, ProgressBar, FlujoDiagrama, SeccionCard, EICEGrid
new_imports = """import React, { useState, useEffect, useCallback } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Save, CheckCircle, AlertCircle, Users, Clock, RefreshCw, Grid3X3 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import api from '@/services/api';
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition';
import { useAuth } from '@/modules/autenticacion/hooks/useAuth';
import type { ConfiguracionRubro, RubroOption } from './ConfiguracionRubrosTypes';
import { CC_OPTIONS, makeKey } from './ConfiguracionRubrosTypes';
import { SECCIONES, TODOS_LOS_GRUPOS, ProgressBar, FlujoDiagrama, SeccionCard, EICEGrid } from './ConfiguracionRubrosHelpers';

"""
main_component = "".join(lines[571:])
main_file = new_imports + main_component
with open(os.path.join(PAGES, 'ConfiguracionRubrosPage.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(main_file)
print(f"Main file: {len(main_file.splitlines())} lines")
print("Done!")
