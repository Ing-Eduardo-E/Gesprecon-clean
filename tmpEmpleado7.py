import subprocess, os

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/EmpleadoDetail.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)

COMPS = r'I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\components'

# ─── 1. EmpleadoDetailTabs.tsx (tabs only) ────────────────────────────────────
tabs_imports = """import React from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { TabsContent } from '@/components/ui/tabs'
import { Button } from '@/components/ui/button'
import { Plus, Phone, GraduationCap, Mail, MapPin, Briefcase } from 'lucide-react'
import type { Empleado, Novedad, Contrato } from '../types'

export const formatearMoneda = (valor: number) =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 0 }).format(valor)

export const formatearFecha = (fecha: string) =>
  new Date(fecha).toLocaleDateString('es-CO', { year: 'numeric', month: 'long', day: 'numeric' })

export function InformacionPersonalTab({ empleado }: { empleado: Empleado }) {
  return (
"""
info_personal = "".join(lines[395:478])
tabs_p1 = tabs_imports + info_personal + "  )\n}\n\n"

labor_header = """export function InformacionLaboralTab({ empleado, contratos }: { empleado: Empleado; contratos: Contrato[] }) {
  return (
"""
info_laboral = "".join(lines[479:595])
tabs_p2 = labor_header + info_laboral + "  )\n}\n\n"

novedades_header = """export function NovedadesTab({ novedades, tiposNovedad, onAddNovedad }: {
  novedades: Novedad[];
  tiposNovedad: { value: string; label: string }[];
  onAddNovedad: () => void;
}) {
  return (
"""
novedades_jsx = "".join(lines[596:666]).replace("setShowNovedadModal(true)", "onAddNovedad()")
tabs_p3 = novedades_header + novedades_jsx + "  )\n}\n\n"

contratos_header = """export function ContratosTab({ contratos, tiposContrato }: {
  contratos: Contrato[];
  tiposContrato: { value: string; label: string }[];
}) {
  return (
"""
contratos_jsx = "".join(lines[667:735])
tabs_p4 = contratos_header + contratos_jsx + "  )\n}\n"

tabs_content = tabs_p1 + tabs_p2 + tabs_p3 + tabs_p4
with open(os.path.join(COMPS, 'EmpleadoDetailTabs.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(tabs_content)
print(f"Tabs file: {len(tabs_content.splitlines())} lines")

# ─── 2. EmpleadoDetailModals.tsx (modals only) ───────────────────────────────
modals_imports = """import React from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import type { Empleado, Novedad } from '../types'

export function EditarEmpleadoModal({ open, onClose, empleado, editForm, setEditForm, tiposContrato, onSave }: {
  open: boolean; onClose: () => void; empleado: Empleado;
  editForm: Partial<Empleado>; setEditForm: React.Dispatch<React.SetStateAction<Partial<Empleado>>>;
  tiposContrato: { value: string; label: string }[]; onSave: () => void;
}) {
  return (
"""
editar_jsx = "".join(lines[735:804])
editar_jsx = editar_jsx.replace("showEditModal", "open")
editar_jsx = editar_jsx.replace("setShowEditModal(false)", "onClose()")
editar_jsx = editar_jsx.replace("guardarCambios()", "onSave()")
modals_p1 = modals_imports + editar_jsx + "  )\n}\n\n"

novedad_modal_header = """export function AgregarNovedadModal({ open, onClose, empleadoNombre, tiposNovedad, novedadForm, setNovedadForm, onSave }: {
  open: boolean; onClose: () => void; empleadoNombre: string;
  tiposNovedad: { value: string; label: string }[];
  novedadForm: Partial<Novedad>; setNovedadForm: React.Dispatch<React.SetStateAction<Partial<Novedad>>>;
  onSave: () => void;
}) {
  return (
"""
novedad_modal_jsx = "".join(lines[804:876])
novedad_modal_jsx = novedad_modal_jsx.replace("showNovedadModal", "open")
novedad_modal_jsx = novedad_modal_jsx.replace("setShowNovedadModal(false)", "onClose()")
novedad_modal_jsx = novedad_modal_jsx.replace("setShowNovedadModal(true)", "_ => onClose()")
novedad_modal_jsx = novedad_modal_jsx.replace("agregarNovedad()", "onSave()")
novedad_modal_jsx = novedad_modal_jsx.replace("empleado.nombre", "empleadoNombre")
modals_p2 = novedad_modal_header + novedad_modal_jsx + "  )\n}\n"

modals_content = modals_p1 + modals_p2
with open(os.path.join(COMPS, 'EmpleadoDetailModals.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(modals_content)
print(f"Modals file: {len(modals_content.splitlines())} lines")

# ─── 3. Update EmpleadoDetail.tsx ────────────────────────────────────────────
new_imports = """import { InformacionPersonalTab, InformacionLaboralTab, NovedadesTab, ContratosTab, formatearMoneda, formatearFecha } from './EmpleadoDetailTabs'
import { EditarEmpleadoModal, AgregarNovedadModal } from './EmpleadoDetailModals'
"""

original_body = "".join(lines[0:345])
header_card = "".join(lines[345:384])
tabs_header = "".join(lines[386:394])

new_tabs_jsx = """      <InformacionPersonalTab empleado={empleado} />
      <InformacionLaboralTab empleado={empleado} contratos={contratos} />
      <NovedadesTab novedades={novedades} tiposNovedad={tiposNovedad} onAddNovedad={() => setShowNovedadModal(true)} />
      <ContratosTab contratos={contratos} tiposContrato={tiposContrato} />
    </Tabs>

"""
modal_calls = """    <EditarEmpleadoModal
      open={showEditModal}
      onClose={() => setShowEditModal(false)}
      empleado={empleado}
      editForm={editForm}
      setEditForm={setEditForm}
      tiposContrato={tiposContrato}
      onSave={guardarCambios}
    />

    <AgregarNovedadModal
      open={showNovedadModal}
      onClose={() => setShowNovedadModal(false)}
      empleadoNombre={`${empleado.nombre} ${empleado.apellido}`}
      tiposNovedad={tiposNovedad}
      novedadForm={novedadForm}
      setNovedadForm={setNovedadForm}
      onSave={agregarNovedad}
    />

"""
convertir_modal = "".join(lines[876:909])
closing = "".join(lines[909:911])

main_content = (original_body + new_imports + "\n" + 
               header_card + "\n" + 
               tabs_header + new_tabs_jsx +
               modal_calls + convertir_modal + closing)

with open(os.path.join(COMPS, 'EmpleadoDetail.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(main_content)
print(f"Main file: {len(main_content.splitlines())} lines")

# Also delete old EmpleadoDetailHelpers.tsx if it exists
old_helpers = os.path.join(COMPS, 'EmpleadoDetailHelpers.tsx')
if os.path.exists(old_helpers):
    os.remove(old_helpers)
    print("Removed old EmpleadoDetailHelpers.tsx")
    
print("Done!")
