/**
 * Component: CrearVigenciaHistoricaModal
 * Sistema GESPRECON - Frontend
 *
 * Modal para crear vigencias históricas (años anteriores)
 * Permite registrar vigencias ya cerradas para migración de datos
 */

import React, { useState, useEffect } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Checkbox } from '@/components/ui/checkbox'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Calendar, AlertCircle, Loader2, Info } from 'lucide-react'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import type { TipoPeriodo, CrearVigenciaHistoricaDTO } from '../types/vigencia.types'

// ============================================================================
// TYPES
// ============================================================================

interface CrearVigenciaHistoricaModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: () => void
}

// ============================================================================
// COMPONENT
// ============================================================================

export const CrearVigenciaHistoricaModal: React.FC<CrearVigenciaHistoricaModalProps> = ({
  open,
  onOpenChange,
  onSuccess
}) => {
  const { crearVigenciaHistorica } = useVigenciaContext()

  // Form state
  const [anio, setAnio] = useState<number>(new Date().getFullYear() - 1)
  const [tipoPeriodo, setTipoPeriodo] = useState<TipoPeriodo>('TRIMESTRAL')
  const [tieneReservas, setTieneReservas] = useState(false)
  const [tieneCuentasPagar, setTieneCuentasPagar] = useState(false)
  const [notasCierre, setNotasCierre] = useState('')

  // UI state
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<Error | null>(null)
  const [success, setSuccess] = useState(false)

  /**
   * Generar años disponibles (2020 hasta año actual - 1)
   */
  const anioActual = new Date().getFullYear()
  const aniosDisponibles = Array.from(
    { length: anioActual - 2020 },
    (_, i) => anioActual - 1 - i
  )

  /**
   * Efecto: reset al cerrar
   */
  useEffect(() => {
    if (!open) {
      setAnio(new Date().getFullYear() - 1)
      setTipoPeriodo('TRIMESTRAL')
      setTieneReservas(false)
      setTieneCuentasPagar(false)
      setNotasCierre('')
      setLoading(false)
      setError(null)
      setSuccess(false)
    }
  }, [open])

  /**
   * Efecto: cerrar al tener éxito
   */
  useEffect(() => {
    if (success) {
      setTimeout(() => {
        onOpenChange(false)
        onSuccess?.()
      }, 1500)
    }
  }, [success, onOpenChange, onSuccess])

  /**
   * Handler: submit form
   */
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    try {
      setLoading(true)
      setError(null)

      const dto: CrearVigenciaHistoricaDTO = {
        anio,
        tipo_periodo: tipoPeriodo,
        tiene_reservas: tieneReservas,
        tiene_cuentas_pagar: tieneCuentasPagar,
        notas_cierre: notasCierre.trim()
      }

      await crearVigenciaHistorica(dto)

      setSuccess(true)
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Error al crear vigencia histórica'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Calendar className="h-5 w-5" />
            Crear Vigencia Histórica
          </DialogTitle>
          <DialogDescription>
            Registra una vigencia de años anteriores que ya fue cerrada.
            Útil para migración de datos históricos.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit}>
          <div className="grid gap-4 py-4">
            {/* Info: propósito */}
            <Alert>
              <Info className="h-4 w-4" />
              <AlertDescription className="text-sm">
                Las vigencias históricas se crean en estado <strong>CERRADA</strong>.
                Utiliza esta opción solo para migrar datos de años anteriores.
              </AlertDescription>
            </Alert>

            {/* Campo: Año */}
            <div className="grid gap-2">
              <Label htmlFor="anio">Año de la vigencia</Label>
              <Select
                value={anio.toString()}
                onValueChange={(value) => setAnio(parseInt(value, 10))}
                disabled={loading}
              >
                <SelectTrigger id="anio">
                  <SelectValue placeholder="Selecciona el año" />
                </SelectTrigger>
                <SelectContent>
                  {aniosDisponibles.map((año) => (
                    <SelectItem key={año} value={año.toString()}>
                      {año}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            {/* Campo: Tipo de periodo */}
            <div className="grid gap-2">
              <Label htmlFor="tipo_periodo">Tipo de periodo</Label>
              <Select
                value={tipoPeriodo}
                onValueChange={(value) => setTipoPeriodo(value as TipoPeriodo)}
                disabled={loading}
              >
                <SelectTrigger id="tipo_periodo">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="TRIMESTRAL">
                    Trimestral (4 periodos)
                  </SelectItem>
                  <SelectItem value="SEMESTRAL">
                    Semestral (2 periodos)
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Rezago Presupuestal */}
            <div className="border rounded-lg p-4 space-y-3 bg-muted/50">
              <p className="text-sm font-medium">Rezago Presupuestal</p>

              <div className="flex items-center space-x-2">
                <Checkbox
                  id="tiene_reservas"
                  checked={tieneReservas}
                  onCheckedChange={(checked) => setTieneReservas(checked as boolean)}
                  disabled={loading}
                />
                <label
                  htmlFor="tiene_reservas"
                  className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                >
                  Tiene Reservas Presupuestales (RP)
                </label>
              </div>

              <div className="flex items-center space-x-2">
                <Checkbox
                  id="tiene_cuentas_pagar"
                  checked={tieneCuentasPagar}
                  onCheckedChange={(checked) => setTieneCuentasPagar(checked as boolean)}
                  disabled={loading}
                />
                <label
                  htmlFor="tiene_cuentas_pagar"
                  className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70"
                >
                  Tiene Cuentas Por Pagar (CPP)
                </label>
              </div>
            </div>

            {/* Campo: Notas de cierre */}
            <div className="grid gap-2">
              <Label htmlFor="notas_cierre">
                Notas de cierre (opcional)
              </Label>
              <Textarea
                id="notas_cierre"
                value={notasCierre}
                onChange={(e) => setNotasCierre(e.target.value)}
                placeholder="Observaciones sobre el cierre de esta vigencia..."
                rows={3}
                disabled={loading}
              />
              <p className="text-sm text-muted-foreground">
                Información adicional sobre el cierre de esta vigencia
              </p>
            </div>
          </div>

          {/* Error message */}
          {error && (
            <Alert variant="destructive" className="mb-4">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>{error.message}</AlertDescription>
            </Alert>
          )}

          {/* Success message */}
          {success && (
            <Alert className="mb-4 border-green-200 dark:border-green-700 bg-green-50 dark:bg-green-900/30">
              <AlertDescription className="text-green-800 dark:text-green-300">
                ¡Vigencia histórica creada exitosamente!
              </AlertDescription>
            </Alert>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={loading}
            >
              Cancelar
            </Button>
            <Button type="submit" disabled={loading || success}>
              {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              {success ? 'Creada' : 'Crear vigencia'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
