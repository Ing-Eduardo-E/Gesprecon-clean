import subprocess, os

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/EmpleadoDetail.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Total: {len(lines)} lines")

COMPS = r'I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\components'

# ─── EmpleadoDetailHelpers.tsx ───────────────────────────────────────────────
helpers_imports = """import React from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Tabs, TabsContent } from '@/components/ui/tabs'
import { User, DollarSign, Edit, Plus, Phone, GraduationCap, Mail, MapPin, Briefcase, Calendar, Users } from 'lucide-react'
import type { Empleado, Novedad, Contrato } from '../types'
import { gespreconTheme } from '@/lib/theme'

const formatearMoneda = (valor: number) =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 0 }).format(valor)

const formatearFecha = (fecha: string) =>
  new Date(fecha).toLocaleDateString('es-CO', { year: 'numeric', month: 'long', day: 'numeric' })

// ─── Tabs ─────────────────────────────────────────────────────────────────────
export function InformacionPersonalTab({ empleado }: { empleado: Empleado }) {
  return (
"""

# informacion tab: lines 395-477
info_personal = "".join(lines[395:478])

helpers_info_personal = helpers_imports + info_personal + "  )\n}\n\n"

# laboral tab: lines 479-594
labor_header = """export function InformacionLaboralTab({ empleado, contratos }: { empleado: Empleado; contratos: Contrato[] }) {
  return (
"""
info_laboral = "".join(lines[479:595])
helpers_laboral = labor_header + info_laboral + "  )\n}\n\n"

# novedades tab: lines 596-665
novedades_header = """export function NovedadesTab({ novedades, tiposNovedad, onAddNovedad }: {
  novedades: Novedad[];
  tiposNovedad: { value: string; label: string }[];
  onAddNovedad: () => void;
}) {
  return (
"""
novedades_jsx = "".join(lines[596:666])
# Replace setShowNovedadModal(true) with onAddNovedad()
novedades_jsx = novedades_jsx.replace("setShowNovedadModal(true)", "onAddNovedad()")
helpers_novedades = novedades_header + novedades_jsx + "  )\n}\n\n"

# contratos tab: lines 667-734
contratos_header = """export function ContratosTab({ contratos, tiposContrato }: {
  contratos: Contrato[];
  tiposContrato: { value: string; label: string }[];
}) {
  return (
"""
contratos_jsx = "".join(lines[667:735])
helpers_contratos = contratos_header + contratos_jsx + "  )\n}\n\n"

# editarModal: lines 735-803
editar_header = """// ─── Modales ─────────────────────────────────────────────────────────────────
export function EditarEmpleadoModal({ open, onClose, empleado, editForm, setEditForm, tiposContrato, onSave }: {
  open: boolean; onClose: () => void; empleado: Empleado;
  editForm: Partial<Empleado>; setEditForm: React.Dispatch<React.SetStateAction<Partial<Empleado>>>;
  tiposContrato: { value: string; label: string }[]; onSave: () => void;
}) {
  return (
"""
editar_jsx = "".join(lines[735:804])
# Replace state refs with props
editar_jsx = editar_jsx.replace("showEditModal", "open").replace("setShowEditModal", "onClose_")
editar_jsx = editar_jsx.replace("onClose_(false)", "onClose()").replace("onClose_(true)", "onClose()")
editar_jsx = editar_jsx.replace("guardarCambios()", "onSave()")
helpers_editar = editar_header + editar_jsx + "  )\n}\n\n"

# agregarNovedadModal: lines 804-875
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
novedad_modal_jsx = novedad_modal_jsx.replace("setShowNovedadModal", "(_: boolean) => onClose()")
novedad_modal_jsx = novedad_modal_jsx.replace("agregarNovedad()", "onSave()")
novedad_modal_jsx = novedad_modal_jsx.replace("empleado.nombre", "empleadoNombre")
helpers_novedad_modal = novedad_modal_header + novedad_modal_jsx + "  )\n}\n"

helpers_content = (helpers_info_personal + helpers_laboral + helpers_novedades + 
                   helpers_contratos + helpers_editar + helpers_novedad_modal)

with open(os.path.join(COMPS, 'EmpleadoDetailHelpers.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(helpers_content)
print(f"Helpers file: {len(helpers_content.splitlines())} lines")

# ─── Update EmpleadoDetail.tsx ───────────────────────────────────────────────
new_import = "import { InformacionPersonalTab, InformacionLaboralTab, NovedadesTab, ContratosTab, EditarEmpleadoModal, AgregarNovedadModal } from './EmpleadoDetailHelpers'\n"

# Keep: lines 0-344 (imports + component body up to return)
# Lines 326-337: early returns (loading + empty) 
# Lines 344: blank before main return
original_body = "".join(lines[0:345])

# New main JSX: header card (345-383) + tabs wrapper + component calls + convertir modal + closing
# Lines 345-383: header card (first Card in JSX)
header_card = "".join(lines[345:384])

# Tabs header (386-393: Tabs + TabsList with 4 triggers)
tabs_header = "".join(lines[386:394])

new_tabs_jsx = """      <InformacionPersonalTab empleado={empleado} />
      <InformacionLaboralTab empleado={empleado} contratos={contratos} />
      <NovedadesTab novedades={novedades} tiposNovedad={tiposNovedad} onAddNovedad={() => setShowNovedadModal(true)} />
      <ContratosTab contratos={contratos} tiposContrato={tiposContrato} />
    </Tabs>

"""

# Modals (EditarModal + NovedadModal component calls + ConvertirModal inline)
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

# ConvertirModal (lines 876-908) kept inline
convertir_modal = "".join(lines[876:909])
# Closing: lines 908-910  
closing = "".join(lines[909:911])

main_content = (original_body + new_import + "\n" + 
               header_card + "\n" + 
               tabs_header + new_tabs_jsx +
               modal_calls + convertir_modal + closing)

with open(os.path.join(COMPS, 'EmpleadoDetail.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(main_content)
print(f"Main file: {len(main_content.splitlines())} lines")
print("Done!")
