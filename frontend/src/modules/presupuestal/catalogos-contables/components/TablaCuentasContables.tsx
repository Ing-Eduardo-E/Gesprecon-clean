/**
 * Tabla de Cuentas Contables con CRUD
 */
import React, { useState, useEffect } from 'react'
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import {
  Loader2,
  Search,
  Edit,
  Trash2,
  Plus,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'
import { catalogosContablesService } from '../services/catalogosContablesService'
import type { TipoEntidadContable, CatalogoContable } from '../types/catalogoContable.types'
import { EditarCuentaModal } from './EditarCuentaModal'
import { CrearCuentaModal } from './CrearCuentaModal'
import { logger } from '@/utils/logger'

interface TablaCuentasContablesProps {
  tipoEntidad: TipoEntidadContable
  onDataChange?: () => void
}

export const TablaCuentasContables: React.FC<TablaCuentasContablesProps> = ({
  tipoEntidad,
  onDataChange,
}) => {
  const [cuentas, setCuentas] = useState<CatalogoContable[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [search, setSearch] = useState('')
  const [claseFilter, setClaseFilter] = useState<string>('todas')
  const [naturalezaFilter, setNaturalezaFilter] = useState<string>('todas')
  const [page, setPage] = useState(1)
  const [pageSize] = useState(50)
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(0)
  const [cuentaEditando, setCuentaEditando] = useState<CatalogoContable | null>(null)
  const [modalCrearOpen, setModalCrearOpen] = useState(false)

  const cargarCuentas = React.useCallback(async () => {
    setIsLoading(true)
    try {
      const response = await catalogosContablesService.listarCuentas({
        tipo_entidad: tipoEntidad,
        page,
        page_size: pageSize,
        search,
        clase: claseFilter === 'todas' ? '' : claseFilter,
        naturaleza: naturalezaFilter === 'todas' ? '' : naturalezaFilter,
      })

      setCuentas(response.results)
      setTotal(response.total)
      setTotalPages(response.total_pages)
    } catch (error) {
      logger.error('Error cargando cuentas:', error)
    } finally {
      setIsLoading(false)
    }
  }, [tipoEntidad, page, pageSize, search, claseFilter, naturalezaFilter])

  useEffect(() => {
    cargarCuentas()
  }, [cargarCuentas])

  const handleEliminar = async (cuenta: CatalogoContable) => {
    const confirmacion = window.confirm(
      `¿Está seguro de eliminar la cuenta ${cuenta.codigo} - ${cuenta.denominacion}?\n\nEsta acción NO se puede deshacer.`
    )

    if (!confirmacion) return

    try {
      await catalogosContablesService.eliminarCuenta(cuenta.id)
      await cargarCuentas()
      if (onDataChange) onDataChange()
    } catch (error) {
      const axiosError = error as { response?: { data?: { error?: string } } }
      alert(axiosError.response?.data?.error || 'Error al eliminar cuenta')
    }
  }

  const handleSuccessEdit = () => {
    setCuentaEditando(null)
    cargarCuentas()
    if (onDataChange) onDataChange()
  }

  const handleSuccessCreate = () => {
    setModalCrearOpen(false)
    cargarCuentas()
    if (onDataChange) onDataChange()
  }

  const handleSearchChange = (value: string) => {
    setSearch(value)
    setPage(1) // Reset a primera página
  }

  const getNaturalezaBadge = (naturaleza: string) => {
    return naturaleza === 'DEBITO' ? (
      <Badge variant="default" className="bg-blue-600">Débito</Badge>
    ) : (
      <Badge variant="default" className="bg-green-600">Crédito</Badge>
    )
  }

  return (
    <div className="space-y-4">
      {/* Filtros y búsqueda */}
      <div className="flex gap-4 items-center">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <Input
            placeholder="Buscar por código o denominación..."
            value={search}
            onChange={(e) => handleSearchChange(e.target.value)}
            className="pl-10"
          />
        </div>

        <Select value={claseFilter} onValueChange={setClaseFilter}>
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Todas las clases" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="todas">Todas las clases</SelectItem>
            {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((clase) => (
              <SelectItem key={clase} value={clase.toString()}>
                Clase {clase}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Select value={naturalezaFilter} onValueChange={setNaturalezaFilter}>
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Todas las naturalezas" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="todas">Todas</SelectItem>
            <SelectItem value="DEBITO">Débito</SelectItem>
            <SelectItem value="CREDITO">Crédito</SelectItem>
          </SelectContent>
        </Select>

        <Button onClick={() => setModalCrearOpen(true)}>
          <Plus className="mr-2 h-4 w-4" />
          Nueva Cuenta
        </Button>
      </div>

      {/* Tabla */}
      <div className="border rounded-lg">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Código</TableHead>
              <TableHead>Denominación</TableHead>
              <TableHead className="text-center">Clase</TableHead>
              <TableHead className="text-center">Nivel</TableHead>
              <TableHead className="text-center">Naturaleza</TableHead>
              <TableHead className="text-right">Acciones</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-12">
                  <Loader2 className="h-8 w-8 animate-spin mx-auto text-gray-400" />
                  <p className="mt-2 text-gray-500">Cargando cuentas...</p>
                </TableCell>
              </TableRow>
            ) : cuentas.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-12 text-gray-500">
                  No se encontraron cuentas
                </TableCell>
              </TableRow>
            ) : (
              cuentas.map((cuenta) => (
                <TableRow key={cuenta.id}>
                  <TableCell className="font-mono">{cuenta.codigo}</TableCell>
                  <TableCell className="max-w-md truncate">{cuenta.denominacion}</TableCell>
                  <TableCell className="text-center">
                    <Badge variant="outline">{cuenta.clase_contable}</Badge>
                  </TableCell>
                  <TableCell className="text-center">{cuenta.nivel}</TableCell>
                  <TableCell className="text-center">
                    {getNaturalezaBadge(cuenta.naturaleza)}
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-2">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setCuentaEditando(cuenta)}
                      >
                        <Edit className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleEliminar(cuenta)}
                      >
                        <Trash2 className="h-4 w-4 text-red-600" />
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
      {total > 0 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-gray-600">
            Mostrando {(page - 1) * pageSize + 1} - {Math.min(page * pageSize, total)} de {total.toLocaleString()} cuentas
          </p>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page - 1)}
              disabled={page === 1}
            >
              <ChevronLeft className="h-4 w-4" />
              Anterior
            </Button>

            <span className="text-sm">
              Página {page} de {totalPages}
            </span>

            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(page + 1)}
              disabled={page === totalPages}
            >
              Siguiente
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}

      {/* Modales */}
      {cuentaEditando && (
        <EditarCuentaModal
          isOpen={true}
          onClose={() => setCuentaEditando(null)}
          cuenta={cuentaEditando}
          onSuccess={handleSuccessEdit}
        />
      )}

      <CrearCuentaModal
        isOpen={modalCrearOpen}
        onClose={() => setModalCrearOpen(false)}
        tipoEntidad={tipoEntidad}
        onSuccess={handleSuccessCreate}
      />
    </div>
  )
}
