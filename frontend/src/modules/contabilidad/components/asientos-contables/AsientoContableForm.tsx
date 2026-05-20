/**
 * Formulario para crear/editar asientos contables (Comprobantes)
 */

import React from 'react'
import { useForm, Controller } from 'react-hook-form'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Label } from '@/components/ui/label'
import {
  Save,
  X,
  Plus,
  Trash2,
  AlertCircle
} from 'lucide-react'
import { getTodayISO } from '@/utils/dateUtils'
import { cn } from '@/lib/utils'
import { SelectorCuentaContable } from '../SelectorCuentaContable'
import { SelectorCentroCosto } from '../SelectorCentroCosto'
import { SelectorBeneficiario } from '@/modules/beneficiarios/components/SelectorBeneficiario'
import type { PlanCuentas } from '@/modules/contabilidad/types/plan-cuentas.types'
import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'
import type { CentroCosto } from '@/modules/contabilidad/types/contabilidad.types'

interface DetalleAsientoForm {
  id: string
  cuenta: PlanCuentas | null
  tercero: Beneficiario | null
  centro_costo: CentroCosto | null
  debito: number
  credito: number
  detalle: string
}

interface ComprobanteForm {
  id?: string
  numero: string
  fecha: string
  tipo_codigo: string
  concepto: string
  asientos: DetalleAsientoForm[]
}

interface TipoComprobanteOption {
  codigo: string
  nombre: string
}

interface AsientoContableFormProps {
  initialData?: ComprobanteForm & { tipo_detalle?: { codigo: string } }
  tiposComprobante: TipoComprobanteOption[]
  onSubmit: (data: ComprobanteForm) => void
  onCancel: () => void
  loading?: boolean
  soloLectura?: boolean
  className?: string
}

const AsientoContableForm: React.FC<AsientoContableFormProps> = ({
  initialData,
  tiposComprobante,
  onSubmit,
  onCancel,
  loading = false,
  soloLectura = false,
  className
}) => {
  const {
    control,
    handleSubmit,
    setValue,
    watch
  } = useForm<ComprobanteForm>({
    defaultValues: initialData ? {
      ...initialData,
      tipo_codigo: initialData.tipo_detalle?.codigo || '',
      asientos: initialData.asientos || []
    } : {
      numero: '',
      fecha: getTodayISO(),
      tipo_codigo: '',
      concepto: '',
      asientos: []
    }
  })

  const asientos = watch('asientos') || []

  // Calcular totales
  const totalDebito = asientos.reduce((sum, item) => sum + (Number(item.debito) || 0), 0)
  const totalCredito = asientos.reduce((sum, item) => sum + (Number(item.credito) || 0), 0)
  const diferencia = Math.abs(totalDebito - totalCredito)
  const estaBalanceado = diferencia < 0.01 && asientos.length > 0

  const agregarFila = () => {
    const nuevaFila: DetalleAsientoForm = {
      id: Math.random().toString(36).substr(2, 9),
      cuenta: null,
      tercero: null,
      centro_costo: null,
      debito: 0,
      credito: 0,
      detalle: watch('concepto') || ''
    }
    setValue('asientos', [...asientos, nuevaFila])
  }

  const eliminarFila = (index: number) => {
    const nuevosAsientos = [...asientos]
    nuevosAsientos.splice(index, 1)
    setValue('asientos', nuevosAsientos)
  }

  const actualizarFila = (index: number, campo: keyof DetalleAsientoForm, valor: DetalleAsientoForm[keyof DetalleAsientoForm]) => {
    const nuevosAsientos = [...asientos]
    nuevosAsientos[index] = { ...nuevosAsientos[index], [campo]: valor }

    // Si se pone debito > 0, limpiar credito y viceversa
    if (campo === 'debito' && valor > 0) nuevosAsientos[index].credito = 0
    if (campo === 'credito' && valor > 0) nuevosAsientos[index].debito = 0

    setValue('asientos', nuevosAsientos)
  }

  const handleFormSubmit = (data: ComprobanteForm) => {
    // Mapear para el backend
    const payload = {
      ...data,
      asientos: data.asientos.map(a => ({
        cuenta: a.cuenta?.id, // Enviar ID para el backend
        tercero: a.tercero?.id,
        centro_costo: a.centro_costo?.id,
        debito: a.debito,
        credito: a.credito,
        detalle: a.detalle
      }))
    }
    onSubmit(payload)
  }

  return (
    <Card className={cn('w-full bg-pres-bg', className)}>
      <CardHeader className="bg-slate-50 border-b">
        <div className="flex items-center justify-between">
          <CardTitle className="text-xl font-bold text-slate-800">
            {initialData ? 'Editar Comprobante' : 'Nuevo Comprobante Manual'}
          </CardTitle>
          <Button variant="ghost" size="sm" onClick={onCancel}>
            <X className="h-5 w-5" />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-6">
        <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-6">
          {/* Cabecera del Comprobante */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 bg-slate-50 p-4 rounded-lg border">
            <div className="space-y-2">
              <Label>Tipo de Comprobante</Label>
              <Controller
                name="tipo_codigo"
                control={control}
                rules={{ required: 'Obligatorio' }}
                render={({ field }) => (
                  <Select onValueChange={field.onChange} value={field.value} disabled={soloLectura}>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione..." />
                    </SelectTrigger>
                    <SelectContent>
                      {tiposComprobante.map(t => (
                        <SelectItem key={t.codigo} value={t.codigo}>
                          {t.codigo} - {t.nombre}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
            </div>

            <div className="space-y-2">
              <Label>Número</Label>
              <Controller
                name="numero"
                control={control}
                render={({ field }) => (
                  <Input {...field} placeholder="Automático si vacío" disabled={soloLectura} />
                )}
              />
            </div>

            <div className="space-y-2">
              <Label>Fecha</Label>
              <Controller
                name="fecha"
                control={control}
                render={({ field }) => (
                  <Input {...field} type="date" disabled={soloLectura} />
                )}
              />
            </div>

            <div className="md:col-span-4 space-y-2 mt-2">
              <Label>Concepto Global</Label>
              <Controller
                name="concepto"
                control={control}
                rules={{ required: 'Obligatorio' }}
                render={({ field }) => (
                  <Textarea {...field} placeholder="Escriba el concepto general del movimiento..." rows={2} disabled={soloLectura} />
                )}
              />
            </div>
          </div>

          {/* Detalles de Asientos */}
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold flex items-center gap-2">
                Movimientos Contables
                <Badge variant="secondary" className="ml-2">
                  {asientos.length} filas
                </Badge>
              </h3>
              <Button type="button" size="sm" onClick={agregarFila} className="bg-blue-600 hover:bg-blue-700" disabled={soloLectura}>
                <Plus className="h-4 w-4 mr-1" /> Agregar Fila
              </Button>
            </div>

            <div className="border rounded-xl overflow-hidden shadow-sm overflow-x-auto">
              <table className="w-full border-collapse">
                <thead className="bg-slate-100 border-b">
                  <tr className="text-xs font-bold text-slate-600 uppercase">
                    <th className="px-4 py-3 text-left w-[250px]">Cuenta Contable</th>
                    <th className="px-4 py-3 text-left w-[200px]">Tercero</th>
                    <th className="px-4 py-3 text-left w-[180px]">Centro Costo</th>
                    <th className="px-4 py-3 text-left min-w-[200px]">Detalle Movimiento</th>
                    <th className="px-4 py-3 text-right w-[150px]">Débito</th>
                    <th className="px-4 py-3 text-right w-[150px]">Crédito</th>
                    <th className="px-4 py-3 text-center w-[50px]"></th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {asientos.map((item, index) => (
                    <tr key={item.id} className="hover:bg-slate-50 transition-colors">
                      <td className="px-2 py-2">
                        <SelectorCuentaContable
                          value={item.cuenta}
                          onChange={(cta) => actualizarFila(index, 'cuenta', cta)}
                          placeholder="Cod/Nombre"
                          disabled={soloLectura}
                        />
                      </td>
                      <td className="px-2 py-2">
                        <SelectorBeneficiario
                          label=""
                          value={item.tercero}
                          onChange={(t) => actualizarFila(index, 'tercero', t)}
                          placeholder="Buscar..."
                          disabled={soloLectura}
                        />
                      </td>
                      <td className="px-2 py-2">
                        <SelectorCentroCosto
                          value={item.centro_costo}
                          onChange={(cc) => actualizarFila(index, 'centro_costo', cc)}
                          placeholder="CC"
                          disabled={soloLectura}
                        />
                      </td>
                      <td className="px-2 py-2">
                        <Input
                          value={item.detalle}
                          onChange={(e) => actualizarFila(index, 'detalle', e.target.value)}
                          className="h-9 text-sm"
                          disabled={soloLectura}
                        />
                      </td>
                      <td className="px-2 py-2">
                        <Input
                          type="number"
                          step="0.01"
                          value={item.debito}
                          onChange={(e) => actualizarFila(index, 'debito', parseFloat(e.target.value))}
                          className="h-9 text-right font-mono"
                          disabled={soloLectura}
                        />
                      </td>
                      <td className="px-2 py-2">
                        <Input
                          type="number"
                          step="0.01"
                          value={item.credito}
                          onChange={(e) => actualizarFila(index, 'credito', parseFloat(e.target.value))}
                          className="h-9 text-right font-mono"
                          disabled={soloLectura}
                        />
                      </td>
                      <td className="px-2 py-2 text-center">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => eliminarFila(index)}
                          className="text-red-500 hover:text-red-700 hover:bg-red-50"
                          disabled={soloLectura}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                  {asientos.length === 0 && (
                    <tr>
                      <td colSpan={7} className="py-12 text-center text-slate-400 bg-slate-50/50 italic">
                        No hay movimientos cargados. Use el botón "Agregar Fila" para empezar.
                      </td>
                    </tr>
                  )}
                </tbody>
                <tfoot className="bg-slate-50 font-bold border-t">
                  <tr>
                    <td colSpan={4} className="px-4 py-3 text-right text-slate-600">TOTALES:</td>
                    <td className="px-4 py-3 text-right text-blue-700 font-mono text-base">
                      ${totalDebito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="px-4 py-3 text-right text-red-700 font-mono text-base">
                      ${totalCredito.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                    </td>
                    <td></td>
                  </tr>
                </tfoot>
              </table>
            </div>

            {/* Alertas de Balance */}
            {!estaBalanceado && asientos.length > 0 && (
              <div className="flex items-center gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                <AlertCircle className="h-5 w-5" />
                <span>
                  <strong>El comprobante no está balanceado.</strong> La diferencia es de <strong>${diferencia.toLocaleString('es-CO', { minimumFractionDigits: 2 })}</strong>.
                </span>
              </div>
            )}
            {estaBalanceado && (
              <div className="flex items-center gap-2 p-3 bg-green-50 border border-green-200 rounded-lg text-green-700 text-sm">
                <AlertCircle className="h-5 w-5" />
                <span>¡Perfecto! Débitos y Créditos coinciden.</span>
              </div>
            )}
          </div>

          <div className="flex justify-end gap-3 pt-4 border-t">
            <Button variant="outline" onClick={onCancel} disabled={loading}>
              Cancelar
            </Button>
            <Button type="submit" className="bg-slate-900" disabled={loading || !estaBalanceado}>
              {loading ? 'Guardando...' : (
                <><Save className="h-4 w-4 mr-2" /> Guardar Comprobante</>
              )}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

export default AsientoContableForm
