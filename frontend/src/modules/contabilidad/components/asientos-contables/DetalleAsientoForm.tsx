/**
 * Formulario para agregar/editar detalles de asiento contable
 */

import React, { useState, useEffect } from 'react'
import { useForm, Controller } from 'react-hook-form'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { 
  Save,
  X,
  FileText,
  Calculator
} from 'lucide-react'
import { cn } from '@/lib/utils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface DetalleAsiento extends Record<string, unknown> {
  id: string
  cuenta_contable: string
  nombre_cuenta: string
  descripcion: string
  valor_debito: number
  valor_credito: number
  nit?: string
  centro_costo?: string
  documento_referencia?: string
}

interface DetalleAsientoFormProps {
  detalle?: DetalleAsiento
  onSubmit: (data: DetalleAsiento) => void
  onCancel: () => void
  loading?: boolean
  soloLectura?: boolean
  className?: string
  cuentas?: Array<{ codigo: string; nombre: string }>
}

const DetalleAsientoForm: React.FC<DetalleAsientoFormProps> = ({
  detalle,
  onSubmit,
  onCancel,
  loading = false,
  soloLectura = false,
  className,
  cuentas = []
}) => {
  const {
    control,
    handleSubmit,
    formState: { errors },
    setValue,
    watch
  } = useForm({
    defaultValues: detalle || {
      id: '',
      cuenta_contable: '',
      nombre_cuenta: '',
      descripcion: '',
      valor_debito: 0,
      valor_credito: 0,
      nit: '',
      centro_costo: '',
      documento_referencia: ''
    }
  })

  const [showCuentasModal, setShowCuentasModal] = useState(false)
  const watchedCuentaContable = watch('cuenta_contable')
  const watchedValorDebito = watch('valor_debito')
  const watchedValorCredito = watch('valor_credito')

  // Efectos secundarios
  useEffect(() => {
    if (watchedCuentaContable) {
      const cuenta = cuentas.find(c => c.codigo === watchedCuentaContable)
      if (cuenta) {
        setValue('nombre_cuenta', cuenta.nombre)
      }
    }
  }, [watchedCuentaContable, cuentas, setValue])

  useEffect(() => {
    if (watchedValorDebito > 0) {
      setValue('valor_credito', 0)
    } else if (watchedValorCredito > 0) {
      setValue('valor_debito', 0)
    }
  }, [watchedValorDebito, watchedValorCredito, setValue])

  const seleccionarCuenta = (cuenta: { codigo: string; nombre: string }) => {
    setValue('cuenta_contable', cuenta.codigo)
    setValue('nombre_cuenta', cuenta.nombre)
    setShowCuentasModal(false)
  }

  const handleFormSubmit = (data: DetalleAsiento) => {
    const detalleCompleto = {
      ...data,
      id: detalle?.id || Date.now().toString()
    }
    onSubmit(detalleCompleto)
  }

  return (
    <Card className={cn('w-full bg-pres-bg', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>
            {detalle ? 'Editar Movimiento' : 'Agregar Movimiento'}
          </CardTitle>
          
          <Button
            variant="ghost"
            size="sm"
            onClick={onCancel}
            disabled={loading}
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
      </CardHeader>
      
      <CardContent>
        <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-6">
          {/* Información de la cuenta */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="cuenta_contable">Cuenta Contable *</Label>
              <Controller
                name="cuenta_contable"
                control={control}
                render={({ field }) => (
                  <div className="flex space-x-2">
                    <Input
                      {...field}
                      placeholder="Ej: 110505"
                      className="font-mono flex-1"
                      disabled={soloLectura}
                    />
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setShowCuentasModal(true)}
                      disabled={soloLectura}
                    >
                      <FileText className="h-4 w-4" />
                    </Button>
                  </div>
                )}
              />
              {errors.cuenta_contable && (
                <p className="text-sm text-red-600">{errors.cuenta_contable.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="nombre_cuenta">Nombre Cuenta</Label>
              <Controller
                name="nombre_cuenta"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="Nombre de la cuenta"
                    disabled
                    className="bg-gray-50"
                  />
                )}
              />
            </div>
          </div>

          {/* Descripción */}
          <div className="space-y-2">
            <Label htmlFor="descripcion">Descripción del Movimiento</Label>
            <Controller
              name="descripcion"
              control={control}
              render={({ field }) => (
                <Input
                  {...field}
                  placeholder="Descripción detallada del movimiento"
                  disabled={soloLectura}
                />
              )}
            />
            {errors.descripcion && (
              <p className="text-sm text-red-600">{errors.descripcion.message}</p>
            )}
          </div>

          {/* Valores */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="valor_debito">Valor Débito</Label>
              <Controller
                name="valor_debito"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    type="number"
                    step="0.01"
                    min="0"
                    placeholder="0.00"
                    disabled={soloLectura}
                    className="text-right"
                  />
                )}
              />
              {errors.valor_debito && (
                <p className="text-sm text-red-600">{errors.valor_debito.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="valor_credito">Valor Crédito</Label>
              <Controller
                name="valor_credito"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    type="number"
                    step="0.01"
                    min="0"
                    placeholder="0.00"
                    disabled={soloLectura}
                    className="text-right"
                  />
                )}
              />
              {errors.valor_credito && (
                <p className="text-sm text-red-600">{errors.valor_credito.message}</p>
              )}
            </div>
          </div>

          {/* Información adicional */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="space-y-2">
              <Label htmlFor="nit">NIT</Label>
              <Controller
                name="nit"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="Opcional"
                    disabled={soloLectura}
                  />
                )}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="centro_costo">Centro de Costo</Label>
              <Controller
                name="centro_costo"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="Opcional"
                    disabled={soloLectura}
                  />
                )}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="documento_referencia">Documento Referencia</Label>
              <Controller
                name="documento_referencia"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="Opcional"
                    disabled={soloLectura}
                  />
                )}
              />
            </div>
          </div>

          {/* Resumen */}
          <div className="border-t pt-6">
            <div className="grid grid-cols-2 gap-4 p-4 bg-gray-50 rounded-lg">
              <div className="text-center">
                <Label className="text-sm text-gray-600">Total Movimiento</Label>
                <div className="flex items-center justify-center space-x-2">
                  <Calculator className="h-5 w-5 text-gray-600" />
                  <span className="text-xl font-bold text-gray-800">
                    ${(watchedValorDebito || watchedValorCredito).toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                  </span>
                </div>
              </div>
              
              <div className="text-center">
                <Label className="text-sm text-gray-600">Tipo de Movimiento</Label>
                <div className="text-lg font-medium">
                  {watchedValorDebito > 0 ? (
                    <span className="text-blue-600">DÉBITO</span>
                  ) : watchedValorCredito > 0 ? (
                    <span className="text-red-600">CRÉDITO</span>
                  ) : (
                    <span className="text-gray-500">SIN VALOR</span>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Botones de acción */}
          <div className="flex justify-end space-x-2 pt-6 border-t">
            <Button
              type="button"
              variant="outline"
              onClick={onCancel}
              disabled={loading}
            >
              Cancelar
            </Button>
            
            <Button
              type="submit"
              disabled={loading || soloLectura || (watchedValorDebito === 0 && watchedValorCredito === 0)}
            >
              {loading ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                  Guardando...
                </>
              ) : (
                <>
                  <Save className="h-4 w-4 mr-2" />
                  {detalle ? 'Actualizar' : 'Agregar'}
                </>
              )}
            </Button>
          </div>
        </form>
      </CardContent>

      {/* Modal para seleccionar cuentas */}
      {showCuentasModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full mx-4 max-h-96 overflow-hidden">
            <div className="p-6 border-b">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-semibold">Seleccionar Cuenta Contable</h3>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setShowCuentasModal(false)}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            </div>
            
            <div className="p-6 overflow-y-auto max-h-80">
              {cuentas.length > 0 ? (
                <div className="space-y-2">
                  {cuentas.map((cuenta) => (
                    <button
                      key={cuenta.codigo}
                      type="button"
                      onClick={() => seleccionarCuenta(cuenta)}
                      className="w-full text-left p-3 border rounded-lg hover:bg-gray-50 transition-colors"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="font-mono font-medium">{cuenta.codigo}</div>
                          <div className="text-sm text-gray-600">{cuenta.nombre}</div>
                        </div>
                      </div>
                    </button>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  No hay cuentas disponibles
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </Card>
  )
}

export default DetalleAsientoForm