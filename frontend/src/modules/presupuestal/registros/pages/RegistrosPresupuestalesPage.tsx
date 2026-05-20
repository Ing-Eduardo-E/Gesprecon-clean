/**
 * Página principal para gestión de Registros Presupuestales (RP)
 * Segundo documento del ciclo presupuestario
 *
 * Refactorizado: lógica extraída a hooks personalizados,
 * colores semánticos según GUIA_COLORES_MODULARES, soporte dark/light.
 */

import React, { useCallback, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  Plus, Search, Download, AlertTriangle, X, Loader2,
  Upload, ChevronLeft, ChevronRight,
} from 'lucide-react'

import type { RP, ActualizarRPData, CrearRPData } from '../types/rp.types'
import { CrearRPForm } from '../components/forms'
import RPAcciones from '../components/RPAcciones'
import EstadisticasRP from '../components/EstadisticasRP'
import { ImportarRPModal } from '../components/ImportarRPModal'
import EditarRPForm from '../components/forms/EditarRPForm'

import {
  useRPs, useEstadisticasRP, useCrearRP, useActualizarRP,
  useExportarRPs, useRegistrosPageState,
} from '../hooks'
import { RPUtils } from '../utils'
import {
  getColoresEstadoDocumento,
  getColorTipoContrato,
} from '../../shared/formattersRP'
import { analizarErrorPresupuestal, formatearMensajeError } from '../../shared/utils'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { logger } from '@/utils/logger'

// ---------------------------------------------------------------------------
// Componente principal
// ---------------------------------------------------------------------------

export const RegistrosPresupuestalesPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual: vigenciaContexto } = useVigenciaContext()
  const vigenciaActual = vigenciaContexto?.anio

  // Estado centralizado de la página
  const {
    searchTerm, searchTermDebounced, setSearchTerm,
    page, pageSize, pageSizeOptions, setPage, setPageSize,
    filtroEstado, setFiltroEstado,
    mostrandoFormulario, setMostrandoFormulario,
    mostrandoImportModal, setMostrandoImportModal,
  } = useRegistrosPageState()

  // RP en edición
  const [editandoRP, setEditandoRP] = React.useState<RP | null>(null)

  // Data fetching con paginación del servidor
  const {
    data: rpsData, isLoading: isLoadingRPs,
    isFetching: isFetchingRPs, error: errorRPs, refetch: refetchRPs,
  } = useRPs(
    {
      vigencia_fiscal: vigenciaActual,
      search: searchTermDebounced || undefined,
      estado: filtroEstado !== 'ALL' ? filtroEstado : undefined,
    },
    page,
    pageSize,
  )

  const { data: estadisticas, isLoading: isLoadingEstadisticas } = useEstadisticasRP(vigenciaActual)
  const crearRPMutation = useCrearRP()
  const actualizarRPMutation = useActualizarRP()

  // Datos derivados memoizados
  const rps = useMemo(() => rpsData?.results ?? [], [rpsData])
  const total = rpsData?.count ?? 0
  const totalPages = useMemo(() => Math.ceil(total / pageSize), [total, pageSize])

  // Excel export (hook extraído)
  const handleExportar = useExportarRPs(rps, vigenciaActual)

  // Handlers memoizados
  const handleClose = useCallback(() => {
    navigate('/dashboard/presupuestal')
  }, [navigate])

  const handleNuevoRP = useCallback(() => {
    setMostrandoFormulario(true)
  }, [setMostrandoFormulario])

  const handleVolverLista = useCallback(() => {
    setMostrandoFormulario(false)
    setEditandoRP(null)
  }, [setMostrandoFormulario])

  const handleEditarRP = useCallback((rp: RP) => {
    setEditandoRP(rp)
    setMostrandoFormulario(false)
  }, [setMostrandoFormulario])

  const handleSubmitRP = useCallback(async (data: CrearRPData) => {
    try {
      await crearRPMutation.mutateAsync(data)
      setMostrandoFormulario(false)
    } catch (error) {
      const errorPresupuestal = analizarErrorPresupuestal(error)
      if (errorPresupuestal) {
        const msg = formatearMensajeError(errorPresupuestal)
        toast.error(msg.titulo, { description: msg.descripcion, duration: 6000 })
      }
      logger.error('Error al crear RP:', error)
    }
  }, [crearRPMutation, setMostrandoFormulario])

  const handleSubmitEditarRP = useCallback(async (data: ActualizarRPData) => {
    if (!editandoRP) return
    try {
      await actualizarRPMutation.mutateAsync({ id: editandoRP.id, data })
      setEditandoRP(null)
    } catch (error) {
      logger.error('Error al actualizar RP:', error)
      throw error
    }
  }, [editandoRP, actualizarRPMutation])

  const handleImportSuccess = useCallback(() => {
    refetchRPs()
    setMostrandoImportModal(false)
  }, [refetchRPs, setMostrandoImportModal])

  const handleFiltrarPorEstado = useCallback((estado: string) => {
    setFiltroEstado(estado)
  }, [setFiltroEstado])

  // Loading — solo spinner completo en carga inicial (sin datos previos)
  const isInitialLoading = isLoadingRPs && !rpsData
  if (isInitialLoading) {
    return (
      <div className="min-h-screen bg-pres-bg transition-colors">
        <div className="space-y-4 p-6">
          <div className="flex items-center justify-center h-64">
            <Loader2 className="w-8 h-8 animate-spin text-green-600 dark:text-green-400" />
            <span className="ml-2 text-pres-text-secondary transition-colors">Cargando registros presupuestales...</span>
          </div>
        </div>
      </div>
    )
  }

  // Error
  if (errorRPs) {
    return (
      <div className="min-h-screen bg-pres-bg transition-colors">
        <div className="space-y-4 p-6">
          <Card className="border-red-200 dark:border-red-800/50 bg-red-50 dark:bg-red-950/20 transition-colors">
            <CardContent className="pt-6">
              <div className="flex items-center gap-2 text-red-600 dark:text-red-400">
                <AlertTriangle className="w-5 h-5" />
                <span>Error al cargar los registros presupuestales</span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-pres-bg transition-colors">
      <div className="space-y-4 p-6">
      {editandoRP ? (
        <EditarRPForm
          rp={editandoRP}
          onSubmit={handleSubmitEditarRP}
          onCancel={handleVolverLista}
          loading={actualizarRPMutation.isPending}
        />
      ) : mostrandoFormulario ? (
        <CrearRPForm
          onSubmit={handleSubmitRP}
          onCancel={handleVolverLista}
          loading={crearRPMutation.isPending}
        />
      ) : (
        <>
          {/* Header */}
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <span className="pres-code text-green-600 dark:text-green-400 transition-colors">
                [SYSTEM:PRESUPUESTAL:RP]
              </span>
              <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
                REGISTROS PRESUPUESTALES
              </h1>
              <p className="pres-description text-pres-text-secondary transition-colors">
                Comprometer definitivamente los recursos presupuestales — Vigencia {vigenciaActual}
              </p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={handleClose}
              className="h-9 w-9 p-0 flex-shrink-0 transition-all hover:bg-red-50 dark:hover:bg-red-900/20 hover:border-red-300 dark:hover:border-red-700"
              title="Volver al dashboard presupuestal"
            >
              <X className="h-4 w-4 text-pres-text-secondary" />
            </Button>
          </div>

          {/* Estadísticas rápidas - Clic en tarjetas filtra la lista */}
          <div>
            <EstadisticasRP
              estadisticas={estadisticas}
              isLoading={isLoadingEstadisticas}
              onFiltrarPorEstado={handleFiltrarPorEstado}
              estadoActual={filtroEstado}
            />
          </div>

          {/* Filtros y Acciones */}
          <Card className="bg-pres-bg-card border-pres-border transition-colors">
            <CardContent className="pt-2 pb-2">
              <div className="flex flex-col md:flex-row gap-2 items-center">
                {/* Búsqueda */}
                <div className="flex-1 w-full">
                  <div className="relative">
                    <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                    <Input
                      placeholder="Buscar por número RP, contrato, beneficiario, rubro o CDP..."
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                      className="pl-10 pr-10 h-8 text-xs"
                    />
                    {/* Indicador de búsqueda en progreso o botón limpiar */}
                    <div className="absolute right-2 top-1/2 transform -translate-y-1/2">
                      {isFetchingRPs && searchTerm ? (
                        <Loader2 className="h-4 w-4 animate-spin text-green-600" />
                      ) : searchTerm ? (
                        <button
                          type="button"
                          onClick={() => setSearchTerm('')}
                          className="h-4 w-4 rounded-full bg-muted hover:bg-destructive hover:text-destructive-foreground flex items-center justify-center transition-colors"
                          title="Limpiar búsqueda"
                        >
                          <X className="h-3 w-3" />
                        </button>
                      ) : null}
                    </div>
                  </div>
                    {searchTermDebounced && !isFetchingRPs && total === 1 && (
                    <p className="text-xs text-green-600 dark:text-green-400 mt-1">
                      ✓ Coincidencia exacta encontrada
                    </p>
                  )}
                </div>

                {/* Selector de registros por página */}
                <div className="w-full md:w-36">
                  <Select value={pageSize.toString()} onValueChange={value => setPageSize(Number(value))}>
                    <SelectTrigger className="h-8 text-xs">
                      <SelectValue placeholder="Registros por página" />
                    </SelectTrigger>
                    <SelectContent>
                      {pageSizeOptions.map(size => (
                        <SelectItem key={size} value={size.toString()}>
                          {size} por página
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                {/* Botones de acción */}
                <div className="flex gap-2">
                  <Button onClick={handleNuevoRP} className="bg-green-600 hover:bg-green-700 dark:bg-green-700 dark:hover:bg-green-600 h-8 px-3 text-xs transition-colors">
                    <Plus className="w-3.5 h-3.5 mr-2" />
                    Nuevo RP
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => setMostrandoImportModal(true)}
                    className="border-green-600 text-green-600 hover:bg-green-600 hover:text-white dark:border-green-500 dark:text-green-400 dark:hover:bg-green-600 dark:hover:text-white h-8 px-3 text-xs transition-colors"
                  >
                    <Upload className="w-3.5 h-3.5 mr-2" />
                    Importar
                  </Button>
                  <Button
                    variant="outline"
                    onClick={handleExportar}
                    disabled={rps.length === 0}
                    title="Exportar registros presupuestales según estructura de la Contraloría"
                    className="h-8 px-3 text-xs transition-colors"
                  >
                    <Download className="w-3.5 h-3.5 mr-2" />
                    Exportar
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Lista de RPs */}
          <Card className="bg-pres-bg-card border-pres-border transition-colors">
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                    <CardTitle className="text-base font-semibold text-pres-text transition-colors">
                    Lista de RPs - Vigencia {vigenciaActual} ({total} registros)
                  </CardTitle>
                  {filtroEstado !== 'ALL' && (
                    <Badge 
                      variant="secondary" 
                      className="cursor-pointer hover:bg-destructive hover:text-destructive-foreground transition-colors"
                      onClick={() => setFiltroEstado('ALL')}
                      title="Clic para quitar filtro"
                    >
                      {filtroEstado} ✕
                    </Badge>
                  )}
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleExportar}
                  disabled={rps.length === 0}
                  className="h-8 transition-colors"
                >
                  <Download className="w-4 h-4 mr-2" />
                  Exportar Excel
                </Button>
              </div>
            </CardHeader>
            <CardContent className="pt-0">
              <Table>
                <TableHeader>
                  <TableRow className="text-xs">
                    <TableHead className="h-8">Número RP</TableHead>
                    <TableHead className="h-8">Fecha Expedición</TableHead>
                    <TableHead className="h-8">Beneficiario</TableHead>
                    <TableHead className="h-8">Valor</TableHead>
                    <TableHead className="h-8">Estado</TableHead>
                    <TableHead className="h-8">Tipo Contrato</TableHead>
                    <TableHead className="h-8">Objeto Contractual</TableHead>
                    <TableHead className="w-20 h-8">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {rps.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={8} className="py-8 text-center text-xs text-muted-foreground">
                        {searchTerm ?
                          'No se encontraron RPs que coincidan con la búsqueda' :
                          'No hay registros presupuestales disponibles'
                        }
                      </TableCell>
                    </TableRow>
                  ) : (
                    rps.map((rp: RP) => (
                      <TableRow key={rp.id} className="text-xs">
                        <TableCell className="py-1">
                          <div className="font-medium text-primary text-xs">
                            {rp.numero_rp}
                          </div>
                        </TableCell>
                        <TableCell className="py-1">
                          <div className="text-xs">
                            {rp.fecha_expedicion
                              ? RPUtils.formatearFecha(rp.fecha_expedicion)
                              : 'Sin fecha'
                            }
                          </div>
                        </TableCell>
                        <TableCell className="py-1">
                          <div>
                            <div className="text-xs font-medium text-green-600 dark:text-green-400 transition-colors">
                              {rp.beneficiario_nombre || 'No asignado'}
                            </div>
                            {rp.beneficiario_documento && (
                              <div className="text-[10px] text-muted-foreground">
                                {rp.beneficiario_documento}
                              </div>
                            )}
                          </div>
                        </TableCell>
                        <TableCell className="py-1">
                          <div className="text-xs font-semibold text-green-700 dark:text-green-400 transition-colors">
                            {RPUtils.formatearValor(rp.valor_contrato)}
                          </div>
                        </TableCell>
                        <TableCell className="py-1">
                          <Badge
                            className={`text-[10px] px-1 py-0 transition-colors ${getColoresEstadoDocumento(rp.estado)}`}
                          >
                            {rp.estado}
                          </Badge>
                        </TableCell>
                        <TableCell className="py-1">
                          <Badge 
                            className={`text-[10px] px-1 py-0 transition-colors ${getColorTipoContrato(rp.tipo_contrato)}`}
                            variant="outline"
                          >
                            {rp.tipo_contrato}
                          </Badge>
                        </TableCell>
                        <TableCell className="py-1">
                          <div className="text-xs max-w-48 truncate" title={rp.objeto_contractual}>
                            {rp.objeto_contractual || 'Sin especificar'}
                          </div>
                        </TableCell>
                        <TableCell className="py-1">
                          <div className="flex items-center gap-1">
                            <RPAcciones
                              rp={rp}
                              onEditar={handleEditarRP}
                            />
                          </div>
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                  {isLoadingRPs && (
                    <TableRow>
                      <TableCell colSpan={8} className="py-4 text-center text-xs text-muted-foreground">
                        Cargando RPs...
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>

              {/* Controles de paginación */}
              {total > 0 && (
                <div className="flex items-center justify-between mt-4 pt-4 border-t border-pres-border">
                  <div className="text-xs text-muted-foreground">
                    Mostrando {((page - 1) * pageSize) + 1} a {Math.min(page * pageSize, total)} de {total} registros
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setPage(prev => Math.max(1, prev - 1))}
                      disabled={page === 1 || isLoadingRPs}
                      className="h-7 px-2 text-xs"
                    >
                      <ChevronLeft className="h-3 w-3" />
                    </Button>
                    <span className="text-xs text-muted-foreground">
                      Página {page} de {Math.ceil(total / pageSize)}
                    </span>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => setPage(prev => Math.min(Math.ceil(total / pageSize), prev + 1))}
                      disabled={page >= Math.ceil(total / pageSize) || isLoadingRPs}
                      className="h-7 px-2 text-xs"
                    >
                      <ChevronRight className="h-3 w-3" />
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </>
      )}

      </div>
      {/* Modal de importación de RPs desde Excel */}
      <ImportarRPModal
        isOpen={mostrandoImportModal}
        onClose={() => setMostrandoImportModal(false)}
        onSuccess={handleImportSuccess}
        vigenciaActual={vigenciaActual || 0}
      />
    </div>
  )
}
