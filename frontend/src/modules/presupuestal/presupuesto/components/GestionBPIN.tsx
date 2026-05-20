import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { rubrosBpinService, type RubroBPIN, type ActualizarBPINPayload } from '../services/rubrosBpinService'

export const GestionBPIN: React.FC = () => {
  const queryClient = useQueryClient()
  const [editando, setEditando] = useState<Record<number, ActualizarBPINPayload>>({})

  const { data: rubros = [], isLoading } = useQuery({
    queryKey: ['rubros', 'bpin'],
    queryFn: () => rubrosBpinService.listarRubrosInversion(),
    staleTime: 5 * 60 * 1000,
  })

  const mutation = useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: ActualizarBPINPayload }) =>
      rubrosBpinService.actualizarBPIN(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rubros', 'bpin'] })
    },
  })

  const setEdit = (id: number, campo: keyof ActualizarBPINPayload, valor: string) => {
    setEditando(prev => ({
      ...prev,
      [id]: { ...(prev[id] ?? {}), [campo]: valor || null },
    }))
  }

  const guardar = (rubro: RubroBPIN) => {
    const payload = editando[rubro.id]
    if (!payload) return
    mutation.mutate({ id: rubro.id, payload })
    setEditando(prev => {
      const n = { ...prev }
      delete n[rubro.id]
      return n
    })
  }

  if (isLoading) return <p className="text-sm text-muted-foreground p-4">Cargando rubros...</p>

  return (
    <div className="p-4">
      <h2 className="text-base font-semibold mb-3">Gestión BPIN — Rubros de Inversión</h2>
      <div className="overflow-x-auto">
        <table className="w-full text-[11px]">
          <thead>
            <tr className="border-b text-left text-muted-foreground">
              <th className="py-1 pr-3 font-medium">Código</th>
              <th className="py-1 pr-3 font-medium">Nombre</th>
              <th className="py-1 pr-3 font-medium">Cód. BPIN</th>
              <th className="py-1 pr-3 font-medium">Producto/Meta</th>
              <th className="py-1 pr-3 font-medium">Unidad</th>
              <th className="py-1 pr-3 font-medium">Meta Física</th>
              <th className="py-1 font-medium">Acción</th>
            </tr>
          </thead>
          <tbody>
            {rubros.map(r => {
              const modificado = r.id in editando
              return (
                <tr key={r.id} className="border-b hover:bg-muted/30">
                  <td className="py-1 pr-3 font-mono">{r.codigo_completo}</td>
                  <td className="py-1 pr-3 max-w-[200px] truncate">{r.nombre_cuenta}</td>
                  <td className="py-1 pr-2">
                    <Input
                      className="h-6 text-[11px] w-36"
                      defaultValue={r.codigo_bpin ?? ''}
                      onChange={e => setEdit(r.id, 'codigo_bpin', e.target.value)}
                      placeholder="2025-0234-000001"
                    />
                  </td>
                  <td className="py-1 pr-2">
                    <Input
                      className="h-6 text-[11px] w-44"
                      defaultValue={r.producto_meta ?? ''}
                      onChange={e => setEdit(r.id, 'producto_meta', e.target.value)}
                      placeholder="Descripción del producto"
                    />
                  </td>
                  <td className="py-1 pr-2">
                    <Input
                      className="h-6 text-[11px] w-20"
                      defaultValue={r.unidad_medida ?? ''}
                      onChange={e => setEdit(r.id, 'unidad_medida', e.target.value)}
                      placeholder="km"
                    />
                  </td>
                  <td className="py-1 pr-2">
                    <Input
                      className="h-6 text-[11px] w-20"
                      type="number"
                      defaultValue={r.meta_fisica ?? ''}
                      onChange={e => setEdit(r.id, 'meta_fisica', e.target.value)}
                      placeholder="12"
                    />
                  </td>
                  <td className="py-1">
                    <Button
                      size="sm"
                      variant={modificado ? 'default' : 'ghost'}
                      className="h-6 text-[10px] px-2"
                      disabled={!modificado || mutation.isPending}
                      onClick={() => guardar(r)}
                    >
                      Guardar
                    </Button>
                  </td>
                </tr>
              )
            })}
            {rubros.length === 0 && (
              <tr>
                <td colSpan={7} className="py-4 text-center text-muted-foreground">
                  No hay rubros de inversión en esta vigencia.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default GestionBPIN
