/**
 * Página principal para gestión de Vigencias Futuras Presupuestales
 * Ley 819 de 2003 (Arts. 10-12) y Decreto 111 de 1996 (Arts. 23-24)
 */
import React, { useState, useCallback, memo } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from '@/components/ui/select'
import {
  CalendarRange, Search, Plus, Loader2, DollarSign, FileCheck, Filter,
  ChevronLeft, ChevronRight,
} from 'lucide-react'
import { cn } from '@/lib/theme'
import {
  TipoVigenciaFutura, EstadoVigenciaFutura,
  LABELS_TIPO_VF, LABELS_ESTADO_VF,
} from '../types/vigencia-futura.types'
import type {
  AutorizacionVigenciaFutura, FiltrosVigenciasFuturas,
} from '../types/vigencia-futura.types'
import { useVigenciasFuturas, useResumenVigenciasFuturas } from '../hooks/useVigenciasFuturas'
import {
  VigenciasFuturasTable,
  DetalleVigenciaFuturaModal,
  CrearVigenciaFuturaModal,
  AprobarVigenciaFuturaModal,
  AnularVigenciaFuturaModal,
} from '../components'

const formatCurrency = (v: number | string): string =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(Number(v))

/* ─── Tarjetas de resumen ───────────────────────────────────────────────── */

const StatCards = memo(function StatCards({ resumen }: { resumen: ReturnType<typeof useResumenVigenciasFuturas>['data'] }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <CalendarRange className="h-8 w-8 text-indigo-600 dark:text-indigo-400" />
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary">Total Autorizaciones</p>
              <p className="text-2xl font-bold text-pres-text">{resumen?.total_autorizaciones ?? 0}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <DollarSign className="h-8 w-8 text-green-600 dark:text-green-400" />
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary">Valor Total</p>
              <p className="text-2xl font-bold text-pres-text">{formatCurrency(resumen?.total_valor ?? 0)}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <FileCheck className="h-8 w-8 text-amber-600 dark:text-amber-400" />
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary">Ordinarias</p>
              <p className="text-2xl font-bold text-pres-text">{resumen?.por_tipo?.ORDINARIA ?? 0}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-pres-bg-card border-pres-border transition-colors">
        <CardContent className="pt-6">
          <div className="flex items-center">
            <FileCheck className="h-8 w-8 text-purple-600 dark:text-purple-400" />
            <div className="ml-4">
              <p className="text-sm font-medium text-pres-text-secondary">Excepcionales</p>
              <p className="text-2xl font-bold text-pres-text">{resumen?.por_tipo?.EXCEPCIONAL ?? 0}</p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
})

/* ─── Página ────────────────────────────────────────────────────────────── */

export function VigenciasFuturasPage() {
  const [filtros, setFiltros] = useState<FiltrosVigenciasFuturas>({ page: 1, page_size: 20 })
  const [searchText, setSearchText] = useState('')

  // Modals
  const [crearOpen, setCrearOpen] = useState(false)
  const [detalleOpen, setDetalleOpen] = useState(false)
  const [aprobarOpen, setAprobarOpen] = useState(false)
  const [anularOpen, setAnularOpen] = useState(false)
  const [selectedVF, setSelectedVF] = useState<AutorizacionVigenciaFutura | null>(null)

  const { data, isLoading } = useVigenciasFuturas(filtros)
  const { data: resumen } = useResumenVigenciasFuturas()

  const handleSearch = useCallback(() => {
    setFiltros((prev) => ({ ...prev, search: searchText || undefined, page: 1 }))
  }, [searchText])

  const handleFilterChange = useCallback((key: keyof FiltrosVigenciasFuturas, value: string) => {
    setFiltros((prev) => ({
      ...prev,
      [key]: value === 'TODOS' ? undefined : value,
      page: 1,
    }))
  }, [])

  const handleVerDetalle = useCallback((vf: AutorizacionVigenciaFutura) => {
    setSelectedVF(vf)
    setDetalleOpen(true)
  }, [])

  const handleAprobar = useCallback((vf: AutorizacionVigenciaFutura) => {
    setSelectedVF(vf)
    setAprobarOpen(true)
  }, [])

  const handleAnular = useCallback((vf: AutorizacionVigenciaFutura) => {
    setSelectedVF(vf)
    setAnularOpen(true)
  }, [])

  const handlePageChange = useCallback((newPage: number) => {
    setFiltros((prev) => ({ ...prev, page: newPage }))
  }, [])

  const totalPages = data ? Math.ceil(data.count / (filtros.page_size ?? 20)) : 0
  const currentPage = filtros.page ?? 1

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-pres-text flex items-center gap-2">
            <CalendarRange className="h-7 w-7 text-indigo-600 dark:text-indigo-400" />
            Vigencias Futuras
          </h1>
          <p className="text-sm text-pres-text-secondary mt-1">
            Gestión de autorizaciones de vigencias futuras presupuestales — Ley 819/2003
          </p>
        </div>
        <Button onClick={() => setCrearOpen(true)}>
          <Plus className="h-4 w-4 mr-2" />
          Nueva Vigencia Futura
        </Button>
      </div>

      {/* Resumen */}
      <StatCards resumen={resumen} />

      {/* Filtros */}
      <Card className="bg-pres-bg-card border-pres-border">
        <CardContent className="pt-4">
          <div className="flex flex-wrap items-end gap-3">
            <div className="flex-1 min-w-[200px]">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-pres-text-secondary" />
                <Input
                  placeholder="Buscar por número, objeto..."
                  value={searchText}
                  onChange={(e) => setSearchText(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                  className="pl-9 bg-pres-bg border-pres-border"
                />
              </div>
            </div>

            <div className="w-[160px]">
              <Select
                value={filtros.tipo ?? 'TODOS'}
                onValueChange={(v) => handleFilterChange('tipo', v)}
              >
                <SelectTrigger className="bg-pres-bg border-pres-border">
                  <SelectValue placeholder="Tipo" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="TODOS">Todos los tipos</SelectItem>
                  {Object.entries(LABELS_TIPO_VF).map(([key, label]) => (
                    <SelectItem key={key} value={key}>{label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="w-[180px]">
              <Select
                value={filtros.estado ?? 'TODOS'}
                onValueChange={(v) => handleFilterChange('estado', v)}
              >
                <SelectTrigger className="bg-pres-bg border-pres-border">
                  <SelectValue placeholder="Estado" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="TODOS">Todos los estados</SelectItem>
                  {Object.entries(LABELS_ESTADO_VF).map(([key, label]) => (
                    <SelectItem key={key} value={key}>{label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <Button variant="outline" onClick={handleSearch}>
              <Filter className="h-4 w-4 mr-1" /> Filtrar
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Tabla */}
      <VigenciasFuturasTable
        data={data?.results ?? []}
        isLoading={isLoading}
        onVerDetalle={handleVerDetalle}
        onAprobar={handleAprobar}
        onAnular={handleAnular}
      />

      {/* Paginación */}
      {data && data.count > 0 && (
        <div className="flex items-center justify-between text-sm text-pres-text-secondary">
          <span>
            Mostrando {((currentPage - 1) * (filtros.page_size ?? 20)) + 1}
            –{Math.min(currentPage * (filtros.page_size ?? 20), data.count)} de {data.count}
          </span>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={!data.previous}
              onClick={() => handlePageChange(currentPage - 1)}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <span>Página {currentPage} de {totalPages}</span>
            <Button
              variant="outline"
              size="sm"
              disabled={!data.next}
              onClick={() => handlePageChange(currentPage + 1)}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}

      {/* Modals */}
      <CrearVigenciaFuturaModal
        isOpen={crearOpen}
        onClose={() => setCrearOpen(false)}
      />
      <DetalleVigenciaFuturaModal
        isOpen={detalleOpen}
        onClose={() => { setDetalleOpen(false); setSelectedVF(null) }}
        vigenciaFutura={selectedVF}
      />
      <AprobarVigenciaFuturaModal
        isOpen={aprobarOpen}
        onClose={() => { setAprobarOpen(false); setSelectedVF(null) }}
        vigenciaFutura={selectedVF}
      />
      <AnularVigenciaFuturaModal
        isOpen={anularOpen}
        onClose={() => { setAnularOpen(false); setSelectedVF(null) }}
        vigenciaFutura={selectedVF}
      />
    </div>
  )
}
