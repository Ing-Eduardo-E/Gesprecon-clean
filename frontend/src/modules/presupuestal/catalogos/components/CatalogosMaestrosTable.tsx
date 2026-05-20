/**
 * Componente CatalogosMaestrosTable
 * Tabla de catálogos maestros con filtros, paginación y acciones CRUD (SuperAdmin)
 */

import React, { useState } from 'react'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  ChevronLeft,
  ChevronRight,
  Loader2,
  Edit3,
  Trash2,
  Search,
  AlertCircle,
  Plus,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { useCatalogosMaestros } from '../hooks/useCatalogosMaestros'
import type { TipoCatalogo } from '../types/catalogos.types'
import type { CatalogoMaestro } from '../services/catalogosMaestrosService'

interface CatalogosMaestrosTableProps {
  tipoCatalogo: TipoCatalogo
  onAgregar: () => void
  onEditar: (catalogo: CatalogoMaestro) => void
  onEliminar: (catalogo: CatalogoMaestro) => void
}

export const CatalogosMaestrosTable: React.FC<CatalogosMaestrosTableProps> = ({
  tipoCatalogo,
  onAgregar,
  onEditar,
  onEliminar,
}) => {
  // Estados de filtros
  const [searchTerm, setSearchTerm] = useState('')
  const [nivelFiltro, setNivelFiltro] = useState<number | undefined>()
  const [tipoFiltro, setTipoFiltro] = useState<'A' | 'C' | undefined>()
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState<number | undefined>(50)

  // Obtener catálogos con filtros
  const { data, isLoading, error } = useCatalogosMaestros({
    tipo_catalogo: tipoCatalogo,
    nivel: nivelFiltro,
    tipo: tipoFiltro,
    search: searchTerm || undefined,
    page,
    page_size: pageSize,
  })

  const catalogos = data?.results || []
  const totalPages = data?.num_pages || 0

  // Handlers
  const handleSearch = (value: string) => {
    setSearchTerm(value)
    setPage(1) // Reset a página 1 al buscar
  }

  const handleNivelChange = (value: string) => {
    setNivelFiltro(value === 'todos' ? undefined : parseInt(value))
    setPage(1)
  }

  const handleTipoChange = (value: string) => {
    setTipoFiltro(value === 'todos' ? undefined : (value as 'A' | 'C'))
    setPage(1)
  }

  const handlePreviousPage = () => {
    if (page > 1) setPage(page - 1)
  }

  const handleNextPage = () => {
    if (page < totalPages) setPage(page + 1)
  }

  const handlePageSizeChange = (value: string) => {
    if (value === 'todos') {
      setPageSize(undefined)
    } else {
      setPageSize(parseInt(value))
    }
    setPage(1) // Reset a página 1 al cambiar tamaño
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-12 space-y-4">
        <div className="w-16 h-16 rounded-full bg-red-500/20 flex items-center justify-center">
          <AlertCircle className="w-8 h-8 text-red-400" />
        </div>
        <div className="text-center">
          <p className="font-semibold text-slate-800">Error al cargar catálogos</p>
          <p className="text-sm text-slate-500 mt-1">
            {error instanceof Error ? error.message : 'Error desconocido'}
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Filtros */}
      <div className="flex flex-col md:flex-row gap-3">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <Input
            placeholder="Buscar por código o nombre..."
            value={searchTerm}
            onChange={(e) => handleSearch(e.target.value)}
            className="pl-10"
          />
        </div>

        <Select value={nivelFiltro?.toString() || 'todos'} onValueChange={handleNivelChange}>
          <SelectTrigger className="w-full md:w-40">
            <SelectValue placeholder="Nivel" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="todos">Todos los niveles</SelectItem>
            {[1, 2, 3, 4, 5, 6].map((n) => (
              <SelectItem key={n} value={n.toString()}>
                Nivel {n}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={tipoFiltro || 'todos'} onValueChange={handleTipoChange}>
          <SelectTrigger className="w-full md:w-40">
            <SelectValue placeholder="Tipo" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="todos">Todos los tipos</SelectItem>
            <SelectItem value="A">Auxiliar</SelectItem>
            <SelectItem value="C">Cuenta Final</SelectItem>
          </SelectContent>
        </Select>

        <Button
          onClick={onAgregar}
          className="bg-green-600 hover:bg-green-700 text-white w-full md:w-auto"
        >
          <Plus className="w-4 h-4 mr-2" />
          Agregar
        </Button>
      </div>

      {/* Tabla */}
      <div className="border border-slate-200 dark:border-slate-700 rounded-lg overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="font-semibold">Código</TableHead>
              <TableHead className="font-semibold">Nombre</TableHead>
              <TableHead className="font-semibold text-center w-24">Nivel</TableHead>
              <TableHead className="font-semibold text-center w-32">Tipo</TableHead>
              <TableHead className="font-semibold text-right w-32">Acciones</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={5} className="h-40">
                  <div className="flex flex-col items-center justify-center space-y-3">
                    <Loader2 className="w-8 h-8 animate-spin text-slate-400" />
                    <p className="text-sm text-slate-500">Cargando catálogos...</p>
                  </div>
                </TableCell>
              </TableRow>
            ) : catalogos.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="h-40 text-center">
                  <p className="text-sm text-slate-500">
                    No se encontraron registros
                  </p>
                </TableCell>
              </TableRow>
            ) : (
              catalogos.map((catalogo) => (
                <TableRow
                  key={catalogo.id}
                  className="hover:bg-slate-50 transition-colors"
                >
                  <TableCell>
                    <span className="font-mono font-semibold text-sm">
                      {catalogo.codigo_completo}
                    </span>
                  </TableCell>
                  <TableCell>
                    <span className="text-sm">{catalogo.nombre_cuenta}</span>
                  </TableCell>
                  <TableCell className="text-center">
                    <Badge variant="outline" className="font-mono">
                      {catalogo.nivel}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-center">
                    <Badge
                      variant={catalogo.tipo === 'C' ? 'default' : 'secondary'}
                      className={cn(
                        catalogo.tipo === 'C'
                          ? 'bg-green-500/20 text-green-700 hover:bg-green-500/30'
                          : 'bg-blue-500/20 text-blue-700 hover:bg-blue-500/30'
                      )}
                    >
                      {catalogo.tipo === 'C' ? 'Final' : 'Auxiliar'}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center justify-end space-x-2">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onEditar(catalogo)}
                        className="hover:bg-blue-50"
                        title="Editar rubro"
                      >
                        <Edit3 className="w-4 h-4 text-blue-600" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onEliminar(catalogo)}
                        className="hover:bg-red-50"
                        title="Eliminar rubro"
                      >
                        <Trash2 className="w-4 h-4 text-red-600" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Paginación */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <p className="text-sm text-slate-500">
            Mostrando {catalogos.length} de {data?.count || 0} registros
          </p>
          {pageSize && totalPages > 1 && (
            <p className="text-sm text-slate-400">
              (Página {page} de {totalPages})
            </p>
          )}
        </div>

        <div className="flex items-center gap-3">
          {/* Selector de registros por página */}
          <div className="flex items-center gap-2">
            <span className="text-sm text-slate-600">Mostrar:</span>
            <Select
              value={pageSize?.toString() || 'todos'}
              onValueChange={handlePageSizeChange}
            >
              <SelectTrigger className="w-28">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="20">20</SelectItem>
                <SelectItem value="50">50</SelectItem>
                <SelectItem value="100">100</SelectItem>
                <SelectItem value="todos">Todos</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {/* Botones de navegación */}
          {pageSize && totalPages > 1 && (
            <div className="flex items-center space-x-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handlePreviousPage}
                disabled={page === 1}
              >
                <ChevronLeft className="w-4 h-4" />
                Anterior
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleNextPage}
                disabled={page === totalPages}
              >
                Siguiente
                <ChevronRight className="w-4 h-4" />
              </Button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default CatalogosMaestrosTable
