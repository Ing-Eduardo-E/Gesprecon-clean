import React, { useState, useRef, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Calendar, DollarSign, Clock, AlertTriangle } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import rpService from '../../registros/services/rpService'
import type { CuotaDisponible } from '../types/op.types'

interface SelectorCuotaCronogramaProps {
  rpId: number
  onSeleccionarCuota: (cuota: CuotaDisponible | null) => void
  cuotaSeleccionadaId?: number
}

export const SelectorCuotaCronograma: React.FC<SelectorCuotaCronogramaProps> = ({
  rpId,
  onSeleccionarCuota,
  cuotaSeleccionadaId
}) => {
  const [cuotaSeleccionada, setCuotaSeleccionada] = useState<number | null>(
    cuotaSeleccionadaId || null
  )

  // Usar useRef para mantener referencia estable al callback
  const onSeleccionarCuotaRef = useRef(onSeleccionarCuota)
  onSeleccionarCuotaRef.current = onSeleccionarCuota

  // Obtener cuotas disponibles del RP
  const { data: response, isLoading } = useQuery({
    queryKey: ['rp-cuotas-disponibles', rpId],
    queryFn: () => rpService.obtenerCuotasDisponibles(rpId),
    enabled: !!rpId
  })

  const cuotasDisponibles = response?.cuotas_disponibles || []
  const tieneCronograma = cuotasDisponibles.length > 0

  // Manejar cambio de selección - solo cuando cambia cuotaSeleccionada
  const handleSeleccion = useCallback((nuevaCuotaId: number | null) => {
    setCuotaSeleccionada(nuevaCuotaId)

    if (nuevaCuotaId !== null) {
      const cuota = cuotasDisponibles.find(c => c.id === nuevaCuotaId)
      onSeleccionarCuotaRef.current(cuota || null)
    } else {
      onSeleccionarCuotaRef.current(null)
    }
  }, [cuotasDisponibles])

  if (isLoading) {
    return (
      <Card className="bg-blue-50 dark:bg-blue-950/30 border-blue-200 dark:border-blue-800 transition-colors">
        <CardContent className="p-4">
          <p className="text-sm text-blue-700 dark:text-blue-300">Cargando cronograma...</p>
        </CardContent>
      </Card>
    )
  }

  if (!tieneCronograma) {
    return (
      <Card className="bg-pres-bg-inset border-pres-border transition-colors">
        <CardHeader>
          <CardTitle className="text-sm">Cronograma de Pagos</CardTitle>
        </CardHeader>
        <CardContent>
          <Alert>
            <AlertDescription>
              Este RP no tiene cronograma de pagos definido.
              La OP se generará con fecha manual.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>
    )
  }

  const formatearFecha = (fechaISO: string): string => {
    const fecha = new Date(fechaISO + 'T00:00:00')
    return new Intl.DateTimeFormat('es-CO', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    }).format(fecha)
  }

  const formatearValor = (valor: number): string => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(valor)
  }

  return (
    <Card className="bg-blue-50 dark:bg-blue-950/30 border-blue-200 dark:border-blue-800 transition-colors">
      <CardHeader>
        <CardTitle className="text-sm flex items-center gap-2">
          <Calendar className="h-4 w-4" />
          Seleccionar Cuota del Cronograma
        </CardTitle>
        <p className="text-xs text-pres-text-secondary mt-1">
          {cuotasDisponibles.length} cuota(s) disponible(s) para obligar
        </p>
      </CardHeader>
      <CardContent className="space-y-3">
        <RadioGroup
          value={cuotaSeleccionada?.toString() || ''}
          onValueChange={(value) => {
            handleSeleccion(value ? parseInt(value) : null)
          }}
        >
          {cuotasDisponibles.map((cuota) => (
            <div
              key={cuota.id}
              className={
                "flex items-start space-x-3 p-3 rounded-lg border-2 transition-all " +
                (cuota.esta_vencida
                  ? 'bg-red-50 dark:bg-red-950/30 border-red-200 dark:border-red-800'
                  : 'bg-pres-bg-card border-pres-border hover:border-blue-300 dark:hover:border-blue-600')
              }
            >
              <RadioGroupItem
                value={cuota.id.toString()}
                id={`cuota-${cuota.id}`}
                className="mt-1"
              />
              <Label
                htmlFor={`cuota-${cuota.id}`}
                className="flex-1 cursor-pointer"
              >
                <div className="space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-sm">
                      {cuota.descripcion}
                    </span>
                    {cuota.esta_vencida && (
                      <span className="text-xs text-red-600 flex items-center gap-1">
                        <AlertTriangle className="h-3 w-3" />
                        Vencida ({cuota.dias_vencimiento} días)
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-2 gap-2 text-xs text-pres-text-secondary">
                    <div className="flex items-center gap-1">
                      <DollarSign className="h-3 w-3" />
                      <span>{formatearValor(cuota.valor_cuota)}</span>
                    </div>

                    <div className="flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      <span>{formatearFecha(cuota.fecha_pago_programada)}</span>
                    </div>
                  </div>
                </div>
              </Label>
            </div>
          ))}

          {/* Opción de OP sin cronograma (dentro del RadioGroup) */}
          <div className="pt-3 border-t border-gray-300 dark:border-gray-600">
            <div className="flex items-start space-x-3 p-3 rounded-lg border-2 bg-pres-bg-card border-pres-border hover:border-blue-300 dark:hover:border-blue-600">
              <RadioGroupItem
                value=""
                id="cuota-manual"
                className="mt-1"
              />
              <Label htmlFor="cuota-manual" className="flex-1 cursor-pointer">
                <div className="space-y-1">
                  <span className="font-semibold text-sm">
                    💡 Generar OP sin vincular a cuota específica
                  </span>
                  <p className="text-xs text-pres-text-secondary">
                    Útil para ajustes o pagos extraordinarios no contemplados en el cronograma
                  </p>
                </div>
              </Label>
            </div>
          </div>
        </RadioGroup>
      </CardContent>
    </Card>
  )
}
