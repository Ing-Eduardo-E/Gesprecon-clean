/**
 * Formulario simplificado para editar Registros Presupuestales
 * Solo incluye campos que realmente se pueden modificar (no heredados del CDP)
 */

import React from 'react'
import { useForm } from 'react-hook-form'
import type { SubmitHandler } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Checkbox } from '@/components/ui/checkbox'
import { Textarea } from '@/components/ui/textarea'
import { X, CheckCircle, Loader2, Calendar, Clock, CreditCard, FileText, DollarSign } from 'lucide-react'
import { FechaHabilPicker } from '@/modules/configuracion'
import type { RP, ActualizarRPData, TipoContrato, ModalidadSeleccion } from '../../types/rp.types'
import { ModalidadPago, TIPO_CONTRATO_LABELS, MODALIDAD_SELECCION_LABELS } from '../../types/rp.types'
import { toast } from 'sonner'
import CronogramDisplay from './CronogramDisplay'
import type { ElementoCronograma } from './CronogramDisplay'
import { formatearValorColombiano } from '../../../shared/utils/calculosJerarquicos'
import BeneficiarySelectionSection from './BeneficiarySelectionSection'
// Utilidades de fecha para evitar offset de timezone
import { toISODateString } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'

// Interfaz para rubros heredados del CDP (coincide con backend)
interface DetalleRubroRP {
  id: number
  rubro_presupuestal: number
  rubro_codigo: string
  rubro_nombre: string
  rubro_saldo: number
  valor: number
  porcentaje: number
}

// Schema simplificado - solo campos editables
// Campos contractuales son opcionales porque solo aplican a C1-C12, no a TP1-TP5
const editarRPSchema = z.object({
  // Información contractual (opcional para TP1-TP5, requerido para C1-C12)
  objeto_contractual: z.string().min(10, 'El objeto contractual debe tener al menos 10 caracteres'),
  tipo_contrato: z.string().optional(),
  modalidad_seleccion: z.string().optional(),
  numero_contrato: z.string().optional(),
  fecha_contrato: z.string().optional(),
  fecha_inicio_contrato: z.string().optional(),
  fecha_fin_contrato: z.string().optional(),

  // Plazo y duración
  plazo_ejecucion: z.number().min(1, 'El plazo debe ser mayor a 0').max(3650, 'El plazo no puede ser mayor a 10 años'),
  duracion_meses: z.number().min(1, 'La duración debe ser mayor a 0').max(120, 'La duración no puede ser mayor a 10 años'),

  // Valores
  valor_contrato: z.number().min(0, 'El valor del contrato no puede ser negativo'),

  // Modalidad de pago
  modalidad_pago: z.nativeEnum(ModalidadPago),
  tiene_anticipo: z.boolean(),
  valor_anticipo: z.number().min(0, 'El valor del anticipo no puede ser negativo'),
  porcentaje_anticipo: z.number().min(0, 'El porcentaje no puede ser negativo').max(100, 'El porcentaje no puede ser mayor a 100'),

  // Clasificación
  es_nomina: z.boolean(),

  // Beneficiario - Opcional en el schema, validación manual en submit
  // Acepta 0 (no seleccionado), undefined, o un número positivo (ID válido)
  beneficiario_id: z.number().min(0).optional(),

  // Observaciones
  observaciones: z.string().optional()
})

type EditarRPFormData = z.infer<typeof editarRPSchema>

interface EditarRPFormProps {
  rp: RP
  onSubmit: (data: ActualizarRPData) => Promise<void>
  onCancel: () => void
  loading?: boolean
}

export const EditarRPForm: React.FC<EditarRPFormProps> = ({
  rp,
  onSubmit,
  onCancel,
  loading = false
}) => {
  // Estado para manejar el cronograma
  const [cronogramaActual, setCronogramaActual] = React.useState<ElementoCronograma[]>(() => {
    // Convertir cronograma del RP al formato esperado por CronogramDisplay
    return rp.cronograma_pagos?.map(cuota => ({
      numero_cuota: Number(cuota.numero_cuota),
      fecha_pago: cuota.fecha_pago,
      valor_cuota: Number(cuota.valor_cuota),
      concepto: cuota.concepto,
      descripcion: cuota.descripcion || cuota.concepto,
      porcentaje: Number(cuota.porcentaje)
    })) || []
  })

  // Estado para el beneficiario pre-seleccionado
  // Usar beneficiario_info del serializer que tiene el objeto completo
  const beneficiarioInicial = React.useMemo(() => {
    // beneficiario_info es un campo añadido por el serializer del backend.
    // No está tipado en RP, así que accedemos vía Record para evitar `any`.
    const beneficiarioInfo = (rp as unknown as Record<string, unknown>).beneficiario_info as
      | Record<string, unknown>
      | undefined

    if (beneficiarioInfo) {
      return beneficiarioInfo
    }

    // Fallback: Construir objeto sintético con los campos disponibles
    if (rp.beneficiario_nombre || rp.beneficiario_documento) {
      return {
        id: typeof rp.beneficiario === 'number' ? rp.beneficiario : parseInt(rp.beneficiario_id),
        nombre_completo: rp.beneficiario_nombre,
        razon_social: undefined,
        numero_identificacion: rp.beneficiario_documento,
        tipo_beneficiario: undefined,
        email: undefined,
        telefono: undefined
      } as Record<string, unknown>
    }

    return null
  }, [rp.beneficiario, rp.beneficiario_id, rp.beneficiario_nombre, rp.beneficiario_documento])

  // Estado para manejar rubros editables (solo si está en BORRADOR)
  const [rubrosEditables, setRubrosEditables] = React.useState<DetalleRubroRP[]>(() => {
    return rp.detalles_rubro?.map(rubro => ({ ...rubro })) || []
  })

  const {
    register,
    handleSubmit,
    control,
    watch,
    setValue,
    formState: { isValid, isDirty, errors }
  } = useForm<EditarRPFormData>({
    resolver: zodResolver(editarRPSchema),
    mode: 'onChange',
    defaultValues: {
      objeto_contractual: rp.objeto_contractual || '',
      tipo_contrato: rp.tipo_contrato || '',
      modalidad_seleccion: rp.modalidad_seleccion || '',
      numero_contrato: rp.numero_contrato || '',
      fecha_contrato: rp.fecha_contrato ? rp.fecha_contrato.split('T')[0] : '',
      fecha_inicio_contrato: rp.fecha_inicio_contrato ? rp.fecha_inicio_contrato.split('T')[0] : '',
      fecha_fin_contrato: rp.fecha_fin_contrato ? rp.fecha_fin_contrato.split('T')[0] : '',
      plazo_ejecucion: rp.plazo_ejecucion && Number(rp.plazo_ejecucion) > 0 ? Number(rp.plazo_ejecucion) : 30,
      duracion_meses: rp.duracion_meses && Number(rp.duracion_meses) > 0 ? Number(rp.duracion_meses) : 1,
      valor_contrato: Number(rp.valor_contrato) || 0,
      modalidad_pago: rp.modalidad_pago || ModalidadPago.MENSUAL,
      tiene_anticipo: Boolean(rp.tiene_anticipo),
      valor_anticipo: Number(rp.valor_anticipo) || 0,
      porcentaje_anticipo: Number(rp.porcentaje_anticipo) || 0,
      beneficiario_id: rp.beneficiario?.id ? Number(rp.beneficiario.id) : 0,
      es_nomina: Boolean(rp.es_nomina),
      observaciones: rp.observaciones || ''
    }
  })

  const tieneAnticipo = watch('tiene_anticipo')

  // Verificar si el RP es contractual (C1-C12) o no contractual (TP1-TP5)
  // Debe verificar tipo_pago porque un RP puede ser NO_CONTRACTUAL pero tener tipo_pago C12 (Otros)
  const esContractual = rp.tipo_pago && !rp.tipo_pago.startsWith('TP')

  // Función para manejar cambios en el cronograma
  const handleCronogramaChange = (nuevoCronograma: ElementoCronograma[]) => {
    setCronogramaActual(nuevoCronograma)
  }

  // Función para manejar cambios en valores de rubros
  const handleRubroValorChange = (rubroId: number, nuevoValor: number) => {
    const valorContrato = Number(rp.valor_contrato)
    setRubrosEditables(prev =>
      prev.map(rubro =>
        rubro.id === rubroId
          ? {
            ...rubro,
            valor: nuevoValor,
            porcentaje: valorContrato > 0
              ? (nuevoValor / valorContrato) * 100
              : 0
          }
          : rubro
      )
    )
  }

  // Calcular total de rubros editables
  const totalRubros = rubrosEditables.reduce(
    (sum, rubro) => sum + Number(rubro.valor),
    0
  )

  // Verificar si hay diferencia entre total de rubros y valor del contrato
  const diferenciaTotalRubros = totalRubros - Number(rp.valor_contrato)
  const hayDiferenciaRubros = Math.abs(diferenciaTotalRubros) > 0.01

  // Función para manejar el submit del formulario
  const onSubmitForm: SubmitHandler<EditarRPFormData> = async (data) => {
    
    try {
      // Validación condicional para RPs contractuales (C1-C12)
      if (esContractual) {
        const camposFaltantes: string[] = []

        if (!data.tipo_contrato || data.tipo_contrato.trim() === '') {
          camposFaltantes.push('Tipo de Contrato')
        }
        if (!data.modalidad_seleccion || data.modalidad_seleccion.trim() === '') {
          camposFaltantes.push('Modalidad de Selección')
        }
        if (!data.numero_contrato || data.numero_contrato.trim() === '') {
          camposFaltantes.push('Número de Contrato')
        }
        if (!data.fecha_inicio_contrato || data.fecha_inicio_contrato.trim() === '') {
          camposFaltantes.push('Fecha de Inicio')
        }
        if (!data.fecha_fin_contrato || data.fecha_fin_contrato.trim() === '') {
          camposFaltantes.push('Fecha de Fin')
        }

        if (camposFaltantes.length > 0) {
          toast.error('Campos requeridos faltantes', {
            description: `Para RPs contractuales (C1-C12) son requeridos: ${camposFaltantes.join(', ')}`,
            duration: 5000
          })
          return
        }
      }

      // Validar beneficiario - Requerido siempre, debe ser un ID válido
      if (!data.beneficiario_id || data.beneficiario_id <= 0) {
        toast.error('Beneficiario requerido', {
          description: 'Debe seleccionar un beneficiario válido para el Registro Presupuestal',
          duration: 5000
        })
        return
      }

      // Preparar datos actualizados incluyendo cronograma y rubros
      // IMPORTANTE: Solo enviar campos que el backend acepta en ActualizarRPSerializer
      const datosActualizados: ActualizarRPData = {
        // Mapear objeto_contractual -> objeto_contrato (backend field)
        objeto_contrato: data.objeto_contractual,

        // Campos contractuales (solo si tienen valor)
        ...(data.tipo_contrato && { tipo_contrato: data.tipo_contrato as TipoContrato }),
        ...(data.modalidad_seleccion && { modalidad_seleccion: data.modalidad_seleccion as ModalidadSeleccion }),
        ...(data.numero_contrato && { numero_contrato: data.numero_contrato }),
        // ✅ fecha_inicio_contrato y fecha_fin_contrato - Convertir a ISO sin timezone
        ...(data.fecha_inicio_contrato && { fecha_inicio_contrato: toISODateString(data.fecha_inicio_contrato) }),
        ...(data.fecha_fin_contrato && { fecha_fin_contrato: toISODateString(data.fecha_fin_contrato) }),
        
        // Valores
        valor_contrato: data.valor_contrato,
        
        // Beneficiario (mapear beneficiario_id -> beneficiario)
        beneficiario: data.beneficiario_id,
        
        // Clasificación
        es_nomina: data.es_nomina,
        
        // Observaciones
        ...(data.observaciones && { observaciones: data.observaciones }),
        
        // Control de cronograma
        tiene_cronograma: cronogramaActual.length > 0,
      }

      await onSubmit(datosActualizados)
      toast.success('Registro Presupuestal actualizado exitosamente')
    } catch (error) {
      logger.error('Error actualizando RP:', error)
      toast.error('Error al actualizar el Registro Presupuestal')
    }
  }

  return (
    <div className="space-y-4 bg-pres-bg min-h-screen p-6 transition-colors">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-pres-text transition-colors">Editar Registro Presupuestal</h2>
          <p className="text-sm text-pres-text-secondary transition-colors">{rp.numero_rp} - Vigencia {rp.vigencia_fiscal}</p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={onCancel}
          className="h-8 w-8 p-0 hover:bg-red-50 dark:hover:bg-red-900/20 hover:border-red-300 dark:hover:border-red-700 transition-all"
          title="Cerrar formulario"
        >
          <X className="h-4 w-4" />
        </Button>
      </div>

      {/* Información no editable - Solo datos heredados del CDP */}
      <Card className="border-blue-200 dark:border-blue-800/50 bg-blue-50 dark:bg-blue-950/20 transition-colors">
        <CardHeader>
          <CardTitle className="text-lg text-blue-800 dark:text-blue-300 transition-colors">Información del CDP (No Editable)</CardTitle>
          <CardDescription className="text-blue-700 dark:text-blue-400 transition-colors">
            Estos datos provienen del CDP y no se pueden modificar
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div>
              <Label className="text-blue-700 dark:text-blue-400 font-medium">Número RP</Label>
              <p className="text-blue-900 dark:text-blue-200 bg-white dark:bg-pres-bg-card p-2 rounded border border-blue-200 dark:border-blue-800/50 font-mono transition-colors">{rp.numero_rp}</p>
            </div>
            <div>
              <Label className="text-blue-700 dark:text-blue-400 font-medium">Valor Total CDPs</Label>
              <p className="text-blue-900 dark:text-blue-200 bg-white dark:bg-pres-bg-card p-2 rounded border border-blue-200 dark:border-blue-800/50 transition-colors">
                {formatearValorColombiano(rp.valor_total_cdps || 0)}
              </p>
            </div>
            <div>
              <Label className="text-blue-700 dark:text-blue-400 font-medium">Vigencia Fiscal</Label>
              <p className="text-blue-900 dark:text-blue-200 bg-white dark:bg-pres-bg-card p-2 rounded border border-blue-200 dark:border-blue-800/50 transition-colors">{rp.vigencia_fiscal}</p>
            </div>
          </div>
          <div className="text-xs text-blue-700 dark:text-blue-400 mt-2 transition-colors">
            <strong>Nota:</strong> El número de RP, valor de CDPs y vigencia fiscal no se pueden modificar
          </div>
        </CardContent>
      </Card>

      {/* Rubros Presupuestales (heredados del CDP) */}
      {rp.detalles_rubro && rp.detalles_rubro.length > 0 && (
        <Card className="border-indigo-200 dark:border-indigo-800/50 bg-indigo-50 dark:bg-indigo-950/20 transition-colors">
          <CardHeader>
            <CardTitle className="text-lg text-indigo-800 dark:text-indigo-300 transition-colors">📊 Rubros Presupuestales</CardTitle>
            <CardDescription className="text-indigo-700 dark:text-indigo-400 transition-colors">
              {rp.estado === 'BORRADOR'
                ? 'Rubros heredados del CDP - Puedes ajustar los valores mientras esté en BORRADOR'
                : 'Rubros heredados automáticamente del CDP - No modificables (RP expedido)'
              }
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="bg-white dark:bg-pres-bg-card rounded-lg border border-indigo-200 dark:border-indigo-800/50 overflow-hidden transition-colors">
              <table className="w-full text-sm">
                <thead className="bg-indigo-100 dark:bg-indigo-900/30 border-b border-indigo-200 dark:border-indigo-800/50">
                  <tr>
                    <th className="text-left py-2 px-3 font-semibold text-indigo-900 dark:text-indigo-300">Código</th>
                    <th className="text-left py-2 px-3 font-semibold text-indigo-900 dark:text-indigo-300">Nombre del Rubro</th>
                    <th className="text-right py-2 px-3 font-semibold text-indigo-900 dark:text-indigo-300">Valor Comprometido</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-indigo-100 dark:divide-indigo-800/50">
                  {rubrosEditables.map((rubro: DetalleRubroRP, index: number) => (
                    <tr key={rubro.id || index} className="hover:bg-indigo-50/50 dark:hover:bg-indigo-900/20">
                      <td className="py-2 px-3 text-indigo-900 dark:text-indigo-200 font-mono text-xs">
                        {rubro.rubro_codigo}
                      </td>
                      <td className="py-2 px-3 text-indigo-900 dark:text-indigo-200">
                        {rubro.rubro_nombre}
                      </td>
                      <td className="py-2 px-3 text-right text-indigo-900 dark:text-indigo-200">
                        {rp.estado === 'BORRADOR' ? (
                          <Input
                            type="number"
                            step="0.01"
                            min="0"
                            value={rubro.valor}
                            onChange={(e) => handleRubroValorChange(rubro.id, Number(e.target.value))}
                            className="text-right font-medium max-w-[150px] ml-auto"
                          />
                        ) : (
                          <span className="font-medium">
                            {formatearValorColombiano(Number(rubro.valor))}
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot className="bg-indigo-100 dark:bg-indigo-900/30 border-t-2 border-indigo-300 dark:border-indigo-700">
                  <tr>
                    <td colSpan={2} className="py-2 px-3 font-bold text-indigo-900 dark:text-indigo-200">
                      TOTAL
                    </td>
                    <td className="py-2 px-3 text-right font-bold text-indigo-900 dark:text-indigo-200">
                      {formatearValorColombiano(totalRubros)}
                    </td>

                  </tr>
                  {hayDiferenciaRubros && rp.estado === 'BORRADOR' && (
                    <tr className="bg-yellow-100 dark:bg-yellow-900/20 border-t border-yellow-300 dark:border-yellow-700">
                      <td colSpan={4} className="py-2 px-3 text-center text-yellow-800 dark:text-yellow-300">
                        ⚠️ Diferencia: {formatearValorColombiano(diferenciaTotalRubros)}
                        {diferenciaTotalRubros > 0 ? ' (excede al contrato)' : ' (falta para cuadrar)'}
                        <br />
                        <span className="text-xs">
                          La suma de rubros debe coincidir con el valor del contrato ({formatearValorColombiano(Number(rp.valor_contrato))})
                        </span>
                      </td>
                    </tr>
                  )}
                </tfoot>
              </table>
            </div>

            {/* Información adicional */}
            <div className="mt-3 p-3 bg-indigo-100 dark:bg-indigo-900/20 rounded-lg border border-indigo-200 dark:border-indigo-800/50 transition-colors">
              <p className="text-xs text-indigo-800 dark:text-indigo-300">
                <strong>Nota:</strong>
                {rp.estado === 'BORRADOR'
                  ? ' Los rubros fueron heredados del CDP pero puedes ajustar sus valores mientras el RP esté en BORRADOR. Una vez expedido, no podrás modificarlos.'
                  : ' Los rubros presupuestales fueron heredados automáticamente del CDP y no se pueden modificar después de expedir el RP.'
                }
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Formulario de campos editables */}
      <form onSubmit={handleSubmit(onSubmitForm)} className="space-y-4">

        {/* Sección 1: Información Básica del Contrato - Solo para CONTRACTUALES */}
        {esContractual && (
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <FileText className="h-5 w-5 text-green-600" />
                Información Básica del Contrato
              </CardTitle>
              <CardDescription>
                Descripción y clasificación del contrato
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label htmlFor="objeto_contractual">Objeto Contractual *</Label>
                <Textarea
                  id="objeto_contractual"
                  {...register('objeto_contractual')}
                  placeholder="Descripción detallada del objeto del contrato"
                  rows={3}
                  className="resize-none"
                />
                {errors.objeto_contractual && (
                  <p className="text-sm text-red-500 mt-1">
                    {errors.objeto_contractual.message}
                  </p>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="tipo_contrato">Tipo de Contrato *</Label>
                  <Select
                    value={watch('tipo_contrato')}
                    onValueChange={(value) => setValue('tipo_contrato', value as TipoContrato)}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {Object.entries(TIPO_CONTRATO_LABELS).map(([key, label]) => (
                        <SelectItem key={key} value={key}>
                          {label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {errors.tipo_contrato && (
                    <p className="text-sm text-red-500 mt-1">
                      {errors.tipo_contrato.message}
                    </p>
                  )}
                </div>

                <div>
                  <Label htmlFor="modalidad_seleccion">Modalidad de Selección *</Label>
                  <Select
                    value={watch('modalidad_seleccion')}
                    onValueChange={(value) => setValue('modalidad_seleccion', value as ModalidadSeleccion)}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {Object.entries(MODALIDAD_SELECCION_LABELS).map(([key, label]) => (
                        <SelectItem key={key} value={key}>
                          {label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {errors.modalidad_seleccion && (
                    <p className="text-sm text-red-500 mt-1">
                      {errors.modalidad_seleccion.message}
                    </p>
                  )}
                </div>
              </div>

              <div className="flex items-center space-x-2 pt-2">
                <Checkbox
                  id="es_nomina"
                  checked={watch('es_nomina')}
                  onCheckedChange={(checked) => setValue('es_nomina', checked as boolean)}
                />
                <Label htmlFor="es_nomina" className="text-sm font-normal cursor-pointer">
                  Este RP corresponde a nómina o seguridad social
                </Label>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Sección 2: Selección de Beneficiario */}
        <BeneficiarySelectionSection
          control={control as any}
          watch={watch as any}
          setValue={setValue as any}
          errors={errors as any}
          initialBeneficiario={beneficiarioInicial}
        />

        {/* Sección 3: Datos del Contrato y Fechas - Solo para CONTRACTUALES */}
        {esContractual && (
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <Calendar className="h-5 w-5 text-green-600" />
                Fechas y Números del Contrato
              </CardTitle>
              <CardDescription>
                Información de perfeccionamiento y ejecución del contrato
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="numero_contrato">Número de Contrato *</Label>
                  <Input
                    id="numero_contrato"
                    {...register('numero_contrato')}
                    placeholder="Ej: CT-2025-001"
                  />
                  {errors.numero_contrato && (
                    <p className="text-sm text-red-500 mt-1">
                      {errors.numero_contrato.message}
                    </p>
                  )}
                </div>

                <div>
                  <FechaHabilPicker
                    label="Fecha de Suscripción *"
                    value={watch('fecha_contrato') || ''}
                    onChange={(val) => setValue('fecha_contrato', val)}
                    soloHabiles={true}
                    error={errors.fecha_contrato?.message}
                  />
                </div>

                <div>
                  <FechaHabilPicker
                    label="Fecha de Inicio del Contrato *"
                    value={watch('fecha_inicio_contrato') || ''}
                    onChange={(val) => setValue('fecha_inicio_contrato', val)}
                    soloHabiles={true}
                    error={errors.fecha_inicio_contrato?.message}
                  />
                </div>

                <div>
                  <FechaHabilPicker
                    label="Fecha de Finalización del Contrato *"
                    value={watch('fecha_fin_contrato') || ''}
                    onChange={(val) => setValue('fecha_fin_contrato', val)}
                    soloHabiles={true}
                    error={errors.fecha_fin_contrato?.message}
                  />
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Sección 4: Valor del Contrato */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <DollarSign className="h-5 w-5 text-purple-600" />
              Valor del Contrato
            </CardTitle>
            <CardDescription>
              Valor total adjudicado en el proceso contractual
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <Label htmlFor="valor_contrato">Valor del Contrato *</Label>
                <Input
                  id="valor_contrato"
                  type="number"
                  min="0"
                  step="0.01"
                  {...register('valor_contrato', { valueAsNumber: true })}
                  placeholder="0.00"
                />
                {errors.valor_contrato && (
                  <p className="text-sm text-red-500 mt-1">
                    {errors.valor_contrato.message}
                  </p>
                )}
                <p className="text-xs text-muted-foreground mt-1">
                  Valor total comprometido para el contrato
                </p>
              </div>

              <div className="flex flex-col justify-center">
                <div className="p-3 bg-purple-50 rounded border border-purple-200">
                  <Label className="text-purple-700 text-xs">Valor Total CDPs</Label>
                  <p className="text-purple-900 font-bold text-lg">
                    {formatearValorColombiano(rp.valor_total_cdps || 0)}
                  </p>
                  <p className="text-xs text-purple-600 mt-1">
                    {Number(watch('valor_contrato')) > Number(rp.valor_total_cdps)
                      ? '⚠️ El valor del contrato excede los CDPs'
                      : Number(watch('valor_contrato')) < Number(rp.valor_total_cdps)
                        ? `💰 Diferencia a liberar: ${formatearValorColombiano(Number(rp.valor_total_cdps) - Number(watch('valor_contrato')))}`
                        : '✓ Valores coinciden'}
                  </p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Plazo y Duración */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <Clock className="h-5 w-5 text-orange-600" />
              Plazo y Duración
            </CardTitle>
            <CardDescription>
              Cambios aquí regenerarán automáticamente el cronograma de pagos
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <Label htmlFor="plazo_ejecucion">Plazo de Ejecución (días) *</Label>
                <Input
                  id="plazo_ejecucion"
                  type="number"
                  min="1"
                  max="3650"
                  {...register('plazo_ejecucion', { valueAsNumber: true })}
                />
                {errors.plazo_ejecucion && (
                  <p className="text-sm text-red-500 mt-1">
                    {errors.plazo_ejecucion.message}
                  </p>
                )}
              </div>

              <div>
                <Label htmlFor="duracion_meses">Duración (meses) *</Label>
                <Input
                  id="duracion_meses"
                  type="number"
                  min="1"
                  max="120"
                  {...register('duracion_meses', { valueAsNumber: true })}
                />
                {errors.duracion_meses && (
                  <p className="text-sm text-red-500 mt-1">
                    {errors.duracion_meses.message}
                  </p>
                )}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Modalidad de Pago y Anticipos */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <CreditCard className="h-5 w-5 text-purple-600" />
              Modalidad de Pago y Anticipos
            </CardTitle>
            <CardDescription>
              Configuración de pagos (regenera cronograma automáticamente)
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="modalidad_pago">Modalidad de Pago *</Label>
              <Select
                value={watch('modalidad_pago')}
                onValueChange={(value) => setValue('modalidad_pago', value as ModalidadPago)}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={ModalidadPago.UNICO}>Pago Único</SelectItem>
                  <SelectItem value={ModalidadPago.MENSUAL}>Mensual</SelectItem>
                  <SelectItem value={ModalidadPago.ANTICIPO_SALDOS}>Anticipo y Saldos</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-4">
              <div className="flex items-center space-x-2">
                <Checkbox
                  id="tiene_anticipo"
                  checked={tieneAnticipo}
                  onCheckedChange={(checked) => setValue('tiene_anticipo', checked as boolean)}
                />
                <Label htmlFor="tiene_anticipo">El contrato maneja anticipo</Label>
              </div>

              {tieneAnticipo && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pl-6">
                  <div>
                    <Label htmlFor="valor_anticipo">Valor del Anticipo</Label>
                    <Input
                      id="valor_anticipo"
                      type="number"
                      min="0"
                      step="0.01"
                      {...register('valor_anticipo', { valueAsNumber: true })}
                      placeholder="0.00"
                    />
                    {errors.valor_anticipo && (
                      <p className="text-sm text-red-500 mt-1">
                        {errors.valor_anticipo.message}
                      </p>
                    )}
                  </div>

                  <div>
                    <Label htmlFor="porcentaje_anticipo">Porcentaje del Anticipo (%)</Label>
                    <Input
                      id="porcentaje_anticipo"
                      type="number"
                      min="0"
                      max="100"
                      step="0.01"
                      {...register('porcentaje_anticipo', { valueAsNumber: true })}
                      placeholder="0.00"
                    />
                    {errors.porcentaje_anticipo && (
                      <p className="text-sm text-red-500 mt-1">
                        {errors.porcentaje_anticipo.message}
                      </p>
                    )}
                  </div>
                </div>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Cronograma de Pagos Actual */}
        {cronogramaActual.length > 0 && (
          <Card className="border-purple-200 bg-purple-50">
            <CardHeader>
              <CardTitle className="text-lg text-purple-800 flex items-center gap-2">
                <Calendar className="h-5 w-5" />
                Cronograma de Pagos Actual
              </CardTitle>
              <CardDescription className="text-purple-700">
                Puedes modificar las fechas de pago haciendo clic en el ícono de edición.
                Los cambios se aplicarán al guardar el RP.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <CronogramDisplay
                cronogramaGenerado={cronogramaActual}
                valorContrato={Number(rp.valor_contrato)}
                fechaContrato={rp.fecha_contrato}
                onCronogramaChange={handleCronogramaChange}
                esNomina={rp.es_nomina || false}
                permiteEdicion={rp.estado === 'BORRADOR'} // Solo permite edición en BORRADOR
              />
            </CardContent>
          </Card>
        )}

        {/* Aviso si no hay cronograma */}
        {cronogramaActual.length === 0 && (
          <Card className="border-yellow-200 bg-yellow-50">
            <CardContent className="p-4">
              <div className="flex items-center gap-2 text-yellow-800">
                <Calendar className="h-5 w-5" />
                <span className="font-medium">Sin cronograma de pagos</span>
              </div>
              <p className="text-yellow-700 text-sm mt-1">
                Este RP no tiene cronograma de pagos. Al actualizar los datos del contrato
                se generará automáticamente un nuevo cronograma.
              </p>
            </CardContent>
          </Card>
        )}

        {/* Observaciones */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg flex items-center gap-2">
              <FileText className="h-5 w-5 text-gray-600" />
              Observaciones
            </CardTitle>
            <CardDescription>
              Notas adicionales sobre el Registro Presupuestal
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Textarea
              id="observaciones"
              {...register('observaciones')}
              placeholder="Ingrese observaciones adicionales (opcional)"
              rows={4}
              className="resize-none"
            />
            {errors.observaciones && (
              <p className="text-sm text-red-500 mt-1">
                {errors.observaciones.message}
              </p>
            )}
          </CardContent>
        </Card>

        {/* Mensajes de advertencia antes de los botones */}
        {(!isValid || (hayDiferenciaRubros && rp.estado === 'BORRADOR')) && (
          <Card className="border-amber-300 bg-amber-50">
            <CardContent className="p-4">
              <div className="flex items-start gap-2">
                <div className="text-amber-600 mt-0.5">⚠️</div>
                <div className="flex-1">
                  <p className="text-sm font-semibold text-amber-900 mb-2">
                    No se puede guardar por las siguientes razones:
                  </p>
                  <ul className="text-sm text-amber-800 space-y-1 list-disc list-inside">
                    {!isValid && Object.keys(errors).length === 0 && (
                      <li>
                        <strong>Validación pendiente:</strong> Revise que todos los campos requeridos estén completos, especialmente el beneficiario.
                      </li>
                    )}
                    {!isValid && Object.keys(errors).length > 0 && (
                      <li>
                        <strong>Errores de validación:</strong>
                        <ul className="ml-6 mt-1 space-y-1">
                          {Object.entries(errors).map(([field, error]) => (
                            <li key={field} className="text-xs">
                              {error?.message as string || `Error en campo: ${field}`}
                            </li>
                          ))}
                        </ul>
                      </li>
                    )}
                    {hayDiferenciaRubros && rp.estado === 'BORRADOR' && (
                      <li>
                        <strong>Diferencia en rubros:</strong> La suma de rubros ({formatearValorColombiano(totalRubros)}) no coincide con el valor del contrato ({formatearValorColombiano(Number(rp.valor_contrato))}).
                        Diferencia: {formatearValorColombiano(Math.abs(diferenciaTotalRubros))}
                      </li>
                    )}
                  </ul>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Botones de acción */}
        <div className="flex justify-end gap-3 pt-6 border-t border-pres-border transition-colors">
          <Button
            type="button"
            variant="outline"
            onClick={onCancel}
            disabled={loading}
            className="transition-colors"
          >
            Cancelar
          </Button>
          <Button
            type="submit"
            disabled={!isValid || loading || (hayDiferenciaRubros && rp.estado === 'BORRADOR')}
            className="bg-green-600 hover:bg-green-700 dark:bg-green-700 dark:hover:bg-green-600 transition-colors"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Actualizando...
              </>
            ) : (
              <>
                <CheckCircle className="w-4 h-4 mr-2" />
                {cronogramaActual.length > 0 ? 'Guardar Cambios' : 'Guardar y Regenerar Cronograma'}
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  )
}

export default EditarRPForm