/**
 * Lista/Tabla de Beneficiarios con Filtros y Acciones
 * Sistema GESPRECON - Módulo Independiente
 *
 * Características:
 * - Filtros: búsqueda, tipo, estado
 * - Acciones: ver, editar, activar/inactivar, eliminar
 * - Loading skeleton
 * - Empty state
 * - Responsive design
 * - <400 líneas
 */

import { useState } from 'react'
import axios from 'axios'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from '@/components/ui/table'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import {
  Edit,
  Trash2,
  Eye,
  CheckCircle2,
  XCircle,
  Users,
  Search,
  Plus,
  Power,
  PowerOff,
  AlertTriangle,
} from 'lucide-react'
import {
  useListarBeneficiarios,
  useEliminarBeneficiario,
  useActivarBeneficiario,
  useInactivarBeneficiario
} from '../hooks/useBeneficiarios'
import { TarjetaBeneficiario } from './TarjetaBeneficiario'
import type { Beneficiario } from '../types/beneficiarios.types'
import {
  TipoBeneficiario,
  EstadoBeneficiario,
  TipoBeneficiarioLabels,
  TipoPersonaLabels
} from '../types/beneficiarios.types'

// ============================================================================
// TIPOS
// ============================================================================

interface ListaBeneficiariosProps {
  /** Callback para crear nuevo beneficiario */
  onCrear?: () => void

  /** Callback para editar beneficiario */
  onEditar?: (beneficiario: Beneficiario) => void

  /** Filtros iniciales */
  filtrosIniciales?: {
    tipo_beneficiario?: TipoBeneficiario
    solo_responsables?: boolean
  }

  /** Filtro de tipo controlado externamente (oculta el selector integrado) */
  filtroTipo?: TipoBeneficiario

  /** Ocultar el selector de tipo (cuando viene desde un tab externo) */
  ocultarFiltroTipo?: boolean
}

// ============================================================================
// COMPONENTE
// ============================================================================

export function ListaBeneficiarios({
  onCrear,
  onEditar,
  filtrosIniciales,
  filtroTipo: filtroTipoExterno,
  ocultarFiltroTipo = false,
}: ListaBeneficiariosProps) {
  // Estados locales
  const [busqueda, setBusqueda] = useState('')
  const [filtroTipoInterno, setFiltroTipoInterno] = useState<string>(
    filtroTipoExterno || filtrosIniciales?.tipo_beneficiario || 'TODOS'
  )
  const filtroTipo = filtroTipoExterno || filtroTipoInterno
  const [filtroEstado, setFiltroEstado] = useState<string>('TODOS')
  const [soloResponsables, setSoloResponsables] = useState(filtrosIniciales?.solo_responsables || false)

  // Estados para modales
  const [beneficiarioSeleccionado, setBeneficiarioSeleccionado] = useState<Beneficiario | null>(null)
  const [mostrarDetalle, setMostrarDetalle] = useState(false)
  const [beneficiarioAEliminar, setBeneficiarioAEliminar] = useState<Beneficiario | null>(null)
  const [errorEliminacion, setErrorEliminacion] = useState<{
    titulo: string
    detalle: string
    relaciones: Record<string, string>
  } | null>(null)

  // React Query hooks
  const { data: beneficiarios, isLoading, error } = useListarBeneficiarios({
    search: busqueda.length >= 2 ? busqueda : undefined,
    tipo_beneficiario: filtroTipo !== 'TODOS' ? (filtroTipo as TipoBeneficiario) : undefined,
    estado: filtroEstado !== 'TODOS' ? (filtroEstado as EstadoBeneficiario) : undefined,
    solo_responsables: soloResponsables
  })

  const { mutate: eliminar } = useEliminarBeneficiario()
  const { mutate: activar } = useActivarBeneficiario()
  const { mutate: inactivar } = useInactivarBeneficiario()

  // Handlers
  const handleVerDetalle = (beneficiario: Beneficiario) => {
    setBeneficiarioSeleccionado(beneficiario)
    setMostrarDetalle(true)
  }

  const handleToggleEstado = (beneficiario: Beneficiario) => {
    if (beneficiario.estado === EstadoBeneficiario.ACTIVO) {
      inactivar(beneficiario.id)
    } else {
      activar(beneficiario.id)
    }
  }

  const handleEliminar = () => {
    if (beneficiarioAEliminar) {
      eliminar(beneficiarioAEliminar.id, {
        onSuccess: () => {
          setBeneficiarioAEliminar(null)
        },
        onError: (error: unknown) => {
          if (axios.isAxiosError(error) && error.response?.status === 400) {
            const data = error.response.data
            setErrorEliminacion({
              titulo: data.error || 'No se puede eliminar',
              detalle: data.detalle || 'El beneficiario tiene registros vinculados',
              relaciones: data.relaciones || {},
            })
            setBeneficiarioAEliminar(null)
          }
        },
      })
    }
  }

  // Loading skeleton
  if (isLoading) {
    return (
      <div className="space-y-3">
        {[1, 2, 3, 4, 5].map((i) => (
          <div key={i} className="h-16 bg-gray-200 rounded animate-pulse" />
        ))}
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Filtros y búsqueda */}
      <div className="flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[250px]">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-gray-400" />
          <Input
            placeholder="Buscar por nombre, documento, email..."
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            className="pl-9"
          />
        </div>

        {!ocultarFiltroTipo && (
          <Select value={filtroTipoInterno} onValueChange={setFiltroTipoInterno}>
            <SelectTrigger className="w-[200px]">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="TODOS">Todos los tipos</SelectItem>
              {Object.entries(TipoBeneficiarioLabels).map(([key, label]) => (
                <SelectItem key={key} value={key}>{label}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        )}

        <Select value={filtroEstado} onValueChange={setFiltroEstado}>
          <SelectTrigger className="w-[150px]">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="TODOS">Todos</SelectItem>
            <SelectItem value="ACTIVO">Activos</SelectItem>
            <SelectItem value="INACTIVO">Inactivos</SelectItem>
          </SelectContent>
        </Select>

        {onCrear && (
          <Button onClick={onCrear} className="ml-auto">
            <Plus className="h-4 w-4 mr-2" />
            Nuevo
          </Button>
        )}
      </div>

      {/* Error state */}
      {error && (
        <div className="flex flex-col items-center justify-center py-12 text-red-500 border rounded-md bg-red-50">
          <XCircle className="h-16 w-16 mb-4" />
          <p className="text-lg font-medium">Error al cargar beneficiarios</p>
          <p className="text-sm">{error instanceof Error ? error.message : 'Error desconocido'}</p>
        </div>
      )}

      {/* Empty state - sin resultados */}
      {!error && beneficiarios && beneficiarios.length === 0 && (
        <div className="flex flex-col items-center justify-center py-12 text-gray-500 border rounded-md bg-gray-50">
          <Users className="h-16 w-16 text-gray-300 mb-4" />
          <p className="text-lg font-medium">No hay beneficiarios registrados</p>
          <p className="text-sm mb-4">
            {busqueda || filtroTipo !== 'TODOS' || filtroEstado !== 'TODOS'
              ? 'No se encontraron resultados con los filtros aplicados'
              : 'Comience registrando su primer beneficiario'}
          </p>
          {onCrear && !busqueda && filtroTipo === 'TODOS' && filtroEstado === 'TODOS' && (
            <Button onClick={onCrear}>
              <Plus className="h-4 w-4 mr-2" />
              Crear Beneficiario
            </Button>
          )}
        </div>
      )}

      {/* Tabla - solo si hay resultados */}
      {!error && beneficiarios && beneficiarios.length > 0 && (
        <>
          <div className="rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Beneficiario</TableHead>
              <TableHead>Identificación</TableHead>
              <TableHead>Tipo</TableHead>
              <TableHead>Contacto</TableHead>
              <TableHead>Estado</TableHead>
              <TableHead className="text-right">Acciones</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {beneficiarios.map((beneficiario) => (
              <TableRow key={beneficiario.id}>
                <TableCell>
                  <div>
                    <div className="font-medium">{beneficiario.nombre_completo}</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400 truncate max-w-[200px]">
                      {beneficiario.direccion}
                    </div>
                  </div>
                </TableCell>
                <TableCell>
                  <div className="text-sm">
                    <div className="font-mono">{beneficiario.numero_identificacion}</div>
                    <Badge variant="outline" className="text-xs mt-1">
                      {TipoPersonaLabels[beneficiario.tipo_persona]}
                    </Badge>
                  </div>
                </TableCell>
                <TableCell>
                  <Badge variant="secondary" className="text-xs">
                    {TipoBeneficiarioLabels[beneficiario.tipo_beneficiario]}
                  </Badge>
                </TableCell>
                <TableCell>
                  <div className="text-xs space-y-1">
                    {beneficiario.email && <div className="truncate max-w-[150px]">{beneficiario.email}</div>}
                    {beneficiario.telefono && <div>{beneficiario.telefono}</div>}
                  </div>
                </TableCell>
                <TableCell>
                  {beneficiario.estado === EstadoBeneficiario.ACTIVO ? (
                    <Badge className="bg-green-500 text-white text-xs">
                      <CheckCircle2 className="h-3 w-3 mr-1" />
                      Activo
                    </Badge>
                  ) : (
                    <Badge variant="secondary" className="text-xs">
                      <XCircle className="h-3 w-3 mr-1" />
                      Inactivo
                    </Badge>
                  )}
                </TableCell>
                <TableCell className="text-right">
                  <div className="flex justify-end gap-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleVerDetalle(beneficiario)}
                      className="h-8 w-8 p-0"
                    >
                      <Eye className="h-4 w-4" />
                    </Button>
                    {onEditar && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onEditar(beneficiario)}
                        className="h-8 w-8 p-0"
                      >
                        <Edit className="h-4 w-4" />
                      </Button>
                    )}
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleToggleEstado(beneficiario)}
                      className="h-8 w-8 p-0"
                    >
                      {beneficiario.estado === EstadoBeneficiario.ACTIVO ? (
                        <PowerOff className="h-4 w-4 text-orange-500" />
                      ) : (
                        <Power className="h-4 w-4 text-green-500" />
                      )}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setBeneficiarioAEliminar(beneficiario)}
                      className="h-8 w-8 p-0 hover:bg-red-50"
                    >
                      <Trash2 className="h-4 w-4 text-red-500" />
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
          </Table>
        </div>

        {/* Contador */}
        <div className="text-sm text-gray-500 text-center">
          {beneficiarios.length} {beneficiarios.length === 1 ? 'beneficiario' : 'beneficiarios'}
        </div>
      </>
      )}

      {/* MODAL: Detalle */}
      <Dialog open={mostrarDetalle} onOpenChange={setMostrarDetalle}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Detalle del Beneficiario</DialogTitle>
            <DialogDescription>
              Información completa del beneficiario
            </DialogDescription>
          </DialogHeader>
          {beneficiarioSeleccionado && (
            <TarjetaBeneficiario
              beneficiario={beneficiarioSeleccionado}
              modo="completo"
            />
          )}
        </DialogContent>
      </Dialog>

      {/* ALERT DIALOG: Confirmar eliminación */}
      <AlertDialog
        open={!!beneficiarioAEliminar}
        onOpenChange={(open) => !open && setBeneficiarioAEliminar(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>¿Eliminar beneficiario?</AlertDialogTitle>
            <AlertDialogDescription>
              ¿Está seguro de eliminar a{' '}
              <strong>{beneficiarioAEliminar?.nombre_completo}</strong>?
              Esta acción no se puede deshacer.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction onClick={handleEliminar} className="bg-red-500 hover:bg-red-600">
              Eliminar
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* DIALOG: Error al eliminar (tiene relaciones activas) */}
      <Dialog open={!!errorEliminacion} onOpenChange={(open) => !open && setErrorEliminacion(null)}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-red-600">
              <AlertTriangle className="h-5 w-5" />
              {errorEliminacion?.titulo}
            </DialogTitle>
            <DialogDescription>
              {errorEliminacion?.detalle}
            </DialogDescription>
          </DialogHeader>
          {errorEliminacion && Object.keys(errorEliminacion.relaciones).length > 0 && (
            <div className="space-y-2 py-2">
              <p className="text-sm font-medium text-foreground">Módulos con registros vinculados:</p>
              <ul className="space-y-1.5">
                {Object.entries(errorEliminacion.relaciones).map(([modulo, descripcion]) => (
                  <li key={modulo} className="flex items-start gap-2 text-sm bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-800 rounded-lg px-3 py-2">
                    <XCircle className="h-4 w-4 text-red-500 mt-0.5 shrink-0" />
                    <span className="text-foreground">{descripcion}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          <DialogFooter>
            <Button variant="outline" onClick={() => setErrorEliminacion(null)}>Cerrar</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
