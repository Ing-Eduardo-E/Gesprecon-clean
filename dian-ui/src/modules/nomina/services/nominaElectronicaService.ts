import { api } from '@/shared/api/axios'
import type {
  EnvioDian,
  ListarEnviosParams,
  ReintentarEnvioResponse,
  AnularEnvioResponse,
  PaginatedResponse,
} from '../types'

export const nominaElectronicaService = {
  async listar(params: ListarEnviosParams): Promise<PaginatedResponse<EnvioDian>> {
    const { data } = await api.get<PaginatedResponse<EnvioDian>>('/v1/dian/envios', { params })
    return data
  },

  async obtener(id: string): Promise<EnvioDian> {
    const { data } = await api.get<EnvioDian>(`/v1/dian/envios/${id}`)
    return data
  },

  async reintentar(id: string): Promise<ReintentarEnvioResponse> {
    const { data } = await api.post<ReintentarEnvioResponse>(`/v1/dian/envios/${id}/reintentar`)
    return data
  },

  async anular(id: string): Promise<AnularEnvioResponse> {
    const { data } = await api.post<AnularEnvioResponse>(`/v1/dian/envios/${id}/anular`)
    return data
  },
}
