/**
 * Sección de modalidad de pago y manejo de anticipos
 * Incluye configuración de pagos y cálculo de anticipos
 */

import React from 'react'
import type { Control, UseFormRegister } from 'react-hook-form'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { Controller } from 'react-hook-form'
import { DollarSign } from 'lucide-react'
import type { CrearRPData } from '../../types/rp.types'
import { ModalidadPago } from '../../types/rp.types'

// Función para formatear valores en pesos colombianos
const formatearValorColombiano = (valor: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(valor)
}

interface PaymentModalitySectionProps {
  control: Control<CrearRPData>
  register: UseFormRegister<CrearRPData>
  tieneAnticipo: boolean
  valorAnticipo: number
}

export const PaymentModalitySection: React.FC<PaymentModalitySectionProps> = ({
  control,
  register,
  tieneAnticipo,
  valorAnticipo
}) => {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-sm font-medium flex items-center gap-2">
          <DollarSign className="h-4 w-4" />
          5. Modalidad de Pago y Anticipos
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <Label htmlFor="modalidad_pago">Modalidad de Pago *</Label>
            <Controller
              name="modalidad_pago"
              control={control}
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger className="mt-1">
                    <SelectValue placeholder="Seleccione modalidad de pago" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value={ModalidadPago.UNICO}>Pago Único</SelectItem>
                    <SelectItem value={ModalidadPago.MENSUAL}>Pagos Mensuales</SelectItem>
                    <SelectItem value={ModalidadPago.ANTICIPO_SALDOS}>Anticipo + Saldos</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>

          <div className="flex items-center space-x-2 mt-6">
            <Controller
              name="tiene_anticipo"
              control={control}
              render={({ field }) => (
                <Switch
                  checked={field.value}
                  onCheckedChange={field.onChange}
                />
              )}
            />
            <Label>¿Maneja anticipo?</Label>
          </div>
        </div>

        {/* Campos de anticipo (solo si está habilitado) */}
        {tieneAnticipo && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-4 bg-blue-50 border border-blue-200 rounded-md">
            <div>
              <Label htmlFor="porcentaje_anticipo">Porcentaje de Anticipo (%) *</Label>
              <Input
                id="porcentaje_anticipo"
                type="number"
                {...register('porcentaje_anticipo', { valueAsNumber: true })}
                className="mt-1"
                min="1"
                max="50"
                step="0.1"
              />
            </div>
            <div>
              <Label>Valor del Anticipo</Label>
              <div className="mt-1 p-2 bg-gray-100 rounded border text-sm font-medium">
                {formatearValorColombiano(valorAnticipo)}
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default PaymentModalitySection
