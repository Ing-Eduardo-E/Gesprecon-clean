/**
 * Hook para gestión de certificaciones de modificaciones presupuestales
 * Migrado a TanStack Query
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '@/services/api'

interface ConceptoPrevio {
  tipo: string
  descripcion: string
  obligatorio: boolean
  normativa: string
}

interface Certificacion {
  id?: number
  tipo_certificacion: string
  numero_certificado?: string
  fecha_emision?: string
  archivo_adjunto?: File | string
  archivo_url?: string
  nombre_archivo_original?: string
  completado: boolean
  entidad_emisora?: string
  observaciones?: string
  emitido_por?: {
    id: number
    nombre: string
  }
  cargado_por?: {
    id: number
    nombre: string
  }
  created_at?: string
}

export const certificacionesQueryKeys = {
  all: ['presupuestal', 'certificaciones'] as const,
  conceptos: (modId: number) => [...certificacionesQueryKeys.all, 'conceptos', modId] as const,
  list: (modId: number) => [...certificacionesQueryKeys.all, 'list', modId] as const,
}

export function useCertificaciones(modificacionId: number) {
  const queryClient = useQueryClient()

  // Query: conceptos requeridos
  const conceptosQuery = useQuery({
    queryKey: certificacionesQueryKeys.conceptos(modificacionId),
    queryFn: async () => {
      const response = await api.get(
        `/api/presupuestal/modificaciones/${modificacionId}/conceptos-requeridos/`
      )
      return (response.data.conceptos_requeridos || []) as ConceptoPrevio[]
    },
    enabled: !!modificacionId,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Query: certificaciones existentes
  const certificacionesQuery = useQuery({
    queryKey: certificacionesQueryKeys.list(modificacionId),
    queryFn: async () => {
      const response = await api.get(
        `/api/presupuestal/modificaciones/${modificacionId}/certificaciones/`
      )
      return (response.data || []) as Certificacion[]
    },
    enabled: !!modificacionId,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  const invalidateCertificaciones = () => {
    queryClient.invalidateQueries({ queryKey: certificacionesQueryKeys.list(modificacionId) })
  }

  // Mutation: cargar certificación (file upload)
  const cargarCertificacionMutation = useMutation({
    mutationFn: async ({ tipoCertificacion, archivo, metadatos }: {
      tipoCertificacion: string
      archivo: File
      metadatos?: {
        numero_certificado?: string
        fecha_emision?: string
        entidad_emisora?: string
        observaciones?: string
        emitido_por_id?: number
      }
    }) => {
      const formData = new FormData()
      formData.append('tipo_certificacion', tipoCertificacion)
      formData.append('archivo_adjunto', archivo)

      if (metadatos) {
        if (metadatos.numero_certificado) formData.append('numero_certificado', metadatos.numero_certificado)
        if (metadatos.fecha_emision) formData.append('fecha_emision', metadatos.fecha_emision)
        if (metadatos.entidad_emisora) formData.append('entidad_emisora', metadatos.entidad_emisora)
        if (metadatos.observaciones) formData.append('observaciones', metadatos.observaciones)
        if (metadatos.emitido_por_id) formData.append('emitido_por_id', metadatos.emitido_por_id.toString())
      }

      const response = await api.post(
        `/api/presupuestal/modificaciones/${modificacionId}/certificaciones/`,
        formData,
        { headers: { 'Content-Type': 'multipart/form-data' } }
      )
      return response.data as Certificacion
    },
    onSuccess: () => { invalidateCertificaciones() },
  })

  // Mutation: eliminar certificación
  const eliminarCertificacionMutation = useMutation({
    mutationFn: async (certificacionId: number) => {
      await api.delete(`/api/presupuestal/modificaciones/certificaciones/${certificacionId}/`)
    },
    onSuccess: () => { invalidateCertificaciones() },
  })

  // Mutation: actualizar certificación
  const actualizarCertificacionMutation = useMutation({
    mutationFn: async ({ certificacionId, metadatos }: {
      certificacionId: number
      metadatos: {
        numero_certificado?: string
        fecha_emision?: string
        entidad_emisora?: string
        completado?: boolean
        observaciones?: string
      }
    }) => {
      await api.patch(
        `/api/presupuestal/modificaciones/certificaciones/${certificacionId}/`,
        metadatos
      )
    },
    onSuccess: () => { invalidateCertificaciones() },
  })

  // Wrapper functions to match original interface
  const cargarCertificacion = async (
    tipoCertificacion: string,
    archivo: File,
    metadatos?: {
      numero_certificado?: string
      fecha_emision?: string
      entidad_emisora?: string
      observaciones?: string
      emitido_por_id?: number
    }
  ): Promise<Certificacion> => {
    return cargarCertificacionMutation.mutateAsync({ tipoCertificacion, archivo, metadatos })
  }

  const eliminarCertificacion = async (certificacionId: number): Promise<void> => {
    await eliminarCertificacionMutation.mutateAsync(certificacionId)
  }

  const actualizarCertificacion = async (
    certificacionId: number,
    metadatos: {
      numero_certificado?: string
      fecha_emision?: string
      entidad_emisora?: string
      completado?: boolean
      observaciones?: string
    }
  ): Promise<void> => {
    await actualizarCertificacionMutation.mutateAsync({ certificacionId, metadatos })
  }

  // Validar conceptos completos (standalone, no need for query cache)
  const validarConceptosCompletos = async (): Promise<{
    valido: boolean
    conceptos_pendientes: string[]
    mensaje: string
  }> => {
    try {
      const response = await api.get(
        `/api/presupuestal/modificaciones/${modificacionId}/validar-conceptos/`
      )
      return response.data
    } catch {
      return {
        valido: false,
        conceptos_pendientes: [],
        mensaje: 'Error al validar conceptos'
      }
    }
  }

  const cargando = conceptosQuery.isLoading ||
    certificacionesQuery.isLoading ||
    cargarCertificacionMutation.isPending ||
    eliminarCertificacionMutation.isPending ||
    actualizarCertificacionMutation.isPending

  const mutationError = cargarCertificacionMutation.error || eliminarCertificacionMutation.error || actualizarCertificacionMutation.error
  const errorMsg = mutationError
    ? (mutationError instanceof Error ? mutationError.message : 'Error en operacion')
    : conceptosQuery.error
    ? 'Error al cargar conceptos requeridos'
    : certificacionesQuery.error
    ? 'Error al cargar certificaciones'
    : null

  return {
    conceptosRequeridos: conceptosQuery.data ?? [],
    certificaciones: certificacionesQuery.data ?? [],
    cargando,
    error: errorMsg,
    cargarCertificacion,
    eliminarCertificacion,
    actualizarCertificacion,
    validarConceptosCompletos,
    recargar: () => {
      queryClient.invalidateQueries({ queryKey: certificacionesQueryKeys.conceptos(modificacionId) })
      invalidateCertificaciones()
    }
  }
}

// Exportar tipos para uso externo
export type { ConceptoPrevio, Certificacion }
