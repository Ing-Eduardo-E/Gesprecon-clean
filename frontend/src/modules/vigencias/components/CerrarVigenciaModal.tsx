/**
 * Component: CerrarVigenciaModal
 * Sistema GESPRECON - Frontend
 *
 * Wizard multi-paso para cerrar vigencias fiscales
 * con constitución automática de Reservas Presupuestales y Cuentas por Pagar.
 *
 * 4 pasos:
 * 1. Confirmación
 * 2. Preview automático (detección de RPs/OPs pendientes) + selección vigencia destino
 * 3. Notas de cierre
 * 4. Resumen y confirmación final
 */

import React, { useEffect } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Lock,
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Info,
  FileSearch,
  ArrowRight,
} from 'lucide-react'
import { useCerrarVigencia } from '../hooks/useCerrarVigencia'
import type { Vigencia, PreviewCierreData, VigenciaDestinoOption } from '../types/vigencia.types'

// ============================================================================
// TYPES
// ============================================================================

interface CerrarVigenciaModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  vigencia: Vigencia | null
  onSuccess?: () => void
}

// ============================================================================
// HELPERS
// ============================================================================

function formatCurrency(value: string): string {
  const num = Number(value)
  if (isNaN(num)) return value
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num)
}

// ============================================================================
// SUB-COMPONENTS: PASOS DEL WIZARD
// ============================================================================

/**
 * Paso 1: Confirmación inicial
 */
const Paso1Confirmacion: React.FC<{ vigencia: Vigencia }> = ({ vigencia }) => (
  <div className="space-y-4">
    <Alert variant="default" className="bg-amber-50 dark:bg-amber-950/30 border-amber-500 dark:border-amber-600">
      <AlertTriangle className="h-4 w-4 text-amber-600 dark:text-amber-400" />
      <AlertDescription className="text-amber-900 dark:text-amber-200">
        <strong>¿Estás seguro de cerrar la vigencia {vigencia.anio}?</strong>
        <br />
        Esta acción marcará la vigencia como cerrada y no podrás registrar
        nuevas operaciones presupuestales.
      </AlertDescription>
    </Alert>

    <div className="border rounded-lg p-4 space-y-2 bg-muted/50">
      <p className="text-sm font-medium">Información de la vigencia:</p>
      <ul className="text-sm space-y-1 list-disc list-inside text-muted-foreground">
        <li>Año: <strong>{vigencia.anio}</strong></li>
        <li>Tipo: <strong>{vigencia.tipo_periodo}</strong></li>
        <li>Estado actual: <Badge variant="default" className="bg-green-200 dark:bg-green-900/40 text-green-900 dark:text-green-300 border-green-300 dark:border-green-700">ABIERTA</Badge></li>
      </ul>
    </div>

    <Alert>
      <Info className="h-4 w-4 text-blue-600 dark:text-blue-400" />
      <AlertDescription className="text-sm text-blue-900 dark:text-blue-200">
        En el siguiente paso se analizará automáticamente si existen
        compromisos u obligaciones pendientes que deban constituirse
        como Reservas Presupuestales o Cuentas por Pagar (Art. 89 D.111/96).
      </AlertDescription>
    </Alert>
  </div>
)

/**
 * Paso 2: Preview automático + selección de vigencia destino
 */
const Paso2Preview: React.FC<{
  previewData: PreviewCierreData | null
  previewLoading: boolean
  vigenciaNuevaId: number | null
  setVigenciaNuevaId: (id: number | null) => void
}> = ({ previewData, previewLoading, vigenciaNuevaId, setVigenciaNuevaId }) => {
  if (previewLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-12 space-y-4">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <p className="text-sm text-muted-foreground">
          Analizando compromisos y obligaciones pendientes...
        </p>
      </div>
    )
  }

  if (!previewData) {
    return (
      <Alert variant="destructive">
        <AlertTriangle className="h-4 w-4" />
        <AlertDescription>No se pudo cargar el análisis. Intenta de nuevo.</AlertDescription>
      </Alert>
    )
  }

  const { reservas, cuentas_por_pagar, tiene_rezago, vigencias_destino } = previewData

  return (
    <div className="space-y-4">
      {/* Resultado del análisis */}
      <div className="flex items-center gap-2 mb-2">
        <FileSearch className="h-5 w-5 text-primary" />
        <h3 className="font-semibold">Resultado del análisis automático</h3>
      </div>

      {/* Reservas Presupuestales */}
      <div className="border rounded-lg p-4 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium">Reservas Presupuestales (RP con saldo)</span>
          <Badge variant={reservas.cantidad > 0 ? 'default' : 'secondary'}
            className={reservas.cantidad > 0
              ? 'bg-yellow-200 dark:bg-yellow-900/30 text-yellow-900 dark:text-yellow-300'
              : ''}>
            {reservas.cantidad} encontradas
          </Badge>
        </div>
        {reservas.cantidad > 0 && (
          <p className="text-sm text-muted-foreground">
            Valor total: <strong>{formatCurrency(reservas.valor_total)}</strong>
          </p>
        )}
        {reservas.cantidad > 0 && reservas.detalle.length > 0 && (
          <div className="max-h-32 overflow-y-auto mt-2">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-1 font-medium">RP</th>
                  <th className="text-left py-1 font-medium">Objeto</th>
                  <th className="text-right py-1 font-medium">Valor</th>
                </tr>
              </thead>
              <tbody>
                {reservas.detalle.map((item) => (
                  <tr key={item.rp_id} className="border-b border-dashed">
                    <td className="py-1">{item.rp_numero}</td>
                    <td className="py-1 truncate max-w-[200px]">{item.objeto}</td>
                    <td className="py-1 text-right">{formatCurrency(item.valor)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Cuentas por Pagar */}
      <div className="border rounded-lg p-4 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-sm font-medium">Cuentas por Pagar (OP causadas sin pagar)</span>
          <Badge variant={cuentas_por_pagar.cantidad > 0 ? 'default' : 'secondary'}
            className={cuentas_por_pagar.cantidad > 0
              ? 'bg-orange-200 dark:bg-orange-900/30 text-orange-900 dark:text-orange-300'
              : ''}>
            {cuentas_por_pagar.cantidad} encontradas
          </Badge>
        </div>
        {cuentas_por_pagar.cantidad > 0 && (
          <p className="text-sm text-muted-foreground">
            Valor total: <strong>{formatCurrency(cuentas_por_pagar.valor_total)}</strong>
          </p>
        )}
        {cuentas_por_pagar.cantidad > 0 && cuentas_por_pagar.detalle.length > 0 && (
          <div className="max-h-32 overflow-y-auto mt-2">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-1 font-medium">OP</th>
                  <th className="text-left py-1 font-medium">Concepto</th>
                  <th className="text-right py-1 font-medium">Valor</th>
                </tr>
              </thead>
              <tbody>
                {cuentas_por_pagar.detalle.map((item) => (
                  <tr key={item.op_id} className="border-b border-dashed">
                    <td className="py-1">{item.op_numero}</td>
                    <td className="py-1 truncate max-w-[200px]">{item.concepto}</td>
                    <td className="py-1 text-right">{formatCurrency(item.valor)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Selección de vigencia destino (solo si hay rezago) */}
      {tiene_rezago && (
        <div className="border rounded-lg p-4 space-y-3 bg-blue-50 dark:bg-blue-950/20 border-blue-200 dark:border-blue-800">
          <div className="flex items-center gap-2">
            <ArrowRight className="h-4 w-4 text-blue-600" />
            <Label className="font-semibold text-blue-900 dark:text-blue-200">
              Vigencia destino para las reservas/CxP
            </Label>
          </div>

          {vigencias_destino.length > 0 ? (
            <>
              <Select
                value={vigenciaNuevaId?.toString() ?? ''}
                onValueChange={(val) => setVigenciaNuevaId(val ? Number(val) : null)}
              >
                <SelectTrigger className="bg-white dark:bg-gray-900">
                  <SelectValue placeholder="Seleccionar vigencia destino" />
                </SelectTrigger>
                <SelectContent>
                  {vigencias_destino.map((v: VigenciaDestinoOption) => (
                    <SelectItem key={v.id} value={v.id.toString()}>
                      Vigencia {v.anio} ({v.estado})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-blue-700 dark:text-blue-300">
                Las reservas y cuentas por pagar se constituirán para ejecutarse en la vigencia seleccionada.
              </p>
            </>
          ) : (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                No hay vigencias posteriores disponibles. Cree primero una vigencia futura
                para poder constituir las reservas/CxP.
              </AlertDescription>
            </Alert>
          )}
        </div>
      )}

      {/* Sin rezago */}
      {!tiene_rezago && (
        <Alert className="bg-green-50 dark:bg-green-950/20 border-green-200 dark:border-green-800">
          <CheckCircle2 className="h-4 w-4 text-green-600" />
          <AlertDescription className="text-green-800 dark:text-green-200">
            No se encontraron compromisos ni obligaciones pendientes.
            La vigencia se cerrará sin rezago presupuestal.
          </AlertDescription>
        </Alert>
      )}
    </div>
  )
}

/**
 * Paso 3: Notas de cierre
 */
const Paso3Notas: React.FC<{
  notasCierre: string
  setNotasCierre: (notas: string) => void
}> = ({ notasCierre, setNotasCierre }) => (
  <div className="space-y-4">
    <div className="grid gap-2">
      <Label htmlFor="notas_cierre">
        Notas de cierre (opcional)
      </Label>
      <Textarea
        id="notas_cierre"
        value={notasCierre}
        onChange={(e) => setNotasCierre(e.target.value)}
        placeholder="Observaciones sobre el cierre de esta vigencia..."
        rows={6}
      />
      <p className="text-sm text-muted-foreground">
        Registra cualquier observación importante sobre el cierre de esta vigencia
      </p>
    </div>
  </div>
)

/**
 * Paso 4: Resumen y confirmación final
 */
const Paso4Resumen: React.FC<{
  vigencia: Vigencia
  previewData: PreviewCierreData | null
  vigenciaNuevaId: number | null
  notasCierre: string
}> = ({ vigencia, previewData, vigenciaNuevaId, notasCierre }) => {
  const tieneRezago = previewData?.tiene_rezago ?? false
  const vigenciaDestino = previewData?.vigencias_destino.find(v => v.id === vigenciaNuevaId)

  return (
    <div className="space-y-4">
      <Alert>
        <Info className="h-4 w-4" />
        <AlertDescription>
          Revisa la información antes de confirmar el cierre de la vigencia.
        </AlertDescription>
      </Alert>

      <div className="border rounded-lg divide-y">
        {/* Vigencia */}
        <div className="p-4">
          <p className="text-sm font-medium mb-2">Vigencia a cerrar:</p>
          <p className="text-lg font-semibold">{vigencia.anio} - {vigencia.tipo_periodo}</p>
        </div>

        {/* Rezago presupuestal */}
        <div className="p-4">
          <p className="text-sm font-medium mb-2">Rezago Presupuestal:</p>
          {previewData && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm">Reservas Presupuestales:</span>
                <div className="text-right">
                  <Badge variant={previewData.reservas.cantidad > 0 ? 'default' : 'secondary'}
                    className={previewData.reservas.cantidad > 0
                      ? 'bg-yellow-200 dark:bg-yellow-900/30 text-yellow-900 dark:text-yellow-300 border-yellow-300 dark:border-yellow-700'
                      : ''}>
                    {previewData.reservas.cantidad > 0
                      ? `${previewData.reservas.cantidad} — ${formatCurrency(previewData.reservas.valor_total)}`
                      : 'Ninguna'}
                  </Badge>
                </div>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-sm">Cuentas por Pagar:</span>
                <div className="text-right">
                  <Badge variant={previewData.cuentas_por_pagar.cantidad > 0 ? 'default' : 'secondary'}
                    className={previewData.cuentas_por_pagar.cantidad > 0
                      ? 'bg-orange-200 dark:bg-orange-900/30 text-orange-900 dark:text-orange-300 border-orange-300 dark:border-orange-700'
                      : ''}>
                    {previewData.cuentas_por_pagar.cantidad > 0
                      ? `${previewData.cuentas_por_pagar.cantidad} — ${formatCurrency(previewData.cuentas_por_pagar.valor_total)}`
                      : 'Ninguna'}
                  </Badge>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Vigencia destino */}
        {tieneRezago && vigenciaDestino && (
          <div className="p-4">
            <p className="text-sm font-medium mb-2">Vigencia destino:</p>
            <p className="text-sm">
              Vigencia <strong>{vigenciaDestino.anio}</strong> — las reservas y cuentas
              por pagar se constituirán automáticamente.
            </p>
          </div>
        )}

        {/* Notas */}
        {notasCierre && (
          <div className="p-4">
            <p className="text-sm font-medium mb-2">Notas de cierre:</p>
            <p className="text-sm text-muted-foreground whitespace-pre-wrap">
              {notasCierre}
            </p>
          </div>
        )}

        {/* Advertencia rezago */}
        {tieneRezago && (
          <div className="p-4 bg-amber-50 dark:bg-amber-950/20">
            <div className="flex items-start gap-2">
              <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-amber-900 dark:text-amber-100">
                  Al confirmar se ejecutará automáticamente:
                </p>
                <ul className="text-sm text-amber-700 dark:text-amber-300 mt-1 list-disc list-inside">
                  {previewData && previewData.reservas.cantidad > 0 && (
                    <li>Constitución de {previewData.reservas.cantidad} Reservas Presupuestales</li>
                  )}
                  {previewData && previewData.cuentas_por_pagar.cantidad > 0 && (
                    <li>Constitución de {previewData.cuentas_por_pagar.cantidad} Cuentas por Pagar</li>
                  )}
                  <li>Cierre de la vigencia {vigencia.anio}</li>
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

// ============================================================================
// MAIN COMPONENT
// ============================================================================

export const CerrarVigenciaModal: React.FC<CerrarVigenciaModalProps> = ({
  open,
  onOpenChange,
  vigencia,
  onSuccess
}) => {
  const {
    cerrar,
    cargarPreview,
    previewData,
    previewLoading,
    wizardState,
    setVigenciaNuevaId,
    setNotasCierre,
    siguientePaso,
    pasoAnterior,
    loading,
    error,
    success,
    successMessage,
    reset
  } = useCerrarVigencia()

  /**
   * Efecto: reset al cerrar
   */
  useEffect(() => {
    if (!open) {
      reset()
    }
  }, [open, reset])

  /**
   * Efecto: cargar preview cuando llegamos al paso 2
   */
  useEffect(() => {
    if (open && vigencia && wizardState.paso === 2 && !previewData && !previewLoading) {
      cargarPreview(vigencia.id)
    }
  }, [open, vigencia, wizardState.paso, previewData, previewLoading, cargarPreview])

  /**
   * Efecto: cerrar al tener éxito
   */
  useEffect(() => {
    if (success) {
      setTimeout(() => {
        onOpenChange(false)
        onSuccess?.()
      }, 3000)
    }
  }, [success, onOpenChange, onSuccess])

  /**
   * Handler: submit final
   */
  const handleSubmit = async () => {
    if (!vigencia) return

    await cerrar(vigencia.id, {
      vigencia_nueva_id: previewData?.tiene_rezago ? wizardState.vigencia_nueva_id : null,
      notas_cierre: wizardState.notas_cierre ? wizardState.notas_cierre.trim() : ''
    })
  }

  // Validación del paso actual
  const puedeAvanzar = (): boolean => {
    if (wizardState.paso === 2 && previewData?.tiene_rezago) {
      // Si hay rezago, debe seleccionar vigencia destino
      return wizardState.vigencia_nueva_id !== null
    }
    return true
  }

  if (!vigencia) return null

  const TOTAL_PASOS = 4

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[650px]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Lock className="h-5 w-5" />
            Cerrar Vigencia {vigencia.anio}
          </DialogTitle>
          <DialogDescription>
            Paso {wizardState.paso} de {TOTAL_PASOS}
          </DialogDescription>
        </DialogHeader>

        {/* Progreso */}
        <div className="flex gap-2 mb-4">
          {Array.from({ length: TOTAL_PASOS }, (_, i) => i + 1).map((paso) => (
            <div
              key={paso}
              className={`h-2 flex-1 rounded-full transition-colors ${
                paso <= wizardState.paso
                  ? 'bg-primary'
                  : 'bg-gray-200 dark:bg-gray-700'
              }`}
            />
          ))}
        </div>

        {/* Contenido del paso actual */}
        <div className="min-h-[300px]">
          {wizardState.paso === 1 && <Paso1Confirmacion vigencia={vigencia} />}
          {wizardState.paso === 2 && (
            <Paso2Preview
              previewData={previewData}
              previewLoading={previewLoading}
              vigenciaNuevaId={wizardState.vigencia_nueva_id}
              setVigenciaNuevaId={setVigenciaNuevaId}
            />
          )}
          {wizardState.paso === 3 && (
            <Paso3Notas
              notasCierre={wizardState.notas_cierre}
              setNotasCierre={setNotasCierre}
            />
          )}
          {wizardState.paso === 4 && (
            <Paso4Resumen
              vigencia={vigencia}
              previewData={previewData}
              vigenciaNuevaId={wizardState.vigencia_nueva_id}
              notasCierre={wizardState.notas_cierre}
            />
          )}
        </div>

        {/* Error message */}
        {error && (
          <Alert variant="destructive">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>{error.message}</AlertDescription>
          </Alert>
        )}

        {/* Success message */}
        {success && (
          <Alert variant="default" className="bg-green-100 dark:bg-green-900/30 border-green-300 dark:border-green-700">
            <CheckCircle2 className="h-4 w-4 text-green-700 dark:text-green-400" />
            <AlertDescription className="text-green-900 dark:text-green-200">
              {successMessage}
            </AlertDescription>
          </Alert>
        )}

        <DialogFooter>
          <div className="flex items-center justify-between w-full">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={loading}
            >
              Cancelar
            </Button>

            <div className="flex gap-2">
              {wizardState.paso > 1 && (
                <Button
                  type="button"
                  variant="outline"
                  onClick={pasoAnterior}
                  disabled={loading || success}
                >
                  <ChevronLeft className="h-4 w-4 mr-2" />
                  Anterior
                </Button>
              )}

              {wizardState.paso < TOTAL_PASOS ? (
                <Button
                  type="button"
                  onClick={siguientePaso}
                  disabled={!puedeAvanzar() || loading || previewLoading}
                >
                  Siguiente
                  <ChevronRight className="h-4 w-4 ml-2" />
                </Button>
              ) : (
                <Button
                  type="button"
                  onClick={handleSubmit}
                  disabled={loading || success}
                >
                  {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                  {success ? 'Cerrada' : 'Cerrar vigencia'}
                </Button>
              )}
            </div>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
