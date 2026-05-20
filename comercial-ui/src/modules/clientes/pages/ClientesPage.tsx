import { useState } from 'react'
import { Plus, Search } from 'lucide-react'
import { ClientesTable } from '../components/ClientesTable'
import { ClienteForm } from '../components/ClienteForm'
import { useListarClientes } from '../hooks/useListarClientes'
import { useCrearCliente, useActualizarCliente, useEliminarCliente } from '../hooks/useClienteMutations'
import { useFiltrosClientes } from '@/shared/stores/comercial-filtros-store'
import { usePermiso } from '@/shared/hooks/usePermiso'
import type { Cliente } from '../types'
import type { ClienteFormValues } from '../schemas/clienteSchema'

export function ClientesPage() {
  const [showForm,  setShowForm]  = useState(false)
  const [editando,  setEditando]  = useState<Cliente | null>(null)
  const [search,    setSearch]    = useState('')

  const puedeCrear = usePermiso('comercial.clientes.crear')
  const { filtros, setFiltros } = useFiltrosClientes()

  const { data, isLoading } = useListarClientes({ ...filtros, search: search || undefined })

  const crear     = useCrearCliente()
  const actualizar = useActualizarCliente(editando?.id ?? '')
  const eliminar  = useEliminarCliente()

  function handleSubmit(values: ClienteFormValues) {
    if (editando) {
      actualizar.mutate(values, { onSuccess: () => { setEditando(null); setShowForm(false) } })
    } else {
      crear.mutate(values, { onSuccess: () => setShowForm(false) })
    }
  }

  function handleEditar(c: Cliente) {
    setEditando(c)
    setShowForm(true)
  }

  function handleEliminar(c: Cliente) {
    if (window.confirm(`¿Eliminar al cliente "${c.nombre}"?`)) {
      eliminar.mutate(c.id)
    }
  }

  const pagination = {
    pageIndex: (filtros.page ?? 1) - 1,
    pageSize:  filtros.page_size ?? 20,
  }

  return (
    <div className="space-y-5">
      {/* Encabezado */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-neutral-900">Clientes</h1>
          <p className="mt-0.5 text-sm text-neutral-500">
            Gestión de clientes del módulo comercial
          </p>
        </div>
        {puedeCrear && (
          <button
            type="button"
            onClick={() => { setEditando(null); setShowForm(true) }}
            className="flex items-center gap-2 rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
          >
            <Plus className="h-4 w-4" />
            Nuevo cliente
          </button>
        )}
      </div>

      {/* Buscador */}
      <div className="relative w-full max-w-xs">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-neutral-400" />
        <input
          type="search"
          placeholder="Buscar por nombre o identificación…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full rounded-md border border-neutral-300 py-2 pl-9 pr-4 text-sm focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500"
        />
      </div>

      {/* Tabla */}
      <ClientesTable
        clientes={data?.results ?? []}
        totalCount={data?.count ?? 0}
        pagination={pagination}
        onPaginationChange={(p) =>
          setFiltros({ page: p.pageIndex + 1, page_size: p.pageSize })
        }
        onEdit={handleEditar}
        onDelete={handleEliminar}
        isLoading={isLoading}
      />

      {/* Modal de formulario */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-xl overflow-hidden rounded-xl bg-white shadow-xl">
            <div className="border-b border-neutral-200 px-6 py-4">
              <h2 className="text-base font-semibold text-neutral-900">
                {editando ? 'Editar cliente' : 'Nuevo cliente'}
              </h2>
            </div>
            <div className="px-6 py-5">
              <ClienteForm
                cliente={editando ?? undefined}
                onSubmit={handleSubmit}
                onCancel={() => { setShowForm(false); setEditando(null) }}
                isLoading={crear.isPending || actualizar.isPending}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
