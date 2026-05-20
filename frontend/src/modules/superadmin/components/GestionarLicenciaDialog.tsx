/**
 * GestionarLicenciaDialog.tsx
 * Sistema GESPRECON - SuperAdmin
 *
 * Diálogo para gestionar licencia de empresa
 *
 * Responsabilidades:
 * - Permitir modificar período de licencia
 * - Mostrar preview de fechas
 * - Validar datos antes de enviar
 * - Seguir tema GESPRECON (formComponents)
 */

import { useState, useEffect, useMemo } from 'react'
import { formatISODate, toISODateString, parseISODate } from '@/utils/dateUtils'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription
} from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { FechaHabilPicker } from '@/modules/configuracion'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'
import { Calendar, Save, AlertCircle } from 'lucide-react'
import { formComponents, cn } from '@/lib/theme'
import { useGestionarLicencia } from '../hooks/useGestionarLicencia'
import type { EmpresaConEstadisticas, GestionarLicenciaDTO } from '../types/superadmin.types'

// ============================================================================
// TYPES
// ============================================================================

interface GestionarLicenciaDialogProps {
  /**
   * Si el diálogo está abierto
   */
  open: boolean

  /**
   * Callback al cerrar
   */
  onClose: () => void

  /**
   * Empresa a gestionar
   */
  empresa: EmpresaConEstadisticas | null

  /**
   * Callback al gestionar exitosamente
   */
  onSuccess?: () => void
}

// Períodos predefinidos
const PERIODOS_LICENCIA = [
  { value: '7', label: '7 días (Prueba Semanal)' },
  { value: '30', label: '30 días (Prueba Mensual)' },
  { value: '90', label: '90 días (Trimestral)' },
  { value: '180', label: '180 días (Semestral)' },
  { value: '365', label: '365 días (Anual)' },
  { value: 'custom', label: 'Personalizado' }
] as const

// ============================================================================
// COMPONENTE
// ============================================================================

export function GestionarLicenciaDialog({
  open,
  onClose,
  empresa,
  onSuccess
}: GestionarLicenciaDialogProps) {
  // ---------------------------------------------------------------------------
  // Estado
  // ---------------------------------------------------------------------------

  const [periodoSeleccionado, setPeriodoSeleccionado] = useState<string>('365')
  const [diasPersonalizados, setDiasPersonalizados] = useState<string>('')
  const [fechaInicio, setFechaInicio] = useState<string>('')
  const [motivo, setMotivo] = useState<string>('')
  const [errors, setErrors] = useState<Record<string, string>>({})

  // ---------------------------------------------------------------------------
  // Hook
  // ---------------------------------------------------------------------------

  const { gestionarLicencia, isGestionando, error, clearError } = useGestionarLicencia({
    onSuccess: () => {
      handleClose()
      if (onSuccess) {
        onSuccess()
      }
    }
  })

  // ---------------------------------------------------------------------------
  // Effects
  // ---------------------------------------------------------------------------

  // Reset form cuando se abre el diálogo
  useEffect(() => {
    if (open && empresa) {
      setPeriodoSeleccionado('365')
      setDiasPersonalizados('')
      setFechaInicio('')
      setMotivo('')
      setErrors({})
      clearError()
    }
  }, [open, empresa, clearError])

  // ---------------------------------------------------------------------------
  // Computed
  // ---------------------------------------------------------------------------

  // Calcular días de licencia según selección
  const diasLicencia = useMemo(() => {
    if (periodoSeleccionado === 'custom') {
      return parseInt(diasPersonalizados) || 0
    }
    return parseInt(periodoSeleccionado)
  }, [periodoSeleccionado, diasPersonalizados])

  // Calcular fecha de vencimiento preview
  const fechaVencimientoPreview = useMemo(() => {
    if (diasLicencia <= 0) return null

    const inicio = fechaInicio ? parseISODate(fechaInicio) || new Date() : new Date()
    const vencimiento = new Date(inicio)
    vencimiento.setDate(vencimiento.getDate() + diasLicencia)

    return formatISODate(toISODateString(vencimiento), {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    })
  }, [diasLicencia, fechaInicio])

  // Fecha de inicio formateada
  const fechaInicioFormatted = useMemo(() => {
    if (!fechaInicio) {
      return formatISODate(toISODateString(new Date()), {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
      })
    }

    return formatISODate(fechaInicio, {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    })
  }, [fechaInicio])

  // ---------------------------------------------------------------------------
  // Handlers
  // ---------------------------------------------------------------------------

  /**
   * Validar formulario
   */
  const validateForm = (): boolean => {
    const newErrors: Record<string, string> = {}

    if (periodoSeleccionado === 'custom') {
      if (!diasPersonalizados || parseInt(diasPersonalizados) <= 0) {
        newErrors.diasPersonalizados = 'Debe ingresar un número válido de días'
      }
    }

    if (diasLicencia > 3650) {
      newErrors.diasPersonalizados = 'El período máximo es de 10 años (3650 días)'
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  /**
   * Enviar formulario
   */
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!empresa) return
    if (!validateForm()) return

    const dto: GestionarLicenciaDTO = {
      dias_licencia: diasLicencia,
      ...(fechaInicio && { fecha_inicio: new Date(fechaInicio).toISOString() }),
      ...(motivo.trim() && { motivo: motivo.trim() })
    }

    try {
      await gestionarLicencia(empresa.id, dto)
    } catch {
      // El error ya se maneja en el hook
    }
  }

  /**
   * Cerrar diálogo
   */
  const handleClose = () => {
    if (!isGestionando) {
      onClose()
    }
  }

  /**
   * Cancelar
   */
  const handleCancel = () => {
    if (!isGestionando) {
      handleClose()
    }
  }

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  if (!empresa) return null

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent className={formComponents.dialog.contentMedium}>
        {/* Header */}
        <DialogHeader>
          <DialogTitle className={formComponents.dialog.title}>
            Gestionar Licencia
          </DialogTitle>
          <DialogDescription className={formComponents.dialog.description}>
            Modifica el período de licencia para <strong>{empresa.nombre}</strong>
          </DialogDescription>
        </DialogHeader>

        {/* Error general */}
        {error && (
          <Alert variant="destructive" className={formComponents.alert.error}>
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        {/* Formulario */}
        <form onSubmit={handleSubmit} className={formComponents.form.container}>
          {/* Sección: Información Actual */}
          <div className={formComponents.form.section.highlighted}>
            <h3 className={formComponents.form.section.highlightedTitle}>
              Licencia Actual
            </h3>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-muted-foreground">Estado:</span>
                <span className="ml-2 font-semibold">{empresa.licencia.estado}</span>
              </div>
              <div>
                <span className="text-muted-foreground">Días restantes:</span>
                <span className="ml-2 font-semibold">{empresa.licencia.dias_restantes}</span>
              </div>
              <div>
                <span className="text-muted-foreground">Activación:</span>
                <span className="ml-2 font-semibold">
                  {empresa.licencia.fecha_activacion
                    ? formatISODate(empresa.licencia.fecha_activacion)
                    : 'N/A'}
                </span>
              </div>
              <div>
                <span className="text-muted-foreground">Vencimiento:</span>
                <span className="ml-2 font-semibold">
                  {empresa.licencia.fecha_vencimiento
                    ? formatISODate(empresa.licencia.fecha_vencimiento)
                    : 'N/A'}
                </span>
              </div>
            </div>
          </div>

          {/* Sección: Nuevo Período */}
          <div className={formComponents.form.section.container}>
            <h3 className={formComponents.form.section.title}>Nuevo Período de Licencia</h3>

            {/* Radio Group - Períodos predefinidos */}
            <div className={formComponents.form.field.container}>
              <Label className={formComponents.label.required}>
                Seleccione el período{' '}
                <span className={formComponents.label.requiredMark}>*</span>
              </Label>
              <RadioGroup
                value={periodoSeleccionado}
                onValueChange={setPeriodoSeleccionado}
                className="space-y-2"
              >
                {PERIODOS_LICENCIA.map((periodo) => (
                  <div key={periodo.value} className="flex items-center space-x-2">
                    <RadioGroupItem value={periodo.value} id={periodo.value} />
                    <Label
                      htmlFor={periodo.value}
                      className="text-sm font-normal cursor-pointer"
                    >
                      {periodo.label}
                    </Label>
                  </div>
                ))}
              </RadioGroup>
            </div>

            {/* Input personalizado (si seleccionó custom) */}
            {periodoSeleccionado === 'custom' && (
              <div className={formComponents.form.field.container}>
                <Label htmlFor="diasPersonalizados" className={formComponents.label.required}>
                  Días de licencia{' '}
                  <span className={formComponents.label.requiredMark}>*</span>
                </Label>
                <Input
                  id="diasPersonalizados"
                  type="number"
                  min="1"
                  max="3650"
                  value={diasPersonalizados}
                  onChange={(e) => setDiasPersonalizados(e.target.value)}
                  placeholder="Ej: 45"
                  className={cn(
                    formComponents.input.default,
                    errors.diasPersonalizados && formComponents.input.error
                  )}
                />
                {errors.diasPersonalizados && (
                  <p className={formComponents.help.error}>{errors.diasPersonalizados}</p>
                )}
              </div>
            )}

            {/* Fecha de inicio (opcional) */}
            <div className={formComponents.form.field.container}>
              <FechaHabilPicker
                value={fechaInicio}
                onChange={setFechaInicio}
                label="Fecha de inicio (opcional)"
                soloHabiles={false}
              />
              <p className={formComponents.help.text}>
                Si no se especifica, la licencia comenzará desde hoy
              </p>
            </div>

            {/* Motivo (opcional) */}
            <div className={formComponents.form.field.container}>
              <Label htmlFor="motivo" className={formComponents.label.optional}>
                Motivo{' '}
                <span className={formComponents.label.optionalMark}>(opcional)</span>
              </Label>
              <Textarea
                id="motivo"
                value={motivo}
                onChange={(e) => setMotivo(e.target.value)}
                placeholder="Ej: Extensión por renovación de contrato"
                rows={3}
                className={formComponents.input.default}
              />
            </div>
          </div>

          {/* Sección: Preview */}
          {diasLicencia > 0 && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="flex items-start gap-3">
                <Calendar className="h-5 w-5 text-blue-600 mt-0.5" />
                <div className="flex-1">
                  <p className="text-sm font-semibold text-blue-900 mb-1">
                    Vista Previa de la Nueva Licencia
                  </p>
                  <div className="text-sm text-blue-700 space-y-1">
                    <p>
                      <span className="font-medium">Período:</span> {diasLicencia} días
                    </p>
                    <p>
                      <span className="font-medium">Desde:</span> {fechaInicioFormatted}
                    </p>
                    <p>
                      <span className="font-medium">Hasta:</span> {fechaVencimientoPreview}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Footer con botones */}
          <div className={formComponents.dialog.footer}>
            <button
              type="button"
              onClick={handleCancel}
              disabled={isGestionando}
              className="inline-flex items-center justify-center gap-2 h-9 px-4 py-2 rounded-md text-sm font-medium transition-all duration-200 border-2 border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-50 disabled:pointer-events-none"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={isGestionando || diasLicencia <= 0}
              className="inline-flex items-center justify-center gap-2 h-9 px-4 py-2 rounded-md text-sm font-semibold transition-all duration-200 bg-[#2563eb] text-white shadow-md hover:shadow-lg hover:bg-[#1d4ed8] disabled:opacity-75 disabled:cursor-wait disabled:pointer-events-none"
            >
              <Save className="h-4 w-4" />
              {isGestionando ? 'Guardando...' : 'Guardar Licencia'}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
