import subprocess, os, re

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/pages/PeriodoNominaPage.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Total: {len(lines)} lines")

PAGES = r'I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\pages'

# Original imports (lines 0-61)
original_imports = "".join(lines[0:62])

# ─── 1. PeriodoNominaDetalleView.tsx ─────────────────────────────────────────
# Contains: The if(selectedPeriodo) return content (lines 339-596)
# The JSX is INSIDE the if block, lines 339-596 (the `return (` is at 339, `);\n  }` at 596-597)
# Detail view JSX: lines 340-595 (content between return( and );)

detalle_header = """import React from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import { Calculator, CheckCircle, Lock, Download, Unlock, AlertTriangle, Users, DollarSign, TrendingUp } from 'lucide-react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import type { PeriodoNomina, DetalleNomina } from '../types';
import { gespreconTheme } from '@/lib/theme';
import { FechaExpedicionModal } from '../components/FechaExpedicionModal';

export interface PeriodoNominaDetalleViewProps {
  selectedPeriodo: PeriodoNomina;
  onVolver: () => void;
  detalles: DetalleNomina[] | undefined;
  isPending: boolean;
  presupuestalWarnings: string[];
  handleAction: (type: 'calcular' | 'aprobar' | 'cerrar' | 'reabrir') => void;
  actionType: 'calcular' | 'aprobar' | 'cerrar' | 'reabrir' | null;
  showActionDialog: boolean;
  setShowActionDialog: (open: boolean) => void;
  actionError: string | null;
  confirmAction: () => void;
  showFechaExpedicionModal: boolean;
  setShowFechaExpedicionModal: (open: boolean) => void;
  handleFechaExpedicionConfirm: (fecha: string) => void;
  documentosExistentes: Record<string, any>;
  motivoRequiere: string;
  esRequeridoModal: boolean;
  vigenciaAnio: number;
  actionMutationIsPending: boolean;
  getEstadoBadge: (estado: string) => React.ReactNode;
  formatCurrency: (value: number) => string;
  formatDate: (date: string) => string;
}

export function PeriodoNominaDetalleView({
  selectedPeriodo, onVolver, detalles, isPending, presupuestalWarnings,
  handleAction, actionType, showActionDialog, setShowActionDialog,
  actionError, confirmAction, showFechaExpedicionModal, setShowFechaExpedicionModal,
  handleFechaExpedicionConfirm, documentosExistentes, motivoRequiere, esRequeridoModal,
  vigenciaAnio, actionMutationIsPending: actionMutationIsPending,
  getEstadoBadge, formatCurrency, formatDate,
}: PeriodoNominaDetalleViewProps) {
  return (
"""

# Lines 339-595: the JSX content (inside `return (` at 339, ends before `);  }` at 596-597)
# We need the indented content: lines 340-594 (inside the return brackets)
# Actually lines 339 is `    return (\n` and 596 is `    );\n`, 597 is `  }\n`
# The inner JSX is lines 340-595
detalle_jsx = "".join(lines[340:596])
# Replace setSelectedPeriodo(null) with onVolver()
detalle_jsx = detalle_jsx.replace("setSelectedPeriodo(null)", "onVolver()")
# Replace actionMutation.isPending with actionMutationIsPending (in FechaExpedicionModal)
detalle_jsx = detalle_jsx.replace("actionMutation.isPending", "actionMutationIsPending")
detalle_closing = "  );\n}\n"

detalle_content = detalle_header + detalle_jsx + detalle_closing

with open(os.path.join(PAGES, 'PeriodoNominaDetalleView.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(detalle_content)
print(f"Detalle file: {len(detalle_content.splitlines())} lines")

# ─── 2. PeriodoNominaListaView.tsx ────────────────────────────────────────────
# Contains: main return content (lines 601-912 but we need content of return, not the closing })
# Lines 600 = "  return (" and line 912 ends with "}" of the main list JSX
# Last line of original file = export default (line 913)
# Let's find the actual end of the return to line 912

lista_header = """import React from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible';
import { Plus, Calendar, ChevronDown, FileText, CheckCircle, AlertCircle, Users, DollarSign, TrendingUp } from 'lucide-react';
import type { PeriodoNomina } from '../types';
import { gespreconTheme } from '@/lib/theme';

export type CreateFormType = {
  tipo_periodo: string;
  anio: number;
  mes: number;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_pago: string;
  fecha_expedicion_documentos: string;
  numero_cdp_nomina: string;
  numero_rp_nomina: string;
  numero_op_nomina: string;
};

export interface PeriodoNominaListaViewProps {
  onBack?: () => void;
  periodos: { results: PeriodoNomina[] } | undefined;
  isLoading: boolean;
  onSelectPeriodo: (p: PeriodoNomina) => void;
  showCreateDialog: boolean;
  setShowCreateDialog: (open: boolean) => void;
  createForm: CreateFormType;
  setCreateForm: React.Dispatch<React.SetStateAction<CreateFormType>>;
  isCreating: boolean;
  onCreatePeriodo: () => void;
  retroactivoAbierto: boolean;
  setRetroactivoAbierto: (open: boolean) => void;
  vigenciaAnio: number;
  getEstadoBadge: (estado: string) => React.ReactNode;
  formatCurrency: (value: number) => string;
  formatDate: (date: string) => string;
}

export function PeriodoNominaListaView({
  onBack, periodos, isLoading, onSelectPeriodo, showCreateDialog, setShowCreateDialog,
  createForm, setCreateForm, isCreating, onCreatePeriodo, retroactivoAbierto,
  setRetroactivoAbierto, vigenciaAnio, getEstadoBadge, formatCurrency, formatDate,
}: PeriodoNominaListaViewProps) {
  return (
"""

# Lines 601-912: main return content (inner JSX of the main return statement)
# Line 600: "  return (" and line 912: "  );" closing of the main return
# So lines 601-911 are the content, line 912 is "  );"
# Actually let's find the last "  );" or "  )" in the file
# From the structure: 913 is "export default PeriodoNominaPage;"
# Let's use lines 601 to 912 (inclusive)
lista_jsx = "".join(lines[601:913])
# Replace setSelectedPeriodo(period) with onSelectPeriodo(period)
lista_jsx = lista_jsx.replace("setSelectedPeriodo(periodo)", "onSelectPeriodo(periodo)")
lista_jsx = lista_jsx.replace("setSelectedPeriodo(p)", "onSelectPeriodo(p)")
# Replace createPeriodoMutation.isPending 
lista_jsx = lista_jsx.replace("createPeriodoMutation.isPending", "isCreating")
# Replace createPeriodoMutation.mutate calls
lista_jsx = lista_jsx.replace("createPeriodoMutation.mutate(createForm)", "onCreatePeriodo()")
lista_closing = "}\n"

lista_content = lista_header + lista_jsx + lista_closing

with open(os.path.join(PAGES, 'PeriodoNominaListaView.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(lista_content)
print(f"Lista file: {len(lista_content.splitlines())} lines")

# ─── 3. Update PeriodoNominaPage.tsx ─────────────────────────────────────────
# Keep lines 0-337 (original imports + state + handlers + helpers)
# Replace lines 338-912 with new conditional returns

new_view_imports = """import { PeriodoNominaDetalleView } from './PeriodoNominaDetalleView';
import { PeriodoNominaListaView } from './PeriodoNominaListaView';
import type { CreateFormType } from './PeriodoNominaListaView';
"""

original_body = "".join(lines[0:338])

new_return = """
  if (selectedPeriodo) {
    return (
      <PeriodoNominaDetalleView
        selectedPeriodo={selectedPeriodo}
        onVolver={() => setSelectedPeriodo(null)}
        detalles={detalles}
        isPending={isPending}
        presupuestalWarnings={presupuestalWarnings}
        handleAction={handleAction}
        actionType={actionType}
        showActionDialog={showActionDialog}
        setShowActionDialog={setShowActionDialog}
        actionError={actionError}
        confirmAction={confirmAction}
        showFechaExpedicionModal={showFechaExpedicionModal}
        setShowFechaExpedicionModal={setShowFechaExpedicionModal}
        handleFechaExpedicionConfirm={handleFechaExpedicionConfirm}
        documentosExistentes={documentosExistentes}
        motivoRequiere={motivoRequiere}
        esRequeridoModal={esRequeridoModal}
        vigenciaAnio={vigenciaAnio}
        actionMutationIsPending={actionMutation.isPending}
        getEstadoBadge={getEstadoBadge}
        formatCurrency={formatCurrency}
        formatDate={formatDate}
      />
    );
  }

  return (
    <PeriodoNominaListaView
      onBack={onBack}
      periodos={periodos}
      isLoading={isLoading}
      onSelectPeriodo={setSelectedPeriodo}
      showCreateDialog={showCreateDialog}
      setShowCreateDialog={setShowCreateDialog}
      createForm={createForm as CreateFormType}
      setCreateForm={setCreateForm as React.Dispatch<React.SetStateAction<CreateFormType>>}
      isCreating={createPeriodoMutation.isPending}
      onCreatePeriodo={() => createPeriodoMutation.mutate(createForm)}
      retroactivoAbierto={retroactivoAbierto}
      setRetroactivoAbierto={setRetroactivoAbierto}
      vigenciaAnio={vigenciaAnio}
      getEstadoBadge={getEstadoBadge}
      formatCurrency={formatCurrency}
      formatDate={formatDate}
    />
  );
}

export default PeriodoNominaPage;
"""

main_content = original_body + new_view_imports + "\n" + new_return

with open(os.path.join(PAGES, 'PeriodoNominaPage.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(main_content)
print(f"Main file: {len(main_content.splitlines())} lines")
print("Done!")
