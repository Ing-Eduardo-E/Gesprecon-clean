/**
 * Página principal para gestión de Pagos Presupuestales (PP)
 * Cuarto documento del ciclo presupuestario
 * Colores semánticos: getWorkflowColors('pago') → teal
 * 
 * FLUJO SIMPLIFICADO: ELABORADO → PAGADO (con fecha_expedicion)
 */
import React, { useState, useEffect, useCallback, memo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { formatISODate } from '@/utils/dateUtils'
import { Button } from '@/components/ui/button'
import { Plus, DollarSign, CheckCircle, CheckCircle2, XCircle, Search, Download, Upload, AlertTriangle, Pencil, Eye, X, Loader2 } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { cn } from '@/lib/theme'
import { getWorkflowColors, getMetricColors } from '@/lib/module-colors'
import { toast } from 'sonner'
import { EstadoPP, MedioPago, LABELS_ESTADO_PP, LABELS_MEDIO_PAGO } from '../types/pp.types'
import type { EstadisticasPP } from '../types/pp.types'
import { useVigencia } from '@/modules/vigencias/hooks/useVigencia'
import { usePagos, useEstadisticasPP } from '../hooks/usePagos'
import type { PP } from '../types/pp.types'
import { ppService } from '../services/pp.service'
import {
  CrearPPModal,
  EditarPPModal,
  ConfirmarPagoModal,
  AnularPPModal,
  ImportarPPModal,
  DetallePPModal,
} from '../components'

/* ── Colores semánticos del workflow 'pago' ─────────────────────────── */
const pagoColors = getWorkflowColors('pago')
const successColors = getMetricColors('success')
const warningColors = getMetricColors('warning')

/* ── Utilidades fuera del componente (no se recrean en cada render) ── */
const getEstadoColor = (estado: EstadoPP): string => {
  const colores: Record<EstadoPP, string> = {
    [EstadoPP.ELABORADO]: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
    [EstadoPP.PAGADO]: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    [EstadoPP.ANULADO]: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
  }
  return colores[estado] || 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300'
}

const getMedioPagoColor = (medio: MedioPago): string => {
  const colores: Record<MedioPago, string> = {
    [MedioPago.TRANSFERENCIA]: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    [MedioPago.CHEQUE]: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-300',
    [MedioPago.EFECTIVO]: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    [MedioPago.CONSIGNACION]: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900/30 dark:text-cyan-300',
    [MedioPago.NOTA_CREDITO]: 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300',
  }
  return colores[medio] || 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300'
}

const formatCurrency = (amount: number): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(amount)

const formatDate = (dateStr?: string): string => {
  if (!dateStr) return '-'
  return formatISODate(dateStr)
}

/* ── Componente memoizado: tarjetas de estadísticas ─────────────────── */
interface StatCardsProps {
  estadisticas: EstadisticasPP | undefined
  pps: PP[]
}

const StatCards = memo(function StatCards({ estadisticas, pps }: StatCardsProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <DollarSign className={cn('h-8 w-8', pagoColors.icon)} />
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary transition-colors">Total PPs</p>
              <p className="text-2xl font-bold text-pres-text transition-colors">{estadisticas?.total_general || pps.length}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <div className={cn('h-8 w-8 rounded-full flex items-center justify-center', warningColors.iconBg)}>
              <DollarSign className={cn('w-4 h-4', warningColors.icon)} />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary transition-colors">Pendientes</p>
              <p className={cn('text-2xl font-bold', warningColors.icon)}>
                {estadisticas?.total_elaborados || pps.filter(p => p.estado === EstadoPP.ELABORADO).length}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <div className={cn('h-8 w-8 rounded-full flex items-center justify-center', successColors.iconBg)}>
              <CheckCircle className={cn('w-4 h-4', successColors.icon)} />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary transition-colors">Pagados</p>
              <p className={cn('text-2xl font-bold', successColors.icon)}>
                {estadisticas?.total_pagados || pps.filter(p => p.estado === EstadoPP.PAGADO).length}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <div className={cn('h-8 w-8 rounded-full flex items-center justify-center', pagoColors.cardBg)}>
              <span className={cn('font-semibold text-sm', pagoColors.text)}>$</span>
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary transition-colors">Valor Pagado</p>
              <p className={cn('text-lg font-bold', pagoColors.text)}>
                {formatCurrency(estadisticas?.valor_pagados || 0)}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
})

export const PagosPresupuestalesPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigencia()

  const handleCerrar = useCallback(() => {
    navigate('/dashboard/presupuestal')
  }, [navigate])

  // Estado de búsqueda con debounce
  const [searchTerm, setSearchTermInternal] = useState('')
  const [searchTermDebounciado, setSearchTermDebounciado] = useState('')

  // Debounce para el término de búsqueda (300ms)
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearchTermDebounciado(searchTerm)
    }, 300)
    return () => clearTimeout(timer)
  }, [searchTerm])

  const setSearchTerm = useCallback((value: string) => {
    setSearchTermInternal(value)
  }, [])

  // Estados para controlar modales
  const [showCrearModal, setShowCrearModal] = useState(false)
  const [showEditarModal, setShowEditarModal] = useState(false)
  const [showConfirmarPagoModal, setShowConfirmarPagoModal] = useState(false)
  const [showAnularModal, setShowAnularModal] = useState(false)
  const [showImportarModal, setShowImportarModal] = useState(false)
  const [showDetalleModal, setShowDetalleModal] = useState(false)
  const [ppSeleccionado, setPPSeleccionado] = useState<PP | null>(null)
  const [descargandoPPId, setDescargandoPPId] = useState<number | null>(null)

  // Fetch data usando React Query hooks con búsqueda del backend
  const { data: ppsData, isLoading, isFetching, error } = usePagos({
    vigencia_fiscal: vigenciaActual?.anio,
    search: searchTermDebounciado || undefined,
  })
  const { data: estadisticas } = useEstadisticasPP(vigenciaActual?.anio)

  const pps = ppsData?.results || []
  const totalPPs = ppsData?.count || 0

  // Solo mostrar carga inicial cuando no hay datos previos
  const isInitialLoading = isLoading && !ppsData

  // Handlers estabilizados con useCallback
  const handleCrearPP = useCallback(() => setShowCrearModal(true), [])

  const handleEditarPP = useCallback((pp: PP) => {
    setPPSeleccionado(pp)
    setShowEditarModal(true)
  }, [])

  const handleConfirmarPago = useCallback((pp: PP) => {
    setPPSeleccionado(pp)
    setShowConfirmarPagoModal(true)
  }, [])

  const handleAnularPP = useCallback((pp: PP) => {
    setPPSeleccionado(pp)
    setShowAnularModal(true)
  }, [])

  const handleVerDetalle = useCallback((pp: PP) => {
    setPPSeleccionado(pp)
    setShowDetalleModal(true)
  }, [])

  const handleModalSuccess = useCallback(() => {
    // React Query invalida el caché automáticamente
  }, [])

  const handleDescargarPDF = useCallback(async (pp: PP) => {
    if (descargandoPPId === pp.id) return

    setDescargandoPPId(pp.id)
    try {
      await ppService.descargarPDF(pp.id)
      toast.success(`PDF de ${pp.numero_pp} descargado correctamente`)
    } catch (error) {
      const message = error instanceof Error ? error.message : 'No fue posible descargar el PDF del PP'
      toast.error('Error al descargar PDF', { description: message })
    } finally {
      setDescargandoPPId(null)
    }
  }, [descargandoPPId])

  // Handlers de cierre de modales
  const handleCloseCrear = useCallback(() => setShowCrearModal(false), [])
  const handleCloseEditar = useCallback(() => setShowEditarModal(false), [])
  const handleCloseConfirmar = useCallback(() => setShowConfirmarPagoModal(false), [])
  const handleCloseAnular = useCallback(() => setShowAnularModal(false), [])
  const handleCloseImportar = useCallback(() => setShowImportarModal(false), [])
  const handleCloseDetalle = useCallback(() => setShowDetalleModal(false), [])

  if (isInitialLoading) {
    return (
      <div className="min-h-screen bg-pres-bg transition-colors">
        <div className="space-y-4 p-6">
          <div className="flex items-center justify-center h-64">
            <Loader2 className={cn('w-8 h-8 animate-spin', pagoColors.icon)} />
            <span className="ml-2 text-pres-text-secondary">Cargando pagos presupuestales...</span>
          </div>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen bg-pres-bg transition-colors">
        <div className="space-y-4 p-6">
          <Card className="border-red-200 dark:border-red-800/50 bg-red-50 dark:bg-red-950/20 transition-colors">
            <CardContent className="pt-6">
              <div className="flex items-center gap-3">
                <AlertTriangle className="h-5 w-5 text-red-600 dark:text-red-400" />
                <div>
                  <p className="font-semibold text-red-900 dark:text-red-200">Error al cargar los pagos</p>
                  <p className="text-sm text-red-700 dark:text-red-300 mt-1">{error.message || 'Error desconocido'}</p>
                </div>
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
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="space-y-1">
          <span className={cn('pres-code transition-colors', pagoColors.icon)}>
            [SYSTEM:PRESUPUESTAL:PP]
          </span>
          <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
            PAGOS PRESUPUESTALES
          </h1>
          <p className="pres-description text-pres-text-secondary transition-colors">
            Gestión de PP — Cuarto documento del ciclo presupuestario
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            className={cn(
              'bg-gradient-to-r text-white shadow-sm h-9 text-xs gap-1.5 font-bold tracking-wide transition-all',
              pagoColors.gradient
            )}
            size="sm"
            onClick={handleCrearPP}
          >
            <Plus className="h-3.5 w-3.5" />
            NUEVO PP
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={handleCerrar}
            className={cn(
              'h-9 w-9 p-0 flex-shrink-0 transition-all',
              'hover:bg-red-50 dark:hover:bg-red-900/20',
              'hover:border-red-300 dark:hover:border-red-700'
            )}
            title="Volver al dashboard presupuestal"
          >
            <X className="h-4 w-4 text-pres-text-secondary" />
          </Button>
        </div>
      </div>

      {/* Filtros y búsqueda */}
      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
                <Input
                  placeholder="Buscar por número PP, OP, beneficiario, concepto..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10 pr-10 h-10 bg-pres-bg-card text-pres-text border-pres-border transition-colors"
                />
                {/* Spinner de carga inline durante búsqueda */}
                {isFetching && searchTerm && (
                  <Loader2 className={cn('absolute right-10 top-1/2 transform -translate-y-1/2 h-4 w-4 animate-spin', pagoColors.icon)} />
                )}
                {searchTerm && (
                  <button
                    onClick={() => setSearchTerm('')}
                      className="absolute right-3 top-1/2 transform -translate-y-1/2 text-pres-text-muted hover:text-pres-text transition-colors"
                    title="Limpiar búsqueda"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
              {/* Indicador de búsqueda activa */}
              {searchTermDebounciado && !isFetching && (
                <div className="mt-2 flex items-center gap-2 text-sm">
                  <span className="text-pres-text-secondary">
                    Resultados para: <span className={cn('font-medium', pagoColors.text)}>"{searchTermDebounciado}"</span>
                  </span>
                  {pps.length > 0 && pps[0]?.numero_pp?.toLowerCase() === searchTermDebounciado.toLowerCase() && (
                    <span className="px-2 py-0.5 bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 text-xs rounded-full">
                      Coincidencia exacta
                    </span>
                  )}
                </div>
              )}
            </div>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowImportarModal(true)}
              >
                <Upload className="w-4 h-4 mr-2" />
                Importar Excel
              </Button>
              <Button variant="outline" size="sm">
                <Download className="w-4 h-4 mr-2" />
                Exportar
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Estadísticas rápidas (componente memoizado) */}
      <StatCards estadisticas={estadisticas} pps={pps} />

      {/* Lista de PPs */}
      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardHeader className="pb-2">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base font-semibold text-pres-text transition-colors">Pagos Presupuestales</CardTitle>
              <CardDescription className="text-xs">
                {totalPPs} pago(s) encontrado(s)
              </CardDescription>
            </div>
            <Button
              variant="outline"
              size="sm"
              className="h-8"
            >
              <Download className="w-4 h-4 mr-2" />
              Exportar Excel
            </Button>
          </div>
        </CardHeader>
        <CardContent className="pt-0">
          {pps.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              <DollarSign className="h-10 w-10 mx-auto mb-3 opacity-50" />
              <p className="text-sm font-medium">No se encontraron pagos presupuestales</p>
              <p className="text-xs mt-1">Intenta ajustar los filtros o crear un nuevo PP</p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="text-xs">
                  <TableHead className="h-8">Número PP</TableHead>
                  <TableHead className="h-8">OP</TableHead>
                  <TableHead className="h-8">Beneficiario</TableHead>
                  <TableHead className="h-8">Valor</TableHead>
                  <TableHead className="h-8">Estado</TableHead>
                  <TableHead className="h-8">Medio Pago</TableHead>
                  <TableHead className="h-8">Fecha Pago</TableHead>
                  <TableHead className="w-20 h-8">Acciones</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {pps.map((pp) => (
                  <TableRow key={pp.id} className="text-xs">
                    <TableCell className="py-1">
                      <div className="font-medium text-primary text-xs">
                        {pp.numero_pp}
                      </div>
                    </TableCell>
                    <TableCell className="py-1">
                      <div className="text-xs font-mono">
                        {pp.numero_op}
                      </div>
                    </TableCell>
                    <TableCell className="py-1">
                      <div>
                        <div className={cn('text-xs font-medium transition-colors', pagoColors.text)}>
                          {pp.beneficiario_nombre}
                        </div>
                        <div className="text-[10px] text-muted-foreground truncate max-w-[200px]">
                          {pp.concepto_pago}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell className="py-1">
                      <div className={cn('text-xs font-semibold transition-colors', successColors.icon)}>
                        {formatCurrency(pp.valor_pago)}
                      </div>
                    </TableCell>
                    <TableCell className="py-1">
                      <Badge className={`text-[10px] px-1 py-0 ${getEstadoColor(pp.estado)}`}>
                        {LABELS_ESTADO_PP[pp.estado]}
                      </Badge>
                    </TableCell>
                    <TableCell className="py-1">
                      <Badge className={`text-[10px] px-1 py-0 ${getMedioPagoColor(pp.medio_pago)}`} variant="outline">
                        {LABELS_MEDIO_PAGO[pp.medio_pago]}
                      </Badge>
                    </TableCell>
                    <TableCell className="py-1">
                      <div className="text-xs">
                        {formatDate(pp.fecha_expedicion)}
                      </div>
                    </TableCell>
                    <TableCell className="py-1">
                      <div className="flex gap-1">
                        {/* Botón Ver Detalle */}
                        <div title="Ver detalle del PP">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleVerDetalle(pp)}
                            className="h-6 w-6 p-0 hover:bg-blue-100 dark:hover:bg-blue-900/30"
                          >
                            <Eye className="h-3 w-3" />
                          </Button>
                        </div>

                        {/* Botón Descargar PDF */}
                        <div title="Descargar PDF del PP">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleDescargarPDF(pp)}
                            className="h-6 w-6 p-0 hover:bg-indigo-100 dark:hover:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400"
                            disabled={descargandoPPId === pp.id}
                          >
                            {descargandoPPId === pp.id ? (
                              <Loader2 className="h-3 w-3 animate-spin" />
                            ) : (
                              <Download className="h-3 w-3" />
                            )}
                          </Button>
                        </div>

                        {/* Botón Editar */}
                        {pp.esta_elaborado && (
                          <div title="Editar PP">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleEditarPP(pp)}
                              className="h-6 w-6 p-0 hover:bg-teal-100 dark:hover:bg-teal-900/30 text-teal-600 dark:text-teal-400 transition-colors"
                            >
                              <Pencil className="h-3 w-3" />
                            </Button>
                          </div>
                        )}

                        {/* Botón Confirmar Pago */}
                        {pp.puede_confirmarse && (
                          <div title="Confirmar Pago">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleConfirmarPago(pp)}
                              className="h-6 w-6 p-0 hover:bg-green-100 dark:hover:bg-green-900/30 text-green-600"
                            >
                              <CheckCircle2 className="h-3 w-3" />
                            </Button>
                          </div>
                        )}

                        {/* Botón Anular */}
                        {pp.puede_anularse && (
                          <div title="Anular PP">
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => handleAnularPP(pp)}
                              className="h-6 w-6 p-0 hover:bg-red-100 dark:hover:bg-red-900/30 text-red-600"
                            >
                              <XCircle className="h-3 w-3" />
                            </Button>
                          </div>
                        )}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Modales */}
      <CrearPPModal
        isOpen={showCrearModal}
        onClose={handleCloseCrear}
        onSuccess={handleModalSuccess}
      />

      <EditarPPModal
        isOpen={showEditarModal}
        onClose={handleCloseEditar}
        onSuccess={handleModalSuccess}
        pp={ppSeleccionado}
      />

      <ConfirmarPagoModal
        isOpen={showConfirmarPagoModal}
        onClose={handleCloseConfirmar}
        onSuccess={handleModalSuccess}
        pp={ppSeleccionado}
      />

      <AnularPPModal
        isOpen={showAnularModal}
        onClose={handleCloseAnular}
        onSuccess={handleModalSuccess}
        pp={ppSeleccionado}
      />

      <ImportarPPModal
        isOpen={showImportarModal}
        onClose={handleCloseImportar}
        onSuccess={handleModalSuccess}
        vigenciaFiscal={vigenciaActual?.anio}
      />

      <DetallePPModal
        isOpen={showDetalleModal}
        onClose={handleCloseDetalle}
        pp={ppSeleccionado}
      />
      </div>
    </div>
  )
}
