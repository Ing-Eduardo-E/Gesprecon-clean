/**
 * Hook para la lógica del formulario de editar RP
 * Extraído de EditarRPForm.tsx para cumplir reglas CLAUDE.md
 */

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { RP, ActualizarRPData, ModalidadPago } from '../types/rp.types'
import { ElementoCronograma } from '../components/forms/CronogramDisplay'
import { cronogramaService } from '../services/cronogramaService'
import { logger } from '@/utils/logger'

// Schema simplificado - solo campos editables
const editarRPSchema = z.object({
  numero_contrato: z.string().min(1, 'El número de contrato es requerido'),
  fecha_contrato: z.string().min(1, 'La fecha de contrato es requerida'),
  plazo_ejecucion: z.number().min(1, 'El plazo debe ser mayor a 0').max(3650, 'El plazo no puede ser mayor a 10 años'),
  duracion_meses: z.number().min(1, 'La duración debe ser mayor a 0').max(120, 'La duración no puede ser mayor a 10 años'),
  modalidad_pago: z.nativeEnum(ModalidadPago),
  tiene_anticipo: z.boolean(),
  valor_anticipo: z.number().min(0, 'El valor del anticipo no puede ser negativo'),
  porcentaje_anticipo: z.number().min(0, 'El porcentaje no puede ser negativo').max(100, 'El porcentaje no puede ser mayor a 100')
})

type EditarRPFormData = z.infer<typeof editarRPSchema>

interface UseEditarRPFormProps {
  rp: RP
  onSubmit: (data: ActualizarRPData) => Promise<void>
}

export const useEditarRPForm = ({ rp, onSubmit }: UseEditarRPFormProps) => {
  // Estado para manejar el cronograma
  const [cronogramaActual, setCronogramaActual] = useState<ElementoCronograma[]>(() => {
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

  const form = useForm<EditarRPFormData>({
    resolver: zodResolver(editarRPSchema),
    mode: 'all',
    defaultValues: {
      numero_contrato: rp.numero_contrato || '',
      fecha_contrato: rp.fecha_contrato ? rp.fecha_contrato.split('T')[0] : '',
      plazo_ejecucion: Number(rp.plazo_ejecucion) || 30,
      duracion_meses: Number(rp.duracion_meses) || 1,
      modalidad_pago: rp.modalidad_pago || ModalidadPago.MENSUAL,
      tiene_anticipo: Boolean(rp.tiene_anticipo),
      valor_anticipo: Number(rp.valor_anticipo) || 0,
      porcentaje_anticipo: Number(rp.porcentaje_anticipo) || 0
    }
  })

  const tieneAnticipo = form.watch('tiene_anticipo')

  // Manejar cambios en el cronograma
  const handleCronogramaChange = (nuevoCronograma: ElementoCronograma[]) => {
    setCronogramaActual(nuevoCronograma)
  }

  // Función de submit del formulario
  const onSubmitForm = async (data: EditarRPFormData) => {
    try {
      // 1. Primero actualizar los datos del RP
      const actualizarData: ActualizarRPData = {
        ...data,
        regenerar_cronograma: false // No regenerar automáticamente para preservar cambios manuales
      }
      
      await onSubmit(actualizarData)
      
      // 2. Luego actualizar las fechas del cronograma si han sido modificadas
      const cronogramaOriginal = rp.cronograma_pagos || []
      const fechasCambiadas: Array<{ id: string | number; fecha_pago: string }> = []
      
      cronogramaActual.forEach((cuotaActual, index) => {
        const cuotaOriginal = cronogramaOriginal[index]
        if (cuotaOriginal && cuotaActual.fecha_pago !== cuotaOriginal.fecha_pago) {
          fechasCambiadas.push({
            id: cuotaOriginal.id,
            fecha_pago: cuotaActual.fecha_pago
          })
        }
      })
      
      // 3. Si hay fechas cambiadas, actualizarlas
      if (fechasCambiadas.length > 0 && !rp.es_nomina) { // No permitir cambios en nómina
        try {
          await cronogramaService.actualizarFechasCronograma(fechasCambiadas)
          toast.success('RP y cronograma actualizados exitosamente', {
            description: `Se actualizaron ${fechasCambiadas.length} fecha(s) del cronograma`
          })
        } catch (cronogramaError) {
          // Si falla la actualización del cronograma, mostrar warning pero no error crítico
          logger.warn('Error actualizando cronograma:', cronogramaError)
          toast.success('RP actualizado exitosamente', {
            description: 'Nota: Algunas fechas del cronograma no se pudieron actualizar'
          })
        }
      } else {
        toast.success('RP actualizado exitosamente', {
          description: cronogramaActual.length > 0 ? 'Cronograma mantenido' : 'Sin cronograma'
        })
      }
      
    } catch (error) {
      logger.error('❌ Error actualizando RP:', error)
      toast.error('Error al actualizar RP', {
        description: 'Verifique los datos e intente nuevamente'
      })
      throw error // Re-throw para que el componente pueda manejarlo
    }
  }

  return {
    form,
    cronogramaActual,
    setCronogramaActual,
    tieneAnticipo,
    handleCronogramaChange,
    onSubmitForm,
    schema: editarRPSchema
  }
}

export type { EditarRPFormData }