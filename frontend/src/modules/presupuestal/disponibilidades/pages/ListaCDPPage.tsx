import React, { useState, useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Plus, Search, X, Upload } from 'lucide-react'
import { toast } from 'sonner'
import { TutorialButton } from '@/components/ui/TutorialButton'
import { listaCDPTutorial } from '@/hooks/tutorials/tutorialConfigs'
import { EstadoCDP, ESTADO_CDP_LABELS } from '../types/cdp.types'
import type { DisponibilidadPresupuestal } from '../types/cdp.types'
import { getModuleColors } from '@/lib/module-colors'
import { cn } from '@/lib/theme'

// Importaciones de componentes extraídos
import { useListaCDP } from '../hooks/useListaCDP'
import EstadisticasCDP from '../components/EstadisticasCDP'
import TablaCDPs from '../components/TablaCDPs'
import VistaPreviewCDP from '../components/VistaPreviewCDP'
import ImportarCDPModal from '../components/ImportarCDPModal'
import IniciarProcesoModal from '../components/IniciarProcesoModal'
import { cdpCrudService } from '../services/cdp.crud.service'
import { logger } from '@/utils/logger'

interface ListaCDPPageProps {
  onCerrar?: () => void
  onNuevoCDP?: () => void
  onEditarCDP?: (id: number) => void
  onVerDetalleCDP?: (id: number) => void
}

const ListaCDPPage: React.FC<ListaCDPPageProps> = ({ onCerrar, onNuevoCDP, onEditarCDP, onVerDetalleCDP }) => {
  const navigate = useNavigate()

  // Colores del módulo presupuestal
  const moduleColors = getModuleColors('presupuestal')

  // Hook personalizado con toda la lógica de CDPs
  const {
    cdpsFiltrados,
    filtroTexto,
    setFiltroTexto,
    filtroEstado,
    setFiltroEstado,
    loading,
    error,
    page,
    setPage,
    pageSize,
    setPageSize,
    total,
    vigenciaActual,
    estadisticas,
    estadisticasCorregidas,
    loadingEstadisticas,
    handleAnularCDP,
    ESTADO_TODOS
  } = useListaCDP()

  // Opciones para el tamaño de página
  const pageSizeOptions = useMemo(() => [10, 20, 50, 100], [])

  // Estado para vista previa del CDP
  const [cdpSeleccionado, setCdpSeleccionado] = useState<DisponibilidadPresupuestal | null>(null)
  const [mostrandoVistaPrevia, setMostrandoVistaPrevia] = useState(false)

  // Estado para modal de importación
  const [mostrandoImportacion, setMostrandoImportacion] = useState(false)

  // Estado para modal de iniciar proceso de contratación (SIA OBSERVA)
  const [cdpParaProceso, setCdpParaProceso] = useState<DisponibilidadPresupuestal | null>(null)
  const [mostrandoModalProceso, setMostrandoModalProceso] = useState(false)

  // Handlers
  const handleNuevoCDP = useCallback(() => {
    if (onNuevoCDP) {
      onNuevoCDP()
    } else {
      navigate('/presupuestal/cdp/crear')
    }
  }, [onNuevoCDP, navigate])

  const handleVerCDPLocal = useCallback(async (cdp: DisponibilidadPresupuestal) => {
    try {
      const cdpCompleto = await cdpCrudService.obtenerCDP(cdp.id!)
      setCdpSeleccionado(cdpCompleto)
      setMostrandoVistaPrevia(true)
    } catch (error) {
      logger.error('Error al obtener CDP para vista previa:', error)
      alert('No se pudo cargar la vista previa del CDP')
    }
  }, [])

  const cerrarVistaPrevia = useCallback(() => {
    setMostrandoVistaPrevia(false)
    setCdpSeleccionado(null)
  }, [])

  const handleEditarCDPLocal = useCallback((id: number) => {
    if (onEditarCDP) {
      onEditarCDP(id)
    } else {
      navigate(`/presupuestal/cdp/${id}/editar`)
    }
  }, [onEditarCDP, navigate])

  const handleVerDetalleCDPLocal = useCallback((id: number) => {
    if (onVerDetalleCDP) {
      onVerDetalleCDP(id)
    } else {
      navigate(`/dashboard/presupuestal/disponibilidades/${id}`)
    }
  }, [onVerDetalleCDP, navigate])

  const handleImportacionExitosa = useCallback(() => {
    window.location.reload()
  }, [])

  // Handler para iniciar proceso de contratación (SIA OBSERVA)
  const handleIniciarProceso = useCallback((cdp: DisponibilidadPresupuestal) => {
    setCdpParaProceso(cdp)
    setMostrandoModalProceso(true)
  }, [])

  const cerrarModalProceso = useCallback(() => {
    setMostrandoModalProceso(false)
    setCdpParaProceso(null)
  }, [])

  const handleDescargarPDF = useCallback(async (cdp: DisponibilidadPresupuestal) => {
    if (!cdp.id) return

    try {
      await cdpCrudService.descargarPDF(cdp.id)
      toast.success(`PDF de ${cdp.numero_cdp} descargado correctamente`)
    } catch (error) {
      const message = error instanceof Error ? error.message : 'No fue posible descargar el PDF del CDP'
      toast.error('Error al descargar PDF', { description: message })
    }
  }, [])

  return (
    <div className="min-h-screen bg-pres-bg transition-colors">
      <div className="space-y-4 p-6">
        {/* Header con botón de cierre - súper compacto */}
        <div className="flex items-center justify-between">
          <div className="space-y-1" data-tutorial="header-cdp">
            <span className="pres-code text-blue-500 dark:text-blue-400 transition-colors">
              [SYSTEM:PRESUPUESTAL:CDP]
            </span>
            <h1 className="pres-value text-2xl tracking-wider text-pres-text transition-colors">
              CERTIFICADOS DE DISPONIBILIDAD PRESUPUESTAL
            </h1>
            <p className="pres-description text-pres-text-secondary transition-colors">
              Gestione los CDPs de su empresa - Vigencia {typeof vigenciaActual === 'object' ? vigenciaActual.anio : vigenciaActual}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <TutorialButton tutorial={listaCDPTutorial} />
            <Button
              onClick={handleNuevoCDP}
              className={cn(
                'shadow-sm h-9 text-xs gap-1.5 font-bold tracking-wide transition-all',
                'bg-blue-600 hover:bg-blue-700 dark:bg-blue-500 dark:hover:bg-blue-600 text-white'
              )}
              size="sm"
              data-tutorial="btn-nuevo-cdp"
            >
              <Plus className="h-3.5 w-3.5" />
              NUEVO CDP
            </Button>
            {/* Botón de importación disponible para todos los usuarios del módulo */}
            <Button
              onClick={() => setMostrandoImportacion(true)}
              variant="outline"
              className={cn(
                'h-9 text-xs gap-1.5 font-bold tracking-wide transition-all',
                'border-purple-500 dark:border-purple-400 text-purple-600 dark:text-purple-400',
                'hover:bg-purple-50 dark:hover:bg-purple-900/20'
              )}
              size="sm"
              title="Importar CDPs desde CSV"
              data-tutorial="btn-importar-cdp"
            >
              <Upload className="h-3.5 w-3.5" />
              IMPORTAR
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={onCerrar || (() => navigate('/dashboard/presupuestal'))}
              className={cn(
                'h-9 w-9 p-0 flex-shrink-0 transition-all',
                'hover:bg-red-50 dark:hover:bg-red-900/20',
                'hover:border-red-300 dark:hover:border-red-700'
              )}
              title="Cerrar formulario"
              data-tutorial="btn-cerrar-cdp"
            >
              <X className="h-4 w-4 text-pres-text-secondary" />
            </Button>
          </div>
        </div>

        {/* Filtros y selector de tamaño de página */}
        <Card className="border-pres-border bg-pres-bg-card transition-colors">
          <CardContent className="pt-4 pb-4">
            <div className="flex flex-col md:flex-row gap-3 items-center">
              <div className="flex-1 w-full" data-tutorial="busqueda-cdp">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-pres-text-muted transition-colors" />
                  <Input
                    placeholder="Buscar por número CDP, objeto del gasto, elaborado por o código de rubro..."
                    value={filtroTexto}
                    onChange={(e) => setFiltroTexto(e.target.value)}
                    className={cn(
                      'pl-9 pr-9 h-9 text-sm transition-colors',
                      'bg-pres-bg-card',
                      'border-pres-border',
                      'text-pres-text',
                      'placeholder:text-pres-text-muted',
                      'focus:border-blue-500 dark:focus:border-blue-400',
                      'focus:ring-blue-500/20 dark:focus:ring-blue-400/20'
                    )}
                  />
                  {filtroTexto && (
                    <button
                      type="button"
                      onClick={() => setFiltroTexto('')}
                      className={cn(
                        'absolute right-2 top-1/2 transform -translate-y-1/2',
                        'h-5 w-5 rounded-full transition-all',
                        'bg-pres-bg-inset',
                        'hover:bg-red-500 dark:hover:bg-red-600',
                        'hover:text-white',
                        'flex items-center justify-center'
                      )}
                      title="Limpiar búsqueda"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  )}
                </div>
                {filtroTexto && total === 1 && (
                  <p className="pres-code text-xs text-green-600 dark:text-green-400 mt-1.5 transition-colors">
                    ✓ Coincidencia exacta encontrada
                  </p>
                )}
              </div>
              <div className="w-full md:w-52" data-tutorial="filtro-estado-cdp">
                <Select value={filtroEstado} onValueChange={(value) => setFiltroEstado(value as EstadoCDP | 'ALL')}>
                  <SelectTrigger className={cn(
                    'h-9 text-sm font-medium transition-colors',
                    'bg-pres-bg-card',
                    'border-pres-border',
                    'text-pres-text'
                  )}>
                    <SelectValue placeholder="Filtrar por Estado" />
                  </SelectTrigger>
                  <SelectContent className="bg-pres-bg-card border-pres-border">
                    <SelectItem value={ESTADO_TODOS} className="text-pres-text">
                      Todos los estados
                    </SelectItem>
                    {Object.values(EstadoCDP).map(estado => (
                      <SelectItem 
                        key={estado} 
                        value={estado}
                        className="text-pres-text"
                      >
                        {ESTADO_CDP_LABELS[estado]}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              {/* Selector de tamaño de página */}
              <div className="w-full md:w-44" data-tutorial="page-size-cdp">
                <Select value={pageSize.toString()} onValueChange={value => setPageSize(Number(value))}>
                  <SelectTrigger className={cn(
                    'h-9 text-sm font-medium transition-colors',
                    'bg-pres-bg-card',
                    'border-pres-border',
                    'text-pres-text'
                  )}>
                    <SelectValue placeholder="Registros por página" />
                  </SelectTrigger>
                  <SelectContent className="bg-pres-bg-card border-pres-border">
                    {pageSizeOptions.map(size => (
                      <SelectItem 
                        key={size} 
                        value={size.toString()}
                        className="text-pres-text"
                      >
                        {size} por página
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Estadísticas rápidas */}
        <div data-tutorial="estadisticas-cdp">
          <EstadisticasCDP
            estadisticas={estadisticas}
            estadisticasCorregidas={estadisticasCorregidas ? {
              valor_total_activos: estadisticas.valorTotalActivos,  // Usar el valor ya calculado en el hook
              por_estado: estadisticasCorregidas.por_estado
            } : null}
            loadingEstadisticas={loadingEstadisticas}
            onFiltrarPorEstado={setFiltroEstado}
            estadoActual={filtroEstado}
          />
        </div>

        {/* Tabla de CDPs */}
        <div data-tutorial="tabla-cdp">
          <TablaCDPs
            cdpsFiltrados={cdpsFiltrados}
            vigenciaActual={typeof vigenciaActual === 'object' ? vigenciaActual.anio : vigenciaActual}
            loading={loading}
            error={error}
            total={total}
            page={page}
            setPage={setPage}
            pageSize={pageSize}
            setPageSize={setPageSize}
            onVerCDP={handleVerCDPLocal}
            onEditarCDP={handleEditarCDPLocal}
            onEliminarCDP={handleAnularCDP}
            onVerDetalleCDP={handleVerDetalleCDPLocal}
            onDescargarPDF={handleDescargarPDF}
            onIniciarProceso={handleIniciarProceso}
          />
        </div>
      </div>

      {/* Vista previa del CDP con encabezado reutilizable */}
      {mostrandoVistaPrevia && cdpSeleccionado && (
        <VistaPreviewCDP
          cdp={cdpSeleccionado}
          onCerrar={cerrarVistaPrevia}
        />
      )}

      {/* Modal de importación disponible para todos los usuarios */}
      <ImportarCDPModal
        isOpen={mostrandoImportacion}
        onClose={() => setMostrandoImportacion(false)}
        onImportSuccess={handleImportacionExitosa}
      />

      {/* Modal para iniciar proceso de contratación (SIA OBSERVA) */}
      {cdpParaProceso && (
        <IniciarProcesoModal
          cdp={cdpParaProceso}
          open={mostrandoModalProceso}
          onClose={cerrarModalProceso}
        />
      )}
    </div>
  )
}

export default ListaCDPPage