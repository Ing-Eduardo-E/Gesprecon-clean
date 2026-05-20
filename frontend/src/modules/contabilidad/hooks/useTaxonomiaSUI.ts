/**
 * Hooks TanStack Query para taxonomías XBRL (R414 + IFE).
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import ContabilidadService, { descargarBlob } from '../services/contabilidad.service'
import type {
  ReglaMapeoPUC,
  MapeoPersonalizadoEmpresa,
  CodigoTaxonomia,
  ParamsGenerarR414,
  ParamsGenerarIFE,
} from '../types/taxonomia.types'

// ─── Query Keys ──────────────────────────────────────────────────────────────

export const taxonomiaQueryKeys = {
  all: ['taxonomia-xbrl'] as const,
  reglas: (taxonomia: CodigoTaxonomia) =>
    [...taxonomiaQueryKeys.all, 'reglas', taxonomia] as const,
  personalizaciones: (taxonomia: CodigoTaxonomia) =>
    [...taxonomiaQueryKeys.all, 'personalizaciones', taxonomia] as const,
}

// ─── Queries ─────────────────────────────────────────────────────────────────

export function useReglasMapeo(taxonomia: CodigoTaxonomia = 'R414') {
  return useQuery({
    queryKey: taxonomiaQueryKeys.reglas(taxonomia),
    queryFn: () => ContabilidadService.getReglasMapeo(taxonomia),
    staleTime: 30 * 60 * 1000, // 30 min — reglas son estáticas
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function usePersonalizaciones(taxonomia: CodigoTaxonomia = 'R414') {
  return useQuery({
    queryKey: taxonomiaQueryKeys.personalizaciones(taxonomia),
    queryFn: () => ContabilidadService.getPersonalizaciones(taxonomia),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })
}

// ─── Mutations ──────────────────────────────────────────────────────────────

export function useSalvarPersonalizacion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (datos: Partial<MapeoPersonalizadoEmpresa>) =>
      ContabilidadService.salvarPersonalizacion(datos),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: taxonomiaQueryKeys.all })
      toast.success('Personalización guardada')
    },
    onError: () => {
      toast.error('Error al guardar personalización')
    },
  })
}

export function useGenerarR414ZIP() {
  return useMutation({
    mutationFn: (params: ParamsGenerarR414) =>
      ContabilidadService.generarR414ZIP(params),
    onSuccess: ({ blob, nombre }) => {
      descargarBlob(blob, nombre)
      toast.success(`ZIP R414 generado: ${nombre}`)
    },
    onError: (error: unknown) => {
      const mensaje = extraerMensajeError(error) ?? 'Error generando ZIP R414'
      toast.error(mensaje)
    },
  })
}

export function useGenerarIFEZIP() {
  return useMutation({
    mutationFn: (params: ParamsGenerarIFE) =>
      ContabilidadService.generarIFEZIP(params),
    onSuccess: ({ blob, nombre }) => {
      descargarBlob(blob, nombre)
      toast.success(`ZIP IFE generado: ${nombre}`)
    },
    onError: (error: unknown) => {
      const mensaje = extraerMensajeError(error) ?? 'Error generando ZIP IFE'
      toast.error(mensaje)
    },
  })
}

// ─── Utilidades ─────────────────────────────────────────────────────────────

/**
 * Agrupa reglas por hoja del Excel SSPD.
 */
export function agruparPorHoja(
  reglas: ReglaMapeoPUC[]
): Record<string, ReglaMapeoPUC[]> {
  return reglas.reduce<Record<string, ReglaMapeoPUC[]>>((acc, regla) => {
    if (!acc[regla.hoja]) acc[regla.hoja] = []
    acc[regla.hoja].push(regla)
    return acc
  }, {})
}

function extraerMensajeError(error: unknown): string | null {
  if (typeof error === 'object' && error !== null && 'response' in error) {
    const resp = (error as { response?: { data?: { error?: string; detail?: string } } }).response
    return resp?.data?.error ?? resp?.data?.detail ?? null
  }
  return null
}
