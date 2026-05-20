import { api } from '@/shared/api/axios'
import type {
  DocumentoSoporte,
  ListarDocumentosParams,
  EnviarDocumentoResponse,
  PaginatedResponse,
} from '../types'

export const documentosSoporteService = {
  async listar(params: ListarDocumentosParams): Promise<PaginatedResponse<DocumentoSoporte>> {
    const { data } = await api.get<PaginatedResponse<DocumentoSoporte>>(
      '/v1/dian/documentos-soporte',
      { params },
    )
    return data
  },

  async obtener(id: string): Promise<DocumentoSoporte> {
    const { data } = await api.get<DocumentoSoporte>(`/v1/dian/documentos-soporte/${id}`)
    return data
  },

  async enviar(id: string): Promise<EnviarDocumentoResponse> {
    const { data } = await api.post<EnviarDocumentoResponse>(
      `/v1/dian/documentos-soporte/${id}/enviar`,
    )
    return data
  },

  async reintentar(id: string): Promise<EnviarDocumentoResponse> {
    const { data } = await api.post<EnviarDocumentoResponse>(
      `/v1/dian/documentos-soporte/${id}/reintentar`,
    )
    return data
  },
}
