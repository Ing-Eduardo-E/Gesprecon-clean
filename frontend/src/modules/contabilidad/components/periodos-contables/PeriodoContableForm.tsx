/**
 * Formulario para crear/editar períodos contables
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
  Calendar,
  CheckCircle,
  Lock,
  Unlock
} from 'lucide-react'
import { getTodayISO } from '@/utils/dateUtils'
import { cn } from '@/lib/utils'

// Definición temporal del tipo hasta crear los archivos de tipos
interface PeriodoContable extends Record<string, unknown> {
  id: string
  nombre: string
  fecha_inicio: string
  fecha_fin: string
  estado: 'ABIERTO' | 'CERRADO' | 'BLOQUEADO'
  descripcion: string
  creado_por?: string
  fecha_creacion?: string
}

interface PeriodoContableFormProps {
  periodo?: PeriodoContable
  onSubmit: (data: PeriodoContable) => void
  onCancel: () => void
  loading?: boolean
  soloLectura?: boolean
  className?: string
}

const PeriodoContableForm: React.FC<PeriodoContableFormProps> = ({
  periodo,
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
    watch
  } = useForm({
    defaultValues: periodo || {
      id: '',
      nombre: '',
      fecha_inicio: getTodayISO(),
      fecha_fin: getTodayISO(),
      estado: 'ABIERTO',
      descripcion: ''
    }
  })

  const watchedEstado = watch('estado')

  const getEstadoColor = (estado: string) => {
    switch (estado) {
      case 'ABIERTO':
        return 'bg-green-100 text-green-800'
      case 'CERRADO':
        return 'bg-blue-100 text-blue-800'
      case 'BLOQUEADO':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  const getEstadoIcon = (estado: string) => {
    switch (estado) {
      case 'ABIERTO':
        return <Unlock className="h-4 w-4" />
      case 'CERRADO':
        return <CheckCircle className="h-4 w-4" />
      case 'BLOQUEADO':
        return <Lock className="h-4 w-4" />
      default:
        return null
    }
  }

  const estaAbierto = watchedEstado === 'ABIERTO'

  const handleFormSubmit = (data: PeriodoContable) => {
    onSubmit(data)
  }

  return (
    <Card className={cn('w-full bg-pres-bg', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>
            {periodo ? 'Editar Período' : 'Nuevo Período'}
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
              <Label htmlFor="nombre">Nombre del Período *</Label>
              <Controller
                name="nombre"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="Ej: Enero 2024"
                    disabled={soloLectura}
                  />
                )}
              />
              {errors.nombre && (
                <p className="text-sm text-red-600">{errors.nombre.message}</p>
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
                      <SelectItem value="ABIERTO">ABIERTO</SelectItem>
                      <SelectItem value="CERRADO">CERRADO</SelectItem>
                      <SelectItem value="BLOQUEADO">BLOQUEADO</SelectItem>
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

          {/* Fechas */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="fecha_inicio">Fecha Inicio *</Label>
              <Controller
                name="fecha_inicio"
                control={control}
                render={({ field }) => (
                  <div className="relative">
                    <Calendar className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                    <Input
                      {...field}
                      type="date"
                      disabled={soloLectura || !estaAbierto}
                      className="pl-10"
                    />
                  </div>
                )}
              />
              {errors.fecha_inicio && (
                <p className="text-sm text-red-600">{errors.fecha_inicio.message}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="fecha_fin">Fecha Fin *</Label>
              <Controller
                name="fecha_fin"
                control={control}
                render={({ field }) => (
                  <div className="relative">
                    <Calendar className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                    <Input
                      {...field}
                      type="date"
                      disabled={soloLectura || !estaAbierto}
                      className="pl-10"
                    />
                  </div>
                )}
              />
              {errors.fecha_fin && (
                <p className="text-sm text-red-600">{errors.fecha_fin.message}</p>
              )}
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
                  placeholder="Observaciones sobre el período contable"
                  rows={3}
                  disabled={soloLectura}
                />
              )}
            />
            {errors.descripcion && (
              <p className="text-sm text-red-600">{errors.descripcion.message}</p>
            )}
          </div>

          {/* Información adicional */}
          <div className="border-t pt-6">
            <h3 className="text-lg font-medium mb-4">Información Adicional</h3>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2">
                <Label htmlFor="creado_por">Creado por</Label>
                <Controller
                  name="creado_por"
                  control={control}
                  render={({ field }) => (
                    <Input
                      {...field}
                      placeholder="Nombre del usuario"
                      disabled
                      className="bg-gray-50"
                    />
                  )}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="fecha_creacion">Fecha de Creación</Label>
                <Controller
                  name="fecha_creacion"
                  control={control}
                  render={({ field }) => (
                    <div className="relative">
                      <Calendar className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
                      <Input
                        {...field}
                        type="date"
                        disabled
                        className="pl-10 bg-gray-50"
                      />
                    </div>
                  )}
                />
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
                  {periodo ? 'Actualizar' : 'Guardar'}
                </>
              )}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

export default PeriodoContableForm