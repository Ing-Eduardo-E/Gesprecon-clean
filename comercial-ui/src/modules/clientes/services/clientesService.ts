import { api } from '@/shared/api/axios'
import type { PaginatedResponse } from '@/types'
import type {
  Cliente,
  ListarClientesParams,
  CrearClienteDto,
  ActualizarClienteDto,
} from '../types'

const BASE = '/v1/comercial/clientes/'

export const clientesService = {
  listar: (params: ListarClientesParams) =>
    api
      .get<PaginatedResponse<Cliente>>(BASE, { params })
      .then((r) => r.data),

  obtener: (id: string) =>
    api
      .get<Cliente>(`${BASE}${id}/`)
      .then((r) => r.data),

  crear: (dto: CrearClienteDto) =>
    api
      .post<Cliente>(BASE, dto)
      .then((r) => r.data),

  actualizar: (id: string, dto: ActualizarClienteDto) =>
    api
      .patch<Cliente>(`${BASE}${id}/`, dto)
      .then((r) => r.data),

  eliminar: (id: string) =>
    api
      .delete<void>(`${BASE}${id}/`)
      .then((r) => r.data),
}
