import { useState } from 'react'
import { useToast } from '@/hooks/use-toast'
import { logger } from '@/utils/logger'

interface AprobacionData {
  etapa_aprobacion: string
  concepto: 'APROBADO' | 'RECHAZADO' | 'DEVUELTO'
  observaciones?: string
}

export function useAprobacionModificacion() {
  const [loading, setLoading] = useState(false)
  const { toast } = useToast()

  const aprobarSolicitud = async (
    modificacionId: number,
    data: AprobacionData,
    onSuccess?: () => void
  ) => {
    setLoading(true)
    try {
      // TODO: Importar servicio API real cuando esté disponible
      // const response = await api.post(`/modificaciones/${modificacionId}/aprobar/`, data)

      // Simulación temporal
      logger.debug('Enviando aprobación:', { modificacionId, ...data })
      await new Promise(resolve => setTimeout(resolve, 1000))

      toast({
        title: "Operación exitosa",
        description: `La solicitud ha sido ${data.concepto.toLowerCase()} correctamente.`,
        variant: "default",
      })

      if (onSuccess) onSuccess()
      return true
    } catch (error: unknown) {
      logger.error('Error en aprobación:', error)
      toast({
        title: "Error en la operación",
        description: error.message || "No se pudo procesar la aprobación.",
        variant: "destructive",
      })
      return false
    } finally {
      setLoading(false)
    }
  }

  const obtenerEtapaSiguiente = (estadoActual: string): string => {
    const flujo = {
      'ELABORACION': 'REVISION_TECNICA',
      'REVISION_TECNICA': 'APROBACION',
      'APROBACION': 'EJECUTADO'
    }
    return flujo[estadoActual as keyof typeof flujo] || estadoActual
  }

  const puedeAprobar = (estadoActual: string, rolUsuario: string): boolean => {
    // Lógica básica de permisos (expandir según roles reales)
    if (estadoActual === 'ELABORACION') return true // Cualquiera puede enviar a revisión
    if (estadoActual === 'REVISION_TECNICA') return true // Solo revisores
    if (estadoActual === 'APROBACION') return true // Solo aprobadores
    return false
  }

  return {
    loading,
    aprobarSolicitud,
    obtenerEtapaSiguiente,
    puedeAprobar
  }
}
