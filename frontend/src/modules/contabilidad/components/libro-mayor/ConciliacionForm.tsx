/**
 * Formulario para conciliación bancaria
 */

import React, { useState, useEffect } from 'react'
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
  Calculator,
  CheckCircle,
  AlertCircle,
  DollarSign
} from 'lucide-react'
import { getTodayISO } from '@/utils/dateUtils'
import { cn } from '@/lib/utils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface ConciliacionBancaria extends Record<string, unknown> {
  id: string
  fecha_conciliacion: string
  cuenta_bancaria: string
  nombre_cuenta: string
  saldo_banco: number
  saldo_contable: number
  diferencia: number
  estado: 'PENDIENTE' | 'CONCILIADO' | 'CON_ERRORES'
  descripcion: string
  movimientos_bancarios: Array<{
    id: string
    fecha: string
    descripcion: string
    valor: number
    tipo: 'DEBITO' | 'CREDITO'
  }>
  movimientos_contables: Array<{
    id: string
    fecha: string
    descripcion: string
    valor: number
    tipo: 'DEBITO' | 'CREDITO'
  }>
  creado_por?: string
  fecha_creacion?: string
}

interface ConciliacionFormProps {
  conciliacion?: ConciliacionBancaria
  onSubmit: (data: ConciliacionBancaria) => void
  onCancel: () => void
  loading?: boolean
  soloLectura?: boolean
  className?: string
}

const ConciliacionForm: React.FC<ConciliacionFormProps> = ({
  conciliacion,
  onSubmit,
  onCancel,
  loading = false,
  soloLectura = false,
  className
}) => {
  const {
    control,
    handleSubmit,
    formState: { errors },
    setValue,
    watch
  } = useForm({
    defaultValues: conciliacion || {
      id: '',
      fecha_conciliacion: getTodayISO(),
      cuenta_bancaria: '',
      nombre_cuenta: '',
      saldo_banco: 0,
      saldo_contable: 0,
      diferencia: 0,
      estado: 'PENDIENTE',
      descripcion: '',
      movimientos_bancarios: [],
      movimientos_contables: []
    }
  })

  const [movimientosTab, setMovimientosTab] = useState<'bancarios' | 'contables'>('bancarios')

  const watchedSaldoBanco = watch('saldo_banco')
  const watchedSaldoContable = watch('saldo_contable')
  const watchedEstado = watch('estado')

  // Calcular diferencia automáticamente
  useEffect(() => {
    const diferencia = watchedSaldoBanco - watchedSaldoContable
    setValue('diferencia', Math.abs(diferencia))
  }, [watchedSaldoBanco, watchedSaldoContable, setValue])

  const getEstadoColor = (estado: string) => {
    switch (estado) {
      case 'PENDIENTE':
        return 'bg-yellow-100 text-yellow-800'
      case 'CONCILIADO':
        return 'bg-green-100 text-green-800'
      case 'CON_ERRORES':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  const getEstadoIcon = (estado: string) => {
    switch (estado) {
      case 'CONCILIADO':
        return <CheckCircle className="h-4 w-4" />
      case 'CON_ERRORES':
        return <AlertCircle className="h-4 w-4" />
      default:
        return null
    }
  }

  const estaConciliado = Math.abs(watchedSaldoBanco - watchedSaldoContable) < 0.01

  const handleFormSubmit = (data: ConciliacionBancaria) => {
    const conciliacionCompleta: ConciliacionBancaria = {
      ...data,
      estado: estaConciliado ? 'CONCILIADO' : 'PENDIENTE'
    }
    onSubmit(conciliacionCompleta)
  }

  return (
    <Card className={cn('w-full bg-pres-bg', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>
            {conciliacion ? 'Editar Conciliación' : 'Nueva Conciliación'}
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
          {/* Información básica */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="fecha_conciliacion">Fecha de Conciliación *</Label>
              <Controller
                name="fecha_conciliacion"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    type="date"
                    disabled={soloLectura}
                  />
                )}
              />
              {errors.fecha_conciliacion && (
                <p className="text-sm text-red-600">{errors.fecha_conciliacion.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="cuenta_bancaria">Cuenta Bancaria *</Label>
              <Controller
                name="cuenta_bancaria"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="Ej: 123456789-0"
                    disabled={soloLectura}
                  />
                )}
              />
              {errors.cuenta_bancaria && (
                <p className="text-sm text-red-600">{errors.cuenta_bancaria.message}</p>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="nombre_cuenta">Nombre de la Cuenta *</Label>
              <Controller
                name="nombre_cuenta"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="Ej: Cuenta Ahorros Bancolombia"
                    disabled={soloLectura}
                  />
                )}
              />
              {errors.nombre_cuenta && (
                <p className="text-sm text-red-600">{errors.nombre_cuenta.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="estado">Estado</Label>
              <Controller
                name="estado"
                control={control}
                render={({ field }) => (
                  <Select
                    value={field.value}
                    onValueChange={field.onChange}
                    disabled={soloLectura}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar estado" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="PENDIENTE">PENDIENTE</SelectItem>
                      <SelectItem value="CONCILIADO">CONCILIADO</SelectItem>
                      <SelectItem value="CON_ERRORES">CON ERRORES</SelectItem>
                    </SelectContent>
                  </Select>
                )}
              />
              <div className={cn('mt-2 p-2 rounded-md', getEstadoColor(watchedEstado))}>
                <div className="flex items-center space-x-2">
                  {getEstadoIcon(watchedEstado)}
                  <Badge variant="outline" className="text-xs">
                    {watchedEstado}
                  </Badge>
                </div>
              </div>
            </div>
          </div>

          {/* Saldos */}
          <div className="border-t pt-6">
            <h3 className="text-lg font-medium mb-4">Saldos</h3>
            
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="space-y-2">
                <Label htmlFor="saldo_banco">Saldo según Banco *</Label>
                <Controller
                  name="saldo_banco"
                  control={control}
                  render={({ field }) => (
                    <div className="relative">
                      <DollarSign className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                      <Input
                        {...field}
                        type="number"
                        step="0.01"
                        placeholder="0.00"
                        disabled={soloLectura}
                        className="pl-10 text-right"
                      />
                    </div>
                  )}
                />
                {errors.saldo_banco && (
                  <p className="text-sm text-red-600">{errors.saldo_banco.message}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="saldo_contable">Saldo según Contabilidad *</Label>
                <Controller
                  name="saldo_contable"
                  control={control}
                  render={({ field }) => (
                    <div className="relative">
                      <Calculator className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                      <Input
                        {...field}
                        type="number"
                        step="0.01"
                        placeholder="0.00"
                        disabled={soloLectura}
                        className="pl-10 text-right"
                      />
                    </div>
                  )}
                />
                {errors.saldo_contable && (
                  <p className="text-sm text-red-600">{errors.saldo_contable.message}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label>Diferencia</Label>
                <div className="relative">
                  <DollarSign className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                  <Input
                    type="number"
                    step="0.01"
                    value={Math.abs(watchedSaldoBanco - watchedSaldoContable)}
                    placeholder="0.00"
                    disabled
                    readOnly
                    className={cn(
                      'pl-10 text-right bg-gray-50',
                      estaConciliado ? 'text-green-600' : 'text-red-600'
                    )}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Descripción */}
          <div className="space-y-2">
            <Label htmlFor="descripcion">Descripción</Label>
            <Controller
              name="descripcion"
              control={control}
              render={({ field }) => (
                <Textarea
                  {...field}
                  placeholder="Observaciones sobre la conciliación"
                  rows={3}
                  disabled={soloLectura}
                />
              )}
            />
            {errors.descripcion && (
              <p className="text-sm text-red-600">{errors.descripcion.message}</p>
            )}
          </div>

          {/* Movimientos */}
          <div className="border-t pt-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-medium">Movimientos</h3>
              
              <div className="flex items-center space-x-2">
                <Button
                  type="button"
                  variant={movimientosTab === 'bancarios' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setMovimientosTab('bancarios')}
                >
                  Bancarios
                </Button>
                
                <Button
                  type="button"
                  variant={movimientosTab === 'contables' ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setMovimientosTab('contables')}
                >
                  Contables
                </Button>
              </div>
            </div>

            <div className="border rounded-lg overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-sm font-medium">Fecha</th>
                    <th className="px-4 py-3 text-left text-sm font-medium">Descripción</th>
                    <th className="px-4 py-3 text-right text-sm font-medium">Débito</th>
                    <th className="px-4 py-3 text-right text-sm font-medium">Crédito</th>
                  </tr>
                </thead>
                <tbody>
                  {movimientosTab === 'bancarios' ? (
                    // Aquí irían los movimientos bancarios
                    <tr>
                      <td colSpan={4} className="text-center py-8 text-gray-500">
                        Movimientos bancarios en desarrollo...
                      </td>
                    </tr>
                  ) : (
                    // Aquí irían los movimientos contables
                    <tr>
                      <td colSpan={4} className="text-center py-8 text-gray-500">
                        Movimientos contables en desarrollo...
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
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
              disabled={loading || soloLectura}
            >
              {loading ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                  Guardando...
                </>
              ) : (
                <>
                  <Save className="h-4 w-4 mr-2" />
                  {conciliacion ? 'Actualizar' : 'Guardar'}
                </>
              )}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

export default ConciliacionForm