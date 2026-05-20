import { api } from '@/shared/api/axios'
import type {
  NotaDian,
  ListarNotasParams,
  CrearNotaDto,
  ActualizarNotaDto,
  PaginatedResponse,
} from '../types'

export const notasService = {
  async listar(params: ListarNotasParams): Promise<PaginatedResponse<NotaDian>> {
    const { data } = await api.get<PaginatedResponse<NotaDian>>('/v1/dian/notas', { params })
    return data
  },

  async obtener(id: string): Promise<NotaDian> {
    const { data } = await api.get<NotaDian>(`/v1/dian/notas/${id}`)
    return data
  },

  async crear(dto: CrearNotaDto): Promise<NotaDian> {
    const { data } = await api.post<NotaDian>('/v1/dian/notas', dto)
    return data
  },

  async actualizar(id: string, dto: ActualizarNotaDto): Promise<NotaDian> {
    const { data } = await api.patch<NotaDian>(`/v1/dian/notas/${id}`, dto)
    return data
  },

  async enviar(id: string): Promise<NotaDian> {
    const { data } = await api.post<NotaDian>(`/v1/dian/notas/${id}/enviar`)
    return data
  },

  async reintentar(id: string): Promise<NotaDian> {
    const { data } = await api.post<NotaDian>(`/v1/dian/notas/${id}/reintentar`)
    return data
  },
}
