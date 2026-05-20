/**
 * Formulario para crear Obligación Presupuestal (OP)
 * - Embebido en Dashboard
 * - Validación con react-hook-form + Zod
 * - Incluye botón cerrar (X)
 * - Selección de RP con validación de saldo
 * - Documento soporte obligatorio
 * - Gestión de beneficiarios heredados del RP
 * - Selector de cuotas del cronograma (opcional)
 */
import React, { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { X, Save, FileText } from 'lucide-react'
import { cn, gespreconTheme } from '@/lib/theme'
import { getTodayISO, formatISODate } from '@/utils/dateUtils'
import { useCrearOP } from '../../hooks/useCrearOP'
import { useRPDisponibles } from '../../hooks/useRPDisponibles'
import type { RPDisponible } from '../../../services/obligacionesService'
import { SelectorCuotaCronograma } from '../SelectorCuotaCronograma'
import type { CrearOPDTO, CuotaDisponible } from '../../types/op.types'
// Utilidades de fecha para evitar offset de timezone
import { toISODateString } from '@/utils/dateUtils'
import { FechaHabilPicker } from '@/modules/configuracion'

// Schema de validación Zod
const crearOPSchema = z.object({
  rp_id: z.string().min(1, 'Debe seleccionar un RP'),
  
  documento_tipo: z.enum(['FACTURA', 'CUENTA_COBRO', 'ACTA_RECEPCION', 'CERTIFICACION', 'ORDEN_SERVICIO', 'OTRO'] as const, {
    message: 'Debe seleccionar un tipo de documento'
  }),
  documento_numero: z.string()
    .min(3, 'El número de documento debe tener al menos 3 caracteres')
    .max(100, 'El número no puede exceder 100 caracteres'),
  documento_fecha: z.string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, 'Formato de fecha inválido'),
  documento_valor: z.number()
    .min(0.01, 'El valor debe ser mayor a cero')
    .or(z.string().transform(val => parseFloat(val)).pipe(z.number().min(0.01))),
  documento_concepto: z.string()
    .min(10, 'El concepto debe tener al menos 10 caracteres')
    .max(500, 'El concepto no puede exceder 500 caracteres'),
  
  objeto_obligacion: z.string()
    .min(10, 'El objeto debe tener al menos 10 caracteres')
    .max(500, 'El objeto no puede exceder 500 caracteres'),
  
  beneficiario: z.string().min(1, 'El beneficiario es requerido'),
  beneficiario_nit: z.string().min(1, 'El NIT es requerido'),
  
  valor_total: z.number()
    .min(0.01, 'El valor debe ser mayor a cero')
    .or(z.string().transform(val => parseFloat(val)).pipe(z.number().min(0.01))),
  
  observaciones: z.string().max(1000, 'Las observaciones no pueden exceder 1000 caracteres').optional(),
})

type FormData = z.infer<typeof crearOPSchema>

interface CrearOPFormProps {
  onBack: () => void
  onSuccess?: () => void
}

export const CrearOPForm: React.FC<CrearOPFormProps> = ({ onBack, onSuccess }) => {
  const { crearOP, loading } = useCrearOP()
  const { rps, loading: loadingRPs } = useRPDisponibles()
  const [selectedRP, setSelectedRP] = useState<RPDisponible | null>(null)
  const [cuotaSeleccionada, setCuotaSeleccionada] = useState<CuotaDisponible | null>(null)
  
  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors, isValid },
  } = useForm<FormData>({
    resolver: zodResolver(crearOPSchema),
    mode: 'onChange',
    defaultValues: {
      documento_tipo: 'FACTURA',
      documento_fecha: getTodayISO(),
    }
  })

  const rpId = watch('rp_id')

  // Actualizar beneficiario cuando se selecciona un RP
  useEffect(() => {
    if (rpId && rps) {
      const rp = rps.find(r => r.id.toString() === rpId)
      if (rp) {
        setSelectedRP(rp)
        setValue('beneficiario', rp.beneficiario_nombre || '')
        setValue('beneficiario_nit', rp.beneficiario_nit || '')
      }
    }
  }, [rpId, rps, setValue])

  // Actualizar valores cuando se selecciona una cuota del cronograma
  useEffect(() => {
    if (cuotaSeleccionada && selectedRP) {
      // Heredar valores de la cuota y activar validación + marcar como modificado
      // Generar número de documento automático basado en el RP y la cuota
      const numeroDocumento = `DOC-${selectedRP.numero_rp}-C${cuotaSeleccionada.numero_cuota}`
      
      setValue('documento_numero', numeroDocumento, { 
        shouldValidate: true, 
        shouldDirty: true, 
        shouldTouch: true 
      })
      setValue('valor_total', cuotaSeleccionada.valor_cuota, { 
        shouldValidate: true, 
        shouldDirty: true, 
        shouldTouch: true 
      })
      setValue('documento_valor', cuotaSeleccionada.valor_cuota, { 
        shouldValidate: true, 
        shouldDirty: true, 
        shouldTouch: true 
      })
      setValue('documento_fecha', cuotaSeleccionada.fecha_sugerida, { 
        shouldValidate: true, 
        shouldDirty: true, 
        shouldTouch: true 
      })
      setValue('documento_concepto', cuotaSeleccionada.descripcion, { 
        shouldValidate: true, 
        shouldDirty: true, 
        shouldTouch: true 
      })
      setValue('objeto_obligacion', cuotaSeleccionada.descripcion, { 
        shouldValidate: true, 
        shouldDirty: true, 
        shouldTouch: true 
      })
    }
  }, [cuotaSeleccionada, selectedRP, setValue])

  const onSubmit = async (data: FormData) => {
    const dto: CrearOPDTO = {
      rp_id: parseInt(data.rp_id),
      // Agregar cuota del cronograma si fue seleccionada
      cuota_cronograma_id: cuotaSeleccionada?.id,
      documento_tipo: data.documento_tipo,
      documento_numero: data.documento_numero,
      // ✅ Convertir fecha a ISO sin timezone
      documento_fecha: toISODateString(data.documento_fecha),
      documento_valor: typeof data.documento_valor === 'string'
        ? parseFloat(data.documento_valor)
        : data.documento_valor,
      documento_concepto: data.documento_concepto,
      objeto_obligacion: data.objeto_obligacion,
      beneficiario: data.beneficiario,
      beneficiario_nit: data.beneficiario_nit,
      valor_total: typeof data.valor_total === 'string'
        ? parseFloat(data.valor_total)
        : data.valor_total,
      observaciones: data.observaciones,
    }

    const result = await crearOP(dto)
    if (result) {
      onSuccess?.()
      onBack()
    }
  }

  return (
    <div className="space-y-6 bg-pres-bg min-h-screen p-6">
      {/* Header con botón cerrar */}
      <Card className="gesprecon-card-transparent border-0">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 rounded-full bg-red-500/20 flex items-center justify-center">
                <FileText className="w-5 h-5 text-red-400" />
              </div>
              <CardTitle className={cn(gespreconTheme.text.title, "text-xl")}>
                Nueva Obligación Presupuestal
              </CardTitle>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={onBack}
              className="h-8 w-8 p-0"
              type="button"
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
          <p className={gespreconTheme.text.description}>
            Crear una nueva OP asociada a un Registro Presupuestal existente
          </p>
        </CardHeader>
      </Card>

      {/* Formulario */}
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {/* Selección de RP */}
        <Card className="gesprecon-card-transparent border-0">
          <CardHeader>
            <CardTitle className="text-lg">Registro Presupuestal</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="rp_id">RP Origen *</Label>
              <Select
                onValueChange={(value) => setValue('rp_id', value)}
                disabled={loadingRPs}
              >
                <SelectTrigger id="rp_id">
                  <SelectValue placeholder="Seleccione un Registro Presupuestal" />
                </SelectTrigger>
                <SelectContent>
                  {rps?.map((rp) => (
                    <SelectItem key={rp.id} value={rp.id.toString()}>
                      {rp.numero_rp} - {rp.beneficiario_nombre} - ${rp.valor_contrato?.toLocaleString('es-CO')}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.rp_id && (
                <p className="text-sm text-red-500">{errors.rp_id.message}</p>
              )}
            </div>

            {selectedRP && (
              <div className="p-4 bg-blue-50 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800 rounded-lg space-y-2 transition-colors">
                <p className="text-sm font-semibold text-blue-900 dark:text-blue-200">Información del RP</p>
                <div className="grid grid-cols-2 gap-2 text-sm text-blue-800 dark:text-blue-300">
                  <div>
                    <span className="font-medium">Número:</span> {selectedRP.numero_rp}
                  </div>
                  <div>
                    <span className="font-medium">Valor:</span> ${selectedRP.valor_contrato?.toLocaleString('es-CO')}
                  </div>
                  <div className="col-span-2">
                    <span className="font-medium">Beneficiario:</span> {selectedRP.beneficiario_nombre}
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Selector de Cuota del Cronograma */}
        {selectedRP && (
          <SelectorCuotaCronograma
            rpId={selectedRP.id}
            onSeleccionarCuota={setCuotaSeleccionada}
          />
        )}

        {/* Información de la cuota seleccionada */}
        {cuotaSeleccionada && (
          <Card className="bg-green-50 dark:bg-green-950/30 border-green-200 dark:border-green-800 transition-colors">
            <CardContent className="p-4">
              <p className="text-sm font-semibold text-green-900 dark:text-green-200 mb-2">
                ✅ Cuota Seleccionada: {cuotaSeleccionada.descripcion}
              </p>
              <div className="grid grid-cols-3 gap-2 text-sm text-green-800 dark:text-green-300">
                <div>
                  <span className="font-medium">Valor Sugerido:</span>
                  <br />
                  ${cuotaSeleccionada.valor_cuota.toLocaleString('es-CO')}
                </div>
                <div>
                  <span className="font-medium">Fecha Sugerida:</span>
                  <br />
                  {formatISODate(cuotaSeleccionada.fecha_sugerida, {
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric'
                  })}
                </div>
                <div>
                  <span className="font-medium">Porcentaje:</span>
                  <br />
                  {cuotaSeleccionada.porcentaje_cuota.toFixed(2)}%
                </div>
              </div>
              <p className="text-xs text-green-700 dark:text-green-400 mt-2">
                💡 Puedes modificar estos valores manualmente si es necesario
              </p>
            </CardContent>
          </Card>
        )}

        {/* Documento Soporte */}
        <Card className="gesprecon-card-transparent border-0">
          <CardHeader>
            <CardTitle className="text-lg">Documento Soporte</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="documento_tipo">Tipo de Documento *</Label>
                <Select
                  onValueChange={(value) => setValue('documento_tipo', value as FormData['documento_tipo'])}
                  defaultValue="FACTURA"
                >
                  <SelectTrigger id="documento_tipo">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="FACTURA">Factura</SelectItem>
                    <SelectItem value="CUENTA_COBRO">Cuenta de Cobro</SelectItem>
                    <SelectItem value="ACTA_RECEPCION">Acta de Recepción</SelectItem>
                    <SelectItem value="CERTIFICACION">Certificación</SelectItem>
                    <SelectItem value="ORDEN_SERVICIO">Orden de Servicio</SelectItem>
                    <SelectItem value="OTRO">Otro</SelectItem>
                  </SelectContent>
                </Select>
                {errors.documento_tipo && (
                  <p className="text-sm text-red-500">{errors.documento_tipo.message}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="documento_numero">Número de Documento *</Label>
                <Input
                  id="documento_numero"
                  {...register('documento_numero')}
                  placeholder="Ej: FAC-2025-001"
                />
                {errors.documento_numero && (
                  <p className="text-sm text-red-500">{errors.documento_numero.message}</p>
                )}
              </div>

              <div className="space-y-2">
                <FechaHabilPicker
                  label="Fecha del Documento *"
                  value={watch('documento_fecha') || ''}
                  onChange={(val) => setValue('documento_fecha', val)}
                  soloHabiles={true}
                  error={errors.documento_fecha?.message}
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="documento_valor">Valor del Documento *</Label>
                <Input
                  id="documento_valor"
                  type="number"
                  step="0.01"
                  {...register('documento_valor', { valueAsNumber: true })}
                  placeholder="0.00"
                />
                {errors.documento_valor && (
                  <p className="text-sm text-red-500">{errors.documento_valor.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="documento_concepto">Concepto del Documento *</Label>
              <Textarea
                id="documento_concepto"
                {...register('documento_concepto')}
                placeholder="Descripción detallada del documento..."
                rows={3}
              />
              {errors.documento_concepto && (
                <p className="text-sm text-red-500">{errors.documento_concepto.message}</p>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Datos de la Obligación */}
        <Card className="gesprecon-card-transparent border-0">
          <CardHeader>
            <CardTitle className="text-lg">Datos de la Obligación</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="objeto_obligacion">Objeto de la Obligación *</Label>
              <Textarea
                id="objeto_obligacion"
                {...register('objeto_obligacion')}
                placeholder="Descripción del bien o servicio recibido..."
                rows={3}
              />
              {errors.objeto_obligacion && (
                <p className="text-sm text-red-500">{errors.objeto_obligacion.message}</p>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="beneficiario">Beneficiario *</Label>
                <Input
                  id="beneficiario"
                  {...register('beneficiario')}
                  readOnly
                  className="bg-pres-bg-inset"
                />
                {errors.beneficiario && (
                  <p className="text-sm text-red-500">{errors.beneficiario.message}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="beneficiario_nit">NIT Beneficiario *</Label>
                <Input
                  id="beneficiario_nit"
                  {...register('beneficiario_nit')}
                  readOnly
                  className="bg-pres-bg-inset"
                />
                {errors.beneficiario_nit && (
                  <p className="text-sm text-red-500">{errors.beneficiario_nit.message}</p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="valor_total">Valor Total de la Obligación *</Label>
                <Input
                  id="valor_total"
                  type="number"
                  step="0.01"
                  {...register('valor_total', { valueAsNumber: true })}
                  placeholder="0.00"
                />
                {errors.valor_total && (
                  <p className="text-sm text-red-500">{errors.valor_total.message}</p>
                )}
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="observaciones">Observaciones</Label>
              <Textarea
                id="observaciones"
                {...register('observaciones')}
                placeholder="Observaciones adicionales (opcional)..."
                rows={2}
              />
              {errors.observaciones && (
                <p className="text-sm text-red-500">{errors.observaciones.message}</p>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Botones de acción */}
        <div className="flex justify-end space-x-3">
          <Button
            type="button"
            variant="outline"
            onClick={onBack}
            disabled={loading}
          >
            <X className="w-4 h-4 mr-2" />
            Cancelar
          </Button>
          <Button type="submit" disabled={loading || !isValid}>
            <Save className="w-4 h-4 mr-2" />
            {loading ? 'Creando...' : 'Crear Obligación Presupuestal'}
          </Button>
        </div>
      </form>
    </div>
  )
}

export default CrearOPForm
