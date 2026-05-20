/**
 * Página para gestión de modificaciones presupuestales
 * Incluye listado y formulario de creación/edición con sincronización de saldos en tiempo real
 */

import { useState, useCallback } from 'react'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Plus, FileText, Edit, Eye, X, Loader2, LayoutDashboard, List, Trash2, RefreshCw, Calendar } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { toast } from 'sonner'
import { cn } from '@/lib/theme'
import { getModuleColors } from '@/lib/module-colors'

import { FormularioModificacionPresupuestal, VisualizarModificacion } from '../components/forms'
import { useModificaciones, useEliminarModificacion } from '../hooks/useModificaciones'
import { rubrosService } from '../../presupuesto/services/rubrosService'
import { logger } from '@/utils/logger'

type Vista = 'listado' | 'formulario' | 'detalle' | 'dashboard'

interface Props {
  onCerrar?: () => void
}

/** Colores por estado — función pura sin dependencias del componente */
const obtenerColorEstado = (estado: string) => {
  const colores = {
    'BORRADOR': 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200',
    'EN_REVISION': 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
    'APROBADO': 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    'RECHAZADO': 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
    'EJECUTADO': 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300'
  }
  return colores[estado as keyof typeof colores] || 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200'
}

/** Formateador de moneda — función pura */
const formatearValor = (valor: number): string => {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(valor)
}

export default function ModificacionesPresupuestalesPage({ onCerrar }: Props) {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const [vistaActual, setVistaActual] = useState<Vista>('dashboard')
  const [modificacionSeleccionada, setModificacionSeleccionada] = useState<number | undefined>()
  const [sincronizandoSaldos, setSincronizandoSaldos] = useState(false)
  
  // Colores del módulo presupuestal
  const moduleColors = getModuleColors('presupuestal')

  // Usar hook de React Query para cargar modificaciones
  const { data, isLoading: cargando, refetch } = useModificaciones({
    vigencia_fiscal: vigenciaActual?.anio,
    page_size: 100
  })

  const modificaciones = data?.results || []

  // Hook para eliminar modificación
  const { mutate: eliminarModificacion, isPending: eliminando } = useEliminarModificacion()

  /**
   * Sincroniza y recalcula los saldos de los rubros en el backend.
   */
  const sincronizarSaldosPresupuestales = useCallback(async () => {
    if (!vigenciaActual?.anio) return

    try {
      setSincronizandoSaldos(true)
      const loadingToast = toast.loading('Sincronizando saldos presupuestales...')

      const resultado = await rubrosService.recalcularSaldos({
        vigencia: vigenciaActual.anio
      })

      toast.dismiss(loadingToast)

      if (resultado.success) {
        toast.success('✅ Saldos actualizados: ' + resultado.mensaje)
      } else {
        toast.error('❌ Error en sincronización: ' + resultado.mensaje)
      }
    } catch (error) {
      logger.error('❌ Error fatal sincronizando saldos:', error)
      toast.error('Error al sincronizar saldos. Por favor, verifique manualmente.')
    } finally {
      setSincronizandoSaldos(false)
    }
  }, [vigenciaActual?.anio])

  const handleCerrar = useCallback(() => {
    if (onCerrar) {
      onCerrar()
    } else {
      navigate(-1)
    }
  }, [onCerrar, navigate])

  const handleEliminar = useCallback(async (id: number, numeroActo: string) => {
    if (window.confirm(
      `¿Está seguro de que desea anular y eliminar la modificación ${numeroActo}?\n\n` +
      `ADVERTENCIA: Esta acción:\n` +
      `• Revertirá los cambios aplicados a los rubros presupuestales\n` +
      `• Eliminará permanentemente la modificación\n` +
      `• No se puede deshacer\n\n` +
      `Solo se pueden eliminar modificaciones en estado EJECUTADO.`
    )) {
      eliminarModificacion(id, {
        onSuccess: async () => {
          await sincronizarSaldosPresupuestales()
          await refetch()
        }
      })
    }
  }, [eliminarModificacion, sincronizarSaldosPresupuestales, refetch])

  const handleFormularioCerrar = useCallback(async (guardado = false) => {
    setVistaActual('listado')
    setModificacionSeleccionada(undefined)

    if (guardado) {
      await sincronizarSaldosPresupuestales()
      toast.success('✅ Modificación guardada y saldos sincronizados')
    }

    await refetch()
  }, [sincronizarSaldosPresupuestales, refetch])

  const handleDetalleCerrar = useCallback(() => {
    setVistaActual('listado')
    setModificacionSeleccionada(undefined)
  }, [])

  if (vistaActual === 'formulario') {
    return (
      <FormularioModificacionPresupuestal
        onCerrar={handleFormularioCerrar}
        modificacionId={modificacionSeleccionada}
      />
    )
  }

  if (vistaActual === 'detalle') {
    return (
      <VisualizarModificacion
        onCerrar={handleDetalleCerrar}
        modificacionId={modificacionSeleccionada!}
      />
    )
  }

  return (
    <div className="min-h-screen bg-pres-bg transition-colors">
      <div className="space-y-4 relative px-6 py-4">
        {/* Overlay de Sincronización */}
        {sincronizandoSaldos && (
          <div className="fixed inset-0 bg-white/60 dark:bg-slate-950/80 backdrop-blur-[1px] z-50 flex items-center justify-center">
            <Card className={cn('w-80 shadow-2xl', moduleColors.border)}>
              <CardContent className="pt-6 flex flex-col items-center">
                <RefreshCw className={cn('h-10 w-10 animate-spin mb-4', moduleColors.icon)} />
                <h3 className="pres-title text-pres-text transition-colors">Actualizando Saldos</h3>
                <p className="pres-description text-pres-text-muted text-center mt-2 transition-colors">
                  Recalculando disponibilidad presupuestal atómica en tiempo real...
                </p>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Header */}
        <Card className="border-pres-border shadow-lg bg-gradient-to-br from-white to-slate-50 dark:from-slate-800 dark:to-slate-900 transition-colors">
          <CardHeader className="pb-4">
            <div className="flex items-center justify-between">
              <div className="space-y-1">
                <div className="flex items-center gap-3">
                  <div className={cn('p-2 rounded-lg', `bg-gradient-to-br ${moduleColors.gradient}`, 'shadow-sm')}>
                    <FileText className="h-5 w-5 text-white drop-shadow-[0_2px_4px_rgba(0,0,0,0.5)]" />
                  </div>
                  <div>
                    <h1 className="pres-value text-2xl text-blue-700 dark:text-blue-300 tracking-tight transition-colors">
                      Modificaciones Presupuestales
                    </h1>
                    <p className="pres-description text-xs text-pres-text-secondary transition-colors mt-0.5">
                      Gestión técnica de adiciones, reducciones, traslados y ajustes financieros
                    </p>
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {/* Botón de Sincronización Manual */}
                <Button
                  variant="outline"
                  size="sm"
                  onClick={sincronizarSaldosPresupuestales}
                  disabled={sincronizandoSaldos || cargando}
                  className={cn(
                    'h-9 text-xs gap-2 border-dashed transition-all shadow-sm',
                    'border-blue-300 dark:border-blue-700/50',
                    'text-blue-700 dark:text-blue-400',
                    'bg-blue-50/50 dark:bg-blue-950/30',
                    'hover:bg-blue-100 dark:hover:bg-blue-900/50',
                    'hover:border-blue-400 dark:hover:border-blue-600',
                    'hover:shadow-md'
                  )}
                  title="Sincronizar saldos manualmente si detecta inconsistencias"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${sincronizandoSaldos ? 'animate-spin' : ''}`} />
                  <span className="font-semibold">Sincronizar Saldos</span>
                </Button>

                <div className="flex bg-pres-bg-inset p-1 rounded-lg shadow-inner border border-pres-border transition-colors">
                  <Button
                    variant={vistaActual === 'dashboard' ? 'secondary' : 'ghost'}
                    size="sm"
                    onClick={() => setVistaActual('dashboard')}
                    className={cn(
                      'h-8 text-xs gap-1.5 px-3 transition-all',
                      vistaActual === 'dashboard'
                        ? 'bg-pres-bg-card shadow-md font-bold text-blue-700 dark:text-blue-400 border border-blue-200 dark:border-blue-800'
                        : 'text-pres-text-secondary hover:text-pres-text hover:bg-pres-bg-inset'
                    )}
                  >
                    <LayoutDashboard className="h-3.5 w-3.5" />
                    Dashboard
                  </Button>
                  <Button
                    variant={vistaActual === 'listado' ? 'secondary' : 'ghost'}
                    size="sm"
                    onClick={() => setVistaActual('listado')}
                    className={cn(
                      'h-8 text-xs gap-1.5 px-3 transition-all',
                      vistaActual === 'listado'
                        ? 'bg-pres-bg-card shadow-md font-bold text-blue-700 dark:text-blue-400 border border-blue-200 dark:border-blue-800'
                        : 'text-pres-text-secondary hover:text-pres-text hover:bg-pres-bg-inset'
                    )}
                  >
                    <List className="h-3.5 w-3.5" />
                    Listado
                  </Button>
                </div>

                <Button
                  onClick={() => {
                    setModificacionSeleccionada(undefined)
                    setVistaActual('formulario')
                  }}
                  className={cn(
                    'h-9 text-xs gap-1.5 text-white font-bold shadow-md transition-all',
                    `bg-gradient-to-br ${moduleColors.gradient}`,
                    'hover:shadow-lg hover:scale-105'
                  )}
                >
                  <Plus className="h-4 w-4" />
                  Nueva Modificación
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleCerrar}
                  className="h-9 w-9 p-0 hover:bg-red-50 dark:hover:bg-red-950/30 hover:border-red-300 dark:hover:border-red-800 transition-all group"
                  title="Volver"
                >
                  <X className="h-4 w-4 text-pres-text-muted group-hover:text-red-600 dark:group-hover:text-red-400 transition-colors" />
                </Button>
              </div>
            </div>
          </CardHeader>
        </Card>

        {vistaActual === 'dashboard' ? (
          <Card className="border-pres-border bg-pres-bg-card transition-colors">
            <CardContent className="p-12 text-center">
              <div className={cn('inline-flex p-4 rounded-full mb-4', `bg-gradient-to-br ${moduleColors.gradient}`, 'shadow-lg')}>
                <LayoutDashboard className="h-8 w-8 text-white drop-shadow-[0_2px_8px_rgba(0,0,0,0.6)]" />
              </div>
              <h3 className="pres-title text-lg text-pres-text mb-2 transition-colors">Dashboard en Construcción</h3>
              <p className="pres-description text-sm text-pres-text-secondary transition-colors">
                Próximamente: visualización de métricas y análisis de modificaciones presupuestales
              </p>
            </CardContent>
          </Card>
        ) : (
        /* Listado de modificaciones con diseño mejorado */
        <Card className="border-pres-border shadow-sm overflow-hidden bg-pres-bg-card transition-colors">
          <CardHeader className="bg-pres-bg-inset border-b border-pres-border py-4 transition-colors">
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="pres-title text-pres-text transition-colors">Historial de Operaciones</CardTitle>
                <CardDescription className="pres-description text-xs text-pres-text-secondary transition-colors">
                  Registro detallado de cambios presupuestales para la vigencia {vigenciaActual?.anio}
                </CardDescription>
              </div>
              <Badge variant="outline" className="pres-code bg-pres-bg-card transition-colors">
                TOTAL: {modificaciones.length} REGISTROS
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="p-0">
            {cargando ? (
              <div className="text-center py-24">
                <Loader2 className={cn('mx-auto h-10 w-10 animate-spin opacity-50', moduleColors.icon)} />
                <p className="pres-description mt-4 text-sm text-pres-text-muted transition-colors">
                  Cargando información presupuestal...
                </p>
              </div>
            ) : modificaciones.length === 0 ? (
              <div className="text-center py-24 bg-pres-bg-inset transition-colors">
                <div className="bg-pres-bg-card h-16 w-16 rounded-2xl shadow-sm border border-pres-border-subtle flex items-center justify-center mx-auto mb-4 transition-colors">
                  <FileText className="h-8 w-8 text-pres-text-muted transition-colors" />
                </div>
                <h3 className="pres-subtitle text-pres-text transition-colors">
                  Sin modificaciones aún
                </h3>
                <p className="pres-description text-sm text-pres-text-muted max-w-xs mx-auto mt-1 transition-colors">
                  No se han registrado movimientos presupuestales para este periodo fiscal.
                </p>
                <Button
                  onClick={() => setVistaActual('formulario')}
                  variant="outline"
                  size="sm"
                  className="mt-6 gap-2"
                >
                  <Plus className="h-4 w-4" />
                  Crear la primera ahora
                </Button>
              </div>
            ) : (
              <div className="divide-y divide-pres-border-subtle">
                {modificaciones.map((modificacion) => (
                  <div
                    key={modificacion.id}
                    className={cn(
                      'relative py-2.5 px-4 transition-all duration-200 cursor-pointer group',
                      'hover:bg-gradient-to-r hover:from-blue-50 hover:to-transparent dark:hover:from-blue-950/30 dark:hover:to-transparent',
                      'hover:border-l-4 hover:border-l-blue-500 dark:hover:border-l-blue-400',
                      'hover:shadow-sm',
                      modificacionSeleccionada === modificacion.id && [
                        'bg-gradient-to-r from-blue-100 to-blue-50/50 dark:from-blue-900/50 dark:to-blue-950/30',
                        'border-l-4 border-l-blue-600 dark:border-l-blue-400',
                        'shadow-md'
                      ]
                    )}
                    onClick={() => setModificacionSeleccionada(modificacion.id)}
                  >
                    <div className="flex items-center justify-between gap-4">
                      <div className="flex-1 space-y-1.5 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap">
                          <Badge className={cn(
                            obtenerColorEstado(modificacion.estado || 'BORRADOR'), 
                            'border-none px-2 py-0 pres-code uppercase transition-all shadow-sm'
                          )}>
                            {(modificacion.estado || 'BORRADOR').replace('_', ' ')}
                          </Badge>
                          <span className="pres-subtitle text-xs text-pres-text transition-colors truncate">
                            {modificacion.tipo_modificacion}
                          </span>
                          <span className="pres-code text-pres-text-muted transition-colors">
                            | {modificacion.numero_acto_administrativo || 'S/N'}
                          </span>
                        </div>
                        
                        <p className="text-xs text-pres-text-secondary line-clamp-1 group-hover:line-clamp-2 transition-all leading-tight">
                          {modificacion.objeto}
                        </p>
                        
                        <div className="flex items-center gap-3">
                          <div className="pres-code flex items-center gap-1 text-pres-text-muted transition-colors">
                            <Calendar className="h-3 w-3" />
                            {modificacion.fecha_expedicion}
                          </div>
                          <div className={cn(
                            'flex items-center gap-1 pres-code px-2 py-0.5 rounded-md transition-all font-bold shadow-sm',
                            'text-blue-700 dark:text-blue-300',
                            'bg-blue-50 dark:bg-blue-900/40',
                            'border border-blue-200 dark:border-blue-800',
                            'group-hover:bg-blue-100 dark:group-hover:bg-blue-900/60',
                            'group-hover:shadow-md'
                          )}>
                            {formatearValor(modificacion.valor_total || 0)}
                          </div>
                        </div>
                      </div>
                      
                      <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
                        <Button
                          variant="ghost"
                          size="icon"
                          className={cn(
                            'h-7 w-7 transition-all',
                            'text-pres-text-muted',
                            'hover:text-blue-600 dark:hover:text-blue-400',
                            'hover:bg-blue-100 dark:hover:bg-blue-900/50',
                            'hover:scale-110 hover:shadow-md'
                          )}
                          onClick={(e) => {
                            e.stopPropagation()
                            setModificacionSeleccionada(modificacion.id)
                            setVistaActual('detalle')
                          }}
                          title="Ver detalles completos"
                        >
                          <Eye className="h-3.5 w-3.5" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="icon"
                          className={cn(
                            'h-7 w-7 transition-all',
                            'text-pres-text-muted',
                            'hover:text-blue-600 dark:hover:text-blue-400',
                            'hover:bg-blue-100 dark:hover:bg-blue-900/50',
                            'hover:scale-110 hover:shadow-md'
                          )}
                          onClick={(e) => {
                            e.stopPropagation()
                            setModificacionSeleccionada(modificacion.id)
                            setVistaActual('formulario')
                          }}
                          title="Editar modificación"
                        >
                          <Edit className="h-3.5 w-3.5" />
                        </Button>
                        {modificacion.estado === 'EJECUTADO' && modificacion.id && (
                          <Button
                            variant="ghost"
                            size="icon"
                            className={cn(
                              'h-7 w-7 transition-all',
                              'text-pres-text-muted',
                              'hover:text-red-600 dark:hover:text-red-400',
                              'hover:bg-red-100 dark:hover:bg-red-900/50',
                              'hover:scale-110 hover:shadow-md'
                            )}
                            onClick={(e) => {
                              e.stopPropagation()
                              handleEliminar(modificacion.id!, modificacion.numero_acto_administrativo || 'S/N')
                            }}
                            disabled={eliminando || sincronizandoSaldos}
                            title="Anular y revertir cambios"
                          >
                            {eliminando ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash2 className="h-3.5 w-3.5" />}
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}
      </div>
    </div>
  )
}
