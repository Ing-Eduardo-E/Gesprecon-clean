/**
 * Formulario para crear/editar cuentas del plan contable
 */

import React, { useState, useEffect } from 'react'
import { useForm, Controller } from 'react-hook-form'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { 
  Save,
  X
} from 'lucide-react'
import { cn } from '@/lib/utils'

interface CuentaPadreOption {
  id: string
  codigo_completo: string
  nombre_cuenta: string
}

interface PlanCuentasFormProps {
  cuenta?: Record<string, unknown>
  onSubmit: (data: Record<string, unknown>) => void
  onCancel: () => void
  loading?: boolean
  soloLectura?: boolean
  cuentasPadre?: CuentaPadreOption[]
  className?: string
}

const PlanCuentasForm: React.FC<PlanCuentasFormProps> = ({
  cuenta,
  onSubmit,
  onCancel,
  loading = false,
  soloLectura = false,
  cuentasPadre = [],
  className
}) => {
  const {
    control,
    handleSubmit,
    formState: { errors },
    setValue,
    watch,
    reset
  } = useForm({
    defaultValues: cuenta || {
      codigo: '',
      nombre_cuenta: '',
      nivel: 1,
      clase: '1',
      grupo: '',
      subgrupo: '',
      cuenta: '',
      subcuenta: '',
      auxiliar: '',
      cuenta_padre: '',
      naturaleza: 'DEUDORA',
      tipo_cuenta: 'BALANCE',
      exige_nit: false,
      exige_centro_costo: false,
      exige_documento_referencia: false,
      permite_movimientos: true,
      es_cuenta_consolidadora: false,
      es_cuenta_ajuste: false,
      nicsp_referencia: '',
      cgn_referencia: '',
      descripcion: '',
      moneda_funcional: 'COP',
      permite_auxiliares: false,
      maximo_auxiliares: 0
    }
  })

  const watchedClase = watch('clase')
  const watchedNivel = watch('nivel')
  const watchedNaturaleza = watch('naturaleza')

  // Efectos secundarios
  useEffect(() => {
    if (watchedClase) {
      // Determinar naturaleza según clase
      const naturalezaPorDefecto = {
        '1': 'DEUDORA',
        '2': 'ACREEDORA',
        '3': 'ACREEDORA',
        '4': 'ACREEDORA',
        '5': 'DEUDORA',
        '6': 'DEUDORA',
        '7': 'DEUDORA',
        '8': 'NEUTRAL'
      }[watchedClase]

      if (!watch('naturaleza') || watchedNaturaleza !== naturalezaPorDefecto) {
        setValue('naturaleza', naturalezaPorDefecto)
      }
    }
  }, [watchedClase, setValue, watch])

  useEffect(() => {
    if (watchedNivel) {
      // Determinar si es cuenta mayor según nivel
      const esCuentaMayor = watchedNivel <= 3
      setValue('es_cuenta_consolidadora', esCuentaMayor)
      setValue('permite_movimientos', !esCuentaMayor)
    }
  }, [watchedNivel, setValue])

  const getNaturalezaColor = (naturaleza: string) => {
    switch (naturaleza) {
      case 'DEUDORA':
        return 'text-blue-600 bg-blue-50'
      case 'ACREEDORA':
        return 'text-red-600 bg-red-50'
      case 'MIXTA':
        return 'text-purple-600 bg-purple-50'
      default:
        return 'text-gray-600 bg-gray-50'
    }
  }

  const getClaseDescripcion = (clase: string) => {
    switch (clase) {
      case '1':
        return '1 - ACTIVOS'
      case '2':
        return '2 - PASIVOS'
      case '3':
        return '3 - PATRIMONIO'
      case '4':
        return '4 - INGRESOS'
      case '5':
        return '5 - GASTOS'
      case '6':
        return '6 - COSTOS DE VENTAS'
      case '7':
        return '7 - RESULTADOS DE EJERCICIOS ANTERIORES'
      case '8':
        return '8 - CUENTAS DE ORDEN'
      default:
        return ''
    }
  }

  const generarCodigo = () => {
    const clase = watch('clase')
    const grupo = watch('grupo') || '00'
    const subgrupo = watch('subgrupo') || '00'
    const cuenta = watch('cuenta') || '00'
    const subcuenta = watch('subcuenta') || ''
    
    const codigo = `${clase}${grupo}${subgrupo}${cuenta}${subcuenta}`
    setValue('codigo_completo', codigo)
    
    return codigo
  }

  const handleFormSubmit = (data: Record<string, unknown>) => {
    // Generar código completo si no existe
    if (!data.codigo_completo) {
      data.codigo_completo = generarCodigo()
    }
    
    onSubmit(data)
  }

  return (
    <Card className={cn('w-full bg-pres-bg', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>
            {cuenta ? 'Editar Cuenta' : 'Nueva Cuenta'}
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
              <Label htmlFor="clase">Clase de Cuenta *</Label>
              <Controller
                name="clase"
                control={control}
                render={({ field }) => (
                  <Select
                    value={field.value}
                    onValueChange={field.onChange}
                    disabled={soloLectura}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar clase" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="1">{getClaseDescripcion('1')}</SelectItem>
                      <SelectItem value="2">{getClaseDescripcion('2')}</SelectItem>
                      <SelectItem value="3">{getClaseDescripcion('3')}</SelectItem>
                      <SelectItem value="4">{getClaseDescripcion('4')}</SelectItem>
                      <SelectItem value="5">{getClaseDescripcion('5')}</SelectItem>
                      <SelectItem value="6">{getClaseDescripcion('6')}</SelectItem>
                      <SelectItem value="7">{getClaseDescripcion('7')}</SelectItem>
                      <SelectItem value="8">{getClaseDescripcion('8')}</SelectItem>
                    </SelectContent>
                  </Select>
                )}
              />
              {errors.clase && (
                <p className="text-sm text-red-600">{String(errors.clase.message)}</p>
              )}
            </div>

            <div className="space-y-2">
              <Label htmlFor="nombre_cuenta">Nombre de la Cuenta *</Label>
              <Controller
                name="nombre_cuenta"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="Ej: Caja General"
                    disabled={soloLectura}
                  />
                )}
              />
              {errors.nombre_cuenta && (
                <p className="text-sm text-red-600">{String(errors.nombre_cuenta.message)}</p>
              )}
            </div>

            <div className="space-y-2 md:col-span-2">
              <Label htmlFor="descripcion">Descripción</Label>
              <Controller
                name="descripcion"
                control={control}
                render={({ field }) => (
                  <Textarea
                    {...field}
                    placeholder="Descripción detallada de la cuenta"
                    rows={3}
                    disabled={soloLectura}
                  />
                )}
              />
              {errors.descripcion && (
                <p className="text-sm text-red-600">{String(errors.descripcion.message)}</p>
              )}
            </div>
          </div>

          {/* Estructura del código */}
        <div className="border-t pt-6">
          <h3 className="text-lg font-medium mb-4">Estructura del Código</h3>
          
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
            <div className="space-y-2">
              <Label htmlFor="grupo">Grupo</Label>
              <Controller
                name="grupo"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="00"
                    maxLength={2}
                    disabled={soloLectura}
                  />
                )}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="subgrupo">Subgrupo</Label>
              <Controller
                name="subgrupo"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="00"
                    maxLength={2}
                    disabled={soloLectura}
                  />
                )}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="cuenta">Cuenta</Label>
              <Controller
                name="cuenta"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="00"
                    maxLength={2}
                    disabled={soloLectura}
                  />
                )}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="subcuenta">Subcuenta</Label>
              <Controller
                name="subcuenta"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder="0"
                    maxLength={1}
                    disabled={soloLectura}
                  />
                )}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="auxiliar">Auxiliar</Label>
              <Controller
                name="auxiliar"
                control={control}
                render={({ field }) => (
                  <Input
                    {...field}
                    placeholder=""
                    maxLength={10}
                    disabled={soloLectura}
                  />
                )}
              />
            </div>
          </div>

          <div className="mt-4">
            <Button
              type="button"
              variant="outline"
              onClick={generarCodigo}
              disabled={soloLectura}
              className="w-full"
            >
              Generar Código
            </Button>
          </div>

          <div className="space-y-2">
            <Label htmlFor="codigo_completo">Código Completo</Label>
            <Controller
              name="codigo_completo"
              control={control}
              render={({ field }) => (
                <Input
                  {...field}
                  placeholder="Ej: 11050501"
                  disabled={soloLectura}
                  className="font-mono"
                />
              )}
            />
            {errors.codigo_completo && (
              <p className="text-sm text-red-600">{errors.codigo_completo.message}</p>
            )}
          </div>
        </div>

        {/* Configuración contable */}
        <div className="border-t pt-6">
          <h3 className="text-lg font-medium mb-4">Configuración Contable</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="naturaleza">Naturaleza</Label>
              <Controller
                name="naturaleza"
                control={control}
                render={({ field }) => (
                  <Select
                    value={field.value}
                    onValueChange={field.onChange}
                    disabled={soloLectura}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar naturaleza" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="DEUDORA">DEUDORA</SelectItem>
                      <SelectItem value="ACREEDORA">ACREEDORA</SelectItem>
                      <SelectItem value="MIXTA">MIXTA</SelectItem>
                    </SelectContent>
                  </Select>
                )}
              />
              <div className={cn('mt-2 p-2 rounded-md', getNaturalezaColor(watchedNaturaleza))}>
                <Badge variant="outline" className="text-xs">
                  {watchedNaturaleza}
                </Badge>
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="tipo_cuenta">Tipo de Cuenta</Label>
              <Controller
                name="tipo_cuenta"
                control={control}
                render={({ field }) => (
                  <Select
                    value={field.value}
                    onValueChange={field.onChange}
                    disabled={soloLectura}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccionar tipo" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="BALANCE">BALANCE</SelectItem>
                      <SelectItem value="RESULTADO">RESULTADO</SelectItem>
                      <SelectItem value="ORDEN">ORDEN</SelectItem>
                    </SelectContent>
                  </Select>
                )}
              />
            </div>
          </div>

          <div className="space-y-4">
            <div className="flex items-center space-x-2">
              <Controller
                name="exige_nit"
                control={control}
                render={({ field }) => (
                  <Switch
                    checked={field.value}
                    onCheckedChange={field.onChange}
                    disabled={soloLectura}
                  />
                )}
              />
              <Label htmlFor="exige_nit">Exige NIT</Label>
            </div>

            <div className="flex items-center space-x-2">
              <Controller
                name="exige_centro_costo"
                control={control}
                render={({ field }) => (
                  <Switch
                    checked={field.value}
                    onCheckedChange={field.onChange}
                    disabled={soloLectura}
                  />
                )}
              />
              <Label htmlFor="exige_centro_costo">Exige Centro de Costo</Label>
            </div>

            <div className="flex items-center space-x-2">
              <Controller
                name="exige_documento_referencia"
                control={control}
                render={({ field }) => (
                  <Switch
                    checked={field.value}
                    onCheckedChange={field.onChange}
                    disabled={soloLectura}
                  />
                )}
              />
              <Label htmlFor="exige_documento_referencia">Exige Documento de Referencia</Label>
            </div>

            <div className="flex items-center space-x-2">
              <Controller
                name="permite_movimientos"
                control={control}
                render={({ field }) => (
                  <Switch
                    checked={field.value}
                    onCheckedChange={field.onChange}
                    disabled={soloLectura}
                  />
                )}
              />
              <Label htmlFor="permite_movimientos">Permite Movimientos</Label>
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
                {cuenta ? 'Actualizar' : 'Guardar'}
              </>
            )}
          </Button>
        </div>
        </form>
      </CardContent>
    </Card>
  )
}


export default PlanCuentasForm
