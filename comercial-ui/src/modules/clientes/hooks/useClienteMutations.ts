import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { clientesService } from '../services/clientesService'
import { clientesQueryKeys } from './queryKeys'
import type { CrearClienteDto, ActualizarClienteDto } from '../types'

export function useCrearCliente() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: CrearClienteDto) => clientesService.crear(dto),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: clientesQueryKeys.all })
      toast.success('Cliente creado correctamente')
    },
    onError: () => toast.error('No se pudo crear el cliente'),
  })
}

export function useActualizarCliente(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: ActualizarClienteDto) => clientesService.actualizar(id, dto),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: clientesQueryKeys.all })
      qc.setQueryData(clientesQueryKeys.detail(id), data)
      toast.success('Cliente actualizado')
    },
    onError: () => toast.error('No se pudo actualizar el cliente'),
  })
}

export function useEliminarCliente() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => clientesService.eliminar(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: clientesQueryKeys.all })
      toast.success('Cliente eliminado')
    },
    onError: () => toast.error('No se pudo eliminar el cliente'),
  })
}
