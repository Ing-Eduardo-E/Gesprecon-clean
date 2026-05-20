/**
 * Component: CrearVigenciaFuturaModal
 * Sistema GESPRECON - Frontend
 *
 * Modal para crear vigencias futuras
 * Solo permitido en noviembre-diciembre según Decreto 111/1996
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
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Calendar, AlertCircle, Loader2 } from 'lucide-react'
import { useCrearVigenciaFutura } from '../hooks/useCrearVigenciaFutura'
import type { TipoPeriodo } from '../types/vigencia.types'

// ============================================================================
// TYPES
// ============================================================================

interface CrearVigenciaFuturaModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: () => void
}

// ============================================================================
// COMPONENT
// ============================================================================

export const CrearVigenciaFuturaModal: React.FC<CrearVigenciaFuturaModalProps> = ({
  open,
  onOpenChange,
  onSuccess
}) => {
  const { crear, loading, error, success, reset } = useCrearVigenciaFutura()

  // Form state
  const [anio, setAnio] = useState<number>(new Date().getFullYear() + 1)
  const [tipoPeriodo, setTipoPeriodo] = useState<TipoPeriodo>('TRIMESTRAL')

  /**
   * Validar si estamos en noviembre o diciembre
   */
  const mesActual = new Date().getMonth() + 1 // 1-12
  const puedeCrearFutura = mesActual >= 11 // Nov-Dic

  /**
   * Generar años disponibles (año actual + 1 hasta + 5)
   */
  const aniosDisponibles = Array.from(
    { length: 5 },
    (_, i) => new Date().getFullYear() + 1 + i
  )

  /**
   * Efecto: reset al cerrar
   */
  useEffect(() => {
    if (!open) {
      reset()
      setAnio(new Date().getFullYear() + 1)
      setTipoPeriodo('TRIMESTRAL')
    }
  }, [open, reset])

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

    if (!puedeCrearFutura) {
      return
    }

    await crear({
      anio,
      tipo_periodo: tipoPeriodo
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Calendar className="h-5 w-5" />
            Crear Vigencia Futura
          </DialogTitle>
          <DialogDescription>
            Crea una vigencia fiscal para años futuros.
            <br />
            <strong>Solo disponible en noviembre y diciembre.</strong>
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit}>
          {/* Alerta: fuera de periodo */}
          {!puedeCrearFutura && (
            <Alert variant="destructive" className="mb-4">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                No puedes crear vigencias futuras en este momento.
                <br />
                Según el Decreto 111/1996, solo se permite crear vigencias futuras
                durante los meses de noviembre y diciembre.
              </AlertDescription>
            </Alert>
          )}

          {/* Campo: Año */}
          <div className="grid gap-4 py-4">
            <div className="grid gap-2">
              <Label htmlFor="anio">Año de la vigencia</Label>
              <Select
                value={anio.toString()}
                onValueChange={(value) => setAnio(parseInt(value, 10))}
                disabled={!puedeCrearFutura || loading}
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
              <p className="text-sm text-muted-foreground">
                Año para el cual se creará la vigencia fiscal
              </p>
            </div>

            {/* Campo: Tipo de periodo */}
            <div className="grid gap-2">
              <Label htmlFor="tipo_periodo">Tipo de periodo</Label>
              <Select
                value={tipoPeriodo}
                onValueChange={(value) => setTipoPeriodo(value as TipoPeriodo)}
                disabled={!puedeCrearFutura || loading}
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
              <p className="text-sm text-muted-foreground">
                Define cómo se dividirá la vigencia fiscal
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
            <Alert variant="default" className="mb-4 bg-green-100 dark:bg-green-900/30 border-green-300 dark:border-green-700">
              <AlertDescription className="text-green-900 dark:text-green-300">
                ¡Vigencia futura creada exitosamente!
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
            <Button
              type="submit"
              disabled={!puedeCrearFutura || loading || success}
            >
              {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              {success ? 'Creada' : 'Crear vigencia'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
