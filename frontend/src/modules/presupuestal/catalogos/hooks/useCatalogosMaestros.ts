/**
 * Hook React Query para gestión de Catálogos Maestros (SuperAdmin)
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import catalogosMaestrosService, {
  type ListarCatalogosParams,
  type CrearRubroRequest,
  type ActualizarRubroRequest,
  type ImportarCatalogosRequest,
} from '../services/catalogosMaestrosService'
import type { TipoCatalogo } from '../types/catalogos.types'

// ==================== QUERY KEYS ====================

export const catalogosMaestrosKeys = {
  all: ['catalogos-maestros'] as const,
  lists: () => [...catalogosMaestrosKeys.all, 'list'] as const,
  list: (params: ListarCatalogosParams) =>
    [...catalogosMaestrosKeys.lists(), params] as const,
  estadisticas: (tipo: TipoCatalogo) =>
    [...catalogosMaestrosKeys.all, 'estadisticas', tipo] as const,
}

// ==================== QUERIES ====================

/**
 * Hook para listar catálogos maestros con filtros
 */
export function useCatalogosMaestros(params: ListarCatalogosParams) {
  return useQuery({
    queryKey: catalogosMaestrosKeys.list(params),
    queryFn: () => catalogosMaestrosService.listar(params),
    staleTime: 1000 * 60 * 5, // 5 minutos
  })
}

/**
 * Hook para obtener estadísticas de un catálogo
 */
export function useEstadisticasCatalogoMaestro(tipo_catalogo: TipoCatalogo) {
  return useQuery({
    queryKey: catalogosMaestrosKeys.estadisticas(tipo_catalogo),
    queryFn: () => catalogosMaestrosService.obtenerEstadisticas(tipo_catalogo),
    staleTime: 1000 * 60 * 2, // 2 minutos
  })
}

// ==================== MUTATIONS ====================

/**
 * Hook para crear nuevo rubro
 */
export function useCrearRubroMaestro() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CrearRubroRequest) =>
      catalogosMaestrosService.crear(data),
    onSuccess: (_data, variables) => {
      toast.success('Rubro creado exitosamente', {
        description: `${variables.codigo_completo} - ${variables.nombre_cuenta}`,
      })
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({
        queryKey: catalogosMaestrosKeys.lists(),
      })
      queryClient.invalidateQueries({
        queryKey: catalogosMaestrosKeys.estadisticas(variables.tipo_catalogo),
      })
    },
    onError: (error: Error) => {
      toast.error('Error al crear rubro', {
        description: error.message,
      })
    },
  })
}

/**
 * Hook para actualizar rubro existente
 */
export function useActualizarRubroMaestro() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({
      id,
      tipo_catalogo,
      data,
    }: {
      id: number
      tipo_catalogo: TipoCatalogo
      data: ActualizarRubroRequest
    }) => catalogosMaestrosService.actualizar(id, tipo_catalogo, data),
    onSuccess: (_data, variables) => {
      toast.success('Rubro actualizado exitosamente')
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({
        queryKey: catalogosMaestrosKeys.lists(),
      })
      queryClient.invalidateQueries({
        queryKey: catalogosMaestrosKeys.estadisticas(variables.tipo_catalogo),
      })
    },
    onError: (error: Error) => {
      toast.error('Error al actualizar rubro', {
        description: error.message,
      })
    },
  })
}

/**
 * Hook para eliminar rubro (soft delete)
 */
export function useEliminarRubroMaestro() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({
      id,
      tipo_catalogo,
    }: {
      id: number
      tipo_catalogo: TipoCatalogo
    }) => catalogosMaestrosService.eliminar(id, tipo_catalogo),
    onSuccess: (_data, variables) => {
      toast.success('Rubro eliminado exitosamente')
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({
        queryKey: catalogosMaestrosKeys.lists(),
      })
      queryClient.invalidateQueries({
        queryKey: catalogosMaestrosKeys.estadisticas(variables.tipo_catalogo),
      })
    },
    onError: (error: Error) => {
      toast.error('Error al eliminar rubro', {
        description: error.message,
      })
    },
  })
}

/**
 * Hook para importar catálogo desde CSV
 */
export function useImportarCatalogo() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (request: ImportarCatalogosRequest) =>
      catalogosMaestrosService.importarCSV(request),
    onSuccess: (resultado, variables) => {
      // Mostrar resultado detallado
      if (resultado.validacion_solo) {
        toast.info('Validación completada', {
          description: `${resultado.exitosos} válidos, ${resultado.errores} con errores`,
        })
      } else {
        toast.success('Importación completada', {
          description: `${resultado.exitosos} agregados, ${resultado.omitidos} omitidos, ${resultado.errores} errores`,
        })
        // Invalidar queries solo si se guardó
        queryClient.invalidateQueries({
          queryKey: catalogosMaestrosKeys.lists(),
        })
        queryClient.invalidateQueries({
          queryKey: catalogosMaestrosKeys.estadisticas(variables.tipo_catalogo),
        })
      }
    },
    onError: (error: Error) => {
      toast.error('Error en importación', {
        description: error.message,
      })
    },
  })
}

/**
 * Hook para descargar plantilla CSV
 */
export function useDescargarPlantilla() {
  return useMutation({
    mutationFn: (tipo_catalogo: TipoCatalogo) =>
      catalogosMaestrosService.descargarPlantillaCSV(tipo_catalogo),
    onSuccess: () => {
      toast.success('Plantilla descargada exitosamente')
    },
    onError: (error: Error) => {
      toast.error('Error al descargar plantilla', {
        description: error.message,
      })
    },
  })
}
