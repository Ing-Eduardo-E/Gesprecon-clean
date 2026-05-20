import subprocess, os

result = subprocess.run(
    ['git', 'show', 'HEAD:frontend/src/modules/nomina/components/FlujoLiquidacionNominaModal.tsx'],
    cwd=r'I:\Proyectos2025\Gesprecon', capture_output=True, text=True, encoding='utf-8'
)
lines = result.stdout.splitlines(keepends=True)
print(f"Total: {len(lines)} lines")

COMPS = r'I:\Proyectos2025\Gesprecon\frontend\src\modules\nomina\components'

# ─── View component file ─────────────────────────────────────────────────────
# Contains: types, helpers (354-398), JSX return (400-783)
view_header = """import React from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Progress } from '@/components/ui/progress'
import { Calculator, DollarSign, Users, FileText, CheckCircle, AlertTriangle, TrendingUp, Clock, Settings, Calendar } from 'lucide-react'
import type { FlujoLiquidacionNomina, ResultadoIntegracion } from '../types/integration.types'

export interface EmpleadoLiquidacion {
  id: number
  nombre: string
  identificacion: string
  cargo: string
  salario_basico: number
  calculos?: {
    total_devengado: number
    total_descuentos: number
    neto_pagar: number
  }
}

export type ConfiguracionType = {
  validar_disponibilidad: boolean
  generar_rp: boolean
  generar_op: boolean
  generar_asiento: boolean
  conciliar_contabilidad: boolean
}

export type FormDataType = {
  periodo: { mes: number; año: number; tipo_quincena: 'PRIMERA' | 'SEGUNDA' | 'COMPLETA' }
  empleados: EmpleadoLiquidacion[]
  resumen: {
    total_empleados: number; total_devengado: number; total_descuentos: number
    total_neto: number; total_prestaciones: number; total_parafiscales: number
  }
}

export interface FlujoLiquidacionNominaModalViewProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  configuracion: ConfiguracionType
  setConfiguracion: React.Dispatch<React.SetStateAction<ConfiguracionType>>
  formData: FormDataType
  setFormData: React.Dispatch<React.SetStateAction<FormDataType>>
  liquidacion: FlujoLiquidacionNomina | null
  resultado: ResultadoIntegracion | null
  pasoActual: number
  isSubmitting: boolean
  onIniciarLiquidacion: () => Promise<void>
  onProcesarPaso: (paso: number) => Promise<void>
}

export function FlujoLiquidacionNominaModalView({
  open, onOpenChange, configuracion, setConfiguracion, formData, setFormData,
  liquidacion, resultado, pasoActual, isSubmitting,
  onIniciarLiquidacion: iniciarLiquidacion,
  onProcesarPaso: procesarPaso,
}: FlujoLiquidacionNominaModalViewProps) {
"""

# Extract helpers (lines 354-398) and JSX (lines 400-784)
# Lines 354-353 blank, 354-398 helpers, 399 blank, 400-783 JSX, 784 closing }
helpers_section = "".join(lines[354:399])  # includes meses, tiposQuincena, formatearMoneda, etc.
jsx_section = "".join(lines[400:784])  # the return (...) 
closing = lines[784]  # the } closing the component

view_content = view_header + helpers_section + "\n" + "  return (\n" + "".join(lines[401:784]) + "\n}\n"

# Wait: the original JSX starts with "  return (" at line 400. Let me include line 400 as-is.
# Lines 400 is "  return ("
# Lines 401-783 is the rest of the JSX
# Line 783 is "  )" closing the return
# Line 784 is "}" closing the function
# So I should include 400-784
view_content = view_header + helpers_section + "\n" + "".join(lines[400:785])

with open(os.path.join(COMPS, 'FlujoLiquidacionNominaModalView.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(view_content)
print(f"View file: {len(view_content.splitlines())} git-equiv lines")

# ─── Updated main modal file ─────────────────────────────────────────────────
# Keep: original imports (0-43) + props interface (44-48) + component body (50-353)
# Add: import from view + return statement

new_imports_addition = "import { FlujoLiquidacionNominaModalView } from './FlujoLiquidacionNominaModalView'\nimport type { ConfiguracionType, FormDataType } from './FlujoLiquidacionNominaModalView'\n"

# Original imports/interface: lines 0-48
# Component function: lines 50-353 (state, useEffect, iniciarLiquidacion, procesarPaso)
# Line 354 onward: was helpers + JSX - REPLACE with our return

original_header = "".join(lines[0:44])  # imports + blank + line 43 (import useVigencia)
new_import_block = original_header + new_imports_addition + "\n"

props_interface = "".join(lines[44:50])  # FlujoLiquidacionNominaModalProps + blank

component_body = "".join(lines[50:354])  # component opening + state + handlers (up to formatearMoneda)

# Closing return: pass all props to view component
return_stmt = """
  return (
    <FlujoLiquidacionNominaModalView
      open={open}
      onOpenChange={onOpenChange}
      configuracion={configuracion}
      setConfiguracion={setConfiguracion}
      formData={formData as FormDataType}
      setFormData={setFormData as React.Dispatch<React.SetStateAction<FormDataType>>}
      liquidacion={liquidacion}
      resultado={resultado}
      pasoActual={pasoActual}
      isSubmitting={isSubmitting}
      onIniciarLiquidacion={iniciarLiquidacion}
      onProcesarPaso={procesarPaso}
    />
  )
}
"""

main_content = new_import_block + props_interface + component_body + return_stmt

with open(os.path.join(COMPS, 'FlujoLiquidacionNominaModal.tsx'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(main_content)
print(f"Main file: {len(main_content.splitlines())} git-equiv lines")
print("Done!")
