/**
 * Pagina principal para gestion de Reservas Presupuestales y Cuentas por Pagar
 * Art. 89 Decreto 111 de 1996
 * Colores semanticos: getWorkflowColors('reserva') -> orange
 */
import React, { useState, useEffect, useCallback, memo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { formatISODate } from '@/utils/dateUtils'
import {
  BookOpen, Search, Eye, Play, XCircle, Clock, AlertTriangle,
  Loader2, Archive, DollarSign, TrendingUp, Filter, ChevronLeft,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from '@/components/ui/table'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import { cn } from '@/lib/theme'
import { getWorkflowColors, getMetricColors } from '@/lib/module-colors'
import {
  TipoReserva, EstadoReserva, TipoGastoReserva,
  LABELS_TIPO_RESERVA, LABELS_ESTADO_RESERVA, LABELS_TIPO_GASTO,
} from '../types/reserva.types'
import type {
  ReservaPresupuestal,
  ResumenReservas,
  TipoReserva as TipoReservaType,
  EstadoReserva as EstadoReservaType,
  TipoGastoReserva as TipoGastoReservaType,
} from '../types/reserva.types'
import { useVigencia } from '@/modules/vigencias/hooks/useVigencia'
import { useReservas, useResumenReservas, useFenecerVencidas } from '../hooks/useReservas'
import {
  DetalleReservaModal,
  EjecutarReservaModal,
  CancelarReservaModal,
  FenecerReservaModal,
  ConstituirReservasModal,
  LimitesReservasInfo,
} from '../components'

const reservaColors = getWorkflowColors('reserva')
const successColors = getMetricColors('success')
const warningColors = getMetricColors('warning')
const dangerColors = getMetricColors('danger')

const getEstadoColor = (estado: string): string => {
  const colores: Record<string, string> = {
    CONSTITUIDA: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    EN_EJECUCION: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
    EJECUTADA: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    CANCELADA: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
    FENECIDA: 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300',
  }
  return colores[estado] || 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300'
}

const getTipoColor = (tipo: string): string => {
  return tipo === 'RESERVA'
    ? 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-300'
    : 'bg-violet-100 text-violet-800 dark:bg-violet-900/30 dark:text-violet-300'
}

const formatCurrency = (amount: number | string): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(Number(amount))

const formatDate = (dateStr?: string): string => {
  if (!dateStr) return '-'
  return formatISODate(dateStr)
}

/* Tarjetas de resumen */
interface StatCardsProps {
  resumen: ResumenReservas | undefined
  reservas: ReservaPresupuestal[]
}

const StatCards = memo(function StatCards({ resumen, reservas }: StatCardsProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <Archive className={cn('h-8 w-8', reservaColors.icon)} />
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary transition-colors">Total Reservas</p>
              <p className="text-2xl font-bold text-pres-text transition-colors">{resumen?.total_reservas ?? reservas.filter(r => r.tipo_reserva === 'RESERVA').length}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <DollarSign className="h-8 w-8 text-violet-600 dark:text-violet-400" />
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary transition-colors">Cuentas por Pagar</p>
              <p className="text-2xl font-bold text-pres-text transition-colors">{resumen?.total_cuentas_pagar ?? reservas.filter(r => r.tipo_reserva === 'CUENTA_PAGAR').length}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <div className={cn('h-8 w-8 rounded-full flex items-center justify-center', warningColors.iconBg)}>
              <AlertTriangle className={cn('w-4 h-4', warningColors.icon)} />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary transition-colors">Pendientes</p>
              <p className={cn('text-2xl font-bold', warningColors.icon)}>
                {resumen ? (resumen.constituidas + resumen.en_ejecucion) : reservas.filter(r => r.estado === 'CONSTITUIDA' || r.estado === 'EN_EJECUCION').length}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <div className={cn('h-8 w-8 rounded-full flex items-center justify-center', reservaColors.iconBg)}>
              <TrendingUp className={cn('w-4 h-4', reservaColors.icon)} />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary transition-colors">Valor Total</p>
              <p className={cn('text-lg font-bold', reservaColors.text)}>
                {formatCurrency(resumen?.valor_total ?? 0)}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
})

export const ReservasPresupuestalesPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigencia()
  const fenecerVencidasMutation = useFenecerVencidas()

  const handleCerrar = useCallback(() => {
    navigate('/dashboard/presupuestal')
  }, [navigate])

  // Busqueda con debounce
  const [searchTerm, setSearchTermInternal] = useState('')
  const [searchDebounced, setSearchDebounced] = useState('')

  useEffect(() => {
    const timer = setTimeout(() => setSearchDebounced(searchTerm), 300)
    return () => clearTimeout(timer)
  }, [searchTerm])

  const setSearchTerm = useCallback((value: string) => {
    setSearchTermInternal(value)
  }, [])

  // Filtros
  const [filtroTipo, setFiltroTipo] = useState<string>('all')
  const [filtroEstado, setFiltroEstado] = useState<string>('all')
  const [filtroGasto, setFiltroGasto] = useState<string>('all')
  const [filtroVencidas, setFiltroVencidas] = useState<boolean>(false)

  // Modales
  const [showConstituir, setShowConstituir] = useState(false)
  const [showDetalle, setShowDetalle] = useState(false)
  const [showEjecutar, setShowEjecutar] = useState(false)
  const [showCancelar, setShowCancelar] = useState(false)
  const [showFenecer, setShowFenecer] = useState(false)
  const [reservaSeleccionada, setReservaSeleccionada] = useState<ReservaPresupuestal | null>(null)

  // Data
  const { data: reservasData, isLoading, isFetching } = useReservas({
    vigencia_ejecucion: vigenciaActual?.anio,
    search: searchDebounced || undefined,
    tipo_reserva: filtroTipo !== 'all' ? (filtroTipo as TipoReservaType) : undefined,
    estado: filtroEstado !== 'all' ? (filtroEstado as EstadoReservaType) : undefined,
    tipo_gasto: filtroGasto !== 'all' ? (filtroGasto as TipoGastoReservaType) : undefined,
    vencidas: filtroVencidas || undefined,
  })

  const { data: resumen } = useResumenReservas(vigenciaActual?.anio)
  const reservas = reservasData?.results ?? []

  const handleAccion = useCallback((reserva: ReservaPresupuestal, accion: 'detalle' | 'ejecutar' | 'cancelar' | 'fenecer') => {
    setReservaSeleccionada(reserva)
    if (accion === 'detalle') setShowDetalle(true)
    else if (accion === 'ejecutar') setShowEjecutar(true)
    else if (accion === 'cancelar') setShowCancelar(true)
    else if (accion === 'fenecer') setShowFenecer(true)
  }, [])

  const puedeEjecutar = (r: ReservaPresupuestal) =>
    r.estado === 'CONSTITUIDA' || r.estado === 'EN_EJECUCION'

  const puedeCancelar = (r: ReservaPresupuestal) =>
    r.estado === 'CONSTITUIDA' || r.estado === 'EN_EJECUCION'

  const puedeFenecer = (r: ReservaPresupuestal) =>
    (r.estado === 'CONSTITUIDA' || r.estado === 'EN_EJECUCION') && r.esta_vencida

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="icon" onClick={handleCerrar}>
            <ChevronLeft className="h-5 w-5" />
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-pres-text transition-colors">
              Reservas Presupuestales y Cuentas por Pagar
            </h1>
            <p className="text-sm text-pres-text-secondary transition-colors">
              Art. 89 Decreto 111 de 1996 | Vigencia {vigenciaActual?.anio ?? '—'}
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => fenecerVencidasMutation.mutate()}
            disabled={fenecerVencidasMutation.isPending}
            className="border-amber-300 text-amber-700 hover:bg-amber-50 dark:border-amber-700 dark:text-amber-300 dark:hover:bg-amber-900/20"
          >
            {fenecerVencidasMutation.isPending ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Clock className="mr-2 h-4 w-4" />}
            Fenecer Vencidas
          </Button>
          <Button
            onClick={() => setShowConstituir(true)}
            className="bg-orange-600 hover:bg-orange-700 text-white"
          >
            <BookOpen className="mr-2 h-4 w-4" />
            Constituir Reservas
          </Button>
        </div>
      </div>

      {/* Stat Cards */}
      <StatCards resumen={resumen} reservas={reservas} />

      {/* Límites Art. 78 */}
      {vigenciaActual?.anio && (
        <LimitesReservasInfo vigenciaOrigen={vigenciaActual.anio} />
      )}

      {/* Filtros */}
      <Card className="bg-pres-bg-card border-pres-border">
        <CardContent className="pt-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="relative flex-1 min-w-64">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-pres-text-secondary" />
              <Input
                placeholder="Buscar por número, rubro, concepto..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 bg-pres-bg-card border-pres-border text-pres-text"
              />
            </div>

            <Select value={filtroTipo} onValueChange={setFiltroTipo}>
              <SelectTrigger className="w-48 bg-pres-bg-card border-pres-border text-pres-text">
                <SelectValue placeholder="Tipo" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Todos los tipos</SelectItem>
                <SelectItem value="RESERVA">Reserva Presupuestal</SelectItem>
                <SelectItem value="CUENTA_PAGAR">Cuenta por Pagar</SelectItem>
              </SelectContent>
            </Select>

            <Select value={filtroEstado} onValueChange={setFiltroEstado}>
              <SelectTrigger className="w-44 bg-pres-bg-card border-pres-border text-pres-text">
                <SelectValue placeholder="Estado" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Todos los estados</SelectItem>
                <SelectItem value="CONSTITUIDA">Constituida</SelectItem>
                <SelectItem value="EN_EJECUCION">En Ejecución</SelectItem>
                <SelectItem value="EJECUTADA">Ejecutada</SelectItem>
                <SelectItem value="CANCELADA">Cancelada</SelectItem>
                <SelectItem value="FENECIDA">Fenecida</SelectItem>
              </SelectContent>
            </Select>

            <Select value={filtroGasto} onValueChange={setFiltroGasto}>
              <SelectTrigger className="w-48 bg-pres-bg-card border-pres-border text-pres-text">
                <SelectValue placeholder="Tipo Gasto" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">Todos los gastos</SelectItem>
                <SelectItem value="FUNCIONAMIENTO">Funcionamiento</SelectItem>
                <SelectItem value="INVERSION">Inversión</SelectItem>
                <SelectItem value="SERVICIO_DEUDA">Servicio Deuda</SelectItem>
              </SelectContent>
            </Select>

            <Button
              variant={filtroVencidas ? 'default' : 'outline'}
              size="sm"
              onClick={() => setFiltroVencidas(!filtroVencidas)}
              className={filtroVencidas ? 'bg-red-600 hover:bg-red-700 text-white' : ''}
            >
              <AlertTriangle className="mr-1 h-3 w-3" />
              Vencidas
            </Button>

            {isFetching && <Loader2 className="h-4 w-4 animate-spin text-pres-text-secondary" />}
          </div>
        </CardContent>
      </Card>

      {/* Tabla */}
      <Card className="bg-pres-bg-card border-pres-border">
        <CardContent className="p-0">
          {isLoading ? (
            <div className="flex justify-center py-12">
              <Loader2 className="h-8 w-8 animate-spin text-orange-500" />
            </div>
          ) : reservas.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-pres-text-secondary">
              <Archive className="h-12 w-12 mb-4 opacity-40" />
              <p className="text-lg font-medium">No hay reservas presupuestales</p>
              <p className="text-sm">Las reservas se crean al cierre de vigencia fiscal</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow className="border-pres-border">
                    <TableHead className="text-pres-text-secondary">Número</TableHead>
                    <TableHead className="text-pres-text-secondary">Tipo</TableHead>
                    <TableHead className="text-pres-text-secondary">Estado</TableHead>
                    <TableHead className="text-pres-text-secondary">Rubro</TableHead>
                    <TableHead className="text-pres-text-secondary text-right">Constituido</TableHead>
                    <TableHead className="text-pres-text-secondary text-right">Pendiente</TableHead>
                    <TableHead className="text-pres-text-secondary">% Ejec.</TableHead>
                    <TableHead className="text-pres-text-secondary">F. Límite</TableHead>
                    <TableHead className="text-pres-text-secondary text-center">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {reservas.map((reserva) => (
                    <TableRow
                      key={reserva.id}
                      className="border-pres-border hover:bg-orange-50/50 dark:hover:bg-orange-900/10 cursor-pointer"
                      onClick={() => handleAccion(reserva, 'detalle')}
                    >
                      <TableCell className="font-mono text-sm text-pres-text">{reserva.numero_reserva}</TableCell>
                      <TableCell>
                        <Badge className={getTipoColor(reserva.tipo_reserva)} variant="outline">
                          {LABELS_TIPO_RESERVA[reserva.tipo_reserva] ?? reserva.tipo_reserva}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-1">
                          <Badge className={getEstadoColor(reserva.estado)}>
                            {LABELS_ESTADO_RESERVA[reserva.estado] ?? reserva.estado}
                          </Badge>
                          {reserva.esta_vencida && (
                            <AlertTriangle className="h-3.5 w-3.5 text-red-500" />
                          )}
                        </div>
                      </TableCell>
                      <TableCell className="max-w-40">
                        <p className="font-mono text-xs text-pres-text">{reserva.rubro_codigo}</p>
                        <p className="text-xs text-pres-text-secondary truncate">{reserva.rubro_nombre}</p>
                      </TableCell>
                      <TableCell className="text-right font-medium text-pres-text">{formatCurrency(reserva.valor_constituido)}</TableCell>
                      <TableCell className={cn('text-right font-medium', reserva.valor_pendiente > 0 ? 'text-amber-600 dark:text-amber-400' : 'text-green-600 dark:text-green-400')}>
                        {formatCurrency(reserva.valor_pendiente)}
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <div className="w-16 bg-gray-200 dark:bg-gray-700 rounded-full h-1.5">
                            <div className={`bg-orange-500 h-1.5 rounded-full w-[${Math.min(reserva.porcentaje_ejecucion, 100)}%]`} />
                          </div>
                          <span className="text-xs text-pres-text-secondary">{reserva.porcentaje_ejecucion.toFixed(0)}%</span>
                        </div>
                      </TableCell>
                      <TableCell className="text-sm text-pres-text">{formatDate(reserva.fecha_limite_ejecucion)}</TableCell>
                      <TableCell>
                        <div className="flex items-center justify-center gap-1" onClick={(e) => e.stopPropagation()}>
                          <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => handleAccion(reserva, 'detalle')}>
                            <Eye className="h-3.5 w-3.5" />
                          </Button>
                          {puedeEjecutar(reserva) && (
                            <Button variant="ghost" size="icon" className="h-7 w-7 text-green-600 hover:text-green-700" onClick={() => handleAccion(reserva, 'ejecutar')}>
                              <Play className="h-3.5 w-3.5" />
                            </Button>
                          )}
                          {puedeCancelar(reserva) && (
                            <Button variant="ghost" size="icon" className="h-7 w-7 text-red-600 hover:text-red-700" onClick={() => handleAccion(reserva, 'cancelar')}>
                              <XCircle className="h-3.5 w-3.5" />
                            </Button>
                          )}
                          {puedeFenecer(reserva) && (
                            <Button variant="ghost" size="icon" className="h-7 w-7 text-amber-600 hover:text-amber-700" onClick={() => handleAccion(reserva, 'fenecer')}>
                              <Clock className="h-3.5 w-3.5" />
                            </Button>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>

              {/* Paginacion simple */}
              {reservasData && reservasData.count > reservas.length && (
                <div className="flex justify-center p-4 border-t border-pres-border">
                  <p className="text-sm text-pres-text-secondary">
                    Mostrando {reservas.length} de {reservasData.count} resultados
                  </p>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Modales */}
      <ConstituirReservasModal
        isOpen={showConstituir}
        onClose={() => setShowConstituir(false)}
      />
      <DetalleReservaModal
        isOpen={showDetalle}
        onClose={() => { setShowDetalle(false); setReservaSeleccionada(null) }}
        reserva={reservaSeleccionada}
      />
      <EjecutarReservaModal
        isOpen={showEjecutar}
        onClose={() => { setShowEjecutar(false); setReservaSeleccionada(null) }}
        reserva={reservaSeleccionada}
      />
      <CancelarReservaModal
        isOpen={showCancelar}
        onClose={() => { setShowCancelar(false); setReservaSeleccionada(null) }}
        reserva={reservaSeleccionada}
      />
      <FenecerReservaModal
        isOpen={showFenecer}
        onClose={() => { setShowFenecer(false); setReservaSeleccionada(null) }}
        reserva={reservaSeleccionada}
      />
    </div>
  )
}
