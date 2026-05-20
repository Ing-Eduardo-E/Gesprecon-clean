/**
 * React Query hooks para Documentos Contractuales
 */

import { useQuery, useMutation, useQueryClient, type UseQueryResult, type UseMutationResult } from '@tanstack/react-query';
import axios from 'axios';
import { documentoService } from '../services/documentoService';
import type {
  DocumentoContractual,
  GenerarDocumentoData,
  GenerarDocumentoResponse,
  DocumentosFilters,
  DocumentosPaginatedResponse,
} from '../types/documento.types';
import { toast } from 'sonner';

/** Extract error message from axios or generic errors */
function getDocumentoErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.error || error.message || 'Error desconocido';
  }
  if (error instanceof Error) return error.message;
  return 'Error desconocido';
}

// ============================================================================
// Query Keys
// ============================================================================

export const DOCUMENTO_QUERY_KEYS = {
  all: ['documentos'] as const,
  lists: () => [...DOCUMENTO_QUERY_KEYS.all, 'list'] as const,
  list: (filters?: DocumentosFilters) =>
    [...DOCUMENTO_QUERY_KEYS.lists(), filters] as const,
  details: () => [...DOCUMENTO_QUERY_KEYS.all, 'detail'] as const,
  detail: (id: number) => [...DOCUMENTO_QUERY_KEYS.details(), id] as const,
  preview: (id: number) => [...DOCUMENTO_QUERY_KEYS.detail(id), 'preview'] as const,
  versiones: (id: number) => [...DOCUMENTO_QUERY_KEYS.detail(id), 'versiones'] as const,
};

// ============================================================================
// Queries
// ============================================================================

/**
 * Hook para listar documentos con filtros
 */
export function useDocumentos(
  filters?: DocumentosFilters
): UseQueryResult<DocumentosPaginatedResponse, Error> {
  return useQuery({
    queryKey: DOCUMENTO_QUERY_KEYS.list(filters),
    queryFn: () => documentoService.list(filters),
    staleTime: 30000,
  });
}

/**
 * Hook para obtener un documento específico
 */
export function useDocumento(id: number): UseQueryResult<DocumentoContractual, Error> {
  return useQuery({
    queryKey: DOCUMENTO_QUERY_KEYS.detail(id),
    queryFn: () => documentoService.get(id),
    enabled: !!id,
    staleTime: 30000,
  });
}

/**
 * Hook para obtener preview HTML del documento
 */
export function useDocumentoPreview(id: number): UseQueryResult<string, Error> {
  return useQuery({
    queryKey: DOCUMENTO_QUERY_KEYS.preview(id),
    queryFn: () => documentoService.preview(id),
    enabled: !!id,
    staleTime: 60000, // 1 minuto
  });
}

/**
 * Hook para obtener todas las versiones de un documento
 */
export function useDocumentoVersiones(documentoOriginalId: number) {
  return useQuery({
    queryKey: DOCUMENTO_QUERY_KEYS.versiones(documentoOriginalId),
    queryFn: () => documentoService.getVersiones(documentoOriginalId),
    enabled: !!documentoOriginalId,
    staleTime: 30000,
  });
}

// ============================================================================
// Mutations
// ============================================================================

/**
 * Hook para generar documento
 */
export function useGenerarDocumento(): UseMutationResult<
  GenerarDocumentoResponse,
  Error,
  GenerarDocumentoData
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: GenerarDocumentoData) => documentoService.generar(data),
    onSuccess: (response) => {
      // Invalidar listas de documentos
      queryClient.invalidateQueries({ queryKey: DOCUMENTO_QUERY_KEYS.lists() });

      toast.success(response.message || 'Documento generado exitosamente', {
        description: `Número: ${response.data.numero_documento}`,
        duration: 5000,
      });
    },
    onError: (error: Error) => {
      toast.error('Error al generar documento', {
        description: getDocumentoErrorMessage(error),
        duration: 5000,
      });
    },
  });
}

/**
 * Hook para crear documento manual
 */
export function useCrearDocumento(): UseMutationResult<
  DocumentoContractual,
  Error,
  Partial<DocumentoContractual>
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: Partial<DocumentoContractual>) => documentoService.create(data),
    onSuccess: (documento) => {
      queryClient.invalidateQueries({ queryKey: DOCUMENTO_QUERY_KEYS.lists() });

      toast.success('Documento creado exitosamente', {
        description: `Número: ${documento.numero_documento}`,
      });
    },
    onError: (error: Error) => {
      toast.error('Error al crear documento', {
        description: getDocumentoErrorMessage(error),
      });
    },
  });
}

/**
 * Hook para actualizar documento
 */
export function useActualizarDocumento(): UseMutationResult<
  DocumentoContractual,
  Error,
  { id: number; data: Partial<DocumentoContractual> }
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }) => documentoService.update(id, data),
    onSuccess: (documento) => {
      queryClient.invalidateQueries({
        queryKey: DOCUMENTO_QUERY_KEYS.detail(documento.id),
      });
      queryClient.invalidateQueries({ queryKey: DOCUMENTO_QUERY_KEYS.lists() });

      toast.success('Documento actualizado exitosamente');
    },
    onError: (error: Error) => {
      toast.error('Error al actualizar documento', {
        description: getDocumentoErrorMessage(error),
      });
    },
  });
}

/**
 * Hook para eliminar documento
 */
export function useEliminarDocumento(): UseMutationResult<void, Error, number> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => documentoService.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: DOCUMENTO_QUERY_KEYS.lists() });

      toast.success('Documento eliminado exitosamente');
    },
    onError: (error: Error) => {
      toast.error('Error al eliminar documento', {
        description: getDocumentoErrorMessage(error),
      });
    },
  });
}

/**
 * Hook para exportar a PDF (descarga directa)
 */
export function useExportarPDF(): UseMutationResult<
  void,
  Error,
  { id: number; nombreArchivo?: string; watermark?: string }
> {
  return useMutation({
    mutationFn: async ({ id, nombreArchivo, watermark }) => {
      await documentoService.descargarPDF(id, nombreArchivo, watermark);
    },
    onSuccess: () => {
      toast.success('PDF descargado exitosamente');
    },
    onError: (error: Error) => {
      toast.error('Error al exportar PDF', {
        description: getDocumentoErrorMessage(error),
      });
    },
  });
}

/**
 * Hook para exportar a Word (descarga directa)
 */
export function useExportarWord(): UseMutationResult<
  void,
  Error,
  { id: number; nombreArchivo?: string; useContext?: boolean }
> {
  return useMutation({
    mutationFn: async ({ id, nombreArchivo, useContext }) => {
      await documentoService.descargarWord(id, nombreArchivo, useContext);
    },
    onSuccess: () => {
      toast.success('Word descargado exitosamente');
    },
    onError: (error: Error) => {
      toast.error('Error al exportar Word', {
        description: getDocumentoErrorMessage(error),
      });
    },
  });
}

/**
 * Hook para crear nueva versión del documento
 */
export function useNuevaVersionDocumento(): UseMutationResult<
  DocumentoContractual,
  Error,
  { id: number; datos?: { contenido_json?: Record<string, unknown> } }
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, datos }) => documentoService.nuevaVersion(id, datos),
    onSuccess: (nuevaVersion) => {
      // Invalidar documento original
      queryClient.invalidateQueries({
        queryKey: DOCUMENTO_QUERY_KEYS.detail(nuevaVersion.documento_original || nuevaVersion.id),
      });

      // Invalidar versiones
      queryClient.invalidateQueries({
        queryKey: DOCUMENTO_QUERY_KEYS.versiones(nuevaVersion.documento_original || nuevaVersion.id),
      });

      // Invalidar listas
      queryClient.invalidateQueries({ queryKey: DOCUMENTO_QUERY_KEYS.lists() });

      toast.success('Nueva versión creada exitosamente', {
        description: `Versión ${nuevaVersion.version}`,
      });
    },
    onError: (error: Error) => {
      toast.error('Error al crear nueva versión', {
        description: getDocumentoErrorMessage(error),
      });
    },
  });
}

/**
 * Hook para cambiar estado del documento
 */
export function useCambiarEstadoDocumento(): UseMutationResult<
  DocumentoContractual,
  Error,
  { id: number; estado: string; observaciones?: string }
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, estado, observaciones }) =>
      documentoService.cambiarEstado(id, estado, observaciones),
    onSuccess: (documento) => {
      queryClient.invalidateQueries({
        queryKey: DOCUMENTO_QUERY_KEYS.detail(documento.id),
      });
      queryClient.invalidateQueries({ queryKey: DOCUMENTO_QUERY_KEYS.lists() });

      toast.success('Estado actualizado exitosamente', {
        description: `Nuevo estado: ${documento.estado}`,
      });
    },
    onError: (error: Error) => {
      toast.error('Error al cambiar estado', {
        description: getDocumentoErrorMessage(error),
      });
    },
  });
}

/**
 * Hook para publicar en SEC (futuro)
 */
export function usePublicarSEC(): UseMutationResult<
  { success: boolean; numero_publicacion_sec: string; fecha_publicacion_sec: string },
  Error,
  number
> {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => documentoService.publicarSEC(id),
    onSuccess: (response, id) => {
      queryClient.invalidateQueries({
        queryKey: DOCUMENTO_QUERY_KEYS.detail(id),
      });
      queryClient.invalidateQueries({ queryKey: DOCUMENTO_QUERY_KEYS.lists() });

      toast.success('Documento publicado en SEC exitosamente', {
        description: `Número de publicación: ${response.numero_publicacion_sec}`,
      });
    },
    onError: (error: Error) => {
      toast.error('Error al publicar en SEC', {
        description: getDocumentoErrorMessage(error),
      });
    },
  });
}
